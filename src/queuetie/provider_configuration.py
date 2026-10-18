"""Captured provider configuration and policy, separate from trust and execution.

Only explicit calls capture the user file or search paths. Ordinary Config.load
validates the project's native [providers] data through configuration_schema only.
No operation here imports provider code, approves artifacts, or starts workers.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import hashlib
import json
import os
from pathlib import Path
import stat
import tomllib
from typing import Mapping

from ._provider_fs import resolve_host_aliases
from .provider_json import ResultBoundaryError, encode_json_object
from .provider_limits import WorkerLimits, resolve_worker_limits
from .configuration_schema import (CONFIG_MAX_BYTES, EXECUTION_FIELDS, ProviderSettings,
    ProviderConfigurationError, parse_provider_settings)
from .model_overrides import PROVIDER


def _error(reason: str, source: str = 'project', *, conflict: bool = False):
    raise ProviderConfigurationError(reason, source=source, conflict=conflict)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _absolute(value: object, source: str) -> Path:
    try:
        path = os.fspath(value)
    except TypeError:
        _error('invalid_configuration_path', source)
    if (type(path) is not str or not path or '\0' in path or '..' in Path(path).parts
            or not Path(path).is_absolute()):
        _error('invalid_configuration_path', source)
    try:
        path.encode('utf-8')
    except UnicodeError:
        _error('invalid_configuration_path', source)
    return Path(path)


def _identity(s: os.stat_result, *, file: bool = False) -> tuple:
    base = (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid)
    return base + (s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink) if file else base


def _user_directory(s: os.stat_result) -> bool:
    # Same-user hostile mutation is not sandboxed. Root-owned sticky temporary
    # ancestors are allowed for ordinary private temp/test installations.
    return (s.st_uid in {0, os.geteuid()} and
            (not s.st_mode & 0o022 or s.st_uid == 0 and bool(s.st_mode & stat.S_ISVTX)))


@dataclass(frozen=True, slots=True)
class ConfigurationSource:
    path: str
    source: str
    _raw: bytes | None = field(repr=False)
    _signature: tuple = field(repr=False)

    def as_dict(self) -> dict:
        return {'source': self.source, 'path': self.path, 'present': self._raw is not None,
                'sha256': None if self._raw is None else _sha(self._raw)}

    def assert_current(self) -> None:
        try:
            current = _read_configuration(Path(self.path), self.source)
        except ProviderConfigurationError as error:
            raise ProviderConfigurationError('configuration_changed', source=self.source,
                                             conflict=True) from error
        if current != self:
            _error('configuration_changed', self.source, conflict=True)


def _read_configuration(path: Path, source: str) -> ConfigurationSource:
    """Bounded no-follow read, including directory components and generation checks.

    Missing files/directories are captured absences; malformed/unreadable inputs
    are never treated as absent. Retain data privately, never in error messages.
    User sources additionally require non-writable ancestry and a user-owned,
    single-link regular file. Reads neither create nor chmod anything. Host
    aliases such as macOS /var are walked through their canonical targets; the
    receipt keeps the requested spelling. Other ancestor links are refused.
    """
    requested = _absolute(path, source)
    path = resolve_host_aliases(requested)
    fds: list[int] = []
    dirs: list[tuple[int, str, tuple]] = []
    signature: list[tuple] = []
    raw = None
    try:
        parent = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        fds.append(parent)
        s = os.fstat(parent)
        signature.append(_identity(s))
        if source == 'user' and not _user_directory(s):
            _error('unsafe_user_configuration', source)
        absent = False
        for part in path.parts[1:-1]:
            try:
                fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                             dir_fd=parent)
            except FileNotFoundError:
                signature.append(('absent_directory', part))
                absent = True
                break
            fds.append(fd)
            s = os.fstat(fd)
            if source == 'user' and not _user_directory(s):
                _error('unsafe_user_configuration', source)
            ident = _identity(s)
            dirs.append((parent, part, ident))
            signature.append(ident)
            parent = fd
        if not absent:
            try:
                fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            except FileNotFoundError:
                signature.append(('absent_file', path.name))
            else:
                fds.append(fd)
                s = os.fstat(fd)
                if not stat.S_ISREG(s.st_mode):
                    _error('regular_configuration_required', source)
                if source == 'user' and (s.st_uid != os.geteuid() or s.st_nlink != 1 or s.st_mode & 0o022):
                    _error('unsafe_user_configuration', source)
                before = _identity(s, file=True)
                if s.st_size > CONFIG_MAX_BYTES:
                    _error('configuration_too_large', source)
                chunks, size = [], 0
                while size <= CONFIG_MAX_BYTES:
                    chunk = os.read(fd, min(65536, CONFIG_MAX_BYTES + 1 - size))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    size += len(chunk)
                if size > CONFIG_MAX_BYTES:
                    _error('configuration_too_large', source)
                raw = b''.join(chunks)
                if (_identity(os.fstat(fd), file=True) != before or
                    _identity(os.stat(path.name, dir_fd=parent, follow_symlinks=False), file=True) != before):
                    _error('configuration_changed', source, conflict=True)
                signature.append(before)
        # Detect replaced ancestors without following their replacement links.
        for parent_fd, name, before in dirs:
            if _identity(os.stat(name, dir_fd=parent_fd, follow_symlinks=False)) != before:
                _error('configuration_changed', source, conflict=True)
        return ConfigurationSource(str(requested), source, raw, tuple(signature))
    except ProviderConfigurationError:
        raise
    except OSError as error:
        raise ProviderConfigurationError('configuration_unreadable_or_unsafe', source=source) from error
    finally:
        for fd in reversed(fds):
            os.close(fd)


def _layer(value: ProviderSettings | dict | None, source: str) -> ProviderSettings:
    if type(value) is ProviderSettings:
        if value.source != source:
            _error('configuration_source_mismatch', source)
        value = value.as_dict()
    return parse_provider_settings({} if value is None else value, source=source)


@dataclass(frozen=True, slots=True)
class ProviderConfiguration:
    """One immutable effective policy and its captured input receipts.

    Equality/fingerprints distinguish operational values from input generations.
    Consumers must assert_current around slow work; these observations are not a
    multi-file transaction or a proof of authority. Revocation is a separate check.
    """
    _effective: bytes = field(repr=False)
    file_locations: object
    sources: tuple[ConfigurationSource, ...] = ()
    _layers: bytes = field(default=b'{}', repr=False)

    @property
    def fingerprint(self) -> str:
        return _sha(self._effective)

    @property
    def capture_fingerprint(self) -> str:
        return _sha(encode_json_object({'effective': self.fingerprint,
            'layers': json.loads(self._layers), 'sources': [s.as_dict() | {'generation': [list(row) for row in s._signature]} for s in self.sources]},
            max_depth=32))

    @property
    def authoring_policy(self) -> str:
        return json.loads(self._effective)['authoring_policy']

    @property
    def limits(self) -> WorkerLimits:
        return WorkerLimits(**json.loads(self._effective)['limits'])

    @property
    def user_ceilings(self) -> WorkerLimits:
        return WorkerLimits(**json.loads(self._effective)['user_ceilings'])

    @property
    def bindings(self) -> tuple:
        from .provider_registry import ProviderBinding
        return tuple(ProviderBinding(provider, record['candidate_id'], record['source'])
                     for provider, record in sorted(json.loads(self._effective)['bindings'].items()))

    @property
    def disabled_candidates(self) -> tuple[str, ...]:
        return tuple(json.loads(self._effective)['disabled_candidates'])

    def for_provider(self, provider_id: str) -> dict:
        """Only this provider's explicit settings, detached from every other input."""
        if type(provider_id) is not str or PROVIDER.fullmatch(provider_id) is None:
            _error('invalid_provider_id', 'invocation')
        return json.loads(self._effective)['settings'].get(provider_id, {})

    def settings_fingerprint(self, provider_id: str) -> str:
        return _sha(encode_json_object({'schema_version': 1, 'provider': provider_id,
                                        'settings': self.for_provider(provider_id)}))

    def worker_options(self, provider_id: str) -> dict:
        """For an independently authorized handle.execute; never includes approval."""
        return {'config': self.for_provider(provider_id), 'user_limits': self.limits}

    def as_dict(self) -> dict:
        return json.loads(self._effective) | {'fingerprint': self.fingerprint,
            'capture_fingerprint': self.capture_fingerprint,
            'sources': [s.as_dict() for s in self.sources]}

    def assert_current(self) -> None:
        for source in self.sources:
            source.assert_current()

    def discover(self):
        """Explicit metadata discovery only, always retaining the bundled root."""
        from .provider_discovery import discover_providers
        from .provider_entry_points import capture_entry_points
        enabled = json.loads(self._effective)['discovery']['include_entry_points']
        return discover_providers(file_locations=self.file_locations,
                                   entry_points=capture_entry_points() if enabled else None)

    def registry(self, discovery, *, trust_assertions=()):
        """Compose captured inputs with independent host trust observations."""
        from .provider_registry import build_provider_registry
        return build_provider_registry(discovery, bindings=self.bindings,
            disabled_candidates=self.disabled_candidates, trust_assertions=trust_assertions)


