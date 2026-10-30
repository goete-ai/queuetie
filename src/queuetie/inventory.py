"""Read-only task inventory; catalogue existence is not a scheduling forecast."""
from __future__ import annotations
from copy import deepcopy
import re
import unicodedata
from .errors import require
from .labels import normalize_labels
from .model_overrides import PROVIDER

DISPOSITION_ORDER = ('planned', 'unplanned', 'rejected')


def count_dispositions(tasks):
    """Count captured task values, retaining explicit zeroes in a stable order."""
    counts = dict.fromkeys(DISPOSITION_ORDER, 0)
    for task in tasks:
        counts[task.disposition] += 1
    return counts


def eligibility_fields(tracker, ident, *, detail=None):
    """Shared live lifecycle/eligibility projection without history scans."""
    task = tracker.tasks[ident]
    planned = tracker.planned(ident)
    blockers = tracker.blockers(task.key) if detail is None else detail['blockers']
    deferrals = tracker.unit_deferrals(task.key) if detail is None else detail['deferrals']
    enabled = tracker.enabled(ident)
    covered = (tracker.config.delivery['ownership'] != 'required' or task.gate or task.done or
               bool(tracker.milestone_membership.get(ident)))
    current = tracker.active()
    active = bool(planned and not task.done and current and tracker.tasks[current['task']].key == task.key)
    deferred = planned and not task.done and any(d['state'] == 'deferred' for d in deferrals)
    label = (task.disposition if not planned else 'done' if task.done else 'excluded' if not enabled else
             'blocked' if blockers or not covered else 'active' if active else 'deferred' if deferred else 'ready')
    return dict(state='done' if task.done else 'pending', status=label, complete=task.done,
                current_complete=task.done, group=task.group, gate=task.gate,
                optional=task.group in tracker.optional_groups, enabled=enabled, position=task.position,
                active=active, deferred=deferred, prerequisite_ready=planned and not task.done and not blockers,
                selectable=planned and not task.done and enabled and covered and not blockers and not deferred)


def task_id_key(ident: str) -> tuple:
    """Natural numbered order, with raw spelling breaking leading-zero ties.

    Decimal strings avoid both floating point loss and Python's decimal-int
    conversion limit. Gates follow implementation IDs within their own group.
    """
    group, *parts = ident.lstrip('G').split('.')
    numbers = tuple((len(p.lstrip('0') or '0'), p.lstrip('0') or '0') for p in parts)
    return group, ident.startswith('G'), numbers, ident


def item_record(tracker, ident: str) -> dict:
    """The shared normal status/inventory row, detached from mutable snapshot data."""
    if ident in tracker.state.get('removed', {}):
        from .disposition_inspection import inspection_planning
        entry = tracker.state['removed'][ident]
        task = tracker._archived_tasks[ident]
        return {'task': ident, 'title': task.title, 'description': task.description,
                'state': 'removed', 'status': 'removed', 'complete': entry['complete'],
                'current_complete': None, 'group': task.group, 'gate': task.gate,
                'parent': task.parent, 'children': [], 'depth': None,
                'priority': task.metadata['priority'], 'metadata': deepcopy(task.metadata), 'labels': task.labels,
                'model_override': task.model_override, 'test_guidance': task.test_guidance, 'disposition': task.disposition,
                **inspection_planning(tracker, ident),
                'delivery_membership': {'group_gates': [], 'sequence': None},
                'unit': task.key, 'members': [], 'sequence': None, 'position': None,
                'optional': task.group in tracker.optional_groups, 'enabled': False,
                'active': False, 'deferred': False, 'prerequisite_ready': False, 'selectable': False,
                'dependencies': [], 'blockers': [], 'deferrals': [],
                'removed_at': entry['removed_at'], 'at_commit': entry['at_commit'],
                'archive': {key: entry[key] for key in ('removed_at', 'at_commit', 'complete')},
                'definition': entry['block'], 'deferral': deepcopy(entry['deferral']),
                'selections': [deepcopy(s) for s in tracker.state['selections'] if s['task'] == ident],
                'catalogue': str(tracker.config.tasks), 'head': tracker.head}
    detail = tracker._task_detail(ident)
    task = tracker.tasks[ident]
    # _task_detail already owns its metadata, relationships, planning/claim
    # projections and delivery membership. Do not recursively copy that row a
    # second time (or copy metadata a third time) for every inventory/change row.
    return {**detail,
            'description': task.description, 'labels': task.labels,
            'sequence': tracker.sequence_membership.get(ident), 'archive': None,
            'catalogue': str(tracker.config.tasks), 'head': tracker.head}


def _fold(text: str) -> str:
    return unicodedata.normalize('NFC', unicodedata.normalize('NFC', text).casefold())


def _choices(values, name, allowed):
    require(isinstance(values, (list, tuple)), f'{name} must be a list of values', code='invalid_arguments')
    require(all(isinstance(v, str) and v in allowed for v in values),
            f'unknown {name}; choose from {", ".join(sorted(allowed))}', code='invalid_arguments')
    return sorted(set(values))


