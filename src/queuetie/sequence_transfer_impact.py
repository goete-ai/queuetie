"""25.03: complete, provider-free graph/claim analysis for sequence transfers.

This module never changes a catalogue, execution state or a completion journal.
It validates a hypothetical correction as well as the raw membership result;
25.04 owns publishing the explicitly consented lifecycle actions together.
"""
from __future__ import annotations

from collections import deque
from copy import copy, deepcopy
from dataclasses import replace

from .disposition_transitions import _view
from .impact import effective_dependencies, reverse_dependencies
from .sequence_transfers import fail, gate_contexts


def _validate_structure(tracker, sequences):
    """Validate *all* lists before contracting units or interpreting graph errors."""
    memberships = {}
    for members in tracker.units.values():
        if len({tracker.tasks[i].disposition for i in members}) != 1:
            fail('mixed_unit', members=list(members))
    for name, sequence in sequences.items():
        for position, ident in enumerate(sequence.items):
            if ident not in tracker.tasks:
                fail('unknown_identity', kind='task', value=ident)
            if ident in memberships:
                fail('duplicate_membership', task=ident, sequences=[memberships[ident], name])
            memberships[ident] = name
            task = tracker.tasks[ident]
            if len(tracker.units[task.key]) != 1:
                fail('joint_unit_sequence', task=ident, sequence=name)
            if task.disposition != 'planned':
                fail('planning_required', task=ident, sequence=name)
            if position:
                earlier = sequence.items[position - 1]
                if (task.group not in tracker.optional_groups and
                        tracker.tasks[earlier].group in tracker.optional_groups):
                    fail('optional_dependency', task=ident, prerequisite=earlier)
    return memberships


def _union_paths(before, after, roots):
    """Deterministic shortest witnesses, traversing pending nodes before filtering.

    Completion claims inherit external prerequisites of every joint-unit member.
    Internal requires edges are deliberately not peer-reopening instructions.
    """
    old, new = reverse_dependencies(before), reverse_dependencies(after)
    paths = {i: dict(root=i, path=[]) for i in dict.fromkeys([*before.tasks, *after.tasks]) if i in roots}
    queue = deque(paths)
    while queue:
        prerequisite = queue.popleft()
        edges = []
        for edge in old.get(prerequisite, []):
            edges.append(dict(edge, graph='both' if edge in new.get(prerequisite, []) else 'before'))
        edges.extend(dict(edge, graph='after') for edge in new.get(prerequisite, [])
                     if edge not in old.get(prerequisite, []))
        for edge in edges:
            ident = edge['task']
            if ident not in paths:
                paths[ident] = dict(root=paths[prerequisite]['root'],
                                   path=[*paths[prerequisite]['path'], edge])
                queue.append(ident)
    return paths


def _prefix(items, done):
    completed, pending, violations = [], [], []
    first_pending = None
    for ident in items:
        if ident in done:
            if first_pending is None:
                completed.append(ident)
            else:
                violations.append(dict(task=ident, prerequisite=first_pending))
        else:
            pending.append(ident)
            if first_pending is None:
                first_pending = ident
    return dict(completed=completed, pending=pending, violations=violations)