def resolve_provider_configuration(*, user: ProviderSettings | dict | None = None,
        project: ProviderSettings | dict | None = None,
        invocation: ProviderSettings | dict | None = None,
        project_root: Path | str | None = None,
        environment: Mapping[str, str] | None = None) -> ProviderConfiguration:
    """Precedence: built-in < user < project < explicit invocation, with safeguards.

    Option keys merge within each provider; nested option values replace whole.
    Discovery roots accumulate; disabling accumulates and cannot be cancelled by
    a lower-trust layer. Project and invocation execution requests must each fit
    the user's ceilings, even when a later layer would mask an invalid request.
    Cleanup is user-only. No layer can contain approval, trust-store or bundled-root
    controls. Invocation data is caller-owned (future CLI flags), not project code.
    """
    from .provider_discovery import capture_file_locations
    layers = [_layer(user, 'user'), _layer(project, 'project'), _layer(invocation, 'invocation')]
    values = [layer.as_dict() for layer in layers]
    root = _absolute(project_root, 'project') if project_root is not None else None
    if root is None and values[1].get('discovery', {}).get('directories'):
        _error('project_root_required')
    user_limits = WorkerLimits(**values[0].get('limits', {}))
    for source, data in zip(('project', 'invocation'), values[1:]):
        try:
            resolve_worker_limits(user=user_limits, project=data.get('limits', {}))
        except ValueError as error:
            raise ProviderConfigurationError('execution_ceiling_exceeded', source=source) from error
    requests = values[1].get('limits', {}) | values[2].get('limits', {})
    effective_limits = resolve_worker_limits(user=user_limits, project=requests)
    effective = {'schema_version': 1, 'authoring_policy': 'auto',
        'discovery': {'include_user': True, 'include_entry_points': True},
        'settings': {}, 'bindings': {}, 'disabled_candidates': [],
        'limits': effective_limits.to_dict(), 'user_ceilings': user_limits.to_dict(),
        'origins': {'authoring_policy': 'built_in',
                    'discovery.include_user': 'built_in',
                    'discovery.include_entry_points': 'built_in',
                    'directories': [], 'disabled_candidates': {},
                    'limits': {k: 'built_in' for k in user_limits.to_dict()}}}
    extra, project_dirs, disabled = [], [], set()
    for layer, data in zip(layers, values):
        source = layer.source
        if 'authoring_policy' in data:
            effective['authoring_policy'] = data['authoring_policy']
            effective['origins']['authoring_policy'] = source
        for key, value in data.get('discovery', {}).items():
            if key == 'directories':
                (project_dirs if source == 'project' else extra).extend(value)
                effective['origins']['directories'].extend(
                    {'source': source, 'path': path} for path in value)
            else:
                effective['discovery'][key] = value
                effective['origins']['discovery.' + key] = source
        for provider, settings in data.get('settings', {}).items():
            effective['settings'].setdefault(provider, {}).update(settings)
            for key in settings:
                effective['origins'].setdefault('settings', {}).setdefault(provider, {})[key] = source
        for provider, candidate in data.get('bindings', {}).items():
            effective['bindings'][provider] = {'candidate_id': candidate, 'source': source}
        disabled.update(data.get('disabled_candidates', []))
        for candidate in data.get('disabled_candidates', []):
            effective['origins']['disabled_candidates'].setdefault(candidate, []).append(source)
        for name in data.get('limits', {}):
            effective['origins']['limits'][name] = source
    effective['disabled_candidates'] = sorted(disabled)
    # Individual layers can fit while a merged provider object exceeds the limit.
    parse_provider_settings({'settings': effective['settings']}, source='invocation')
    try:
        locations = capture_file_locations(project_root=root, project_roots=project_dirs,
            additional_roots=extra, environ=environment,
            include_user=effective['discovery']['include_user'])
    except (ValueError, OSError) as error:
        raise ProviderConfigurationError('invalid_discovery_locations') from error
    effective['discovery']['file_locations'] = locations.as_dict()
    # Tuples in reports are converted explicitly before the strict JSON boundary.
    try:
        encoded = encode_json_object(effective, max_depth=32)
    except ResultBoundaryError as error:
        reason = ('effective_configuration_too_large' if error.code == 'json_too_large'
                  else 'invalid_effective_configuration')
        raise ProviderConfigurationError(reason, source='effective') from error
    layer_ids = encode_json_object({layer.source: layer.fingerprint for layer in layers})
    return ProviderConfiguration(encoded, locations, _layers=layer_ids)


