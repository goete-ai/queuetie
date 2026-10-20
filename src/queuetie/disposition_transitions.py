"""Pure planning decisions over one captured catalogue and lifecycle state.

This module never allocates event identities, loads providers, writes files or
changes a caller's snapshot.  The publication layer uses the same proposal for
previews, real application and recovery.  The shared graph suppresses dormant
obligations for both proposals and every supported live Tracker state schema.
"""
from __future__ import annotations

from collections import deque
from copy import copy, deepcopy
from dataclasses import replace

from .catalogue import serialize_metadata
from .dispositions import DISPOSITIONS
from .errors import require
from .impact import effective_dependencies, reverse_dependencies
from .sequences import metadata as sequence_metadata, validate_sequences


ACTIONS = ('clear_selection', 'cancel_deferrals', 'detach', 'acknowledge_gates', 'reopen')


def normalize_reason(value, *, required=False):
    """Use lifecycle trimming while retaining every internal character."""
    if value is None:
        require(not required, 'a disposition change requires a nonblank reason', code='invalid_arguments')
        return None
    require(isinstance(value, str) and '\0' not in value and
            not any(0xD800 <= ord(c) <= 0xDFFF for c in value),
            'planning reason must be text without NUL or lone surrogates', code='invalid_arguments')
    value = value.strip()
    require(bool(value), 'planning reason must not be blank', code='invalid_arguments')
    return value


def _ids(tracker, values, name, *, nonempty=False):
    require(isinstance(values, (list, tuple)) and (bool(values) or not nonempty),
            f'{name} must be an ordered sequence of task IDs', code='invalid_arguments')
    require(all(isinstance(i, str) for i in values), f'{name} must contain task IDs', code='invalid_arguments')
    result = [tracker.resolve_id(i) for i in values]
    require(len(result) == len(set(result)), f'duplicate {name} task or alias', code='invalid_arguments')
    for ident in result:
        require(ident not in tracker.state.get('removed', {}),
                f'{ident}: retired identities must be restored before planning', code='conflict')
        require(ident in tracker.tasks, f'unknown live task {ident}', code='unknown_identity')
    return result


def normalize_actions(tracker, actions):
    """Resolve aliases before duplicate and exact affected-set validation."""
    actions = {} if actions is None else actions
    require(isinstance(actions, dict) and set(actions) <= set(ACTIONS),
            'unknown planning reconciliation action', code='invalid_arguments')
    return {name: _ids(tracker, actions.get(name, []), name) for name in ACTIONS}


def normalize_placement(tracker, placement):
    placement = {} if placement is None else placement
    require(isinstance(placement, dict), 'placement must map task IDs to fresh positions', code='invalid_arguments')
    result = {}
    for raw, value in placement.items():
        ident, = _ids(tracker, [raw], 'placement')
        require(ident not in result, f'duplicate placement alias for {ident}', code='invalid_arguments')
        if value == 'group-only':
            result[ident] = value
            continue
        require(isinstance(value, dict) and set(value) == {'sequence', 'position'},
                f'{ident}: placement requires group-only or sequence and position', code='invalid_arguments')
        name, position = value['sequence'], value['position']
        require(isinstance(name, str), f'{ident}: invalid sequence name', code='invalid_arguments')
        require(name in tracker.sequences, f'unknown sequence {name}', code='unknown_identity')
        require(type(position) is int and position >= 0,
                f'{ident}: sequence position must be a nonnegative integer', code='invalid_arguments')
        result[ident] = dict(sequence=name, position=position)
    return result


