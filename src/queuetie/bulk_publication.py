"""Bulk admission and projections into the native transfer writer protocol.

There is one pending_transfer, one catalogue replacement and the same native
planning/correction children. Providers run only during unlocked preparation.
"""
from __future__ import annotations

from copy import copy, deepcopy
from datetime import date

from .bulk import Resolution, prepare
from .completion_state import digest
from .errors import TaskError, require
from .sequence_transfers import ACTIONS, affected_sequences, fail, membership
from .sequence_transfer_state import hash_data


def normalized_retry(tracker, request, bulk):
    """Resolve original bindings/allocation without allocating or validating models."""
    context = copy(tracker)
    context.aliases = bulk['aliases']
    context.tasks = dict(tracker.tasks)
    from .bulk import _new
    for ident in bulk['created_ids'].values():
        if ident not in context.tasks:
            context.tasks[ident] = _new(ident, len(context.tasks), {'title':'Bulk candidate'},
                                       tracker.config.defaults['priority'], '\n')
    resolution = Resolution(context, request, created=bulk['created_ids'])
    result = deepcopy(request)
    # A delivery may fill a sequence the same request adds (48.04). The catalogue
    # being recovered may not contain it yet, so stage it as created tasks are.
    from .bulk import _name, _sequence
    context.sequences = dict(tracker.sequences)
    for row in result['operations']:
        if row['kind'] == 'sequence' and row['operation'] == 'add' and _name(row['id']) not in context.sequences:
            items = resolution.ids(row['fields'].get('items', []))
            context.sequences[row['id']] = _sequence(None, row['id'], dict(row['fields'], items=items), '\n')
    for row in result['operations']:
        kind = row['kind']
        if kind == 'create':
            from .bulk_requests import FIELDS
            row.update(resolution.fields({k:v for k,v in row.items() if k in FIELDS}))
            if row.get('disposition', 'planned') != 'planned' and row.get('resolution_target') is not None:
                row['resolution_target'] = resolution.task(row['resolution_target'])
        elif kind == 'edit':
            row.update(target=resolution.task(row['target']), changes=resolution.fields(row['changes']))
        elif kind == 'release':
            from .bulk import release_fields
            row['fields'] = release_fields(row['fields'], resolution)
        elif kind == 'rename':
            from .renames import normalize
            row['renames'] = normalize(row['renames'])
        elif kind == 'reorder':
            from .reorders import canonical
            intent = canonical(row)
            row.clear()
            row.update(intent)
        elif kind == 'sequence':
            from .operations import _description, _title
            fields = row['fields']
            if 'title' in fields: fields['title'] = _title(fields['title'])
            if 'description' in fields: fields['description'] = _description(fields['description'])
            if 'items' in fields: fields['items'] = resolution.ids(fields['items'])
        else:
            native = resolution.delivery(row['request'], context)
            row['request'] = {k:v for k,v in native.items() if k not in ('request_id','include_optional')}
    return result


def post_revision(tracker, request, key):
    """Conservative definition/claim binding; notes and generated views may advance."""
    from .sequence_transfer_operations import _signature
    native = dict(targets=list(tracker.tasks), source={}, destination=None, position=None,
                  reason=None, planning=None, actions={k:[] for k in ACTIONS},
                  request_id=key, include_optional=tracker.include_optional)
    if 'delivery' in request: native['delivery'] = request['delivery']
    history = [row['operation_id'] for row in tracker.state.get('sequence_transfers', [])
               if row['request_id'] != key]
    return hash_data(dict(root=str(tracker.root), include_optional=tracker.include_optional,
        catalogue=digest(tracker.catalogue_text.encode('utf-8')), native=_signature(tracker, native), history=history))


def retry(tracker, request):
    key = request['request_id']
    from .claim_state import reserve_other_request
    reserve_other_request(tracker.state, key)
    for row in [*tracker.state.get('notes', []), *tracker.state.get('planning_events', [])]:
        if row['request_id'] == key: fail('request_id_conflict', request_id=key)
    previous = next((row for row in tracker.state.get('sequence_transfers', []) if row['request_id'] == key), None)
    if previous is None: return None
    if 'bulk' not in previous: fail('request_id_conflict', request_id=key)
    bulk = previous['bulk']
    # Identical submitted data remains comparable even if a later generation
    # removed a referenced identity. Other spellings use the captured bindings.
    try:
        matches = hash_data(normalized_retry(tracker, request, bulk)) == bulk['intent']
    except TaskError:
        # The exact original request (by its digest once settled) is stale, not a conflict.
        original = request == bulk['request'] if 'request' in bulk else hash_data(request) == bulk['request_sha256']
        if original: fail('stale_retry', request_id=key)
        matches = False
    if not matches: fail('request_id_conflict', request_id=key)
    if post_revision(tracker, previous['request'], key) != previous['post_revision']:
        fail('stale_retry', request_id=key, operation_id=previous['operation_id'])
    return previous


