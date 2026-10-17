"""Native off-plan capture using the common planning publication protocol.

The new identity first appears as one typed pending creation, then in TASKS, then
as a retained planning event. Recovery rebuilds the ordinary add proposal; a
receipt's source edits and hashes alone never authorize catalogue replacement.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import uuid

from .completion_state import digest
from .disposition_state import (intent_digest, postconditions, state_digest,
                                upgrade, validate_creation, validate_current)
from .errors import require
from .state_storage import decode_state, dumps_state
from .tracker import Tracker
from .validation import validate_journal


def candidate_creation(tracker, catalogue_text, ident, *, disposition='unplanned'):
    """Validate a new off-plan definition without a clock, identity or write."""
    require(type(tracker.include_optional) is bool, 'include_optional must be a boolean',
            code='invalid_arguments')
    validate_current(tracker, strict=True)
    require(ident not in tracker.tasks and ident not in tracker.state.get('removed', {}),
            f'{ident}: off-plan capture requires a new identity', code='conflict')
    candidate = Tracker(tracker.root, config=tracker.config,
                        policy=(tracker.optional_policy, tracker.policy_bytes),
                        state=deepcopy(tracker.state), catalogue_text=catalogue_text,
                        include_optional=tracker.include_optional, _head=tracker.head,
                        _today=tracker.today, _skip_planning_history=True)
    require(set(candidate.tasks) == set(tracker.tasks) | {ident} and
            not candidate.tasks[ident].gate and disposition in ('unplanned', 'rejected') and candidate.tasks[ident].disposition == disposition,
            'off-plan capture must add exactly one non-gate definition')
    from .disposition_transitions import _execution_invariants
    _execution_invariants(candidate)
    return candidate


def _request(ident, reason, include_optional, disposition='unplanned'):
    from .disposition_transitions import ACTIONS, normalize_reason
    return dict(targets=[ident], disposition=disposition, reason=normalize_reason(reason, required=disposition == 'rejected'),
                actions={key: [] for key in ACTIONS}, placement={}, amend_reason=False,
                request_id=None, include_optional=include_optional)


def _rebuild_candidate(tracker, ident, creation, reason):
    """Re-enter canonical localized add authoring, never execute captured edits."""
    from .operations import _prepare_task_add
    validate_creation(creation)
    candidate, actual = _prepare_task_add(
        tracker, ident, **deepcopy(creation), source=None, in_sequence=None, group=None,
        expected_revision=None, _model_input=None, reason=reason)
    require(actual == ident and candidate.creation_arguments == creation,
            'off-plan creation differs from canonical add semantics')
    return candidate


def _edits(before, after):
    """One canonical add changes one localized span, including section spacing."""
    start, common = 0, min(len(before), len(after))
    while start < common and before[start] == after[start]:
        start += 1
    end = 0
    while end < common - start and before[-end - 1] == after[-end - 1]:
        end += 1
    old = before[start:len(before) - end] if end else before[start:]
    new = after[start:len(after) - end] if end else after[start:]
    require(old != new, 'off-plan creation must change the catalogue')
    return [dict(start=start, before=old, after=new)]


def _build(tracker, files, candidate, ident, creation, reason, *, identity=None):
    from .disposition_operations import _hash
    from .disposition_transitions import ACTIONS, _task_context
    journal = validate_journal(tracker, files[tracker.config.done])
    state = upgrade(tracker, journal)
    request = _request(ident, reason, tracker.include_optional, creation['disposition'])
    identity = identity or dict(operation_id=uuid.uuid4().hex,
                                recorded_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                                head=tracker.head)
    before_hash = digest(files[tracker.config.tasks])
    after_hash = digest(candidate.catalogue_text.encode('utf-8'))
    revision = _hash(dict(creation=creation, request=request, before_tasks=before_hash,
                         after_tasks=after_hash, state=state_digest(state),
                         files=tracker.config.names, config=tracker.config.raw.decode('utf-8')
                         if tracker.config.raw is not None else None,
                         policy=tracker.optional_policy))
    event = dict(operation='planning', kind='creation', **identity, request_id=None,
                 targets=[ident], changes={ident: dict(before=None, after=creation['disposition'], changed=True)},
                 reason=request['reason'], actions=dict(requested=deepcopy(request['actions']),
                     effects={key: {} for key in ACTIONS}), placement={},
                 cycle_context={ident: dict(completion_count=0, cycles=[], lifecycle_count=0, complete=False)},
                 source_context=dict(before_tasks=before_hash, after_tasks=after_hash,
                     revision=revision, request=request,
                     impact=dict(targets={ident: dict(before=None, after=_task_context(candidate, ident))},
                                 gates={}, sequences={}, reopen=[], dependency_changes={}),
                     postconditions=postconditions(candidate, journal, [ident]), correction_id=None,
                     creation=deepcopy(creation)), completion_evidence=False)
    state['planning_events'].append(event)
    updated = Tracker(tracker.root, config=tracker.config,
                      policy=(tracker.optional_policy, tracker.policy_bytes), state=state,
                      catalogue_text=candidate.catalogue_text, include_optional=tracker.include_optional,
                      _head=identity['head'], _today=tracker.today)
    validate_journal(updated, files[tracker.config.done])
    updated.markdown()
    updated.planning_event = deepcopy(event)
    return updated, event


def describe_creation(tracker, files, candidate, ident, *, reason=None):
    """Expose the exact proposed definition without reserving event provenance."""
    from .preview import describe
    from .disposition_transitions import normalize_reason
    creation = candidate.creation_arguments
    rebuilt = _rebuild_candidate(tracker, ident, creation, reason)
    require(rebuilt.catalogue_text == candidate.catalogue_text and candidate.state == tracker.state,
            'off-plan creation proposal changed before preview', code='conflict')
    result = describe(tracker, candidate,
                      [(candidate.config.tasks, candidate.catalogue_text),
                       (candidate.config.todo, candidate.markdown())], operation='add', tasks=[ident])
    state_path = str(candidate.config.state.relative_to(candidate.root))
    if not any(row['path'] == state_path for row in result['files']):
        result['files'].insert(1, dict(path=state_path, changed=True))
    result.update(candidate_id=ident, completion_evidence=False,
                  planning=dict(kind='creation', before=None, after=creation['disposition'],
                                reason=normalize_reason(reason), operation_id=None,
                                recorded_at=None, head=None, completion_evidence=False))
    return result


def publish_creation(tracker, files, candidate, ident, *, reason=None, _model_receipt=None):
    """Publish an already reviewed add under the caller's ordinary writer lock."""
    from .operations import _publish
    creation = deepcopy(candidate.creation_arguments)
    rebuilt = _rebuild_candidate(tracker, ident, creation, reason)
    require(rebuilt.catalogue_text == candidate.catalogue_text and candidate.state == tracker.state,
            'off-plan creation proposal changed before publication', code='conflict',
            details={'publication': 'not-started'})
    updated, event = _build(tracker, files, candidate, ident, creation, reason)
    state = upgrade(tracker, validate_journal(tracker, files[tracker.config.done]))
    config = tracker.config
    receipt = dict(schema=2, creation=creation, event=event,
                   request=deepcopy(event['source_context']['request']),
                   edits=_edits(tracker.catalogue_text, updated.catalogue_text),
                   before={key: digest(files[path]) for key, path in
                           [('tasks', config.tasks), ('done', config.done), ('todo', config.todo),
                            ('config', config.config_file), ('policy', config.policy)]},
                   after_tasks=digest(updated.catalogue_text.encode('utf-8')),
                   state_sha256=state_digest(state), files=dict(config.names))
    receipt['intent_sha256'] = intent_digest(receipt)
    state['pending_planning'] = receipt
    Tracker(tracker.root, config=config, policy=(tracker.optional_policy, tracker.policy_bytes),
            state=state, catalogue_text=tracker.catalogue_text,
            include_optional=tracker.include_optional, _allow_pending_planning=True,
            _head=tracker.head, _today=tracker.today)
    _publish(updated, files, [(config.state, dumps_state(state))], _model_receipt=_model_receipt)
    result, _ = recover_creation(tracker.root, requested=receipt['request'])
    return result