def planning_edges(tracker, *, sequence_edges=True):
    """Build real graph edges while keeping off-plan raw relationships dormant.

    Raw references remain structurally checked even when dormant.  In particular
    withdrawal never deletes explicit ``requires`` or durable ``after`` links.
    The normal Tracker graph validator still owns unit contraction and cycle
    detection. The optional ``sequence_edges`` switch preserves the existing
    low-level ``Tracker.build_edges`` contract; membership is validated either
    way, and ordinary snapshots always include sequence ordering.
    """
    from .milestones import index_milestones
    index_milestones(tracker)
    from .releases import index_releases
    index_releases(tracker)
    edges = {ident: {} for ident in tracker.tasks}
    legacy_gates = {}
    for task in tracker.tasks.values():
        if task.gate and task.id not in tracker.scoped_gates:
            legacy_gates.setdefault(task.group, []).append(task.id)

    def add(owner, target, kind):
        require(owner != target, f'{owner}: self dependency ({kind})')
        require(tracker.tasks[target].disposition == 'planned',
                f'{owner}: planned work has an explicit or sequence prerequisite on off-plan {target}; '
                'withdraw the complete dependent commitment set or edit the relationship explicitly',
                code='unmet_prerequisites',
                details={'reason': 'incoming_commitment', 'task': owner, 'prerequisite': target})
        require(tracker.tasks[owner].group in tracker.optional_groups or
                tracker.tasks[target].group not in tracker.optional_groups,
                f'{owner}: required work cannot depend on optional {target}',
                code='invalid_data' if tracker.state['schema'] < 8 else 'unmet_prerequisites',
                details={'reason': 'optional_dependency', 'task': owner, 'prerequisite': target})
        kinds = edges[owner].setdefault(target, [])
        if kind not in kinds:
            kinds.append(kind)

    for task in tracker.tasks.values():
        for kind in ('requires', 'after'):
            for reference in task.metadata[kind]:
                for target in tracker.expand(reference):
                    require(task.id != target, f'{task.id}: self dependency ({kind})')
                    require(kind != 'after' or task.key != tracker.tasks[target].key,
                            f'{task.id}: durable ordering inside joint unit conflicts with {target}', code='conflict')
                    if task.disposition == 'planned':
                        add(task.id, target, kind)
                        from .references import parse
                        if parse(reference):
                            add(task.id, target, 'typed ' + kind + ' ' + reference)
        if task.gate:
            require(task.disposition == 'planned', f'{task.id}: gates must remain planned')
            if task.id in tracker.milestone_gates:
                milestone = tracker.milestones[tracker.milestone_gates[task.id]]
                for member in sorted(milestone.items):
                    add(task.id, member, 'milestone ' + milestone.id)
                continue
            if task.id in tracker.release_gates:
                continue
            for member in tracker.tasks.values():
                if member.group == task.group and not member.gate and member.disposition == 'planned':
                    add(task.id, member.id, 'group implementation')
            gates = legacy_gates[task.group]
            if task.id == gates[-1]:
                for earlier in gates[:-1]:
                    add(task.id, earlier, 'final group gate')
    for sequence in tracker.sequences.values():
        for ident in sequence.items:
            require(ident in tracker.tasks, f'{sequence.id}: unknown sequence task {ident}', code='unknown_identity')
            require(tracker.tasks[ident].disposition == 'planned',
                    f'{ident}: off-plan work cannot remain in delivery sequence {sequence.id}')
        if sequence_edges:
            for earlier, later in zip(sequence.items, sequence.items[1:]):
                add(later, earlier, 'sequence ' + sequence.id)
    # Container start barriers are stored once and derived for current members.
    from .barriers import derive
    derive(tracker, add)
    return edges


def _execution_invariants(tracker):
    current = tracker.state['current']
    selected = None if current is None else current['task']
    for task in tracker.tasks.values():
        require(not task.gate or task.disposition == 'planned', f'{task.id}: gates must remain planned')
        require(task.disposition == 'planned' or
                not (task.done or task.id == selected or task.id in tracker.state['deferrals'] or
                     task.id in tracker.sequence_membership),
                f'{task.id}: off-plan work cannot be completed, selected, deferred or in a delivery sequence')
    for key, members in tracker.units.items():
        require(len({tracker.tasks[i].disposition for i in members}) == 1,
                f'{key}: joint work-unit members have mixed planning dispositions')


