"""Typed prerequisite intent resolved through the native task graph.

Only authored strings are stored. Bindings are detached observations of one
snapshot, used by previews, correction impact and frozen acceptance evidence.
"""
from __future__ import annotations

from copy import deepcopy
import re

from .catalogue import ID
from .errors import require
from .sequences import SEQUENCE_ID

BOUNDARIES = {'task': {'completion'}, 'sequence': {'implementation', 'acceptance', 'start'},
              'milestone': {'acceptance', 'start'}, 'release': {'acceptance', 'start'}}


def candidates(tracker, *, dependent=False, start=False):
    result = [f'task:{i}:completion' for i in tracker.tasks]
    for kind in ('sequence', 'milestone', 'release'):
        for name, entity in getattr(tracker, kind + 's').items():
            if start:
                result.append(f'{kind}:{name}:start')
            if kind == 'sequence':
                if not dependent:
                    result.append(f'sequence:{name}:implementation')
                if not entity.items or not tracker.tasks[entity.items[-1]].gate:
                    continue
            result.append(f'{kind}:{name}:acceptance')
    return sorted(result)


def parse(value):
    require(isinstance(value, str), 'prerequisite reference must be text', code='invalid_arguments')
    if ':' not in value:
        return None
    parts = value.split(':')
    require(len(parts) == 3 and parts[0] in BOUNDARIES and parts[2] in BOUNDARIES[parts[0]],
            'typed reference requires kind:identity:boundary (task completion; sequence implementation or acceptance; '
            'milestone/release acceptance; container start only as a dependent)', code='invalid_arguments')
    kind, ident, boundary = parts
    require(bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*' if kind == 'task' else SEQUENCE_ID, ident)),
            'invalid typed reference identity', code='invalid_arguments')
    return kind, ident, boundary


def normalize(value, resolve):
    """Canonicalize task aliases without resolving proposed container bindings."""
    parts = parse(value)
    if parts is None:
        return resolve(value)
    kind, ident, boundary = parts
    if kind == 'task':
        ident = resolve(ident)
        require(bool(re.fullmatch(ID, ident)), 'typed task reference requires one task, not a gate group',
                code='invalid_arguments')
    return f'{kind}:{ident}:{boundary}'


def binding(tracker, reference):
    parts = parse(reference)
    require(parts is not None, 'expected a typed reference', code='invalid_arguments')
    kind, ident, boundary = parts
    require(boundary != 'start', f'{reference}: a start boundary is valid only as a dependent', code='invalid_arguments',
            details={'reason': 'start_not_prerequisite', 'reference': reference})
    if kind == 'task':
        # Persisted references must be canonical: alias reassignment must never
        # retarget a stored obligation. Authoring resolves aliases before storage.
        require(ident in tracker.tasks, f'unknown live task {ident}; store its canonical task ID', code='unknown_identity')
        targets, scope = [ident], dict(unit=sorted(tracker.units[tracker.tasks[ident].key]))
    else:
        entities = getattr(tracker, kind + 's')
        require(ident in entities, f'unknown {kind} {ident}', code='unknown_identity')
        entity = entities[ident]
        if kind == 'sequence':
            targets = ([i for i in entity.items if not tracker.tasks[i].gate]
                       if boundary == 'implementation' else [tracker.closing_gate(ident)])
            scope = dict(items=list(entity.items), description=entity.description)
        elif kind == 'milestone':
            targets = [entity.gate]
            scope = dict(items=sorted(entity.items), gate=entity.gate, description=entity.description)
        else:
            targets = [entity.gate]
            scope = dict(commitments=deepcopy(list(entity.commitments)), gate=entity.gate, description=entity.description)
    expanded = sorted(targets) if kind == 'task' else sorted({i for target in targets for i in tracker.units[tracker.tasks[target].key]})
    return dict(reference=reference, kind=kind, identity=ident, boundary=boundary,
                targets=expanded, scope=scope)


def dependent(tracker, value, *, start=False):
    """Resolve a dependent to its gate/task, or a ``start`` boundary when allowed."""
    canonical = normalize(value, tracker.resolve_id)
    parts = parse(canonical)
    if parts is None:
        require(canonical in tracker.tasks, f'unknown live task {canonical}', code='unknown_identity')
        return canonical
    if parts[2] == 'start':
        require(start, f'{canonical}: name the container acceptance here; start barriers are edited with prerequisites',
                code='invalid_arguments')
        from .barriers import entity
        entity(tracker, parts[0], parts[1])
        return canonical
    row = binding(tracker, canonical)
    require(row['boundary'] != 'implementation', 'a dependent container must name acceptance', code='invalid_arguments')
    return (row['identity'] if row['kind'] == 'task' else row['targets'][0])


