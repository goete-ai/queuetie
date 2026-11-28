"""Supported version-1 explicit-root queries, native commands and bulk proposals.

Bulk validation and publication reuse the shared graph and native writer.
No command is executed through the CLI or by parsing human output.
"""
from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module
import hashlib
import inspect
import json
import math
from pathlib import Path
import re
from typing import ClassVar

from .errors import TaskError, require
from .tracker import Tracker

API_VERSION = 1


def _plain(value, active=None, depth=0):
    """Detach explicit Python data without invoking custom conversion hooks."""
    active = set() if active is None else active
    require(depth <= 32, 'API argument nesting exceeds 32', code='invalid_arguments')
    kind = type(value)
    require(kind in (str, int, float, bool, type(None), dict, list, tuple),
            'API arguments must contain ordinary data', code='invalid_arguments')
    if kind is str:
        require(not any(0xD800 <= ord(c) <= 0xDFFF for c in value),
                'API text must contain Unicode scalars', code='invalid_arguments')
    if kind is float:
        require(math.isfinite(value), 'API numbers must be finite', code='invalid_arguments')
    if kind not in (dict, list, tuple):
        return value
    require(id(value) not in active, 'API arguments cannot contain cycles', code='invalid_arguments')
    active.add(id(value))
    try:
        if kind is dict:
            require(all(type(k) is str for k in value), 'API argument keys must be strings', code='invalid_arguments')
            return {_plain(k, active, depth + 1): _plain(v, active, depth + 1) for k, v in value.items()}
        return [_plain(v, active, depth + 1) for v in value]
    finally:
        active.remove(id(value))


def _encoded(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(',', ':'))


class ApiError(TaskError):
    """Stable native error category plus detached reason/publication/recovery."""
    def __init__(self, message, *, code='invalid_data', reason=None, details=None,
                 publication='not-started', recovery='none'):
        data = dict(details or {})
        data.update(reason=reason or data.get('reason', code), publication=publication, recovery=recovery)
        super().__init__(message, code=code, details=data)

    @property
    def details(self):
        return json.loads(self._details_json)

    @details.setter
    def details(self, value):
        self._details_json = _encoded(value)

    @property
    def reason(self): return self.details['reason']
    @property
    def publication(self): return self.details['publication']
    @property
    def recovery(self): return self.details['recovery']

    def to_dict(self):
        return dict(code=self.code, reason=self.reason, message=str(self), details=self.details,
                    publication=self.publication, recovery=self.recovery)


def _error(error, *, publication='not-started', recovery=None):
    if isinstance(error, ApiError):
        return error
    details = getattr(error, 'details', {})
    code = getattr(error, 'code', 'interrupted' if isinstance(error, KeyboardInterrupt) else 'io_error')
    if recovery is None:
        recovery = ('sync' if code == 'recovery_pending' or publication in ('intent-recorded', 'authoritative')
                    else 'inspect' if publication != 'not-started' else 'none')
    return ApiError(str(error) or code, code=code, details=details,
                    publication=publication, recovery=recovery)


@dataclass(frozen=True, slots=True, init=False)
class QueryResult:
    root: str
    revision: str
    _data_json: str
    api_version: ClassVar[int] = API_VERSION

    def __init__(self, root, revision, data):
        object.__setattr__(self, 'root', str(root))
        object.__setattr__(self, 'revision', revision)
        object.__setattr__(self, '_data_json', _encoded(data))

    @property
    def data(self):
        return json.loads(self._data_json)

    def to_dict(self):
        return dict(api_version=self.api_version, root=self.root, revision=self.revision, data=self.data)


@dataclass(frozen=True, slots=True, init=False)
class OperationResult(QueryResult):
    operation: str
    changed: bool
    already_applied: bool
    publication: str
    recovery: str

    def __init__(self, root, revision, data, *, operation, changed, already_applied=False,
                 publication='complete', recovery='none'):
        QueryResult.__init__(self, root, revision, data)
        for key, value in dict(operation=operation, changed=changed, already_applied=already_applied,
                               publication=publication, recovery=recovery).items():
            object.__setattr__(self, key, value)

    def to_dict(self):
        return {**QueryResult.to_dict(self), **{key: getattr(self, key) for key in (
            'operation', 'changed', 'already_applied', 'publication', 'recovery')}}