def analyze_graph(tracker, sequences, targets, *, legacy_recovery=False,
                  tasks=None, planning_roots=(), leaving=(), milestones=None, releases=None):
    """Return detached impact and a validated hypothetical final view.

    ``sequences`` is the complete post-transfer mapping, not one edited list.
    ``legacy_recovery`` is reserved for reproducing an already durable 25.02
    intent whose original signature has been verified. It retains that writer's
    treatment of pre-existing ordinary completed claims and selection blockers;
    new requests always use the complete 25.03 correction-root rules.
    Only the internal return value contains a Tracker. All public projections
    remove it and remain detached from the captured source and request.
    """
    definitions = copy(tracker)
    definitions.tasks = tracker.tasks if tasks is None else tasks
    definitions.units = {}
    for task in definitions.tasks.values():
        definitions.units.setdefault(task.key, []).append(task.id)
    membership = _validate_structure(definitions, sequences)
    # The shared validator supplies typed cycle witnesses; never classify an
    # arbitrary invalid-data error by matching its human-readable message.
    if milestones is not None:
        definitions.milestones = milestones
    if releases is not None:  # staged bulk release declarations (48.04)
        definitions.releases = releases
    staged = _view(definitions, tasks=definitions.tasks, sequences=sequences, check_completion=False)
    staged.sequence_membership = membership
    old_edges = {i: effective_dependencies(tracker, i) if i in tracker.tasks else [] for i in staged.tasks}
    new_edges = {i: effective_dependencies(staged, i) for i in staged.tasks}
    dependency_changes = {
        i: dict(before=old_edges[i], after=new_edges[i],
                removed=[e for e in old_edges[i] if e not in new_edges[i]],
                added=[e for e in new_edges[i] if e not in old_edges[i]])
        for i in staged.tasks if old_edges[i] != new_edges[i]}
    old_gates, new_gates = gate_contexts(tracker), gate_contexts(staged)
    if milestones is not None:
        from .milestone_reorganization import review_contexts
        old_gates, new_gates = review_contexts(tracker, old_gates), review_contexts(staged, new_gates)
    gates = {i: dict(before=old_gates.get(i), after=new_gates[i]) for i in new_gates
             if old_gates.get(i) != new_gates[i]}

    # Changed acceptance context is an impact root even at a pending gate.
    # Retained completed work beyond a pending intermediate is not invisible.
    roots = {i: [dict(kind='gate_context_changed')] for i in gates}
    roots.update({i: [dict(kind='planning_commitment_changed')] for i in planning_roots})
    from .references import changes as reference_changes
    for ident, change in reference_changes(tracker, staged).items():
        roots.setdefault(ident, []).append(dict(kind='typed_reference_changed', **change))
    # Existing pre-acceptance receipts keep their original reconstruction. Once
    # frozen claims exist, semantic ordering/contract changes must also expose
    # their consumers even when all new prerequisites are already complete.
    if any(event.get('acceptance_digest') for rows in tracker.state.get('completions', {}).values() for event in rows):
        from .acceptance import scope_changes
        for gate, revisions in scope_changes(tracker, staged).items():
            roots.setdefault(gate, []).append(dict(kind='acceptance_scope_changed', **revisions))
    remaining = set(tracker.done)
    while True:
        previous = set(roots)
        for ident in tracker.tasks:
            missing = [e for e in new_edges[ident] if e['prerequisite'] not in remaining]
            if (ident in remaining and missing and ident not in roots and
                    (not legacy_recovery or old_edges[ident] != new_edges[ident])):
                roots[ident] = [dict(kind='unfinished_prerequisites', dependencies=missing)]
        for name, sequence in sequences.items():
            for violation in _prefix(sequence.items, remaining)['violations']:
                ident = violation['task']
                if ident not in roots:
                    roots[ident] = [dict(kind='completed_prefix', sequence=name, **violation)]
        paths = _union_paths(tracker, staged, roots)
        reopened = set(paths).intersection(tracker.done)
        proposed_done = tracker.done - reopened
        if previous == set(roots) and proposed_done == remaining:
            break
        remaining = proposed_done

    current = tracker.state['current']
    old_blockers, new_blockers, new_missing, clear = [], [], [], []
    if current is not None:
        ident = current['task']
        old_blockers = tracker.blockers(tracker.tasks[ident].key)
        new_blockers = staged.blockers(staged.tasks[ident].key, done=remaining)
        old_missing = {row['task'] for row in old_blockers}
        new_missing = [row for row in new_blockers if row['task'] not in old_missing]
        if ident in leaving or ident in reopened or (new_blockers if legacy_recovery else new_missing):
            clear = [ident]
    selection = dict(before=deepcopy(current), after=None if clear else deepcopy(current),
                     before_blockers=old_blockers, after_blockers=new_blockers,
                     new_blockers=new_missing, requires_clear=bool(clear))

    # Validate the entire reconciled candidate without presenting those checkbox
    # or selection changes as applied, authorized, or successful delivery.
    tasks = {i: replace(t, done=False) if i in reopened else t for i, t in definitions.tasks.items()}
    state = deepcopy(tracker.state)
    holds = [i for i in leaving if i in state['deferrals']]
    for ident in holds:
        del state['deferrals'][ident]
    if clear:
        state['current'] = None
    corrected = _view(staged, tasks=tasks, state=state)
    prefixes = {name: dict(before=_prefix(sequence.items, tracker.done),
                           after=_prefix(sequence.items, remaining))
                for name, sequence in sequences.items()
                if name not in tracker.sequences or sequence.items != tracker.sequences[name].items or
                reopened.intersection(sequence.items)}
    completed_impact = {
        i: dict(before=True, after=False, **paths[i],
                causes=deepcopy(roots.get(i, [])),
                completion_records=deepcopy(tracker.state.get('completions', {}).get(i, [])))
        for i in tracker.tasks if i in reopened}
    relevant_gates = {i for i in new_gates if i in gates or i in dependency_changes or i in reopened or
                      i not in old_gates or
                      set(targets).intersection(old_gates[i]['group_members']) or
                      any(set(targets).intersection(items) for items in old_gates[i]['closing_sequences'].values()) or
                      any(set(targets).intersection(items) for items in new_gates[i]['closing_sequences'].values())}
    gate_effects = {
        i: dict(before=old_gates.get(i), after=new_gates[i],
                dependencies_before=old_edges[i], dependencies_after=new_edges[i],
                context_changed=i in gates, acknowledge_required=i in gates,
                complete_before=i in tracker.done, complete_after=i in remaining,
                reopen_required=i in reopened,
                closure_records=deepcopy(tracker.state.get('completions', {}).get(i, [])))
        for i in new_gates if i in relevant_gates}
    target_contexts = {
        i: dict(group=definitions.tasks[i].group, parent=definitions.tasks[i].parent,
                requires=list(definitions.tasks[i].metadata['requires']),
                after=list(definitions.tasks[i].metadata['after']),
                effective_before=old_edges[i], effective_after=new_edges[i],
                group_gates_before=[g for g in old_gates if i in old_gates[g]['group_members']],
                group_gates_after=[g for g in new_gates if i in new_gates[g]['group_members']])
        for i in targets}
    return dict(tracker=corrected, gates=gates, gate_effects=gate_effects,
                dependency_changes=dependency_changes, target_contexts=target_contexts,
                current_selection=selection, completed_impact=completed_impact,
                downstream_completed=[i for i in tracker.tasks if i in reopened and i not in targets],
                impact_roots=deepcopy(roots), completed_prefixes=prefixes,
                affected=[i for i in tracker.tasks if i in paths or i in targets or i in dependency_changes or i in clear],
                required_actions=dict(acknowledge_gates=sorted(gates), reopen=sorted(reopened),
                                      clear_selection=clear, cancel_deferrals=sorted(holds)),
                graph_validation=dict(contract='25.02-recovery' if legacy_recovery else '25.03',
                                      structural=True, completed_prefixes=True,
                                      completed_gates=True, hypothetical_corrections=bool(reopened or clear),
                                      completion_evidence=False))
