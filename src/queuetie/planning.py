"""Disposable forecast frontier over one validated Tracker snapshot.

Preparation reads each pending unit's blockers and waits once. Hypothetical
completion releases only the affected prerequisite counts. No state, persistent
cache, captured clock, or Git identity is changed by producing a forecast.
"""
from __future__ import annotations
from copy import deepcopy
from collections import Counter
from fractions import Fraction
from heapq import heappop, heappush
from . import scheduling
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


# Expiry restores consideration without conferring urgency (44.06): an expired
# deferral ranks first only within its own band and release. Without bands or
# release order this is exactly the original (continuity, reconsider) order.
RANK_PARTS = ('continuity', 'band', 'release', 'reconsider')
SKIP_REASONS = ('ahead', 'outranked', 'deferred', 'blocked', 'none')


def policy_label(row):
    """Human scheduling annotation of one forecast row: band, release, category and deciding step."""
    parts = []
    if row.get('band'):
        parts.append('band ' + row['band'])
    if 'release' in row:
        parts.append('release ' + row['release'] if row['release'] else 'no release')
    if 'category' in row:
        parts.append(row['category'] + (f' by rule {row["rule"]}' if row['rule'] else ' by fallback'))
    if row.get('decided_by'):
        parts.append('ranked by ' + row['decided_by'])
    return '; '.join(parts)


def skipped_label(row):
    return ', '.join(f'{s["category"]} ({s["reason"]})' for s in row.get('skipped', ()))


class _Frontier:
    """Eligible units grouped by static slice, then category, each a heap of (priority, position, unit).

    A slice is the static rank prefix: continuity, the optional band and
    release, then reconsider now. The best slice always wins; within it, the
    category furthest below its weighted share of the window is chosen, ties
    going to the category completed least recently (never counts as oldest),
    then declaration order, so no eligible category can be starved (44.05);
    then the best unit by priority and catalogue position. Without categories every
    unit shares one category, which is exactly the original single heap order.
    """
    def __init__(self, weights, window, limit):
        self.groups, self.slices = {}, []
        self.weights, self.order = weights, {name: index for index, name in enumerate(weights)}
        self.window, self.limit = list(window), limit
        self.counts = Counter(c for c in self.window if c in weights)
        # Serial number of each category's latest completion, kept after it leaves the window.
        self.latest = {c: index for index, c in enumerate(self.window)}
        self.serial = len(self.window)
        self.eligible = Counter()

    def add(self, prefix, category, item):
        if prefix not in self.groups:
            self.groups[prefix] = {}
            heappush(self.slices, prefix)
        heappush(self.groups[prefix].setdefault(category, []), item)
        self.eligible[category] += 1

    def best(self):
        while self.slices and not any(self.groups[self.slices[0]].values()):
            del self.groups[heappop(self.slices)]
        if not self.slices:
            return None
        prefix = self.slices[0]
        present = [c for c, heap in self.groups[prefix].items() if heap]
        if self.weights:
            category = min(present, key=lambda c: (Fraction(self.counts[c], self.weights[c]),
                                                   self.latest.get(c, -1), self.order[c]))
        else:
            category = present[0]
        return prefix, category, self.groups[prefix][category][0]

    def take(self, prefix, category):
        heappop(self.groups[prefix][category])
        self.eligible[category] -= 1

    def complete(self, category):
        """Virtual completion: append to a copy of the window, bounded by its limit."""
        if not self.weights:
            return
        self.window.append(category)
        self.latest[category] = self.serial
        self.serial += 1
        if category in self.weights:
            self.counts[category] += 1
        while len(self.window) > self.limit:
            dropped = self.window.pop(0)
            if dropped in self.weights:
                self.counts[dropped] -= 1


def excluded_model_units(tracker, pending, requests):
    """Pending units with an unfinished member whose exact stored request is in `requests`."""
    wanted = {(provider, spec) for provider, spec in requests}
    return {key for key, members in pending.items()
            if any(override is not None and (override['provider'], override['spec']) in wanted
                   for override in (tracker.tasks[ident].model_override for ident in members))}