def _view(tracker, *, tasks=None, sequences=None, state=None, check_completion=True):
    view = copy(tracker)
    view.tasks = tracker.tasks if tasks is None else tasks
    view.sequences = tracker.sequences if sequences is None else sequences
    view.state = tracker.state if state is None else state
    view.done = {i for i, t in view.tasks.items() if t.done}
    view.edges = planning_edges(view)
    view.validate_graph()
    if check_completion:
        from .milestones import require_ownership
        require_ownership(view)
        view.sequence_membership = validate_sequences(view.sequences, view.tasks)
        # Match Tracker's existing input rules. Ordinary completed dependants
        # may sit beyond pending intermediates in retained lifecycle history;
        # they must remain reachable by the union-impact correction below.
        # A completed gate still cannot certify unfinished present scope.
        for ident in view.done:
            if not view.tasks[ident].gate:
                continue
            missing = {e['prerequisite'] for e in effective_dependencies(view, ident)} - view.done
            require(not missing, f'{ident}: completed claim has unfinished prerequisites: ' +
                    ', '.join(sorted(missing)) + '; explicitly reopen affected work', code='unmet_prerequisites')
        _execution_invariants(view)
    return view


def _latest_reason(tracker, ident):
    from .disposition_state import latest_decisions
    event = latest_decisions(tracker.state).get(ident)
    return (False, None) if event is None else (True, event['reason'])


def gate_scope(tracker, ident):
    """Capture both numeric-group implementation and named-sequence closure."""
    task = tracker.tasks[ident]
    members = {i for i, t in tracker.tasks.items()
               if not t.gate and t.group == task.group and t.disposition == 'planned'}
    if ident in tracker.milestone_gates:
        members = set(tracker.milestones[tracker.milestone_gates[ident]].items)
    elif ident in tracker.release_gates:
        from .releases import coverage
        members = set(coverage(tracker, tracker.release_gates[ident])['implementation'])
    for sequence in tracker.sequences.values():
        if sequence.items and sequence.items[-1] == ident:
            members.update(sequence.items[:-1])
    return [i for i in tracker.tasks if i in members]


def _closure(before, after, roots):
    """Traverse the union before filtering completions; pending nodes transmit."""
    reverse_before, reverse_after = reverse_dependencies(before), reverse_dependencies(after)
    seen = set(roots)
    queue = deque(i for i in dict.fromkeys([*before.tasks, *after.tasks]) if i in seen)
    while queue:
        ident = queue.popleft()
        for edge in (*reverse_before.get(ident, ()), *reverse_after.get(ident, ())):
            other = edge['task']
            if other not in seen:
                seen.add(other)
                queue.append(other)
    return [i for i in before.tasks if i in seen and i in before.done]


def _positions(tracker, ident):
    name = tracker.sequence_membership.get(ident)
    return None if name is None else dict(sequence=name, position=tracker.sequences[name].items.index(ident))


def _task_context(tracker, ident):
    current = tracker.state['current']
    task = tracker.tasks[ident]
    return dict(disposition=task.disposition, complete=task.done,
                selection=deepcopy(current) if current and current['task'] == ident else None,
                deferral=deepcopy(tracker.state['deferrals'].get(ident)),
                sequence=_positions(tracker, ident), requires=list(task.metadata['requires']),
                after=list(task.metadata['after']), effective_dependencies=effective_dependencies(tracker, ident))


def _catalogue_edits(tracker, tasks, sequences, changed, reopened, *, extra=()):
    source = tracker.catalogue_text
    edits = list(extra)
    for ident in changed:
        old, new = tracker.tasks[ident], tasks[ident]
        value = serialize_metadata(new.metadata, ident=ident)
        edits.append(dict(start=old.metadata_start, before=source[old.metadata_start:old.metadata_end], after=value))
    for ident in reopened:
        offset = tracker.tasks[ident].checkbox_offset
        edits.append(dict(start=offset, before=source[offset:offset + 1], after=' '))
    for name, sequence in sequences.items():
        old = tracker.sequences[name]
        if old.items != sequence.items:
            edits.append(dict(start=old.metadata_start, before=source[old.metadata_start:old.metadata_end],
                              after=sequence_metadata(sequence.items, old.start_barrier)))
    edits.sort(key=lambda edit: edit['start'])
    parts, cursor = [], 0
    for edit in edits:
        start, end = edit['start'], edit['start'] + len(edit['before'])
        require(cursor <= start <= end <= len(source) and source[start:end] == edit['before'],
                'overlapping or stale planning catalogue edits', code='conflict')
        parts.extend((source[cursor:start], edit['after']))
        cursor = end
    parts.append(source[cursor:])
    return ''.join(parts), edits