@dataclass(frozen=True, slots=True, init=False)
class BulkPreview(QueryResult):
    """Detached final-graph review; it reserves no IDs, keys or approval."""
    @property
    def request_id(self): return self.data['request_id']
    @property
    def created_ids(self): return self.data['created_ids']
    @property
    def can_apply(self): return self.data['can_apply']
    @property
    def required_actions(self): return self.data['required_actions']
    @property
    def missing_actions(self): return self.data['missing_actions']
    @property
    def unexpected_actions(self): return self.data['unexpected_actions']
    @property
    def effects(self): return self.data['effects']

    def to_dict(self):
        # `effects` stays in `data` only; it is not repeated beside it (46.01).
        return {**QueryResult.to_dict(self), **{key: getattr(self, key) for key in (
            'request_id', 'created_ids', 'can_apply', 'required_actions', 'missing_actions',
            'unexpected_actions')}}


@dataclass(frozen=True, slots=True, init=False)
class BulkResult(OperationResult):
    """Detached native bulk publication or exact-retry acknowledgement."""
    @property
    def request_id(self): return self.data['request_id']
    @property
    def created_ids(self): return self.data['created_ids']

    def to_dict(self):
        return {**OperationResult.to_dict(self), 'request_id':self.request_id, 'created_ids':self.created_ids}


def _revision(tracker):
    files = tracker._files
    require(files is not None, 'native result lacks a captured generation')
    from .changes import revision_of
    return revision_of(tracker.root, tracker.include_optional, tracker.head, tracker.today, files,
                       tracker.state.get('claims'), tracker.now)


@dataclass(frozen=True, slots=True, init=False)
class ChangeReport(QueryResult):
    """Detached changes since an earlier Snapshot or cursor; `snapshot` is the current generation."""
    snapshot: Snapshot | None

    def __init__(self, root, revision, data, snapshot=None):
        QueryResult.__init__(self, root, revision, data)
        object.__setattr__(self, 'snapshot', snapshot)

    @property
    def changed(self): return self.data['changed']
    @property
    def precision(self): return self.data['precision']
    @property
    def cursor(self): return self.data['cursor']


def _bind(function, *args, **kwargs):
    try:
        inspect.signature(function).bind(*args, **kwargs)
    except TypeError as error:
        raise ApiError(str(error), code='invalid_arguments', reason='invalid_arguments') from error


@dataclass(frozen=True, slots=True, init=False)
class Snapshot:
    root: str
    revision: str
    _tracker: Tracker

    @classmethod
    def _from_tracker(cls, tracker):
        # Commit waits use captured HEAD; eagerly freeze ancestry so subsequent
        # snapshot queries cannot consult a changed or removed repository.
        for ident in tracker.state['deferrals']:
            tracker.deferral(ident)
        result = object.__new__(cls)
        object.__setattr__(result, 'root', str(tracker.root))
        object.__setattr__(result, 'revision', _revision(tracker))
        object.__setattr__(result, '_tracker', tracker)
        return result

    def _query(self, name, *args, **kwargs):
        try:
            arguments = _plain(kwargs)
            function = getattr(self._tracker, name)
            positional = _plain(args)
            _bind(function, *positional, **arguments)
            return QueryResult(self.root, self.revision, function(*positional, **arguments))
        except (TaskError, OSError, KeyboardInterrupt) as error:
            raise _error(error) from error

    def status(self, ident, **options): return self._query('status', ident, **options)
    def tree(self, root=None): return self._query('tree', root)
    def inventory(self, **filters): return self._query('inventory', **filters)
    def label_status(self, **filters): return self._query('label_status', **filters)
    def review(self, **filters): return self._query('review', **filters)
    def rejected(self, **filters): return self._query('rejected', **filters)
    def ready_units(self, exclude_models=()): return self._query('ready_units', exclude_models=exclude_models)
    def next_task(self, **options): return self._query('next_task', **options)
    def plan(self, count=None, policy=None, exclude_models=()):
        return self._query('plan', count, policy=policy, exclude_models=exclude_models)
    def sequence_status(self, ident=None): return self._query('sequence_status', ident)
    def milestone_status(self, ident=None, **filters): return self._query('milestone_status', ident, **filters)
    def release_status(self, ident=None, **filters): return self._query('release_status', ident, **filters)
    def delivery_status(self, **filters): return self._query('delivery_status', **filters)
    def roadmap_status(self, **filters): return self._query('roadmap_status', **filters)
    def baseline_status(self, name=None, **options): return self._query('baseline_status', name, **options)
    def scope_report(self, **options): return self._query('scope_report', **options)

    def prerequisite(self, reference):
        try:
            from .references import inspect as inspect_reference
            return QueryResult(self.root, self.revision, inspect_reference(self._tracker, reference))
        except (TaskError, OSError, KeyboardInterrupt) as error:
            raise _error(error) from error

    def check(self, **options):
        try:
            from .validation import check_project
            options = _plain(options)
            _bind(check_project, self._tracker, **options)
            return QueryResult(self.root, self.revision, check_project(self._tracker, **options))
        except (TaskError, OSError, KeyboardInterrupt) as error:
            raise _error(error) from error

    def compare(self, incoming):
        try:
            require(type(incoming) is Snapshot, 'compare requires another Snapshot', code='invalid_arguments')
            from .comparison import compare_captured
            return QueryResult(self.root, self.revision,
                               compare_captured(self._tracker, incoming._tracker.catalogue_text))
        except (TaskError, OSError, KeyboardInterrupt) as error:
            raise _error(error) from error


