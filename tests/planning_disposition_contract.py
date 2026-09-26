"""Task 24.01's TEST-ONLY planning contract oracle, not a runtime implementation.

The small JSON world is an abstract witness, not TASKS/state interchange. It
makes transition/graph/report promises falsifiable before 24.02--24.05 wire them
into real snapshots and publication. No filesystem writer, CLI, clock, provider,
recovery engine or production scheduler lives here. Frozen expected fixture
outcomes are authored independently. Later owners must reuse them against their
real adapters rather than treat this oracle's pass as product qualification.
"""
from __future__ import annotations

import copy
import json
import math
import re
from typing import Any

VALUES = ('planned', 'unplanned', 'rejected')
ACTIONS = ('clear_selection', 'cancel_deferrals', 'detach', 'acknowledge_gates', 'reopen')
# Existing v1 error families, with task-24.01-specific reasons in details.
ERROR_CODES = {
    'invalid_request': 'invalid_arguments', 'duplicate_target': 'invalid_arguments',
    'reason_required': 'invalid_arguments', 'invalid_reason': 'invalid_arguments',
    'invalid_data': 'invalid_data', 'duplicate_key': 'invalid_data',
    'unknown_disposition': 'invalid_data', 'disposition_type': 'invalid_data',
    'conflicting_representation': 'invalid_data', 'unknown_identity': 'unknown_identity',
    'retired_target': 'conflict', 'gate_target': 'conflict', 'partial_unit': 'conflict',
    'mixed_unit': 'invalid_data', 'stale_revision': 'conflict',
    'recovery_pending': 'recovery_pending', 'reason_change_requires_amendment': 'conflict',
    'reconciliation_required': 'conflict', 'unexpected_reconciliation': 'invalid_arguments',
    'incoming_commitment': 'unmet_prerequisites', 'invalid_placement': 'conflict',
    'optional_dependency': 'unmet_prerequisites', 'dependency_cycle': 'invalid_data',
    'completed_scope': 'conflict', 'off_plan_execution_state': 'invalid_data',
    'closed_scope': 'conflict', 'stale_retry': 'conflict',
    'decision_history_mismatch': 'invalid_data', 'rejection_reason_missing': 'invalid_data',
}


class ContractError(ValueError):
    def __init__(self, reason: str, **details: Any):
        self.reason = reason
        self.code = ERROR_CODES[reason]
        self.details = {'reason': reason, **copy.deepcopy(details)}
        super().__init__(reason)


def fail(reason: str, **details: Any):
    raise ContractError(reason, **details)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail('duplicate_key', field=key)
        result[key] = value
    return result


def decode(text: str):
    def constant(_):
        fail('invalid_data')
    def number(text):
        value = float(text)
        if not math.isfinite(value):
            fail('invalid_data')
        return value
    try:
        value = json.loads(text, object_pairs_hook=_pairs,
                           parse_constant=constant, parse_float=number)
    except (json.JSONDecodeError, RecursionError, ValueError) as e:
        if isinstance(e, ContractError):
            raise
        fail('invalid_data')
    if not isinstance(value, dict):
        fail('invalid_data')
    def unicode_ok(node):
        if isinstance(node, str) and any(0xD800 <= ord(c) <= 0xDFFF for c in node):
            fail('invalid_data')
        if isinstance(node, dict):
            for key, item in node.items():
                unicode_ok(key); unicode_ok(item)
        elif isinstance(node, list):
            for item in node:
                unicode_ok(item)
    unicode_ok(value)
    return value


def disposition(metadata: dict) -> str:
    # The reserved lookalike fields cannot create a second authority.
    if not isinstance(metadata, dict):
        fail('invalid_data')
    if {'planning_disposition', 'planning_state'} & metadata.keys():
        fail('conflicting_representation')
    value = metadata.get('disposition', 'planned')
    if not isinstance(value, str):
        fail('disposition_type')
    if value not in VALUES:
        fail('unknown_disposition')
    return value


