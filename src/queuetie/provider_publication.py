"""Transient, host-owned receipts for model publication (16.07).

Resolution runs unlocked. Publication checks only captured configuration,
metadata, declared artifact/dependency bytes and independent user authorization.
No provider invocation/worker, user callback, approval or persistent cache is used
by the check. A change fails once with conflict; retry is a new command.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import TYPE_CHECKING

from .configuration_schema import ProviderConfigurationError
from .errors import TaskError, require
from .model_publication import ModelProposal
from .provider_configuration import ProviderConfiguration

if TYPE_CHECKING:
    from .provider_trust import UserTrustStore


@dataclass(frozen=True, slots=True)
class ProviderPublicationReceipt:
    """Internal immutable observations, not an exported authorization capability.

    Configuration and trust contexts are captured host objects. Result/provenance
    data are immutable JSON bytes, not plugin objects or callbacks. A user-default
    skip has only a configuration receipt; explicit/project skip needs none.
    """
    proposal: ModelProposal
    configuration: ProviderConfiguration = field(repr=False)
    trust_store: UserTrustStore | None = field(repr=False)
    _report: bytes = field(repr=False)

    @classmethod
    def capture(cls, proposal, configuration, store, report):
        require(type(proposal) is ModelProposal and type(configuration) is ProviderConfiguration,
                'invalid model publication inputs', code='invalid_data')
        require(report['accepted'] is True, 'rejected validation cannot authorize publication', code='invalid_data')
        return cls(proposal, configuration, store,
                   json.dumps(report, ensure_ascii=True, allow_nan=False, separators=(',', ':')).encode('ascii'))


def _conflict(receipt, stage):
    return TaskError('model validation inputs changed before publication; review and retry', code='conflict',
        details={'reason': 'model_validation_stale', 'input': stage, 'publication': 'not-started',
                 'model_validation': json.loads(receipt._report)})


def _assert_location_bindings(receipt):
    """Check aliases without redirecting discovery to their new destinations.

    Discovery deliberately pins canonical parents for the whole command. The
    publication handoff must additionally reject a changed requested-to-canonical
    binding. Re-resolve only the captured paths, never ambient HOME/XDG/config.
    The final directory component remains un-followed, as in initial discovery.
    """
    from .provider_discovery import _capture_location
    locations = receipt.configuration.file_locations
    for captured in locations.roots:
        current = _capture_location(Path(captured.requested_path), captured.scope)
        if captured.resolution_error == 'project_escape':
            # The capture intentionally erased an escaped relative destination;
            # it remains an unusable root while it is still outside the project.
            if (current.resolution_error is None and locations.project_root is not None
                    and not Path(current.path).is_relative_to(locations.project_root)):
                continue
        if current != captured:
            raise _conflict(receipt, 'discovery_binding')


def assert_publication_current(receipt: ProviderPublicationReceipt) -> None:
    """One bounded host-only compare, immediately before publication or preview.

    Reuse the invocation's exact observation fingerprint, including negative
    selection results. Valid providers additionally recapture their declared
    dependency closure and compare the exact selection and authorization. Read
    metadata/trust/configuration again after artifact checking, never mix epochs.
    No attempt to reinterpret changed inputs is made under the writer lock.
    """
    require(type(receipt) is ProviderPublicationReceipt, 'invalid provider publication receipt', code='invalid_data')
    cfg = receipt.configuration
    stage = 'configuration'
    try:
        cfg.assert_current()
    except (ProviderConfigurationError, OSError) as error:
        raise _conflict(receipt, stage) from error
    report = json.loads(receipt._report)
    if report['policy'] == 'skip':
        return

    from .provider_artifacts import ArtifactError
    from .provider_invocation import _observation_fingerprint
    from .provider_resolution import ProviderResolver, InvocationError, _authorization
    from .provider_registry import ProviderSelectionError
    from .provider_trust import UserTrustStore, ProviderTrustError

    require(type(receipt.trust_store) is UserTrustStore, 'invalid publication trust context', code='invalid_data')
    resolver = ProviderResolver(cfg, receipt.trust_store)
    observations = {}
    fingerprints = set()
    for row in report['results']:
        value = row['model_resolution']
        provenance = value['provenance']
        fingerprints.add(provenance['invocation']['snapshot_fingerprint'])
        if value['status'] == 'valid':
            provider = row['model_override']['provider']
            observation = (provenance['selection'], provenance['artifact']['fingerprint'],
                           provenance['authorization'])
            require(provider not in observations or observations[provider] == observation,
                    'inconsistent model publication observations', code='invalid_data')
            observations[provider] = observation
    require(len(fingerprints) == 1 and None not in fingerprints,
            'missing model publication observation', code='invalid_data')
    expected, = fingerprints
    try:
        stage = 'discovery_binding'
        _assert_location_bindings(receipt)
        stage = 'discovery_or_trust'
        discovery = cfg.discover()
        if _observation_fingerprint(resolver, discovery) != expected:
            raise _conflict(receipt, stage)
        registry = cfg.registry(discovery)
        for provider, (selection, fingerprint, authorization) in observations.items():
            stage = 'artifact_or_authorization'
            assertions, artifact = resolver._assess(registry, provider, {'assessments': []})
            stage = 'selection'
            current = cfg.registry(discovery, trust_assertions=assertions).select(provider)
            if current.as_dict() != selection:
                raise _conflict(receipt, stage)
            stage = 'artifact'
            if artifact is None or artifact.fingerprint != fingerprint:
                raise _conflict(receipt, stage)
            stage = 'authorization'
            approved = receipt.trust_store.authorize(artifact)
            if _authorization(approved.decision) != authorization:
                raise _conflict(receipt, stage)
        stage = 'discovery_or_trust'
        if _observation_fingerprint(resolver, cfg.discover()) != expected:
            raise _conflict(receipt, stage)
        stage = 'discovery_binding'
        _assert_location_bindings(receipt)
        stage = 'configuration'
        cfg.assert_current()
    except (ProviderConfigurationError, ProviderSelectionError, ProviderTrustError,
            ArtifactError, InvocationError, OSError) as error:
        # Do not echo incidental exception text, paths, configuration or code.
        # KeyboardInterrupt/SystemExit propagate to the ordinary host boundary.
        raise _conflict(receipt, stage) from error
