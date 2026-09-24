"""Reviewable artifacts -> current user authority -> isolated captured execution.

No registry fallback, candidate discovery or implicit grant occurs here. This is
an explicit integration service for trusted host code; ordinary tracker commands
never call it. Revocation affects authorization snapshots not yet taken, not an
already running worker. The original project/provider roots are never imports in
captured mode. Arbitrary trusted Python can still bypass that import policy, so
this is neither a sandbox nor an executable dependency-closure proof.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tempfile

from ._provider_fs import ProviderTrustError
from .provider_artifacts import ProviderArtifact, _LOADER, _hash
from .provider_registry import ProviderSelection
from .provider_results import ModelResolution, _request
from .provider_trust import ProviderTrustStore, TrustDecision
from .provider_worker import WorkerExecution, WorkerTarget, execute_provider


@dataclass(frozen=True, slots=True)
class AuthorizedExecution:
    authorization: TrustDecision
    worker: WorkerExecution


def execute_authorized_provider(selection: ProviderSelection, artifact: ProviderArtifact, *,
                                trust_store: ProviderTrustStore, model_override: dict, config: dict,
                                expected_plugin=None, user_limits=None, project_limits=None,
                                cancellation=None) -> AuthorizedExecution:
    """Recheck authority, then execute ONLY the captured bytes and dependencies.

    A caller may have selected using an earlier CandidateTrust. That assertion
    never replaces this final refresh. Immutable bytes are staged in a private
    temporary tree, then removed on success, failure, cancellation or exception.
    Staging does not include anything merely because it is now beside the source.
    """
    if (type(selection) is not ProviderSelection or type(artifact) is not ProviderArtifact
            or type(trust_store) is not ProviderTrustStore
            or selection.candidate.candidate_id != artifact.candidate.candidate_id
            or selection.candidate._metadata != artifact.candidate._metadata
            or selection.candidate.disabled or selection.candidate.identity_conflict
            or selection.provider_id != artifact.candidate.provider_id):
        raise ProviderTrustError('selection_artifact_mismatch')
    # Native model input checking remains the ordinary worker/result contract.
    request = _request(model_override)
    if request is None or request[0] != artifact.candidate.provider_id:
        raise ProviderTrustError('request_artifact_mismatch')
    model_override = {'provider': request[0], 'spec': request[1]}
    artifact.verify_integrity()
    with tempfile.TemporaryDirectory(prefix='queuetie-approved-artifact-') as temporary:
        root = Path(temporary).resolve()
        for item in artifact.files:
            destination = root/item.path
            destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with destination.open('xb') as stream:
                stream.write(item.content)
            destination.chmod(0o600)
        if artifact.object_target is None:
            # Preserve the captured file's basename and __file__ for resource use.
            # The small loader is queuetie-owned glue, never supplied by a plugin.
            entry = root/artifact.entry_file
            loader = ("from queuetie.provider_worker_process import _load_file\n"
                      "from queuetie.provider_worker_protocol import WorkerTarget\n"
                      f"plugin = _load_file(WorkerTarget({artifact.candidate.provider_id!r}, 'file', "
                      f"{str(entry)!r}, {_hash(artifact.file_bytes(artifact.entry_file))!r})).plugin\n")
            (root/_LOADER).write_text(loader, encoding='utf-8')
            (root/_LOADER).chmod(0o600)
            target = _LOADER[:-3] + ':plugin'
        else:
            target = artifact.object_target
        # Final authorization is the launch linearization point. It reads current
        # state even when the selected registry was built before a revocation.
        decision = trust_store.authorize(artifact)
        if not decision.authorized:
            return AuthorizedExecution(decision, WorkerExecution(ModelResolution(
                model_override=model_override, status='unvalidated', reason='provider_untrusted')))
        execution = execute_provider(WorkerTarget(artifact.candidate.provider_id, 'entry_point', target,
                import_root=str(root)), model_override=model_override, config=config, approved=True,
            expected_plugin=expected_plugin, user_limits=user_limits, project_limits=project_limits,
            cancellation=cancellation, captured_dependencies=True)
        return AuthorizedExecution(decision, execution)


__all__ = ['AuthorizedExecution', 'execute_authorized_provider']
