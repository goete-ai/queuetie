"""First-party offline Codex model-request interpreter (grammar/API version 1).

Only raw_spec, explicit non-secret configuration and the revisioned packaged
capability table influence interpretation. No client settings, credentials,
environment defaults, model execution, shell commands or network access belong
here. See docs/PROVIDER-CODEX-GRAMMAR.md for the normative language.

The artifact declaration includes all interpretation data. In an authorized
worker, the module loader returns the captured bytes, not a fresh filesystem
lookup. The independent test reference is deliberately not a runtime dependency.
"""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import json
import math
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, NoReturn

from queuetie.provider_api import (
    Diagnostic, InvalidModelSpecError, InvalidProviderConfigError,
    ModelSpecResult, ProviderConfig,
)

GRAMMAR_VERSION = 1
CAPABILITY_REVISION = 'codex-capabilities-2026-10-17.1'
CAPABILITY_SHA256 = 'cbbf5d4cc2614f6ee5bb7b5d5b1800ce5f50add64f548698415f5e1e6eded2c1'
CAPABILITY_MAX_BYTES = 65_536
RAW_MAX_UTF8_BYTES = 16_384
JSON_MAX_DEPTH = 16
MODEL_MAX_LENGTH = 256
OPTION_ORDER = ('model_reasoning_effort', 'model_reasoning_summary', 'model_verbosity')
_MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*(?:[/:][A-Za-z0-9][A-Za-z0-9._-]*)*', re.ASCII)
_EFFORT = re.compile(r'[a-z][a-z0-9_-]{0,31}', re.ASCII)
_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', re.ASCII)
_JSON_SCALARS = frozenset(('null', 'true', 'false', 'NaN', 'Infinity', '-Infinity'))
_SUMMARIES = frozenset(('auto', 'concise', 'detailed', 'none'))
_VERBOSITIES = frozenset(('low', 'medium', 'high'))
_MESSAGES = MappingProxyType({
    'config_type': 'Codex provider configuration must be a mapping.',
    'unknown_config': 'Unknown Codex provider configuration field.',
    'config_value': 'unknown_model_policy must be warn or reject.',
    'spec_type': 'Codex specification must be a string.',
    'spec_unicode': 'Codex specification contains prohibited Unicode characters.',
    'spec_size': 'Codex specification exceeds the UTF-8 byte limit.',
    'spec_blank': 'Codex specification must not be blank.',
    'invalid_json': 'Codex specification is not valid bounded strict JSON.',
    'duplicate_option': 'Duplicate decoded JSON fields are not allowed.',
    'object_required': 'Structured Codex specifications must be JSON objects.',
    'missing_model': 'Codex specification requires an explicit model.',
    'unknown_option': 'Unknown or excluded Codex model option.',
    'option_type': 'Codex model and option values must be strings.',
    'model_identifier': 'Codex model identifier does not match the bounded token grammar.',
    'effort_syntax': 'Codex reasoning effort does not match the bounded token grammar.',
    'summary_value': 'Codex reasoning summary must be auto, concise, detailed or none.',
    'verbosity_value': 'Codex verbosity must be low, medium or high.',
    'unknown_model': 'Model identity is not established by the packaged capability review.',
    'unsupported_effort': 'Requested effort is unsupported by the reviewed exact model identity.',
    'unverified_capabilities': 'Model-specific support for some requested options is not established.',
})


def _diagnostic(reason: str, *, warning: bool = False) -> Diagnostic:
    # Static messages never echo raw input/configuration and never invent spans.
    return Diagnostic('codex.' + reason, _MESSAGES[reason], 'warning' if warning else 'error')


def _invalid(reason: str) -> NoReturn:
    raise InvalidModelSpecError(_MESSAGES[reason], diagnostics=(_diagnostic(reason),))


def _config_error(reason: str) -> NoReturn:
    raise InvalidProviderConfigError(_MESSAGES[reason], diagnostics=(_diagnostic(reason),))


