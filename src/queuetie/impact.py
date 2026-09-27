"""Deterministic lifecycle impact over the planner's effective work-unit graph."""
from __future__ import annotations
from collections import deque
from .errors import require


def effective_dependencies(tracker, ident):
    """Completion claims inherit every external prerequisite of their joint unit.

    Internal requires edges intentionally do not force co-members to reopen:
    those members may already be completed separately by the ordinary done verb.
    """
    members = tracker.units[tracker.tasks[ident].key]
    return [dict(task=ident, prerequisite=target, member=member, kinds=sorted(kinds))
            for member in members for target, kinds in tracker.edges[member].items()
            if target not in members]


def reverse_dependencies(tracker):
    """Structural reverse edges, including inherited joint-unit prerequisites."""
    reverse = {key: [] for key in tracker.tasks}
    for key in tracker.tasks:
        for edge in effective_dependencies(tracker, key):
            reverse[edge['prerequisite']].append(edge)
    return reverse


def dependant_paths(tracker, ident, *, reverse=None):
    """One deterministic shortest path to each dependant; internal edges are not barriers."""
    require(isinstance(ident, str) and ident in tracker.tasks, f'unknown live task {ident}', code='unknown_identity')
    reverse = reverse_dependencies(tracker) if reverse is None else reverse
    paths = {ident: []}
    queue = deque([ident])
    while queue:
        target = queue.popleft()
        for edge in reverse[target]:
            owner = edge['task']
            if owner not in paths:
                paths[owner] = paths[target] + [edge]
                queue.append(owner)
    return paths


def reopen_impact(tracker, ident):
    require(isinstance(ident, str) and ident in tracker.tasks, f'unknown live task {ident}', code='unknown_identity')
    require(ident in tracker.done, f'{ident} is not complete; there is no completion to reopen', code='conflict')
    from .disposition_inspection import inspection_planning

    def captured_fields(key):
        task = tracker.tasks[key]
        return dict(disposition=task.disposition, complete=task.done,
                    state='done' if task.done else 'pending',
                    delivery_membership=tracker.delivery_membership(key),
                    **inspection_planning(tracker, key))

    paths = dependant_paths(tracker, ident)
    affected = [dict(task=key, title=task.title, direct=len(paths[key]) == 1,
                     path=paths[key], optional=task.group in tracker.optional_groups,
                     model_override=task.model_override, **captured_fields(key))
                for key, task in tracker.tasks.items()
                if key != ident and key in paths and task.done]
    return dict(task=ident, operation='reopen', affected=affected, model_override=tracker.tasks[ident].model_override,
                **captured_fields(ident),
                required_also=[row['task'] for row in affected],
                pending_dependants=[key for key in tracker.tasks if key in paths and key not in tracker.done],
                policy='Name every affected completed item with --also; pending dependants are not changed.')


def decisions(impact, also):
    require(not isinstance(also, str), 'also must be a sequence of task IDs')
    try:
        chosen = list(also)
    except TypeError:
        require(False, 'also must be a sequence of task IDs')
    require(all(isinstance(i, str) for i in chosen), 'also must contain task IDs')
    require(len(chosen) == len(set(chosen)), 'duplicate affected-item decision')
    required = impact['required_also']
    return dict(missing_decisions=[i for i in required if i not in chosen],
                unexpected_decisions=sorted(set(chosen) - set(required)),
                can_apply=set(chosen) == set(required))


def require_decisions(impact, also):
    result = decisions(impact, also)
    relationships = '; '.join(
        row['task'] + ': ' + ' -> '.join(
            edge['prerequisite'] + ' [' + ', '.join(edge['kinds']) + '] ' + edge['task']
            for edge in row['path']) for row in impact['affected'])
    require(result['can_apply'], 'reopen requires exact affected-item decisions; missing --also: ' +
            (', '.join(result['missing_decisions']) or 'none') + '; unexpected: ' +
            (', '.join(result['unexpected_decisions']) or 'none') +
            ('. Relationships: ' + relationships if relationships else ''), code='conflict')
