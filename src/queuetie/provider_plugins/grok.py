"""First-party offline Grok request interpreter (grammar/API version 1).

Interpret only raw_spec, explicit non-secret configuration and the captured
capability revision. No client, SDK, account, environment or service is consulted.
The normative language is docs/PROVIDER-GROK-GRAMMAR.md; its independent test
reference and literal corpus are deliberately not runtime dependencies.

The artifact declaration includes every resource. Inside a worker, get_data
reads those captured bytes rather than ambient installation or client files.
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
CAPABILITY_REVISION = 'grok-capabilities-2026-10-04.1'
CAPABILITY_SHA256 = '1bf10e1dbc8e56789321ba696b228d7eb673000f0018f304f75e6970e1f5aed2'
CAPABILITY_MAX_BYTES = 65_536
RAW_MAX_UTF8_BYTES = 16_384
JSON_MAX_DEPTH = 16
MODEL_MAX_LENGTH = 256
TOKEN_MINIMUM = 1
TOKEN_MAXIMUM = 2_147_483_647  # Local interchange bound, not a model token allowance.
OPTION_ORDER = ('surface', 'reasoning_effort', 'max_output_tokens', 'max_tokens')
_MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*', re.ASCII)
_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', re.ASCII)
_JSON_SCALARS = frozenset(('null', 'true', 'false', 'NaN', 'Infinity', '-Infinity'))
_SURFACES = frozenset(('responses', 'chat-completions'))
_EFFORTS = frozenset(('none', 'low', 'medium', 'high', 'xhigh'))
_TOKEN_SURFACES = (('max_output_tokens', 'responses'), ('max_tokens', 'chat-completions'))
_MESSAGES = MappingProxyType({
    'config_type': 'Grok provider configuration must be a mapping.',
    'unknown_config': 'Unknown Grok provider configuration field.',
    'config_value': 'unknown_model_policy must be warn or reject.',
    'spec_type': 'Grok specification must be a string.',
    'spec_unicode': 'Grok specification contains prohibited Unicode characters.',
    'spec_too_large': 'Grok specification exceeds the UTF-8 byte limit.',
    'spec_blank': 'Grok specification must not be blank.',
    'invalid_json': 'Grok specification is not valid bounded strict JSON.',
    'duplicate_option': 'Duplicate decoded JSON fields are not allowed.',
    'object_required': 'Structured Grok specifications must be JSON objects.',
    'missing_model': 'Grok specification requires an explicit model.',
    'unknown_option': 'Unknown or excluded Grok model option.',
    'option_type': 'Grok model option has the wrong JSON type.',
    'model_identifier': 'Grok model identifier does not match the bounded ASCII token grammar.',
    'surface_value': 'Grok surface must be responses or chat-completions.',
    'effort_value': 'Grok reasoning_effort must be none, low, medium, high or xhigh.',
    'token_range': 'Token counts must be between 1 and 2147483647 inclusive.',
    'surface_required': 'Grok controls require an explicit surface.',
    'wrong_surface_option': 'The requested token option does not match the explicit surface.',
    'unknown_model': 'Model identity is not established by the packaged capability review.',
    'unsupported_surface': 'The requested surface is unsupported by the reviewed exact model identity.',
    'unsupported_effort': 'The requested effort is unsupported by the reviewed exact model identity.',
    'symbolic_model': 'The symbolic model request is preserved; its effective target is not resolved offline.',
    'unverified_capabilities': 'Support for some requested options is not established by the packaged capability review.',
})


def _diagnostic(reason: str, *, warning: bool = False) -> Diagnostic:
    # Static messages neither echo raw/configuration values nor invent spans.
    return Diagnostic('grok.' + reason, _MESSAGES[reason], 'warning' if warning else 'error')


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
    """Load the exact bounded review; missing/corrupt data is a plugin defect.

    The complete table is digest-pinned, including defaults, unknown evidence and
    incompatible combinations. A change needs a reviewed data revision rather
    than a network refresh. The loader supports source, wheels and captured code.
    """
    loader = __spec__.loader
    raw = loader.get_data(str(Path(__file__).with_name('grok_data') / 'capabilities.json'))
    if (type(raw) is not bytes or len(raw) > CAPABILITY_MAX_BYTES
            or hashlib.sha256(raw).hexdigest() != CAPABILITY_SHA256):
        raise RuntimeError('Grok packaged capability data failed its revision check.')
    table = json.loads(raw)
    if table['revision'] != CAPABILITY_REVISION or table['schema_version'] != 1:
        raise RuntimeError('Grok packaged capability data has an incompatible revision.')
    return _freeze(table['models'])


# Immutable interpretation knowledge, never cached requests or ambient defaults.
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


def _bounded_integer(token: str) -> int:
    # A rejection-only sentinel avoids ambient Python integer-digit limits.
    # It exceeds every permitted integer field's bound and can never escape in
    # a successful description or change an accepted requested token count.
    if len(token.lstrip('-')) > 10:
        return (-1 if token.startswith('-') else 1) * (TOKEN_MAXIMUM + 1)
    return int(token)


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
    # Reserve entire JSON scalars for an object-required/strict-JSON error.
    # For example bare 123 is a scalar, whereas 01 remains a model token.
    if not (text[0] in '{["' or text in _JSON_SCALARS or _NUMBER.fullmatch(text)):
        return 'bare', {'model': text}
    _bounded_depth(text)
    try:
        request = json.loads(text, object_pairs_hook=_unique_fields,
                             parse_constant=_nonfinite, parse_float=_finite_float,
                             parse_int=_bounded_integer)
    except (json.JSONDecodeError, RecursionError) as error:
        raise InvalidModelSpecError(_MESSAGES['invalid_json'],
            diagnostics=(_diagnostic('invalid_json'),)) from error
    if type(request) is not dict:
        _invalid('object_required')
    return 'object', request


class GrokProvider:
    """Public API-v1 plugin; descriptions record requests and reviewed evidence."""

    __slots__ = ()
    api_version = 1
    provider_id = 'grok'
    plugin_version = '1.0.0'
    description_schema = 'queuetie.grok.model.v1'
    grammar_version = GRAMMAR_VERSION
    capability_revision = CAPABILITY_REVISION
    syntax_help = (
        'Use a bare ASCII model token or strict JSON object with required model. '
        'Optional surface is responses or chat-completions; an explicit surface '
        'is required for reasoning_effort (none, low, medium, high, xhigh) or '
        'token controls. max_output_tokens requires responses; max_tokens '
        'requires chat-completions. Token counts are integers from 1 through '
        '2147483647, a local interchange bound with model limits unverified. '
        'No duplicate or unknown keys. Raw UTF-8 limit: 16384 bytes; JSON '
        'container depth: 16; model token length: 256; token characters are '
        'ASCII letters/digits, dot, underscore and hyphen, beginning with a '
        'letter/digit. Outer whitespace is space/tab/CR/LF only. Raw text and '
        'omissions remain exact; no surface, effort, alias or effective default '
        'is inferred. Known incompatible requests are rejected without coercion: '
        'Grok 4.5 xhigh and multi-agent chat-completions are excluded by this '
        'revision. Explicit configuration: unknown_model_policy=warn (default) '
        'or reject. Validation is offline grammar and reviewed exact capabilities, '
        'never live availability, account access, an HTTP body or model execution.'
    )
    examples = (
        'grok-4.7',
        '{"model":"grok-4.7","surface":"responses","reasoning_effort":"high"}',
        '{"model":"grok-4.20-multi-agent","surface":"responses","reasoning_effort":"low"}',
        '{"model":"grok-4.7","surface":"chat-completions","max_tokens":512}',
        'grok-3',
        '{"model":"grok-future-2099","surface":"responses","max_output_tokens":512}',
    )

    @property
    def configuration_schema(self) -> dict:
        """Declared non-secret settings; return fresh strict JSON on access."""
        return {
            'type': 'object',
            'properties': {'unknown_model_policy': {
                'type': 'string', 'enum': ['warn', 'reject'], 'default': 'warn',
            }},
            'additionalProperties': False,
        }

    def parse_model_spec(self, raw_spec: str, /, *, config: ProviderConfig) -> ModelSpecResult:
        policy = _policy(config)
        if type(raw_spec) is not str:
            _invalid('spec_type')
        if '\x00' in raw_spec or any(0xD800 <= ord(char) <= 0xDFFF for char in raw_spec):
            _invalid('spec_unicode')
        if len(raw_spec.encode('utf-8')) > RAW_MAX_UTF8_BYTES:
            _invalid('spec_too_large')
        form, request = _parse(raw_spec)
        if 'model' not in request:
            _invalid('missing_model')
        if any(key not in ('model', *OPTION_ORDER) for key in request):
            _invalid('unknown_option')
        for key in ('model', *OPTION_ORDER):
            expected_type = int if key in ('max_output_tokens', 'max_tokens') else str
            if key in request and type(request[key]) is not expected_type:
                _invalid('option_type')
        model = request['model']
        if len(model) > MODEL_MAX_LENGTH or _MODEL.fullmatch(model) is None:
            _invalid('model_identifier')
        surface = request.get('surface')
        if surface is not None and surface not in _SURFACES:
            _invalid('surface_value')
        if 'reasoning_effort' in request and request['reasoning_effort'] not in _EFFORTS:
            _invalid('effort_value')
        for key, _ in _TOKEN_SURFACES:
            if key in request and not TOKEN_MINIMUM <= request[key] <= TOKEN_MAXIMUM:
                _invalid('token_range')
        if surface is None and any(key in request for key in OPTION_ORDER[1:]):
            _invalid('surface_required')
        for key, required_surface in _TOKEN_SURFACES:
            if key in request and surface != required_surface:
                _invalid('wrong_surface_option')

        # Exact identity only: no case folding, family/date inference, alias
        # target substitution, or capability inheritance from similar names.
        row = _KNOWLEDGE.get(model)
        if row is None and policy == 'reject':
            _invalid('unknown_model')
        supported_surface = None if row is None or surface is None else row['surfaces'][surface]
        if supported_surface is False:
            _invalid('unsupported_surface')
        if row is not None and 'reasoning_effort' in request and row['effort_values'] is not None:
            if request['reasoning_effort'] not in row['effort_values']:
                _invalid('unsupported_effort')

        documented: list[str] = []
        if supported_surface is True:
            documented.append('surface')
            if 'reasoning_effort' in request and row['effort_values'] is not None:
                documented.append('reasoning_effort')
        # Tokens lack per-model evidence even on a documented surface. An
        # unverified surface also leaves otherwise checked effort unverified.
        unverified = [key for key in OPTION_ORDER if key in request and key not in documented]
        diagnostics = []
        if row is None:
            diagnostics.append(_diagnostic('unknown_model', warning=True))
        elif row['symbolic']:
            diagnostics.append(_diagnostic('symbolic_model', warning=True))
        if unverified:
            diagnostics.append(_diagnostic('unverified_capabilities', warning=True))
        defaults = {} if row is None else {
            key: dict(value) for key, value in row['documented_defaults'].items()
        }
        return ModelSpecResult({
            'schema': self.description_schema, 'provider': self.provider_id,
            'raw_spec': raw_spec, 'form': form,
            'requested': {'model': model, **{key: request[key] for key in OPTION_ORDER if key in request}},
            'omitted': [key for key in OPTION_ORDER if key not in request],
            'documented_defaults': defaults,
            'capability_check': {
                'revision': CAPABILITY_REVISION,
                'validation_scope': 'offline-grammar-and-reviewed-capabilities',
                'model_status': 'unknown' if row is None else 'known',
                'identity_kind': 'unverified' if row is None else row['identity_kind'],
                'surface_status': ('unspecified' if surface is None else
                                   'documented' if supported_surface is True else 'unverified'),
                'effort_semantics': 'unverified' if row is None else row['effort_semantics'],
                'documented_options': documented, 'unverified_options': unverified,
                'service_verified': False, 'effective_defaults_resolved': False,
                'alias_resolved': False,
            },
        }, tuple(diagnostics))


plugin = GrokProvider()

__all__ = ['GrokProvider', 'plugin']
