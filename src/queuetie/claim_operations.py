"""Atomic local claim commands, exact retries and recoverable state publication."""
from __future__ import annotations

from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import re
import uuid

from .claim_state import (COMMANDS, apply_event, claimant_name, expired, hash_data, lease_seconds,
                          materialize_expiry, parse_time, projection, stamp, upgrade)
from .completion_state import digest
from .config import Config
from .errors import TaskError, require
from .operations import _load, _policy, _publish
from .state_storage import decode_state, ProposedState
from .storage import snapshot, state_lock
from .tracker import Tracker
from .validation import validate_journal


def _request(tracker, operation, ident, claimant, lease, force, reason, request_id, include_optional):
    from .disposition_state import validate_request_id
    from .disposition_transitions import normalize_reason
    from .text_input import bounded_text, CAPTURE_REASON_MAX_BYTES
    require(operation in COMMANDS, 'unknown claim operation', code='invalid_arguments')
    claimant_name(claimant)
    require(type(force) is bool and type(include_optional) is bool, 'claim switches must be booleans', code='invalid_arguments')
    require(not force or operation == 'takeover', '--force is only for takeover', code='invalid_arguments')
    require(operation != 'release' or lease is None, 'release does not accept a lease', code='invalid_arguments')
    if reason is not None: bounded_text(reason, CAPTURE_REASON_MAX_BYTES, 'claim reason')
    reason = normalize_reason(reason, required=force)
    validate_request_id(request_id)
    return dict(operation=operation, task=tracker.resolve_id(ident), claimant=claimant,
                lease_seconds=None if operation == 'release' else lease_seconds(lease), force=force,
                reason=reason, request_id=request_id, include_optional=include_optional)


def _retry(tracker, request):
    key = request['request_id']
    if key is None: return None
    from .baselines import request_ids
    for name in ('notes', 'planning_events', 'sequence_transfers'):
        require(not any(e['request_id'] == key for e in tracker.state.get(name, [])),
                'request ID belongs to another operation', code='conflict', details={'reason':'request_id_conflict'})
    require(key not in request_ids(tracker.state), 'request ID belongs to another operation', code='conflict',
            details={'reason':'request_id_conflict'})
    events = tracker.state.get('claim_events', [])
    event = next((e for e in events if e['request_id'] == key), None)
    if event is None: return None
    require(event['request'] == request, 'claim retry key is bound to different inputs', code='conflict', details={'reason':'stale_retry'})
    later = events[events.index(event)+1:]
    require(not any(e['unit'] == event['unit'] and e['operation'] != 'expire' for e in later) and
            tracker.state['claims'].get(event['unit']) == event['after'],
            'claim retry crosses a later lease decision', code='conflict', details={'reason':'stale_retry'})
    return event


def _propose(tracker, request):
    ident = request['task']
    require(ident in tracker.tasks, 'claim command requires a live task', code='unknown_identity')
    tracker.include_optional = request['include_optional']
    key = tracker.tasks[ident].key
    tasks = [i for i in tracker.units[key] if not tracker.tasks[i].done]
    old = tracker.state.get('claims', {}).get(key)
    operation = request['operation']
    if operation == 'claim':
        require(old is None, 'a retained lease already exists; inspect it and use takeover', code='conflict',
                details={'reason':'claim_conflict', **projection(tracker, ident)})
    else:
        require(old is not None, 'no retained lease for this work unit', code='conflict', details={'reason':'claim_missing'})
    if operation in ('renew', 'release'):
        require(old['claimant'] == request['claimant'], 'claim belongs to a different claimant', code='conflict', details={'reason':'claimant_mismatch'})
    if operation == 'renew':
        require(not expired(old, tracker.now), 'expired lease cannot be renewed; use takeover', code='conflict', details={'reason':'claim_expired'})
    if operation == 'takeover':
        require(expired(old, tracker.now) or request['force'] and request['reason'],
                'live takeover requires --force and a nonblank reason', code='conflict', details={'reason':'claim_conflict'})
    if operation in ('claim', 'takeover'):
        require(tasks and ident in tasks and all(tracker.status(i)['selectable'] for i in tasks),
                'claim acquisition requires planned, pending, selectable work', code='unmet_prerequisites',
                details={'reason':'claim_ineligible', 'task':ident})
        occupied = [r for unit,r in tracker.state.get('claims', {}).items() if unit != key and set(tasks).intersection(r['tasks'])]
        require(not occupied, 'another lease overlaps this unit', code='conflict', details={'reason':'claim_conflict'})
    return dict(unit=key, tasks=tasks if old is None else list(old['tasks']), before=deepcopy(old))


