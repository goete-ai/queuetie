"""Internal ordinary membership proposals over one captured catalogue.

25.02 owns this provider-free engine. Gate/lifecycle action application and public
command adapters remain later work; requests needing those actions fail closed.
No proposal allocates identities or mutates the caller's tracker/request.
"""
from __future__ import annotations

from copy import copy, deepcopy
from dataclasses import replace
import json
import re

from .errors import TaskError, require
from .sequences import SEQUENCE_ID

ACTIONS = ('acknowledge_gates', 'reopen', 'clear_selection', 'cancel_deferrals')
REQUEST_FIELDS = frozenset({'targets', 'source', 'destination', 'position', 'reason',
                            'actions', 'planning', 'request_id', 'include_optional'})
INVALID = frozenset({'invalid_request', 'duplicate_target', 'invalid_source',
                     'invalid_destination', 'invalid_position', 'invalid_actions',
                     'duplicate_action', 'invalid_reason', 'reason_required',
                     'invalid_request_id'})


def fail(reason, message=None, **details):
    code = ('invalid_arguments' if reason in INVALID else
            'unknown_identity' if reason == 'unknown_identity' else
            'unmet_prerequisites' if reason in {'optional_dependency', 'incoming_commitment'} else
            'invalid_data' if reason in {'invalid_data', 'dependency_cycle', 'duplicate_membership'} else
            'recovery_pending' if reason == 'recovery_pending' else 'conflict')
    raise TaskError(message or 'sequence transfer: ' + reason.replace('_', ' '), code=code,
                    details={'reason': reason, **details})


def reason_text(value, *, required=False):
    if value is None:
        if required:
            fail('reason_required')
        return None
    if not isinstance(value, str) or '\0' in value or any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        fail('invalid_reason')
    if not value.strip():
        fail('reason_required' if required else 'invalid_reason')
    return value.strip()