_COMMANDS = {
    'claim_task': ('claim_operations', 'claim_task'), 'renew_claim': ('claim_operations', 'renew_claim'),
    'release_claim': ('claim_operations', 'release_claim'), 'takeover_claim': ('claim_operations', 'takeover_claim'),
    'initialize': ('operations', 'initialize'),
    'add_task': ('operations', 'add_task'), 'edit_task': ('operations', 'edit_task'),
    'done_task': ('operations', 'done_task'), 'change_sequence': ('sequence_ops', 'change_sequence'),
    'change_milestone': ('milestone_ops', 'change_milestone'), 'change_release': ('release_ops', 'change_release'),
    'change_prerequisites': ('prerequisite_ops', 'change_prerequisites'), 'move_tasks': ('moves', 'move_tasks'),
    'rename_containers': ('renames', 'rename_containers'),
    'reorder_containers': ('reorders', 'reorder_containers'),
    'disposition_tasks': ('commitments', 'disposition_tasks'), 'remove_tasks': ('removal', 'remove_tasks'),
    'reopen_task': ('lifecycle', 'reopen_task'), 'restore_task': ('lifecycle', 'restore_task'),
    'note_task': ('notes', 'note_task'),
    'record_baseline': ('baselines', 'record_baseline'), 'retire_baseline': ('baselines', 'retire_baseline'),
    **{name: ('operations', 'change_state') for name in ('select', 'defer', 'undefer', 'sync')},
}


def _outcome(name, arguments, returned, dry_run):
    if isinstance(returned, tuple):
        tracker, data = returned
    else:
        tracker = returned
        if dry_run:
            data = tracker.preview
        elif name == 'add_task':
            data = dict(operation='add', result='ok', **tracker.status(tracker.added_task))
        elif name == 'edit_task':
            ids = tracker.edited_tasks
            data = (dict(operation='edit', result='ok', **tracker.status(ids[0])) if len(ids) == 1 else
                    dict(operation='edit', result='ok', tasks=ids, items=[tracker.status(i) for i in ids]))
        elif name == 'done_task':
            ident = (tracker.closing_gate(arguments['ident']) if arguments.get('sequence')
                     else tracker.resolve_id(arguments['ident']))
            data = dict(operation='done', task=ident, result='ok', current=tracker.state['current'], head=tracker.head)
        else:
            data = dict(operation=name, result='ok', head=tracker.head, current=tracker.state['current'])
    from .sequence_size import annotate
    return tracker, annotate(tracker, data)


def _publication(before):
    """Conservative error observation after native locks have been released."""
    if before is None:
        return 'unknown'
    try:
        from .snapshots import capture_project
        from .state_storage import decode_state
        captured = capture_project(before.root)
        if captured.files == before._files:
            return 'not-started'
        if captured.files.get(before.config.tasks) != before._files.get(before.config.tasks):
            return 'authoritative'
        raw = captured.files[captured.config.state]
        if raw is not None:
            state = decode_state(raw, 'API recovery observation')
            if any(state.get('pending_' + name) for name in ('completion', 'lifecycle', 'planning', 'transfer', 'removal', 'claim')):
                return 'intent-recorded'
        if captured.files != before._files:
            return 'unknown'
        return 'not-started'
    except (TaskError, OSError):
        return 'unknown'