def bindings(tracker, *, graph=True):
    result = {ident: [dict(binding(tracker, ref), relation=kind)
                   for kind in ('requires', 'after') for ref in sorted(task.metadata[kind]) if parse(ref)]
            for ident, task in tracker.tasks.items()
            if any(parse(ref) for kind in ('requires', 'after') for ref in task.metadata[kind])}
    if graph:
        # Rows sharing targets share one closure, and each task's edges are sorted
        # once; every row still gets its own detached lists (46.01).
        reached, edges = {}, {}
        for rows in result.values():
            for row in rows:
                key = tuple(row['targets'])
                if key not in reached:
                    reached[key] = closure(tracker, row['targets'])
                prerequisites = {}
                for i in reached[key]:
                    if i not in edges:
                        edges[i] = [(t, sorted(k)) for t, k in sorted(tracker.edges[i].items())]
                    prerequisites[i] = {t: list(k) for t, k in edges[i]}
                row['prerequisites'] = prerequisites
    return result


def changes(before, after, *, old=None, new=None):
    """`old`/`new` are the generations' bindings when the caller already has them."""
    old = bindings(before) if old is None else old
    new = bindings(after) if new is None else new
    return {i: dict(before=old.get(i, []), after=new.get(i, [])) for i in sorted(old.keys() | new.keys())
            if old.get(i, []) != new.get(i, [])}


def closure(tracker, targets):
    reached, pending = set(), list(targets)
    while pending:
        ident = pending.pop()
        if ident in reached:
            continue
        reached.add(ident)
        pending.extend(tracker.units[tracker.tasks[ident].key])
        pending.extend(tracker.edges[ident])
    return sorted(reached)


def inspect(tracker, reference):
    canonical = normalize(reference, tracker.resolve_reference)
    if (parse(canonical) or (None, None, None))[2] == 'start':
        from .barriers import inspect as barrier
        return barrier(tracker, canonical)
    row = binding(tracker, canonical) if parse(canonical) else dict(reference=canonical, targets=tracker.expand(canonical))
    reached = closure(tracker, row['targets'])
    result = dict(row, closure=reached, empty=not row['targets'],
                  prerequisites={i: {t: list(k) for t, k in tracker.edges[i].items()} for i in reached},
                  blockers=[dict(task=i, status=tracker.status(i)['status']) for i in reached if i not in tracker.done],
                  complete=all(i in tracker.done for i in reached))
    if row.get('boundary') == 'acceptance' and tracker._files is not None:
        # Published inspection can distinguish a checked historical gate from
        # current recorded acceptance. Pure staged previews have no journal view.
        gate = row['targets'][0]
        if gate in tracker.acceptance_gates:
            from .acceptance import status
            from .validation import validate_journal
            result['acceptance'] = status(tracker, validate_journal(tracker, tracker.file_bytes('done')), gate)
        else:
            result['acceptance'] = dict(state='unknown' if gate in tracker.done else 'pending', accepted=False)
    return result


def acceptance_gates(tracker):
    rows = {i: values for i, values in bindings(tracker, graph=False).items() if tracker.tasks[i].disposition == 'planned'}
    gates = set(tracker.scoped_gates)
    gates.update(i for i, records in tracker.state.get('completions', {}).items()
                 if i in tracker.tasks and tracker.tasks[i].gate and any(r.get('acceptance_digest') for r in records))
    for values in rows.values():
        gates.update(i for row in values if row['boundary'] == 'acceptance' for i in row['targets'])
    from .barriers import acceptance_targets
    for values in acceptance_targets(tracker).values():
        gates.update(values)
    if rows:
        # Gates whose closure reaches a typed consumer: one reverse traversal
        # from the consumers, not one closure per gate.
        dependents = {}
        for ident, task in tracker.tasks.items():
            for prerequisite in (*tracker.units[task.key], *tracker.edges[ident]):
                dependents.setdefault(prerequisite, []).append(ident)
        reached, pending = set(), list(rows)
        while pending:
            ident = pending.pop()
            if ident not in reached:
                reached.add(ident)
                pending.extend(dependents.get(ident, ()))
        gates.update(i for i in reached if tracker.tasks[i].gate)
    return gates


def require_acceptance(tracker, journal, ident):
    from .acceptance import shared, status
    reached = closure(tracker, [ident])
    targets = {i for owner, rows in bindings(tracker, graph=False).items() if owner in reached
               for row in rows if row['boundary'] == 'acceptance' for i in row['targets']}
    from .barriers import acceptance_targets
    targets.update(i for owner, values in acceptance_targets(tracker).items() if owner in reached for i in values)
    context = shared(tracker) if len(targets) > 1 else {}
    missing = sorted(i for i in targets if not status(tracker, journal, i, **context)['accepted'])
    require(not missing, f'{ident}: typed prerequisite acceptance is pending or unknown: {missing}',
            code='unmet_prerequisites', details={'reason': 'acceptance_pending', 'gates': missing})


