"""Strict read-only production selection, separate from the advisory planner."""
from __future__ import annotations
from .errors import TaskError
from .planning import off_plan_counts


def ordered_ids(tracker):
    """Explicit sequence declaration/member order, then unsequenced catalogue order."""
    return [i for s in tracker.sequences.values() for i in s.items] + [
        i for i in tracker.tasks if i not in tracker.sequence_membership]


def next_task(tracker, *, claimant=None):
    from .claim_state import claimant_name, claim_for, expired, projection
    if claimant is not None: claimant_name(claimant)
    skipped = []
    for ident in ordered_ids(tracker):
        task = tracker.tasks[ident]
        if task.done or not tracker.planned(ident) or not tracker.enabled(ident):
            continue
        lease = claim_for(tracker, ident)
        if claimant is not None and lease is not None and not expired(lease, tracker.now) and lease['claimant'] != claimant:
            if not any(row['unit'] == lease['unit'] for row in skipped):
                skipped.append(dict(task=ident, unit=lease['unit'], reason='claimed-by-other', **projection(tracker, ident)))
            continue
        row = tracker.status(ident)
        active = tracker.active()
        # Selection is not authority to bypass a newly introduced prerequisite,
        # a still-deferred joint member, or an earlier sequence boundary.
        reason = ('blocked' if row['blockers'] else 'deferred' if row['deferred'] else
                  'other-active' if claimant is None and active and tracker.tasks[active['task']].key != task.key else None)
        if reason:
            raise TaskError(f'{ident}: first unfinished authorized work is {reason}; '
                            'inspect status and resolve it instead of skipping ahead',
                            code='unmet_prerequisites' if reason == 'blocked' else 'conflict',
                            details={'selection_status': reason, 'task': ident,
                                     'blockers': row['blockers'], 'deferrals': row['deferrals'],
                                     'current': active, **({'claim_skips':skipped} if claimant is not None else {})})
        return {'task': ident, 'title': task.title, 'status': row['status'],
                'selection_status': 'ready', 'sequence': row['sequence'],
                'model_override': task.model_override, 'unit_model': row['unit_model'],
                'unit': task.key, 'members': list(tracker.units[task.key]),
                'include_optional': tracker.include_optional, **off_plan_counts(tracker), **projection(tracker, ident),
                **({'claimant':claimant, 'claim_skips':skipped} if claimant is not None else {})}
    off_plan = off_plan_counts(tracker)
    status = 'all-claimed' if skipped else 'no-planned-work' if off_plan else 'complete'
    return {'task': None, 'selection_status': status, 'status': status, 'model_override': None,
            'unit_model': None,
            'include_optional': tracker.include_optional, **off_plan,
            **({'claimant':claimant, 'claim_skips':skipped} if claimant is not None else {})}
