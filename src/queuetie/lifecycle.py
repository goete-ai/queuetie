"""Explicit correction operations with localized, recoverable catalogue edits.

The existing storage protocol owns locking/CAS/fsync. These receipts retain only
changed spans and event metadata, never a replacement copy of the whole project.
DONE is immutable during correction. Readers never finish a pending intent.
"""
from __future__ import annotations
from contextlib import nullcontext
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import uuid
from .completion_state import digest
from .config import Config
from .claim_state import stamp
from .errors import require
from .impact import decisions, effective_dependencies, require_decisions
from .lifecycle_state import counts, intent_digest, state_digest, upgrade
from .operations import _load, _policy, _publish, _updated, _resolve_requested
from .removal import _restoration_edits
from .state_storage import decode_state, dumps_state, ProposedState
from .storage import snapshot, state_lock
from .tracker import Tracker
from .validation import validate_journal


def _reason(reason, operation):
    require(isinstance(reason, str) and '\0' not in reason and (operation != 'reopen' or reason.strip()),
            operation + ' requires a nonempty reason' if operation == 'reopen' else 'invalid restore reason')
    return reason.strip()


def _apply(text, edits, *, reverse=False):
    shift = 0
    spans = []
    for edit in edits:
        start = edit['start'] + (shift if reverse else 0)
        old, new = (edit['after'], edit['before']) if reverse else (edit['before'], edit['after'])
        require(text[start:start + len(old)] == old, 'lifecycle edit does not match its recorded generation')
        spans.append((start, start + len(old), new))
        shift += len(edit['after']) - len(edit['before'])
    for start, end, new in reversed(spans):
        text = text[:start] + new + text[end:]
    return text


def _edits(tracker, operation, ident, also):
    if operation == 'reopen':
        impact = tracker.reopen_impact(ident)
        require_decisions(impact, also)
        ids = [ident, *impact['required_also']]
        return ids, sorted([dict(start=tracker.tasks[i].checkbox_offset, before='x', after=' ') for i in ids],
                           key=lambda e: e['start'])
    # A restored definition's typed references follow natively renamed containers (44.15).
    from .renames import restore_mapping
    edits = _restoration_edits(tracker, [ident])
    for edit in edits:
        edit['after'], _ = restore_mapping(tracker, ident, edit['after'])
    return [ident], edits


def _finish(tracker, state, event, catalogue):
    final = deepcopy(state)
    final['pending_lifecycle'] = None
    final['lifecycle'].append(deepcopy(event))
    if event['operation'] == 'restore':
        del final['removed'][event['task']]
    elif final['current'] and final['current']['task'] in event['tasks']:
        final['current'] = None
    if event['operation'] == 'reopen':
        from .scheduling import record_reopen
        record_reopen(final, event['tasks'])
    updated = _updated(tracker, state=final, catalogue=catalogue)
    if event['operation'] == 'restore':
        # Historical completion is retained only when today's graph supports it.
        # A new joint member must not silently add unmet requirements to a peer's
        # already-recorded completion either.
        for ident in updated.done:
            before = {e['prerequisite'] for e in effective_dependencies(tracker, ident)} if ident in tracker.tasks else set()
            needed = {e['prerequisite'] for e in effective_dependencies(updated, ident)}
            changed = needed if ident == event['task'] else needed - before
            missing = changed - updated.done
            require(not missing, f'{ident}: restoration would invalidate a completed claim; unmet prerequisites: ' +
                    ', '.join(sorted(missing)) + '; reopen affected work or restore prerequisites first', code='unmet_prerequisites')
    return updated