def _model_requests(requests):
    """Validate caller-supplied exact pairs. Availability is the caller's knowledge, not ours."""
    rows = []
    for pair in requests:
        require(type(pair) in (list, tuple) and len(pair) == 2 and
                all(type(part) is str and part for part in pair),
                'an excluded model must be a nonempty provider and specification',
                code='invalid_arguments')
        rows.append(tuple(pair))
    return rows


def forecast(tracker, count=None, *, policy=None, exclude_models=()):
    """Advisory forecast; `policy` previews another `[planning]` table without changing anything.

    `exclude_models` leaves out units needing those exact requests. They stay pending, so
    their dependants stay blocked, and nothing about the filter is stored.
    """
    exclude_models = _model_requests(exclude_models)
    count = tracker.config.defaults['forecast_length'] if count is None else count
    require(type(count) is int and count > 0, 'next count must be positive')
    settings = tracker.config.planning if policy is None else scheduling.validate_settings(policy)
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
    # priority; unreleased work follows every release. Bands and categories
    # (44.02) are opt-in too. Eligibility is unchanged by any of them.
    by_release = settings['order'] == 'release'
    bands = 'bands' in settings
    categories = 'categories' in settings
    explained = by_release or bands or categories
    if by_release:
        ranks = release_ranks(tracker)
        unreleased = (len(tracker.releases), None)
        release = {key: min((ranks.get(i, unreleased) for i in members), key=lambda r: r[0])
                   for key, members in pending.items()}
    if bands:
        band = {key: scheduling.band(settings, priority[key]) for key in pending}
    if categories:
        category = {key: scheduling.unit_category(settings, tracker, key) for key in pending}
        window, window_status = scheduling.window_report(tracker.state, settings)
        frontier = _Frontier({c['name']: c['weight'] for c in settings['categories']}, window, window_status['limit'])
    else:
        frontier = _Frontier({}, (), 0)
    parts = tuple(p for p in RANK_PARTS if (p != 'band' or bands) and (p != 'release' or by_release))
    prefix = {key: (key != active_key, *((band[key][0],) if bands else ()),
                    *((release[key][0],) if by_release else ()),
                    not any(r['state'] == 'reconsider now' for r in waits[key]))
              for key in pending}
    group = {key: category[key][0] if categories else None for key in pending}

    def admit(key):
        frontier.add(prefix[key], group[key], (priority[key], position[key], key))

    excluded = excluded_model_units(tracker, pending, exclude_models)
    excluded_ready = sorted(key for key in excluded if not missing[key])
    excluded_count = len(excluded)
    ready = {key for key in pending if not missing[key] and key not in excluded}
    original_ready = ready - deferred
    ready_rows = [{'unit': key, 'tasks': members, 'deferrals': waits[key]}
                  for key, members in pending.items() if key in ready]
    for key in sorted(ready):
        if key not in deferred or key == active_key:
            admit(key)
    # Per-category totals for explaining skipped categories.
    remaining_units = Counter(group[key] for key in pending)
    deferred_ready = Counter(group[key] for key in ready if key in deferred and key != active_key)

    def entry(key, members, *, fallback=False):
        row = {'unit': key, 'tasks': members, 'titles': [tracker.tasks[i].title for i in members],
               'ready_now': not fallback and key in original_ready, 'fallback': fallback,
               'blockers': blockers[key], 'deferrals': waits[key], 'priority': priority[key]}
        if fallback:
            row['remaining_commits'] = remaining_for_unit(waits[key])
        if bands:
            row['band'] = band[key][1]
        if by_release:
            row['release'] = release[key][1]
        if categories:
            row.update(category=category[key][0], rule=category[key][1], skipped=[])
        if explained:
            row['decided_by'] = None
        return row

    def skipped(chosen_prefix, chosen):
        rows = []
        for name in frontier.weights:
            if name == chosen:
                continue
            reason = ('ahead' if frontier.groups[chosen_prefix].get(name) else
                      'outranked' if frontier.eligible[name] else
                      'deferred' if deferred_ready[name] else
                      'blocked' if remaining_units[name] else 'none')
            rows.append({'category': name, 'reason': reason})
        return rows

    entries = []
    remaining = ''
    for _ in range(count):
        if not pending:
            remaining = 'complete'
            break
        best = frontier.best()
        if best is None:
            remaining = ('all ready work deferred' if ready else
                         'all ready work excluded by model' if excluded_ready else 'unmet prerequisites')
            break
        chosen_prefix, chosen, (_, _, key) = best
        reasons = skipped(chosen_prefix, chosen) if categories else None
        # Balance chose among categories only when another one was eligible in this slice.
        balanced = categories and any(r['reason'] == 'ahead' for r in reasons)
        frontier.take(chosen_prefix, chosen)
        members = pending.pop(key)
        ready.remove(key)
        remaining_units[group[key]] -= 1
        entries.append(entry(key, members))
        if explained:
            alternative = frontier.best()
            if balanced:
                entries[-1]['decided_by'] = 'balance'
            elif alternative is not None:
                # The first step separating it from the best other eligible unit.
                other_prefix, _, (other_priority, _, _) = alternative
                entries[-1]['decided_by'] = (
                    next(name for name, a, b in zip(parts, chosen_prefix, other_prefix) if a != b)
                    if other_prefix != chosen_prefix else
                    'priority' if other_priority != priority[key] else 'catalogue')
            if categories:
                entries[-1]['skipped'] = reasons
        frontier.complete(group[key])
        # Each distinct prerequisite appears once in the original blocker list,
        # even when multiple joint members name it or it has several edge kinds.
        for ident in members:
            for owner in dependants.get(ident, ()):
                missing[owner] -= 1
                if not missing[owner] and owner not in excluded:
                    ready.add(owner)
                    if owner not in deferred or owner == active_key:
                        admit(owner)
                    else:
                        deferred_ready[group[owner]] += 1
    if not remaining:
        remaining = 'more work' if pending else 'complete'
    if remaining == 'complete' and off_plan:
        remaining = 'no-planned-work'

    # Alternatives do NOT enter the frontier or release their dependants. Keep
    # incomparable deferral clocks grouped by the same shared display policy.
    if len(entries) < count:
        candidates = [entry(key, members, fallback=True) for key, members in pending.items()
                      if key in deferred and key not in excluded]
        candidates.sort(key=lambda row: (*expiry_order(row), row['priority'], position[row['unit']]))
        entries.extend(candidates[:count-len(entries)])

    deferred_rows = [dict(row, blockers=blockers[key]) for key, rows in waits.items() for row in rows]
    deferred_rows.sort(key=lambda row: (*expiry_order(row), tracker.tasks[row['task']].position))
    queue_status = ('active' if current else 'ready' if original_ready else
                    'ineligible' if pending_tasks else 'no-planned-work' if off_plan else 'drained')
    # Annotate only the final output. Apart from a caller's explicit exclusions, model
    # requests never enter the frontier, rank, readiness, deferral evaluation or
    # hypothetical-completion state.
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
            **({'order': 'release'} if by_release else {}),
            **({'model_exclusions': {'requests': [{'provider': provider, 'spec': spec}
                                                  for provider, spec in exclude_models],
                                     'pending_units': excluded_count,
                                     'ready_units': excluded_ready}} if exclude_models else {}),
            **({'scheduling': _report(tracker, settings, policy, window_status if categories else None)}
               if bands or categories else {}), **off_plan}


def _report(tracker, settings, preview, window):
    report = {'preview': preview is not None,
              'bands': [dict(row) for row in settings.get('bands', ())],
              'categories': [dict(row) for row in settings.get('categories', ())],
              'fallback': settings.get('fallback'), 'warnings': scheduling.rule_warnings(settings)}
    if window is not None:
        report['window'] = window
        if window['status'] == 'invalid':
            report['warnings'].append(scheduling.INVALID_WINDOW)
    return report
