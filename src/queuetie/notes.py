"""Append-only progress observations, distinct from task definitions and evidence.

Notes need only one atomic state publication. An optional project-wide request
key makes an uncertain retry unambiguous; identical text alone is never a key.
"""
from __future__ import annotations

from collections import defaultdict
from contextlib import nullcontext
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import re
import uuid

from .completion_state import digest, validate_event
from .errors import TaskError, require
from .text_input import acquire_text, message_text

FIELDS = {'operation_id', 'task', 'message', 'digest', 'recorded_at', 'head',
          'request_id', 'completion_count', 'lifecycle_count', 'complete'}
REQUEST_ID = r'[A-Za-z0-9][A-Za-z0-9._:-]*'


def _request_id(value):
    require(value is None or isinstance(value, str) and re.fullmatch(REQUEST_ID, value),
            'request ID must be a nonempty ASCII token using letters, digits, dot, underscore, colon, or hyphen, starting with a letter or digit',
            code='invalid_arguments')


def validate_note_state(state, known):
    """Validate persisted identities, payloads, and structural timeline positions."""
    notes = state['notes']
    require(isinstance(notes, list), 'notes must be an append-only event list')
    seen = {e['cycle'] for rows in state['completions'].values() for e in rows}
    seen.update(e['operation_id'] for e in state['lifecycle'] if e['operation_id'] is not None)
    keys, positions = set(), {}
    transitions = defaultdict(list)
    for event in state['lifecycle']:
        for ident in event['tasks']:
            transitions[ident].append(event)
    for note in notes:
        require(isinstance(note, dict) and set(note) == FIELDS, 'invalid progress note fields')
        ident = note['task']
        require(isinstance(ident, str) and ident in known,
                'progress note references unknown task', code='unknown_identity')
        validate_event(dict(cycle=note['operation_id'], digest=note['digest'],
                            recorded_at=note['recorded_at'], head=note['head']), f'{ident}: progress note')
        require(note['operation_id'] not in seen, f'{ident}: duplicate progress note/event identity')
        seen.add(note['operation_id'])
        require(message_text(note['message'], kind='note') == note['message'],
                f'{ident}: noncanonical progress note text')
        require(digest(note['message'].encode('utf-8')) == note['digest'], f'{ident}: progress note digest mismatch')
        try:
            _request_id(note['request_id'])
        except TaskError as error:
            raise TaskError(f'{ident}: invalid recorded note request ID') from error
        key = note['request_id']
        if key is not None:
            require(key not in keys, 'duplicate progress note request ID')
            keys.add(key)
        cc, lc = note['completion_count'], note['lifecycle_count']
        require(type(cc) is int and cc >= 0 and type(lc) is int and 0 <= lc <= len(transitions[ident]),
                f'{ident}: invalid progress note history position')
        require(type(note['complete']) is bool, f'{ident}: invalid progress note checkbox snapshot')
        old_cc, old_lc = positions.get(ident, (0, 0))
        require(cc >= old_cc and lc >= old_lc, f'{ident}: progress note positions go backwards')
        positions[ident] = (cc, lc)
        # A note was appended between exactly these lifecycle transitions. Count
        # boundaries survive equal timestamps, clock rollback, and legacy dates.
        if lc:
            previous = transitions[ident][lc - 1]
            require(previous['operation'] != 'remove', f'{ident}: progress note was recorded on a removed identity')
            require(previous['completion_counts'][ident] <= cc,
                    f'{ident}: progress note precedes its captured lifecycle position')
        if lc < len(transitions[ident]):
            require(cc <= transitions[ident][lc]['completion_counts'][ident],
                    f'{ident}: progress note exceeds its captured lifecycle position')


def validate_note_history(state, journal):
    """Validate references to actual retained completions, including legacy ones."""
    if not state.get('notes'):
        return
    for note in state['notes']:
        require(note['completion_count'] <= len(journal.by_task.get(note['task'], ())),
                f'{note["task"]}: progress note refers to missing completion history')


def history_event(note):
    """Return an owned public record with an unmistakable non-completion kind."""
    return dict(operation='note', operation_id=note['operation_id'], message=note['message'],
                digest=note['digest'], request_id=note['request_id'], recorded_at=note['recorded_at'],
                head=note['head'], provenance='git' if note['head'] else 'no-git', source='task-state',
                complete_at_recording=note['complete'], completion_evidence=False)


