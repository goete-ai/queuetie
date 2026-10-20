"""Container start barriers, stored once and inherited by every member.

A sequence, milestone or release may declare ``start`` prerequisites in its own
catalogue metadata. Edges are derived for every current implementation member
whenever a snapshot is built, exactly like sequence ordering edges, so members
added later inherit them and removing the declaration releases them all.
The container's closing/acceptance gate is not a member: it already depends on
its implementation members, so it is reached through them. Nothing here is
inferred from names, labels or version order.
"""
from __future__ import annotations

from copy import deepcopy

from .errors import require

KINDS = ('sequence', 'milestone', 'release')
RELATIONS = ('requires', 'after')


def validate(value, owner):
    """Check one stored ``start`` object; canonical form omits empty lists."""
    require(isinstance(value, dict) and value and set(value) <= set(RELATIONS),
            f'{owner}: start barrier must contain nonempty requires and/or after lists')
    for relation, refs in value.items():
        require(isinstance(refs, list) and refs and all(isinstance(r, str) and r for r in refs),
                f'{owner}: start barrier {relation} must be a nonempty list of references')
        require(len(refs) == len(set(refs)), f'{owner}: duplicate start barrier reference', code='conflict')
    return {relation: list(value[relation]) for relation in RELATIONS if relation in value}


def field(start):
    """The metadata field to merge into a container declaration."""
    return {'start': {r: list(start[r]) for r in RELATIONS if start.get(r)}} if start and any(start.values()) else {}


def assign(tracker, start, requires=None, after=None):
    """Replace supplied relation lists, canonicalizing aliases like task fields."""
    result = {r: list(start.get(r, ())) for r in RELATIONS}
    for relation, values in (('requires', requires), ('after', after)):
        if values is not None:
            require(isinstance(values, (list, tuple)) and all(isinstance(i, str) for i in values),
                    f'start {relation} must be a list of references', code='invalid_arguments')
            result[relation] = [tracker.resolve_reference(i) for i in values]
            require(len(result[relation]) == len(set(result[relation])),
                    f'duplicate start {relation} reference', code='invalid_arguments')
    return {r: v for r, v in result.items() if v}


def entity(tracker, kind, name):
    containers = getattr(tracker, kind + 's')
    require(name in containers, f'unknown {kind} {name}', code='unknown_identity')
    return containers[name]


def members(tracker, kind, name):
    """Current planned implementation members, with joint units taken whole."""
    container = entity(tracker, kind, name)
    if kind == 'sequence':
        ids = [i for i in container.items if i in tracker.tasks and not tracker.tasks[i].gate]
    elif kind == 'milestone':
        ids = list(container.items)
    else:
        ids = []
        for row in container.commitments:
            if 'task' in row:
                ids.append(row['task'])
            else:
                ids.extend(tracker.milestones[row['milestone']].items)
    units = {tracker.tasks[i].key for i in ids if i in tracker.tasks}
    return sorted(i for key in units for i in tracker.units[key] if tracker.tasks[i].disposition == 'planned')


def own_scope(tracker, kind, name, implementation):
    """Identities a container's barrier may never require."""
    container = entity(tracker, kind, name)
    own = set(implementation)
    if kind == 'sequence':
        own.update(i for i in container.items if i in tracker.tasks)
    else:
        own.add(container.gate)
        if kind == 'release':
            own.update(tracker.milestones[row['milestone']].gate for row in container.commitments if 'milestone' in row)
    return own


def provenance(kind, name):
    return f'start barrier of {kind} {name}'


def declarations(tracker):
    """Every declared barrier, keyed by its canonical dependent boundary."""
    return {f'{kind}:{name}:start': deepcopy(container.start_barrier)
            for kind in KINDS for name, container in getattr(tracker, kind + 's').items() if container.start_barrier}


