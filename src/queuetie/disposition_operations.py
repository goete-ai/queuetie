"""Shared, recoverable planning authoring for public commitment workflows.

One pending intent binds one complete catalogue generation. Decision and reopen
records are state evidence; DONE is never a planning publication target.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import re
from pathlib import Path
import uuid

from .completion_state import digest
from .config import Config
from .claim_state import stamp
from .errors import TaskError, require
from .lifecycle import _apply
from .operations import _load, _policy, _publish
from .state_storage import decode_state, dumps_state, ProposedState
from .storage import snapshot, state_lock
from .tracker import Tracker
from .validation import validate_journal

ACTION_NAMES = ('clear_selection', 'cancel_deferrals', 'detach', 'acknowledge_gates', 'reopen')


def _hash(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf-8'))


def _ids(tracker, values, name):
    require(not isinstance(values, (str, bytes, dict)), name + ' must be a sequence of IDs', code='invalid_arguments')
    try:
        values = list(values)
    except TypeError:
        require(False, name + ' must be a sequence of IDs', code='invalid_arguments')
    ids = [tracker.resolve_id(i) for i in values]
    require(len(ids) == len(set(ids)), 'duplicate ' + name, code='invalid_arguments',
            details={'reason': 'duplicate_target'})
    for ident in ids:
        require(ident not in tracker.state.get('removed', {}), f'{ident}: retired target', code='conflict',
                details={'reason': 'retired_target'})
        require(ident in tracker.tasks, f'unknown task {ident}', code='unknown_identity')
    return ids


def _canonical(tracker, targets, disposition, *, reason, actions, placement, amend_reason,
               request_id, include_optional, resolution=None, resolution_target=None,
               evidence_notes=(), evidence_message=None, amend_resolution=False,
               _placement_intent=None, _allowed_sources=None):
    from .disposition_state import validate_request_id
    from .disposition_transitions import normalize_reason
    from .dispositions import validate_disposition
    validate_disposition(disposition)
    require(type(amend_reason) is bool and type(include_optional) is bool,
            'planning options must be booleans', code='invalid_arguments')
    targets = _ids(tracker, targets, 'targets')
    require(bool(targets), 'planning requires at least one target', code='invalid_arguments')
    if _allowed_sources is not None:
        require(all(tracker.tasks[i].disposition in _allowed_sources for i in targets),
                'this workflow does not accept the current disposition of every target',
                code='conflict', details={'reason': 'reconsideration_required'})
    if _placement_intent is not None:
        require(placement is None, 'supply either native placement or public placement intent', code='invalid_arguments')
        from .commitments import resolve_placement
        placement = resolve_placement(tracker, targets, _placement_intent, request_id)
    reason = normalize_reason(reason)
    validate_request_id(request_id)
    require(actions is None or isinstance(actions, dict) and set(actions) <= set(ACTION_NAMES),
            'unknown planning action', code='invalid_arguments')
    actions = {key: _ids(tracker, (actions or {}).get(key, ()), key) for key in ACTION_NAMES}
    require(placement is None or isinstance(placement, dict), 'placement must be a mapping', code='invalid_arguments')
    resolved_placement = {}
    for target, value in (placement or {}).items():
        ident, = _ids(tracker, [target], 'placement')
        require(ident not in resolved_placement, 'duplicate placement alias', code='invalid_arguments')
        require(value == 'group-only' or isinstance(value, dict) and set(value) == {'sequence', 'position'}
                and isinstance(value['sequence'], str) and type(value['position']) is int and value['position'] >= 0,
                'invalid fresh placement', code='invalid_arguments')
        resolved_placement[ident] = deepcopy(value)
    from .resolutions import canonical
    value = canonical(tracker, disposition, resolution, target=resolution_target,
                      evidence_notes=evidence_notes, evidence_message=evidence_message, targets=targets)
    require(type(amend_resolution) is bool and (not amend_resolution or value is not None),
            'amend_resolution requires a resolution', code='invalid_arguments')
    return dict(targets=targets, disposition=disposition, reason=reason, actions=actions,
                placement=resolved_placement, amend_reason=amend_reason,
                request_id=request_id, include_optional=include_optional,
                **({'resolution': value} if value is not None else {}),
                **({'amend_resolution': True} if amend_resolution else {}))


def _propose(tracker, request, *, _size_kind='authoring'):
    from .disposition_transitions import propose_transition
    tracker.include_optional = request['include_optional']
    proposal = propose_transition(tracker, request['targets'], request['disposition'],
                              reason=request['reason'], actions=request['actions'],
                              placement=request['placement'], amend_reason=request['amend_reason'],
                              resolution=request.get('resolution'), amend_resolution=request.get('amend_resolution', False),
                              _size_kind=_size_kind)
    from .sequence_size import annotate
    return annotate(tracker, proposal)


def _involved(request, proposal=None):
    ids = list(request['targets'])
    for source in (request['actions'], (proposal or {}).get('required_actions', {})):
        for key in ACTION_NAMES:
            ids.extend(source.get(key, ()))
    return list(dict.fromkeys(ids))


def _signature(tracker, request, proposal):
    """Bind addressed meaning while allowing unrelated prose/notes to progress."""
    from .disposition_state import cycle_context, postconditions
    journal = validate_journal(tracker, tracker.file_bytes('done'))
    involved = _involved(request, proposal)
    connected = set(involved)
    if request.get('resolution', {}).get('target'):
        connected.add(request['resolution']['target'])
    combined_edges = {ident: set(edges) for ident, edges in tracker.edges.items()}
    for ident, change in proposal.get('impact', {}).get('dependency_changes', {}).items():
        # A task created in the same bulk publication (48.04) has no prior meaning
        # to bind; the bulk revision binds it through the catalogue.
        if ident in combined_edges:
            combined_edges[ident].update(edge['prerequisite'] for edge in change['after'])
    # Membership and incoming/outgoing relationships can transmit gate or cycle
    # impact. Their metadata matters, but unrelated prose is not an edit target.
    while True:
        previous = set(connected)
        for ident, edges in combined_edges.items():
            if ident in connected or connected.intersection(edges):
                connected.add(ident)
                connected.update(edges)
        for ident in list(connected):
            if ident in tracker.tasks:
                connected.update(tracker.units[tracker.tasks[ident].key])
        if connected == previous:
            break
    tasks = {ident: {'metadata': deepcopy(tracker.tasks[ident].metadata),
                     'done': tracker.tasks[ident].done,
                     'body': tracker.tasks[ident].body if ident in involved else None}
             for ident in tracker.tasks if ident in connected}
    sequences = {name: list(sequence.items) for name, sequence in tracker.sequences.items()
                 if connected.intersection(sequence.items) or
                 any(isinstance(p, dict) and p['sequence'] == name for p in request['placement'].values())}
    value = dict(request=request, config=tracker.config.raw.decode('utf-8') if tracker.config.raw else None,
                      files=tracker.config.names, policy=tracker.optional_policy, tasks=tasks,
                      sequences=sequences, cycles=cycle_context(tracker, journal, involved),
                      eligibility=postconditions(tracker, journal, involved),
                      planning=[e for e in tracker.state.get('planning_events', [])
                                if set(involved).intersection(e['targets'])],
                      required=proposal['required_actions'], effects=proposal.get('action_context', {}),
                      impact=proposal.get('impact', {}))
    claims = {key:lease for key,lease in tracker.state.get('claims', {}).items() if set(involved).intersection(lease['tasks'])}
    if claims: value['claims'] = claims
    return _hash(value)


@dataclass(frozen=True)
class DispositionRevision:
    """A detached optimistic review token; capturing it never reserves a write."""
    root: Path
    request: dict
    signature: str

    @classmethod
    def capture(cls, tracker, targets, disposition, *, reason=None, actions=None, placement=None,
                amend_reason=False, request_id=None, include_optional=False, resolution=None,
                resolution_target=None, evidence_notes=(), evidence_message=None, amend_resolution=False):
        request = _canonical(tracker, targets, disposition, reason=reason, actions=actions,
                             placement=placement, amend_reason=amend_reason,
                             request_id=request_id, include_optional=include_optional,
                             resolution=resolution, resolution_target=resolution_target, evidence_notes=evidence_notes,
                             evidence_message=evidence_message, amend_resolution=amend_resolution)
        proposal = _propose(tracker, request)
        return cls(tracker.root, deepcopy(request), _signature(tracker, request, proposal))

    def validate(self, tracker, request, proposal):
        require(tracker.root == self.root and request == self.request and
                _signature(tracker, request, proposal) == self.signature,
                'planning proposal changed since review; capture a fresh proposal', code='conflict',
                details={'reason': 'stale_revision', 'publication': 'not-started'})


def _retry(tracker, journal, request):
    from .disposition_state import latest_decisions, postconditions
    key = request['request_id']
    from .claim_state import reserve_other_request
    reserve_other_request(tracker.state, key)
    if key is None:
        return None
    require(not any(e['request_id'] == key for e in tracker.state.get('sequence_transfers', [])),
            'request ID is already reserved by a sequence transfer', code='conflict',
            details={'reason': 'request_id_conflict'})
    require(not any(n.get('request_id') == key for n in tracker.state.get('notes', [])),
            'request ID is already reserved by a note', code='conflict', details={'reason': 'stale_retry'})
    event = next((e for e in tracker.state.get('planning_events', []) if e['request_id'] == key), None)
    if event is None:
        return None
    require(event['source_context']['request'] == request,
            'planning request ID is bound to a different request', code='conflict', details={'reason': 'stale_retry'})
    ordinal = tracker.state['planning_events'].index(event)
    latest = latest_decisions(tracker.state)
    for ident in event['targets']:
        require(tracker.tasks[ident].disposition == event['changes'][ident]['after'] and
                (ident not in latest or tracker.state['planning_events'].index(latest[ident]) <= ordinal),
                'planning retry crosses a later decision', code='conflict', details={'reason': 'stale_retry'})
    expected = event['source_context']['postconditions']
    require(postconditions(tracker, journal, list(expected)) == expected,
            'planning retry crosses changed completion, selection, hold or membership state',
            code='conflict', details={'reason': 'stale_retry'})
    from .disposition_transitions import gate_scope
    for ident, effect in event['actions']['effects']['acknowledge_gates'].items():
        require(gate_scope(tracker, ident) == effect['after'],
                'planning retry crosses changed acknowledged gate scope', code='conflict',
                details={'reason': 'stale_retry'})
    return event


def _report(proposal, event=None, *, dry_run=False, already=False, recovered=False):
    result = {key: deepcopy(proposal[key]) for key in
              ('targets', 'changes', 'unchanged_targets', 'actions', 'placement', 'required_actions',
               'missing_actions', 'unexpected_actions', 'impact', 'reason', 'action_context',
               'sequence_size', 'warnings', 'resolutions') if key in proposal}
    result.update(operation='planning', tasks=list(proposal['targets']), result='ok',
                  changed=proposal['kind'] is not None and not already,
                  can_apply=proposal['can_apply'], dry_run=dry_run, already_applied=already,
                  recovered=recovered, completion_evidence=False, done_preserved=True,
                  operation_id=None if dry_run or event is None else event['operation_id'],
                  event=None if dry_run else deepcopy(event), event_identity_reserved=False)
    result['revalidate_on_apply'] = True
    if event is not None:
        result['revision'] = event['source_context']['revision']
    return result


def _event_report(event, *, already=False, recovered=False, dry_run=False, tracker=None):
    proposal = dict(targets=event['targets'], changes=event['changes'], kind=event['kind'],
                    reason=event['reason'], action_context=event['actions']['effects'],
                    impact=event['source_context']['impact'],
                    actions=event['actions']['requested'], placement=event['placement'], can_apply=True,
                    unchanged_targets=[i for i, c in event['changes'].items() if not c['changed']])
    if 'resolutions' in event:
        proposal['resolutions'] = event['resolutions']
    report = _report(proposal, event, already=already, recovered=recovered, dry_run=dry_run)
    from .sequence_size import annotate
    return annotate(tracker, report) if tracker is not None else report


def apply_actions(state, journal, actions, *, identity, reason):
    """Apply explicitly validated eligibility/cycle corrections to detached state.

    Standalone planning and compound transfers share these native history paths;
    neither operation rewrites DONE or replaces selection/hold history.
    """
    from .deferrals import cancel_current
    from .lifecycle_state import counts
    state = deepcopy(state)
    for ident in actions['cancel_deferrals']:
        state = cancel_current(state, ident, recorded_at=identity['recorded_at'], head=identity['head'])
    if actions['clear_selection']:
        state['current'] = None
    reopen = actions['reopen']
    if reopen:
        state['lifecycle'].append(dict(operation_id=identity['correction_id'], operation='reopen',
            task=reopen[0], tasks=list(reopen), reason=reason,
            recorded_at=identity['recorded_at'], head=identity['head'],
            completion_counts=counts(journal, reopen), archives={}, source='recorded'))
    return state


def decision_event(tracker, files, request, proposal, staged, journal, *, identity, composition=None):
    """Record one native planning decision, also inside a compound publication."""
    from .disposition_state import cycle_context, postconditions
    before_cycles = cycle_context(tracker, journal,
                                  list(dict.fromkeys([*request['targets'], *request['actions']['reopen']])))
    event = dict(operation='planning', kind=proposal['kind'], operation_id=identity['operation_id'],
                 request_id=request['request_id'], recorded_at=identity['recorded_at'], head=identity['head'],
                 targets=list(request['targets']), changes=deepcopy(proposal['changes']), reason=proposal['reason'],
                 actions={'requested': deepcopy(request['actions']), 'effects': deepcopy(proposal['action_context'])},
                 placement=deepcopy(request['placement']), cycle_context=before_cycles,
                 source_context=dict(before_tasks=digest(files[tracker.config.tasks]),
                                     after_tasks=digest(proposal['catalogue'].encode('utf-8')),
                                     revision=_signature(tracker, request, proposal), request=deepcopy(request),
                                     impact=deepcopy(proposal['impact']),
                                     postconditions=postconditions(staged, journal, _involved(request)),
                                     correction_id=identity['correction_id']), completion_evidence=False)
    if composition is not None:
        event['source_context']['composition'] = deepcopy(composition)
    if proposal.get('resolutions'):
        event['resolutions'] = deepcopy(proposal['resolutions'])
    return event


def _build(tracker, files, request, proposal, *, identity=None):
    from .disposition_state import upgrade
    journal = validate_journal(tracker, files[tracker.config.done])
    state = upgrade(tracker, journal)
    identity = identity or dict(operation_id=uuid.uuid4().hex,
                                recorded_at=(stamp(tracker.now) if tracker.state['schema'] >= 10 else datetime.now(timezone.utc).isoformat(timespec='seconds')),
                                head=tracker.head,
                                correction_id=uuid.uuid4().hex if request['actions']['reopen'] else None)
    state = apply_actions(state, journal, request['actions'], identity=identity, reason=request['reason'])
    from .claim_state import end_for_tasks
    state = end_for_tasks(state, [i for i,c in proposal['changes'].items() if c['changed'] and c['after'] != 'planned'],
                          cause='withdraw', identity=identity)
    catalogue = proposal['catalogue']
    # The event depends on its proposed postconditions; this internal snapshot
    # validates graph/state structures before the event is appended.
    staged = Tracker(tracker.root, config=tracker.config, policy=(tracker.optional_policy, tracker.policy_bytes),
                     state=state, catalogue_text=catalogue, include_optional=request['include_optional'],
                     _head=identity['head'], _today=tracker.today, _now=tracker.now, _skip_planning_history=True)
    from .sequence_transfer_state import advance_epochs
    state = advance_epochs(state, tracker, staged)
    event = decision_event(tracker, files, request, proposal, staged, journal, identity=identity)
    state['planning_events'].append(event)
    updated = Tracker(tracker.root, config=tracker.config, policy=(tracker.optional_policy, tracker.policy_bytes),
                      state=state, catalogue_text=catalogue, include_optional=request['include_optional'],
                      _head=identity['head'], _today=tracker.today, _now=tracker.now)
    validate_journal(updated, files[tracker.config.done])
    updated.markdown()
    return updated, event


def recover_planning(root, *, requested=None, count=None, include_optional=False):
    """Finish one validated pending intent under the caller's writer lock."""
    from .disposition_state import state_digest
    root = Path(root).resolve()
    config = Config.load(root)
    files = snapshot(config.managed_paths())
    if files[config.state] is None:
        return None
    state = decode_state(files[config.state], str(config.state))
    receipt = state.get('pending_planning') if isinstance(state, dict) else None
    if receipt is None:
        return None
    if isinstance(receipt, dict) and receipt.get('schema') == 2:
        from .unplanned_creation import recover_creation
        return recover_creation(root, requested=requested, count=count,
                                include_optional=include_optional)
    require(files[config.tasks] is not None, 'missing catalogue during planning recovery', code='conflict')
    published = Tracker(root, config=config, policy=_policy(config, files), state=state,
                        catalogue_text=files[config.tasks].decode('utf-8'), _allow_pending_planning=True,
                        include_optional=include_optional)
    request = receipt['request']
    require(requested is None or requested == request,
            'another planning request is pending; run sync or retry the exact request', code='recovery_pending')
    require(config.names == receipt['files'], 'configured paths changed during planning publication', code='conflict')
    for key, path in [('done', config.done), ('todo', config.todo), ('config', config.config_file), ('policy', config.policy)]:
        require(digest(files[path]) == receipt['before'][key],
                f'{path.name} changed during planning publication; preserve and reconcile the recorded inputs', code='conflict')
    actual = digest(files[config.tasks])
    require(actual in (receipt['before']['tasks'], receipt['after_tasks']),
            'catalogue changed during planning publication; preserve and reconcile the recorded generation', code='conflict')
    before_text = (_apply(published.catalogue_text, receipt['edits'], reverse=True)
                   if actual == receipt['after_tasks'] else published.catalogue_text)
    require(digest(before_text.encode('utf-8')) == receipt['before']['tasks'], 'cannot reconstruct planning input generation')
    plain = deepcopy(state)
    plain['pending_planning'] = None
    require(state_digest(plain) == receipt['state_sha256'], 'planning state input changed', code='conflict')
    event = receipt['event']
    tracker = Tracker(root, config=config, policy=_policy(config, files), state=plain, catalogue_text=before_text,
                      include_optional=request['include_optional'], _head=event['head'], _today=published.today, _now=published.now)
    before_files = {**files, config.tasks: before_text.encode('utf-8')}
    tracker._files = before_files
    proposal = _propose(tracker, request, _size_kind='recovery')
    require(proposal['can_apply'] and proposal['kind'] is not None and proposal['edits'] == receipt['edits'],
            'planning receipt differs from the validated proposal')
    require(digest(proposal['catalogue'].encode('utf-8')) == receipt['after_tasks'],
            'cannot reproduce planning output generation')
    identity = {key: event[key] for key in ('operation_id', 'recorded_at', 'head')}
    identity['correction_id'] = event['source_context']['correction_id']
    updated, rebuilt = _build(tracker, before_files, request, proposal, identity=identity)
    require(rebuilt == event, 'planning event differs from the validated proposal')
    _publish(updated, files, operation='disposition', outputs=[(config.tasks, updated.catalogue_text), (config.state, ProposedState(updated.state)),
                             (config.todo, updated.markdown(count))])
    return updated, _event_report(event, recovered=True, tracker=updated)