def canonical_metadata(metadata: dict) -> dict:
    value = disposition(metadata)
    result = copy.deepcopy(metadata)
    if value == 'planned':
        result.pop('disposition', None)
    else:
        result['disposition'] = value
    return result


def reason_text(value: str | None, *, required: bool) -> str | None:
    if value is None:
        if required:
            fail('reason_required')
        return None
    if not isinstance(value, str) or any(ord(c) == 0 or 0xD800 <= ord(c) <= 0xDFFF for c in value):
        fail('invalid_reason')
    # Same surrounding-whitespace rule as the existing lifecycle reason. Inner
    # newlines, Unicode and punctuation remain intact; no NFC or case folding.
    value = value.strip()
    if not value:
        fail('reason_required' if required else 'invalid_reason')
    return value


def gate(task: dict) -> bool:
    return task['id'].startswith('G')


def group(task: dict) -> str:
    return task['id'].lstrip('G').split('.')[0]


def live(world: dict) -> dict[str, dict]:
    return {t['id']: t for t in world['tasks'] if not t.get('removed', False)}


def units(tasks: dict) -> dict[str, list[str]]:
    result = {}
    for ident, task in tasks.items():
        if task.get('unit') is not None:
            result.setdefault(task['unit'], []).append(ident)
    return result


def memberships(world: dict) -> dict[str, str]:
    result = {}
    for name, items in world.get('sequences', {}).items():
        for ident in items:
            if ident in result:
                fail('invalid_placement', task=ident)
            result[ident] = name
    return result


def graph(world: dict) -> dict[str, set[str]]:
    """Effective edges only; raw requires/after remain on off-plan definitions."""
    tasks = live(world)
    edges = {i: set() for i, t in tasks.items() if disposition(t) == 'planned'}
    for ident in edges:
        t = tasks[ident]
        for prereq in t.get('requires', []) + t.get('after', []):
            if prereq not in tasks:
                fail('unknown_identity', task=prereq)
            if disposition(tasks[prereq]) != 'planned':
                fail('incoming_commitment', task=ident, prerequisite=prereq)
            edges[ident].add(prereq)
        if gate(t):
            edges[ident].update(i for i, peer in tasks.items()
                                if not gate(peer) and group(peer) == group(t) and disposition(peer) == 'planned')
            peers = [i for i in edges if gate(tasks[i]) and group(tasks[i]) == group(t)]
            if peers[-1] == ident:
                edges[ident].update(peers[:-1])
    for items in world.get('sequences', {}).values():
        for left, right in zip(items, items[1:]):
            edges[right].add(left)
    for members in units(tasks).values():
        active = [i for i in members if i in edges]
        inherited = set().union(*(edges[i] for i in active)) - set(active)
        for i in active:
            edges[i] = (edges[i] - set(active)) | inherited
    return edges