def derive(tracker, add):
    """Add inherited member edges through the planner's own edge function."""
    from .references import parse
    for kind in KINDS:
        for name, container in getattr(tracker, kind + 's').items():
            if not container.start_barrier:
                continue
            implementation = members(tracker, kind, name)
            own = own_scope(tracker, kind, name, implementation)
            for relation, refs in container.start_barrier.items():
                for reference in refs:
                    parts = parse(reference)
                    require(not (parts and parts[:2] == (kind, name)),
                            f'{kind} {name}: a start barrier cannot require its own {parts[2] if parts else "scope"}',
                            code='conflict', details={'reason': 'barrier_self_reference', 'dependent': f'{kind}:{name}:start',
                                                      'reference': reference})
                    targets = tracker.expand(reference)
                    overlap = sorted(own.intersection(targets))
                    require(not overlap, f'{kind} {name}: start barrier {reference} requires its own members or gate {overlap}',
                            code='conflict', details={'reason': 'barrier_self_reference', 'dependent': f'{kind}:{name}:start',
                                                      'reference': reference, 'tasks': overlap})
                    for member in implementation:
                        for target in targets:
                            add(member, target, relation)
                            add(member, target, provenance(kind, name))


def inherited(tracker):
    """Detached rows per member: which container imposes which reference."""
    result = {}
    for kind in KINDS:
        for name, container in getattr(tracker, kind + 's').items():
            if not container.start_barrier:
                continue
            implementation = members(tracker, kind, name)
            for relation, refs in container.start_barrier.items():
                for reference in refs:
                    row = dict(dependent=f'{kind}:{name}:start', kind=kind, identity=name, relation=relation,
                               reference=reference, provenance=provenance(kind, name),
                               targets=sorted(tracker.expand(reference)))
                    for member in implementation:
                        result.setdefault(member, []).append(deepcopy(row))
    return {i: sorted(rows, key=lambda r: (r['dependent'], r['relation'], r['reference'])) for i, rows in sorted(result.items())}


def changes(before, after):
    old, new = inherited(before), inherited(after)
    return {i: dict(before=old.get(i, []), after=new.get(i, [])) for i in sorted(old.keys() | new.keys())
            if old.get(i, []) != new.get(i, [])}


def preview(before, after):
    """Barrier fields for previews; absent when neither generation declares any."""
    old, new = declarations(before), declarations(after)
    if not old and not new:
        return {}
    return dict(start_barriers={key: dict(before=old.get(key), after=new.get(key))
                                for key in sorted(old.keys() | new.keys()) if old.get(key) != new.get(key)},
                barrier_changes=changes(before, after))


def inspect(tracker, reference):
    """Detached barrier inspection for ``prerequisites KIND:NAME:start``."""
    from .references import closure, parse
    kind, name, _ = parse(reference)
    container = entity(tracker, kind, name)
    implementation = members(tracker, kind, name)
    rows = []
    for relation, refs in container.start_barrier.items():
        for ref in refs:
            targets = sorted(tracker.expand(ref))
            reached = closure(tracker, targets)
            rows.append(dict(relation=relation, reference=ref, targets=targets, closure=reached,
                             blockers=[dict(task=i, status=tracker.status(i)['status']) for i in reached if i not in tracker.done],
                             complete=all(i in tracker.done for i in reached)))
    return dict(reference=reference, kind=kind, identity=name, boundary='start', start=deepcopy(container.start_barrier),
                members=implementation, empty=not container.start_barrier, provenance=provenance(kind, name), barriers=rows,
                blocked_members=[i for i in implementation if i not in tracker.done and
                                 any(not row['complete'] for row in rows)],
                complete=all(row['complete'] for row in rows))


def acceptance_targets(tracker):
    """Acceptance gates named by barriers, per planned member, for 31.07 parity."""
    from .references import parse
    result = {}
    for member, rows in inherited(tracker).items():
        for row in rows:
            parts = parse(row['reference'])
            if parts and parts[2] == 'acceptance':
                result.setdefault(member, set()).update(row['targets'])
    return result
