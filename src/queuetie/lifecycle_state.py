"""Validated correction events and an exact, localized publication receipt."""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
import json
import re
from .completion_state import digest, upgrade_state
from .errors import TaskError, require
from .history import commit_id

EVENT_FIELDS = {'operation_id', 'operation', 'task', 'tasks', 'reason', 'recorded_at',
                'head', 'completion_counts', 'archives', 'source'}


def state_digest(state):
    value = deepcopy(state)
    value['pending_lifecycle'] = None
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))


def intent_digest(receipt):
    value = {key: item for key, item in receipt.items() if key != 'intent_sha256'}
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))


def counts(journal, identifiers):
    return {ident: len(journal.by_task.get(ident, ())) for ident in identifiers}


def upgrade(tracker, journal):
    state = upgrade_state(tracker.state)
    state['schema'] = max(5, state['schema'])
    state.setdefault('lifecycle', [])
    state.setdefault('pending_lifecycle', None)
    # Pre-correction archives have a real removal timestamp but no operation ID.
    # Preserve those facts rather than assigning a fictitious historical UUID.
    recorded = {i for event in state['lifecycle'] for i in event['tasks'] if event['operation'] == 'remove'}
    for ident, archive in sorted(state['removed'].items(), key=lambda pair: (pair[1]['removed_at'], pair[0])):
        if ident not in recorded:
            state['lifecycle'].append(dict(operation_id=None, operation='remove', task=ident, tasks=[ident],
                reason=None, recorded_at=archive['removed_at'], head=archive['at_commit'],
                completion_counts=counts(journal, [ident]), archives={ident: deepcopy(archive)}, source='archive'))
    return state