def normalize_request(request, resolve, sequence):
    """One shape boundary, also used to validate retained canonical intent.

    Resolution callbacks distinguish captured live references from historical
    canonical references without teaching the request format about storage.
    """
    if not isinstance(request, dict) or set(request) - (REQUEST_FIELDS | {'expected_revision'}):
        fail('invalid_request')
    def ids(values, *, empty=False, duplicate='duplicate_target', invalid='invalid_request'):
        if not isinstance(values, list) or not empty and not values or any(not isinstance(v, str) for v in values):
            fail(invalid)
        result = [resolve(v) for v in values]
        if len(result) != len(set(result)):
            fail(duplicate)
        return result
    targets = ids(request.get('targets'))
    source = request.get('source')
    if not isinstance(source, dict):
        fail('invalid_source')
    sources = {}
    for raw, value in source.items():
        ident = resolve(raw)
        if ident in sources:
            fail('invalid_source')
        if value is not None:
            if (not isinstance(value, dict) or set(value) != {'sequence', 'position'} or
                    not isinstance(value['sequence'], str) or not re.fullmatch(SEQUENCE_ID, value['sequence']) or
                    type(value['position']) is not int or value['position'] < 0):
                fail('invalid_source')
            sequence(value['sequence'])
        sources[ident] = deepcopy(value)
    if set(sources) != set(targets):
        fail('invalid_source')
    if 'destination' not in request:
        fail('invalid_destination')
    destination = request['destination']
    if destination is not None:
        if not isinstance(destination, str) or not re.fullmatch(SEQUENCE_ID, destination):
            fail('invalid_destination')
        sequence(destination)
    if 'position' not in request:
        fail('invalid_position')
    position = request['position']
    if (position is not None if destination is None else type(position) is not int or position < 0):
        fail('invalid_position')
    actions = request.get('actions')
    actions = {} if actions is None else actions
    if not isinstance(actions, dict) or set(actions) - set(ACTIONS):
        fail('invalid_actions')
    actions = {key: sorted(ids(actions.get(key, []), empty=True, duplicate='duplicate_action',
                               invalid='invalid_actions')) for key in ACTIONS}
    companion = request.get('planning')
    if companion is not None:
        if (not isinstance(companion, dict) or set(companion) - {'targets', 'disposition', 'reason'} or
                companion.get('disposition') not in ('planned', 'unplanned', 'rejected')):
            fail('invalid_request')
        companion = dict(targets=ids(companion.get('targets')), disposition=companion['disposition'],
                         reason=reason_text(companion.get('reason'), required=True))
    key = request.get('request_id')
    if key is not None and (not isinstance(key, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]*', key)):
        fail('invalid_request_id')
    optional = request.get('include_optional', False)
    if type(optional) is not bool:
        fail('invalid_request')
    revision = request.get('expected_revision')
    if revision is not None and (not isinstance(revision, str) or not re.fullmatch(r'[0-9a-f]{64}', revision)):
        fail('invalid_request', 'expected_revision must be a captured 64-character lowercase SHA-256 token')
    return dict(targets=targets, source=sources, destination=destination, position=position,
                reason=reason_text(request.get('reason')), actions=actions, planning=companion,
                request_id=key, include_optional=optional)


def canonical_request(tracker, request):
    def resolve(value):
        if not isinstance(value, str):
            fail('invalid_request')
        ident = tracker.aliases.get(value, value)
        if ident in tracker.state.get('removed', {}):
            fail('retired_target', task=ident)
        if ident not in tracker.tasks:
            fail('unknown_identity', kind='task', value=value)
        return ident
    def sequence(name):
        if name not in tracker.sequences:
            fail('unknown_identity', kind='sequence', value=name)
    result = normalize_request(request, resolve, sequence)
    for ident in result['targets']:
        if tracker.tasks[ident].gate:
            fail('gate_target', task=ident)
    return result


def membership(tracker, ident):
    name = tracker.sequence_membership.get(ident)
    return None if name is None else dict(sequence=name, position=tracker.sequences[name].items.index(ident))


def affected_sequences(request):
    return set([request['destination']] if request['destination'] is not None else []).union(
        value['sequence'] for value in request['source'].values() if value is not None)


def membership_lists(before, request):
    """Exact ordered extraction/insertion; positions always address original lists."""
    targets = request['targets']
    after = {name: [i for i in items if i not in targets] for name, items in before.items()}
    destination, position = request['destination'], request['position']
    if destination is not None:
        retained = after[destination]
        if position > len(retained):
            fail('invalid_position', maximum=len(retained), position=position)
        after[destination] = retained[:position] + list(targets) + retained[position:]
    return after


def gate_contexts(tracker):
    return {ident: dict(
                group_members=[i for i, peer in tracker.tasks.items() if not peer.gate and peer.group == task.group
                               and peer.disposition == 'planned'],
                closing_sequences={name: list(s.items[:-1]) for name, s in tracker.sequences.items()
                                   if s.items and s.items[-1] == ident})
            for ident, task in tracker.tasks.items() if task.gate}


def _propose(tracker, request):
    """Normalize elsewhere, then use this exact path for review/apply/recovery."""
    from .disposition_transitions import _view, _closure
    from .impact import effective_dependencies
    from .lifecycle import _apply
    from .operations import _updated

    # Evaluation policy belongs to this request, without mutating its snapshot.
    tracker = copy(tracker)
    tracker.include_optional = request['include_optional']
    targets = request['targets']
    for ident in targets:
        actual = membership(tracker, ident)
        if actual != request['source'][ident]:
            fail('stale_source', task=ident, expected=request['source'][ident], actual=actual)
        members = tracker.units[tracker.tasks[ident].key]
        if not set(members) <= set(targets):
            fail('partial_unit', task=ident, members=list(members))
        if request['destination'] is not None:
            if len(members) > 1:
                fail('joint_unit_sequence', task=ident)
            if tracker.tasks[ident].disposition != 'planned' and request['planning'] is None:
                fail('planning_required', task=ident)

    names = affected_sequences(request)
    before = {name: list(s.items) for name, s in tracker.sequences.items() if name in names}
    after = membership_lists(before, request)
    sequences = {name: replace(s, items=tuple(after[name])) if name in after else s
                 for name, s in tracker.sequences.items()}
    for name, items in before.items():
        if items and tracker.tasks[items[-1]].gate and (not after[name] or after[name][-1] != items[-1]):
            fail('closing_gate_position', sequence=name, gate=items[-1])
    # No implicit promotion, even with a future companion request. Its application
    # is deliberately not implemented by this membership-only writer.
    if request['planning'] is not None:
        fail('reconciliation_required', 'companion planning is not part of the ordinary transfer engine',
             unsupported_planning=True, publication='not-started')
    for name, sequence in sequences.items():
        for earlier, later in zip(sequence.items, sequence.items[1:]):
            if (tracker.tasks[earlier].group in tracker.optional_groups and
                    tracker.tasks[later].group not in tracker.optional_groups):
                fail('optional_dependency', task=later, prerequisite=earlier)
    try:
        staged = _view(tracker, sequences=sequences, check_completion=False)
    except TaskError as error:
        # The input graph was valid and all unit/optional/membership boundaries
        # have been checked. Only the newly combined adjacency can introduce a cycle.
        if error.code == 'invalid_data':
            fail('dependency_cycle', str(error))
        raise
    staged.sequence_membership = {ident: name for name, s in sequences.items() for ident in s.items}
    required = {key: [] for key in ACTIONS}
    old_gates, new_gates = gate_contexts(tracker), gate_contexts(staged)
    gates = {ident: dict(before=old_gates[ident], after=new_gates[ident]) for ident in old_gates
             if old_gates[ident] != new_gates[ident]}
    required['acknowledge_gates'] = sorted(gates)
    roots = {i for i in gates if i in tracker.done}
    dependency_changes = {}
    for ident in tracker.tasks:
        old, new = effective_dependencies(tracker, ident), effective_dependencies(staged, ident)
        if old != new:
            dependency_changes[ident] = dict(before=old, after=new)
            if ident in tracker.done and any(e['prerequisite'] not in tracker.done for e in new):
                roots.add(ident)
    for sequence in sequences.values():
        pending = False
        for ident in sequence.items:
            if pending and ident in tracker.done:
                roots.add(ident)
            pending = pending or ident not in tracker.done
    required['reopen'] = sorted(_closure(tracker, staged, roots))
    active = tracker.active()
    if active and (active['task'] in required['reopen'] or staged.blockers(staged.tasks[active['task']].key)):
        required['clear_selection'] = [active['task']]
    missing = {key: sorted(set(required[key]) - set(request['actions'][key])) for key in ACTIONS}
    extra = {key: sorted(set(request['actions'][key]) - set(required[key])) for key in ACTIONS}
    # 25.03/25.04 own exact affected-action application. Even fully consented
    # effects remain inadmissible here; do not accidentally implement a cascade.
    can_apply = not any(required.values()) and not any(request['actions'].values())
    edits = []
    for name, sequence in tracker.sequences.items():
        if name in after and before[name] != after[name]:
            edits.append(dict(start=sequence.metadata_start,
                              before=tracker.catalogue_text[sequence.metadata_start:sequence.metadata_end],
                              after=json.dumps({'items': after[name]}, ensure_ascii=True)))
    edits.sort(key=lambda edit: edit['start'])
    text = _apply(tracker.catalogue_text, edits)
    updated = _updated(tracker, catalogue=text) if can_apply else None
    memberships = {i: dict(before=membership(tracker, i), after=membership(staged, i)) for i in targets}
    changed_targets = [i for i in targets if memberships[i]['before'] != memberships[i]['after']]
    return dict(request=deepcopy(request), targets=list(targets), memberships=memberships,
                sequences={name: dict(before=before[name], after=after[name]) for name in before},
                changed_targets=changed_targets, unchanged_targets=[i for i in targets if i not in changed_targets],
                gates=gates, dependency_changes=dependency_changes,
                required_actions=required, missing_actions=missing, unexpected_actions=extra,
                unsupported_actions=deepcopy(request['actions']),
                changed=bool(edits), can_apply=can_apply, edits=edits, catalogue=text, tracker=updated)


def propose_transfer(tracker, request):
    """Detached, provider-free membership preview (not the future public CLI)."""
    # Explicit review tokens have the same semantics on both preview entrypoints.
    # Import lazily to retain the writer's dependency on the pure proposal engine.
    from .sequence_transfer_operations import _canonical_review, _signature
    expected = request.get('expected_revision') if isinstance(request, dict) else None
    canonical = _canonical_review(tracker, request, expected)
    if expected is not None and _signature(tracker, canonical) != expected:
        fail('stale_revision', publication='not-started')
    proposal = _propose(tracker, canonical)
    return {key: deepcopy(value) for key, value in proposal.items() if key != 'tracker'}