def _freeze(value: Any) -> Any:
    if type(value) is dict:
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if type(value) is list:
        return tuple(_freeze(item) for item in value)
    return value


def _load_capabilities() -> Mapping:
    """Load exactly this reviewed revision; corrupt/missing data is a plugin defect.

    Loader data access works with ordinary source/wheels and captured artifacts.
    The size and digest pin bind this implementation to the entire reviewed table;
    updates require an explicit data/implementation revision, never a live refresh.
    A load failure is intentionally not relabeled as an invalid user request.
    """
    loader = __spec__.loader
    raw = loader.get_data(str(Path(__file__).with_name('codex_data') / 'capabilities.json'))
    if (type(raw) is not bytes or len(raw) > CAPABILITY_MAX_BYTES
            or hashlib.sha256(raw).hexdigest() != CAPABILITY_SHA256):
        raise RuntimeError('Codex packaged capability data failed its revision check.')
    table = json.loads(raw)
    if table['revision'] != CAPABILITY_REVISION or table['fixture_schema'] != 2:
        raise RuntimeError('Codex packaged capability data has an incompatible revision.')
    for row in table['models'].values():
        if set(row['supported_effort_values']) & set(row['unsupported_effort_values']):
            raise RuntimeError('Codex packaged capability data has contradictory effort evidence.')
    return _freeze(table['models'])


# Per-worker immutable knowledge only; no request/result cache or ambient state.
_KNOWLEDGE = _load_capabilities()


def _policy(config: ProviderConfig) -> str:
    if not isinstance(config, Mapping):
        _config_error('config_type')
    if any(type(key) is not str or key != 'unknown_model_policy' for key in config):
        _config_error('unknown_config')
    policy = config.get('unknown_model_policy', 'warn')
    if type(policy) is not str or policy not in ('warn', 'reject'):
        _config_error('config_value')
    return policy


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for key, value in pairs:
        if key in fields:
            _invalid('duplicate_option')
        fields[key] = value
    return fields


def _nonfinite(token: str) -> NoReturn:
    _invalid('invalid_json')


def _finite_float(token: str) -> float:
    number = float(token)
    if not math.isfinite(number):
        _invalid('invalid_json')
    return number


def _bounded_depth(text: str) -> None:
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in '{[':
            depth += 1
            if depth > JSON_MAX_DEPTH:
                _invalid('invalid_json')
        elif char in '}]':
            depth -= 1


def _parse(raw_spec: str) -> tuple[str, dict[str, Any]]:
    text = raw_spec.strip(' \t\r\n')
    if not text:
        _invalid('spec_blank')
    if not (text[0] in '{["' or text in _JSON_SCALARS or _NUMBER.fullmatch(text)):
        return 'bare', {'model': text}
    _bounded_depth(text)
    try:
        # Numeric values can never be valid. Use an integer sentinel so the
        # interpreter's integer-digit setting cannot change rejection behavior.
        request = json.loads(text, object_pairs_hook=_unique_fields,
                             parse_constant=_nonfinite, parse_float=_finite_float,
                             parse_int=lambda token: 0)
    except (json.JSONDecodeError, RecursionError) as error:
        raise InvalidModelSpecError(_MESSAGES['invalid_json'],
            diagnostics=(_diagnostic('invalid_json'),)) from error
    if type(request) is not dict:
        _invalid('object_required')
    return 'object', request


