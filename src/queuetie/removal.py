"""Explicit item removal, with archived identities and a recoverable publication receipt.

TASKS loses the task definition, but keeps a small non-task anchor for old links.
DONE is never rewritten. A state-first receipt protects historical selections and
supports deterministic roll-forward without silently accepting an editor's changes.
"""
from __future__ import annotations
from contextlib import nullcontext
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
from .catalogue import ID, structure_text
from .config import Config
from .claim_state import stamp
from .errors import TaskError, require
from .operations import _load, _policy, _publish, _updated, _resolve_requested
from .identities import TOKEN
from .state_storage import decode_state, dumps_state, ProposedState
from .storage import snapshot, state_lock
from .tracker import Tracker


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _span(tracker, ident):
    """Return the exact canonical anchor/definition span; never consume group prose."""
    task = tracker.tasks[ident]
    visible = structure_text(tracker.catalogue_text)
    anchors = list(re.finditer(r'^<a id="' + re.escape(task.anchor) + r'"></a>[ \t]*\r?$',
                               visible[:task.start], re.M))
    require(bool(anchors), f'{ident}: cannot find a standalone canonical anchor')
    anchor = anchors[-1]
    require(not visible[anchor.end():task.start].strip(),
            f'{ident}: move intervening prose outside its canonical anchor/header before removal')
    return anchor.start(), task.end


def _retired_anchor(task, block):
    newline = '\r\n' if '\r\n' in block else '\n'
    return (f'<a id="{task.anchor}"></a>{newline}'
            f'<!-- queuetie: removed {task.id}; definition retained in task state -->{newline}{newline}')