def transition_tasks(root, targets, disposition, *, reason=None, actions=None, placement=None,
                     amend_reason=False, request_id=None, expected_revision=None, dry_run=False,
                     include_optional=False, resolution=None, resolution_target=None, evidence_notes=(),
                     evidence_message=None, amend_resolution=False,
                     _placement_intent=None, _allowed_sources=None, _text_input=None, _editor_revision=None):
    """Propose/publish a complete explicit existing-item planning decision.

    The public commitment adapter and direct off-plan creation share this
    provider-free foundation. Private adapter inputs resolve on both snapshots;
    persisted requests retain the established canonical schema.
    """
    from .disposition_state import validate_current, upgrade, state_digest, intent_digest
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    require(expected_revision is None or isinstance(expected_revision, DispositionRevision) or
            isinstance(expected_revision, str) and re.fullmatch(r'[0-9a-f]{64}', expected_revision),
            'expected_revision must be a DispositionRevision or captured SHA-256 token', code='invalid_arguments')
    require(not isinstance(targets, (str, bytes, dict)), 'targets must be a sequence of IDs', code='invalid_arguments')
    try:
        targets = list(targets)
    except TypeError:
        require(False, 'targets must be a sequence of IDs', code='invalid_arguments')
    arguments = dict(reason=reason, actions=deepcopy(actions), placement=deepcopy(placement),
                     amend_reason=amend_reason, request_id=request_id, include_optional=include_optional,
                     resolution=resolution, resolution_target=resolution_target, evidence_notes=deepcopy(evidence_notes),
                     evidence_message=evidence_message, amend_resolution=amend_resolution,
                     _placement_intent=deepcopy(_placement_intent), _allowed_sources=_allowed_sources)
    root = Path(root).resolve()
    captured = None
    try:
        captured, files = _load(root, read_only=True)
    except TaskError as error:
        if error.code != 'recovery_pending' or dry_run:
            raise
    if captured is not None:
        if _editor_revision is not None:
            _editor_revision.validate(captured, operation='disposition', ident=tuple(targets))
        if _text_input is not None:
            _text_input.validate(captured.config)
        validate_current(captured, strict=True)
        request = _canonical(captured, targets, disposition, **arguments)
        journal = validate_journal(captured, files[captured.config.done])
        previous = _retry(captured, journal, request)
        if previous is not None:
            return captured, _event_report(previous, already=True, dry_run=dry_run, tracker=captured)
        proposal = _propose(captured, request)
        signature = _signature(captured, request, proposal)
        if isinstance(expected_revision, DispositionRevision):
            expected_revision.validate(captured, request, proposal)
        elif expected_revision is not None:
            require(signature == expected_revision, 'planning proposal changed since review; capture a fresh proposal',
                    code='conflict', details={'reason': 'stale_revision', 'publication': 'not-started'})
        if proposal['kind'] is None and proposal['can_apply']:
            return captured, dict(_report(proposal, dry_run=dry_run), revision=signature)
        if dry_run:
            import difflib
            report = dict(_report(proposal, dry_run=True), revision=signature,
                          catalogue_diff=''.join(difflib.unified_diff(captured.catalogue_text.splitlines(True),
                              proposal['catalogue'].splitlines(True), fromfile=captured.config.names['tasks'],
                              tofile=captured.config.names['tasks'])))
            if proposal['can_apply']:
                updated, _ = _build(captured, files, request, proposal)
                from .preview import describe
                report.update(describe(captured, updated, [(updated.config.tasks, updated.catalogue_text),
                              (updated.config.state, dumps_state(updated.state)), (updated.config.todo, updated.markdown())],
                              operation='planning', tasks=request['targets']))
            else:
                report.update(result='needs-decisions', files=[], fields={},
                              revalidate_on_apply=True, event_identity_reserved=False)
            return captured, report
        revision = DispositionRevision(captured.root, deepcopy(request), _signature(captured, request, proposal))
    with state_lock(root):
        if captured is None:
            pending, _ = _load(root, allow_pending=True)
            if _editor_revision is not None:
                _editor_revision.validate(pending, operation='disposition', ident=tuple(targets))
            if _text_input is not None:
                _text_input.validate(pending.config)
            request = _canonical(pending, targets, disposition, **arguments)
            recovered = recover_planning(root, requested=request, include_optional=include_optional)
            require(recovered is not None, 'another operation is pending; run sync or its exact request', code='recovery_pending')
            return recovered
        tracker, files = _load(root)
        if _editor_revision is not None:
            _editor_revision.validate(tracker, operation='disposition', ident=tuple(targets))
        if _text_input is not None:
            _text_input.validate(tracker.config)
        validate_current(tracker, strict=True)
        fresh_request = _canonical(tracker, targets, disposition, **arguments)
        require(fresh_request == request, 'planning aliases changed while acquiring writer lock', code='conflict')
        journal = validate_journal(tracker, files[tracker.config.done])
        previous = _retry(tracker, journal, request)
        if previous is not None:
            return tracker, _event_report(previous, already=True, tracker=tracker)
        proposal = _propose(tracker, request)
        revision.validate(tracker, request, proposal)
        from .sequence_size import require_admission
        if 'sequence_size' in proposal:
            require_admission(proposal['sequence_size'])
        require(proposal['can_apply'], 'planning transition requires exact explicit reconciliation', code='conflict',
                details={'reason': 'reconciliation_required', 'missing_actions': proposal['missing_actions'],
                         'unexpected_actions': proposal['unexpected_actions'], 'publication': 'not-started'})
        if proposal['kind'] is None:
            return tracker, _report(proposal)
        updated, event = _build(tracker, files, request, proposal)
        config = tracker.config
        state = upgrade(tracker, journal)
        receipt = dict(schema=1, event=event, request=deepcopy(request), edits=deepcopy(proposal['edits']),
                       before={key: digest(files[path]) for key, path in
                               [('tasks', config.tasks), ('done', config.done), ('todo', config.todo),
                                ('config', config.config_file), ('policy', config.policy)]},
                       after_tasks=digest(updated.catalogue_text.encode('utf-8')),
                       state_sha256=state_digest(state), files=dict(config.names))
        receipt['intent_sha256'] = intent_digest(receipt)
        state['pending_planning'] = receipt
        _publish(updated, files, [(config.state, ProposedState(state))])
        result, report = recover_planning(root, requested=request, include_optional=include_optional)
        report['recovered'] = False
        if 'sequence_size' in proposal:
            report.update(sequence_size=deepcopy(proposal['sequence_size']), warnings=deepcopy(proposal['warnings']))
        return result, report