def _progressive(method):
    """Add `progress=None`: a callable receiving each phase event of the call (46.04).

    Events are detached dictionaries, as `queuetie --progress` writes them; see
    queuetie.progress. Results and errors are the same with or without it.
    """
    import functools
    @functools.wraps(method)
    def wrapper(self, *args, progress=None, **kwargs):
        if progress is not None and not callable(progress):
            raise _error(TaskError('progress must be callable or None', code='invalid_arguments'))
        from .progress import reporting
        with reporting(progress):
            return method(self, *args, **kwargs)
    signature = inspect.signature(method)
    wrapper.__signature__ = signature.replace(parameters=[*signature.parameters.values(), inspect.Parameter(
        'progress', inspect.Parameter.KEYWORD_ONLY, default=None)])
    return wrapper


class Project:
    """An explicit canonical root and optional policy; construction writes nothing."""
    __slots__ = ('_root', '_include_optional', '_last_probe')

    def __init__(self, root: str | Path, *, include_optional: bool = False):
        try:
            require(type(root) is str or isinstance(root, Path), 'root must be an absolute str or Path', code='invalid_arguments')
            require(Path(root).is_absolute(), 'root must be absolute; cwd discovery is not part of this API', code='invalid_arguments')
            require(type(include_optional) is bool, 'include_optional must be boolean', code='invalid_arguments')
            self._root = Path(root).resolve()
            self._include_optional = include_optional
            self._last_probe = None
        except (TaskError, OSError) as error:
            raise _error(error) from error

    @property
    def root(self): return str(self._root)
    @property
    def include_optional(self): return self._include_optional

    def capture(self) -> Snapshot:
        try:
            return Snapshot._from_tracker(Tracker(self._root, include_optional=self._include_optional))
        except (TaskError, OSError, KeyboardInterrupt) as error:
            raise _error(error) from error

    def _own(self, snapshot):
        if type(snapshot) is not Snapshot or snapshot.root != self.root:
            raise ApiError('snapshot belongs to a different root or optional policy', code='conflict', reason='root_mismatch')
        if snapshot._tracker.include_optional != self.include_optional:
            raise ApiError('snapshot optional policy differs', code='conflict', reason='policy_mismatch')

    def _probe(self, *, retain_capture=False):
        from .changes import Probe, probe
        current = probe(self._root, include_optional=self._include_optional, previous=self._last_probe,
                        retain_capture=retain_capture)
        # Concurrent callers may replace this hint out of order. Reuse is still
        # safe because probe compares it with newly captured, exact state bytes.
        self._last_probe = Probe(current.revision, current.components, current._state)
        return current

    def _from_probe(self, current, previous):
        return Snapshot._from_tracker(Tracker(self._root, include_optional=self._include_optional,
                                             _captured=current._captured, _previous=previous._tracker,
                                             _decoded=current._decoded))

    def probe(self) -> QueryResult:
        """The current opaque revision and a change cursor, without rebuilding the catalogue."""
        try:
            current = self._probe()
            return QueryResult(self.root, current.revision, current.to_dict())
        except (TaskError, OSError, KeyboardInterrupt) as error:
            raise _error(error) from error

    def refresh(self, snapshot: Snapshot | None = None) -> Snapshot:
        """A new capture, or `snapshot` itself while its revision is still current."""
        if snapshot is not None:
            self._own(snapshot)
            try:
                current = self._probe(retain_capture=True)
                if current.revision == snapshot.revision:
                    return snapshot
                return self._from_probe(current, snapshot)
            except (TaskError, OSError, KeyboardInterrupt) as error:
                raise _error(error) from error
        return self.capture()

    def changes(self, since: Snapshot | str, *, limit: int = 100) -> ChangeReport:
        """Bounded changes since a Snapshot (task fields) or a probe cursor (scopes only)."""
        try:
            from . import changes
            changes.check_limit(limit)
            if type(since) is not str:
                self._own(since)
            current = self._probe(retain_capture=type(since) is not str)
            if type(since) is str:
                old_revision, parts = changes.decode_cursor(since)
                data = changes.scoped_report(old_revision, parts, current, limit=limit)
                return ChangeReport(self.root, current.revision, {**data, 'cursor': current.cursor})
            if current.revision == since.revision:
                data = changes.unchanged(since.revision, limit=limit)
                return ChangeReport(self.root, since.revision, {**data, 'cursor': current.cursor}, since)
            snapshot = self._from_probe(current, since)
            probes = changes.tracker_probe(since._tracker), changes.tracker_probe(snapshot._tracker)
            data = changes.report(since._tracker, snapshot._tracker, limit=limit, probes=probes)
            return ChangeReport(self.root, snapshot.revision, {**data, 'cursor': probes[1].cursor}, snapshot)
        except (TaskError, OSError, KeyboardInterrupt) as error:
            raise _error(error) from error

    @_progressive
    def preview(self, request: dict, *, snapshot: Snapshot | None = None, detail: bool = False) -> BulkPreview:
        """A compact review by default; `detail=True` adds the resulting catalogue and every explanation."""
        try:
            require(type(detail) is bool, 'detail must be boolean', code='invalid_arguments')
            from .bulk_requests import admit
            from .bulk import prepare
            request = admit(request)
            if snapshot is None:
                snapshot = self.capture()
            if type(snapshot) is not Snapshot or snapshot.root != self.root:
                raise ApiError('snapshot belongs to a different root', code='conflict', reason='root_mismatch')
            if snapshot._tracker.include_optional != self.include_optional:
                raise ApiError('snapshot optional policy differs', code='conflict', reason='policy_mismatch')
            from .bulk_publication import retry, result
            previous = retry(snapshot._tracker, request)
            if previous is not None:
                from .sequence_transfers import ACTIONS
                empty = {key:[] for key in ACTIONS}
                data = dict(result(previous, tracker=snapshot._tracker, already=True, request=request),
                    can_apply=True, required_actions=previous['request'].get('actions',empty),
                    missing_actions=empty, unexpected_actions=empty, effects={}, files=[], catalogue_diff='',
                    detail='full' if detail else 'compact', omitted=[] if detail else ['catalogue'],
                    **({'catalogue': snapshot._tracker.catalogue_text} if detail else {}))
                return BulkPreview(self.root, data['revision'], data)
            _, data = prepare(snapshot._tracker, request, explain='full' if detail else 'compact')
            return BulkPreview(self.root, data['revision'], data)
        except (TaskError, OSError, KeyboardInterrupt) as error:
            raise _error(error) from error

    @_progressive
    def apply(self, request: dict, *, expected_revision: str) -> BulkResult:
        """Publish one bulk proposal reviewed at `expected_revision` (28.04, 48.02).

        The token is the preview's proposal revision, which binds the request and
        its inputs, or a whole-generation revision (`Snapshot.revision`,
        `probe()`, `queuetie revision`), which binds the inputs only. Either way,
        any concurrent change makes it stale, and consequences need consent in
        the request's `actions`.
        """
        before, entered = None, False
        try:
            from .bulk_requests import admit
            from .bulk_publication import apply
            request = admit(request)
            require(type(expected_revision) is str and re.fullmatch(r'[0-9a-f]{64}',expected_revision),
                    'apply requires a preview or generation revision', code='invalid_arguments')
            before = Tracker(self._root, include_optional=self.include_optional, _allow_pending_transfer=True)
            entered = True
            _, data = apply(self, request, expected_revision, before=before)
            return BulkResult(self.root, data['revision'], data, operation='bulk', changed=data['changed'],
                already_applied=data['already_applied'], publication=data['publication'], recovery=data['recovery'])
        except (TaskError, OSError, KeyboardInterrupt) as error:
            known = getattr(error,'details',{}).get('publication')
            publication = 'not-started' if not entered or known == 'not-started' else _publication(before)
            if before is not None and before.state.get('pending_transfer') and publication == 'not-started':
                event = before.state['pending_transfer']['event']
                publication = ('authoritative' if hashlib.sha256(before.catalogue_text.encode('utf-8')).hexdigest()
                               == event['after_tasks'] else 'intent-recorded')
            raise _error(error, publication=publication) from error

    @_progressive
    def command(self, name: str, arguments: dict | None = None, *,
                expected_revision: str | None = None, dry_run: bool = False, detail: bool = False) -> OperationResult:
        before = None
        entered = False
        try:
            require(type(name) is str and name in _COMMANDS, 'unsupported API command', code='invalid_arguments',
                    details={'reason': 'unsupported_operation'})
            require(type(dry_run) is bool, 'dry_run must be boolean', code='invalid_arguments')
            require(type(detail) is bool and (dry_run or not detail), 'detail applies to dry_run previews',
                    code='invalid_arguments')
            require(expected_revision is None or type(expected_revision) is str and re.fullmatch(r'[0-9a-f]{64}', expected_revision),
                    'expected_revision must be a snapshot revision', code='invalid_arguments')
            args = _plain({} if arguments is None else arguments)
            require(type(args) is dict, 'command arguments must be an object', code='invalid_arguments')
            require(not any(k.startswith('_') or k.endswith('_file') or k in
                    ('root', 'include_optional', 'dry_run', 'expected_revision', 'detail') for k in args),
                    'private hooks, streams, files and command context are not argument fields', code='invalid_arguments')
            module, attr = _COMMANDS[name]
            function = getattr(import_module('.' + module, __package__), attr)
            original = dict(args)
            policy = args.pop('model_validation', None)
            require(name != 'edit_task' or type(args.get('changes', {})) is dict,
                    'edit changes must be an object', code='invalid_arguments')
            pair = args.get('model_override') if name == 'add_task' else args.get('changes', {}).get('model_override') if name == 'edit_task' else None
            require(policy is None or pair is not None and policy in ('auto', 'required', 'skip'),
                    'model_validation requires an explicit nonnull pair', code='invalid_arguments')
            if pair is not None:
                from .model_validation import ModelAuthoringValidation
                validator = ModelAuthoringValidation(policy)
                args['_model_validator'] = validator
            else:
                validator = None
            parameters = inspect.signature(function).parameters
            if 'include_optional' in parameters:
                args['include_optional'] = self.include_optional
            if 'dry_run' in parameters:
                args['dry_run'] = dry_run
            else:
                require(not dry_run, 'this native command has no preview mode', code='invalid_arguments')
            if attr == 'change_state':
                args['operation'] = name
            _bind(function, self._root, **args)
            if name != 'initialize':
                if expected_revision is not None or dry_run:
                    # Public capture diagnoses pending publication. A native command
                    # must still reach its own exact-retry/sync admission rules.
                    captured = Snapshot._from_tracker(Tracker(self._root, include_optional=self.include_optional,
                        _allow_pending_completion=True, _allow_pending_lifecycle=True,
                        _allow_pending_removal=True, _allow_pending_planning=True, _allow_pending_transfer=True, _allow_pending_claim=True))
                    before = captured._tracker
                    require(expected_revision is None or expected_revision == captured.revision,
                            'API snapshot changed; capture again', code='conflict', details={'reason': 'stale_revision'})
                else:
                    # Without a review the command validates its own generation under
                    # its lock; reporting needs only the captured bytes (46.03).
                    from types import SimpleNamespace
                    from .snapshots import capture_project
                    generation = capture_project(self._root)
                    before = SimpleNamespace(root=generation.config.root, config=generation.config,
                                             _files=dict(generation.files))
            else:
                require(expected_revision is None, 'initialize has no existing snapshot revision', code='invalid_arguments')
            from .api_revision import CommandRevision, guard
            revision = (CommandRevision(self._root, tuple(before._files.items()), before.head, before.today, before.now)
                        if expected_revision is not None or dry_run else None)
            entered = True
            from .preview import detailed
            with guard(revision), detailed(detail):
                returned = function(self._root, **args)
            tracker, data = _outcome(name, original, returned, dry_run)
            if validator is not None:
                data = {**data, 'model_validation': validator.report}
            if dry_run:
                # A native preview is built from coherent inputs but can race our
                # earlier capture. Never attach an earlier revision to that diff.
                revision.validate(self._root)
                changed = any(row.get('changed') for row in data.get('files', [])) or bool(data.get('changed', False))
                return OperationResult(self.root, captured.revision, data, operation=name,
                                       changed=changed, publication='not-started')
            if tracker._files is None:
                # Native operations with a staged return omit the captured bytes;
                # use a coherent refreshed generation, never piecemeal disk reads.
                tracker = Tracker(self._root, include_optional=self.include_optional)
            tracker.include_optional = self.include_optional
            changed = before is None or tracker._files != before._files
            already = bool(data.get('already_applied', data.get('already_recorded', False)))
            if name == 'done_task' and not changed:
                already = True
            return OperationResult(self.root, _revision(tracker), data, operation=name,
                                   changed=changed, already_applied=already)
        except (TaskError, OSError, KeyboardInterrupt) as error:
            known = getattr(error, 'details', {}).get('publication')
            publication = ('not-started' if known == 'not-started' or not entered or dry_run
                           else _publication(before))
            raise _error(error, publication=publication) from error


__all__ = ['API_VERSION', 'Project', 'Snapshot', 'QueryResult', 'OperationResult', 'BulkPreview', 'BulkResult',
           'ChangeReport', 'ApiError']
