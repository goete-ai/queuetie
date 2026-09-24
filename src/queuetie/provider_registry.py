"""Deterministic selection from captured provider metadata, never code execution.

Trust assertions are inputs from a trusted host authorization layer, NOT grants.
This module does not read configuration, approve code, fingerprint artifacts,
refresh discovery, import provider objects, or start workers. Candidate location
identities are not code identities; execution still requires captured-artifact
approval and the worker's independent registration/interface checks.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
import hashlib
import json
import os
from pathlib import PurePath
import re
from typing import Iterable

from .model_overrides import PROVIDER
from .provider_api import PROVIDER_API_VERSION
from .provider_contract import (PluginIdentity, PLUGIN_VERSION_MAX_CHARS,
                                DESCRIPTION_SCHEMA_MAX_CHARS)
from .provider_discovery import (ProviderDiscovery, ProviderCandidate, DiscoveryRoot,
    DiscoveryIssue, FileProviderLocation, bundled_provider_directory)
from .provider_entry_points import (EntryPointCandidate, EntryPointRegistration,
    DistributionIdentity, MetadataReceipt, InstalledProviderRegistrations,
    InterpreterEnvironment, EntryPointIssue, ENTRY_POINT_GROUP)
from .provider_worker_protocol import WorkerTarget

_ID = re.compile(r'(?:bundled|file|entry_point):[0-9a-f]{64}\Z', re.ASCII)
_RECORD_TYPES = {ProviderDiscovery, ProviderCandidate, DiscoveryRoot, DiscoveryIssue,
    FileProviderLocation, EntryPointCandidate, EntryPointRegistration,
    DistributionIdentity, MetadataReceipt, InstalledProviderRegistrations,
    InterpreterEnvironment, EntryPointIssue}


def _provider(value: object) -> bool:
    return type(value) is str and PROVIDER.fullmatch(value) is not None


def _candidate_id(value: object) -> bool:
    return type(value) is str and _ID.fullmatch(value) is not None


def _encode(data: object) -> bytes:
    return json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(',', ':')).encode('ascii')


def _plain(value: object) -> object:
    """Check captured records before using their methods; never invoke duck types."""
    if value is None or type(value) in {str, bool, int}:
        return value
    if type(value) is tuple:
        return [_plain(item) for item in value]
    if type(value) in _RECORD_TYPES:
        return {f.name: _plain(getattr(value, f.name)) for f in fields(value)}
    raise RegistryInputError('invalid_capture', 'registry requires immutable discovery records')


def _path(value: object) -> bool:
    return (type(value) is str and bool(value) and '\0' not in value
            and not any(0xd800 <= ord(c) <= 0xdfff for c in value)
            and PurePath(value).is_absolute() and '..' not in PurePath(value).parts
            and str(PurePath(value)) == value)


class RegistryInputError(ValueError):
    """Invalid host inputs; fixed codes/messages never interpolate untrusted text."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class ProviderSelectionError(Exception):
    """A typed selection failure with a detached, JSON-ready inspection report."""

    def __init__(self, report: dict):
        super().__init__('provider selection failed')
        self.code = report['reason']
        self.provider_id = report['provider']
        self._report = _encode(report)

    def as_dict(self) -> dict:
        return json.loads(self._report)


@dataclass(frozen=True, slots=True)
class ProviderBinding:
    """One explicit choice, not trust. Configuration precedence is handled upstream."""

    provider_id: str
    candidate_id: str
    source: str = 'user'

    def __post_init__(self):
        if not _provider(self.provider_id) or not _candidate_id(self.candidate_id):
            raise RegistryInputError('invalid_binding', 'binding requires provider and candidate identities')
        if type(self.source) is not str or self.source not in {'user', 'project', 'invocation'}:
            raise RegistryInputError('invalid_binding', 'binding source must be user, project or invocation')

    def as_dict(self) -> dict:
        return dict(provider=self.provider_id, candidate_id=self.candidate_id, source=self.source)


@dataclass(frozen=True, slots=True)
class CandidateTrust:
    """Current host authorization assertion; not a persistent approval/token.

    The caller must obtain this from user-controlled authorization, never from
    project TOML or provider metadata. 15.05 owns fingerprinting/revocation and
    approved helpers/dependencies. Registry selection cannot stand in for them.
    """

    provider_id: str
    candidate_id: str
    scope: str

    def __post_init__(self):
        if not _provider(self.provider_id) or not _candidate_id(self.candidate_id):
            raise RegistryInputError('invalid_trust_assertion', 'trust assertion requires exact provider and candidate identities')
        if type(self.scope) is not str or self.scope not in {'pinned_artifact', 'user_directory', 'installed_environment'}:
            raise RegistryInputError('invalid_trust_assertion', 'invalid host authorization scope')
        if self.candidate_id.startswith('bundled:'):
            raise RegistryInputError('invalid_trust_assertion', 'bundled trust belongs only to the running installation')

    def as_dict(self) -> dict:
        return dict(provider=self.provider_id, candidate_id=self.candidate_id, scope=self.scope)