def validate(world: dict, *, completed=True, history=True):
    if not isinstance(world, dict) or not isinstance(world.get('tasks'), list):
        fail('invalid_data')
    all_ids = [t.get('id') for t in world['tasks']]
    if (any(not isinstance(i, str) or re.fullmatch(r'G?[0-9]{2}(?:\.[0-9]+)+', i) is None for i in all_ids)
            or len(set(all_ids)) != len(all_ids)):
        fail('invalid_data')
    tasks = live(world)
    member_of = memberships(world)
    for t in world['tasks']:
        d = disposition(t)
        if type(t.get('complete', False)) is not bool:
            fail('invalid_data')
        if t.get('removed', False):
            continue  # archived values are captured history, never projected live
        if gate(t) and d != 'planned':
            fail('gate_target', task=t['id'])
        if d != 'planned' and (t.get('complete', False) or t['id'] == world.get('current')
                               or t['id'] in world.get('deferrals', {}) or t['id'] in member_of):
            fail('off_plan_execution_state', task=t['id'])
        for field in ('requires', 'after'):
            refs = t.get(field, [])
            if not isinstance(refs, list) or len(refs) != len(set(refs)):
                fail('invalid_data')
            for ident in refs:
                if ident not in tasks:
                    fail('unknown_identity', task=ident)
                if ident == t['id']:
                    fail('dependency_cycle', task=ident)
    for ident in [*member_of, *world.get('deferrals', {})] + ([world['current']] if world.get('current') else []):
        if ident not in tasks:
            fail('unknown_identity', task=ident)
    for name, members in units(tasks).items():
        if len({disposition(tasks[i]) for i in members}) != 1:
            fail('mixed_unit', unit=name)
        if len({group(tasks[i]) for i in members}) != 1:
            fail('invalid_data')
        if len(members) > 1 and (any(gate(tasks[i]) or i in member_of for i in members)
                                or any(set(tasks[i].get('after', [])) & set(members) for i in members)):
            fail('invalid_placement', unit=name)
    edges = graph(world)
    optional = set(world.get('optional_groups', []))
    for ident, deps in edges.items():
        if group(tasks[ident]) not in optional and any(group(tasks[p]) in optional for p in deps):
            fail('optional_dependency', task=ident)
        if completed and tasks[ident].get('complete', False) and any(not tasks[p].get('complete', False) for p in deps):
            fail('completed_scope', task=ident)
    visiting, visited = set(), set()
    def visit(ident):
        if ident in visiting:
            fail('dependency_cycle', task=ident)
        if ident in visited:
            return
        visiting.add(ident)
        for dep in sorted(edges[ident]):
            visit(dep)
        visiting.remove(ident); visited.add(ident)
    for ident in edges:
        visit(ident)
    if history:
        latest = {}
        for ordinal, event in enumerate(world.get('planning_events', []), 1):
            if event.get('ordinal') != ordinal or event.get('completion_evidence') is not False or event.get('to') not in VALUES:
                fail('decision_history_mismatch')
            if event.get('kind') not in ('creation','transition','reason_amendment'):
                fail('decision_history_mismatch')
            if event['to'] == 'rejected' and (not isinstance(event.get('reason'), str) or not event['reason'].strip()):
                fail('rejection_reason_missing')
            try:
                reason_text(event.get('reason'), required=event['kind'] != 'creation' or event['to'] == 'rejected')
            except ContractError:
                fail('decision_history_mismatch')
            targets = event.get('targets')
            if (not isinstance(targets, list) or not targets or any(not isinstance(i,str) for i in targets)
                    or len(set(targets)) != len(targets) or not isinstance(event.get('before'), dict)
                    or set(event['before']) != set(targets)):
                fail('decision_history_mismatch')
            for ident in event.get('targets', []):
                if ident not in all_ids or event['before'].get(ident) not in (None, *VALUES):
                    fail('decision_history_mismatch')
                before = event['before'][ident]
                if event['kind'] == 'creation':
                    if before is not None or ident in latest:
                        fail('decision_history_mismatch')
                elif before is None or before != latest.get(ident, {'to': 'planned'})['to']:
                    fail('decision_history_mismatch')
                if event['kind'] == 'reason_amendment' and (ident not in latest or before != event['to']):
                    fail('decision_history_mismatch')
                latest[ident] = event
            if event['kind'] == 'transition' and all(v == event['to'] for v in event['before'].values()):
                fail('decision_history_mismatch')
        for i, t in tasks.items():
            if i in latest and latest[i]['to'] != disposition(t):
                fail('decision_history_mismatch', task=i)
            if disposition(t) != 'planned' and i not in latest:
                fail('decision_history_mismatch', task=i)
    return world


def postconditions(world: dict, ids: list[str]) -> dict:
    tasks, member_of = live(world), memberships(world)
    return {i: dict(disposition=disposition(tasks[i]), complete=tasks[i].get('complete', False),
                    cycle=tasks[i].get('cycle', 0), selected=world.get('current') == i,
                    deferral=copy.deepcopy(world.get('deferrals', {}).get(i)),
                    sequence=member_of.get(i),
                    position=world['sequences'][member_of[i]].index(i) if i in member_of else None)
            for i in ids}