def _without(tracker, ids, archived):
    text = tracker.catalogue_text
    replacements = []
    for ident in ids:
        require(ident in tracker.tasks, f'{ident}: pending removal definition is missing')
        start, end = _span(tracker, ident)
        block = text[start:end]
        require(block == archived[ident]['block'], f'{ident}: pending removal definition changed')
        replacements.append((start, end, _retired_anchor(tracker.tasks[ident], block)))
    for start, end, replacement in sorted(replacements, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def _restoration_edits(tracker, identifiers):
    """Locate exact retirement markers and retain complete archived definitions.

    Shared by explicit restoration and removal recovery. The archived task cache
    was structurally validated with the snapshot, without provider resolution.
    Never rebuild a definition from a subset of its metadata: native requests,
    comment escaping, newlines and surrounding source bytes all belong to it.
    """
    visible = structure_text(tracker.catalogue_text)
    anchors = {}
    for match in re.finditer(r'^<a id="([^"\r\n]+)"></a>[ \t]*\r?$', visible, re.M):
        anchors.setdefault(match[1], []).append(match.start())
    edits = []
    for ident in identifiers:
        require(ident in tracker.state.get('removed', {}), f'{ident}: no removed identity to restore', code='unknown_identity')
        require(ident not in tracker.tasks, f'{ident}: live task collides with its removal archive', code='conflict')
        archive = tracker.state['removed'][ident]
        task = tracker._archived_tasks[ident]
        marker = _retired_anchor(task, archive['block'])
        starts = anchors.get(task.anchor, [])
        require(len(starts) == 1, f'{ident}: missing or duplicate retirement anchor; restore its exact marker first')
        start = starts[0]
        require(tracker.catalogue_text[start:start + len(marker)] == marker,
                f'{ident}: retirement marker was changed; reconcile it before restoring (no text overwritten)', code='conflict')
        edits.append(dict(start=start, before=marker, after=archive['block']))
    return sorted(edits, key=lambda edit: edit['start'])


def recover_removal(root, *, requested=None, count=None, include_optional=False):
    """Finish one receipt under the caller's writer lock, or return None.

    Neither unrecognized generations nor edited archive payloads are overwritten.
    Readers do not call this function: only sync or the same remove command does.
    """
    config = Config.load(root)
    files = snapshot(config.managed_paths())
    if files[config.state] is None:
        return None
    state = decode_state(files[config.state], str(config.state))
    pending = state.get('pending_removal') if isinstance(state, dict) else None
    if pending is None:
        return None
    require(files[config.config_file] == config.raw, 'configuration changed during removal recovery; retry', code='conflict')
    require(files[config.tasks] is not None, 'missing catalogue during removal recovery; restore the catalogue')
    text = files[config.tasks].decode('utf-8')
    tracker = Tracker(root, config=config, policy=_policy(config, files), state=state,
                      catalogue_text=text, include_optional=include_optional, _allow_pending_removal=True)
    require(requested is None or (set(pending['tasks']) <= set(requested) and
                                  set(requested) <= state['removed'].keys()),
            'another removal is pending; retry its IDs or run queuetie sync')
    before, after = pending['before_sha256'], pending['after_sha256']
    digest = _digest(text)
    require(digest in {before, after},
            'catalogue changed after interrupted removal; restore its pre-removal or post-removal '
            'generation before retrying (no files overwritten)', code='conflict')
    if digest == before:
        text = _without(tracker, pending['tasks'], state['removed'])
        require(_digest(text) == after, 'removal archive changed; cannot safely recover the catalogue')
    else:
        require(not set(pending['tasks']) & tracker.tasks.keys(), 'removed definitions still present in completed generation')
        # The post-removal catalogue contains only retirement markers. Its hash
        # alone says nothing about archived metadata. Reconstruct the original
        # source from the exact blocks and bind it to the receipt's input hash,
        # just as _without does for recovery from the before generation.
        pieces, end = [], 0
        for edit in _restoration_edits(tracker, pending['tasks']):
            start = edit['start']
            pieces.extend((text[end:start], edit['after']))
            end = start + len(edit['before'])
        pieces.append(text[end:])
        require(_digest(''.join(pieces)) == before,
                'removal archive changed; cannot reconstruct the recorded pre-removal catalogue '
                '(no files overwritten)', code='conflict')
    from .removal_state import validate_recovery
    validate_recovery(state, config, files)
    final = deepcopy(state)
    final['pending_removal'] = None
    updated = _updated(tracker, state=final, catalogue=text)
    _publish(updated, files, operation='remove', outputs=[(config.tasks, text), (config.state, ProposedState(final)),
                             (config.todo, updated.markdown(count))])
    return updated


def remove_tasks(root, identifiers, *, allow_done=False, dry_run=False, include_optional=False):
    """Remove exactly the requested IDs; never cascade or weaken explicit edges.

    Unfinished items may be removed directly. Completed items require allow_done.
    Selection history stays in place, deferrals move to the removal archive, and
    an active selection is cleared only if its item is removed. IDs cannot be reused.
    """
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    root = Path(root).resolve()
    require(not isinstance(identifiers, str), 'pass a sequence of task IDs')
    try:
        ids = list(identifiers)
    except TypeError as error:
        raise TaskError('pass a sequence of task IDs') from error
    require(ids and all(isinstance(i, str) and re.fullmatch(TOKEN, i) for i in ids),
            'remove requires numbered task IDs or explicit aliases')
    require(len(ids) == len(set(ids)), 'duplicate task ID in removal request', code='conflict')
    with (nullcontext() if dry_run else state_lock(root)):
        original_ids = list(ids)
        ids = _resolve_requested(root, ids, dry_run=dry_run)
        require(len(ids) == len(set(ids)), 'duplicate task through removal alias', code='conflict')
        # A dry run must never change files to recover an interrupted request.
        if not dry_run:
            recover_removal(root, requested=ids, include_optional=include_optional)
        tracker, files = _load(root, read_only=dry_run)
        require([tracker.resolve_id(i) for i in original_ids] == ids, 'removal aliases changed; retry', code='conflict')
        tracker.include_optional = include_optional
        archives = tracker.state.get('removed', {})
        unknown = [i for i in ids if i not in tracker.tasks and i not in archives]
        require(not unknown, 'unknown task IDs: ' + ', '.join(unknown), code='unknown_identity')
        live = [i for i in ids if i in tracker.tasks]
        already = [i for i in ids if i in archives]
        completed = [i for i in live if tracker.tasks[i].done]
        require(allow_done or not completed,
                'completed items require --allow-done: ' + ', '.join(completed) + '; DONE will be retained')
        removing = set(live)
        memberships = [f'{ident} in {tracker.sequence_membership[ident]}' for ident in live
                       if ident in tracker.sequence_membership]
        require(not memberships, 'remove items from their sequences first with edit --sequence: ' +
                ', '.join(memberships) + '; ordering is never silently dropped')
        children = [f'{task.id} parent {task.parent}' for task in tracker.tasks.values()
                    if task.id not in removing and task.parent in removing]
        require(not children, 'removal would orphan children: ' + '; '.join(children) +
                '. Reparent or clear their parent first, or explicitly include them in the removal; no cascade is performed',
                code='conflict', details={'relationship': 'parent', 'children': children})
        references = []
        for task in tracker.tasks.values():
            if task.id in removing:
                continue
            for kind in ('requires', 'after'):
                for reference in task.metadata[kind]:
                    affected = removing.intersection(tracker.expand(reference))
                    if affected:
                        references.append(f'{task.id} {kind} {reference} -> {", ".join(sorted(affected))}')
        require(not references,
                'removal would break explicit dependencies: ' + '; '.join(references) +
                '. Edit those dependencies or explicitly include their owners in the removal; no cascade is performed')
        from .lifecycle_state import upgrade
        from .validation import validate_journal
        raw = files[tracker.config.done]
        # Retirement never creates a journal. With no retained managed evidence,
        # its absence need not prevent curation of an uncompleted catalogue.
        journal = validate_journal(tracker, b'' if raw is None and not tracker.state.get('completions') else raw)
        state = upgrade(tracker, journal)
        current = state['current']
        clear = current is not None and current['task'] in removing
        report = {'operation': 'remove', 'result': 'ok', 'tasks': ids, 'removed': live,
                  'already_removed': already, 'dry_run': dry_run, 'cleared_current': clear,
                  'done_preserved': True}
        if not live:
            if not dry_run:
                _publish(tracker, files, [(tracker.config.todo, tracker.markdown())])
            if dry_run:
                from .preview import describe
                report.update(describe(tracker, tracker, [(tracker.config.todo, tracker.markdown())],
                                       operation='remove', tasks=ids))
            return tracker, report
        state.update(schema=max(3, state['schema']), removed=deepcopy(archives), pending_removal=None)
        now = (stamp(tracker.now) if tracker.state['schema'] >= 10 else datetime.now(timezone.utc).isoformat(timespec='seconds'))
        for ident in live:
            task = tracker.tasks[ident]
            start, end = _span(tracker, ident)
            state['removed'][ident] = {
                'title': task.title, 'complete': task.done, 'block': tracker.catalogue_text[start:end],
                'at_commit': tracker.head, 'removed_at': now,
                'deferral': state['deferrals'].pop(ident, None),
            }
        if state['schema'] >= 5:
            import uuid
            from .lifecycle_state import counts
            state['lifecycle'].append(dict(operation_id=uuid.uuid4().hex, operation='remove',
                task=live[0], tasks=live, reason=None, recorded_at=now, head=tracker.head,
                completion_counts=counts(journal, live), archives={i: deepcopy(state['removed'][i]) for i in live},
                source='recorded'))
        if clear:
            state['current'] = None
        if state.get('claims'):
            from .claim_state import end_for_tasks
            state = end_for_tasks(state, live, cause='remove', identity=state['lifecycle'][-1])
        catalogue = _without(tracker, live, state['removed'])
        updated = _updated(tracker, state=state, catalogue=catalogue)
        rendered = updated.markdown()  # Full validation precedes any publication.
        if dry_run:
            from .preview import describe
            report.update(describe(tracker, updated, [(updated.config.tasks, catalogue),
                          (updated.config.state, dumps_state(state)), (updated.config.todo, rendered)],
                          operation='remove', tasks=ids))
            return updated, report
        pending = deepcopy(state)
        from .removal_state import seal
        pending['pending_removal'] = seal(state, tracker.config, files, tasks=live,
                                          before=_digest(tracker.catalogue_text), after=_digest(catalogue))
        _publish(updated, files, operation='remove', outputs=[(updated.config.state, dumps_state(pending)),
                                 (updated.config.tasks, catalogue), (updated.config.state, ProposedState(state)),
                                 (updated.config.todo, rendered)])
        return updated, report
