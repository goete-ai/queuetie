"""Read-only history assembled from retained journal text and correction events."""
from __future__ import annotations
from copy import deepcopy
from .lifecycle_state import counts
from .validation import validate_journal
from .deferrals import retained_history
from .catalogue import read_tasks

OMITTED_MESSAGE = '*No completion message supplied (--no-message).*'


def task_history(tracker, ident):
    detail = tracker.status(ident)
    journal = validate_journal(tracker, tracker.file_bytes('done'))
    records = journal.by_task.get(ident, ())
    transitions = [e for e in tracker.state.get('lifecycle', []) if ident in e['tasks']]
    archive = tracker.state.get('removed', {}).get(ident)
    if archive is not None and not transitions:
        transitions = [dict(operation='remove', operation_id=None, task=ident, tasks=[ident],
            reason=None, recorded_at=archive['removed_at'], head=archive['at_commit'],
            completion_counts=counts(journal, [ident]), archives={ident: archive}, source='archive')]
    buckets = {}
    from .disposition_inspection import captured_planning, inspection_planning
    for lifecycle_count, event in enumerate(transitions):
        # The captured completion position, not a wall-clock sort, orders the
        # transition. Same-second events and unknown legacy times remain stable.
        row = dict(operation=event['operation'], operation_id=event['operation_id'],
                   requested_task=event['task'], reason=event['reason'], recorded_at=event['recorded_at'],
                   head=event['head'], provenance='git' if event['head'] else 'no-git', source=event['source'])
        if event['operation'] == 'remove':
            old = event['archives'][ident]
            captured = read_tasks(tracker.config.tasks, text=old['block'])[ident]
            row.update(complete_before=old['complete'], disposition=captured.disposition,
                       archived_definition=old['block'],
                       archived_deferral=deepcopy(old['deferral']),
                       model_override=captured.model_override, test_guidance=captured.test_guidance, metadata=deepcopy(captured.metadata))
            row.update(captured_planning(tracker, ident, lifecycle_count=lifecycle_count,
                                         disposition=captured.disposition))
        buckets.setdefault(event['completion_counts'][ident], []).append(row)
    history = list(buckets.get(0, []))
    for index, record in enumerate(records, 1):
        history.append(dict(operation='done', operation_id=record.cycle, cycle=record.cycle,
                            digest=record.digest, message=record.payload,
                            message_omitted=record.payload.strip() == OMITTED_MESSAGE,
                            recorded_at=record.recorded_at, head=record.head,
                            provenance=record.provenance, source='managed-journal'))
        if record.acceptance is not None:
            history[-1].update(acceptance_digest=record.acceptance_digest, acceptance=deepcopy(record.acceptance))
        history.extend(buckets.get(index, []))
    from .notes import merge_notes
    history = merge_notes(tracker.state, ident, history)
    planning = inspection_planning(tracker, ident, history=True)
    from .claim_state import history as claim_history
    planning.update(claim_history(tracker, ident))
    if 'claim' in detail:
        planning['claim'] = deepcopy(detail['claim'])
    section = journal.sections.get(ident)
    context = ''
    if section:
        cursor = section.start
        chunks = []
        for record in records:
            chunks.append(journal.text[cursor:record.start])
            cursor = record.end
        chunks.append(journal.text[cursor:section.end])
        context = ''.join(chunks)
    return dict(task=ident, title=detail['title'], status=detail['status'], live=ident in tracker.tasks,
                model_override=detail['model_override'], test_guidance=detail['test_guidance'], disposition=detail['disposition'],
                complete=ident in tracker.done, archived_complete=detail['complete'] if archive is not None else None,
                history=history, journal_context=context, journal=tracker.config.names['done'],
                **planning,
                deferral_history=retained_history(tracker, ident),
                retained_deferral=deepcopy(archive['deferral'] if archive else tracker.state['deferrals'].get(ident)),
                ordering='Recorded completion order with lifecycle transitions and progress notes at captured positions; planning history uses durable append order and its recorded cycle context; unknown times stay unknown.',
                evidence_notice='Progress notes and planning decisions are not completion evidence. Completion messages record caller-supplied evidence, not tests executed or certified by queuetie. Historical events without a captured definition do not acquire the current disposition.')