def validate_frozen(scope):
    """Check retained intent/expansion/provenance without consulting live names."""
    rows = scope['references']
    require(isinstance(rows, dict) and rows.keys() <= scope['edges'].keys(), 'invalid frozen typed consumers')
    for owner, values in rows.items():
        require(isinstance(values, list) and bool(values), 'invalid frozen typed references')
        seen = set()
        for row in values:
            require(isinstance(row, dict) and set(row) == {'reference', 'kind', 'identity', 'boundary', 'targets', 'scope', 'relation', 'prerequisites'},
                    'invalid frozen typed reference fields')
            parts = parse(row['reference'])
            require(parts == (row['kind'], row['identity'], row['boundary']) and row['relation'] in ('requires', 'after'),
                    'frozen typed intent differs')
            key = (row['relation'], row['reference'])
            require(key not in seen, 'duplicate frozen typed reference')
            seen.add(key)
            targets, captured = row['targets'], row['scope']
            require(isinstance(targets, list) and all(isinstance(i, str) for i in targets) and
                    targets == sorted(set(targets)) and set(targets) <= scope['edges'].keys(), 'invalid frozen typed expansion')
            kind, ident, boundary = parts
            if kind == 'task':
                require(ident in scope['units'] and captured == dict(unit=scope['units'][ident]), 'invalid frozen task binding')
                expected = [ident]
            else:
                fields = ({'items', 'description'} if kind == 'sequence' else
                          {'items', 'description', 'gate'} if kind == 'milestone' else {'commitments', 'description', 'gate'})
                require(isinstance(captured, dict) and set(captured) == fields and isinstance(captured['description'], str),
                        'invalid frozen entity binding')
                if kind in ('sequence', 'milestone'):
                    items = captured['items']
                    require(isinstance(items, list) and all(isinstance(i, str) and re.fullmatch(ID, i) for i in items)
                            and len(set(items)) == len(items), 'invalid frozen entity membership')
                if kind == 'sequence':
                    require(boundary != 'acceptance' or items and items[-1].startswith('G'), 'ungated frozen acceptance')
                    named = [i for i in items if not i.startswith('G')] if boundary == 'implementation' else [items[-1]]
                else:
                    named = [captured['gate']]
                    require(isinstance(named[0], str) and named[0].startswith('G'), 'invalid frozen acceptance gate')
                    contract = scope['contracts'].get(named[0], {}).get(kind)
                    expected_contract = (dict(id=ident, description=captured['description'], members=captured['items'])
                                         if kind == 'milestone' else None)
                    require(contract == expected_contract if kind == 'milestone' else
                            isinstance(contract, dict) and all(contract.get(k) == v for k, v in
                                dict(id=ident, description=captured['description'], commitments=captured['commitments']).items()),
                            'frozen entity contract differs from acceptance binding')
                require(all(i in scope['units'] for i in named), 'frozen expansion omits named tasks')
                expected = sorted({i for target in named for i in scope['units'][target]})
            require(targets == expected, 'frozen typed expansion differs from exact scope')
            reached, pending = set(), list(targets)
            while pending:
                item = pending.pop()
                if item in reached: continue
                reached.add(item)
                pending.extend(scope['units'][item])
                pending.extend(scope['edges'][item])
            require(row['prerequisites'] == {i: scope['edges'][i] for i in sorted(reached)},
                    'frozen typed prerequisite closure differs')
            for target in targets:
                kinds = scope['edges'][owner].get(target, [])
                require(row['relation'] in kinds and 'typed ' + row['relation'] + ' ' + row['reference'] in kinds,
                        'frozen typed edge provenance differs')
        actual = {(kind.split(' ', 2)[1], kind.split(' ', 2)[2]) for kinds in scope['edges'][owner].values()
                  for kind in kinds if kind.startswith('typed ')}
        require(actual <= seen, 'frozen typed edge lacks intent')
    require(all(owner in rows for owner, edges in scope['edges'].items()
                if any(k.startswith('typed ') for kinds in edges.values() for k in kinds)), 'missing frozen typed consumer')
    boundary = scope['boundary']
    if boundary is not None:
        require(scope['milestone'] is None and scope.get('release') is None and
                isinstance(boundary, dict) and set(boundary) == {'sequences'} and isinstance(boundary['sequences'], dict),
                'invalid frozen root boundary')
        for name, row in boundary['sequences'].items():
            require(isinstance(name, str) and re.fullmatch(SEQUENCE_ID, name) and isinstance(row, dict) and
                    set(row) == {'items', 'description'} and isinstance(row['description'], str) and
                    row['items'] == scope['sequences'].get(name) and row['items'] and row['items'][-1] == scope['gate'],
                    'frozen sequence acceptance differs')