def selection(tracker, *, search=None, states=(), dispositions=(), parents=(), groups=(), labels=(), label_mode='any',
              providers=(), has_model=None, min_priority=None, max_priority=None, sort='catalogue'):
    """Validate/filter captured task references without hydrating detail rows.

    Inventory pages and label grouping share this membership/order authority.
    Empty labels impose no restriction in either mode; other categories AND.
    """
    require(search is None or isinstance(search, str) and bool(search.strip()),
            'search must be a nonempty literal phrase', code='invalid_arguments')
    states = _choices(states, 'lifecycle state', ('pending', 'done', 'removed'))
    dispositions = _choices(dispositions, 'planning disposition', DISPOSITION_ORDER)
    require(isinstance(parents, (list, tuple)) and all(isinstance(i, str) for i in parents),
            'parents must be a list of task IDs or aliases', code='invalid_arguments')
    parents = sorted({tracker.resolve_id(i) for i in parents}, key=task_id_key)
    known = set(tracker.tasks) | set(tracker.state.get('removed', {}))
    require(set(parents) <= known, 'unknown parent(s): ' + ', '.join(i for i in parents if i not in known),
            code='unknown_identity')
    require(isinstance(groups, (list, tuple)) and
            all(isinstance(g, str) and re.fullmatch(r'[0-9]{2}', g) for g in groups),
            'group must be an ASCII two-digit ID', code='invalid_arguments')
    groups = sorted(set(groups))
    labels = normalize_labels(labels)
    require(isinstance(label_mode, str) and label_mode in ('any', 'all'),
            'label_mode must be any or all', code='invalid_arguments')
    require(isinstance(providers, (list, tuple)) and
            all(isinstance(p, str) and PROVIDER.fullmatch(p) is not None for p in providers),
            'providers must be a list of valid provider identifiers', code='invalid_arguments')
    providers = sorted(set(providers))
    require(has_model is None or type(has_model) is bool,
            'has_model must be true, false, or null', code='invalid_arguments')
    require(not providers or has_model is not False,
            'provider filters cannot be combined with no-model', code='invalid_arguments')
    for name, value in (('minimum priority', min_priority), ('maximum priority', max_priority)):
        require(value is None or type(value) is int and value >= 0, f'{name} must be a nonnegative integer', code='invalid_arguments')
    require(min_priority is None or max_priority is None or min_priority <= max_priority,
            'minimum priority must not exceed maximum priority', code='invalid_arguments')
    require(sort in ('catalogue', 'id', 'priority', 'title'), 'unknown inventory sort', code='invalid_arguments')
    archived = tracker.state.get('removed', {})
    ordered = [*tracker.tasks, *sorted(archived, key=lambda ident:
               (archived[ident]['removed_at'], task_id_key(ident)))]
    # Decide membership/order using already validated task references. Expensive
    # detail (graph rows, archive selections, waits and deep copies) belongs only
    # to the requested page, not to discarded search candidates.
    tasks = [tracker._archived_tasks[i] if i in archived else tracker.tasks[i] for i in ordered]
    def state(task):
        return 'removed' if task.id in archived else 'done' if task.done else 'pending'
    totals = {label: 0 for label in ('pending', 'done', 'removed')}
    for task in tasks:
        totals[state(task)] += 1
    known_groups = {task.group for task in tasks}
    require(set(groups) <= known_groups, 'unknown group(s): ' + ', '.join(sorted(set(groups) - known_groups)), code='unknown_identity')
    phrase = _fold(search) if search is not None else None
    label_set = set(labels)
    provider_set = set(providers)
    matches = [task for task in tasks if
               (not states or state(task) in states) and
               (not dispositions or task.disposition in dispositions) and
               (not parents or task.parent in parents) and
               (not groups or task.group in groups) and
               (not labels or (label_set <= set(task.labels) if label_mode == 'all' else label_set.intersection(task.labels))) and
               (has_model is None or ('model_override' in task.metadata) == has_model) and
               (not providers or task.metadata.get('model_override', {}).get('provider') in provider_set) and
               (min_priority is None or task.metadata['priority'] >= min_priority) and
               (max_priority is None or task.metadata['priority'] <= max_priority) and
               (phrase is None or phrase in _fold(task.title) or phrase in _fold(task.description))]
    if sort != 'catalogue':
        # Stable ties retain the original catalogue/archive ordering.
        key = {'id': lambda task: task_id_key(task.id), 'priority': lambda task: task.metadata['priority'],
               'title': lambda task: _fold(task.title)}[sort]
        matches.sort(key=key)
    return tasks, matches, {'totals': totals, 'sort': sort,
            'disposition_counts': count_dispositions(tracker.tasks.values()),
            'removed_disposition_counts': count_dispositions(tracker._archived_tasks.values()),
            'matched_disposition_counts': count_dispositions(task for task in matches if task.id not in archived),
            'matched_removed_disposition_counts': count_dispositions(task for task in matches if task.id in archived),
            'filters': {'search': search, 'states': states, 'dispositions': dispositions, 'parents': parents,
                        'groups': groups, 'labels': labels, 'label_mode': label_mode,
                        'providers': providers, 'has_model': has_model,
                        'min_priority': min_priority, 'max_priority': max_priority}}


def validate_page(limit, offset):
    require(limit is None or type(limit) is int and limit > 0, 'limit must be a positive integer', code='invalid_arguments')
    require(type(offset) is int and offset >= 0, 'offset must be a nonnegative integer', code='invalid_arguments')


def inventory(tracker, *, search=None, states=(), dispositions=(), parents=(), groups=(), labels=(), label_mode='any',
              providers=(), has_model=None, min_priority=None, max_priority=None, sort='catalogue', limit=None, offset=0) -> dict:
    """Literal search and composable filters; detail belongs only to the page."""
    validate_page(limit, offset)
    tasks, matches, summary = selection(tracker, search=search, states=states, dispositions=dispositions,
        parents=parents, groups=groups, labels=labels, label_mode=label_mode, providers=providers,
        has_model=has_model, min_priority=min_priority, max_priority=max_priority, sort=sort)
    page = matches[offset:None if limit is None else offset + limit]
    shown = [item_record(tracker, task.id) for task in page]
    following = offset + len(shown)
    return {'view': 'inventory', 'items': shown, 'total': len(tasks), 'matched': len(matches),
            'displayed': len(shown), 'offset': offset, 'limit': limit,
            'next_offset': following if following < len(matches) else None, **summary}