def validate_event(event, known, validate_archive):
    require(isinstance(event, dict) and set(event) == EVENT_FIELDS, 'invalid lifecycle event fields')
    op = event['operation']
    require(op in ('reopen', 'restore', 'remove'), 'invalid lifecycle operation')
    require(isinstance(event['task'], str) and event['task'] in known, 'lifecycle event references unknown task', code='unknown_identity')
    ids = event['tasks']
    require(isinstance(ids, list) and bool(ids) and all(isinstance(i, str) and i in known for i in ids)
            and len(set(ids)) == len(ids) and ids[0] == event['task'], 'invalid lifecycle targets')
    require(op != 'restore' or len(ids) == 1, 'restore records exactly one task')
    source = event['source']
    require(source in ('archive', 'recorded'), 'invalid lifecycle source')
    require((source == 'archive' and op == 'remove' and event['operation_id'] is None) or
            (source == 'recorded' and isinstance(event['operation_id'], str) and
             re.fullmatch(r'[0-9a-f]{32}', event['operation_id'])), 'invalid lifecycle operation ID')
    reason = event['reason']
    require((op == 'remove' and reason is None) or
            (op != 'remove' and isinstance(reason, str) and '\0' not in reason and
             reason == reason.strip() and (op != 'reopen' or bool(reason))), 'invalid lifecycle reason')
    stamp = event['recorded_at']
    require(isinstance(stamp, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00', stamp),
            'invalid lifecycle timestamp')
    try:
        datetime.fromisoformat(stamp)
    except ValueError as error:
        raise TaskError('invalid lifecycle timestamp') from error
    require(event['head'] is None or commit_id(event['head']), 'invalid lifecycle commit')
    require(isinstance(event['completion_counts'], dict) and set(event['completion_counts']) == set(ids) and
            all(type(n) is int and n >= 0 for n in event['completion_counts'].values()), 'invalid lifecycle completion position')
    archives = event['archives']
    require(isinstance(archives, dict) and set(archives) == (set(ids) if op == 'remove' else set()),
            'invalid lifecycle archives')
    for ident, archive in archives.items():
        validate_archive(ident, archive)
        require(archive['removed_at'] == stamp and archive['at_commit'] == event['head'], 'inconsistent lifecycle archive provenance')


def validate_state(state, known, validate_archive):
    events = state['lifecycle']
    require(isinstance(events, list), 'lifecycle must be an event list')
    seen = {e['cycle'] for rows in state['completions'].values() for e in rows}
    positions, latest = {}, {}
    for event in events:
        validate_event(event, known, validate_archive)
        oid = event['operation_id']
        if oid is not None:
            require(oid not in seen, 'duplicate lifecycle operation ID')
            seen.add(oid)
        for ident, count in event['completion_counts'].items():
            previous = latest.get(ident)
            require(count >= positions.get(ident, 0), f'{ident}: lifecycle completion positions go backwards')
            if previous and previous['operation'] == 'remove':
                require(event['operation'] == 'restore' and count == positions[ident],
                        f'{ident}: removed identity must be restored before another lifecycle event')
            else:
                require(event['operation'] != 'restore', f'{ident}: restore has no preceding removal')
            positions[ident], latest[ident] = count, event
    for ident, event in latest.items():
        archived = state['removed'].get(ident)
        require((event['operation'] == 'remove') == (archived is not None), f'{ident}: lifecycle and archive disagree')
        if archived is not None:
            require(event['archives'][ident] == archived, f'{ident}: live removal archive differs from its history')
    require(set(state['removed']) <= set(latest), 'removal archive has no lifecycle history')
    pending = state['pending_lifecycle']
    if pending is None:
        return
    require(not state.get('pending_completion') and not state.get('pending_removal'), 'conflicting publication receipts', code='conflict')
    fields = {'schema', 'event', 'edits', 'before', 'after_tasks', 'state_sha256', 'files', 'intent_sha256'}
    require(isinstance(pending, dict) and set(pending) == fields and type(pending['schema']) is int and pending['schema'] == 1,
            'invalid pending lifecycle receipt')
    require(isinstance(pending['intent_sha256'], str) and pending['intent_sha256'] == intent_digest(pending),
            'pending lifecycle intent digest mismatch; reconcile the original receipt')
    validate_event(pending['event'], known, validate_archive)
    require(pending['event']['operation'] in ('reopen', 'restore') and pending['event']['operation_id'] not in seen,
            'invalid pending lifecycle event')
    before = pending['before']
    require(isinstance(before, dict) and set(before) == {'tasks', 'done', 'todo', 'config', 'policy'},
            'invalid lifecycle input identities')
    for key, value in before.items():
        require((value is None and key in ('config', 'policy', 'todo')) or
                isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value), 'invalid lifecycle input digest')
    for key in ('state_sha256', 'after_tasks'):
        require(isinstance(pending[key], str) and re.fullmatch(r'[0-9a-f]{64}', pending[key]), 'invalid lifecycle output digest')
    require(isinstance(pending['files'], dict) and set(pending['files']) == {'tasks', 'todo', 'done', 'state', 'policy'}
            and all(isinstance(v, str) for v in pending['files'].values()), 'invalid lifecycle path bindings')
    edits = pending['edits']
    require(isinstance(edits, list) and bool(edits), 'invalid lifecycle edits')
    end = -1
    for edit in edits:
        require(isinstance(edit, dict) and set(edit) == {'start', 'before', 'after'} and
                type(edit['start']) is int and edit['start'] >= end and
                all(isinstance(edit[k], str) and bool(edit[k]) for k in ('before', 'after')), 'invalid lifecycle edit')
        end = edit['start'] + len(edit['before'])
    require(state_digest(state) == pending['state_sha256'], 'state changed after interrupted lifecycle operation; reconcile without overwriting history', code='conflict')


def evidence_cutoff(state, ident):
    """Older evidence cannot certify a manually rechecked, explicitly reopened task."""
    return max((e['completion_counts'][ident] for e in state.get('lifecycle', [])
                if e['operation'] == 'reopen' and ident in e['tasks']), default=0)


def evidence_cutoffs(state):
    """Compute all reopening boundaries once for whole-project evidence checks."""
    result = {}
    for event in state.get('lifecycle', []):
        if event['operation'] == 'reopen':
            for ident, count in event['completion_counts'].items():
                result[ident] = max(result.get(ident, 0), count)
    return result
