"""Detached current delivery reports over the planner's graph and native evidence."""
from collections import deque
from copy import deepcopy

from .errors import require
from .impact import effective_dependencies
from .inventory import inventory
from .milestones import ownership_coverage
from .releases import coverage, prerequisite_paths

# 39.01: "summary" (default) reports counts and the distinct blockers outside
# the filter or scope; "frontier" lists each member's nearest unfinished
# prerequisites with paths; "paths" lists every unfinished transitive prerequisite.
BLOCKER_DETAILS = ('summary', 'frontier', 'paths')
BLOCKER_NOTICES = dict(
    summary=('summary: blocker counts and the distinct blocking tasks outside the filter or scope, without paths. '
             'Request blocker_detail "frontier" (CLI --blocker-detail frontier) for each member\'s nearest blockers '
             'with paths, or "paths" (CLI --blocker-paths) for every transitive prerequisite path.'),
    frontier=('frontier: each member\'s nearest unfinished prerequisites, reachable through completed work only; '
              'every other unfinished prerequisite waits behind one of them. Request blocker_detail "paths" '
              '(CLI --blocker-paths) for every transitive prerequisite path.'),
    paths=None)


def blocker_detail(filters):
    """Remove and validate the report-only blocker_detail option from a filter mapping."""
    detail = filters.pop('blocker_detail', 'summary')
    require(detail in BLOCKER_DETAILS, 'blocker_detail must be summary, frontier or paths', code='invalid_arguments')
    return detail


def frontier_paths(tracker, root):
    """Shortest paths to the nearest unfinished prerequisites of root.

    The search expands only through completed work, so each returned task is
    unfinished and reachable without passing another unfinished task. Every
    unfinished transitive prerequisite is either returned or reachable from one
    that is.
    """
    paths, pending, found = {root: []}, deque([root]), {}
    while pending:
        ident = pending.popleft()
        for edge in sorted(effective_dependencies(tracker, ident), key=lambda e:(e['prerequisite'],e['member'],e['kinds'])):
            target = edge['prerequisite']
            if target in paths:
                continue
            paths[target] = paths[ident] + [edge]
            if target in tracker.done:
                pending.append(target)
            else:
                found[target] = paths[target]
    return found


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


def _blockers(tracker, members, roots, visible, detail='summary'):
    """Report fields for the blockers of roots at one detail level.

    Counts always describe the frontier relation (each root's nearest
    unfinished prerequisites), so they are the same at every level.
    """
    require(detail in BLOCKER_DETAILS, 'blocker_detail must be summary, frontier or paths', code='invalid_arguments')
    statuses = {}

    def row(root, target, path):
        if target not in statuses:
            statuses[target] = tracker.status(target)['status']
        return dict(member=root, task=target, title=tracker.tasks[target].title, path=path,
                    outside_scope=target not in members, outside_filter=target not in visible,
                    status=statuses[target])
    roots = [r for r in roots if r in tracker.tasks and r not in tracker.done]
    frontier = [row(root, target, path) for root in roots for target, path in frontier_paths(tracker, root).items()]
    counts = dict(members_blocked=len({r['member'] for r in frontier}),
                  blocking_tasks=len({r['task'] for r in frontier}),
                  outside_filter=len({r['task'] for r in frontier if r['outside_filter']}),
                  outside_scope=len({r['task'] for r in frontier if r['outside_scope']}))
    if detail == 'frontier':
        rows = frontier
    elif detail == 'paths':
        rows = [row(root, target, path) for root in roots
                for target, path in prerequisite_paths(tracker, root).items()
                if target != root and target not in tracker.done]
    else:
        distinct = {}
        for r in frontier:
            if r['outside_filter'] or r['outside_scope']:
                entry = distinct.setdefault(r['task'], dict(task=r['task'], title=r['title'], status=r['status'],
                    outside_scope=r['outside_scope'], outside_filter=r['outside_filter'], blocked_members=0))
                entry['blocked_members'] += 1
        rows = [distinct[t] for t in sorted(distinct)]
    return dict(blockers=rows, blocker_counts=counts, blocker_detail=detail, blocker_notice=BLOCKER_NOTICES[detail])