def native_proposal(before, final, report):
    """Supply the existing compound builder with the combined generation's facts."""
    request = final._bulk_transfer
    creations = deepcopy(getattr(final, '_bulk_creations', {}))
    if request is None: return {}, dict(tracker=final, catalogue=final.catalogue_text, creations=creations)
    from .disposition_transitions import _task_context
    effects = report['effects']
    actions = request['actions']
    context = dict(
        acknowledge_gates={i:deepcopy(effects['gates'][i]) for i in actions['acknowledge_gates']},
        reopen={i:dict(before=True, after=False) for i in actions['reopen']},
        clear_selection={i:dict(before=deepcopy(before.state['current']), after=None) for i in actions['clear_selection']},
        cancel_deferrals={i:dict(before=deepcopy(before.state['deferrals'][i]), after=None) for i in actions['cancel_deferrals']})
    return request, dict(tracker=final, catalogue=final.catalogue_text,
        # A destination this request adds starts from the list its `add` declared (48.04).
        sequences={n:dict(before=list(before.sequences[n].items) if n in before.sequences
                          else list(final._bulk_transfer_lists[n]), after=list(final.sequences[n].items))
                   for n in affected_sequences(request)},
        memberships={i:dict(before=membership(before,i), after=membership(final,i)) for i in request['targets']},
        planning_changes=report['planning_changes'], action_context=context,
        planning_context={i:dict(before=_task_context(before,i), after=_task_context(final,i))
                          for i in report['planning_changes']},
        dependency_changes=effects['dependency_changes'], delivery=report['delivery'],
        correction_reason=(request['reason'] or (request['planning']['reason'] if request['planning'] else None))
                          if actions['reopen'] else None, creations=creations)


def result(event, *, tracker, already=False, recovered=False, request=None):
    """`request` is the resubmitted request of a retry: a settled attachment keeps no operations."""
    bulk = event['bulk']
    operations = bulk['request']['operations'] if 'request' in bulk else request['operations']
    from .views import render_views
    views = getattr(tracker, '_published_views', None)  # just published from this tracker (46.05)
    outputs = {tracker.config.todo:tracker.markdown(), **(render_views(tracker, tracker._files) if views is None else views)}
    stale = sorted(str(path.relative_to(tracker.root)) for path,text in outputs.items()
                   if tracker._files.get(path) != text.encode('utf-8'))
    data = dict(operation='bulk', result='ok', request_id=event['request_id'],
        created_ids=deepcopy(bulk['created_ids']), operations=deepcopy(operations),
        operation_id=event['operation_id'], revision=event['revision'],
        changed=not already, already_applied=already, recovered=recovered,
        publication='authoritative' if stale else 'complete', recovery='sync' if stale else 'none',
        stale_views=stale, completion_evidence=False, done_preserved=True)
    from .sequence_size import annotate
    return annotate(tracker, data)


def rebuild(before, event):
    """Reproduce durable intent without a provider or a second allocation policy."""
    bulk = event['bulk']
    require(str(before.root) == bulk['root'], 'bulk recovery root changed', code='conflict')
    before.today = date.fromisoformat(bulk['today'])
    before.include_optional = bulk['include_optional']
    from .sequence_transfer_operations import retained_delivery_version
    final, report = prepare(before, bulk['request'], _snapshot_revision=bulk['snapshot_revision'],
                            _validation=(None, bulk['validation'], None), _size_kind='recovery',
                            _delivery_version=retained_delivery_version(event), explain=None)
    require(report['can_apply'] and report['changed'] and report['revision'] == event['revision'] and
            report['created_ids'] == bulk['created_ids'] and hash_data(report['request']) == bulk['intent'] and
            before.aliases == bulk['aliases'], 'bulk receipt differs from reproduced intent', code='conflict')
    request, proposal = native_proposal(before, final, report)
    require(request == event['request'], 'bulk delivery projection differs from retained intent', code='conflict')
    return proposal, final._bulk_edits


def reviewed_revision(before, report, token):
    """Map either accepted token kind to the proposal revision that binds publication (48.02).

    A proposal revision from preview binds the reviewed request and its inputs.
    A whole-generation token (``queuetie revision``, ``Snapshot.revision``) binds
    the inputs only, so a script need not pay for a preview; every consequence
    must then already be consented to in the request's ``actions``, which the
    unchanged reconciliation check enforces. Any other token stays stale.
    """
    from .api import _revision
    return report['revision'] if token in (report['revision'], _revision(before)) else token


