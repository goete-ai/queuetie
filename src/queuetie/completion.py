"""Cycle-aware completion with state-first intent and evidence-first publication.

A receipt stores just the new payload, immutable event metadata and exact input
identities, not duplicate copies of the entire catalogue or historical journal.
Only sync or an exact done retry may finish a pending receipt.
"""
from __future__ import annotations
from copy import deepcopy
from contextlib import nullcontext
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import re
import uuid
from .catalogue import ID, structure_text
from .completion_state import digest, state_digest, upgrade_state
from .config import Config
from .claim_state import stamp
from .errors import require
from .evidence import completion_evidence
from .operations import _load, _policy, _proposed_state, _publish, _require_planned, _state_text, _text_file, _updated
from .state_storage import decode_state, dumps_state, ProposedState
from .storage import snapshot, state_lock
from .tracker import Tracker
from .validation import validate_journal


def _payload(config, message, message_file, no_message):
    value = (_text_file(message_file, config, 'message') if message_file is not None
             else '*No completion message supplied (--no-message).*\n' if no_message else message)
    from .text_input import message_text
    return message_text(value)


def _finished(tracker, state, event, ident, catalogue):
    final = deepcopy(state)
    final['pending_completion'] = None
    final['completions'].setdefault(ident, []).append(dict(event))
    from .scheduling import record_completion as record_scheduling
    record_scheduling(tracker, final, ident)
    from .claim_state import end_for_tasks
    final = end_for_tasks(final, [ident], cause='done', identity=dict(operation_id=event['cycle'],
                            recorded_at=event['recorded_at'], head=event['head']))
    if final['current'] and (final['current']['task'] == ident or
            final['current']['task'] in tracker.done and
            tracker.tasks[final['current']['task']].disposition == 'planned'):
        final['current'] = None
    return _updated(tracker, state=final, catalogue=catalogue)


def recover_completion(root, *, requested=None, payload=None, count=None, include_optional=False, expected_acceptance=None,
                       _prepared=None, _decoded=None):
    """Roll forward a known generation under the caller's exclusive writer lock.

    `_prepared` is the finished generation the same command validated just before
    publishing this receipt. It replaces the rebuild only when the receipt, the
    reproduced catalogue and the receipt-free state are exactly what it was built
    from (46.03); recovery after an interruption always rebuilds. `_decoded` is
    [state bytes, state]: the receipt the same command just published, used
    instead of decoding identical bytes, and on return without a receipt, the
    decoded state for the caller's next load (46.05).
    """
    config = Config.load(root)
    files = snapshot(config.managed_paths())
    if files[config.state] is None:
        return None
    state = (_decoded[1] if _decoded and _decoded[0] == files[config.state] else
             decode_state(files[config.state], str(config.state)))
    receipt = state.get('pending_completion') if isinstance(state, dict) else None
    if receipt is None:
        if _decoded is not None:
            _decoded[:] = [files[config.state], state]
        return None
    require(files[config.tasks] is not None, 'missing catalogue during completion recovery; restore its recorded generation')
    tracker = Tracker(root, config=config, policy=_policy(config, files), state=state,
                      catalogue_text=files[config.tasks].decode('utf-8'), include_optional=include_optional,
                      _allow_pending_completion=True)
    ident, event = receipt['task'], receipt['event']
    require(requested is None or (requested == ident and payload == receipt['payload']),
            f'another completion or message is pending for {ident}; run queuetie sync or retry the exact done request', code='recovery_pending')
    require(expected_acceptance is None or receipt.get('acceptance', {}).get('revision') == expected_acceptance,
            'acceptance request changed; retry its recorded revision or sync', code='conflict')
    require(config.names == receipt['files'], 'configured paths changed after interrupted completion; restore the recorded bindings', code='conflict')
    before, after = receipt['before'], receipt['after']
    for key, path in [('config', config.config_file), ('policy', config.policy), ('todo', config.todo)]:
        require(digest(files[path]) == before[key],
                f'{path.name} changed after interrupted completion; reconcile the recorded generation (no files overwritten)', code='conflict')
    task_hash, done_hash = digest(files[config.tasks]), digest(files[config.done])
    require(task_hash in {before['tasks'], after['tasks']} and done_hash in {before['done'], after['done']},
            'catalogue or journal changed after interrupted completion; restore a recorded generation (no files overwritten)', code='conflict')
    require(task_hash != after['tasks'] or done_hash == after['done'],
            'completion generation violates evidence-first ordering; restore the recorded journal')
    task = tracker.tasks[ident]
    _require_planned(tracker, ident, operation='done')
    # The after-catalogue is already checked. Rendering the stored intent still
    # refers to the same originally pending task, never to a new completion cycle.
    journal_text = files[config.done].decode('utf-8') if files[config.done] is not None else ''
    accepted = receipt.get('acceptance')
    if accepted is not None:
        from .acceptance import freeze
        from .journal import parse_journal
        journal = parse_journal(journal_text, name=config.names['done'])
        prior = replace(journal, records=tuple(r for r in journal.records if r.cycle != event['cycle']))
        require(freeze(tracker, prior, ident, event) == accepted,
                'completion receipt differs from the captured acceptance scope or evidence', code='conflict')
    if done_hash == before['done']:
        journal_text, _ = completion_evidence(journal_text, replace(task, done=False), receipt['payload'], event['head'],
                            cycle=event['cycle'], recorded_at=event['recorded_at'],
                            catalogue_link=config.link('tasks', 'done'), done_name=config.names['done'], acceptance=accepted)
    require(digest(journal_text.encode('utf-8')) == after['done'], 'completion receipt cannot reproduce its journal generation')
    catalogue = tracker.catalogue_text
    if task_hash == before['tasks']:
        require(not task.done, 'pending completion before-catalogue is already complete', code='conflict')
        catalogue = catalogue[:task.checkbox_offset] + 'x' + catalogue[task.checkbox_offset + 1:]
    require(digest(catalogue.encode('utf-8')) == after['tasks'], 'completion receipt cannot reproduce its catalogue generation')
    updated = None
    if _prepared is not None and _prepared.completion_cycle == event['cycle'] and _prepared.catalogue_text == catalogue:
        plain = dict(state, pending_completion=None)
        if state_digest(plain) == receipt['state_sha256']:
            updated = _prepared
    if updated is None:
        updated = _finished(tracker, state, event, ident, catalogue)
    validate_journal(updated, journal_text.encode('utf-8'))
    rendered = updated.markdown(count)
    _publish(updated, files, operation='done', outputs=[(config.done, journal_text), (config.tasks, catalogue),
                             (config.state, ProposedState(updated.state)), (config.todo, rendered)])
    return updated