def _exact(name: str, requested: list, needed: list):
    if not isinstance(requested, list) or any(not isinstance(i, str) for i in requested) or len(set(requested)) != len(requested):
        fail('invalid_request', action=name)
    missing, extra = sorted(set(needed) - set(requested)), sorted(set(requested) - set(needed))
    if extra:
        fail('unexpected_reconciliation', action=name, unexpected=extra)
    if missing:
        fail('reconciliation_required', action=name, missing=missing)


def _scope_gates(world: dict, changed: list[str]) -> list[str]:
    tasks = live(world)
    affected_groups = {group(tasks[i]) for i in changed}
    result = {i for i, t in tasks.items() if gate(t) and group(t) in affected_groups}
    for items in world.get('sequences', {}).values():
        if items and gate(tasks[items[-1]]) and set(items) & set(changed):
            result.add(items[-1])
    return sorted(result)


def _reopen_closure(world: dict, proposed: dict, roots: set[str]) -> list[str]:
    """Union old/new impact, so withdrawal cannot hide old successful closures."""
    before, after = graph(world), graph(proposed)
    tasks = live(world)
    affected = set(roots)
    while True:
        expanded = affected | {i for i in tasks if (before.get(i, set()) | after.get(i, set())) & affected}
        if expanded == affected:
            break
        affected = expanded
    return sorted(i for i in affected if tasks[i].get('complete', False))