def _report(tracker, kind, ident, *, journal=None, context=None, **filters):
    detail = blocker_detail(filters)
    journal = _journal(tracker, journal)
    scopes = tracker.milestones if kind == 'milestone' else tracker.releases
    require(ident in scopes, f'unknown {kind} {ident}', code='unknown_identity')
    entity = scopes[ident]
    covered = coverage(tracker, ident) if kind == 'release' else ownership_coverage(tracker)
    members = sorted(entity.items if kind == 'milestone' else covered['implementation'])
    page, pagination, matches = _page(tracker, set(members), filters)
    paths = prerequisite_paths(tracker, entity.gate)
    gates = sorted(i for i in paths if tracker.tasks[i].gate)
    from .acceptance import shared, status as acceptance_status
    context = shared(tracker) if context is None else context
    accepted = acceptance_status(tracker, journal, entity.gate, **context)
    accepted_gates = {g: acceptance_status(tracker, journal, g, **context) for g in gates if g in context['gates']}
    implementation = _counts(tracker, members)
    units = {tracker.tasks[i].key for i in members if i in tracker.tasks}
    unit_rows = [dict(unit=key, members=list(tracker.units[key]),
                      complete=all(i in tracker.done for i in tracker.units[key]),
                      runnable=any(tracker.status(i)['selectable'] for i in tracker.units[key])) for key in sorted(units)]
    # Compute diagnostics over the entire scope, before filters or pagination.
    visible = {r['task'] for r in matches}
    blocker_fields = _blockers(tracker, {*members,entity.gate}, [*members,entity.gate], visible, detail)
    gate = tracker.tasks[entity.gate]
    history = [dict(cycle=r.cycle, digest=r.digest, snapshot=deepcopy(r.acceptance))
               for r in journal.by_task.get(gate.id, ()) if r.acceptance is not None]
    inventories = _inventories(tracker)
    return dict(**{kind:ident}, title=entity.title, description=entity.description,
        **({'version': entity.version} if kind == 'release' and entity.version is not None else {}),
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
        **blocker_fields,
        coverage=covered, ownership=ownership_coverage(tracker),
        inventory=inventories, inventory_counts={k:len(v) for k,v in inventories.items()},
        planning_scope='explicit declared commitments; filters do not change scope, dependencies or acceptance',
        acceptance_notice='Only the gate\'s own recorded acceptance accepts this scope; implementation counts do not.')


def milestone_status(tracker, ident=None, *, journal=None, **filters):
    blocker_detail(dict(filters))  # validate even when there are no scopes
    journal = _journal(tracker, journal)
    if ident is None:
        from .acceptance import shared
        context = shared(tracker)
        return dict(milestones=[_report(tracker,'milestone',name,journal=journal,context=context,**filters)
                                for name in tracker.milestones],
                    ownership=ownership_coverage(tracker))
    return _report(tracker, 'milestone', ident, journal=journal, **filters)


def release_status(tracker, ident=None, *, journal=None, **filters):
    blocker_detail(dict(filters))  # validate even when there are no scopes
    journal = _journal(tracker, journal)
    if ident is None:
        from .acceptance import shared
        context = shared(tracker)
        return dict(releases=[_report(tracker,'release',name,journal=journal,context=context,**filters)
                              for name in tracker.releases])
    return _report(tracker, 'release', ident, journal=journal, **filters)


DELIVERY_PAGE_SIZE = 50


def delivery_status(tracker, *, journal=None, **filters):
    detail = blocker_detail(filters)
    # 39.01: page members by default, like review and rejected inventories;
    # limit=None explicitly requests every member.
    filters.setdefault('limit', DELIVERY_PAGE_SIZE)
    journal = _journal(tracker, journal)
    members = {i for i,t in tracker.tasks.items() if not t.gate and t.disposition == 'planned'}
    page, pagination, matches = _page(tracker, members, filters)
    units = {tracker.tasks[i].key for i in members}
    inventories = _inventories(tracker)
    from .acceptance import shared, state as acceptance_state
    gates = {i for i,t in tracker.tasks.items() if t.gate}
    context = shared(tracker)
    return dict(view='delivery', counts=dict(implementation=_counts(tracker,members),
                gates={**_counts(tracker,gates), 'accepted':sum(acceptance_state(tracker,journal,g,**context)['accepted'] for g in context['gates'])},
                units=dict(total=len(units),done=sum(all(i in tracker.done for i in tracker.units[k]) for k in units),
                           runnable=sum(any(tracker.status(i)['selectable'] for i in tracker.units[k]) for k in units))),
                matched_counts=_counts(tracker,[r['task'] for r in matches]), members=page, pagination=pagination,
                **_blockers(tracker,members,sorted(members),{r['task'] for r in matches},detail),
                milestones=milestone_status(tracker,journal=journal,blocker_detail=detail,**filters)['milestones'],
                releases=release_status(tracker,journal=journal,blocker_detail=detail,**filters)['releases'],
                ownership=ownership_coverage(tracker),
                inventory=inventories,inventory_counts={d:len(rows) for d,rows in inventories.items()})
