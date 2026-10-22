"""Disposable forecast frontier over one validated Tracker snapshot.

Preparation reads each pending unit's blockers and waits once. Hypothetical
completion releases only the affected prerequisite counts. No state, persistent
cache, captured clock, or Git identity is changed by producing a forecast.
"""
from __future__ import annotations
from copy import deepcopy
from heapq import heapify, heappop, heappush
from .deferrals import expiry_order, remaining_for_unit
from .errors import require


def off_plan_counts(tracker):
    """Separate retained review/decision identities from implementation scope.

    Keep the established all-planned report shape unchanged. These counts are
    live identity counts, even when an older storage-only snapshot captured an
    off-plan checkbox or hold which remains inspectable as historical input.
    """
    review = sum(task.disposition == 'unplanned' for task in tracker.tasks.values())
    rejected = sum(task.disposition == 'rejected' for task in tracker.tasks.values())
    return {'review_count': review, 'rejected_count': rejected} if review or rejected else {}


def release_ranks(tracker):
    """Each task's earliest declared release: (position, ID), from its coverage and prerequisite closure.

    A release needs its gate, its committed implementation and everything they
    reach through joint units and planning edges, whatever milestone owns it.
    """
    from .releases import coverage
    ranks = {}
    for index, (name, release) in enumerate(tracker.releases.items()):
        reached, pending = set(), [release.gate, *coverage(tracker, name)['implementation']]
        while pending:
            ident = pending.pop()
            if ident in reached or ident not in tracker.tasks:
                continue
            reached.add(ident)
            ranks.setdefault(ident, (index, name))
            pending.extend(tracker.units[tracker.tasks[ident].key])
            pending.extend(tracker.edges[ident])
    return ranks


RANK_PARTS = ('continuity', 'reconsider', 'release', 'priority', 'catalogue')


def release_label(row):
    """Human release-order annotation of one forecast row."""
    label = 'release ' + row['release'] if row['release'] else 'no release'
    return label + ('; ranked by ' + row['decided_by'] if row['decided_by'] else '')


