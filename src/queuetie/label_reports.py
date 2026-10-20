"""Used labels and overlapping current-state groups; no stored registry."""
from .errors import require
from .inventory import count_dispositions, selection, validate_page

MEMBER_PAGE_SIZE = 50
FILTER_FIELDS = frozenset({'search', 'states', 'dispositions', 'parents', 'groups', 'labels', 'label_mode',
                          'providers', 'has_model', 'min_priority', 'max_priority', 'sort'})


def _counts(tasks, archived):
    tasks = list(tasks)
    live_units = {t.key for t in tasks if not t.gate and t.id not in archived}
    archive_units = {t.key for t in tasks if not t.gate and t.id in archived}
    states = dict.fromkeys(('pending', 'done', 'removed'), 0)
    for task in tasks:
        states['removed' if task.id in archived else 'done' if task.done else 'pending'] += 1
    return dict(total=len(tasks), implementation=sum(not t.gate for t in tasks),
                gates=sum(t.gate for t in tasks), live=len(tasks)-states['removed'], archived=states['removed'],
                units=dict(total=len(live_units)+len(archive_units), live=len(live_units), archived=len(archive_units)),
                states=states, dispositions=count_dispositions(tasks))


def label_status(tracker, *, scope='all', limit=None, offset=0, member_limit=MEMBER_PAGE_SIZE,
                 blocker_detail='summary', **filters):
    """Discover used labels after filters, page groups, retain distinct totals.

    Each displayed group lists at most member_limit members (None lists all);
    its counts and items_total always cover every member. Blockers use the
    requested detail (see delivery_reports.BLOCKER_DETAILS).

    Groups sort by normalized Unicode label. Member order uses inventory sort.
    Scope and lifecycle intersect: e.g. live + removed has no matches. Counts
    precede group pagination; the same task may occur in several groups. Archived
    unit keys are historical groupings, never merged into current work units.
    """
    require(isinstance(scope, str) and scope in ('all', 'live', 'archived'),
            'label scope must be all, live or archived', code='invalid_arguments')
    require(not set(filters)-FILTER_FIELDS, 'unknown label inventory filter', code='invalid_arguments')
    validate_page(limit, offset)
    require(member_limit is None or type(member_limit) is int and member_limit > 0,
            'member_limit must be a positive integer or None', code='invalid_arguments')
    from .delivery_reports import BLOCKER_DETAILS, _blockers
    require(blocker_detail in BLOCKER_DETAILS, 'blocker_detail must be summary, frontier or paths', code='invalid_arguments')
    tasks, matches, summary = selection(tracker, **filters)
    archived = tracker.state.get('removed', {})
    def in_scope(task):
        return scope == 'all' or (task.id in archived) == (scope == 'archived')
    tasks = [t for t in tasks if in_scope(t)]
    matches = [t for t in matches if in_scope(t)]
    used = {label for t in tasks for label in t.labels}
    groups = {}
    for task in matches:
        for label in task.labels:
            groups.setdefault(label, []).append(task)
    labels = sorted(groups)
    page = labels[offset:None if limit is None else offset+limit]
    rows = []
    for label in page:
        members = groups[label]
        shown = members if member_limit is None else members[:member_limit]
        rows.append(dict(label=label, counts=_counts(members, archived),
            items=[dict(task=t.id, title=t.title, labels=t.labels, gate=t.gate, unit=t.key,
                        state='removed' if t.id in archived else 'done' if t.done else 'pending',
                        disposition=t.disposition) for t in shown],
            items_total=len(members), items_truncated=len(shown) < len(members)))
    visible = {t.id for t in matches}
    blocker_fields = _blockers(tracker, {t.id for t in tasks},
                         [t.id for t in matches if t.id not in archived], visible, blocker_detail)
    following = offset+len(rows)
    return dict(view='labels', scope=scope, filters=summary['filters'], sort=summary['sort'],
                total=len(used), matched=len(labels), displayed=len(rows), groups=rows,
                limit=limit, offset=offset, next_offset=following if following < len(labels) else None,
                task_counts=_counts(tasks, archived), matched_task_counts=_counts(matches, archived),
                unlabelled=sum(not t.labels for t in matches), member_limit=member_limit, **blocker_fields,
                counting_notice='Each task counts once per label; overlapping groups do not sum to distinct work. '
                    'Units count implementation keys within each group; archived keys are separate from live work. '
                    'Counts describe current captured classification, not historical progress or acceptance.')
