"""Test-only 0.15.0 scan-based planner used as a differential behavior oracle.

Frozen from the supplied release, not a runtime fallback or public command.
Do not optimize this reference alongside the production scheduler.
"""
from copy import deepcopy
from queuetie.errors import require
from queuetie.deferrals import expiry_order, remaining_for_unit


def reference_plan(self, count=None):
    count = self.config.defaults['forecast_length'] if count is None else count
    require(type(count) is int and count > 0, 'next count must be positive')
    done = set(self.done); entries = []; remaining = ''
    current = self.active(); active_key = self.tasks[current['task']].key if current else None
    original_ready = {row['unit'] for row in self.ready_units()
                      if not any(x['state'] == 'deferred' for x in row['deferrals'])}
    for _ in range(count):
        pending = self.pending_units(done)
        if not pending:
            remaining = 'complete'; break
        ready = [key for key in pending if not self.blockers(key, done)]
        eligible = [key for key in ready if not any(d['state'] == 'deferred'
                    for d in self.unit_deferrals(key, done))]
        # An already-running task continues; a new temporary deferral cannot abandon it.
        if active_key in ready and active_key not in eligible:
            eligible.append(active_key)
        if not eligible:
            remaining = 'all ready work deferred' if ready else 'unmet prerequisites'
            break
        def rank(key):
            members = pending[key]
            expired = any(d['state'] == 'reconsider now' for d in self.unit_deferrals(key, done))
            return (key != active_key, not expired,
                    min(self.tasks[x].metadata['priority'] for x in members),
                    min(self.tasks[x].position for x in members))
        key = min(eligible, key=rank); members = pending[key]
        entries.append({'unit': key, 'tasks': members,
                        'titles': [self.tasks[x].title for x in members],
                        'ready_now': key in original_ready,
                        'fallback': False, 'blockers': self.blockers(key),
                        'deferrals': self.unit_deferrals(key, done),
                        'priority': min(self.tasks[x].metadata['priority'] for x in members)})
        done.update(members)
    if not remaining:
        remaining = 'more work' if self.pending_units(done) else 'complete'
    # Forecasting a task's completion cannot predict a Git commit. If the
    # non-deferred forecast is short, show deferred alternatives for review,
    # without virtually completing them or unlocking their dependants.
    if len(entries) < count:
        candidates = []
        for key, members in self.pending_units(done).items():
            deferrals = self.unit_deferrals(key, done)
            if not any(d['state'] == 'deferred' for d in deferrals):
                continue
            candidates.append({'unit': key, 'tasks': members,
                               'titles': [self.tasks[x].title for x in members],
                               'ready_now': False, 'fallback': True,
                               'blockers': self.blockers(key), 'deferrals': deferrals,
                               'remaining_commits': remaining_for_unit(deferrals),
                               'priority': min(self.tasks[x].metadata['priority'] for x in members)})
        candidates.sort(key=lambda row: (*expiry_order(row), row['priority'],
                                         min(self.tasks[x].position for x in row['tasks'])))
        entries.extend(candidates[:count - len(entries)])
    deferred = []
    for task in self.tasks.values():
        entry = self.deferral(task.id)
        if entry and not task.done and self.enabled(task.id):
            deferred.append({**entry, 'blockers': self.blockers(task.key)})
    deferred.sort(key=lambda row: (*expiry_order(row), self.tasks[row['task']].position))
    pending_tasks = sum(len(x) for x in self.pending_units().values())
    total_pending_tasks = len(self.tasks) - len(self.done)
    queue_status = ('active' if current else 'ready' if original_ready else
                    'ineligible' if pending_tasks else 'drained')
    return {'current': current, 'head': self.head,
            'pending_tasks': pending_tasks, 'total_pending_tasks': total_pending_tasks,
            'optional_excluded_pending': total_pending_tasks - pending_tasks,
            'optional_policy': deepcopy(self.optional_policy), 'queue_status': queue_status,
            'forecast': entries, 'deferred': deferred, 'ready': self.ready_units(),
            'after_forecast': remaining, 'advisory': True,
            'optional_included': self.include_optional}

