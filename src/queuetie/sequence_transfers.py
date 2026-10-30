"""Internal composed transfer proposals over one captured catalogue.

Membership algebra, planning definitions and exact companion decisions are
validated together. Public command adapters remain a separate boundary (25.05).
No proposal allocates identities or mutates the caller's tracker/request.
"""
from __future__ import annotations

from copy import copy, deepcopy
from dataclasses import replace
import re

from .errors import TaskError, require
from .sequences import SEQUENCE_ID

ACTIONS = ('acknowledge_gates', 'reopen', 'clear_selection', 'cancel_deferrals')
REQUEST_FIELDS = frozenset({'targets', 'source', 'destination', 'position', 'reason',
                            'actions', 'planning', 'request_id', 'include_optional', 'delivery'})
INVALID = frozenset({'invalid_request', 'duplicate_target', 'invalid_source',
                     'invalid_destination', 'invalid_position', 'invalid_actions',
                     'duplicate_action', 'invalid_reason', 'reason_required',
                     'invalid_request_id', 'incompatible_actions'})


def fail(reason, message=None, **details):
    code = ('invalid_arguments' if reason in INVALID else
            'unknown_identity' if reason == 'unknown_identity' else
            'unmet_prerequisites' if reason in {'optional_dependency', 'incoming_commitment'} else
            'invalid_data' if reason in {'invalid_data', 'dependency_cycle', 'duplicate_membership', 'mixed_unit'} else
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


def normalize_request(request, resolve, sequence, *, retained=False):
    """One shape boundary, also used to validate retained canonical intent.

    Resolution callbacks distinguish captured live references from historical
    canonical references without teaching the request format about storage.
    `retained` admits the historical promote-and-place shape (01.18): an
    unreleased b5fce74 build published delivery reorganizations with a planned
    companion, and their receipts must stay readable. New requests still refuse it.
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
    delivery = None
    if 'delivery' in request:
        from .milestone_reorganization import normalize
        delivery = normalize(request['delivery'], resolve)
    targets = ids(request.get('targets'), empty=delivery is not None)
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
                         reason=reason_text(companion.get('reason'), required=companion.get('reason') is not None))
    key = request.get('request_id')
    if key is not None and (not isinstance(key, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]*', key)):
        fail('invalid_request_id')
    optional = request.get('include_optional', False)
    if type(optional) is not bool:
        fail('invalid_request')
    revision = request.get('expected_revision')
    if revision is not None and (not isinstance(revision, str) or not re.fullmatch(r'[0-9a-f]{64}', revision)):
        fail('invalid_request', 'expected_revision must be a captured 64-character lowercase SHA-256 token')
    result = dict(targets=targets, source=sources, destination=destination, position=position,
                reason=reason_text(request.get('reason')), actions=actions, planning=companion,
                request_id=key, include_optional=optional)
    if delivery is not None:
        if companion is not None and companion['disposition'] == 'planned' and not retained:
            fail('incompatible_actions', 'delivery reorganization admits explicit withdrawal, not fresh planning')
        result['delivery'] = delivery
    return result


def canonical_request(tracker, request, *, retained=False):
    # Container-facing gate edits still author the one task metadata record.
    # A simultaneous milestone retarget resolves against its proposed binding.
    from .references import parse, dependent
    if isinstance(request, dict) and isinstance(request.get('delivery'), dict) and isinstance(request['delivery'].get('gates'), dict):
        request = deepcopy(request)
        gates = {}
        for raw, row in request['delivery']['gates'].items():
            parts = parse(raw)
            proposed = request['delivery'].get('milestones', {})
            definition = proposed.get(parts[1], {}) if parts and isinstance(proposed, dict) else {}
            if parts and parts[0] == 'milestone' and isinstance(definition, dict) and 'gate' in definition:
                key = tracker.resolve_id(definition['gate'])
            else:
                key = dependent(tracker, raw) if parts else raw
            require(key not in gates, 'duplicate dependent gate boundary', code='invalid_arguments')
            gates[key] = row
        request['delivery']['gates'] = gates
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
    result = normalize_request(request, resolve, sequence, retained=retained)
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
    """Separate numeric obligations from ordered sequence acceptance context."""
    implementation, group_gates, closing = {}, {}, {}
    for ident, task in tracker.tasks.items():
        if task.gate and ident not in tracker.milestone_gates:
            group_gates.setdefault(task.group, []).append(ident)
        elif not task.gate and task.disposition == 'planned':
            implementation.setdefault(task.group, []).append(ident)
    for name, sequence in tracker.sequences.items():
        if sequence.items and tracker.tasks[sequence.items[-1]].gate:
            closing.setdefault(sequence.items[-1], {})[name] = list(sequence.items[:-1])
    return {ident: dict(group_members=(sorted(tracker.milestones[tracker.milestone_gates[ident]].items)
                                      if ident in tracker.milestone_gates else list(implementation.get(task.group, []))),
                        earlier_gates=list(group_gates[task.group][:-1])
                        if ident not in tracker.milestone_gates and ident == group_gates[task.group][-1] else [],
                        closing_sequences=deepcopy(closing.get(ident, {})))
            for ident, task in tracker.tasks.items() if task.gate}


def _propose(tracker, request, *, legacy_recovery=False, _size_kind='authoring', _delivery_version=None,
             _retained=False):
    """One captured generation for membership, planning and exact consent."""
    from .sequence_transfer_impact import analyze_graph
    from .disposition_transitions import (transition_definitions, _latest_reason,
                                         _catalogue_edits, _task_context)
    from .tracker import Tracker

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
        if request['destination'] is not None and len(members) > 1:
            fail('joint_unit_sequence', task=ident)

    companion = request['planning']
    definitions = dict(tasks=tracker.tasks, changes={}, changed=[], leaving=[], joining=[])
    if companion is not None:
        for ident in companion['targets']:
            if tracker.tasks[ident].gate:
                fail('gate_target', task=ident)
        definitions = transition_definitions(tracker, companion['targets'], companion['disposition'])
        # Recovery replays a retained b5fce74 promotion exactly; it never authors one (01.18).
        # Its writer still refused off-plan-to-off-plan companions.
        if 'delivery' in request and any(row['before'] != 'planned' and not (_retained and row['after'] == 'planned')
                                         for row in definitions['changes'].values()):
            fail('incompatible_actions', 'delivery companions withdraw planned commitments; other planning transitions remain separate')
        if definitions['changed']:
            reason_text(companion['reason'], required=True)
        elif companion['reason'] is not None and not all(
                _latest_reason(tracker, i) == (True, companion['reason']) for i in companion['targets']):
            fail('incompatible_actions', 'reason amendment is a separate planning operation')

    leaving, joining = definitions['leaving'], definitions['joining']
    if any(i not in targets for i in joining):
        fail('invalid_placement', 'new commitments must name an explicit transfer placement')
    if leaving and request['destination'] is not None:
        fail('incompatible_actions', 'withdrawal cannot insert work into a delivery sequence')
    if any(i not in targets and i in tracker.sequence_membership for i in leaving):
        fail('incompatible_actions', 'every withdrawing sequence member must have an explicit source assertion')
    if request['destination'] is not None:
        for ident in targets:
            if definitions['tasks'][ident].disposition != 'planned':
                fail('planning_required', task=ident)

    names = affected_sequences(request)
    before = {name: list(s.items) for name, s in tracker.sequences.items() if name in names}
    after = membership_lists(before, request)
    sequences = {name: replace(s, items=tuple(after[name])) if name in after else s
                 for name, s in tracker.sequences.items()}
    for name, items in before.items():
        if items and tracker.tasks[items[-1]].gate and (not after[name] or after[name][-1] != items[-1]):
            fail('closing_gate_position', sequence=name, gate=items[-1])
    # Validate the combined candidate, never an intermediate move/transition.
    roots = set(leaving) | set(joining) | set(definitions['changed']).intersection(tracker.done)
    delivery = request.get('delivery')
    milestones, delivery_edits, gate_edits = None, [], []
    if delivery is not None:
        from .milestone_reorganization import stage
        definitions['tasks'], milestones, delivery_edits, gate_edits = stage(tracker, definitions['tasks'], delivery)
    try:
        impact = analyze_graph(tracker, sequences, targets, legacy_recovery=legacy_recovery,
                               tasks=definitions['tasks'], planning_roots=roots, leaving=leaving,
                               milestones=milestones)
    except TaskError as error:
        if error.code == 'unmet_prerequisites' and not error.details.get('reason'):
            fail('incoming_commitment', str(error), publication='not-started')
        raise
    staged = impact.pop('tracker')
    required = impact['required_actions']
    correction_reason = request['reason'] or (companion['reason'] if companion else None)
    if required['reopen'] and correction_reason is None:
        fail('reason_required', 'reopening affected completion claims requires an explicit nonblank rationale',
             required_actions=required, completed_impact=impact['completed_impact'], publication='not-started')
    missing = {key: sorted(set(required[key]) - set(request['actions'][key])) for key in ACTIONS}
    extra = {key: sorted(set(request['actions'][key]) - set(required[key])) for key in ACTIONS}
    decisions_valid = not any(missing.values()) and not any(extra.values())
    delivery_review = None
    if delivery is not None:
        from .milestone_reorganization import review
        # Recovery reproduces the record version its receipt retained.
        delivery_review = review(tracker, staged, delivery, leaving,
                                 **({} if _delivery_version is None else dict(version=_delivery_version)))
        decisions_valid = decisions_valid and delivery_review['decisions_valid']
    text, edits = _catalogue_edits(tracker, staged.tasks, staged.sequences,
                                  [*definitions['changed'], *gate_edits], required['reopen'], extra=delivery_edits)
    # This internal candidate has corrected eligibility but not yet recorded
    # events. The writer records them before exposing a normal validated Tracker.
    updated = Tracker(tracker.root, config=tracker.config,
                      policy=(tracker.optional_policy, tracker.policy_bytes),
                      catalogue_text=text, state=deepcopy(staged.state),
                      include_optional=request['include_optional'], _skip_planning_history=True,
                      _head=tracker.head, _today=tracker.today, _now=tracker.now)
    memberships = {i: dict(before=membership(tracker, i), after=membership(updated, i)) for i in targets}
    changed_targets = [i for i in targets if memberships[i]['before'] != memberships[i]['after']
                       or definitions['changes'].get(i, {}).get('changed')]
    context = dict(acknowledge_gates=deepcopy(impact['gates']),
                   reopen={i: dict(before=True, after=False) for i in required['reopen']},
                   clear_selection={i: dict(before=deepcopy(tracker.state['current']), after=None)
                                    for i in required['clear_selection']},
                   cancel_deferrals={i: dict(before=deepcopy(tracker.state['deferrals'][i]), after=None)
                                     for i in required['cancel_deferrals']})
    planning_context = {i: dict(before=_task_context(tracker, i), after=_task_context(updated, i))
                        for i in definitions['changes']}
    subjects = set(targets) | set(definitions['changes'])
    preserved = {i: dict(title=tracker.tasks[i].title, description=tracker.tasks[i].description,
                        metadata={k: deepcopy(v) for k, v in tracker.tasks[i].metadata.items() if k != 'disposition'})
                 for i in tracker.tasks if i in subjects}
    involved = set(impact['affected']) | set(definitions['changes'])
    impact['affected'] = [i for i in tracker.tasks if i in involved]
    result = dict(request=deepcopy(request), targets=list(targets), memberships=memberships,
                sequences={name: dict(before=before[name], after=after[name]) for name in before},
                changed_targets=changed_targets, unchanged_targets=[i for i in targets if i not in changed_targets],
                **impact, planning_changes=deepcopy(definitions['changes']), planning_context=planning_context,
                action_context=context, preserved_definitions=preserved,
                missing_actions=missing, unexpected_actions=extra,
                decisions_valid=decisions_valid,
                correction_reason=correction_reason if required['reopen'] else None,
                associated_actions_supported=True, unsupported_actions={key: [] for key in ACTIONS},
                changed=bool(edits), can_apply=decisions_valid, edits=edits, catalogue=text, tracker=updated)
    if delivery_review is not None:
        result['delivery'] = delivery_review
    from .references import changes as reference_changes, bindings, inspect
    typed = bindings(updated)
    if typed or bindings(tracker):
        result['reference_changes'] = reference_changes(tracker, updated)
        result['references'] = {owner: [dict(inspect(updated, row['reference']), relation=row['relation'])
                                       for row in rows] for owner, rows in typed.items()}
    from .sequence_size import review, annotate
    assessment = review(tracker, updated, kind=_size_kind, reopened=required['reopen'])
    result['can_apply'] = result['can_apply'] and assessment['can_apply']
    annotate(updated, result)
    if delivery_review is not None:
        # 41.01: computed last so it reports the final can_apply.
        from .milestone_reorganization import impact_summary
        result['summary'] = impact_summary(tracker, updated, result)
    return result


def propose_transfer(tracker, request):
    """Detached, provider-free membership preview (not the future public CLI)."""
    # Explicit review tokens have the same semantics on both preview entrypoints.
    # Import lazily to retain the writer's dependency on the pure proposal engine.
    from .sequence_transfer_operations import _canonical_review, _matches_revision
    expected = request.get('expected_revision') if isinstance(request, dict) else None
    canonical = _canonical_review(tracker, request, expected)
    if expected is not None and not _matches_revision(tracker, canonical, expected):
        fail('stale_revision', publication='not-started')
    proposal = _propose(tracker, canonical)
    return {key: deepcopy(value) for key, value in proposal.items() if key != 'tracker'}
