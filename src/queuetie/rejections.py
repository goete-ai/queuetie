"""Rejected decisions as a separate searchable register (27.03).

The register reuses the captured inventory's validation, filters, sorting and
page-before-detail projection. It lists live rejected identities only: never
unplanned review, pending implementation, delivery or archives. Removed rejected
records stay in the general inventory (``--disposition rejected --state removed``)
so the register never silently merges archives. Reading it writes nothing and
loads no provider.
"""
from __future__ import annotations

from .errors import require
from .inventory import inventory

REJECTED_PAGE_SIZE = 50


def decision_history(state, ident):
    """Chronological planning decisions for one identity, oldest first.

    Includes creation, every disposition change (rejections and
    reconsiderations) and explicit reason amendments. No-op batch participation
    is omitted; nothing is merged or rewritten.
    """
    rows = []
    for event in state.get('planning_events', []):
        change = event['changes'].get(ident)
        if change is None or not (change['changed'] or event['kind'] == 'reason_amendment'):
            continue
        rows.append(dict(operation_id=event['operation_id'], recorded_at=event['recorded_at'],
                         kind=event['kind'], before=change['before'], after=change['after'],
                         reason=event['reason']))
    return rows


def rejected_register(tracker, *, search=None, states=(), parents=(), groups=(), labels=(), label_mode='any',
                      providers=(), has_model=None, min_priority=None, max_priority=None,
                      sort='catalogue', limit=REJECTED_PAGE_SIZE, offset=0):
    """Page through live rejected decisions with their current and prior reasons.

    ``limit=None`` requests the complete matching register. Each row adds
    ``rejection`` (the current reason, decision ID and time, and how many times
    the identity has been rejected) and ``decision_history`` (every retained
    decision, oldest first).
    """
    require(isinstance(states, (tuple, list)) and
            all(isinstance(state, str) and state in ('pending', 'done') for state in states),
            'rejected register states must be pending or done; use the disposition inventory for archives',
            code='invalid_arguments')
    result = inventory(tracker, search=search, states=states or ('pending', 'done'),
                       dispositions=('rejected',), parents=parents, groups=groups,
                       labels=labels, label_mode=label_mode, providers=providers, has_model=has_model,
                       min_priority=min_priority, max_priority=max_priority,
                       sort=sort, limit=limit, offset=offset)
    for row in result['items']:
        history = decision_history(tracker.state, row['task'])
        current = row.get('planning_decision')
        row['decision_history'] = history
        row['rejection'] = dict(
            reason=current['reason'] if current else None,
            operation_id=current['operation_id'] if current else None,
            recorded_at=current['recorded_at'] if current else None,
            times_rejected=sum(1 for entry in history if entry['after'] == 'rejected' and entry['before'] != 'rejected'))
    result.update(inventory_scope='live-rejected', rejected_count=result['disposition_counts']['rejected'])
    return result
