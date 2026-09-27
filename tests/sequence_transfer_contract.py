"""25.01 TEST-ONLY abstract sequence-transfer oracle; never a product writer.

Inputs are small JSON witnesses, not TASKS/state interchange. Reuse the 24.01
test graph vocabulary; model no parser, filesystem, locks, clock, provider,
UUID, CLI, recovery transaction, or production scheduler. Frozen expectations
are independently authored. ``apply_witness`` only returns detached dictionaries.
"""
from __future__ import annotations

from copy import deepcopy
import re

import planning_disposition_contract as planning


ACTION_NAMES = ('acknowledge_gates', 'reopen', 'clear_selection', 'cancel_deferrals')
ERROR_CODES = {
    **{reason: 'invalid_arguments' for reason in (
        'invalid_request', 'duplicate_target', 'invalid_source', 'invalid_destination',
        'invalid_position', 'invalid_actions', 'duplicate_action', 'incompatible_actions',
        'invalid_reason', 'reason_required', 'invalid_request_id')},
    'unknown_identity': 'unknown_identity',
    **{reason: 'conflict' for reason in (
        'retired_target', 'gate_target', 'stale_source', 'stale_revision', 'stale_retry',
        'request_id_conflict', 'partial_unit', 'joint_unit_sequence', 'planning_required',
        'closing_gate_position', 'invalid_placement', 'reconciliation_required')},
    'incoming_commitment': 'unmet_prerequisites', 'optional_dependency': 'unmet_prerequisites',
    **{reason: 'invalid_data' for reason in (
        'invalid_data', 'duplicate_membership', 'dependency_cycle', 'mixed_unit')},
    'recovery_pending': 'recovery_pending',
}


class ContractError(ValueError):
    def __init__(self, reason, **details):
        self.reason = reason
        self.code = ERROR_CODES[reason]
        self.details = dict(reason=reason, **deepcopy(details))
        super().__init__(reason)


def fail(reason, **details):
    raise ContractError(reason, **details)


def reason_text(value, *, required=False):
    if value is None:
        if required:
            fail('reason_required')
        return None
    if not isinstance(value, str) or any(ord(c) == 0 or 0xD800 <= ord(c) <= 0xDFFF for c in value):
        fail('invalid_reason')
    if not value.strip():
        fail('reason_required' if required else 'invalid_reason')
    return value.strip()


def memberships(world):
    bindings = {}
    for name, items in world['sequences'].items():
        for position, ident in enumerate(items):
            if ident in bindings:
                fail('duplicate_membership', task=ident)
            bindings[ident] = dict(sequence=name, position=position)
    return bindings


def _graph(world):
    try:
        return planning.graph(world)
    except planning.ContractError as error:
        reason = error.reason if error.reason in ERROR_CODES else 'invalid_data'
        fail(reason, **{key: value for key, value in error.details.items() if key != 'reason'})


def validate_world(world, *, completed=True):
    if not isinstance(world, dict) or not isinstance(world.get('tasks'), list) or not isinstance(world.get('sequences'), dict):
        fail('invalid_data')
    for name, items in world['sequences'].items():
        if not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', name) or not isinstance(items, list):
            fail('invalid_data')
    memberships(world)
    try:
        # Abstract retained history is checked for preservation, not presented
        # as native schema-8 history validation or production evidence.
        planning.validate(world, completed=completed, history=False)
    except planning.ContractError as error:
        mapped = {'completed_scope': 'invalid_data', 'invalid_placement': 'joint_unit_sequence',
                  'off_plan_execution_state': 'invalid_data', 'gate_target': 'invalid_data'}
        reason = mapped.get(error.reason, error.reason)
        fail(reason if reason in ERROR_CODES else 'invalid_data',
             **{key: value for key, value in error.details.items() if key != 'reason'})


