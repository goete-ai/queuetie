"""Explicit lazy resolution of one native model request through approved workers.

No ordinary tracker path imports this module. Configuration and the user trust
store are explicit host inputs, never supplied by provider code. Nothing here
approves artifacts, chooses a fallback, runs a model, or persists descriptions.
Direct calls resolve afresh; an explicitly scoped invocation may reuse results.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
import hashlib
import json
from pathlib import Path
import platform
import sys
from typing import Literal

from . import __version__
from .catalogue import Task
from .configuration_schema import ProviderConfigurationError
from .provider_api import Diagnostic
from .provider_artifacts import CapturedArtifact, ArtifactError, capture_artifact
from .provider_configuration import ProviderConfiguration
from .provider_json import ResultBoundaryError, encode_json_object
from .provider_limits import CancellationToken
from .provider_registry import (CandidateTrust, ProviderSelectionError, ProviderRegistry)
from .provider_results import ModelResolution, _request
from .provider_trust import UserTrustStore, ProviderTrustError, TrustDecision
from .provider_worker import WorkerExecution

RESOLUTION_SCHEMA_VERSION = 1
# Independent of the worker's complete-reply limit: includes host provenance.
RESOLUTION_MAX_BYTES = 1024 * 1024
RESOLUTION_MAX_DEPTH = 36
ResolutionMode = Literal['resolve', 'inspect', 'skip']


def _encode(data: dict) -> bytes:
    return encode_json_object(data, max_bytes=RESOLUTION_MAX_BYTES,
                              max_depth=RESOLUTION_MAX_DEPTH)


def _fingerprint(data: dict) -> str:
    return hashlib.sha256(encode_json_object(data)).hexdigest()


def _failure(request: dict, reason: str, code: str, *, plugin=None) -> ModelResolution:
    # Fixed messages/codes: never stringify exceptions, paths or source contents.
    return ModelResolution(model_override=request, status='plugin_error', reason=reason,
        plugin=plugin, diagnostics=(Diagnostic(code, 'Provider resolution did not complete: ' + reason),))


def _selection_outcome(request: dict, report: dict) -> ModelResolution:
    code = report['reason']
    unavailable = {'provider_missing': 'provider_missing', 'provider_disabled': 'provider_disabled',
                   'binding_disabled': 'provider_disabled', 'provider_untrusted': 'provider_untrusted',
                   'binding_untrusted': 'provider_untrusted'}
    if code in unavailable:
        return ModelResolution(model_override=request, status='unvalidated', reason=unavailable[code],
            diagnostics=(Diagnostic(code, 'The requested provider is not available for validation.', 'warning'),))
    reason = ('provider_ambiguous' if code == 'provider_ambiguous' else
              'provider_discovery_failed' if code == 'discovery_incomplete' else 'provider_selection_failed')
    return _failure(request, reason, code)


def _authorization(decision: TrustDecision) -> dict:
    data = decision.as_dict()
    # A generation digest is evidence, not a reusable authorization handle.
    data['generation_fingerprint'] = _fingerprint(data)
    del data['token']
    return data


def _worker_report(worker: WorkerExecution) -> dict:
    return dict(phase=worker.phase, pid=worker.pid, returncode=worker.returncode,
        limits=None if worker.limits is None else worker.limits.to_dict(),
        cleanup=None if worker.cleanup is None else (asdict(worker.cleanup) | {'errors': list(worker.cleanup.errors)}),
        stdout=dict(retained_bytes=len(worker.stdout), truncated=worker.stdout_truncated,
                    complete=worker.stdout_complete),
        stderr=dict(retained_bytes=len(worker.stderr), truncated=worker.stderr_truncated,
                    complete=worker.stderr_complete))


@dataclass(frozen=True, slots=True, init=False)
class ProviderResolution:
    """Detached interpretation and host-only provenance, never a trust capability.

    stdout/stderr are bounded incidental bytes for explicit diagnostic consumers;
    they are neither emitted nor mixed into the JSON report. The worker's private
    result is not retained as an alternative success when freshness checks fail.
    """
    resolution: ModelResolution
    _provenance: bytes | None = field(repr=False)
    stdout: bytes = field(repr=False)
    stderr: bytes = field(repr=False)

    def __init__(self, resolution: ModelResolution, *, provenance: dict | None = None,
                 stdout: bytes = b'', stderr: bytes = b''):
        if type(resolution) is not ModelResolution or type(stdout) is not bytes or type(stderr) is not bytes:
            raise TypeError('expected a validated resolution and byte captures')
        encoded = None if provenance is None else _encode(provenance)
        object.__setattr__(self, 'resolution', resolution)
        object.__setattr__(self, '_provenance', encoded)
        object.__setattr__(self, 'stdout', stdout)
        object.__setattr__(self, 'stderr', stderr)
        _encode(self.to_dict())

    @property
    def provenance(self) -> dict | None:
        return None if self._provenance is None else json.loads(self._provenance)

    def to_dict(self) -> dict:
        data = self.resolution.to_dict()
        data['model_resolution']['provenance'] = self.provenance
        return data


class InvocationError(ValueError):
    """An unusable invocation snapshot or a bounded invocation capacity."""
    def __init__(self, reason: str, code: str):
        self.reason, self.code = reason, code
        super().__init__('provider invocation did not complete: ' + code)


def _finish(resolution: ModelResolution, provenance: dict, worker: WorkerExecution | None = None,
            *, captures: tuple[bytes, bytes] | None = None) -> ProviderResolution:
    try:
        return ProviderResolution(resolution, provenance=provenance,
            stdout=captures[0] if captures is not None else (b'' if worker is None else worker.stdout),
            stderr=captures[1] if captures is not None else (b'' if worker is None else worker.stderr))
    except ResultBoundaryError:
        # Never label an interpretation valid after dropping its provenance.
        failed = _failure(resolution.model_override, 'resolution_output_limit', 'resolution_output_limit',
                          plugin=resolution.plugin)
        return ProviderResolution(failed, provenance=dict(schema_version=1,
            failure=dict(stage='report', code='resolution_output_limit'),
            detail_omitted=True))


@dataclass(frozen=True, slots=True)
class ProviderResolver:
    """Reusable callable service; only resolve mode performs filesystem/provider work.

    Both configuration and trust-store context must address the same project, or
    both be standalone (None). The caller owns capturing configuration and may
    recapture after a typed stale-input failure; this service never retries or
    switches candidates. Authoring policy enforcement belongs to the caller.
    """
    configuration: ProviderConfiguration
    trust_store: UserTrustStore = field(repr=False)

    def __post_init__(self):
        if type(self.configuration) is not ProviderConfiguration or type(self.trust_store) is not UserTrustStore:
            raise TypeError('resolver requires captured configuration and a user-local trust store')
        root = self.configuration.file_locations.project_root
        trust_root = self.trust_store.project_root
        if root != (None if trust_root is None else str(trust_root)):
            raise ValueError('configuration and trust store must have the same captured project context')

    def prepare_provider(self, provider: str):
        """Select and authorize for explicit interface/conformance administration.

        No model request, parser call or approval is created. The returned handle
        rechecks the captured files and user authorization before/after execution.
        """
        from .model_overrides import PROVIDER
        if type(provider) is not str or PROVIDER.fullmatch(provider) is None:
            raise ValueError('expected a native provider identifier')
        cfg = self.configuration
        cfg.assert_current()
        discovery = cfg.discover()
        registry = cfg.registry(discovery)
        provenance = {'assessments': []}
        assertions, artifact = self._assess(registry, provider, provenance)
        selection = cfg.registry(discovery, trust_assertions=assertions).select(provider)
        if artifact is None or artifact.identity['candidate_id'] != selection.candidate.candidate_id:
            raise ArtifactError('selected_capture_mismatch')
        authorization = self.trust_store.authorize(artifact)
        cfg.assert_current()
        return selection, authorization, provenance['assessments']

    def invocation(self, *, limits=None):
        """Create a private, bounded invocation; no input capture or code execution.

        Use as a context manager, or close explicitly when the command completes.
        Its snapshot is never refreshed implicitly after an input change.
        """
        from .provider_invocation import ProviderInvocation
        return ProviderInvocation(self, limits=limits)

    def resolve_task(self, task: Task, *, mode: ResolutionMode = 'resolve',
                     cancellation: CancellationToken | None = None) -> ProviderResolution:
        """Resolve the pair on a captured task; no selection, edits or inheritance.

        The task is never passed to workers. A caller publishing task changes must
        still use its own revision/publication checks: this is not a writer lock.
        """
        if type(task) is not Task:
            raise TypeError('expected a captured catalogue Task')
        return self.resolve(task.metadata.get('model_override'), mode=mode, cancellation=cancellation)

    def resolve(self, model_override: dict | None, *, mode: ResolutionMode = 'resolve',
                cancellation: CancellationToken | None = None) -> ProviderResolution:
        return self._resolve(model_override, mode=mode, cancellation=cancellation)

    def _resolve(self, model_override: dict | None, *, mode: ResolutionMode = 'resolve',
                 cancellation: CancellationToken | None = None, _invocation=None) -> ProviderResolution:
        # Shared fresh/cached pipeline: invocation hooks never bypass selection,
        # capture, authorization, configuration receipts or the worker boundary.
        if type(mode) is not str or mode not in ('resolve', 'inspect', 'skip'):
            raise ValueError('resolution mode must be resolve, inspect or skip')
        if cancellation is not None and type(cancellation) is not CancellationToken:
            raise TypeError('cancellation must be a CancellationToken')
        pair = _request(model_override)
        if pair is None:
            return ProviderResolution(ModelResolution(model_override=None, status='not_applicable', reason='no_override'))
        request = dict(provider=pair[0], spec=pair[1])
        if mode != 'resolve':
            return ProviderResolution(ModelResolution(model_override=request, status='unchecked',
                reason='not_requested' if mode == 'inspect' else 'validation_skipped'))

        cfg = self.configuration
        provenance = dict(schema_version=RESOLUTION_SCHEMA_VERSION, source=None,
            selection=None, assessments=[], artifact=None, authorization=None, worker=None,
            execution_requested=False,
            configuration=dict(provider_settings_fingerprint=cfg.settings_fingerprint(pair[0]),
                effective_fingerprint=cfg.fingerprint, capture_fingerprint=cfg.capture_fingerprint,
                sources=[s.as_dict() for s in cfg.sources]),
            runtime=dict(executable=sys.executable, implementation=platform.python_implementation(),
                python_version=platform.python_version(), prefix=sys.prefix, base_prefix=sys.base_prefix,
                queuetie_version=__version__, package_directory=str(Path(__file__).resolve().parent),
                scope='running_python_stdlib_and_queuetie', runtime_content_verified=False),
            failure=None)
        worker = None
        authorized = None
        captures = None
        cache_seed = None
        cache_key = None
        cache_hit = False
        attempted_snapshot = False
        outcome = None
        stage = 'configuration'
        try:
            if _invocation is not None:
                _invocation._assert_active()
            cfg.assert_current()
            if cancellation is not None and cancellation.cancelled:
                outcome = _failure(request, 'worker_cancelled', 'worker_cancelled')
            elif len(pair[1].encode('utf-8')) > cfg.limits.spec_max_bytes:
                outcome = _failure(request, 'worker_input_limit', 'worker_spec_limit')
            else:
                stage = 'discovery'
                attempted_snapshot = True
                discovery = cfg.discover()
                if _invocation is not None:
                    _invocation._observe(discovery)
                base = cfg.registry(discovery)
                initial = base.inspect_provider(pair[0])
                provenance['selection'] = initial
                # Fail closed on metadata-only defects before reading any source.
                terminal = {'duplicate_candidate_identity', 'binding_stale', 'binding_provider_mismatch',
                            'binding_disabled', 'provider_disabled', 'discovery_incomplete'}
                if initial['reason'] in terminal:
                    outcome = _selection_outcome(request, initial)
                else:
                    stage = 'authorization'
                    assertions, captured = self._assess(base, pair[0], provenance)
                    registry = cfg.registry(discovery, trust_assertions=assertions)
                    stage = 'selection'
                    try:
                        selection = registry.select(pair[0])
                    except ProviderSelectionError as error:
                        provenance['selection'] = error.as_dict()
                        outcome = _selection_outcome(request, error.as_dict())
                    else:
                        provenance['selection'] = selection.as_dict()
                        provenance['source'] = selection.candidate.source
                        # Only one captured trusted choice is retained. Multiple
                        # choices cause ambiguity above, never fallback execution.
                        if captured is None or captured.identity['candidate_id'] != selection.candidate.candidate_id:
                            raise ArtifactError('selected_capture_mismatch')
                        provenance['artifact'] = captured.as_dict()
                        stage = 'authorization'
                        authorized = self.trust_store.authorize(captured)
                        provenance['authorization'] = _authorization(authorized.decision)
                        stage = 'configuration'
                        cfg.assert_current()
                        stage = 'execution'
                        if _invocation is not None:
                            cache_seed = _invocation._prepare(authorized, request, provenance)
                            cached = _invocation._lookup(cache_seed)
                            if cached is not None:
                                cache_key, previous = cached
                                # A memoized interpretation is not an authorization.
                                authorized.recheck()
                                cache_hit = True
                                outcome, provenance = previous.resolution, previous.provenance
                                captures = previous.stdout, previous.stderr
                                provenance['execution_requested'] = False
                        if not cache_hit:
                            provenance['execution_requested'] = True
                            worker = authorized.execute(model_override=request, **cfg.worker_options(pair[0]),
                                                        cancellation=cancellation)
                            provenance['worker'] = _worker_report(worker)
                            outcome = worker.resolution
                        if outcome.plugin is not None:
                            selection.check_loaded_identity(outcome.plugin)
                        if cache_hit:
                            authorized.recheck()
                        if cancellation is not None and cancellation.cancelled:
                            outcome = _failure(request, 'worker_cancelled', 'worker_cancelled')
        except InvocationError as error:
            provenance['failure'] = dict(stage='invocation', code=error.code)
            outcome = _failure(request, error.reason, error.code)
        except ProviderConfigurationError as error:
            provenance['failure'] = dict(stage='configuration', code=error.reason, source=error.source)
            outcome = _failure(request, 'configuration_changed', 'configuration_changed')
        except ProviderSelectionError as error:
            provenance['selection'] = error.as_dict()
            provenance['failure'] = dict(stage=stage, code=error.code)
            outcome = _failure(request, 'provider_selection_failed', error.code)
        except ArtifactError as error:
            provenance['failure'] = dict(stage='artifact', code=error.code)
            outcome = _failure(request, 'provider_artifact_error', error.code)
        except ProviderTrustError as error:
            provenance['failure'] = dict(stage='authorization', code=error.code)
            outcome = _failure(request, 'provider_trust_error', error.code)
        except OSError:
            provenance['failure'] = dict(stage=stage, code='resolution_io_error')
            outcome = _failure(request, 'provider_execution_error', 'resolution_io_error')
        # Required even on unavailable/invalid/failed resolution. Stale policy may
        # not be reported as if it were checked against the current generation.
        if _invocation is None or not _invocation._invalidated:
            try:
                cfg.assert_current()
            except ProviderConfigurationError as error:
                provenance['failure'] = dict(stage='configuration', code=error.reason, source=error.source)
                outcome = _failure(request, 'configuration_changed', 'configuration_changed',
                                   plugin=None if worker is None else worker.resolution.plugin)
        if _invocation is not None and attempted_snapshot and _invocation._observed and not _invocation._invalidated:
            try:
                _invocation._observe(cfg.discover())
                cfg.assert_current()
                if authorized is not None and outcome is not None and outcome.status in ('valid', 'invalid'):
                    authorized.recheck()
            except ProviderConfigurationError as error:
                provenance['failure'] = dict(stage='configuration', code=error.reason, source=error.source)
                outcome = _failure(request, 'configuration_changed', 'configuration_changed')
            except InvocationError as error:
                provenance['failure'] = dict(stage='invocation', code=error.code)
                outcome = _failure(request, error.reason, error.code)
            except ProviderTrustError as error:
                provenance['failure'] = dict(stage='authorization', code=error.code)
                outcome = _failure(request, 'provider_trust_error', error.code)
            except OSError:
                provenance['failure'] = dict(stage='discovery', code='resolution_io_error')
                outcome = _failure(request, 'provider_execution_error', 'resolution_io_error')
        if (outcome is not None and outcome.status in ('valid', 'invalid')
                and cancellation is not None and cancellation.cancelled):
            outcome = _failure(request, 'worker_cancelled', 'worker_cancelled')
        if outcome is None:
            raise RuntimeError('resolver did not produce an outcome')
        result = _finish(outcome, provenance, worker, captures=captures)
        if _invocation is not None:
            return _invocation._finish(result, cache_seed, cache_key, cache_hit)
        return result

    def _assess(self, registry: ProviderRegistry, provider: str, provenance: dict) -> tuple[tuple, CapturedArtifact | None]:
        """Review only the requested, enabled candidates without executing their code.

        Capturing source is a non-executing review. A binding avoids even capturing
        unselected candidates. Without a binding, failure to assess a competing
        candidate is not evidence that a different implementation is unique.
        """
        root = self.configuration.file_locations.project_root
        binding = next((b for b in registry.bindings if b.provider_id == provider), None)
        matches = [c for c in registry.candidates if c.provider_id == provider and not c.disabled
                   and (binding is None or c.candidate_id == binding.candidate_id)]
        assertions = []
        captured = None
        state = (self.trust_store.snapshot() if binding is None or
                 any(c.source != 'bundled' for c in matches) else {'approvals': {}, 'directories': {}})
        pins = {pin['artifact']['identity']['candidate_id']: pin for pin in state['approvals'].values()
                if pin['artifact']['identity']['provider'] == provider
                and pin['artifact']['identity']['project_root'] == root}
        if binding is None:
            # Preserve known absent approval identities so the registry cannot
            # silently switch implementations when a pinned source disappears.
            known = {c.candidate_id for c in registry.candidates}
            for pin in state['approvals'].values():
                identity = pin['artifact']['identity']
                if (not pin['revoked'] and identity['provider'] == provider and identity['project_root'] == root
                        and identity['candidate_id'] not in known
                        and identity['candidate_id'] not in self.configuration.disabled_candidates):
                    assertions.append(CandidateTrust(provider, identity['candidate_id'], 'pinned_artifact'))
        for candidate in matches:
            pin = pins.get(candidate.candidate_id)
            location = candidate.as_dict()['candidate']['root']
            directory = state['directories'].get(location) if candidate.source == 'file' else None
            potential = (candidate.source == 'bundled' or
                         (pin is not None and not pin['revoked']) or
                         (pin is None and directory is not None and not directory['revoked']))
            if not potential:
                # Unapproved code need not be read. A malformed/unreadable
                # untrusted lookalike cannot hide a trusted implementation.
                provenance['assessments'].append(dict(candidate_id=candidate.candidate_id,
                    artifact_fingerprint=None, trusted=False, scope=None,
                    reason='approval_revoked' if pin is not None and pin['revoked'] else 'provider_untrusted'))
                continue
            artifact = capture_artifact(candidate, project_root=root)
            decision = self.trust_store.inspect(artifact)
            provenance['assessments'].append(dict(candidate_id=candidate.candidate_id,
                artifact_fingerprint=artifact.fingerprint, trusted=decision.trusted,
                reason=decision.reason, scope=decision.scope))
            if decision.trusted:
                assertion = decision.registry_assertion()
                if assertion is not None:
                    assertions.append(assertion)
                if captured is None:
                    captured = artifact
            elif decision.reason == 'artifact_changed':
                raise ArtifactError('artifact_changed')
        return tuple(assertions), captured


__all__ = ['ProviderResolver', 'ProviderResolution', 'ResolutionMode',
           'RESOLUTION_SCHEMA_VERSION', 'RESOLUTION_MAX_BYTES']
