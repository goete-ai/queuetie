"""Additive 24.05 report adapter around the unchanged eager inventory oracle.

The older oracle still owns every existing filter, sorting and row assertion.
This adapter evaluates complete eager rows before computing the new disposition
counts and slicing a page, independently from production's filter-first pass.
"""
from copy import deepcopy
from inventory_reference import reference_inventory as legacy_inventory, task_id_key


def reference_inventory(tracker, *, dispositions=(), parents=(), label_mode='any', limit=None, offset=0, **filters):
    original = legacy_inventory(tracker, **filters)
    universe = legacy_inventory(tracker)['items']
    dispositions = sorted(set(dispositions))
    parents = sorted({tracker.resolve_id(parent) for parent in parents}, key=task_id_key)
    matches = [row for row in original['items']
               if (not dispositions or row['disposition'] in dispositions)
               and (not parents or row['parent'] in parents)
               and (label_mode != 'all' or set(original['filters']['labels']) <= set(row['labels']))]

    def counts(rows, removed):
        return {value: sum(row['disposition'] == value and
                           (row['state'] == 'removed') is removed for row in rows)
                for value in ('planned', 'unplanned', 'rejected')}

    result = deepcopy(original)
    result.update(disposition_counts=counts(universe, False),
                  removed_disposition_counts=counts(universe, True),
                  matched_disposition_counts=counts(matches, False),
                  matched_removed_disposition_counts=counts(matches, True))
    result['filters'].update(dispositions=dispositions, parents=parents, label_mode=label_mode)
    result['items'] = deepcopy(matches[offset:None if limit is None else offset + limit])
    result['matched'] = len(matches)
    result['displayed'] = len(result['items'])
    result['limit'], result['offset'] = limit, offset
    following = offset + result['displayed']
    result['next_offset'] = following if following < len(matches) else None
    return result
