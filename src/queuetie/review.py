"""Live unplanned review is an inventory, never an implementation frontier.

Reuse the captured inventory's validation, filtering and page-before-detail
projection. Review excludes archives and other dispositions regardless of
optional policy, priority, dependency references, or historical completion.
"""
from __future__ import annotations

from .errors import require
from .inventory import inventory

REVIEW_PAGE_SIZE = 50


def review_inventory(tracker, *, search=None, states=(), parents=(), groups=(),
                     labels=(), label_mode='any', providers=(), has_model=None, min_priority=None,
                     max_priority=None, sort='catalogue', limit=REVIEW_PAGE_SIZE,
                     offset=0):
    """Inspect live unplanned identities, including captured completed records.

    ``limit=None`` explicitly requests the complete matching API inventory.
    Removed records belong to the general disposition inventory, not a current
    review obligation. Repeated live states may narrow review but cannot broaden
    it to another disposition or archive. Notes remain in status(ID, history=True).
    """
    require(isinstance(states, (tuple, list)) and
            all(isinstance(state, str) and state in ('pending', 'done') for state in states),
            'review states must be pending or done; use the disposition inventory for archives',
            code='invalid_arguments')
    result = inventory(tracker, search=search, states=states or ('pending', 'done'),
                       dispositions=('unplanned',), parents=parents, groups=groups,
                       labels=labels, label_mode=label_mode, providers=providers, has_model=has_model,
                       min_priority=min_priority, max_priority=max_priority,
                       sort=sort, limit=limit, offset=offset)
    result.update(inventory_scope='live-unplanned',
                  review_count=result['disposition_counts']['unplanned'])
    return result