@dataclass(frozen=True, slots=True)
class RegistryCandidate:
    candidate_id: str
    provider_id: str
    source: str
    trusted: bool
    trust_scope: str | None
    disabled: bool
    observations: int
    identity_conflict: bool
    _metadata: bytes

    @property
    def eligible(self) -> bool:
        return self.trusted and not self.disabled and not self.identity_conflict

    def as_dict(self) -> dict:
        return dict(candidate=json.loads(self._metadata), trusted=self.trusted,
                    trust_scope=self.trust_scope, disabled=self.disabled,
                    eligible=self.eligible, observations=self.observations,
                    identity_conflict=self.identity_conflict)


@dataclass(frozen=True, slots=True)
class ProviderSelection:
    provider_id: str
    candidate: RegistryCandidate
    _report: bytes

    def as_dict(self) -> dict:
        return json.loads(self._report)

    def worker_target(self, *, source_sha256: str | None = None) -> WorkerTarget:
        """Construct a locator only. Caller still captures/approves execution inputs.

        Files require the caller's reviewed source digest; entry-point metadata
        is not a source hash. No file is opened and no code is approved here.
        """
        raw = self.candidate.as_dict()['candidate']
        if self.candidate.source == 'entry_point':
            if source_sha256 is not None:
                raise RegistryInputError('invalid_source_digest', 'entry-point metadata is not a file source digest')
            return WorkerTarget(self.provider_id, 'entry_point', raw['registration']['object_target'],
                                import_root=raw['distribution']['import_root'])
        return WorkerTarget(self.provider_id, 'file', raw['path'], sha256=source_sha256)

    def check_loaded_identity(self, identity: PluginIdentity) -> PluginIdentity:
        """Check already-reported data, not a plugin object or a parser call.

        Workers also validate the loaded provider_id against worker_target's
        registration BEFORE parsing. This host check never trusts a declaration
        as an alternative provider or retries another candidate after a failure.
        """
        valid = (type(identity) is PluginIdentity and type(identity.provider_id) is str
                 and identity.provider_id == self.provider_id
                 and type(identity.api_version) is int and identity.api_version == PROVIDER_API_VERSION)
        if valid:
            for value, limit in ((identity.plugin_version, PLUGIN_VERSION_MAX_CHARS),
                                 (identity.description_schema, DESCRIPTION_SCHEMA_MAX_CHARS)):
                if (type(value) is not str or not 1 <= len(value) <= limit
                        or not all(0x21 <= ord(c) <= 0x7e for c in value)):
                    valid = False
        if not valid:
            report = self.as_dict()
            report.update(status='error', reason='provider_identity_mismatch', selected=None)
            raise ProviderSelectionError(report)
        return PluginIdentity(identity.api_version, identity.provider_id,
                              identity.plugin_version, identity.description_schema)