def transition_definitions(before, targets, disposition):
    """Shared provider-free definition step, before validating the final graph.

    Both standalone planning and compound sequence publication use this step.
    It deliberately does not validate an intermediate membership generation:
    withdrawal and fresh commitment must be reconciled in the same proposal.
    """
    changes = {i: dict(before=before.tasks[i].disposition, after=disposition,
                      changed=before.tasks[i].disposition != disposition) for i in targets}
    changed = [i for i in targets if changes[i]['changed']]
    for ident in changed:
        members = before.units[before.tasks[ident].key]
        missing = [i for i in members if i not in targets]
        require(not missing, f'{ident}: name the whole live joint unit; missing: ' + ', '.join(missing),
                code='conflict', details={'reason': 'partial_unit', 'missing': missing})
    leaving = [i for i in changed if before.tasks[i].disposition == 'planned']
    joining = [i for i in changed if disposition == 'planned']
    for ident in joining:
        require(before.enabled(ident), f'{ident}: optional fresh commitment requires explicit optional inclusion',
                code='conflict', details={'reason': 'invalid_placement', 'task': ident})
    tasks = dict(before.tasks)
    for ident in changed:
        metadata = deepcopy(tasks[ident].metadata)
        if disposition == 'planned':
            metadata.pop('disposition', None)
        else:
            metadata['disposition'] = disposition
        tasks[ident] = replace(tasks[ident], metadata=metadata)
    return dict(tasks=tasks, changes=changes, changed=changed, leaving=leaving, joining=joining)


