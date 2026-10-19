"""Detached current delivery reports over the planner's graph and native evidence."""
from copy import deepcopy

from .errors import require
from .inventory import inventory
from .milestones import ownership_coverage
from .releases import coverage, prerequisite_paths


def _journal(tracker, journal):
    if journal is not None:
        return journal
    from .validation import validate_journal
    return validate_journal(tracker, tracker.file_bytes('done'))


def _page(tracker, ids, filters):
    filters = dict(filters)
    limit, offset = filters.pop('limit', None), filters.pop('offset', 0)
    # Reuse native filter validation and ordering, then page within this scope.
    require(limit is None or type(limit) is int and limit > 0, 'limit must be a positive integer', code='invalid_arguments')
    require(type(offset) is int and offset >= 0, 'offset must be a nonnegative integer', code='invalid_arguments')
    all_rows = inventory(tracker, **filters)
    ordered = all_rows['items']
    matches = [r for r in ordered if r['task'] in ids]
    page = matches[offset:None if limit is None else offset + limit]
    following = offset + len(page)
    return page, dict(total=len(ids), matched=len(matches), displayed=len(page), limit=limit, offset=offset,
                      next_offset=following if following < len(matches) else None, filters=all_rows['filters']), matches


def _counts(tracker, ids):
    rows = [tracker.status(i) for i in ids if i in tracker.tasks]
    return dict(total=len(rows), done=sum(r['complete'] for r in rows),
                remaining=sum(not r['complete'] for r in rows), runnable=sum(r['selectable'] for r in rows),
                blocked=sum(not r['complete'] and bool(r['blockers']) for r in rows),
                deferred=sum(not r['complete'] and r['deferred'] for r in rows))


def _inventories(tracker):
    return {d:inventory(tracker,dispositions=[d],states=['pending','done'])['items'] for d in ('unplanned','rejected')}


def _blockers(tracker, members, roots, visible):
    result = []
    for root in roots:
        if root not in tracker.tasks or root in tracker.done:
            continue
        for target,path in prerequisite_paths(tracker,root).items():
            if target == root or target in tracker.done:
                continue
            result.append(dict(member=root,task=target,title=tracker.tasks[target].title,path=path,
                               outside_scope=target not in members,outside_filter=target not in visible,
                               status=tracker.status(target)['status']))
    return result