@dataclass(frozen=True, slots=True)
class ProviderRegistry:
    candidates: tuple[RegistryCandidate, ...]
    bindings: tuple[ProviderBinding, ...]
    trust_assertions: tuple[CandidateTrust, ...]
    disabled_candidates: tuple[str, ...]
    _discovery: bytes

    def as_dict(self) -> dict:
        return dict(schema_version=1, discovery=json.loads(self._discovery),
                    candidates=[c.as_dict() for c in self.candidates],
                    bindings=[b.as_dict() for b in self.bindings],
                    trust_assertions=[t.as_dict() for t in self.trust_assertions],
                    disabled_candidates=list(self.disabled_candidates))

    def _complete_for(self, provider_id: str) -> bool:
        data = json.loads(self._discovery)
        # Missing OPTIONAL roots are observed absence, not unreadable/partial
        # contents. The mandatory bundled root may never disappear silently.
        # No unique-candidate assertion from an unknown/partial root. A known
        # invalid registration of a DIFFERENT provider need not block this one.
        return (all(root['status'] == 'ok' or (root['status'] == 'missing' and not root['required'])
                    for root in data['roots'])
                and not any(i['code'] == 'user_home_unavailable' for i in data['location_issues'])
                and not any(i['registration'] in (None, provider_id) for i in data['installed_issues']))

    def select(self, provider_id: str) -> ProviderSelection:
        if not _provider(provider_id):
            raise RegistryInputError('invalid_provider', 'expected a native provider identifier')
        matches = tuple(c for c in self.candidates if c.provider_id == provider_id)
        binding = next((b for b in self.bindings if b.provider_id == provider_id), None)
        bundled = tuple(c for c in matches if c.source == 'bundled')
        complete = self._complete_for(provider_id)
        report = dict(schema_version=1, provider=provider_id, status='error', reason=None,
                      binding=binding.as_dict() if binding else None, selected=None,
                      candidates=[c.as_dict() for c in matches],
                      discovery_complete=json.loads(self._discovery)['complete'],
                      automatic_selection_complete=complete,
                      explicit_external_replacement=False, replaces_bundled=[])

        def fail(code: str):
            report['reason'] = code
            raise ProviderSelectionError(report)

        # Conflicting observations of ONE location cannot acquire first/last
        # writer precedence, even via an explicit binding.
        if any(c.identity_conflict for c in matches):
            fail('duplicate_candidate_identity')
        if binding:
            bound = tuple(c for c in self.candidates if c.candidate_id == binding.candidate_id)
            if not bound:
                fail('binding_stale')
            candidate = bound[0]
            if candidate.provider_id != provider_id:
                fail('binding_provider_mismatch')
            if candidate.disabled:
                fail('binding_disabled')
            if not candidate.trusted:
                fail('binding_untrusted')
            reason = 'explicit_binding'
        else:
            # A disappeared approved candidate is not permission to fall back
            # to another previously competing registration.
            known = {c.candidate_id for c in matches}
            if any(t.provider_id == provider_id and t.candidate_id not in known for t in self.trust_assertions):
                fail('trusted_candidate_missing')
            if not complete:
                fail('discovery_incomplete')
            eligible = tuple(c for c in matches if c.eligible)
            if len(eligible) > 1:
                fail('provider_ambiguous')
            if not eligible:
                fail('provider_missing' if not matches else 'provider_disabled'
                     if all(c.disabled for c in matches) else 'provider_untrusted')
            candidate, = eligible
            # Disabled bundled implementations remain identities. A path/trust
            # change or disabling a bundle never authorizes automatic replacement.
            if candidate.source != 'bundled' and bundled:
                fail('external_binding_required')
            reason = 'only_eligible'
        report.update(status='selected', reason=reason, selected=candidate.as_dict(),
                      explicit_external_replacement=bool(binding and candidate.source != 'bundled' and bundled),
                      replaces_bundled=[c.candidate_id for c in bundled] if binding and candidate.source != 'bundled' else [])
        return ProviderSelection(provider_id, candidate, _encode(report))

    def inspect_provider(self, provider_id: str) -> dict:
        """Return success or failure as data without raising for selection outcomes."""
        try:
            return self.select(provider_id).as_dict()
        except ProviderSelectionError as error:
            return error.as_dict()


def _records(values: Iterable, kind: type, name: str) -> tuple:
    if isinstance(values, (str, bytes, dict)):
        raise RegistryInputError('invalid_' + name, 'expected an iterable of typed records')
    try:
        result = tuple(values)
    except TypeError as error:
        raise RegistryInputError('invalid_' + name, 'expected an iterable of typed records') from error
    if any(type(value) is not kind for value in result):
        raise RegistryInputError('invalid_' + name, 'expected exact typed records')
    return result


def _check_candidate(candidate, discovery: ProviderDiscovery, bundled: str) -> None:
    if (type(candidate) not in {ProviderCandidate, EntryPointCandidate}
            or not _candidate_id(candidate.candidate_id) or not _provider(candidate.provider_id)
            or type(candidate.disabled) is not bool or not _path(candidate.root) or not _path(candidate.path)):
        raise RegistryInputError('invalid_candidate', 'invalid captured candidate identity')
    if type(candidate) is ProviderCandidate:
        if (candidate.source not in {'bundled', 'file'}
                or candidate.trust != ('bundled' if candidate.source == 'bundled' else 'untrusted')
                or candidate.path != str(PurePath(candidate.root) / (candidate.provider_id + '.py'))
                or (candidate.source == 'bundled') != (candidate.root == bundled)
                or not any(r.path == candidate.root and r.source == candidate.source and r.status == 'ok'
                           for r in discovery.roots)):
            raise RegistryInputError('invalid_candidate', 'candidate is not from its declared captured root')
        identifier = candidate.source + ':' + hashlib.sha256(os.fsencode(candidate.path)).hexdigest()
    else:
        if (type(candidate.registration) is not EntryPointRegistration
                or type(candidate.distribution) is not DistributionIdentity
                or candidate.registration.group != ENTRY_POINT_GROUP
                or candidate.registration.name != candidate.provider_id
                or candidate.distribution.metadata_location != candidate.path
                or candidate.distribution.import_root != candidate.root
                or candidate.trust != 'untrusted' or candidate.source != 'entry_point'
                or discovery.installed is None
                or not any(c == candidate or (c.candidate_id == candidate.candidate_id
                    and c.as_dict() | {'disabled': candidate.disabled} == candidate.as_dict())
                           for c in discovery.installed.candidates)):
            raise RegistryInputError('invalid_candidate', 'entry point is not its captured registration')
        key = [candidate.path, candidate.registration.group, candidate.registration.name,
               candidate.registration.object_target, candidate.registration.extras]
        identifier = 'entry_point:' + hashlib.sha256(_encode(key)).hexdigest()
    if candidate.candidate_id != identifier:
        raise RegistryInputError('invalid_candidate_identity', 'candidate location identity is inconsistent')


