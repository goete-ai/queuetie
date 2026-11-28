"""Internal composed sequence-transfer writer, review tokens and exact recovery.

All membership edits publish in a single TASKS replacement. State and generated
views retain the established per-file durable replacement model, not rollback.
Graph, planning, selection and permitted lifecycle effects publish under one
outer intent (25.04). The public move adapter supplies bounded input and configuration binding (25.05).
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import uuid

from .completion_state import digest
from .config import Config
from .claim_state import stamp
from .errors import TaskError, require
from .lifecycle import _apply
from .operations import _load, _policy, _publish, _updated
from .sequence_transfers import _propose, affected_sequences, canonical_request, fail
from .sequence_transfer_state import advance_epochs, hash_data, intent_digest, state_digest, upgrade
from .state_storage import decode_state, dumps_state, ProposedState
from .storage import snapshot, state_lock
from .tracker import Tracker
from .validation import validate_journal


def _signature(tracker, request, *, legacy=False, composition_contract=True):
    """Bind affected meaning, not unrelated notes or absolute filesystem paths.

    Local epoch counters also reject managed away-and-back sequence edits, even
    when the visible lists return. New incoming relationships expand the binding.
    External edits that leave exactly the same bytes are inherently unobservable.
    """
    names = affected_sequences(request)
    subjects = set(request['targets'])
    if 'delivery' in request:
        # Delivery changes can alter every downstream acceptance boundary. Bind
        # the complete current definition graph conservatively, not just movers.
        subjects.update(tracker.tasks)
    if composition_contract and not legacy:
        from .sequence_transfer_composition import involved
        subjects.update(involved(request))
    connected = set(subjects)
    if not legacy:
        # The full graph may contain retained ordinary completion claims beyond
        # pending prerequisites. New proposals explicitly correct those claims;
        # their context is therefore affected even outside the moved component.
        from .impact import effective_dependencies
        connected.update(i for i in tracker.done if any(
            e['prerequisite'] not in tracker.done for e in effective_dependencies(tracker, i)))
    for name in names:
        if name in tracker.sequences:
            connected.update(tracker.sequences[name].items)
    while True:
        previous = set(connected)
        bindings = {i: set(edges) for i, edges in tracker.edges.items()}
        if composition_contract and not legacy:
            # Re-entry activates dormant explicit links. Bind their definitions
            # and gates now, rather than discovering them after review.
            for ident, task in tracker.tasks.items():
                for kind in ('requires', 'after'):
                    for reference in task.metadata[kind]:
                        bindings[ident].update(tracker.expand(reference))
                if task.gate:
                    bindings[ident].update(i for i, t in tracker.tasks.items() if t.group == task.group and not t.gate)
        for ident, edges in bindings.items():
            if ident in connected or connected.intersection(edges):
                connected.add(ident)
                connected.update(edges)
        for ident in tuple(connected):
            if ident in tracker.tasks:
                connected.update(tracker.units[tracker.tasks[ident].key])
        if previous == connected:
            break
    journal = validate_journal(tracker, tracker.file_bytes('done'))
    epochs = tracker.state.get('sequence_epochs', {'sequences': {}, 'tasks': {}})
    relevant_sequences = {name for name, seq in tracker.sequences.items() if connected.intersection(seq.items)} | names
    current = tracker.state['current']
    value = dict(
        request=request, files=tracker.config.names,
        config=tracker.config.raw.decode('utf-8') if tracker.config.raw is not None else None,
        policy=tracker.optional_policy, order=[i for i in tracker.tasks if i in connected],
        tasks={ident: dict(metadata=task.metadata, done=task.done,
                           body=task.body if ident in subjects or (not legacy and (task.gate or task.done)) else None)
               for ident, task in tracker.tasks.items() if ident in connected},
        edges={ident: edges for ident, edges in tracker.edges.items() if ident in connected},
        sequences={name: (None if name not in tracker.sequences else
                           dict(items=list(tracker.sequences[name].items),
                                block=tracker.catalogue_text[tracker.sequences[name].start:tracker.sequences[name].end]
                                if name in names else None)) for name in sorted(relevant_sequences)},
        epochs={
            'sequences': {name: epochs['sequences'].get(name, 0) for name in sorted(relevant_sequences)},
            'tasks': {ident: epochs['tasks'].get(ident, 0) for ident in sorted(connected)}},
        completion={ident: [(r.cycle, r.digest) for r in journal.by_task.get(ident, ())]
                    for ident in sorted(connected)},
        lifecycle=[e for e in tracker.state.get('lifecycle', []) if connected.intersection(e['tasks'])],
        planning=[e for e in tracker.state.get('planning_events', []) if connected.intersection(e['targets'])],
        selection=deepcopy(current) if current and current['task'] in connected else None,
        selections=[e for e in tracker.state['selections'] if e['task'] in connected],
        deferrals={i: e for i, e in tracker.state['deferrals'].items() if i in connected},
        deferral_events=[e for e in tracker.state.get('deferral_events', []) if e['task'] in connected])
    if not legacy:
        # Domain separation makes a new review unambiguously bind gate prose.
        # Existing schema-9 tokens/receipts used the older affected-input hash;
        # retain that exact algorithm for their explicitly recorded identities.
        value['transfer_graph_contract'] = 1
    if composition_contract and not legacy:
        value['transfer_composition_contract'] = 1
    if tracker.releases:
        value['releases'] = {name:dict(gate=r.gate,description=r.description,commitments=list(r.commitments))
                             for name,r in tracker.releases.items()}
    from .references import bindings
    typed = bindings(tracker)
    if typed:
        value['references'] = typed
    if 'delivery' in request:
        from .milestone_reorganization import declarations
        value['delivery_contract'] = 1
        value['milestones'] = declarations(tracker)
        from .references import parse
        if any(parse(ref) for row in request['delivery']['gates'].values() for refs in row.values() for ref in refs):
            value['typed_proposal_sequences'] = {name: dict(items=list(seq.items), description=seq.description,
                epoch=epochs['sequences'].get(name, 0)) for name, seq in tracker.sequences.items()}
        value['delivery_history'] = [e['operation_id'] for e in tracker.state.get('sequence_transfers', [])
            if 'delivery' in e['request'] and (request['request_id'] is None or e['request_id'] != request['request_id'])]
    claims = {key:lease for key,lease in tracker.state.get('claims', {}).items() if connected.intersection(lease['tasks'])}
    if claims: value['claims'] = claims
    return hash_data(value)


def _matches_revision(tracker, request, expected):
    return (expected == _signature(tracker, request) or
            'delivery' not in request and request['planning'] is None and not any(request['actions'].values()) and
            (expected == _signature(tracker, request, composition_contract=False) or
             expected == _signature(tracker, request, legacy=True)))


def capture_revision(tracker, request):
    """Capture an opaque, detached review token without reserving a write."""
    request = canonical_request(tracker, request)
    _propose(tracker, request)
    return _signature(tracker, request)


def _retry(tracker, request):
    key = request['request_id']
    from .claim_state import reserve_other_request
    reserve_other_request(tracker.state, key)
    if key is None:
        return None
    for row in [*tracker.state.get('notes', []), *tracker.state.get('planning_events', [])]:
        if row['request_id'] == key:
            fail('request_id_conflict', 'request ID belongs to a note or planning decision', request_id=key)
    previous = next((e for e in tracker.state.get('sequence_transfers', []) if e['request_id'] == key), None)
    if previous is None:
        return None
    if 'bulk' in previous:
        fail('request_id_conflict', 'request ID belongs to a heterogeneous bulk proposal', request_id=key)
    if previous['request'] != request:
        fail('request_id_conflict', request_id=key)
    if not _matches_revision(tracker, request, previous['post_revision']):
        fail('stale_retry', 'transfer retry crosses a later affected generation or execution/decision history',
             request_id=key, operation_id=previous['operation_id'])
    return previous


def _report(proposal, *, revision=None, dry_run=False, event=None, already=False, recovered=False):
    report = {key: deepcopy(value) for key, value in proposal.items() if key not in {'tracker', 'catalogue', 'edits'}}
    report.update(operation='sequence_transfer', result='ok' if report['can_apply'] else 'needs-decisions',
                  tasks=list(proposal['targets']), dry_run=dry_run,
                  changed=proposal['changed'] and not already, already_applied=already,
                  recovered=recovered, completion_evidence=False, done_preserved=True,
                  revision=revision, operation_id=event['operation_id'] if event is not None else None,
                  event=deepcopy(event) if event is not None and not dry_run else None,
                  event_identity_reserved=False, revalidate_on_apply=True)
    return report


def _event_report(event, *, already=False, recovered=False, dry_run=False, proposal=None, tracker=None):
    pairs = event['memberships']
    proposal = proposal or dict(request=event['request'], targets=event['request']['targets'], memberships=pairs,
                    sequences=event['sequences'], changed=True, can_apply=True,
                    changed_targets=[i for i, pair in pairs.items() if pair['before'] != pair['after']],
                    unchanged_targets=[i for i, pair in pairs.items() if pair['before'] == pair['after']])
    if 'composition' in event:
        compound = event['composition']
        proposal = deepcopy(proposal)
        proposal.update(planning_changes=deepcopy(compound['planning_changes']),
                        action_context=deepcopy(compound['actions']), associated_actions_supported=True,
                        required_actions=deepcopy(event['request']['actions']),
                        correction_reason=compound['correction_event']['reason'] if compound['correction_event'] else None)
        if 'delivery' in compound:
            proposal['delivery'] = deepcopy(compound['delivery'])
    report = _report(proposal, revision=event['revision'], event=event, already=already,
                     recovered=recovered, dry_run=dry_run)
    from .sequence_size import annotate
    return annotate(tracker, report) if tracker is not None else report


def _build(tracker, files, request, proposal, *, identity=None, legacy_signature=False,
           composition_contract=True, retained_composition=None, bulk=None, bulk_revision=None):
    journal = validate_journal(tracker, files[tracker.config.done])
    identity = identity or dict(operation_id=uuid.uuid4().hex,
                                recorded_at=(stamp(tracker.now) if tracker.state['schema'] >= 10 else datetime.now(timezone.utc).isoformat(timespec='seconds')), head=tracker.head)
    composition = None
    creations = []
    if proposal.get('creations'):
        # Bulk off-plan creations (46.02) record the same native planning event as
        # `add`, each identified from this transfer so recovery reproduces it.
        from .unplanned_creation import creation_event
        final = proposal['tracker']
        before_tasks = digest(tracker.catalogue_text.encode('utf-8'))
        after_tasks = digest(final.catalogue_text.encode('utf-8'))
        for ident, row in sorted(proposal['creations'].items()):
            child = dict(operation_id=hash_data(['bulk-creation', identity['operation_id'], ident])[:32],
                         recorded_at=identity['recorded_at'], head=identity['head'])
            creations.append(creation_event(final.include_optional, final, journal, ident, row['creation'], row['reason'],
                                            identity=child, before_tasks=before_tasks, after_tasks=after_tasks,
                                            revision=bulk_revision))
    if request and ('delivery' in request or request['planning'] is not None or any(request['actions'].values())):
        from .sequence_transfer_composition import build_compound
        updated, composition = build_compound(tracker, files, request, proposal, journal,
                                             identity=identity, retained=retained_composition)
        state = updated.state
        state['planning_events'].extend(creations)
    else:
        state = advance_epochs(upgrade(tracker, journal), tracker, proposal['tracker'])
        if bulk is not None:
            # A bulk rename's sequences follow the native rename epoch rule (47.09).
            from .renames import adjust_epochs, request_renames
            adjust_epochs(state, tracker.state, request_renames(bulk['request']))
        state['planning_events'].extend(creations)
        updated = _updated(proposal['tracker'], state=state)
    updated._files = {**files, updated.config.tasks: updated.catalogue_text.encode('utf-8')}
    event = dict(operation='sequence_transfer', **identity, request_id=bulk['request']['request_id'] if bulk else request['request_id'],
                 request=deepcopy(request), sequences=deepcopy(proposal.get('sequences', {})),
                 memberships=deepcopy(proposal.get('memberships', {})),
                 before_tasks=digest(tracker.catalogue_text.encode('utf-8')),
                 after_tasks=digest(updated.catalogue_text.encode('utf-8')),
                 revision=bulk_revision if bulk else _signature(tracker, request, legacy=legacy_signature, composition_contract=composition_contract),
                 post_revision='',
                 completion_evidence=False)
    if bulk is not None:
        from .bulk_publication import post_revision
        event['bulk'] = deepcopy(bulk)
        event['post_revision'] = post_revision(updated, request, event['request_id'])
    else:
        event['post_revision'] = _signature(updated, request, legacy=legacy_signature, composition_contract=composition_contract)
    if composition is not None:
        event['composition'] = composition
    state['sequence_transfers'].append(event)
    updated = _updated(updated, state=state)
    validate_journal(updated, files[updated.config.done])
    updated.markdown()
    return updated, event



def _preview_generation(tracker, files, request, proposal, revision):
    """Validate/render the full candidate without allocating or exposing IDs.

    Private deterministic placeholders exist only to run the ordinary native
    event validators and view renderer. They never escape in a report, reserve a
    request key, or promise an application time. Missing consent remains missing
    in the report; the hypothetical candidate shows what that exact consent
    would authorize, not a more permissive application path.
    """
    used = {e['operation_id'] for name in ('planning_events', 'lifecycle', 'notes', 'sequence_transfers')
            for e in tracker.state.get(name, [])}
    used.update(e['cycle'] for rows in tracker.state.get('completions', {}).values() for e in rows)
    def placeholder(kind):
        counter = 0
        while True:
            value = hash_data(dict(preview=revision, kind=kind, counter=counter))[:32]
            if value not in used:
                used.add(value)
                return value
            counter += 1
    identity = dict(operation_id=placeholder('transfer'), head=tracker.head,
                    recorded_at=tracker.today.isoformat() + 'T00:00:00+00:00')
    retained = {key: dict(operation_id=placeholder(key)) for key in ('planning_event', 'correction_event')}
    hypothetical = deepcopy(request)
    hypothetical['actions'] = deepcopy(proposal['required_actions'])
    return _build(tracker, files, hypothetical, proposal, identity=identity, retained_composition=retained)[0]


def recover_transfer(root, *, requested=None, count=None, include_optional=False, expected_revision=None, _bulk_request=None,
                     _prepared=None, _decoded=None):
    """Finish only the semantically reproduced intent under a held writer lock.

    `_prepared` is the bulk (generation, event, edits) the same command built
    just before publishing this receipt. It replaces the rebuild only when the
    receipt holds exactly that event and edits, after every input check (46.03).
    `_decoded` is (state bytes, state): the receipt the same command just
    published, used instead of decoding identical bytes (46.05).
    """
    root = Path(root).resolve()
    config = Config.load(root)
    files = snapshot(config.managed_paths())
    if files[config.state] is None:
        return None
    state = (_decoded[1] if _decoded is not None and _decoded[0] == files[config.state] else
             decode_state(files[config.state], str(config.state)))
    receipt = state.get('pending_transfer') if isinstance(state, dict) else None
    if receipt is None:
        return None
    require(files[config.tasks] is not None, 'missing catalogue during sequence-transfer recovery', code='conflict')
    published = Tracker(root, config=config, policy=_policy(config, files), state=state,
                        catalogue_text=files[config.tasks].decode('utf-8'), _allow_pending_transfer=True,
                        include_optional=include_optional)
    event, request = receipt['event'], receipt['event']['request']
    bulk = event.get('bulk')
    if bulk is not None:
        from .bulk_publication import normalized_retry
        require(requested is None, 'bulk publication is pending; retry its exact request or sync', code='recovery_pending')
        if _bulk_request is not None:
            try:
                matches = hash_data(normalized_retry(published, _bulk_request, bulk)) == bulk['intent']
            except TaskError:
                matches = False
            require(matches,
                    'another bulk request is pending; retry its exact intent or sync', code='recovery_pending',
                    details={'reason':'recovery_pending'})
        if expected_revision is not None and expected_revision == bulk.get('snapshot_revision'):
            # A retry with the whole-generation token the apply ran against (48.02)
            # names the same review as the retained proposal revision.
            expected_revision = event['revision']
        require(expected_revision is None or expected_revision == event['revision'],
                'pending bulk review differs from retained revision', code='conflict', details={'reason':'stale_revision'})
    else:
        require(_bulk_request is None, 'another native transfer is pending; retry it or sync', code='recovery_pending')
    if 'delivery' in request:
        require(expected_revision is None or expected_revision == event['revision'],
                'pending delivery review differs from its recorded revision', code='conflict')
    if requested is not None and requested != request:
        fail('recovery_pending', 'another sequence transfer is pending; run sync or retry its exact request')
    require(config.names == receipt['files'], 'configured paths changed during sequence transfer', code='conflict')
    actual_inputs = {str(p.relative_to(root)): digest(raw) for p, raw in files.items() if p != config.state}
    task_path = config.names['tasks']
    require(set(actual_inputs) == set(receipt['inputs']), 'configured input set changed during sequence transfer', code='conflict')
    for name, expected in receipt['inputs'].items():
        allowed = (expected, event['after_tasks']) if name == task_path else (expected,)
        require(actual_inputs[name] in allowed, name + ' changed during sequence transfer; preserve the recorded inputs', code='conflict')
    after = actual_inputs[task_path] == event['after_tasks']
    before_text = _apply(published.catalogue_text, receipt['edits'], reverse=True) if after else published.catalogue_text
    require(digest(before_text.encode('utf-8')) == event['before_tasks'] == receipt['inputs'][task_path],
            'cannot reconstruct sequence-transfer input generation')
    plain = deepcopy(state)
    plain['pending_transfer'] = None
    require(state_digest(plain) == receipt['state_sha256'], 'state changed during sequence transfer', code='conflict')
    tracker = Tracker(root, config=config, policy=_policy(config, files), state=plain, catalogue_text=before_text,
                      _head=event['head'], _today=published.today, _now=published.now)
    before_files = {**files, config.tasks: before_text.encode('utf-8')}
    tracker._files = before_files
    if bulk is not None:
        from .bulk_publication import result
        if _prepared is not None and _prepared[1] == event and _prepared[2] == receipt['edits']:
            updated = _prepared[0]
        else:
            from .bulk_publication import rebuild
            proposal, edits = rebuild(tracker, event)
            require(edits == receipt['edits'], 'bulk receipt edits differ from reproduced proposal', code='conflict')
            identity = {key:event[key] for key in ('operation_id','recorded_at','head')}
            updated, rebuilt = _build(tracker, before_files, request, proposal, identity=identity,
                retained_composition=event.get('composition'), bulk=bulk, bulk_revision=event['revision'])
            require(rebuilt == event, 'bulk native event differs from reproduced proposal', code='conflict')
        from .renames import request_renames
        _publish(updated, files, operation='move', outputs=[(config.tasks, updated.catalogue_text), (config.state, ProposedState(updated.state)),
                                 (config.todo, updated.markdown(count))], renames=request_renames(bulk['request']))
        return updated, result(event, tracker=updated, recovered=True)
    require(canonical_request(tracker, request) == request, 'transfer receipt has noncanonical bindings')
    legacy = (event['revision'] != _signature(tracker, request) and
              event['revision'] == _signature(tracker, request, legacy=True))
    composition_contract = event['revision'] == _signature(tracker, request)
    proposal = _propose(tracker, request, legacy_recovery=legacy, _size_kind='recovery',
                        _delivery_version=retained_delivery_version(event))
    require(proposal['can_apply'] and proposal['changed'] and proposal['edits'] == receipt['edits'],
            'sequence-transfer receipt differs from the validated proposal')
    identity = {key: event[key] for key in ('operation_id', 'recorded_at', 'head')}
    updated, rebuilt = _build(tracker, before_files, request, proposal, identity=identity,
                              legacy_signature=legacy, composition_contract=composition_contract,
                              retained_composition=event.get('composition'))
    require(rebuilt == event, 'sequence-transfer event differs from the reproduced proposal')
    _publish(updated, files, operation='move', outputs=[(config.tasks, updated.catalogue_text), (config.state, ProposedState(updated.state)),
                             (config.todo, updated.markdown(count))])
    return updated, _event_report(event, recovered=True, proposal=proposal, tracker=updated)


def retained_delivery_version(event):
    """The delivery record version a pending receipt retained, or None without delivery."""
    delivery = (event.get('composition') or {}).get('delivery')
    return delivery.get('version') if isinstance(delivery, dict) else None


def _canonical_review(tracker, raw, expected):
    try:
        return canonical_request(tracker, raw)
    except TaskError as error:
        if expected is not None and (error.code in {'unknown_identity', 'conflict'} or
                                     error.details.get('reason') in {'invalid_source', 'duplicate_target', 'duplicate_action'}):
            fail('stale_revision', 'reviewed target or container binding changed', publication='not-started')
        raise


def transfer_tasks(root, request, *, dry_run=False, _text_input=None):
    """Shared JSON-shaped composed transfer engine; public input is in moves.py.

    `expected_revision` accepts the token returned by a dry run/capture_revision.
    Exact keyed replay is checked before obsolete source assertions. A fresh true
    no-op never locks, upgrades storage, appends a receipt, or repairs stale views.
    """
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    require(isinstance(request, dict), 'transfer requires a request object', code='invalid_arguments',
            details={'reason': 'invalid_request'})
    raw = deepcopy(request)
    expected = raw.get('expected_revision')
    root = Path(root).resolve()
    captured = None
    try:
        captured, files = _load(root, read_only=True)
    except TaskError as error:
        if error.code != 'recovery_pending' or dry_run:
            raise
    if _text_input is not None:
        _text_input.validate(captured.config if captured is not None else Config.load(root))
    if captured is not None:
        from .disposition_state import validate_current
        validate_current(captured, strict=True)
        canonical = _canonical_review(captured, raw, expected)
        previous = _retry(captured, canonical)
        if previous is not None:
            return captured, _event_report(previous, already=True, dry_run=dry_run, tracker=captured)
        revision = _signature(captured, canonical)
        if expected is not None and not _matches_revision(captured, canonical, expected):
            fail('stale_revision', publication='not-started')
        proposal = _propose(captured, canonical)
        if dry_run or not proposal['changed'] and proposal['can_apply']:
            report = _report(proposal, revision=revision, dry_run=dry_run)
            if not proposal['changed']:
                report['files'] = []
            if dry_run and proposal['changed']:
                from .preview import describe
                # Unresolved obligation destinations cannot be invented even for
                # preview event validation. Expose the final catalogue and exact
                # missing decisions; native events are validated once supplied.
                incomplete = ('delivery' in proposal and not proposal['delivery']['decisions_valid'] or
                              not proposal.get('sequence_size', {}).get('can_apply', True))
                updated = proposal['tracker'] if incomplete else _preview_generation(captured, files, canonical, proposal, revision)
                preview = describe(captured, updated, [(updated.config.tasks, updated.catalogue_text),
                                   (updated.config.state, dumps_state(updated.state)),
                                   (updated.config.todo, updated.markdown())],
                                   operation='sequence_transfer', tasks=canonical['targets'])
                # Preserve the explicit membership lists, not describe's broader
                # presentation-oriented sequence records.
                preview.pop('sequences', None)
                preview['can_apply'] = proposal['can_apply']
                report.update(preview)
            return captured, report
    with state_lock(root):
        try:
            tracker, files = _load(root)
        except TaskError as error:
            if error.code != 'recovery_pending':
                raise
            pending, _ = _load(root, allow_pending=True)
            if _text_input is not None:
                _text_input.validate(pending.config)
            if pending.state.get('pending_transfer') is None:
                fail('recovery_pending', 'another operation is pending; run sync or retry that operation')
            if 'bulk' in pending.state['pending_transfer']['event']:
                fail('recovery_pending', 'bulk publication is pending; retry its exact request or sync')
            canonical = canonical_request(pending, raw)
            return recover_transfer(root, requested=canonical, expected_revision=expected)
        if _text_input is not None:
            _text_input.validate(tracker.config)
        if captured is None:
            # Another authorized process may have recovered while we waited.
            canonical = _canonical_review(tracker, raw, expected)
            previous = _retry(tracker, canonical)
            if previous is not None:
                return tracker, _event_report(previous, already=True, tracker=tracker)
            fail('recovery_pending', 'pending operation changed while acquiring the writer lock; inspect and retry')
        fresh = _canonical_review(tracker, raw, revision)
        previous = _retry(tracker, fresh)
        if previous is not None:
            return tracker, _event_report(previous, already=True, tracker=tracker)
        if fresh != canonical or _signature(tracker, fresh) != revision:
            fail('stale_revision', publication='not-started')
        proposal = _propose(tracker, fresh)
        from .sequence_size import require_admission
        if 'sequence_size' in proposal:
            require_admission(proposal['sequence_size'])
        if not proposal['can_apply']:
            fail('reconciliation_required', 'transfer requires the exact explicitly approved associated actions',
                 required_actions=proposal['required_actions'], missing_actions=proposal['missing_actions'],
                 unexpected_actions=proposal['unexpected_actions'], unsupported_actions=proposal['unsupported_actions'],
                 decisions_valid=proposal['decisions_valid'], gates=proposal['gate_effects'],
                 current_selection=proposal['current_selection'], completed_impact=proposal['completed_impact'],
                 **({'delivery': proposal['delivery']} if 'delivery' in proposal else {}),
                 publication='not-started')
        updated, event = _build(tracker, files, fresh, proposal)
        state = upgrade(tracker, validate_journal(tracker, files[tracker.config.done]))
        receipt = dict(schema=2 if 'delivery' in fresh else 1, event=event, edits=deepcopy(proposal['edits']),
                       inputs={str(p.relative_to(root)): digest(raw) for p, raw in files.items() if p != tracker.config.state},
                       files=dict(tracker.config.names), state_sha256=state_digest(state))
        receipt['intent_sha256'] = intent_digest(receipt)
        state['pending_transfer'] = receipt
        _publish(updated, files, [(tracker.config.state, ProposedState(state))])
        result, report = recover_transfer(root, requested=fresh, _decoded=(updated._files[tracker.config.state], state))
        report['recovered'] = False
        if 'sequence_size' in proposal:
            report.update(sequence_size=deepcopy(proposal['sequence_size']), warnings=deepcopy(proposal['warnings']))
        return result, report