def gate_contexts(world):
    """Keep numeric obligations distinct from each ordered closing context."""
    tasks = planning.live(world)
    result = {}
    for ident, task in tasks.items():
        if not planning.gate(task):
            continue
        peers = [i for i, peer in tasks.items() if planning.gate(peer) and planning.group(peer) == planning.group(task)]
        result[ident] = dict(
            group_members=[i for i, peer in tasks.items() if not planning.gate(peer)
                           and planning.group(peer) == planning.group(task) and planning.disposition(peer) == 'planned'],
            earlier_gates=peers[:-1] if peers[-1] == ident else [],
            closing_sequences={name: list(items[:-1]) for name, items in world['sequences'].items()
                               if items and items[-1] == ident})
    return result


def _resolver(world):
    tasks = {task['id']: task for task in world['tasks']}
    aliases = {}
    for ident, task in tasks.items():
        for alias in task.get('aliases', []):
            if alias in aliases or alias in tasks:
                fail('invalid_data')
            aliases[alias] = ident
    def resolve(value):
        if not isinstance(value, str):
            fail('invalid_request')
        ident = aliases.get(value, value)
        if ident not in tasks:
            fail('unknown_identity', kind='task', value=value)
        if tasks[ident].get('removed'):
            fail('retired_target', task=ident)
        return ident
    return tasks, resolve