def _signature(tracker, request, proposal):
    old = proposal['before']
    return hash_data(dict(request=request, root=str(tracker.root), catalogue=tracker.catalogue_text,
        state=tracker.state, config=tracker.config.raw.decode('utf-8') if tracker.config.raw else None,
        paths=tracker.config.names, policy=tracker.optional_policy, head=tracker.head,
        lease_phase=None if old is None else 'expired' if expired(old, tracker.now) else 'active'))


def _event(tracker, request, proposal, *, identity=None):
    identity = identity or dict(operation_id=uuid.uuid4().hex, recorded_at=stamp(tracker.now), head=tracker.head)
    before = proposal['before']
    operation = request['operation']
    after = None
    if operation != 'release':
        if operation == 'renew':
            after = deepcopy(before)
            deadline = parse_time(before['expires_at']) + timedelta(seconds=request['lease_seconds'])
            after.update(operation_id=identity['operation_id'], expires_at=stamp(deadline))
        else:
            after = dict(claim_id=identity['operation_id'], operation_id=identity['operation_id'],
                unit=proposal['unit'], tasks=list(proposal['tasks']), claimant=request['claimant'],
                acquired_at=identity['recorded_at'], expires_at=stamp(parse_time(identity['recorded_at'])+timedelta(seconds=request['lease_seconds'])))
    return dict(operation=operation, **identity, request_id=request['request_id'], request=deepcopy(request),
                unit=proposal['unit'], tasks=list(proposal['tasks']), before=deepcopy(before), after=after,
                reason=request['reason'], cause=None, completion_evidence=False)


def _apply(tracker, files, event):
    state = upgrade(tracker, validate_journal(tracker, files[tracker.config.done]))
    if event['before'] is not None:
        materialize_expiry(state, event['before'], parse_time(event['recorded_at']), head=event['head'])
    require(state['claims'].get(event['unit']) == event['before'], 'claim changed before publication', code='conflict')
    apply_event(state['claims'], event)
    state['claim_events'].append(deepcopy(event))
    return Tracker(tracker.root, config=tracker.config, policy=(tracker.optional_policy, tracker.policy_bytes),
                   state=state, catalogue_text=tracker.catalogue_text, include_optional=tracker.include_optional,
                   _head=tracker.head, _today=tracker.today, _now=tracker.now)


def _report(tracker, event, *, already=False, recovered=False):
    ident = event['request']['task']
    return dict(operation=event['operation'], result='ok', task=ident, tasks=list(event['tasks']),
                event=deepcopy(event), changed=not already, already_applied=already, recovered=recovered,
                completion_evidence=False, **projection(tracker, ident))


def recover_claim(root, *, requested=None, count=None, include_optional=False):
    config = Config.load(root); files = snapshot(config.managed_paths())
    if files[config.state] is None: return None
    state = decode_state(files[config.state], str(config.state))
    receipt = state.get('pending_claim')
    if receipt is None: return None
    published = Tracker(root, config=config, policy=_policy(config, files), state=state,
        catalogue_text=files[config.tasks].decode('utf-8'), _allow_pending_claim=True)
    require(requested is None or requested == receipt['request'], 'another claim is pending; sync or retry the exact request', code='recovery_pending')
    require(set(receipt['inputs']) == {str(p.relative_to(published.root)) for p in files if p != config.state},
            'claim recovery paths changed', code='conflict')
    for name, expected in receipt['inputs'].items():
        path = published.root / name
        require(digest(files[path]) == expected, 'claim recovery input changed: '+name, code='conflict')
    plain = deepcopy(state); plain['pending_claim'] = None
    event = receipt['event']
    tracker = Tracker(published.root, config=config, policy=_policy(config, files), state=plain,
        catalogue_text=published.catalogue_text, include_optional=event['request']['include_optional'],
        _head=event['head'], _today=published.today, _now=parse_time(event['recorded_at']))
    tracker._files = files
    proposal = _propose(tracker, receipt['request'])
    rebuilt = _event(tracker, receipt['request'], proposal,
                     identity={k:event[k] for k in ('operation_id','recorded_at','head')})
    require(rebuilt == event, 'claim receipt differs from native command semantics')
    updated = _apply(tracker, files, event)
    _publish(updated, files, operation='claim', outputs=[(config.state, ProposedState(updated.state)), (config.todo, updated.markdown(count))])
    return updated, _report(updated, event, recovered=True)