def propose(world: dict, request: dict) -> dict:
    """Return a detached witness; either the whole proposal or one typed refusal.

    Freshness tokens/receipts here are abstract fixture values, not reusable disk
    hashes, operation IDs or timestamps. 24.03 owns real publication/recovery.
    """
    validate(world)
    if not isinstance(request, dict) or set(request) - {
            'targets', 'to', 'reason', 'actions', 'placement', 'expected_revision',
            'create', 'amend_reason', 'retry_event'}:
        fail('invalid_request')
    if world.get('pending_operation'):
        fail('recovery_pending')
    if request.get('expected_revision', world.get('revision')) != world.get('revision'):
        fail('stale_revision')
    target = request.get('to')
    if target not in VALUES:
        fail('invalid_request')
    ids = request.get('targets')
    if not isinstance(ids, list) or not ids or any(not isinstance(i, str) for i in ids):
        fail('invalid_request')
    if len(set(ids)) != len(ids):
        fail('duplicate_target')
    result = copy.deepcopy(world)
    tasks, new_tasks = live(world), live(result)
    create = request.get('create')
    if create is not None:
        if not isinstance(create, dict) or ids != [create.get('id')] or request.get('amend_reason') or request.get('retry_event'):
            fail('invalid_request')
        if any(t['id'] == ids[0] for t in world['tasks']):
            fail('retired_target' if ids[0] not in tasks else 'invalid_request')
        if create.get('complete', False) or create.get('removed', False):
            fail('invalid_request')
        result['tasks'].append(copy.deepcopy(create))
        new_tasks = live(result)
    for ident in ids:
        if ident not in new_tasks:
            if any(t['id'] == ident for t in world['tasks']):
                fail('retired_target', task=ident)
            fail('unknown_identity', task=ident)
        if gate(new_tasks[ident]):
            # Ordinary gate creation remains add, never planning-disposition authoring.
            fail('gate_target', task=ident)
    actions = request.get('actions', {})
    if not isinstance(actions, dict) or set(actions) - set(ACTIONS):
        fail('invalid_request')
    placement = request.get('placement', {})
    if not isinstance(placement, dict):
        fail('invalid_request')
    changed = ids if create else [i for i in ids if disposition(tasks[i]) != target]
    old = {i: None if create else disposition(tasks[i]) for i in ids}
    # Exactly the latest decision may be retried, never resurrected after a cycle.
    if 'retry_event' in request:
        events = world.get('planning_events', [])
        event = next((e for e in events if e['ordinal'] == request['retry_event']), None)
        latest = {i: next((e for e in reversed(events) if i in e['targets']), None) for i in ids}
        if (event is None or changed or any(latest[i] != event for i in ids)
                or event['targets'] != ids or event['to'] != target
                or event['reason'] != reason_text(request.get('reason'), required=target == 'rejected')
                or event['actions'] != actions or event['placement'] != placement
                or event.get('postconditions') != postconditions(world, list(event.get('postconditions', {})))):
            fail('stale_retry')
        return {'changed': False, 'world': result, 'event': None, 'replayed_event': copy.deepcopy(event)}
    if not changed:
        if actions or placement:
            fail('unexpected_reconciliation', action='same_state')
        reason = reason_text(request.get('reason'), required=False)
        latest = {i: next((e for e in reversed(world.get('planning_events', [])) if i in e['targets']), None) for i in ids}
        if reason is None or all(e and e['reason'] == reason for e in latest.values()):
            if request.get('amend_reason') and reason is None:
                fail('reason_required')
            return {'changed': False, 'world': result, 'event': None}
        if request.get('amend_reason') is not True:
            fail('reason_change_requires_amendment')
        if any(e is None for e in latest.values()):
            fail('reason_change_requires_amendment')
        kind = 'reason_amendment'
    else:
        if request.get('amend_reason'):
            fail('invalid_request')
        reason = reason_text(request.get('reason'), required=not create or target == 'rejected')
        kind = 'creation' if create else 'transition'
        for name, members in units(new_tasks).items():
            if set(members) & set(ids) and set(members) - set(ids):
                fail('partial_unit', unit=name, missing=sorted(set(members) - set(ids)))
        for i in ids:
            new_tasks[i]['disposition'] = target
        leaving = [i for i in changed if old[i] == 'planned' and target != 'planned']
        joining = [i for i in changed if old[i] != 'planned' and target == 'planned']
        member_of = memberships(world)
        _exact('cancel_deferrals', actions.get('cancel_deferrals', []), [i for i in leaving if i in world.get('deferrals', {})])
        _exact('detach', actions.get('detach', []), [i for i in leaving if i in member_of])
        for i in actions.get('cancel_deferrals', []):
            result['deferrals'].pop(i)
        for items in result.get('sequences', {}).values():
            items[:] = [i for i in items if i not in actions.get('detach', [])]
        if set(placement) != set(joining):
            fail('invalid_placement', expected=joining)
        # New commitments choose group-only or an exact final sequence list.
        # This witness list is not a public --items batch-edit shortcut.
        replacements = {}
        for ident in joining:
            place = placement[ident]
            if place == 'group-only':
                continue
            if not isinstance(place, dict) or set(place) != {'sequence', 'items'}:
                fail('invalid_placement', task=ident)
            name, items = place['sequence'], place['items']
            if not isinstance(name, str) or not isinstance(items, list):
                fail('invalid_placement', task=ident)
            if name not in result.get('sequences', {}):
                fail('unknown_identity', sequence=name)
            previous = result['sequences'][name]
            # Only this proposal's newly planned members may be inserted;
            # no unrelated removal/reorder is authorized by a transition.
            if any(i not in new_tasks for i in items) or items.count(ident) != 1 or [i for i in items if i not in joining] != previous:
                fail('invalid_placement', task=ident)
            if name in replacements and replacements[name] != items:
                fail('invalid_placement', task=ident)
            replacements[name] = items
        for name, items in replacements.items():
            result['sequences'][name] = copy.deepcopy(items)
        # Clear completed roots in the proposed current cycle. Evidence is retained.
        for i in changed:
            new_tasks[i]['complete'] = False
        boundary = [i for i in changed if (old[i] == 'planned') != (target == 'planned')]
        gates = sorted(set(_scope_gates(world, [i for i in boundary if i in tasks])) |
                       set(_scope_gates(result, boundary)))
        _exact('acknowledge_gates', actions.get('acknowledge_gates', []), gates)
        roots = {i for i in changed if i in tasks and tasks[i].get('complete', False)}
        roots.update(i for i in gates if i in tasks and tasks[i].get('complete', False))
        # Validate cross-disposition dependencies before computing closure.
        after_edges = graph(result)
        for i, t in tasks.items():
            if t.get('complete', False) and any(not new_tasks[p].get('complete', False) for p in after_edges.get(i, set())):
                roots.add(i)
        reopen = _reopen_closure(world, result, roots)
        _exact('reopen', actions.get('reopen', []), reopen)
        for i in reopen:
            new_tasks[i]['complete'] = False
            new_tasks[i]['cycle'] = tasks[i].get('cycle', 0) + 1
        # Reconcile an addressed selection or another selection newly blocked by
        # the explicit reopen set. Never clear unrelated active work speculatively.
        current = world.get('current')
        selection_needed = [current] if current and (current in leaving or
            any(not new_tasks[p].get('complete', False) for p in after_edges.get(current, set()))) else []
        _exact('clear_selection', actions.get('clear_selection', []), selection_needed)
        if selection_needed:
            result['current'] = None
        validate(result, history=False)
    event = dict(ordinal=len(world.get('planning_events', [])) + 1, kind=kind,
                 targets=list(ids), before=old, to=target, reason=reason,
                 actions=copy.deepcopy(actions), placement=copy.deepcopy(placement),
                 completion_evidence=False,
                 postconditions=postconditions(result, list(dict.fromkeys(ids + actions.get('reopen', [])))))
    result.setdefault('planning_events', []).append(event)
    validate(result)
    return {'changed': True, 'world': result, 'event': copy.deepcopy(event)}