def recover_lifecycle(root, *, requested=None, count=None, include_optional=False):
    """Finish a committed correction intent under the caller's exclusive lock."""
    config = Config.load(root)
    files = snapshot(config.managed_paths())
    if files[config.state] is None:
        return None
    state = decode_state(files[config.state], str(config.state))
    receipt = state.get('pending_lifecycle') if isinstance(state, dict) else None
    if receipt is None:
        return None
    require(files[config.tasks] is not None, 'missing catalogue during lifecycle recovery; restore the recorded generation')
    # Structural state validation happens before any receipt fields are trusted.
    published = Tracker(root, config=config, policy=_policy(config, files), state=state,
                        catalogue_text=files[config.tasks].decode('utf-8'),
                        _allow_pending_lifecycle=True, include_optional=include_optional)
    event = receipt['event']
    ident, operation = event['task'], event['operation']
    if requested is not None:
        op, target, also, reason = requested
        require(op == operation and ident == target and set(also) == set(event['tasks'][1:]) and reason == event['reason'],
                'another lifecycle request is pending; run queuetie sync or retry the exact request', code='recovery_pending')
    require(config.names == receipt['files'], 'configured paths changed after interrupted lifecycle operation', code='conflict')
    for key, path in [('config', config.config_file), ('policy', config.policy), ('todo', config.todo), ('done', config.done)]:
        require(digest(files[path]) == receipt['before'][key],
                f'{path.name} changed after interrupted lifecycle operation; reconcile the recorded generation (no files overwritten)', code='conflict')
    text = published.catalogue_text
    actual = digest(files[config.tasks])
    require(actual in (receipt['before']['tasks'], receipt['after_tasks']),
            'catalogue changed after interrupted lifecycle operation; reconcile a recorded generation (no files overwritten)', code='conflict')
    before_text = _apply(text, receipt['edits'], reverse=True) if actual == receipt['after_tasks'] else text
    require(digest(before_text.encode('utf-8')) == receipt['before']['tasks'], 'cannot reconstruct lifecycle input generation')
    plain = deepcopy(state)
    plain['pending_lifecycle'] = None
    tracker = Tracker(root, config=config, policy=_policy(config, files), state=plain, catalogue_text=before_text,
                      include_optional=include_optional, _head=event['head'], _today=published.today, _now=published.now)
    journal = validate_journal(tracker, files[config.done])
    ids, edits = _edits(tracker, operation, ident, event['tasks'][1:])
    require(edits == receipt['edits'] and ids == event['tasks'] and counts(journal, ids) == event['completion_counts']
            and event['source'] == 'recorded', 'lifecycle receipt differs from the validated operation')
    catalogue = _apply(before_text, edits)
    require(digest(catalogue.encode('utf-8')) == receipt['after_tasks'], 'cannot reproduce lifecycle output generation')
    updated = _finish(tracker, plain, event, catalogue)
    validate_journal(updated, files[config.done])
    _publish(updated, files, [(config.tasks, catalogue), (config.state, ProposedState(updated.state)),
                             (config.todo, updated.markdown(count))])
    from .sequence_size import annotate
    return updated, annotate(updated, _report(event, recovered=True))


def _report(event, *, dry_run=False, already=False, recovered=False):
    return dict(operation=event['operation'], task=event['task'], tasks=event['tasks'],
                result='ok', dry_run=dry_run, already_applied=already, recovered=recovered,
                operation_id=event['operation_id'], reason=event['reason'], done_preserved=True,
                can_apply=True)


def _retry(tracker, journal, operation, ident, also, reason):
    latest = next((e for e in reversed(tracker.state.get('lifecycle', [])) if ident in e['tasks']), None)
    if latest is None or latest['operation'] != operation or latest['task'] != ident:
        return None
    require(reason == latest['reason'] and set(also) == set(latest['tasks'][1:]),
            f'{ident}: already {"pending" if operation == "reopen" else "restored"}; request differs from recorded correction')
    if operation == 'reopen':
        require(all(i in tracker.tasks and i not in tracker.done for i in latest['tasks']) and
                counts(journal, latest['tasks']) == latest['completion_counts'],
                'reopen retry crosses a later completion; inspect the current lifecycle first')
    return latest


