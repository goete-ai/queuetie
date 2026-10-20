"""Read-only dependency explanations using the planner's own edges and blockers."""
from __future__ import annotations
from .impact import effective_dependencies, reverse_dependencies, dependant_paths
from .inventory import item_record


def _eligibility(tracker, key, done):
    members = [ident for ident in tracker.units[key] if ident not in done]
    blockers = tracker.blockers(key, done)
    deferrals = tracker.unit_deferrals(key, done)
    enabled = tracker.enabled(tracker.units[key][0])
    ready = tracker.planned(tracker.units[key][0]) and bool(members) and not blockers
    return {'unit': key, 'tasks': members, 'blockers': blockers, 'deferrals': deferrals,
            'disposition': tracker.tasks[tracker.units[key][0]].disposition,
            'enabled': enabled, 'prerequisite_ready': ready,
            'selectable': ready and enabled and not any(d['state'] == 'deferred' for d in deferrals)}


def _sequence_detail(tracker, ident, done_after):
    name = tracker.sequence_membership.get(ident)
    if name is None:
        return None
    sequence = tracker.sequences[name]
    index = sequence.items.index(ident)
    next_pending = next((i for i in sequence.items if i not in tracker.done), None)
    return {'sequence': name, 'title': sequence.title, 'position': index + 1, 'total': len(sequence.items),
            'previous': sequence.items[index - 1] if index else None,
            'next': sequence.items[index + 1] if index + 1 < len(sequence.items) else None,
            'next_pending': next_pending,
            'next_pending_status': item_record(tracker, next_pending)['status'] if next_pending else None,
            'next_pending_after': next((i for i in sequence.items if i not in done_after), None)}


def dependency_status(tracker, ident):
    """Explain one item's relationships and the conditional effect of finishing it.

    Only the addressed pending checkbox is virtually completed. This does not
    age deferrals, finish joint partners or downstream tasks, or change policy.
    Structural paths include completed claims; readiness uses current pending
    unit members, exactly as the planner does.
    """
    detail = item_record(tracker, ident)  # validates identity, also for archives
    report = {**detail, 'view': 'dependencies', 'live': ident in tracker.tasks,
              'sequence_detail': None, 'prerequisites': [], 'internal_references': [], 'dependants': []}
    simulation = {'tasks': [], 'allowed_now': False, 'blockers': [],
                  'policy_excluded': False, 'newly_prerequisite_ready_units': [],
                  'newly_selectable_units': [],
                  'assumption': 'Complete only this pending item; do not finish other tasks, age deferrals, or change policy.'}
    report['hypothetical_completion'] = simulation
    if not report['live']:
        simulation['reason'] = 'Removed items have no live scheduling relationships; archived metadata is historical.'
        return report

    task = tracker.tasks[ident]
    from .references import bindings, inspect
    typed = bindings(tracker).get(ident, [])
    if typed:
        report['references'] = [dict(inspect(tracker, row['reference']), relation=row['relation']) for row in typed]
    from .barriers import inherited
    barriers = inherited(tracker).get(ident)
    if barriers:
        report['start_barriers'] = barriers
    done_after = tracker.done | {ident}
    report['sequence_detail'] = _sequence_detail(tracker, ident, done_after)
    report['prerequisites'] = [dict(edge, complete=edge['prerequisite'] in tracker.done,
                                  currently_blocking=edge['member'] not in tracker.done and edge['prerequisite'] not in tracker.done)
                               for edge in effective_dependencies(tracker, ident)]
    members = tracker.units[task.key]
    report['internal_references'] = [dict(task=member, prerequisite=target, kinds=sorted(kinds), blocking=False)
                                    for member in members for target, kinds in tracker.edges[member].items()
                                    if target in members]
    completion_blockers = {edge['prerequisite'] for edge in report['prerequisites'] if not edge['complete']}
    planned = tracker.planned(ident)
    simulation.update(tasks=[] if task.done or not planned else [ident],
                      allowed_now=planned and not task.done and tracker.enabled(ident) and not completion_blockers,
                      blockers=[i for i in tracker.tasks if i in completion_blockers],
                      policy_excluded=not tracker.enabled(ident))
    simulation['reason'] = (f'{task.disposition.capitalize()} work requires an explicit planning commitment before completion.' if not planned else
                            'Already complete; no hypothetical change.' if task.done else
                            'Optional work is excluded by the current policy.' if not tracker.enabled(ident) else
                            'Completion has unmet work-unit prerequisites.' if completion_blockers else
                            'Completion is currently allowed; a message or --no-message is still required.')
    if not planned:
        simulation['assumption'] = 'Off-plan items cannot be completed or unlock planned work.'

    reverse = reverse_dependencies(tracker)
    paths = dependant_paths(tracker, ident, reverse=reverse)
    before = {key: _eligibility(tracker, key, tracker.done) for key in tracker.units}
    after = {key: _eligibility(tracker, key, done_after) for key in tracker.units}
    for key in tracker.units:
        if after[key]['prerequisite_ready'] and not before[key]['prerequisite_ready']:
            simulation['newly_prerequisite_ready_units'].append(after[key])
        if after[key]['selectable'] and not before[key]['selectable']:
            simulation['newly_selectable_units'].append(after[key])
    for owner, candidate in tracker.tasks.items():
        if owner == ident or owner not in paths:
            continue
        row = item_record(tracker, owner)
        old, new = before[candidate.key], after[candidate.key]
        report['dependants'].append({
            'task': owner, 'title': candidate.title, 'state': row['state'], 'status': row['status'],
            'disposition': candidate.disposition, 'planning_decision': row['planning_decision'],
            'delivery_membership': row['delivery_membership'], 'complete': candidate.done,
            'model_override': candidate.model_override,
            'unit': candidate.key, 'optional': row['optional'], 'enabled': row['enabled'],
            'direct': len(paths[owner]) == 1, 'path': paths[owner],
            'relationships': [e for e in reverse[ident] if e['task'] == owner],
            'blockers': old['blockers'], 'blockers_after': new['blockers'], 'deferrals': new['deferrals'],
            'prerequisite_ready': not candidate.done and old['prerequisite_ready'],
            'prerequisite_ready_after': not candidate.done and new['prerequisite_ready'],
            'selectable': row['selectable'], 'selectable_after': not candidate.done and new['selectable'],
            'newly_selectable': not candidate.done and new['selectable'] and not old['selectable'],
        })
    return report
