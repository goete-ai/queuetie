"""Small completion-cycle ledger and validated, explicit publication receipts."""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import re
from .catalogue import ID
from .errors import TaskError, require
from .history import commit_id


def digest(raw: bytes | None) -> str | None:
    return None if raw is None else hashlib.sha256(raw).hexdigest()


def state_digest(state: dict) -> str:
    value = deepcopy(state)
    value['pending_completion'] = None
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))


def upgrade_state(state: dict) -> dict:
    value = deepcopy(state)
    value.update(schema=max(4, value['schema']))
    value.setdefault('removed', {})
    value.setdefault('pending_removal', None)
    value.setdefault('completions', {})
    value.setdefault('pending_completion', None)
    return value


def validate_event(event: dict, name: str) -> None:
    fields = {'cycle', 'digest', 'recorded_at', 'head'}
    require(isinstance(event, dict) and set(event) in (fields, fields | {'acceptance_digest'}),
            f'{name}: invalid completion event fields')
    require(isinstance(event['cycle'], str) and re.fullmatch(r'[0-9a-f]{32}', event['cycle']),
            f'{name}: invalid completion cycle')
    require(isinstance(event['digest'], str) and re.fullmatch(r'[0-9a-f]{64}', event['digest']),
            f'{name}: invalid completion digest')
    stamp = event['recorded_at']
    try:
        require(isinstance(stamp, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00', stamp),
                f'{name}: invalid completion timestamp')
        datetime.fromisoformat(stamp)
    except ValueError as error:
        raise TaskError(f'{name}: invalid completion timestamp') from error
    require(event['head'] is None or commit_id(event['head']), f'{name}: invalid completion commit')
    if 'acceptance_digest' in event:
        require(isinstance(event['acceptance_digest'], str) and re.fullmatch(r'[0-9a-f]{64}', event['acceptance_digest']),
                f'{name}: invalid acceptance digest')


def validate_completion_state(state: dict, known: set[str]) -> None:
    events = state['completions']
    require(isinstance(events, dict), 'completions must be an object')
    seen = set()
    for ident, history in events.items():
        require(isinstance(ident, str) and ident in known, f'completion history references unknown task {ident}', code='unknown_identity')
        require(isinstance(history, list) and bool(history), f'{ident}: completion history must be nonempty')
        for event in history:
            validate_event(event, ident)
            require(event['cycle'] not in seen, f'{ident}: duplicate completion cycle')
            seen.add(event['cycle'])
    pending = state['pending_completion']
    if pending is None:
        return
    fields = {'schema', 'task', 'event', 'payload', 'before', 'after', 'state_sha256', 'files'}
    require(isinstance(pending, dict) and type(pending.get('schema')) is int and
            (pending['schema'] == 1 and set(pending) == fields or
             pending['schema'] == 2 and set(pending) == fields | {'acceptance'}), 'invalid pending completion receipt')
    require(not state.get('pending_removal') and not state.get('pending_lifecycle'), 'conflicting pending completion and removal receipts', code='conflict')
    ident = pending['task']
    require(isinstance(ident, str) and ident in known and ident not in state.get('removed', {}),
            'pending completion references unknown or removed task')
    validate_event(pending['event'], ident)
    if pending['schema'] == 2:
        from .acceptance import fingerprint, validate_snapshot
        validate_snapshot(pending['acceptance'])
        require(pending['acceptance']['scope']['gate'] == ident and
                {**pending['acceptance']['event'], 'acceptance_digest': fingerprint(pending['acceptance'])} == pending['event'],
                'completion receipt acceptance differs from its event')
    else:
        require('acceptance_digest' not in pending['event'], 'legacy receipt cannot contain scoped acceptance')
    require(pending['event']['cycle'] not in seen, f'{ident}: pending cycle is already recorded')
    payload = pending['payload']
    require(isinstance(payload, str) and payload.strip() and '\0' not in payload,
            f'{ident}: invalid pending completion payload')
    require(digest(payload.encode('utf-8')) == pending['event']['digest'],
            f'{ident}: pending completion payload digest mismatch')
    for side, keys in [('before', {'tasks', 'done', 'todo', 'config', 'policy'}), ('after', {'tasks', 'done'})]:
        value = pending[side]
        require(isinstance(value, dict) and set(value) == keys, f'{ident}: invalid completion {side} identities')
        for key, value in value.items():
            require((value is None and side == 'before' and key != 'tasks') or
                    isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value),
                    f'{ident}: invalid completion {side} {key} hash')
    require(isinstance(pending['files'], dict) and set(pending['files']) == {'tasks', 'todo', 'done', 'state', 'policy'}
            and all(isinstance(v,str) for v in pending['files'].values()), f'{ident}: invalid completion path bindings')
    require(isinstance(pending['state_sha256'], str) and re.fullmatch(r'[0-9a-f]{64}', pending['state_sha256']),
            f'{ident}: invalid completion state hash')
    require(state_digest(state) == pending['state_sha256'],
            f'{ident}: state changed after interrupted completion; reconcile without overwriting history', code='conflict')