def build_provider_registry(discovery: ProviderDiscovery, *,
                            bindings: Iterable[ProviderBinding] = (),
                            trust_assertions: Iterable[CandidateTrust] = (),
                            disabled_candidates: Iterable[str] = ()) -> ProviderRegistry:
    """Capture pure selection inputs, retaining duplicates and all origins.

    Bundled origin must match the running module's mandatory discovery root.
    External trust assertions come only from the host's authorization layer.
    Malformed inputs raise RegistryInputError; policy outcomes are delayed until
    select/inspect_provider so a bad binding for one provider cannot hide others.
    Nothing reads project/user configuration or accesses provider code here.
    """
    if type(discovery) is not ProviderDiscovery:
        raise RegistryInputError('invalid_capture', 'expected captured provider discovery')
    _plain(discovery)
    bundled = str(bundled_provider_directory())
    mandatory = [r for r in discovery.roots if r.source == 'bundled' or r.required]
    if (discovery.package_directory != str(PurePath(bundled).parent) or len(mandatory) != 1
            or mandatory[0].path != bundled or mandatory[0].source != 'bundled' or mandatory[0].required is not True):
        raise RegistryInputError('invalid_bundled_root', 'discovery must retain the running installation bundled root')
    if len({r.path for r in discovery.roots}) != len(discovery.roots):
        raise RegistryInputError('duplicate_discovery_root', 'capture contains conflicting root observations')
    chosen_bindings = _records(bindings, ProviderBinding, 'bindings')
    if len({b.provider_id for b in chosen_bindings}) != len(chosen_bindings):
        raise RegistryInputError('duplicate_binding', 'resolve binding precedence before building the registry')
    assertions = _records(trust_assertions, CandidateTrust, 'trust_assertions')
    trusted = {}
    for item in assertions:
        if item.candidate_id in trusted and trusted[item.candidate_id] != item:
            raise RegistryInputError('conflicting_trust_assertions', 'one candidate has inconsistent authorization inputs')
        trusted[item.candidate_id] = item
    if isinstance(disabled_candidates, (str, bytes, dict)):
        raise RegistryInputError('invalid_disabled_candidates', 'disabled candidates must be an iterable of identities')
    try:
        disabled = tuple(disabled_candidates)
    except TypeError as error:
        raise RegistryInputError('invalid_disabled_candidates', 'disabled candidates must be an iterable of identities') from error
    if any(not _candidate_id(c) for c in disabled):
        raise RegistryInputError('invalid_disabled_candidates', 'invalid disabled candidate identity')
    disabled = tuple(sorted(set(disabled)))
    grouped = {}
    for candidate in discovery.candidates:
        _check_candidate(candidate, discovery, bundled)
        assertion = trusted.get(candidate.candidate_id)
        if assertion and assertion.provider_id != candidate.provider_id:
            raise RegistryInputError('trust_provider_mismatch', 'authorization identity differs from its registration')
        grouped.setdefault(candidate.candidate_id, []).append(candidate)
    captured = []
    for identifier, observations in sorted(grouped.items()):
        versions = sorted({_encode(c.as_dict()) for c in observations})
        conflict = len(versions) != 1
        for version in versions:
            raw = json.loads(version)
            scope = 'bundled_installation' if raw['source'] == 'bundled' else (
                trusted[identifier].scope if identifier in trusted else None)
            captured.append(RegistryCandidate(identifier, raw['provider_id'], raw['source'], scope is not None,
                scope, raw['disabled'] or identifier in disabled, len(observations), conflict, version))
    data = discovery.as_dict()
    data['roots'].sort(key=lambda r: (r['source'] != 'bundled', r['path']))
    data['candidates'].sort(key=_encode)
    data['location_issues'].sort(key=_encode)
    data['installed_issues'].sort(key=_encode)
    return ProviderRegistry(tuple(sorted(captured, key=lambda c: (c.provider_id, c.candidate_id, c._metadata))),
        tuple(sorted(chosen_bindings, key=lambda b: b.provider_id)),
        tuple(sorted(trusted.values(), key=lambda t: (t.provider_id, t.candidate_id))),
        disabled, _encode(data))


__all__ = ['RegistryInputError', 'ProviderSelectionError', 'ProviderBinding', 'CandidateTrust',
           'RegistryCandidate', 'ProviderSelection', 'ProviderRegistry', 'build_provider_registry']