def projection(world: dict, *, include_optional=False) -> dict:
    """Contract-only visibility/eligibility witness, NOT the product forecast.

    Actual strict ordering, advisory priorities and deferral fallback continue to
    belong to the existing scheduler. Only eligibility exclusion and the empty
    off-plan wire behavior are asserted here.
    """
    validate(world)
    tasks = live(world)
    counts = {d: sum(disposition(t) == d for t in tasks.values()) for d in VALUES}
    planned_pending = [i for i, t in tasks.items() if disposition(t) == 'planned' and not t.get('complete', False)]
    implementation = [i for i in planned_pending if include_optional or group(tasks[i]) not in world.get('optional_groups', [])]
    return {
        'disposition_counts': counts,
        'planned_pending': planned_pending,
        'implementation_candidates': implementation,
        'review': [i for i, t in tasks.items() if disposition(t) == 'unplanned'],
        'rejected': [i for i, t in tasks.items() if disposition(t) == 'rejected'],
        'effective_gate_members': {
            i: [j for j, t in tasks.items() if not gate(t) and group(t) == group(tasks[i]) and disposition(t) == 'planned']
            for i in tasks if gate(tasks[i])},
        'off_plan_only': bool(tasks) and counts['planned'] == 0,
        'empty_recommendation': {
            'next_id_stdout': 'no_task\n', 'next_id_stderr': '', 'next_id_exit': 0,
            'plan_id_stdout': 'no_task\n', 'plan_id_stderr': '', 'plan_id_exit': 0,
            'selection_status': 'no-planned-work', 'task': None,
            'review_count': counts['unplanned'], 'rejected_count': counts['rejected'],
        } if not planned_pending and counts['unplanned'] + counts['rejected'] else None,
    }


def safe_reason(text: str) -> str:
    """Render hostile reasons without executing terminal controls (JSON is lossless)."""
    return ''.join(c if (c.isprintable() and not 0x202A <= ord(c) <= 0x202E and not 0x2066 <= ord(c) <= 0x2069)
                   else (r'\u%04x' % ord(c) if ord(c) <= 0xFFFF else r'\U%08x' % ord(c)) for c in text)


