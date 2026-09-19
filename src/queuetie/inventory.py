"""Read-only task inventory; catalogue existence is not a scheduling forecast."""
from __future__ import annotations
from copy import deepcopy
import re
import unicodedata
from .errors import require
from .labels import normalize_labels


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
        entry = tracker.state['removed'][ident]
        task = tracker._archived_tasks[ident]
        return {'task': ident, 'title': task.title, 'description': task.description,
                'state': 'removed', 'status': 'removed', 'complete': entry['complete'],
                'current_complete': None, 'group': task.group, 'gate': task.gate,
                'priority': task.metadata['priority'], 'metadata': deepcopy(task.metadata), 'labels': task.labels,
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
    current = tracker.active()
    active = bool(not task.done and current and tracker.tasks[current['task']].key == task.key)
    deferred = not task.done and any(d['state'] == 'deferred' for d in detail['deferrals'])
    label = ('done' if task.done else 'excluded' if not detail['enabled'] else
             'blocked' if detail['blockers'] else 'active' if active else
             'deferred' if deferred else 'ready')
    return {**deepcopy(detail), 'state': 'done' if task.done else 'pending', 'status': label,
            'current_complete': task.done, 'group': task.group, 'gate': task.gate,
            'optional': task.group in tracker.optional_groups, 'position': task.position,
            'active': active, 'deferred': deferred,
            'prerequisite_ready': not task.done and not detail['blockers'],
            'selectable': not task.done and detail['enabled'] and not detail['blockers'] and not deferred,
            'description': task.description, 'metadata': deepcopy(task.metadata), 'labels': task.labels,
            'sequence': tracker.sequence_membership.get(ident), 'archive': None,
            'catalogue': str(tracker.config.tasks), 'head': tracker.head}


def _fold(text: str) -> str:
    return unicodedata.normalize('NFC', unicodedata.normalize('NFC', text).casefold())


def _choices(values, name, allowed):
    require(isinstance(values, (list, tuple)), f'{name} must be a list of values', code='invalid_arguments')
    require(all(isinstance(v, str) and v in allowed for v in values),
            f'unknown {name}; choose from {", ".join(sorted(allowed))}', code='invalid_arguments')
    return sorted(set(values))


def inventory(tracker, *, search=None, states=(), groups=(), labels=(), min_priority=None,
              max_priority=None, sort='catalogue', limit=None, offset=0) -> dict:
    """Literal search and small, composable filters over a captured inventory.

    Filters never feed back into selection, graph membership or the forecast.
    Pagination is a stable slice of this snapshot, not a persistent cursor.
    """
    require(search is None or isinstance(search, str) and bool(search.strip()),
            'search must be a nonempty literal phrase', code='invalid_arguments')
    states = _choices(states, 'lifecycle state', ('pending', 'done', 'removed'))
    require(isinstance(groups, (list, tuple)) and
            all(isinstance(g, str) and re.fullmatch(r'[0-9]{2}', g) for g in groups),
            'group must be an ASCII two-digit ID', code='invalid_arguments')
    groups = sorted(set(groups))
    labels = normalize_labels(labels)
    for name, value in (('minimum priority', min_priority), ('maximum priority', max_priority)):
        require(value is None or type(value) is int and value >= 0, f'{name} must be a nonnegative integer', code='invalid_arguments')
    require(min_priority is None or max_priority is None or min_priority <= max_priority,
            'minimum priority must not exceed maximum priority', code='invalid_arguments')
    require(sort in ('catalogue', 'id', 'priority', 'title'), 'unknown inventory sort', code='invalid_arguments')
    require(limit is None or type(limit) is int and limit > 0, 'limit must be a positive integer', code='invalid_arguments')
    require(type(offset) is int and offset >= 0, 'offset must be a nonnegative integer', code='invalid_arguments')
    archived = tracker.state.get('removed', {})
    ordered = [*tracker.tasks, *sorted(archived, key=lambda ident:
               (archived[ident]['removed_at'], task_id_key(ident)))]
    rows = [item_record(tracker, ident) for ident in ordered]
    totals = {state: sum(row['state'] == state for row in rows) for state in ('pending', 'done', 'removed')}
    known_groups = {row['group'] for row in rows}
    require(set(groups) <= known_groups, 'unknown group(s): ' + ', '.join(sorted(set(groups) - known_groups)), code='unknown_identity')
    phrase = _fold(search) if search is not None else None
    matches = [row for row in rows if
               (not states or row['state'] in states) and
               (not groups or row['group'] in groups) and
               (not labels or set(labels).intersection(row['labels'])) and
               (min_priority is None or row['priority'] >= min_priority) and
               (max_priority is None or row['priority'] <= max_priority) and
               (phrase is None or phrase in _fold(row['title']) or phrase in _fold(row['description']))]
    if sort != 'catalogue':
        # Python's stable sort preserves catalogue/archive order on equal titles/priorities.
        key = {'id': lambda r: task_id_key(r['task']), 'priority': lambda r: r['priority'],
               'title': lambda r: _fold(r['title'])}[sort]
        matches.sort(key=key)
    shown = matches[offset:None if limit is None else offset + limit]
    following = offset + len(shown)
    return {'view': 'inventory', 'items': shown, 'total': len(rows), 'matched': len(matches),
            'displayed': len(shown), 'totals': totals, 'sort': sort, 'offset': offset,
            'limit': limit, 'next_offset': following if following < len(matches) else None,
            'filters': {'search': search, 'states': states, 'groups': groups, 'labels': labels,
                        'min_priority': min_priority, 'max_priority': max_priority}}