def forecast(tracker, count=None):
    count = tracker.config.defaults['forecast_length'] if count is None else count
    require(type(count) is int and count > 0, 'next count must be positive')
    pending = tracker.pending_units()
    pending_tasks = sum(map(len, pending.values()))
    total_pending = sum(not task.done and tracker.planned(task.id) for task in tracker.tasks.values())
    off_plan = off_plan_counts(tracker)
    current = tracker.active()
    active_key = tracker.tasks[current['task']].key if current else None

    # Blockers remain the ORIGINAL snapshot's explanatory rows in every output,
    # even when a preceding forecast step virtually satisfies them. The frontier
    # holds only counts, not an independently interpreted dependency policy.
    blockers = {key: tracker.blockers(key) for key in pending}
    waits = {key: tracker.unit_deferrals(key) for key in pending}
    missing = {key: len(rows) for key, rows in blockers.items()}
    dependants = {}
    for key, rows in blockers.items():
        for row in rows:
            dependants.setdefault(row['task'], []).append(key)
    deferred = {key for key, rows in waits.items() if any(r['state'] == 'deferred' for r in rows)}
    priority = {key: min(tracker.tasks[i].metadata['priority'] for i in members)
                for key, members in pending.items()}
    position = {key: min(tracker.tasks[i].position for i in members) for key, members in pending.items()}
    # Opt-in release order (44.01) ranks the earliest needing release before
    # priority; unreleased work follows every release. Eligibility is unchanged.
    by_release = tracker.config.planning['order'] == 'release'
    if by_release:
        ranks = release_ranks(tracker)
        unreleased = (len(tracker.releases), None)
        release = {key: min((ranks.get(i, unreleased) for i in members), key=lambda r: r[0])
                   for key, members in pending.items()}
    parts = RANK_PARTS if by_release else tuple(p for p in RANK_PARTS if p != 'release')
    rank = {key: (key != active_key, not any(r['state'] == 'reconsider now' for r in waits[key]),
                  *((release[key][0],) if by_release else ()), priority[key], position[key], key) for key in pending}
    ready = {key for key in pending if not missing[key]}
    original_ready = ready - deferred
    ready_rows = [{'unit': key, 'tasks': members, 'deferrals': waits[key]}
                  for key, members in pending.items() if key in ready]
    heap = [rank[key] for key in ready if key not in deferred or key == active_key]
    heapify(heap)

    def entry(key, members, *, fallback=False):
        row = {'unit': key, 'tasks': members, 'titles': [tracker.tasks[i].title for i in members],
               'ready_now': not fallback and key in original_ready, 'fallback': fallback,
               'blockers': blockers[key], 'deferrals': waits[key], 'priority': priority[key]}
        if fallback:
            row['remaining_commits'] = remaining_for_unit(waits[key])
        if by_release:
            row.update(release=release[key][1], decided_by=None)
        return row

    entries = []
    remaining = ''
    for _ in range(count):
        if not pending:
            remaining = 'complete'
            break
        if not heap:
            remaining = 'all ready work deferred' if ready else 'unmet prerequisites'
            break
        chosen = heappop(heap)
        key = chosen[-1]
        members = pending.pop(key)
        ready.remove(key)
        entries.append(entry(key, members))
        if by_release and heap:
            # The first rank component separating it from the best eligible alternative.
            entries[-1]['decided_by'] = next((name for name, a, b in zip(parts, chosen, heap[0]) if a != b), 'catalogue')
        # Each distinct prerequisite appears once in the original blocker list,
        # even when multiple joint members name it or it has several edge kinds.
        for ident in members:
            for owner in dependants.get(ident, ()):
                missing[owner] -= 1
                if not missing[owner]:
                    ready.add(owner)
                    if owner not in deferred or owner == active_key:
                        heappush(heap, rank[owner])
    if not remaining:
        remaining = 'more work' if pending else 'complete'
    if remaining == 'complete' and off_plan:
        remaining = 'no-planned-work'

    # Alternatives do NOT enter the frontier or release their dependants. Keep
    # incomparable deferral clocks grouped by the same shared display policy.
    if len(entries) < count:
        candidates = [entry(key, members, fallback=True) for key, members in pending.items() if key in deferred]
        candidates.sort(key=lambda row: (*expiry_order(row), row['priority'], position[row['unit']]))
        entries.extend(candidates[:count-len(entries)])

    deferred_rows = [dict(row, blockers=blockers[key]) for key, rows in waits.items() for row in rows]
    deferred_rows.sort(key=lambda row: (*expiry_order(row), tracker.tasks[row['task']].position))
    queue_status = ('active' if current else 'ready' if original_ready else
                    'ineligible' if pending_tasks else 'no-planned-work' if off_plan else 'drained')
    # Annotate only the final output. Model requests never enter the frontier,
    # rank, readiness, deferral evaluation or hypothetical-completion state.
    # Build separate detached reports even for a unit shown in multiple places.
    for row in [*entries, *ready_rows]:
        row['unit_model'] = tracker.unit_model(row['unit'])
        from .claim_state import projection
        row.update(projection(tracker, row['tasks'][0]))
    if current is not None:
        task = tracker.tasks[current['task']]
        current = dict(current, model_override=task.model_override, unit_model=tracker.unit_model(task.key))
    return {'current': current, 'head': tracker.head, 'pending_tasks': pending_tasks,
            'total_pending_tasks': total_pending, 'optional_excluded_pending': total_pending-pending_tasks,
            'optional_policy': deepcopy(tracker.optional_policy), 'queue_status': queue_status,
            'forecast': entries, 'deferred': deferred_rows, 'ready': ready_rows,
            'after_forecast': remaining, 'advisory': True, 'optional_included': tracker.include_optional,
            **({'order': 'release'} if by_release else {}), **off_plan}
