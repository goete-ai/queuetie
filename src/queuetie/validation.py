"""Project checks distinguish corrupt managed evidence from unknown history."""
from __future__ import annotations
from .progress import phased
from .errors import require
from .journal import decode_journal


@phased('validation')
def validate_journal(tracker, raw):
    name = tracker.config.names['done']
    require(raw is not None, f'{name}: completion journal is missing; restore it from a trusted copy '
            '(init creates an empty journal only when no retained evidence is expected)')
    journal = decode_journal(raw, name=name)
    known = set(tracker.tasks) | set(tracker.state.get('removed', {}))
    accepted_records = []
    for record in journal.records:
        require(record.task in known,
                f'{name}:{record.line}: managed completion references unknown task {record.task}; '
                'restore its catalogue or removal archive', code='unknown_identity')
        if record.acceptance is not None:
            accepted_records.append(record)
            require(record.acceptance['scope']['edges'].keys() <= known,
                    f'{record.task}: acceptance references missing live/archive identities', code='unknown_identity')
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
                entry.acceptance_digest == event.get('acceptance_digest') and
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
    from .claim_state import validate_endings
    validate_endings(tracker.state)
    from .disposition_state import validate_planning_evidence
    validate_planning_evidence(tracker.state, journal)
    from .sequence_transfer_composition_state import validate_evidence as validate_transfer_evidence
    validate_transfer_evidence(tracker.state, journal)
    from .acceptance import validate_references
    validate_references(journal, accepted_records)
    return journal


def check_project(tracker, *, generated=False, count=None, strict_evidence=False,
                  models=False, strict_models=False, model_scope=None, single_model_units=False):
    """Read-only validation; a historical entry never sets a current checkbox."""
    require(all(type(value) is bool for value in (models, strict_models, single_model_units)),
            'model check policies must be booleans', code='invalid_arguments')
    model_check_requested = models or strict_models or single_model_units or model_scope is not None
    if model_check_requested:
        from .model_checks import validate_check_options
        validate_check_options(models=models, strict_models=strict_models,
                               model_scope=model_scope, single_model_units=single_model_units)
    for operation in ('removal', 'completion', 'lifecycle', 'planning', 'transfer', 'claim'):
        require(not tracker.state.get('pending_' + operation),
                f'interrupted {operation} is pending; run queuetie sync or retry the same command')
    from .milestones import ownership_coverage, require_ownership
    coverage = ownership_coverage(tracker)
    require_ownership(tracker)
    journal = validate_journal(tracker, tracker.file_bytes('done'))
    from .acceptance import require_current
    require_current(tracker, journal)
    from .lifecycle_state import evidence_cutoffs
    cutoffs = evidence_cutoffs(tracker.state)
    evidenced = {ident for ident, records in journal.by_task.items()
                 if len(records) > cutoffs.get(ident, 0)}
    missing = sorted(tracker.done - evidenced)
    warnings = [{'code': 'unmanaged-completion', 'task': ident,
                 'message': 'Completed checkbox has no machine-managed evidence; historical verification is unknown.'}
                for ident in missing]
    from .sequence_size import warnings as sequence_size_warnings
    warnings.extend(sequence_size_warnings(tracker))
    from .scheduling import scheduling_warnings
    warnings.extend(scheduling_warnings(tracker))
    from .acceptance import shared, state as acceptance_state
    context = shared(tracker)
    warnings.extend(dict(code='unknown-scoped-acceptance', task=gate,
                         message='Historical completed gate has no frozen acceptance scope; provenance remains unknown.')
                    for gate in context['gates'] if gate in tracker.done and
                    acceptance_state(tracker, journal, gate, **context)['state'] == 'unknown')
    if coverage['policy'] == 'report':
        warnings.extend(dict(code='unowned-commitment', task=ident,
                             message='Pending commitment has no primary milestone owner.')
                        for ident in coverage['unowned'])
    from .scope_history import unrecorded
    drift = unrecorded(tracker)
    if drift:
        warnings.append(dict(code='unrecorded-scope-change', changes=len(drift),
                             message=f'{len(drift)} scope membership change(s) are not in the scope history (a hand edit '
                                     'or an interrupted publication); the next native write, such as queuetie sync, '
                                     'records them as unattributed.'))
    require(not strict_evidence or not missing,
            'strict evidence check: completed tasks have no managed evidence: ' + ', '.join(missing))
    if generated:
        require(tracker.file_bytes('todo') == tracker.markdown(count).encode('utf-8'),
                f'{tracker.config.names["todo"]} is stale; run queuetie sync')
    if generated:
        from .views import check_views
        check_views(tracker)
    result = {'result': 'ok', 'tasks': len(tracker.tasks), 'work_units': len(tracker.units),
            'sequences': len(tracker.sequences), 'head': tracker.head, 'cycles': 0,
            'journal': {'file': tracker.config.names['done'], 'managed_records': len(journal.records)},
            'warnings': warnings, 'strict_evidence': strict_evidence}
    if tracker.milestones or coverage['policy'] != 'off':
        result.update(milestones=len(tracker.milestones), ownership=coverage)
    if tracker.releases:
        from .releases import coverage as release_coverage
        reports = {name: release_coverage(tracker,name) for name in tracker.releases}
        result.update(releases=len(tracker.releases),release_coverage=reports)
        warnings.extend(dict(code='release-coverage',release=name,problems=value['problems'])
                        for name,value in reports.items() if not value['valid'])
    if model_check_requested:
        from .model_checks import check_model_requests
        report = check_model_requests(tracker, models=models, strict_models=strict_models,
                                     model_scope=model_scope, single_model_units=single_model_units)
        result['model_check'] = report
        if report['result'] != 'ok':
            result['result'] = 'failed'
            require(False, 'Model checks failed; inspect the complete check report.',
                    code='model_validation_failed', details={'check': result})
    return result