def _canonical(world, request):
    if not isinstance(request, dict) or set(request) - {
        'targets', 'source', 'destination', 'position', 'reason', 'actions', 'planning',
        'expected_revision', 'request_id', 'include_optional'}:
        fail('invalid_request')
    tasks, resolve = _resolver(world)
    def targets(values, *, duplicate='duplicate_target'):
        if not isinstance(values, list) or not values:
            fail('invalid_request')
        ids = [resolve(value) for value in values]
        if len(ids) != len(set(ids)):
            fail(duplicate)
        return ids
    ids = targets(request.get('targets'))
    for ident in ids:
        if planning.gate(tasks[ident]):
            fail('gate_target', task=ident)
    source = request.get('source')
    if not isinstance(source, dict):
        fail('invalid_source')
    canonical_source = {}
    for raw, binding in source.items():
        ident = resolve(raw)
        if ident in canonical_source:
            fail('invalid_source')
        if binding is not None:
            if not isinstance(binding, dict) or set(binding) != {'sequence', 'position'} or not isinstance(binding['sequence'], str) or type(binding['position']) is not int or binding['position'] < 0:
                fail('invalid_source')
            if binding['sequence'] not in world['sequences']:
                fail('unknown_identity', kind='sequence', value=binding['sequence'])
        canonical_source[ident] = deepcopy(binding)
    if set(canonical_source) != set(ids):
        fail('invalid_source')
    if 'destination' not in request or request['destination'] is not None and (
        not isinstance(request['destination'], str) or not request['destination']):
        fail('invalid_destination')
    destination = request['destination']
    if destination is not None and destination not in world['sequences']:
        fail('unknown_identity', kind='sequence', value=destination)
    if 'position' not in request or (request['position'] is not None if destination is None
                                    else type(request['position']) is not int or request['position'] < 0):
        fail('invalid_position')
    actions = request.get('actions')
    if actions is None:
        actions = {}
    if not isinstance(actions, dict) or set(actions) - set(ACTION_NAMES):
        fail('invalid_actions')
    normalized = {}
    for name in ACTION_NAMES:
        values = actions.get(name, [])
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            fail('invalid_actions')
        values = [resolve(value) for value in values]
        if len(values) != len(set(values)):
            fail('duplicate_action', action=name)
        normalized[name] = sorted(values)
    companion = request.get('planning')
    if companion is not None:
        if not isinstance(companion, dict) or set(companion) - {'targets', 'disposition', 'reason'}:
            fail('invalid_request')
        if companion.get('disposition') not in planning.VALUES:
            fail('invalid_request')
        planning_ids = targets(companion.get('targets'))
        if any(planning.gate(tasks[i]) for i in planning_ids):
            fail('gate_target')
        changed = any(planning.disposition(tasks[i]) != companion['disposition'] for i in planning_ids)
        companion = dict(targets=planning_ids, disposition=companion['disposition'],
                         reason=reason_text(companion.get('reason'), required=changed))
    key = request.get('request_id')
    if key is not None and (not isinstance(key, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]*', key)):
        fail('invalid_request_id')
    included = request.get('include_optional', False)
    if type(included) is not bool:
        fail('invalid_request')
    revision = request.get('expected_revision')
    if revision is not None and (not isinstance(revision, str) or not revision):
        fail('invalid_request')
    return dict(targets=ids, source={ident: canonical_source[ident] for ident in ids}, destination=destination, position=request['position'],
                reason=reason_text(request.get('reason')), actions=normalized, planning=companion,
                request_id=key, include_optional=included), revision


def _postconditions(world, ids, names):
    tasks = planning.live(world)
    graph = _graph(world)
    return dict(
        tasks=planning.postconditions(world, ids),
        edges={ident: sorted(graph.get(ident, ())) for ident in ids},
        sequences={name: deepcopy(world['sequences'].get(name)) for name in names},
        gates={ident: value for ident, value in gate_contexts(world).items() if ident in ids},
        planning_history=deepcopy([event for event in world.get('planning_events', []) if set(ids).intersection(event.get('targets', []))]),
        # Exclude recursively embedded postcondition snapshots while binding
        # the exact retained transfer semantics, not merely event counts.
        transfer_history=[deepcopy({key: value for key, value in event.items() if key != 'postconditions'})
                          for event in world.get('transfer_events', []) if set(ids).intersection(event.get('affected', []))],
        selection_history=deepcopy([event for event in world.get('selection_history', [])
                                    if isinstance(event, dict) and event.get('task') in ids]),
        deferral_history=deepcopy([event for event in world.get('deferral_history', [])
                                   if isinstance(event, dict) and event.get('task') in ids]))


def _replay(world, request):
    key = request['request_id']
    if key is None:
        return None
    if any(isinstance(note, dict) and note.get('request_id') == key for note in world.get('notes', [])):
        fail('request_id_conflict')
    if any(event.get('request_id') == key for event in world.get('planning_events', [])):
        fail('request_id_conflict')
    event = next((event for event in world.get('transfer_events', []) if event['request_id'] == key), None)
    if event is None:
        return None
    if event['request'] != request:
        fail('request_id_conflict')
    try:
        fresh = _postconditions(world, event['affected'], event['bound_sequences'])
    except (KeyError, planning.ContractError):
        fail('stale_retry')
    if fresh != event['postconditions']:
        fail('stale_retry')
    return dict(changed=False, can_apply=True, already_applied=True, world=deepcopy(world),
                event=None, replayed_event=deepcopy(event), completion_evidence=False,
                required_actions={name: [] for name in ACTION_NAMES},
                missing_actions={name: [] for name in ACTION_NAMES},
                unexpected_actions={name: [] for name in ACTION_NAMES})


def propose(world, request):
    """One pure, complete proposal path; missing named actions are inspectable."""
    validate_world(world)
    if world.get('pending_operation'):
        fail('recovery_pending')
    request, revision = _canonical(world, request)
    replay = _replay(world, request)
    if replay is not None:
        return replay
    if revision is not None and revision != world.get('revision'):
        fail('stale_revision')
    old_members = memberships(world)
    for ident, binding in request['source'].items():
        if old_members.get(ident) != binding:
            fail('stale_source', task=ident, expected=binding, actual=old_members.get(ident))
    before = planning.live(world)
    ids = request['targets']
    result = deepcopy(world)
    tasks = planning.live(result)
    for members in planning.units(before).values():
        if set(members) & set(ids) and set(members) - set(ids):
            fail('partial_unit', missing=sorted(set(members) - set(ids)))
        if len(members) > 1 and set(members) & set(ids) and request['destination'] is not None:
            fail('joint_unit_sequence')
    companion = request['planning']
    changed_planning = []
    planning_changes = {}
    if companion is not None:
        to = companion['disposition']
        for ident in companion['targets']:
            old = planning.disposition(before[ident])
            planning_changes[ident] = dict(before=old, after=to, changed=old != to)
            if old != to:
                changed_planning.append(ident)
                tasks[ident]['disposition'] = to
        for members in planning.units(before).values():
            if set(members) & set(changed_planning) and set(members) - set(companion['targets']):
                fail('partial_unit', missing=sorted(set(members) - set(companion['targets'])))
        if not changed_planning and companion['reason'] is not None:
            for ident in companion['targets']:
                latest = None
                for event in world.get('planning_events', []):
                    if ident not in event.get('targets', []):
                        continue
                    applies = event.get('before', {}).get(ident) != event.get('to')
                    if event.get('kind') == 'reason_amendment' and latest is not None:
                        applies = event.get('reason') != latest.get('reason')
                    if applies:
                        latest = event
                if latest is None or latest.get('reason') != companion['reason']:
                    fail('incompatible_actions')
    leaving = [i for i in changed_planning if planning.disposition(before[i]) == 'planned'
               and planning.disposition(tasks[i]) != 'planned']
    joining = [i for i in changed_planning if planning.disposition(tasks[i]) == 'planned']
    if any(i not in ids for i in joining):
        fail('invalid_placement')
    if any(i in old_members and i not in ids for i in leaving) or leaving and request['destination'] is not None:
        fail('incompatible_actions')
    if any(planning.group(tasks[i]) in world.get('optional_groups', []) for i in joining) and not request['include_optional']:
        fail('invalid_placement')
    if request['destination'] is not None and any(planning.disposition(tasks[i]) != 'planned' for i in ids):
        fail('planning_required')
    for items in result['sequences'].values():
        items[:] = [ident for ident in items if ident not in ids]
    destination = request['destination']
    if destination is not None:
        retained = result['sequences'][destination]
        position = request['position']
        if position > len(retained):
            fail('invalid_position')
        retained[position:position] = ids
        old_items = world['sequences'][destination]
        if old_items and planning.gate(before[old_items[-1]]) and retained[-1] != old_items[-1]:
            fail('closing_gate_position')
    new_members = memberships(result)
    old_edges, new_edges = _graph(world), _graph(result)
    # Check final cycles/optional rules before calculating any successful-claim
    # correction. The graph never deletes an explicit requires/after field.
    structural = deepcopy(result)
    for ident in leaving:
        structural['deferrals'].pop(ident, None)
        if structural.get('current') == ident:
            structural['current'] = None
        planning.live(structural)[ident]['complete'] = False
    validate_world(structural, completed=False)
    old_gates, new_gates = gate_contexts(world), gate_contexts(result)
    gate_changes = {ident: dict(before=old_gates[ident], after=new_gates[ident]) for ident in old_gates
                    if old_gates[ident] != new_gates[ident]}
    roots = set(changed_planning) | set(gate_changes)
    roots.update(ident for ident, task in before.items() if task.get('complete', False)
                 and any(not tasks[p].get('complete', False) for p in new_edges.get(ident, ())))
    affected = set(roots)
    while True:
        expanded = affected | {ident for ident in before if (old_edges.get(ident, set()) | new_edges.get(ident, set())) & affected}
        if expanded == affected:
            break
        affected = expanded
    reopen = sorted(ident for ident in affected if before[ident].get('complete', False))
    for ident in reopen:
        tasks[ident]['complete'] = False
        tasks[ident]['cycle'] = before[ident].get('cycle', 0) + 1
    for ident in leaving:
        tasks[ident]['complete'] = False
        result['deferrals'].pop(ident, None)
    current = world.get('current')
    clear = []
    if current:
        old_missing = {i for i in old_edges.get(current, ()) if not before[i].get('complete', False)}
        new_missing = {i for i in new_edges.get(current, ()) if not tasks[i].get('complete', False)}
        if current in leaving or current in reopen or new_missing - old_missing:
            clear = [current]
            result['current'] = None
    required = dict(acknowledge_gates=sorted(gate_changes), reopen=reopen,
                    clear_selection=clear, cancel_deferrals=sorted(i for i in leaving if i in world.get('deferrals', {})))
    correction_reason = request['reason'] or (companion['reason'] if companion else None)
    if reopen and correction_reason is None:
        fail('reason_required')
    missing = {name: sorted(set(required[name]) - set(request['actions'][name])) for name in ACTION_NAMES}
    unexpected = {name: sorted(set(request['actions'][name]) - set(required[name])) for name in ACTION_NAMES}
    validate_world(result)
    sequence_changes = {name: dict(before=deepcopy(world['sequences'][name]), after=deepcopy(items))
                        for name, items in result['sequences'].items() if world['sequences'][name] != items}
    changed = bool(sequence_changes or changed_planning)
    all_affected = list(dict.fromkeys(ids + (companion['targets'] if companion else []) + sorted(affected) +
                                    [i for name in ACTION_NAMES for i in required[name]]))
    return dict(changed=changed, can_apply=not any(missing.values()) and not any(unexpected.values()),
                already_applied=False, request=deepcopy(request), world=result, event=None,
                changed_targets=[i for i in ids if old_members.get(i) != new_members.get(i) or i in changed_planning],
                unchanged_targets=[i for i in ids if old_members.get(i) == new_members.get(i) and i not in changed_planning],
                memberships={ident: dict(before=deepcopy(old_members.get(ident)), after=deepcopy(new_members.get(ident))) for ident in ids},
                target_contexts={i: dict(group=planning.group(before[i]), parent=before[i].get('parent'),
                    requires=deepcopy(before[i].get('requires', [])), after=deepcopy(before[i].get('after', [])),
                    old_effective=sorted(old_edges.get(i, ())), new_effective=sorted(new_edges.get(i, ()))) for i in ids},
                sequences=sequence_changes, planning_changes=planning_changes, gates=gate_changes,
                dependency_changes={ident: dict(removed=sorted(old_edges.get(ident, set()) - new_edges.get(ident, set())),
                                                added=sorted(new_edges.get(ident, set()) - old_edges.get(ident, set())))
                                    for ident in before if old_edges.get(ident, set()) != new_edges.get(ident, set())},
                required_actions=required, missing_actions=missing, unexpected_actions=unexpected,
                action_context=dict(
                    acknowledge_gates=deepcopy(gate_changes),
                    reopen={i: dict(before=True, after=False) for i in reopen},
                    clear_selection={i: dict(before=i, after=None) for i in clear},
                    cancel_deferrals={i: dict(before=deepcopy(world['deferrals'][i]), after=None) for i in required['cancel_deferrals']}),
                correction_reason=correction_reason if reopen else None,
                affected=all_affected, completion_evidence=False)


def apply_witness(world, request):
    """Project the same proposal into an ABSTRACT retained receipt, never I/O."""
    proposal = propose(world, request)
    if not proposal['can_apply']:
        fail('reconciliation_required', required=proposal['required_actions'],
             missing=proposal['missing_actions'], unexpected=proposal['unexpected_actions'])
    if not proposal['changed']:
        return proposal
    result = proposal['world']
    canonical = proposal['request']
    companion = canonical['planning']
    if any(row['changed'] for row in proposal['planning_changes'].values()):
        event = dict(ordinal=len(result.get('planning_events', [])) + 1, kind='transition',
                     targets=list(companion['targets']), to=companion['disposition'],
                     before={i: row['before'] for i, row in proposal['planning_changes'].items()},
                     reason=companion['reason'], completion_evidence=False)
        result.setdefault('planning_events', []).append(event)
    names = sorted({binding['sequence'] for binding in canonical['source'].values() if binding is not None}
                   | ({canonical['destination']} if canonical['destination'] is not None else set()))
    event = dict(ordinal=len(world.get('transfer_events', [])) + 1, request_id=canonical['request_id'],
                 request=deepcopy(canonical), affected=list(proposal['affected']), bound_sequences=names,
                 memberships=deepcopy(proposal['memberships']), gates=deepcopy(proposal['gates']),
                 action_context=deepcopy(proposal['action_context']), correction_reason=proposal['correction_reason'],
                 completion_evidence=False)
    result.setdefault('transfer_events', []).append(event)
    event['postconditions'] = _postconditions(result, event['affected'], names)
    proposal['event'] = deepcopy(event)
    return proposal
