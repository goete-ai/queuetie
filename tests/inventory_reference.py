"""Test-only eager inventory; independent of the optimized selection pass.

Origin: 0.15.0. Task 13.05 extends the response/filter contract while retaining
row-first evaluation as the differential oracle for filter-first pagination.
"""
from queuetie.errors import require
from queuetie.labels import normalize_labels
from queuetie.inventory import _choices, _fold, item_record, task_id_key
import re


def reference_inventory(tracker, *, search=None, states=(), groups=(), labels=(), providers=(), has_model=None, min_priority=None,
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
    require(isinstance(providers, (list, tuple)) and all(isinstance(value, str) and
            re.fullmatch(r'[a-z][a-z0-9_-]{0,63}', value) for value in providers),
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
               (has_model is None or (row['model_override'] is not None) == has_model) and
               (not providers or row['model_override'] is not None and row['model_override']['provider'] in providers) and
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
                        'providers': providers, 'has_model': has_model,
                        'min_priority': min_priority, 'max_priority': max_priority}}