def merge_notes(state, ident, history):
    """Interleave observations at captured completion AND lifecycle positions."""
    pending = defaultdict(list)
    for note in state.get('notes', []):
        if note['task'] == ident:
            pending[(note['completion_count'], note['lifecycle_count'])].append(history_event(note))
    if not pending:
        return history
    cc = lc = 0
    result = pending.pop((cc, lc), [])
    for event in history:
        result.append(event)
        if event['operation'] == 'done':
            cc += 1
        else:
            lc += 1
        result.extend(pending.pop((cc, lc), []))
    require(not pending, f'{ident}: progress note history position is not present in retained history')
    return result


def note_task(root, ident, *, message=None, message_file=None, request_id=None,
              expected_revision=None, dry_run=False):
    """Append one live-item observation, or replay the same explicitly keyed call.

    Without a key, every call is a new note. With one, target and normalized text
    must agree even across subsequent lifecycle changes. A keyed retry can inspect
    an already removed target, but new notes require a live identity. Optional
    policy and scheduling prerequisites do not restrict annotation.
    """
    require(isinstance(ident, str), 'note requires a task identity', code='invalid_arguments')
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    require((message is not None) + (message_file is not None) == 1,
            'note requires exactly one message or message file', code='invalid_arguments')
    _request_id(request_id)
    source = acquire_text(root, message_file, 'note') if message_file is not None else None
    payload = message_text(source.text if source else message, kind='note')
    # Delay imports to keep state validation usable while Tracker is importing.
    from .operations import _load, _updated, _publish, _proposed_state, _state_text
    from .storage import state_lock
    from .validation import validate_journal
    from .lifecycle_state import upgrade
    from .preview import describe
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        if source:
            source.validate(tracker.config)
        journal = validate_journal(tracker, files[tracker.config.done])
        if expected_revision is not None:
            expected_revision.validate(tracker, operation='note', ident=ident)
        ident = tracker.resolve_id(ident)
        from .claim_state import reserve_other_request
        reserve_other_request(tracker.state, request_id)
        planning = next((e for e in tracker.state.get('planning_events', [])
                         if request_id is not None and e['request_id'] == request_id), None)
        require(planning is None, 'request ID already belongs to a planning decision', code='conflict',
                details={'request_id': request_id,
                         'operation_id': planning['operation_id'] if planning else None})
        require(not any(request_id is not None and e['request_id'] == request_id
                        for e in tracker.state.get('sequence_transfers', [])),
                'request ID already belongs to a sequence transfer', code='conflict',
                details={'reason': 'request_id_conflict', 'request_id': request_id})
        previous = next((n for n in tracker.state.get('notes', [])
                         if request_id is not None and n['request_id'] == request_id), None)
        if previous is not None:
            require(previous['task'] == ident and previous['message'] == payload,
                    'note request ID already belongs to a different task or message', code='conflict',
                    details={'request_id': request_id, 'task': previous['task'],
                             'note_id': previous['operation_id']})
            updated, note, outputs = tracker, previous, []
        else:
            require(ident in tracker.tasks or ident in tracker.state.get('removed', {}),
                    f'unknown task {ident}', code='unknown_identity')
            require(ident in tracker.tasks, f'{ident} is removed; restore it before recording a new note', code='conflict')
            state = upgrade(tracker, journal)
            state['schema'] = max(7, state['schema'])
            state.setdefault('deferral_events', [])
            state.setdefault('notes', [])
            note = dict(operation_id=uuid.uuid4().hex, task=ident, message=payload,
                        digest=digest(payload.encode('utf-8')), request_id=request_id,
                        recorded_at=datetime.now(timezone.utc).isoformat(timespec='seconds'), head=tracker.head,
                        completion_count=len(journal.by_task.get(ident, ())),
                        lifecycle_count=sum(ident in e['tasks'] for e in state['lifecycle']),
                        complete=tracker.tasks[ident].done)
            state['notes'].append(note)
            updated = _updated(tracker, state=state)
            validate_journal(updated, files[tracker.config.done])
            outputs = [(tracker.config.state, (_state_text if dry_run else _proposed_state)(updated, files))]
        if dry_run:
            preview = describe(tracker, updated, outputs, operation='note', tasks=[ident])
            preview['note'] = dict(message=payload, request_id=request_id, new_event=previous is None,
                                   complete_at_recording=note['complete'], completion_evidence=False)
            return tracker, preview
        if outputs:
            try:
                _publish(updated, files, outputs, operation='note')
            except (TaskError, OSError) as error:
                error.details = {**getattr(error, 'details', {}), 'task': ident,
                                 'request_id': request_id, 'note_id': note['operation_id'],
                                 'recovery': ('retry the same note with the same request ID and message' if request_id
                                              else 'inspect status ID --history before retrying; an unkeyed retry creates a new note')}
                raise
        return updated, dict(operation='note', result='ok', task=ident,
                             note=history_event(note), already_recorded=previous is not None)