def _user_layer(raw: bytes | None) -> ProviderSettings:
    if raw is None:
        return parse_provider_settings({}, source='user')
    try:
        data = tomllib.loads(raw.decode('utf-8'))
    except (ValueError, RecursionError) as error:
        raise ProviderConfigurationError('invalid_toml', source='user') from error
    if (type(data) is not dict or not set(data) <= {'schema', 'providers'} or
            type(data.get('schema')) is not int or data['schema'] != 1):
        _error('invalid_user_configuration_schema', 'user')
    return parse_provider_settings(data.get('providers', {}), source='user')


def capture_provider_configuration(*, project=None, user_config_path=None,
        invocation: ProviderSettings | dict | None = None,
        environment: Mapping[str, str] | None = None, load_user: bool = True) -> ProviderConfiguration:
    """Capture optional native user TOML plus an already captured project Config.

    User path defaults to XDG_CONFIG_HOME/queuetie/queuetie.toml (HOME fallback).
    Explicit paths must be absolute, user-controlled and outside the project.
    Only HOME/XDG_CONFIG_HOME are observed; credentials/environment overrides are
    neither captured nor forwarded. Environment changes do not retarget a capture.
    Ordinary task operations do not call this function or read the user file.
    """
    from .config import Config
    from .provider_discovery import capture_file_locations
    if project is not None and type(project) is not Config:
        raise TypeError('project must be a captured Config or None')
    if type(load_user) is not bool or not load_user and user_config_path is not None:
        _error('invalid_user_capture_options', 'invocation')
    if environment is not None and not isinstance(environment, Mapping):
        raise TypeError('environment must be a mapping')
    ambient = dict(os.environ if environment is None else environment)
    env = {key: ambient[key] for key in ('HOME', 'XDG_CONFIG_HOME') if key in ambient}
    receipts = []
    if project is not None:
        receipt = _read_configuration(project.config_file, 'project')
        if receipt._raw != project.raw:
            _error('configuration_changed', 'project', conflict=True)
        receipts.append(receipt)
    user = None
    if load_user:
        if user_config_path is None:
            location = capture_file_locations(environ=env)
            user_roots = [r for r in location.roots if r.scope == 'user']
            if len(user_roots) != 1:
                _error('user_home_unavailable', 'user')
            user_config_path = Path(user_roots[0].requested_path).parent / 'queuetie.toml'
        path = _absolute(user_config_path, 'user')
        # project.root is canonical; compare the same host-alias spelling the read uses.
        if project is not None and resolve_host_aliases(path).is_relative_to(project.root):
            _error('project_cannot_supply_user_configuration', 'user')
        receipt = _read_configuration(path, 'user')
        receipts.append(receipt)
        user = _user_layer(receipt._raw)
    result = resolve_provider_configuration(user=user,
        project=project.providers if project is not None else None, invocation=invocation,
        project_root=project.root if project is not None else None, environment=env)
    result = replace(result, sources=tuple(receipts))
    result.assert_current()
    return result


__all__ = ['ProviderConfiguration', 'ConfigurationSource', 'resolve_provider_configuration',
           'capture_provider_configuration', 'ProviderConfigurationError']