def _report(tracker, kind, ident, *, journal=None, **filters):
    journal = _journal(tracker, journal)
    scopes = tracker.milestones if kind == 'milestone' else tracker.releases
    require(ident in scopes, f'unknown {kind} {ident}', code='unknown_identity')
    entity = scopes[ident]
    covered = coverage(tracker, ident) if kind == 'release' else ownership_coverage(tracker)
    members = sorted(entity.items if kind == 'milestone' else covered['implementation'])
    page, pagination, matches = _page(tracker, set(members), filters)
    paths = prerequisite_paths(tracker, entity.gate)
    gates = sorted(i for i in paths if tracker.tasks[i].gate)
    from .acceptance import status as acceptance_status
    accepted = acceptance_status(tracker, journal, entity.gate)
    accepted_gates = {g: acceptance_status(tracker, journal, g) for g in gates if g in tracker.acceptance_gates}
    implementation = _counts(tracker, members)
    units = {tracker.tasks[i].key for i in members if i in tracker.tasks}
    unit_rows = [dict(unit=key, members=list(tracker.units[key]),
                      complete=all(i in tracker.done for i in tracker.units[key]),
                      runnable=any(tracker.status(i)['selectable'] for i in tracker.units[key])) for key in sorted(units)]
    # Compute diagnostics over the entire scope, before filters or pagination.
    visible = {r['task'] for r in matches}
    blockers = _blockers(tracker, {*members,entity.gate}, [*members,entity.gate], visible)
    gate = tracker.tasks[entity.gate]
    history = [dict(cycle=r.cycle, digest=r.digest, snapshot=deepcopy(r.acceptance))
               for r in journal.by_task.get(gate.id, ()) if r.acceptance is not None]
    inventories = _inventories(tracker)
    return dict(**{kind:ident}, title=entity.title, description=entity.description,
        items=members, members=page, pagination=pagination,
        total=len(members), done=implementation['done'], pending=implementation['remaining'],
        implementation_complete=implementation['remaining'] == 0,
        implementation_finished_acceptance_pending=bool(members) and implementation['remaining'] == 0 and not accepted['accepted'],
        status='empty' if not members else 'done' if implementation['remaining'] == 0 else 'pending',
        counts=dict(implementation=implementation, gates={**_counts(tracker,gates),
                     'accepted':sum(v['accepted'] for v in accepted_gates.values())},
                    units=dict(total=len(units), done=sum(r['complete'] for r in unit_rows),
                               runnable=sum(r['runnable'] for r in unit_rows))),
        matched_counts=_counts(tracker, [r['task'] for r in matches]), units=unit_rows,
        gate=dict(task=gate.id, complete=gate.done, prerequisite_ready=not tracker.blockers(gate.key),
                  acceptance_ready=not tracker.blockers(gate.key) and (kind != 'release' or covered['valid'] and
                      all(v['accepted'] for g,v in accepted_gates.items() if g != gate.id)),
                  selectable=tracker.status(gate.id)['selectable'],
                  dependencies=[dict(task=i,kinds=list(k),complete=i in tracker.done) for i,k in tracker.edges[gate.id].items()]),
        acceptance=accepted, acceptance_history=history, prerequisite_acceptance=accepted_gates,
        blockers=blockers, coverage=covered, ownership=ownership_coverage(tracker),
        inventory=inventories, inventory_counts={k:len(v) for k,v in inventories.items()},
        planning_scope='explicit declared commitments; filters do not change scope, dependencies or acceptance',
        acceptance_notice='Only the gate\'s own recorded acceptance accepts this scope; implementation counts do not.')


def milestone_status(tracker, ident=None, *, journal=None, **filters):
    journal = _journal(tracker, journal)
    if ident is None:
        return dict(milestones=[_report(tracker,'milestone',name,journal=journal,**filters) for name in tracker.milestones],
                    ownership=ownership_coverage(tracker))
    return _report(tracker, 'milestone', ident, journal=journal, **filters)


def release_status(tracker, ident=None, *, journal=None, **filters):
    journal = _journal(tracker, journal)
    if ident is None:
        return dict(releases=[_report(tracker,'release',name,journal=journal,**filters) for name in tracker.releases])
    return _report(tracker, 'release', ident, journal=journal, **filters)


def delivery_status(tracker, *, journal=None, **filters):
    journal = _journal(tracker, journal)
    members = {i for i,t in tracker.tasks.items() if not t.gate and t.disposition == 'planned'}
    page, pagination, matches = _page(tracker, members, filters)
    units = {tracker.tasks[i].key for i in members}
    inventories = _inventories(tracker)
    from .acceptance import status as acceptance_status
    gates = {i for i,t in tracker.tasks.items() if t.gate}
    return dict(view='delivery', counts=dict(implementation=_counts(tracker,members),
                gates={**_counts(tracker,gates), 'accepted':sum(acceptance_status(tracker,journal,g)['accepted'] for g in tracker.acceptance_gates)},
                units=dict(total=len(units),done=sum(all(i in tracker.done for i in tracker.units[k]) for k in units),
                           runnable=sum(any(tracker.status(i)['selectable'] for i in tracker.units[k]) for k in units))),
                matched_counts=_counts(tracker,[r['task'] for r in matches]), members=page, pagination=pagination,
                blockers=_blockers(tracker,members,sorted(members),{r['task'] for r in matches}),
                milestones=milestone_status(tracker,journal=journal,**filters)['milestones'],
                releases=release_status(tracker,journal=journal,**filters)['releases'],
                ownership=ownership_coverage(tracker),
                inventory=inventories,inventory_counts={d:len(rows) for d,rows in inventories.items()})