class CodexProvider:
    """API-v1 plugin; optional author metadata is not an alternate CLI envelope."""

    __slots__ = ()
    api_version = 1
    provider_id = 'codex'
    plugin_version = '1.0.0'
    description_schema = 'queuetie.codex.model.v1'
    grammar_version = GRAMMAR_VERSION
    capability_revision = CAPABILITY_REVISION
    syntax_help = (
        'Use a bare ASCII model token or a strict JSON object with required model '
        'and optional string model_reasoning_effort, model_reasoning_summary, '
        'model_verbosity. No duplicate or unknown keys. Raw UTF-8 limit: 16384 '
        'bytes; JSON container depth: 16; model token length: 256. Outer whitespace '
        'is space/tab/CR/LF only. Raw text is preserved; omitted values stay omitted. '
        'Explicit provider configuration: unknown_model_policy=warn (default) or '
        'reject. Unknown identities and unverified capabilities are not live '
        'service checks. No client configuration, account access or execution.'
    )
    examples = (
        'gpt-5.2-codex',
        '{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}',
        '{"model":"gpt-5.2","model_reasoning_summary":"none","model_verbosity":"low"}',
        'vendor/future-model:revision-7',
    )

    @property
    def configuration_schema(self) -> dict:
        """Declared non-secret configuration; every access returns detached JSON."""
        return {
            'type': 'object',
            'properties': {'unknown_model_policy': {
                'type': 'string', 'enum': ['warn', 'reject'], 'default': 'warn',
            }},
            'additionalProperties': False,
        }

    def parse_model_spec(self, raw_spec: str, *, config: ProviderConfig) -> ModelSpecResult:
        policy = _policy(config)
        if type(raw_spec) is not str:
            _invalid('spec_type')
        if '\x00' in raw_spec or any(0xD800 <= ord(char) <= 0xDFFF for char in raw_spec):
            _invalid('spec_unicode')
        if len(raw_spec.encode('utf-8')) > RAW_MAX_UTF8_BYTES:
            _invalid('spec_size')
        form, request = _parse(raw_spec)
        if 'model' not in request:
            _invalid('missing_model')
        if any(key not in ('model', *OPTION_ORDER) for key in request):
            _invalid('unknown_option')
        if any(type(value) is not str for value in request.values()):
            _invalid('option_type')
        model = request['model']
        if len(model) > MODEL_MAX_LENGTH or _MODEL.fullmatch(model) is None:
            _invalid('model_identifier')
        if 'model_reasoning_effort' in request and _EFFORT.fullmatch(request['model_reasoning_effort']) is None:
            _invalid('effort_syntax')
        if 'model_reasoning_summary' in request and request['model_reasoning_summary'] not in _SUMMARIES:
            _invalid('summary_value')
        if 'model_verbosity' in request and request['model_verbosity'] not in _VERBOSITIES:
            _invalid('verbosity_value')

        # Exact-key knowledge only: never infer a family or resolve an alias.
        row = _KNOWLEDGE.get(model)
        if row is None and policy == 'reject':
            _invalid('unknown_model')
        present = [key for key in OPTION_ORDER if key in request]
        documented: list[str] = []
        # The reviewed table combines Codex client evidence with API-level lists.
        # An API list alone never excludes client-level settings such as ultra;
        # efforts that are neither established nor excluded remain unverified.
        if 'model_reasoning_effort' in present and row is not None:
            effort = request['model_reasoning_effort']
            if effort in row['unsupported_effort_values']:
                _invalid('unsupported_effort')
            if effort in row['supported_effort_values']:
                documented.append('model_reasoning_effort')
        unverified = [key for key in present if key not in documented]
        diagnostics = []
        if row is None:
            diagnostics.append(_diagnostic('unknown_model', warning=True))
        if unverified:
            diagnostics.append(_diagnostic('unverified_capabilities', warning=True))
        defaults = {} if row is None else {
            key: dict(value) for key, value in row['documented_defaults'].items()
        }
        return ModelSpecResult({
            'schema': self.description_schema, 'provider': self.provider_id,
            'raw_spec': raw_spec, 'form': form,
            'requested': {'model': model, **{key: request[key] for key in present}},
            'omitted': [key for key in OPTION_ORDER if key not in request],
            'documented_defaults': defaults,
            'capability_check': {
                'revision': CAPABILITY_REVISION,
                'model_status': 'unknown' if row is None else 'known',
                'identity_kind': 'unverified' if row is None else row['identity_kind'],
                'documented_options': documented, 'unverified_options': unverified,
                'service_verified': False, 'effective_defaults_resolved': False,
            },
        }, tuple(diagnostics))


plugin = CodexProvider()

__all__ = ['CodexProvider', 'plugin']