def recover_creation(root, *, requested=None, count=None, include_optional=False):
    """Finish only the recorded native creation; preserve conflicting inputs."""
    from .config import Config
    from .disposition_operations import _event_report
    from .lifecycle import _apply
    from .operations import _policy, _publish
    from .storage import snapshot
    root = Path(root).resolve()
    config = Config.load(root)
    files = snapshot(config.managed_paths())
    require(files[config.state] is not None and files[config.tasks] is not None,
            'missing native creation inputs', code='conflict')
    state = decode_state(files[config.state], str(config.state))
    published = Tracker(root, config=config, policy=_policy(config, files), state=state,
                        catalogue_text=files[config.tasks].decode('utf-8'),
                        include_optional=include_optional, _allow_pending_planning=True)
    receipt = state.get('pending_planning')
    require(receipt is not None and receipt['schema'] == 2,
            'no pending native off-plan creation', code='recovery_pending')
    request, event = receipt['request'], receipt['event']
    require(requested is None or requested == request,
            'another planning request is pending; run sync', code='recovery_pending')
    require(config.names == receipt['files'], 'configured paths changed during creation publication', code='conflict')
    for key, path in [('done', config.done), ('todo', config.todo), ('config', config.config_file), ('policy', config.policy)]:
        require(digest(files[path]) == receipt['before'][key],
                f'{path.name} changed during creation publication; preserve and reconcile the inputs', code='conflict')
    actual = digest(files[config.tasks])
    require(actual in (receipt['before']['tasks'], receipt['after_tasks']),
            'catalogue changed during creation publication; preserve the recorded generation', code='conflict')
    before_text = (_apply(published.catalogue_text, receipt['edits'], reverse=True)
                   if actual == receipt['after_tasks'] else published.catalogue_text)
    require(digest(before_text.encode('utf-8')) == receipt['before']['tasks'],
            'cannot reconstruct off-plan creation input')
    plain = deepcopy(state)
    plain['pending_planning'] = None
    require(state_digest(plain) == receipt['state_sha256'], 'creation state input changed', code='conflict')
    tracker = Tracker(root, config=config, policy=_policy(config, files), state=plain,
                      catalogue_text=before_text, include_optional=request['include_optional'],
                      _head=event['head'], _today=published.today)
    before_files = {**files, config.tasks: before_text.encode('utf-8')}
    tracker._files = before_files
    ident, = event['targets']
    candidate = _rebuild_candidate(tracker, ident, receipt['creation'], request['reason'])
    require(_edits(before_text, candidate.catalogue_text) == receipt['edits'] and
            digest(candidate.catalogue_text.encode('utf-8')) == receipt['after_tasks'],
            'creation receipt differs from canonical localized add')
    identity = {key: event[key] for key in ('operation_id', 'recorded_at', 'head')}
    updated, rebuilt = _build(tracker, before_files, candidate, ident, receipt['creation'],
                              request['reason'], identity=identity)
    require(rebuilt == event, 'creation event differs from the validated add proposal')
    _publish(updated, files, [(config.tasks, updated.catalogue_text),
                             (config.state, dumps_state(updated.state)), (config.todo, updated.markdown(count))])
    return updated, _event_report(event, recovered=True)
