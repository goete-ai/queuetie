"""Project checks distinguish corrupt managed evidence from unknown history."""
from __future__ import annotations
from .errors import require
from .journal import decode_journal


def validate_journal(tracker, raw):
    name = tracker.config.names['done']
    require(raw is not None, f'{name}: completion journal is missing; restore it from a trusted copy '
            '(init creates an empty journal only when no retained evidence is expected)')
    journal = decode_journal(raw, name=name)
    known = set(tracker.tasks) | set(tracker.state.get('removed', {}))
    for record in journal.records:
        require(record.task in known,
                f'{name}:{record.line}: managed completion references unknown task {record.task}; '
                'restore its catalogue or removal archive', code='unknown_identity')
    tracked = {}
    for ident, history in tracker.state.get('completions', {}).items():
        for event in history:
            tracked[event['cycle']] = (ident, event)
    observed = journal.by_cycle
    require(tracked.keys() == observed.keys(),
            f'{name}: completion cycle ledger differs from journal; '
            f'missing records {sorted(tracked.keys() - observed.keys())}, '
            f'untracked records {sorted(observed.keys() - tracked.keys())}')
    for cycle, (ident, event) in tracked.items():
        entry = observed[cycle]
        require(entry.task == ident and entry.digest == event['digest'] and
                entry.recorded_at == event['recorded_at'] and entry.head == event['head'] and
                entry.provenance == ('git' if event['head'] else 'no-git'),
                f'{name}:{entry.line}: {ident}: recorded cycle metadata differs from task state')
    for ident, history in tracker.state.get('completions', {}).items():
        require([r.cycle for r in journal.by_task.get(ident, ()) if r.cycle] ==
                [event['cycle'] for event in history], f'{name}: {ident}: completion cycle order differs from state')
    for event in tracker.state.get('lifecycle', []):
        for ident, count in event['completion_counts'].items():
            require(count <= len(journal.by_task.get(ident, ())),
                    f'{name}: {ident}: lifecycle refers to missing completion history')
    from .notes import validate_note_history
    validate_note_history(tracker.state, journal)
    return journal


def check_project(tracker, *, generated=False, count=None, strict_evidence=False):
    """Read-only validation; a historical entry never sets a current checkbox."""
    for operation in ('removal', 'completion', 'lifecycle'):
        require(not tracker.state.get('pending_' + operation),
                f'interrupted {operation} is pending; run queuetie sync or retry the same command')
    journal = validate_journal(tracker, tracker.file_bytes('done'))
    from .lifecycle_state import evidence_cutoffs
    cutoffs = evidence_cutoffs(tracker.state)
    evidenced = {ident for ident, records in journal.by_task.items()
                 if len(records) > cutoffs.get(ident, 0)}
    missing = sorted(tracker.done - evidenced)
    warnings = [{'code': 'unmanaged-completion', 'task': ident,
                 'message': 'Completed checkbox has no machine-managed evidence; historical verification is unknown.'}
                for ident in missing]
    require(not strict_evidence or not missing,
            'strict evidence check: completed tasks have no managed evidence: ' + ', '.join(missing))
    if generated:
        require(tracker.file_bytes('todo') == tracker.markdown(count).encode('utf-8'),
                f'{tracker.config.names["todo"]} is stale; run queuetie sync')
    if generated:
        from .views import check_views
        check_views(tracker)
    return {'result': 'ok', 'tasks': len(tracker.tasks), 'work_units': len(tracker.units),
            'sequences': len(tracker.sequences), 'head': tracker.head, 'cycles': 0,
            'journal': {'file': tracker.config.names['done'], 'managed_records': len(journal.records)},
            'warnings': warnings, 'strict_evidence': strict_evidence}
