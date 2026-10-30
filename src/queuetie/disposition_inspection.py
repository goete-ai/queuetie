"""Detached planning projections from the inspected snapshot's retained events.

The index is transient, never state-file data. Event append order and captured
lifecycle positions determine applicable decisions; wall-clock sorting cannot.
"""
from __future__ import annotations

from bisect import bisect_right
from copy import deepcopy
from dataclasses import dataclass


@dataclass(frozen=True)
class PlanningIndex:
    latest: dict
    history: dict
    positions: dict
    decisions: dict


def planning_index(state, *, _borrow_events=False):
    """Index all decisions once, preserving no-op participation separately."""
    latest, history, positions, decisions = {}, {}, {}, {}
    from .resolutions import applies
    for retained in state.get('planning_events', []):
        event = retained if _borrow_events else deepcopy(retained)
        for ident, change in event['changes'].items():
            previous = latest.get(ident)
            applied = applies(event, ident, previous)
            history.setdefault(ident, []).append((event, applied))
            if applied:
                latest[ident] = event
                positions.setdefault(ident, []).append(event['cycle_context'][ident]['lifecycle_count'])
                decisions.setdefault(ident, []).append(event)
    return PlanningIndex(latest, history, positions, decisions)


def _index(tracker):
    # Track state/list replacement and append on copied/staged snapshots too.
    # Public projections copy every nested value; callers cannot mutate this
    # cache by changing returned inventory, history, or context records.
    state = tracker.state
    events = state.get('planning_events')
    size = len(events) if events is not None else 0
    last = events[-1] if size else None
    cached = getattr(tracker, '_planning_inspection_cache', None)
    if cached is None or cached[0] is not state or cached[1] is not events or cached[2] != size or cached[3] is not last:
        # This private cache shares its owning snapshot's immutable retained
        # events. Public projections below still detach every exposed value;
        # standalone indexes keep their independent event copies by default.
        cached = (state, events, size, last, planning_index(state, _borrow_events=True))
        tracker._planning_inspection_cache = cached
    return cached[-1]


def _decision(event, ident):
    if event is None:
        return None
    result = {key: deepcopy(event[key]) for key in ('operation', 'kind', 'operation_id', 'request_id',
              'recorded_at', 'head', 'reason', 'completion_evidence')}
    result.update(task=ident, change=deepcopy(event['changes'][ident]), applied=True, scope='task',
                  cycle_context=deepcopy(event['cycle_context'][ident]),
                  source='task-state', provenance='git' if event['head'] else 'no-git')
    from .resolutions import resolution_of
    value = resolution_of(event, ident)
    if value is not None:
        result['resolution'] = deepcopy(value)
    return result


def _event_row(event, ident, *, applied):
    result = deepcopy(event)
    result.update(task=ident, change=deepcopy(event['changes'][ident]), applied=applied, scope='event',
                  source='task-state', provenance='git' if event['head'] else 'no-git')
    return result


def inspection_planning(tracker, ident, *, history=False, index=None):
    """Return actual decision evidence; absent historical rationale stays unknown.

    The caller supplies the current/captured definition's disposition separately.
    An incoming catalogue without recorded decision history therefore has a null
    decision, never an imported or inferred event from another live tracker.
    """
    index = _index(tracker) if index is None else index
    result = {'planning_decision': _decision(index.latest.get(ident), ident)}
    from .resolutions import target_status
    if result['planning_decision'] is not None:
        result['planning_decision'].update(target_status(tracker, result['planning_decision'].get('resolution')))
    if history:
        result['planning_history'] = [_event_row(event, ident, applied=applied)
                                      for event, applied in index.history.get(ident, ())]
        _link_publications(tracker, ident, result['planning_history'])
    return result


def _link_publications(tracker, ident, rows):
    """Name the transfer that published a planning child with its placement (01.19).

    A promotion or withdrawal composed with sequence or milestone changes is one
    publication; its history row shows that task's placement from the same event.
    """
    wanted = {row['operation_id'] for row in rows}
    published = {}
    for event in tracker.state.get('sequence_transfers', ()):
        child = (event.get('composition') or {}).get('planning_event')
        if child is not None and child['operation_id'] in wanted:
            published[child['operation_id']] = event
    for row in rows:
        event = published.get(row['operation_id'])
        if event is None:
            continue
        delivery = event['composition'].get('delivery') or {}
        row['publication'] = dict(operation='sequence_transfer', operation_id=event['operation_id'],
                                  request_id=event['request_id'],
                                  sequence=deepcopy(event['memberships'].get(ident)),
                                  milestones=deepcopy(delivery.get('ownership', {}).get(ident)))


def captured_planning(tracker, ident, *, lifecycle_count, disposition, index=None):
    """Find a recorded rationale before one removal's retained timeline position.

    Removal rows own their captured definition. A legacy capture without a
    matching recorded decision has unknown rationale; its disposition is never
    supplied by the present-day event index.
    """
    index = _index(tracker) if index is None else index
    position = bisect_right(index.positions.get(ident, ()), lifecycle_count) - 1
    latest = None if position < 0 else index.decisions[ident][position]
    if latest is not None and latest['changes'][ident]['after'] != disposition:
        latest = None
    return {'planning_decision': _decision(latest, ident)}