def record_completion(root, ident, *, message=None, message_file=None, no_message=False, include_optional=False, expected_revision=None, dry_run=False, sequence=False, expected_acceptance=None, claimant=None):
    require(sum((message_file is not None, message is not None, bool(no_message))) == 1,
            'done requires one of --message, --message-file, or explicit --no-message')
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    require(type(sequence) is bool, 'sequence must be a boolean', code='invalid_arguments')
    require(expected_acceptance is None or isinstance(expected_acceptance, str) and re.fullmatch(r'[0-9a-f]{64}', expected_acceptance),
            'expected acceptance must be a SHA-256 revision', code='invalid_arguments')
    if claimant is not None:
        from .claim_state import claimant_name
        claimant_name(claimant)
    requested_ident = ident
    root = Path(root).resolve()
    from .text_input import acquire_text
    source = acquire_text(root, message_file, 'message') if message_file is not None else None
    with (nullcontext() if dry_run else state_lock(root)):
        config = Config.load(root)
        if source is not None:
            source.validate(config)
        payload = _payload(config, source.text if source else message, None, no_message)
        if sequence or not re.fullmatch(ID, ident):
            # Resolve under the same writer lock as completion, including exact
            # retries of an evidence-first receipt. Never resolve outside the lock
            # and then complete a gate from a different sequence generation.
            captured_files = snapshot(config.managed_paths())
            require(captured_files[config.config_file] == config.raw, 'configuration changed while reading; retry', code='conflict')
            require(captured_files[config.tasks] is not None and captured_files[config.state] is not None,
                    'missing catalogue or state; run queuetie init')
            captured = Tracker(root, config=config, policy=_policy(config, captured_files),
                state=decode_state(captured_files[config.state], str(config.state)),
                catalogue_text=captured_files[config.tasks].decode('utf-8'),
                _allow_pending_completion=not dry_run)
            ident = (captured.closing_gate(requested_ident) if sequence else captured.resolve_id(requested_ident))
        if expected_revision is not None:
            captured, _ = _load(root, read_only=dry_run)
            expected_revision.validate(captured, operation='done', ident=requested_ident, sequence=sequence)
        decoded = []
        if not dry_run:
            recovered = recover_completion(root, requested=ident, payload=payload, include_optional=include_optional,
                                           expected_acceptance=expected_acceptance, _decoded=decoded)
            if recovered is not None:
                return recovered
        tracker, files = _load(root, read_only=dry_run, decoded=decoded or None)
        config = tracker.config
        if not sequence:
            require(tracker.resolve_id(requested_ident) == ident, 'task alias changed while reading; retry', code='conflict')
        if sequence:
            require(tracker.closing_gate(requested_ident) == ident,
                    'sequence closing gate changed while reading; retry', code='conflict')
        if source is not None:
            source.validate(config)
        tracker.include_optional = include_optional
        require(ident in tracker.tasks, f'unknown task {ident}', code='unknown_identity', details={'task': ident})
        task = tracker.tasks[ident]
        if not task.done:
            # An exact retry of a recorded completion stays idempotent; its lease already ended.
            from .claim_state import admit
            admit(tracker, ident, claimant, operation='done')
        _require_planned(tracker, ident, operation='done')
        require(not no_message or ident not in tracker.acceptance_gates,
                'scoped gate completion requires nonblank acceptance evidence', code='invalid_arguments')
        require(expected_acceptance is None or ident in tracker.acceptance_gates,
                'expected acceptance requires a scoped gate', code='invalid_arguments')
        require(tracker.enabled(ident), f'{ident} is optional; explicitly enable optional work', code='conflict')
        blockers = {target for member in tracker.units[task.key] for target in tracker.edges[member]
                    if target not in tracker.done and target not in tracker.units[task.key]}
        require(not blockers, f'{ident} has unmet prerequisites: {", ".join(sorted(blockers))}', code='unmet_prerequisites',
                details={'task': ident, 'blockers': sorted(blockers)})
        raw = files[config.done]
        # Existing uninitialized/import fixtures may have no journal yet. Never
        # recreate one when the ledger says previous managed cycles must exist.
        journal = validate_journal(tracker, b'' if raw is None and not tracker.state.get('completions') else raw)
        from .references import require_acceptance
        require_acceptance(tracker, journal, ident)
        from .acceptance import proposal, freeze, fingerprint, require_current
        require_current(tracker, journal)
        scoped = ident in tracker.acceptance_gates
        if scoped:
            from .task_history import OMITTED_MESSAGE
            require(payload.strip() != OMITTED_MESSAGE, 'scoped gate completion requires supporting acceptance evidence', code='invalid_arguments')
        if task.done:
            entries = journal.by_task.get(ident, ())
            from .lifecycle_state import evidence_cutoff
            require(len(entries) > evidence_cutoff(tracker.state, ident) and entries[-1].payload == payload,
                    f'{ident} is already complete with different or legacy evidence; review the existing record before reopening', code='conflict')
            require(expected_acceptance is None or entries[-1].acceptance is not None and
                    entries[-1].acceptance['revision'] == expected_acceptance,
                    'acceptance request changed; review the existing cycle', code='conflict')
            state = deepcopy(tracker.state)
            if state['current'] and state['current']['task'] in tracker.done and \
                    tracker.tasks[state['current']['task']].disposition == 'planned':
                state['current'] = None
            updated = _updated(tracker, state=state)
            outputs = [(config.state, (_state_text if dry_run else _proposed_state)(updated, files)),
                       (config.todo, updated.markdown())]
            if dry_run:
                from .preview import describe
                updated.preview = describe(tracker, updated, outputs, operation='done', tasks=[ident],
                        completion={'message': payload, 'message_omitted': no_message, 'new_event': False})
                if entries[-1].acceptance is not None:
                    updated.preview['completion']['acceptance'] = deepcopy(entries[-1].acceptance)
            else:
                _publish(updated, files, outputs, operation='done')
            return updated
        event = {'cycle': uuid.uuid4().hex, 'digest': digest(payload.encode('utf-8')),
                 'recorded_at': (stamp(tracker.now) if tracker.state['schema'] >= 10 else datetime.now(timezone.utc).isoformat(timespec='seconds')), 'head': tracker.head}
        accepted = freeze(tracker, journal, ident, event) if scoped else None
        if accepted is not None:
            require(expected_acceptance is None or accepted['revision'] == expected_acceptance,
                    'acceptance scope or evidence changed; review a fresh preview', code='conflict',
                    details={'reason': 'stale_acceptance', 'task': ident})
            event['acceptance_digest'] = fingerprint(accepted)
        done_text, _ = completion_evidence(journal.text, task, payload, event['head'], cycle=event['cycle'],
                        recorded_at=event['recorded_at'], catalogue_link=config.link('tasks', 'done'),
                        done_name=config.names['done'], acceptance=accepted)
        catalogue = tracker.catalogue_text
        catalogue = catalogue[:task.checkbox_offset] + 'x' + catalogue[task.checkbox_offset + 1:]
        state = upgrade_state(tracker.state)
        updated = _finished(tracker, state, event, ident, catalogue)
        validate_journal(updated, done_text.encode('utf-8'))
        updated.markdown()  # Validate the whole proposal before even publishing intent.
        if dry_run:
            from .preview import describe
            updated.preview = describe(tracker, updated,
                    [(config.done, done_text), (config.tasks, catalogue),
                     (config.state, dumps_state(updated.state)), (config.todo, updated.markdown())],
                    operation='done', tasks=[ident],
                    completion={'message': payload, 'message_omitted': no_message, 'new_event': True})
            if accepted is not None:
                updated.preview['completion']['acceptance'] = proposal(tracker, journal, ident)
            return updated
        receipt = {'schema': 1, 'task': ident, 'event': event, 'payload': payload,
                   'before': {key: digest(files[path]) for key, path in
                              [('tasks', config.tasks), ('done', config.done), ('todo', config.todo),
                               ('config', config.config_file), ('policy', config.policy)]},
                   'after': {'tasks': digest(catalogue.encode('utf-8')), 'done': digest(done_text.encode('utf-8'))},
                   'state_sha256': state_digest(state), 'files': dict(config.names)}
        if accepted is not None:
            receipt.update(schema=2, acceptance=accepted)
        state['pending_completion'] = receipt
        _publish(updated, files, [(config.state, ProposedState(state))])
        updated.completion_cycle = event['cycle']
        return recover_completion(root, requested=ident, payload=payload, include_optional=include_optional,
                                  expected_acceptance=expected_acceptance, _prepared=updated,
                                  _decoded=[updated._files[config.state], state])
