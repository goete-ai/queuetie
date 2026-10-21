"""Native planning/lifecycle evidence within one durable sequence transfer.

The outer transfer owns the retry key and pending intent. Native child records
keep their own identities and are published with it, never by nested writers.
"""
from __future__ import annotations

from copy import deepcopy
import uuid

from .disposition_operations import apply_actions, decision_event
from .disposition_state import cycle_context, postconditions
from .disposition_transitions import gate_scope
from .sequence_transfer_state import advance_epochs, upgrade
from .tracker import Tracker


def involved(request, *, delivery=True):
    """Every subject of a request; `delivery=False` leaves out delivery-only subjects.

    Delivery subjects (obligation endpoints, milestone members and gates) never
    change completion or eligibility themselves; version-3 compositions record
    cycle context only for the targets, planning targets and action subjects.
    """
    result = list(dict.fromkeys([*request['targets'],
        *(request['planning']['targets'] if request['planning'] else []),
        *(i for ids in request['actions'].values() for i in ids)]))
    if 'delivery' in request and delivery:
        from .milestone_reorganization import subjects
        result = list(dict.fromkeys([*result, *sorted(subjects(request['delivery']))]))
    return result


def planning_projection(before, after, request, proposal):
    """Project the joint proposal into the existing native planning event shape.

    The planning event captures changed effective member sets; ordered gate
    contexts (including a reorder with the same set) stay in the transfer event.
    All before/after values still describe the *same* combined generation.
    """
    companion = request['planning']
    effects = deepcopy(proposal['action_context'])
    gates = {i: dict(before=gate_scope(before, i), after=gate_scope(after, i))
             for i in request['actions']['acknowledge_gates'] if i in before.tasks and gate_scope(before, i) != gate_scope(after, i)}
    effects['acknowledge_gates'] = gates
    effects['detach'] = {i: dict(before=proposal['memberships'][i]['before'], after=None)
                         for i, change in proposal['planning_changes'].items()
                         if change['changed'] and change['before'] == 'planned' and i in before.sequence_membership}
    actions = {key: list(rows) for key, rows in effects.items()}
    placement = {i: (proposal['memberships'][i]['after'] or 'group-only')
                 for i, change in proposal['planning_changes'].items()
                 if change['changed'] and change['after'] == 'planned'}
    native_request = dict(targets=list(companion['targets']), disposition=companion['disposition'],
                          reason=companion['reason'], actions=actions, placement=deepcopy(placement),
                          amend_reason=False, request_id=None, include_optional=request['include_optional'])
    native_proposal = dict(targets=list(companion['targets']), kind='transition',
        changes=deepcopy(proposal['planning_changes']), reason=companion['reason'],
        catalogue=proposal['catalogue'], required_actions=deepcopy(actions), action_context=effects,
        impact=dict(targets=deepcopy(proposal['planning_context']), gates=gates,
                    sequences={n: deepcopy(v) for n, v in proposal['sequences'].items() if v['before'] != v['after']},
                    reopen=list(actions['reopen']), dependency_changes={i: {s: deepcopy(row[s]) for s in ('before', 'after')}
                                                                      for i, row in proposal['dependency_changes'].items()}))
    return native_request, native_proposal


def build_compound(tracker, files, request, proposal, journal, *, identity, retained=None):
    """Build state and typed child evidence; allocate IDs only for real publication."""
    correction_id = ((retained['correction_event']['operation_id'] if retained else uuid.uuid4().hex)
                     if request['actions']['reopen'] else None)
    child_identity = dict(identity, correction_id=correction_id)
    changed_planning = any(c['changed'] for c in proposal['planning_changes'].values())
    planning_id = ((retained['planning_event']['operation_id'] if retained else uuid.uuid4().hex)
                   if changed_planning else None)
    state = apply_actions(upgrade(tracker, journal), journal, request['actions'],
                          identity=child_identity, reason=proposal['correction_reason'])
    from .claim_state import end_for_tasks
    state = end_for_tasks(state, [i for i,c in proposal['planning_changes'].items() if c['changed'] and c['after'] != 'planned'],
                          cause='withdraw', identity=dict(identity, operation_id=planning_id))
    staged = Tracker(tracker.root, config=tracker.config, policy=(tracker.optional_policy, tracker.policy_bytes),
                     state=state, catalogue_text=proposal['catalogue'], include_optional=request['include_optional'],
                     _head=identity['head'], _today=tracker.today, _now=tracker.now, _skip_planning_history=True)
    state = advance_epochs(state, tracker, staged)
    staged.state = state
    child = None
    if changed_planning:
        native_request, native_proposal = planning_projection(tracker, staged, request, proposal)
        child_identity['operation_id'] = planning_id
        child = decision_event(tracker, files, native_request, native_proposal, staged, journal,
                               identity=child_identity,
                               composition=dict(transfer_id=identity['operation_id'],
                                                correction_reason=proposal['correction_reason']))
        state['planning_events'].append(child)
    correction = state['lifecycle'][-1] if correction_id is not None else None
    # A version-1 delivery record belongs to a version-2 composition, whose
    # cycle context covers every delivery subject; recovery reproduces it.
    complete = 'delivery' in request and proposal['delivery']['version'] == 1
    subjects = involved(request, delivery=complete or 'delivery' not in request)
    cycles = cycle_context(tracker, journal, [i for i in subjects if i in tracker.tasks])
    cycles.update({i:dict(completion_count=0, cycles=[], lifecycle_count=0, complete=False)
                   for i in subjects if i not in tracker.tasks})
    composition = dict(version=1, actions=deepcopy(proposal['action_context']),
                       planning_changes=deepcopy(proposal['planning_changes']),
                       planning_event=deepcopy(child), correction_event=deepcopy(correction),
                       cycle_context=cycles,
                       postconditions=postconditions(staged, journal, subjects))
    if 'delivery' in request:
        composition.update(version=2 if complete else 3, delivery=deepcopy(proposal['delivery']))
    return staged, composition
