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
from .inventory import selection, validate_page, item_record, count_dispositions
from .resolutions import AMENDMENTS, KINDS, resolution_of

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
        if change is None or not (change['changed'] or event['kind'] in AMENDMENTS):
            continue
        rows.append(dict(operation_id=event['operation_id'], recorded_at=event['recorded_at'],
                         kind=event['kind'], before=change['before'], after=change['after'],
                         reason=event['reason']))
        value = resolution_of(event, ident)
        if value is not None:
            from copy import deepcopy
            rows[-1]['resolution'] = deepcopy(value)
    return rows


def rejected_register(tracker, *, search=None, states=(), parents=(), groups=(), labels=(), label_mode='any',
                      providers=(), has_model=None, min_priority=None, max_priority=None,
                      sort='catalogue', limit=REJECTED_PAGE_SIZE, offset=0, resolution=None):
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
    require(resolution is None or isinstance(resolution, str) and resolution in KINDS,
            'unknown rejection resolution filter', code='invalid_arguments')
    validate_page(limit, offset)
    tasks, matches, summary = selection(tracker, search=search, states=states or ('pending', 'done'),
                       dispositions=('rejected',), parents=parents, groups=groups,
                       labels=labels, label_mode=label_mode, providers=providers, has_model=has_model,
                       min_priority=min_priority, max_priority=max_priority,
                       sort=sort)
    if resolution is not None:
        from .disposition_inspection import _index
        latest = _index(tracker).latest
        matches = [task for task in matches if
                   (resolution_of(latest.get(task.id), task.id) or {}).get('kind') == resolution]
        summary['filters']['resolution'] = resolution
        summary['matched_disposition_counts'] = count_dispositions(matches)
    page = matches[offset:None if limit is None else offset + limit]
    shown = [item_record(tracker, task.id) for task in page]
    following = offset + len(shown)
    result = dict(view='inventory', items=shown, total=len(tasks), matched=len(matches),
                  displayed=len(shown), offset=offset, limit=limit,
                  next_offset=following if following < len(matches) else None, **summary)
    for row in result['items']:
        history = decision_history(tracker.state, row['task'])
        current = row.get('planning_decision')
        row['decision_history'] = history
        row['rejection'] = dict(
            reason=current['reason'] if current else None,
            operation_id=current['operation_id'] if current else None,
            recorded_at=current['recorded_at'] if current else None,
            times_rejected=sum(1 for entry in history if entry['after'] == 'rejected' and entry['before'] != 'rejected'))
        if current and 'resolution' in current:
            from copy import deepcopy
            row['rejection']['resolution'] = deepcopy(current['resolution'])
            if 'resolution_target' in current:
                row['rejection']['resolution_target'] = deepcopy(current['resolution_target'])
    result.update(inventory_scope='live-rejected', rejected_count=result['disposition_counts']['rejected'])
    return result