def _correct(root, operation, ident, *, reason, also=(), dry_run=False, include_optional=False):
    reason = _reason(reason, operation)
    require(type(dry_run) is bool, 'dry_run must be a boolean')
    require(isinstance(ident, str), 'task ID must be a string')
    # Validate the sequence even on retry, where duplicate names could otherwise disappear in a set.
    require(not isinstance(also, str), 'also must be a sequence of task IDs')
    try:
        also = list(also)
    except TypeError:
        require(False, 'also must be a sequence of task IDs')
    decisions({'required_also': []}, also)
    root = Path(root).resolve()
    with (nullcontext() if dry_run else state_lock(root)):
        originals = [ident, *also]
        resolved = _resolve_requested(root, originals, dry_run=dry_run)
        require(len(resolved) == len(set(resolved)), 'duplicate affected-item alias')
        ident, *also = resolved
        if not dry_run:
            recovered = recover_lifecycle(root, requested=(operation, ident, also, reason), include_optional=include_optional)
            if recovered is not None:
                return recovered
        tracker, files = _load(root, read_only=dry_run)
        require([tracker.resolve_id(i) for i in originals] == resolved, 'lifecycle aliases changed; retry', code='conflict')
        tracker.include_optional = include_optional
        require(ident in tracker.tasks or ident in tracker.state.get('removed', {}), f'unknown task {ident}', code='unknown_identity')
        journal = validate_journal(tracker, files[tracker.config.done])
        if operation == 'reopen':
            require(ident in tracker.tasks, f'{ident} is removed; use restore to recover the identity first')
            require(tracker.enabled(ident), f'{ident} is optional; explicitly enable optional work', code='conflict')
        retryable = ident in tracker.tasks and (operation == 'restore' or ident not in tracker.done)
        if retryable:
            previous = _retry(tracker, journal, operation, ident, also, reason)
            require(previous is not None, f'{ident}: already pending or never removed; no matching {operation} transition')
            if not dry_run:
                _publish(tracker, files, [(tracker.config.todo, tracker.markdown())])
            report = _report(previous, dry_run=dry_run, already=True)
            if dry_run:
                from .preview import describe
                report.update(describe(tracker, tracker, [(tracker.config.todo, tracker.markdown())],
                                       operation=operation, tasks=previous['tasks']))
            from .sequence_size import annotate
            return tracker, annotate(tracker, report)
        impact = tracker.reopen_impact(ident) if operation == 'reopen' else None
        if dry_run and impact is not None:
            choices = decisions(impact, also)
            if not choices['can_apply']:
                return tracker, dict(**impact, **choices, result='needs-decisions',
                                     dry_run=True, done_preserved=True, files=[], fields={},
                                     revalidate_on_apply=True, event_identity_reserved=False)
        ids, edits = _edits(tracker, operation, ident, also)
        event = dict(operation_id=uuid.uuid4().hex, operation=operation, task=ident, tasks=ids,
                     reason=reason, recorded_at=(stamp(tracker.now) if tracker.state['schema'] >= 10 else datetime.now(timezone.utc).isoformat(timespec='seconds')),
                     head=tracker.head, completion_counts=counts(journal, ids), archives={}, source='recorded')
        state = upgrade(tracker, journal)
        catalogue = _apply(tracker.catalogue_text, edits)
        updated = _finish(tracker, state, event, catalogue)
        validate_journal(updated, files[tracker.config.done])
        updated.markdown()
        mapping = _mapping(tracker, operation, ident)
        if dry_run:
            result = _report(event, dry_run=True)
            result['operation_id'] = None  # A preview has no persisted event identity.
            if impact:
                result.update(impact)
            if mapping:
                result['reference_mapping'] = mapping
            from .preview import describe
            result.update(describe(tracker, updated, [(tracker.config.tasks, catalogue),
                          (tracker.config.state, dumps_state(updated.state)), (tracker.config.todo, updated.markdown())],
                          operation=operation, tasks=ids))
            return tracker, result
        config = tracker.config
        receipt = dict(schema=1, event=event, edits=edits,
                       before={key: digest(files[path]) for key, path in
                               [('tasks', config.tasks), ('done', config.done), ('todo', config.todo),
                                ('config', config.config_file), ('policy', config.policy)]},
                       after_tasks=digest(catalogue.encode('utf-8')), state_sha256=state_digest(state), files=dict(config.names))
        receipt['intent_sha256'] = intent_digest(receipt)
        state['pending_lifecycle'] = receipt
        _publish(updated, files, [(config.state, ProposedState(state))])
        finished, report = recover_lifecycle(root, requested=(operation, ident, also, reason), include_optional=include_optional)
        report['recovered'] = False
        if mapping:
            report['reference_mapping'] = mapping
        return finished, report


def _mapping(tracker, operation, ident):
    """The typed references a restore maps through later renames, as {reference, restored} rows."""
    if operation != 'restore':
        return []
    from .renames import restore_mapping
    return restore_mapping(tracker, ident, tracker.state['removed'][ident]['block'])[1]


def reopen_task(root, ident, *, reason, also=(), dry_run=False, include_optional=False):
    """Reopen one completion and only the explicitly named affected completions."""
    return _correct(root, 'reopen', ident, reason=reason, also=also, dry_run=dry_run, include_optional=include_optional)


def restore_task(root, ident, *, reason='', dry_run=False, include_optional=False):
    """Recover the same archived definition; never revive selection or deferrals."""
    return _correct(root, 'restore', ident, reason=reason, dry_run=dry_run, include_optional=include_optional)
