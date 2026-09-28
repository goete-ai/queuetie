"""Internal ordinary membership proposals over one captured catalogue.

25.02 owns membership publication; 25.03 owns complete graph/claim validation.
25.04 owns associated-action publication and 25.05 public command adapters.
Requests needing those actions fail closed, even when their consent is exact.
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
    """Separate numeric obligations from ordered sequence acceptance context."""
    implementation, group_gates, closing = {}, {}, {}
    for ident, task in tracker.tasks.items():
        if task.gate:
            group_gates.setdefault(task.group, []).append(ident)
        elif task.disposition == 'planned':
            implementation.setdefault(task.group, []).append(ident)
    for name, sequence in tracker.sequences.items():
        if sequence.items and tracker.tasks[sequence.items[-1]].gate:
            closing.setdefault(sequence.items[-1], {})[name] = list(sequence.items[:-1])
    return {ident: dict(group_members=list(implementation.get(task.group, [])),
                        earlier_gates=list(group_gates[task.group][:-1])
                        if ident == group_gates[task.group][-1] else [],
                        closing_sequences=deepcopy(closing.get(ident, {})))
            for ident, task in tracker.tasks.items() if task.gate}


def _propose(tracker, request, *, legacy_recovery=False):
    """Normalize elsewhere, then use this exact path for review/apply/recovery."""
    from .sequence_transfer_impact import analyze_graph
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
    impact = analyze_graph(tracker, sequences, targets, legacy_recovery=legacy_recovery)
    staged = impact.pop('tracker')
    required = impact['required_actions']
    if required['reopen'] and request['reason'] is None:
        fail('reason_required', 'reopening affected completion claims requires an explicit nonblank rationale',
             required_actions=required, completed_impact=impact['completed_impact'], publication='not-started')
    missing = {key: sorted(set(required[key]) - set(request['actions'][key])) for key in ACTIONS}
    extra = {key: sorted(set(request['actions'][key]) - set(required[key])) for key in ACTIONS}
    decisions_valid = not any(missing.values()) and not any(extra.values())
    # Exact consent is validated here, but no lifecycle edit is published until
    # 25.04 integrates it with the shared correction/recovery engine. Even a
    # fully consented changed gate cannot be silently treated as unchanged.
    can_apply = decisions_valid and not any(required.values())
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
                **impact, missing_actions=missing, unexpected_actions=extra,
                decisions_valid=decisions_valid,
                correction_reason=request['reason'] if required['reopen'] else None,
                associated_actions_supported=False,
                unsupported_actions=deepcopy(request['actions']),
                changed=bool(edits), can_apply=can_apply, edits=edits, catalogue=text, tracker=updated)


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