def authoring_syntax(argv: list[str]) -> dict:
    """TEST-ONLY parse of reserved 24.01 syntax; captures tokens, never reads input.

    Existing command families/ordinary add flags are not reimplemented here. The
    fixture grammar only specifies the new disposition operands and collisions.
    Runtime command composition and completion belong to sequences 26 and 27.
    """
    import argparse
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            fail('invalid_request', syntax=message)
    p = Parser(add_help=False, allow_abbrev=False)
    p.add_argument('command', choices=['add', 'disposition'])
    p.add_argument('task')
    p.add_argument('--title')
    p.add_argument('--sequence', action='store_true')
    p.add_argument('--disposition', choices=VALUES)
    p.add_argument('--to', choices=VALUES)
    p.add_argument('--also', nargs='+', default=[])
    text = p.add_mutually_exclusive_group()
    text.add_argument('--reason')
    text.add_argument('--reason-file')
    p.add_argument('--amend-reason', action='store_true')
    p.add_argument('--request-id')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--json', action='store_true')
    p.add_argument('--include-optional', action='store_true')
    p.add_argument('--root')
    for flag in ('clear-selection','cancel-deferral','detach-from-sequence','acknowledge-gate','reopen'):
        p.add_argument('--'+flag,action='append',default=[])
    place = p.add_mutually_exclusive_group()
    place.add_argument('--group-only',action='store_true')
    place.add_argument('--in-sequence')
    position = p.add_mutually_exclusive_group()
    position.add_argument('--at-start',action='store_true')
    position.add_argument('--at-end',action='store_true')
    position.add_argument('--before-item')
    position.add_argument('--after-item')
    if not isinstance(argv, list) or any(not isinstance(a,str) for a in argv):
        fail('invalid_request')
    # No abbreviated/last-wins singleton authoring options.
    singleton = {'--'+a for a in ('title','disposition','to','reason','reason-file','request-id','root','in-sequence','before-item','after-item','also')}
    seen=set()
    for token in argv[:argv.index('--')] if '--' in argv else argv:
        flag=token.split('=',1)[0]
        if flag in singleton:
            if flag in seen:
                fail('invalid_request', syntax='duplicate singleton')
            seen.add(flag)
    a = p.parse_args(argv)
    new_actions = a.clear_selection+a.cancel_deferral+a.detach_from_sequence+a.acknowledge_gate+a.reopen
    positions = a.at_start or a.at_end or a.before_item or a.after_item
    if a.command == 'add':
        if (not a.title or a.to is not None or a.also or a.amend_reason or new_actions
                or a.group_only or positions or a.sequence and a.disposition is not None):
            fail('invalid_request')
        if a.disposition is None and (a.reason is not None or a.reason_file is not None):
            fail('invalid_request')
        if a.disposition in ('unplanned','rejected') and a.in_sequence:
            fail('invalid_request')
        if a.disposition == 'rejected' and a.reason is None and a.reason_file is None:
            fail('reason_required')
        to = a.disposition or 'planned'
    else:
        if a.to is None or a.disposition is not None or a.title is not None or a.sequence:
            fail('invalid_request')
        if a.in_sequence and not positions or positions and not a.in_sequence:
            fail('invalid_request')
        if a.to != 'planned' and (a.group_only or a.in_sequence):
            fail('invalid_request')
        to=a.to
    targets=[a.task,*a.also]
    if len(set(targets)) != len(targets):
        fail('duplicate_target')
    if a.request_id is not None and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]*',a.request_id) is None:
        fail('invalid_request')
    if a.reason is not None:
        reason_text(a.reason,required=True)
    return dict(command=a.command,targets=targets,to=to,reason=a.reason,
                reason_file=a.reason_file,advisory_plan_unchanged=True)


def overview(world: dict) -> str:
    """Test-only human empty-view example; no authoring, discovery or filesystem IO."""
    p=projection(world)
    header=('No planned implementation work is pending.' if not p['planned_pending']
            else f"Planned pending: {len(p['planned_pending'])}.")
    lines=[header, f"Unplanned review: {len(p['review'])}."]
    by_id=live(world)
    lines += [f"  {i} — {safe_reason(by_id[i].get('title',''))}" for i in p['review']]
    lines.append(f"Rejected decisions: {len(p['rejected'])}. Use status --disposition rejected.")
    return '\n'.join(lines)+'\n'