def claim_task(root, ident, *, claimant, lease=None, force=False, reason=None, request_id=None,
               expected_revision=None, dry_run=False, include_optional=False, operation='claim'):
    """Claim, renew, release or take over one entire pending joint work unit."""
    require(type(dry_run) is bool, 'dry_run must be boolean', code='invalid_arguments')
    require(expected_revision is None or isinstance(expected_revision,str) and re.fullmatch(r'[0-9a-f]{64}',expected_revision),
            'expected_revision must be a captured SHA-256 token', code='invalid_arguments')
    root = Path(root).resolve()
    arguments = (operation, ident, claimant, lease, force, reason, request_id, include_optional)
    captured = None
    try:
        captured, files = _load(root, read_only=True)
    except TaskError as error:
        if error.code != 'recovery_pending' or dry_run: raise
    if captured is not None:
        request = _request(captured, *arguments)
        previous = _retry(captured, request)
        if previous is not None:
            report = _report(captured, previous, already=True)
            if dry_run: report.update(dry_run=True, files=[])
            return captured, report
        proposal = _propose(captured, request)
        revision = _signature(captured, request, proposal)
        require(expected_revision is None or revision == expected_revision, 'claim proposal changed since review',
                code='conflict', details={'reason':'stale_revision'})
        if dry_run:
            after = None
            if operation != 'release':
                before = proposal['before']
                deadline = (parse_time(before['expires_at']) if operation == 'renew' else captured.now) + timedelta(seconds=request['lease_seconds'])
                after = dict(unit=proposal['unit'], tasks=list(proposal['tasks']), claimant=claimant,
                    acquired_at=before['acquired_at'] if operation == 'renew' else stamp(captured.now), expires_at=stamp(deadline))
            return captured, dict(operation=operation, task=request['task'], tasks=proposal['tasks'],
                before=proposal['before'], after=after, request=deepcopy(request), claimant=claimant, lease_seconds=request['lease_seconds'],
                revision=revision, dry_run=True, can_apply=True, changed=True, event_identity_reserved=False,
                completion_evidence=False, revalidate_on_apply=True, files=[dict(path=captured.config.names['state'],changed=True),
                                                  dict(path=captured.config.names['todo'],changed=True)])
    with state_lock(root):
        tracker, files = _load(root, allow_pending=captured is None)
        request_fresh = _request(tracker, *arguments)
        if captured is None:
            recovered = recover_claim(root, requested=request_fresh, include_optional=include_optional)
            require(recovered is not None, 'another operation is pending; use sync', code='recovery_pending')
            return recovered
        require(request_fresh == request, 'claim aliases changed before locking', code='conflict', details={'reason':'stale_revision'})
        previous = _retry(tracker, request)
        if previous is not None: return tracker, _report(tracker, previous, already=True)
        proposal = _propose(tracker, request)
        require(_signature(tracker, request, proposal) == revision, 'claim proposal changed before locking',
                code='conflict', details={'reason':'stale_revision'})
        event = _event(tracker, request, proposal)
        updated = _apply(tracker, files, event)
        state = upgrade(tracker, validate_journal(tracker, files[tracker.config.done]))
        receipt = dict(schema=1, event=event, request=request,
            inputs={str(p.relative_to(root)):digest(raw) for p,raw in files.items() if p != tracker.config.state},
            state_sha256=hash_data(state))
        receipt['intent_sha256'] = hash_data(receipt)
        state['pending_claim'] = receipt
        _publish(updated, files, [(tracker.config.state, ProposedState(state))])
        result, report = recover_claim(root, requested=request, include_optional=include_optional)
        report['recovered'] = False
        return result, report


def renew_claim(root, ident, *, claimant, lease=None, reason=None, request_id=None, expected_revision=None, dry_run=False, include_optional=False):
    return claim_task(root, ident, operation='renew', claimant=claimant, lease=lease, reason=reason, request_id=request_id,
                      expected_revision=expected_revision, dry_run=dry_run, include_optional=include_optional)


def release_claim(root, ident, *, claimant, reason=None, request_id=None, expected_revision=None, dry_run=False, include_optional=False):
    return claim_task(root, ident, operation='release', claimant=claimant, reason=reason, request_id=request_id,
                      expected_revision=expected_revision, dry_run=dry_run, include_optional=include_optional)


def takeover_claim(root, ident, *, claimant, lease=None, force=False, reason=None, request_id=None, expected_revision=None, dry_run=False, include_optional=False):
    return claim_task(root, ident, operation='takeover', claimant=claimant, lease=lease, force=force, reason=reason, request_id=request_id,
                      expected_revision=expected_revision, dry_run=dry_run, include_optional=include_optional)


def add_arguments(parser, *, once, operation):
    parser.add_argument('task', metavar='ID')
    parser.add_argument('--claimant', required=True, action=once, metavar='NAME', help='cooperative claimant token; not authenticated')
    if operation != 'release': parser.add_argument('--lease', action=once, metavar='DURATION', help='positive s/m/h/d duration, default 1h; maximum 30d')
    if operation == 'takeover': parser.add_argument('--force', action='store_true', help='replace a live lease with an explicit reason')
    parser.add_argument('--reason', action=once, help='administrative reason; mandatory for forced takeover')
    parser.add_argument('--request-id', action=once, metavar='KEY')
    parser.add_argument('--expected-revision', action=once, metavar='SHA256')
    parser.add_argument('--dry-run', action='store_true')
