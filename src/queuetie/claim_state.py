"""Retained cooperative leases and their append-only administrative history."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone, timedelta
import hashlib
import json
import re

from .catalogue import ID
from .errors import TaskError, require

TOKEN = r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}'
COMMANDS = ('claim', 'renew', 'release', 'takeover')
LEASE_FIELDS = {'claim_id', 'operation_id', 'unit', 'tasks', 'claimant', 'acquired_at', 'expires_at'}
EVENT_FIELDS = {'operation', 'operation_id', 'recorded_at', 'head', 'request_id', 'request',
                'unit', 'tasks', 'before', 'after', 'reason', 'cause', 'completion_evidence'}


def hash_data(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()


def hex_id(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{32}', value)


def parse_time(value):
    require(isinstance(value, str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00', value),
            'invalid claim UTC timestamp')
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        require(False, 'invalid claim UTC timestamp')


def stamp(value):
    require(type(value) is datetime and value.tzinfo is not None and value.utcoffset() == timedelta(0),
            'lease clock must return an aware UTC datetime')
    return value.astimezone(timezone.utc).isoformat(timespec='seconds')


def claimant_name(value, *, code='invalid_arguments'):
    require(isinstance(value, str) and re.fullmatch(TOKEN, value), 'claimant must be an ASCII token of 1 to 128 characters', code=code)
    return value


def lease_seconds(value):
    if value is None:
        return 3600
    require(isinstance(value, str) and re.fullmatch(r'[1-9][0-9]{0,7}[smhd]', value),
            'lease must be a positive duration such as 30s, 15m, 1h or 1d', code='invalid_arguments')
    seconds = int(value[:-1]) * {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}[value[-1]]
    require(seconds <= 30 * 86400, 'lease must not exceed 30 days', code='invalid_arguments')
    return seconds


def upgrade(tracker, journal):
    from .sequence_transfer_state import upgrade as previous
    state = previous(tracker, journal)
    state['schema'] = max(10, state['schema'])
    state.setdefault('claims', {})
    state.setdefault('claim_events', [])
    state.setdefault('pending_claim', None)
    return state


def expired(lease, now):
    return parse_time(lease['expires_at']) <= now


def expiry_event(lease, *, head=None):
    return dict(operation='expire', operation_id=hash_data(['expire', lease['operation_id'], lease['expires_at']])[:32],
                recorded_at=lease['expires_at'], head=head, request_id=None, request=None,
                unit=lease['unit'], tasks=list(lease['tasks']), before=deepcopy(lease), after=deepcopy(lease),
                reason=None, cause=None, completion_evidence=False)


def materialize_expiry(state, lease, now, *, head=None):
    event = expiry_event(lease, head=head)
    if expired(lease, now) and not any(e['operation_id'] == event['operation_id'] for e in state['claim_events']):
        state['claim_events'].append(event)


def end_for_tasks(state, targets, *, cause, identity):
    """Native completion/withdrawal/retirement share their existing intent owner."""
    if not state.get('claims'):
        return state
    state = deepcopy(state)
    now = parse_time(identity['recorded_at'])
    for unit, lease in list(state['claims'].items()):
        if not set(targets).intersection(lease['tasks']):
            continue
        materialize_expiry(state, lease, now, head=identity['head'])
        event = dict(operation='end', operation_id=hash_data(['end', identity['operation_id'], lease['operation_id']])[:32],
                     recorded_at=identity['recorded_at'], head=identity['head'], request_id=None, request=None,
                     unit=unit, tasks=list(lease['tasks']), before=deepcopy(lease), after=None,
                     reason=cause, cause=dict(operation=cause, operation_id=identity['operation_id']), completion_evidence=False)
        state['claim_events'].append(event)
        del state['claims'][unit]
    return state


def claim_for(tracker, ident):
    for lease in tracker.state.get('claims', {}).values():
        # A partially completed joint unit retains one indivisible lease until
        # the first completion explicitly ends it. No completed work is acquired.
        if ident in lease['tasks']:
            return lease
    return None


def admit(tracker, ident, claimant, *, operation):
    """Opt-in claim-aware admission (45.04): refuse another claimant's live lease.

    Called under the native writer lock with the generation being changed, so a
    lease taken or renewed after an earlier review is seen here. The caller's own
    live lease, an expired lease and unclaimed work are admitted; nothing is
    acquired, renewed, released or taken over by this check.
    """
    if claimant is None:
        return
    task = tracker.tasks[ident]
    for member in tracker.units[task.key]:
        lease = claim_for(tracker, member)
        if lease is None or expired(lease, tracker.now) or lease['claimant'] == claimant:
            continue
        raise TaskError(
            f'{ident} is claimed by {lease["claimant"]} until {lease["expires_at"]}; {operation} as {claimant} '
            'is refused (claim it after expiry, or ask for an explicit takeover)',
            code='conflict', details={'reason': 'claimed_by_other', 'publication': 'not-started', 'recovery': 'none',
                                      'operation': operation, 'task': ident, 'claimant': claimant,
                                      'claim': dict(deepcopy(lease), status='active', reclaimable=False)})


def projection(tracker, ident):
    lease = claim_for(tracker, ident)
    if lease is None:
        return {}
    is_expired = expired(lease, tracker.now)
    return {'claim': dict(deepcopy(lease), status='expired' if is_expired else 'active', reclaimable=is_expired)}


def history(tracker, ident):
    rows = [deepcopy(e) for e in tracker.state.get('claim_events', []) if ident in e['tasks']]
    lease = claim_for(tracker, ident)
    if lease is not None and expired(lease, tracker.now):
        event = expiry_event(lease)
        if not any(e['operation_id'] == event['operation_id'] for e in rows):
            rows.append(dict(event, source='lease-clock'))
    return {'claim_history': rows} if rows else {}


def validate_request(value, known):
    from .disposition_state import validate_request_id
    from .disposition_transitions import normalize_reason
    fields = {'operation', 'task', 'claimant', 'lease_seconds', 'force', 'reason', 'request_id', 'include_optional'}
    require(isinstance(value, dict) and set(value) == fields, 'invalid claim request fields')
    require(value['operation'] in COMMANDS and isinstance(value['task'],str) and value['task'] in known, 'invalid claim request identity')
    claimant_name(value['claimant'], code='invalid_data')
    require(type(value['force']) is bool and type(value['include_optional']) is bool, 'invalid claim request switches')
    require(value['lease_seconds'] is None if value['operation'] == 'release' else
            type(value['lease_seconds']) is int and 0 < value['lease_seconds'] <= 30 * 86400, 'invalid claim lease duration')
    require(not value['force'] or value['operation'] == 'takeover' and value['reason'] is not None,
            'forced takeover requires a reason')
    require(normalize_reason(value['reason']) == value['reason'], 'noncanonical claim reason')
    validate_request_id(value['request_id'], code='invalid_data')


def validate_lease(value, known):
    require(isinstance(value, dict) and set(value) == LEASE_FIELDS, 'invalid lease fields')
    require(hex_id(value['claim_id']) and hex_id(value['operation_id']) and
            isinstance(value['unit'], str) and bool(value['unit']), 'invalid lease identity')
    ids = value['tasks']
    require(isinstance(ids, list) and bool(ids) and all(isinstance(i, str) and re.fullmatch(ID, i) and i in known for i in ids) and
            len(ids) == len(set(ids)), 'invalid lease members')
    claimant_name(value['claimant'], code='invalid_data')
    require(parse_time(value['acquired_at']) < parse_time(value['expires_at']), 'lease must expire after acquisition')


def apply_event(claims, event):
    if event['after'] is None:
        claims.pop(event['unit'], None)
    else:
        claims[event['unit']] = deepcopy(event['after'])


def validate_event(event, known):
    from .history import commit_id
    require(isinstance(event, dict) and set(event) == EVENT_FIELDS and event['completion_evidence'] is False,
            'invalid claim event fields or completion evidence')
    operation, before, after = event['operation'], event['before'], event['after']
    require(operation in (*COMMANDS, 'expire', 'end') and hex_id(event['operation_id']), 'invalid claim event identity')
    now = parse_time(event['recorded_at'])
    require(event['head'] is None or commit_id(event['head']), 'invalid claim event commit')
    for lease in (before, after):
        if lease is not None:
            validate_lease(lease, known)
            require(lease['unit'] == event['unit'] and lease['tasks'] == event['tasks'], 'claim event members differ from lease')
    require(before is not None or after is not None, 'empty claim event')
    if operation in COMMANDS:
        request = event['request']
        validate_request(request, known)
        require(request['operation'] == operation and request['request_id'] == event['request_id'] and
                request['reason'] == event['reason'] and request['task'] in event['tasks'] and event['cause'] is None,
                'claim request differs from event')
        if operation == 'claim':
            require(before is None, 'claim cannot replace a retained lease')
        else:
            require(before is not None, 'claim command requires a prior lease')
        if operation in ('release', 'renew'):
            require(before['claimant'] == request['claimant'], 'claimant mismatch in retained command')
        if operation == 'renew':
            require(not expired(before, now) and after is not None and
                    {k:after[k] for k in ('claim_id', 'unit', 'tasks', 'claimant', 'acquired_at')} ==
                    {k:before[k] for k in ('claim_id', 'unit', 'tasks', 'claimant', 'acquired_at')} and
                    parse_time(after['expires_at']) == parse_time(before['expires_at']) + timedelta(seconds=request['lease_seconds']),
                    'renewal must extend a live lease')
        elif operation == 'release':
            require(after is None, 'release must end its lease')
        else:
            if operation == 'takeover':
                require(expired(before, now) or request['force'] and bool(request['reason']), 'live takeover needs explicit force and reason')
            require(after is not None and after['claim_id'] == event['operation_id'] and
                    after['claimant'] == request['claimant'] and after['acquired_at'] == event['recorded_at'] and
                    parse_time(after['expires_at']) == now + timedelta(seconds=request['lease_seconds']), 'invalid acquired lease')
        require(after is None or after['operation_id'] == event['operation_id'], 'lease event association differs')
    else:
        require(event['request'] is None and event['request_id'] is None, 'automatic claim event cannot reserve a request key')
        if operation == 'expire':
            require(before == after and now == parse_time(before['expires_at']) and event['cause'] is None and
                    event['reason'] is None and event['operation_id'] == expiry_event(before)['operation_id'], 'invalid expiry event')
        else:
            cause = event['cause']
            require(before is not None and after is None and isinstance(cause, dict) and
                    set(cause) == {'operation', 'operation_id'} and cause['operation'] in ('done', 'withdraw', 'remove') and
                    hex_id(cause['operation_id']) and event['reason'] == cause['operation'] and
                    event['operation_id'] == hash_data(['end', cause['operation_id'], before['operation_id']])[:32], 'invalid claim termination')


def validate_state(state, known):
    require(isinstance(state['claims'], dict) and isinstance(state['claim_events'], list), 'invalid claim state')
    claims, seen, keys = {}, {e['cycle'] for rows in state.get('completions', {}).values() for e in rows}, set()
    seen.update(e['operation_id'] for e in state.get('lifecycle', []) if e['operation_id'] is not None)
    for name in ('notes', 'planning_events', 'sequence_transfers'):
        keys.update(e['request_id'] for e in state.get(name, []) if e['request_id'] is not None)
        seen.update(e['operation_id'] for e in state.get(name, []))
    for event in state['claim_events']:
        validate_event(event, known)
        require(event['operation_id'] not in seen, 'duplicate claim event identity')
        seen.add(event['operation_id'])
        key = event['request_id']
        require(key is None or key not in keys, 'duplicate project request ID in claims')
        if key is not None: keys.add(key)
        require(claims.get(event['unit']) == event['before'], 'noncontiguous claim history')
        apply_event(claims, event)
    require(claims == state['claims'], 'claims differ from retained history')
    occupied = set()
    for lease in claims.values():
        require(not occupied.intersection(lease['tasks']), 'overlapping task leases')
        occupied.update(lease['tasks'])
    pending = state['pending_claim']
    if pending is not None:
        require(isinstance(pending, dict) and set(pending) == {'schema', 'event', 'request', 'inputs', 'state_sha256', 'intent_sha256'} and
                pending['schema'] == 1, 'invalid pending claim receipt')
        require(not any(state.get('pending_' + n) for n in ('completion','removal','lifecycle','planning','transfer')),
                'conflicting claim publication receipts', code='conflict')
        validate_event(pending['event'], known)
        require(pending['event']['operation'] in COMMANDS, 'only explicit commands may own a pending claim')
        require(pending['request'] == pending['event']['request'] and pending['event']['operation_id'] not in seen and
                (pending['request']['request_id'] is None or pending['request']['request_id'] not in keys), 'pending claim event/request conflict')
        require(isinstance(pending['inputs'], dict) and all(isinstance(k,str) and
                (v is None or isinstance(v,str) and re.fullmatch(r'[0-9a-f]{64}',v)) for k,v in pending['inputs'].items()), 'invalid claim input identities')
        require(hash_data({k:v for k,v in pending.items() if k!='intent_sha256'}) == pending['intent_sha256'], 'claim intent digest mismatch')
        value = deepcopy(state); value['pending_claim'] = None
        require(hash_data(value) == pending['state_sha256'], 'state changed after interrupted claim', code='conflict')


def validate_current(tracker):
    for lease in tracker.state.get('claims', {}).values():
        require(all(i in tracker.tasks and tracker.tasks[i].disposition == 'planned' and not tracker.tasks[i].done
                    for i in lease['tasks']), 'claimed work must remain live, planned and pending', code='conflict')
        key = tracker.tasks[lease['tasks'][0]].key
        require(key == lease['unit'] and [i for i in tracker.units[key] if not tracker.tasks[i].done] == lease['tasks'],
                'release a joint lease before changing its membership', code='conflict')


def reserve_other_request(state, key):
    if key is not None:
        require(not any(e['request_id'] == key for e in state.get('claim_events', [])),
                'request ID belongs to a claim command', code='conflict', details={'reason':'request_id_conflict'})
        from .baselines import request_ids
        require(key not in request_ids(state), 'request ID belongs to a review baseline', code='conflict',
                details={'reason':'request_id_conflict'})


def validate_endings(state):
    """Claim endings must name retained native actions, not invented completions."""
    for event in state.get('claim_events', []):
        if event['operation'] != 'end': continue
        cause = event['cause']; ident = cause['operation_id']; targets = []
        if cause['operation'] == 'done':
            sources = [(task,e) for task,rows in state.get('completions', {}).items() for e in rows if e['cycle'] == ident]
            source = sources[0][1] if sources else None
            targets = [task for task,_ in sources]
        elif cause['operation'] == 'remove':
            source = next((e for e in state.get('lifecycle', []) if e['operation_id'] == ident and e['operation'] == 'remove'),None)
            if source: targets = source['tasks']
        else:
            source = next((e for e in state.get('planning_events', []) if e['operation_id'] == ident),None)
            if source:
                changes = source['changes']
            else:
                source = next((e for e in state.get('sequence_transfers', []) if e['operation_id'] == ident),None)
                changes = source.get('composition', {}).get('planning_changes', {}) if source else {}
            targets = [i for i,c in changes.items() if c['changed'] and c['after'] != 'planned']
        require(source is not None and set(targets).intersection(event['tasks']) and
                source['recorded_at'] == event['recorded_at'] and source['head'] == event['head'],
                'claim ending differs from its native lifecycle evidence')