def propose_transition(tracker, targets, disposition, *, reason=None, actions=None, placement=None,
                       amend_reason=False, resolution=None, amend_resolution=False, _size_kind='authoring'):
    """Return a complete detached proposal, including exact missing decisions.

    Sequence insertion positions are zero-based positions in the final combined
    sequence.  This permits one atomic batch without authorizing unrelated moves.
    Invalid data/identities fail immediately.  Valid missing or extra named
    actions return ``can_apply=False`` so a preview can explain the reconciliation.
    History consistency and caller retry receipts are enforced by publication.
    """
    require(isinstance(disposition, str) and disposition in DISPOSITIONS,
            'target disposition must be planned, unplanned or rejected', code='invalid_arguments')
    require(type(amend_reason) is bool, 'amend_reason must be a boolean', code='invalid_arguments')
    require(type(amend_resolution) is bool, 'amend_resolution must be a boolean', code='invalid_arguments')
    targets = _ids(tracker, targets, 'targets', nonempty=True)
    for ident in targets:
        require(not tracker.tasks[ident].gate,
                f'{ident}: gates cannot be targeted by disposition authoring', code='conflict')
    actions = normalize_actions(tracker, actions)
    placement = normalize_placement(tracker, placement)
    reason = normalize_reason(reason)
    before = _view(tracker)
    changes = {i: dict(before=before.tasks[i].disposition, after=disposition,
                      changed=before.tasks[i].disposition != disposition) for i in targets}
    changed = [i for i in targets if changes[i]['changed']]
    unchanged = [i for i in targets if not changes[i]['changed']]
    from .resolutions import validate, resolution_of
    from .disposition_state import latest_decisions
    latest_decisions_ = latest_decisions(before.state)
    old_resolutions = {i: resolution_of(latest_decisions_.get(i), i) for i in targets}
    if resolution is not None:
        require(disposition == 'rejected', 'resolutions require rejected disposition', code='invalid_arguments')
        validate(resolution, set(before.tasks), targets=targets, code='invalid_arguments')
    resolutions = {i: deepcopy(resolution if resolution is not None and
                    (i in changed or amend_resolution) else old_resolutions[i]) for i in targets}
    resolutions = {i: value for i, value in resolutions.items() if value is not None and disposition == 'rejected'}
    empty = {name: [] for name in ACTIONS}
    result = dict(targets=targets, changes=changes, unchanged_targets=unchanged, kind=None,
                  reason=reason, actions=actions, placement=placement, required_actions=deepcopy(empty),
                  missing_actions=deepcopy(empty), unexpected_actions=deepcopy(empty), can_apply=True,
                  changed=False, catalogue=tracker.catalogue_text, edits=[],
                  action_context={name: {} for name in ACTIONS}, affected=list(targets),
                  impact=dict(targets={}, gates={}, sequences={}, reopen=[], dependency_changes={}))
    if resolutions:
        result['resolutions'] = resolutions
    if not changed:
        require(not any(actions.values()) and not placement,
                'same-state planning requests cannot perform reconciliation or placement', code='invalid_arguments')
        latest = {i: _latest_reason(before, i) for i in targets}
        if resolution is not None and not amend_resolution:
            require(all(old_resolutions[i] == resolution for i in targets),
                    'changed resolution requires an explicit resolution amendment', code='conflict')
        if amend_resolution:
            require(resolution is not None and disposition == 'rejected' and
                    all(found for found, _ in latest.values()),
                    'resolution amendment requires recorded rejected decisions', code='conflict')
        if amend_reason:
            require(reason is not None, 'reason amendment requires a nonblank reason', code='invalid_arguments')
            require(all(found for found, _ in latest.values()),
                    'legacy planned work has no planning rationale to amend; use a progress note', code='conflict')
        reason_changed = reason is not None and not all(found and old == reason for found, old in latest.values())
        resolution_changed = any(resolutions.get(i) != old_resolutions[i] for i in targets)
        if not reason_changed and not resolution_changed:
            return result
        require(not reason_changed or amend_reason, 'changed rationale requires an explicit reason amendment', code='conflict')
        result.update(kind='resolution_amendment' if resolution_changed else 'reason_amendment', changed=True)
        result['impact']['targets'] = {i: dict(before=_task_context(before, i), after=_task_context(before, i))
                                       for i in targets}
        return result
    require(not amend_reason, 'reason amendment cannot change disposition', code='invalid_arguments')
    require(not amend_resolution, 'resolution amendment cannot change disposition', code='invalid_arguments')
    reason = normalize_reason(reason, required=True)
    definitions = transition_definitions(before, targets, disposition)
    leaving, joining = definitions['leaving'], definitions['joining']
    require(set(placement) == set(joining),
            'fresh placement must name exactly the newly planned tasks; missing: ' +
            ', '.join(i for i in joining if i not in placement) + '; unexpected: ' +
            ', '.join(i for i in placement if i not in joining), code='conflict')
    tasks = definitions['tasks']
    sequences = {name: replace(seq, items=tuple(i for i in seq.items if i not in leaving))
                 for name, seq in before.sequences.items()}
    insertions = {}
    for ident, place in placement.items():
        if place != 'group-only':
            require(len(before.units[before.tasks[ident].key]) == 1,
                    f'{ident}: joint work-unit members cannot be individual sequence steps', code='conflict')
            insertions.setdefault(place['sequence'], []).append((place['position'], ident))
    for name, entries in insertions.items():
        retained = sequences[name].items
        size = len(retained) + len(entries)
        positions = [position for position, _ in entries]
        require(len(positions) == len(set(positions)) and all(position < size for position in positions),
                f'{name}: insertion positions must be distinct positions in the final sequence', code='conflict')
        inserted = {item for _, item in entries}
        require([i for _, i in sorted(entries)] == [i for i in joining if i in inserted],
                f'{name}: fresh insertion must preserve explicit target batch order', code='conflict')
        ordered = sorted(entries)
        if positions and sorted(positions) == list(range(min(positions), min(positions) + len(positions))):
            from .sequence_transfers import membership_lists
            items = tuple(membership_lists({name: list(retained)}, dict(
                targets=[i for _, i in ordered], destination=name, position=ordered[0][0]))[name])
        else:
            by_position = dict(entries)
            old_items = iter(retained)
            items = tuple(by_position[index] if index in by_position else next(old_items) for index in range(size))
        sequences[name] = replace(sequences[name], items=items)

    after = _view(before, tasks=tasks, sequences=sequences, check_completion=False)
    gates = {i: dict(before=gate_scope(before, i), after=gate_scope(after, i))
             for i, task in before.tasks.items() if task.gate and gate_scope(before, i) != gate_scope(after, i)}
    boundary = set(leaving) | set(joining)
    reopened = _closure(before, after, boundary | {i for i in changed if i in before.done} | set(gates))
    for ident in reopened:
        tasks[ident] = replace(tasks[ident], done=False)
    state = deepcopy(before.state)
    holds = [i for i in leaving if i in state['deferrals']]
    for ident in holds:
        del state['deferrals'][ident]
    selected = state['current']['task'] if state['current'] else None
    clear = []
    if selected:
        old_missing = {e['prerequisite'] for e in effective_dependencies(before, selected)} - before.done
        new_done = before.done - set(reopened)
        new_missing = {e['prerequisite'] for e in effective_dependencies(after, selected)} - new_done
        if selected in leaving or selected in reopened or new_missing - old_missing:
            clear = [selected]
            state['current'] = None
    after = _view(before, tasks=tasks, sequences=sequences, state=state)

    required = dict(clear_selection=clear, cancel_deferrals=holds,
                    detach=[i for i in leaving if i in before.sequence_membership],
                    acknowledge_gates=list(gates), reopen=reopened)
    missing = {name: [i for i in required[name] if i not in actions[name]] for name in ACTIONS}
    unexpected = {name: [i for i in actions[name] if i not in required[name]] for name in ACTIONS}
    context = dict(
        clear_selection={i: dict(before=deepcopy(before.state['current']), after=None) for i in clear},
        cancel_deferrals={i: dict(before=deepcopy(before.state['deferrals'][i]), after=None) for i in holds},
        detach={i: dict(before=_positions(before, i), after=None) for i in required['detach']},
        acknowledge_gates=deepcopy(gates),
        reopen={i: dict(before=True, after=False) for i in reopened})
    sequence_changes = {name: dict(before=list(before.sequences[name].items), after=list(seq.items))
                        for name, seq in after.sequences.items() if seq.items != before.sequences[name].items}
    dependencies = {}
    for ident in before.tasks:
        old, new = effective_dependencies(before, ident), effective_dependencies(after, ident)
        if old != new:
            dependencies[ident] = dict(before=old, after=new)
    affected = [i for i in before.tasks if i in set(targets) | set(gates) | set(reopened) | set(clear) | set(dependencies)]
    catalogue, edits = _catalogue_edits(before, tasks, sequences, changed, reopened)
    result.update(kind='transition', changed=True, reason=reason, required_actions=required,
                  missing_actions=missing, unexpected_actions=unexpected,
                  can_apply=not any(missing.values()) and not any(unexpected.values()),
                  catalogue=catalogue, edits=edits, action_context=context, affected=affected,
                  impact=dict(targets={i: dict(before=_task_context(before, i), after=_task_context(after, i))
                                       for i in targets}, gates=gates, sequences=sequence_changes,
                              reopen=reopened, dependency_changes=dependencies))
    from .sequence_size import review, annotate
    assessment = review(before, after, kind=_size_kind, reopened=reopened)
    result['can_apply'] = result['can_apply'] and assessment['can_apply']
    annotate(after, result)
    return result
