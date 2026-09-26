"""Structural native provider settings, without discovery, imports or authority.

Project Config may use this module during ordinary tracking. User configuration
capture, precedence and optional discovery adapters live in provider_configuration.
Settings are explicit non-secret TOML/JSON data, not credentials or a model default.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import PurePath
import re
import unicodedata

from .errors import TaskError
from .model_overrides import PROVIDER
from .strict_json import ResultBoundaryError, encode_json_object
from .execution_limits import WorkerLimits

CONFIG_MAX_BYTES = 1_048_576
LAYER_MAX_BYTES = 262_144
SETTINGS_MAX_BYTES = 65_536
SETTINGS_MAX_DEPTH = 16
SOURCES = frozenset({'project', 'user', 'invocation'})
CANDIDATE_ID = re.compile(r'(?:bundled|file|entry_point):[0-9a-f]{64}\Z', re.ASCII)
EXECUTION_FIELDS = frozenset({'timeout_seconds', 'spec_max_bytes', 'result_max_bytes',
                             'capture_max_bytes', 'description_max_depth'})
CLEANUP_FIELDS = frozenset({'terminate_grace_seconds', 'reap_timeout_seconds'})
_FIELDS = frozenset({'discovery', 'settings', 'bindings', 'disabled_candidates',
                     'authoring_policy', 'limits'})
_SECRET_KEYS = frozenset({'auth', 'authentication', 'authorization', 'apikey', 'token',
    'apitoken', 'authtoken', 'bearer', 'accesskey', 'accesskeyid', 'secretkey',
    'passwordfile', 'credentialsfile', 'accesstoken', 'refreshtoken', 'bearertoken', 'sessiontoken', 'idtoken', 'password',
    'passwd', 'secret', 'clientsecret', 'privatekey', 'credential', 'credentials',
    'cookie', 'cookies', 'headers', 'env', 'environ', 'environment'})
_SECRET_SUFFIXES = ('apikey', 'password', 'passwd', 'clientsecret', 'accesstoken',
                    'refreshtoken', 'privatekey', 'credentials')
_SECRET_VALUE = re.compile(r'(?i)(?:^\s*(?:bearer|basic)\s+\S|-----BEGIN (?:[A-Z ]* )?PRIVATE KEY-----|'
                           r'^[a-z][a-z0-9+.-]*://[^\s/@]+@)')


class ProviderConfigurationError(TaskError):
    """A structural/policy error, never a selected plugin's semantic rejection.

    Messages intentionally contain neither keys nor values from rejected input.
    """
    def __init__(self, reason: str, *, source: str = 'project', conflict: bool = False):
        self.reason = reason
        self.source = source
        super().__init__('provider configuration: ' + reason.replace('_', ' '),
                         code='conflict' if conflict else 'provider_configuration_failed',
                         details={'category': 'provider_configuration', 'reason': reason,
                                  'source': source})


def _fail(reason: str, source: str) -> None:
    raise ProviderConfigurationError(reason, source=source)


def _object(value: object, allowed: frozenset[str] | None, source: str) -> dict:
    if type(value) is not dict or any(type(k) is not str for k in value):
        _fail('expected_table', source)
    if allowed is not None and not set(value) <= allowed:
        _fail('unknown_fields', source)
    return value


def _encoded(value: dict, source: str, *, maximum: int = LAYER_MAX_BYTES) -> bytes:
    try:
        return encode_json_object(value, max_bytes=maximum, max_depth=SETTINGS_MAX_DEPTH)
    except ResultBoundaryError as error:
        raise ProviderConfigurationError('invalid_json_settings', source=source) from error


def _data_policy(value: object, source: str) -> None:
    # The strict JSON encoder has already bounded size, depth and work. This walk
    # cannot call conversion hooks or traverse a cycle. TOML has no null type.
    pending = [value]
    while pending:
        item = pending.pop()
        if item is None:
            _fail('null_not_supported', source)
        if type(item) is dict:
            for key in item:
                name = ''.join(c for c in unicodedata.normalize('NFKC', key).casefold() if c.isalnum())
                if name in _SECRET_KEYS or name.endswith(_SECRET_SUFFIXES):
                    _fail('prohibited_secret_setting', source)
            pending.extend(item.keys())
            pending.extend(item.values())
        elif type(item) is list:
            pending.extend(item)
        elif type(item) is str:
            if '\0' in item:
                _fail('nul_not_supported', source)
            if _SECRET_VALUE.search(item):
                _fail('prohibited_secret_value', source)


def _sequence(value: object, source: str, *, maximum: int) -> list:
    if type(value) is not list or len(value) > maximum or any(type(s) is not str for s in value):
        _fail('invalid_list', source)
    if len(set(value)) != len(value):
        _fail('duplicate_values', source)
    return value


def _path(value: str, source: str) -> None:
    if (not value or value != value.strip() or len(value.encode('utf-8')) > 4096
            or any(ord(c) < 32 or ord(c) == 127 for c in value) or '\\' in value
            or '..' in PurePath(value).parts or value.startswith('~') or '$' in value):
        _fail('invalid_directory', source)
    if source != 'project' and not PurePath(value).is_absolute():
        _fail('absolute_directory_required', source)


@dataclass(frozen=True, slots=True)
class ProviderSettings:
    """A validated immutable layer; omission and explicit false/empty stay distinct."""
    source: str = 'project'
    _data: bytes = field(default=b'{}', repr=False)

    def __post_init__(self):
        if type(self.source) is not str or self.source not in SOURCES or type(self._data) is not bytes:
            raise ValueError('expected a provider settings layer')
        # Construction is private-by-contract; the public parser and resolver
        # always revalidate data, including records handed in by a host caller.

    def as_dict(self) -> dict:
        return json.loads(self._data)

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(self._data).hexdigest()


def parse_provider_settings(value: object, *, source: str = 'project') -> ProviderSettings:
    """Check and detach one [providers] table; no merging or provider semantics."""
    if type(source) is not str or source not in SOURCES:
        raise ValueError('source must be project, user or invocation')
    data = _object(value, _FIELDS, source)
    encoded = _encoded(data, source)
    data = json.loads(encoded)
    if 'authoring_policy' in data and (type(data['authoring_policy']) is not str or
                                      data['authoring_policy'] not in {'auto', 'required', 'skip'}):
        _fail('invalid_authoring_policy', source)
    discovery = _object(data.get('discovery', {}),
                        frozenset({'directories', 'include_user', 'include_entry_points'}), source)
    for name in ('include_user', 'include_entry_points'):
        if name in discovery and type(discovery[name]) is not bool:
            _fail('invalid_discovery_switch', source)
    for directory in _sequence(discovery.get('directories', []), source, maximum=64):
        _path(directory, source)
    bindings = _object(data.get('bindings', {}), None, source)
    settings = _object(data.get('settings', {}), None, source)
    if len(bindings) > 128 or len(settings) > 128:
        _fail('too_many_providers', source)
    for provider in (*bindings, *settings):
        if PROVIDER.fullmatch(provider) is None:
            _fail('invalid_provider_id', source)
    for candidate in bindings.values():
        if type(candidate) is not str or CANDIDATE_ID.fullmatch(candidate) is None:
            _fail('invalid_candidate_id', source)
    for candidate in _sequence(data.get('disabled_candidates', []), source, maximum=256):
        if CANDIDATE_ID.fullmatch(candidate) is None:
            _fail('invalid_candidate_id', source)
    for value in settings.values():
        _object(value, None, source)
        _encoded(value, source, maximum=SETTINGS_MAX_BYTES)
        _data_policy(value, source)
    limits = _object(data.get('limits', {}),
                     EXECUTION_FIELDS | (CLEANUP_FIELDS if source == 'user' else frozenset()), source)
    try:
        WorkerLimits(**limits)
    except ValueError as error:
        raise ProviderConfigurationError('invalid_execution_limit', source=source) from error
    return ProviderSettings(source, encoded)


def provider_settings_toml(settings: ProviderSettings) -> str:
    """Serialize a validated project table for Config.text(); not a source editor.

    Existing native config bytes remain authoritative/preserved by initialization.
    Inline tables represent nested explicit data, with quoted exact keys.
    """
    data = parse_provider_settings(settings.as_dict()).as_dict()
    def string(value: str) -> str:
        # TOML Unicode escapes identify scalar values, not JSON's UTF-16 code
        # units. Preserve astral characters and literal backslash-u text exactly.
        parts = ['"']
        for character in value:
            code = ord(character)
            if character in ('"', '\\'):
                parts.append('\\' + character)
            elif 0x20 <= code <= 0x7e:
                parts.append(character)
            elif code <= 0xffff:
                parts.append(f'\\u{code:04x}')
            else:
                parts.append(f'\\U{code:08x}')
        return ''.join(parts) + '"'

    def literal(value):
        if type(value) is dict:
            return '{' + ', '.join(string(k) + ' = ' + literal(v)
                                   for k, v in sorted(value.items())) + '}'
        if type(value) is list:
            return '[' + ', '.join(literal(v) for v in value) + ']'
        if type(value) is str:
            return string(value)
        return json.dumps(value, allow_nan=False)
    return ('\n[providers]\n' + ''.join(k + ' = ' + literal(v) + '\n' for k, v in sorted(data.items()))) if data else ''


__all__ = ['ProviderSettings', 'ProviderConfigurationError', 'parse_provider_settings',
           'provider_settings_toml', 'CONFIG_MAX_BYTES']