def apply(project, request, expected_revision, *, before):
    from .api import _revision
    from .api_revision import CommandRevision
    from .operations import _load, _publish
    from .sequence_transfer_operations import _build, recover_transfer
    from .sequence_transfer_state import upgrade, state_digest, intent_digest
    from .state_storage import ProposedState
    from .storage import state_lock
    from .validation import validate_journal

    root = project._root
    if before.state.get('pending_transfer'):
        with state_lock(root):
            tracker, _ = _load(root, allow_pending=True)
            tracker.include_optional = project.include_optional
            if tracker.state.get('pending_transfer'):
                return recover_transfer(root, _bulk_request=request, expected_revision=expected_revision)
            require(not any(tracker.state.get('pending_'+name) for name in ('completion','lifecycle','planning','removal','claim')),
                    'another native operation became pending; retry it or sync', code='recovery_pending',
                    details={'reason':'recovery_pending'})
            # A cooperating sync/retry may have finished our captured intent.
            # Recheck its retained binding rather than attempting a new apply.
            previous = retry(tracker, request)
            require(previous is not None, 'captured bulk recovery is no longer pending; inspect the native history',
                    code='recovery_pending', details={'reason':'recovery_pending'})
            return tracker, result(previous, tracker=tracker, already=True, request=request)
    previous = retry(before, request)
    if previous is not None: return before, result(previous, tracker=before, already=True, request=request)
    final, report = prepare(before, request, explain=None)
    expected_revision = reviewed_revision(before, report, expected_revision)
    require(report['revision'] == expected_revision, 'bulk review changed; preview again', code='conflict',
            details={'reason':'stale_revision','publication':'not-started'})
    from .sequence_size import require_admission, annotate
    if 'sequence_size' in report:
        require_admission(report['sequence_size'])
    require(report['can_apply'], 'bulk proposal needs exact reconciliation consent', code='conflict',
            details=dict(reason='reconciliation_required', publication='not-started',
                         required_actions=report['required_actions'], missing_actions=report['missing_actions'],
                         unexpected_actions=report['unexpected_actions'], delivery=report['delivery']))
    observation = getattr(final, '_bulk_validation', None)
    generation = CommandRevision(root, tuple(before._files.items()), before.head, before.today)
    if not report['changed']:
        generation.validate(root)
        data = dict(operation='bulk', result='ok', request_id=request['request_id'], created_ids={},
            operations=deepcopy(request['operations']), operation_id=None, revision=report['revision'],
            changed=False, already_applied=False, recovered=False, publication='not-started', recovery='none',
            completion_evidence=False, done_preserved=True,
            **({'model_validation':observation[0]} if observation else {}))
        return before, annotate(before, data)
    with state_lock(root):
        tracker, files = _load(root, allow_pending=True)
        tracker.include_optional = project.include_optional
        if tracker.state.get('pending_transfer'):
            return recover_transfer(root, _bulk_request=request, expected_revision=expected_revision)
        require(not any(tracker.state.get('pending_'+name) for name in ('completion','lifecycle','planning','removal','claim')),
                'another native operation became pending; retry it or sync', code='recovery_pending',
                details={'reason':'recovery_pending'})
        # An identical cooperating writer can have published while we waited.
        previous = retry(tracker, request)
        if previous is not None: return tracker, result(previous, tracker=tracker, already=True, request=request)
        generation.validate(root)
        # The validated generation is byte-identical to the one prepared above, so
        # that preparation is this generation's (46.03); no second build is needed.
        reviewed = report
        require(reviewed['revision'] == expected_revision and reviewed['can_apply'],
                'bulk review changed under the writer lock', code='conflict',
                details={'reason':'stale_revision','publication':'not-started'})
        native, proposal = native_proposal(tracker, final, reviewed)
        bulk = dict(version=1, request=deepcopy(request), intent=hash_data(reviewed['request']),
                    created_ids=reviewed['created_ids'], aliases=deepcopy(tracker.aliases),
                    root=str(root), include_optional=project.include_optional, today=tracker.today.isoformat(),
                    snapshot_revision=_revision(tracker), validation=reviewed.get('model_validation_revision'))
        updated, event = _build(tracker, files, native, proposal, bulk=bulk, bulk_revision=expected_revision)
        state = upgrade(tracker, validate_journal(tracker, files[tracker.config.done]))
        receipt = dict(schema=3, event=event, edits=deepcopy(final._bulk_edits),
            inputs={str(p.relative_to(root)):digest(raw) for p,raw in files.items() if p != tracker.config.state},
            files=dict(tracker.config.names), state_sha256=state_digest(state))
        receipt['intent_sha256'] = intent_digest(receipt)
        state['pending_transfer'] = receipt
        try:
            _publish(updated, files, [(tracker.config.state, ProposedState(state))],
                     _model_receipt=observation[2] if observation else None)
        except TaskError as error:
            if error.code == 'conflict' and error.details.get('reason') == 'model_validation_stale':
                error.details.update(reason='validation_changed', native_reason='model_validation_stale')
            raise
        updated, data = recover_transfer(root, _bulk_request=request, expected_revision=expected_revision,
                                         _prepared=(updated, event, final._bulk_edits),
                                         _decoded=(updated._files[tracker.config.state], state))
        data['recovered'] = False
        if 'sequence_size' in reviewed:
            data.update(sequence_size=deepcopy(reviewed['sequence_size']), warnings=deepcopy(reviewed['warnings']))
        if observation: data['model_validation'] = observation[0]
        return updated, data
