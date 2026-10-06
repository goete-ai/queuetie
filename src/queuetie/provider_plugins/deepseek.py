"""First-party offline DeepSeek selector (public API and local grammar v1).

Interpret exact raw text and explicit non-secret configuration using only the
packaged capability revision. No client, SDK, account, environment or service is
consulted. The normative language is docs/PROVIDER-DEEPSEEK-GRAMMAR.md; neither
its test-only reference interpreter nor its corpus is a runtime dependency.

The artifact declaration captures every resource. In workers, the module
loader reads captured bytes instead of ambient installation or client files.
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
CAPABILITY_REVISION = 'deepseek-capabilities-2026-10-06.3'
CAPABILITY_SHA256 = 'ab604bbb7123d23429cfdb2555b0e887df4f33d5d52f2c17a2c80376bf2f7538'
CAPABILITY_MAX_BYTES = 65_536
RAW_MAX_UTF8_BYTES = 16_384
JSON_MAX_DEPTH = 16
MODEL_MAX_LENGTH = 256
SURFACE = 'chat-completions'
OPTION_ORDER = ('thinking', 'reasoning_effort')
CONTROL_ORDER = ('thinking.type', 'reasoning_effort')
_MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*', re.ASCII)
_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', re.ASCII)
_JSON_SCALARS = frozenset(('null', 'true', 'false', 'NaN', 'Infinity', '-Infinity'))
_THINKING_TYPES = frozenset(('enabled', 'disabled'))
_EFFORTS = frozenset(('none', 'low', 'high', 'max', 'minimal', 'medium', 'xhigh', 'ultra'))
_EXCLUDED_OPTIONS = frozenset((
    'max_tokens', 'temperature', 'top_p', 'frequency_penalty', 'presence_penalty',
    'messages', 'tools', 'tool_choice', 'logprobs', 'top_logprobs', 'response_format',
    'stop', 'stream', 'stream_options', 'user_id', 'reasoning_content',
    'reasoning_tokens', 'content', 'reasoning', 'output_config', 'extra_body',
    'surface', 'base_url', 'api_key',
))
_MESSAGES = MappingProxyType({
    'config_type': 'DeepSeek provider configuration must be a mapping.',
    'unknown_config': 'Unknown DeepSeek provider configuration field.',
    'config_value': 'unknown_model_policy must be warn or reject.',
    'spec_type': 'DeepSeek specification must be a string.',
    'spec_unicode': 'DeepSeek specification contains prohibited Unicode characters.',
    'spec_too_large': 'DeepSeek specification exceeds the UTF-8 byte limit.',
    'spec_blank': 'DeepSeek specification must not be blank.',
    'invalid_json': 'DeepSeek specification is not valid bounded strict JSON.',
    'object_required': 'Structured DeepSeek specifications must be JSON objects.',
    'duplicate_option': 'Duplicate decoded JSON fields are not allowed.',
    'missing_model': 'DeepSeek specification requires an explicit model.',
    'unknown_option': 'Unknown DeepSeek model option.',
    'unsupported_option': 'The DeepSeek model option is outside this selector grammar.',
    'option_type': 'DeepSeek model option has the wrong JSON type.',
    'missing_thinking_type': 'DeepSeek thinking requires an explicit type.',
    'model_identifier': 'DeepSeek model identifier does not match the bounded ASCII token grammar.',
    'thinking_value': 'DeepSeek thinking.type must be enabled or disabled.',
    'effort_value': 'DeepSeek reasoning_effort must be none, low, high, max, minimal, medium, xhigh or ultra.',
    'conflicting_controls': 'Explicit DeepSeek thinking and reasoning_effort controls request contradictory modes.',
    'unknown_model': 'Model identity is not established by the packaged capability review.',
    'model_alias': 'The compatibility model alias is preserved; its effective target is not resolved offline.',
    'historical_alias': 'The historical model alias is preserved; its current availability and routing are unverified.',
    'effort_alias': 'The requested compatibility effort spelling is preserved without rewriting it.',
    'documentation_gap': 'The ultra effort spelling is absent from the reviewed Chat reference; its mapping and endpoint support are unverified.',
    'unverified_capabilities': 'Support for some requested options is not established by the packaged capability review.',
})


def _diagnostic(reason: str, *, warning: bool = False) -> Diagnostic:
    # Static text never echoes arbitrary raw/configuration values or invents spans.
    return Diagnostic('deepseek.' + reason, _MESSAGES[reason], 'warning' if warning else 'error')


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
    """Load the bounded, digest-pinned review; damaged data is a plugin defect.

    The digest binds the entire table, including source attribution, contextual
    defaults and unverified guide claims. Changing it requires a reviewed data
    revision. The same loader supports source, wheels and captured workers.
    """
    loader = __spec__.loader
    raw = loader.get_data(str(Path(__file__).with_name('deepseek_data') / 'capabilities.json'))
    if (type(raw) is not bytes or len(raw) > CAPABILITY_MAX_BYTES
            or hashlib.sha256(raw).hexdigest() != CAPABILITY_SHA256):
        raise RuntimeError('DeepSeek packaged capability data failed its revision check.')
    table = json.loads(raw)
    if table['revision'] != CAPABILITY_REVISION or table['surface'] != SURFACE:
        raise RuntimeError('DeepSeek packaged capability data has an incompatible revision.')
    return _freeze(table)


# Immutable interpretation knowledge only; no request cache or ambient defaults.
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
    # V1 accepts no numeric positions. This rejection-only sentinel avoids the
    # process-wide integer-conversion digit limit and cannot reach a valid result.
    return 0 if len(token.lstrip('-')) > 10 else int(token)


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


def _unicode(value: Any) -> None:
    if type(value) is str:
        if '\x00' in value or any(0xD800 <= ord(char) <= 0xDFFF for char in value):
            _invalid('spec_unicode')
    elif type(value) is dict:
        for key, child in value.items():
            _unicode(key)
            _unicode(child)
    elif type(value) is list:
        for child in value:
            _unicode(child)


def _parse(raw_spec: str) -> tuple[str, dict[str, Any]]:
    text = raw_spec.strip(' \t\r\n')
    if not text:
        _invalid('spec_blank')
    # Complete JSON scalars are reserved roots; 0 is JSON while 01 is a token.
    # Once on the JSON path, malformed input never falls back to a model name.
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
    # Check decoded keys and values even in fields that will later be rejected.
    # This includes scalar/array roots and preserves the specified precedence.
    _unicode(request)
    if type(request) is not dict:
        _invalid('object_required')
    return 'object', request


class DeepSeekProvider:
    """API-v1 plugin preserving selector intent, omissions and dated evidence."""

    __slots__ = ()
    api_version = 1
    provider_id = 'deepseek'
    plugin_version = '1.0.0'
    description_schema = 'queuetie.deepseek.model.v1'
    grammar_version = GRAMMAR_VERSION
    capability_revision = CAPABILITY_REVISION
    syntax_help = (
        'Use a bare ASCII model token or strict JSON object with required model. '
        'Optional thinking is an object with exactly type (enabled or disabled). '
        'Optional reasoning_effort is none, low, high, max, minimal, medium, '
        'xhigh or ultra. The fixed selector surface is chat-completions. '
        'Explicit thinking and effort must agree: none requests disabled mode; '
        'other efforts request enabled mode. This is a local intent rule, not '
        'a service precedence claim. No duplicate or unknown keys, API bodies, '
        'credentials, endpoints or reasoning_content. Raw UTF-8 limit: 16384 '
        'bytes; JSON container depth: 16; model length: 256 ASCII letters/digits, '
        'dot, underscore or hyphen, beginning with a letter/digit. Outer '
        'whitespace is space/tab/CR/LF only. Raw text, explicit alias spellings '
        'and omissions remain exact; contextual documented defaults are never '
        'applied. Unknown names and capabilities warn; historical aliases have '
        'no current profile. ultra has unverified mapping and endpoint support. '
        'Explicit configuration: unknown_model_policy=warn (default) or reject. '
        'This is offline grammar and reviewed-capability validation, not live '
        'availability, account access, an API adapter or model execution.'
    )
    examples = (
        'deepseek-flash',
        '{"model":"deepseek-v4-pro","thinking":{"type":"enabled"},"reasoning_effort":"high"}',
        '{"model":"deepseek-flash","thinking":{"type":"disabled"}}',
        '{"model":"deepseek-v4-flash","reasoning_effort":"medium"}',
        '{"model":"deepseek-flash","reasoning_effort":"ultra"}',
        'deepseek-future-2099',
    )

    @property
    def configuration_schema(self) -> dict:
        """Return a fresh strict-JSON declaration of the only non-secret setting."""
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
        _unicode(raw_spec)
        if len(raw_spec.encode('utf-8')) > RAW_MAX_UTF8_BYTES:
            _invalid('spec_too_large')
        form, request = _parse(raw_spec)
        if 'model' not in request:
            _invalid('missing_model')
        extra = set(request) - {'model', *OPTION_ORDER}
        if extra - _EXCLUDED_OPTIONS:
            _invalid('unknown_option')
        if extra:
            _invalid('unsupported_option')
        for key in ('model', *OPTION_ORDER):
            expected_type = dict if key == 'thinking' else str
            if key in request and type(request[key]) is not expected_type:
                _invalid('option_type')
        thinking = request.get('thinking', {})
        if 'thinking' in request:
            if set(thinking) - {'type'}:
                _invalid('unknown_option')
            if 'type' not in thinking:
                _invalid('missing_thinking_type')
            if type(thinking['type']) is not str:
                _invalid('option_type')
        model = request['model']
        if len(model) > MODEL_MAX_LENGTH or _MODEL.fullmatch(model) is None:
            _invalid('model_identifier')
        if thinking and thinking['type'] not in _THINKING_TYPES:
            _invalid('thinking_value')
        effort = request.get('reasoning_effort')
        if 'reasoning_effort' in request and effort not in _EFFORTS:
            _invalid('effort_value')
        if thinking and effort is not None:
            requested_mode = 'disabled' if effort == 'none' else 'enabled'
            if thinking['type'] != requested_mode:
                _invalid('conflicting_controls')

        # Exact reviewed identities only: prefixes and historical names do not
        # inherit current capabilities or old reasoning/non-thinking defaults.
        row = _KNOWLEDGE['models'].get(model)
        historical = model in _KNOWLEDGE['historical_aliases']
        if row is None and policy == 'reject':
            _invalid('unknown_model')
        capability = _KNOWLEDGE['profiles'][row['profile']] if row else None
        present = [path for path in CONTROL_ORDER
                   if ('thinking' in request if path == 'thinking.type' else path in request)]
        gap = bool(capability and effort in capability['guide_only_effort_aliases'])
        unverified = (list(present) if capability is None else
                      ['reasoning_effort'] if gap else [])
        documented = [path for path in present if path not in unverified]
        uncertainties = []
        if gap:
            uncertainties.append('ultra-absent-from-chat-reference')
        if historical:
            uncertainties.append('historical-alias-current-routing-unverified')

        diagnostics = []
        for applies, reason in (
            (row and row['identity_kind'] == 'compatibility-alias', 'model_alias'),
            (historical, 'historical_alias'),
            (row is None, 'unknown_model'),
            (capability and (effort in capability['effort_aliases'] or gap), 'effort_alias'),
            (gap, 'documentation_gap'),
            (unverified, 'unverified_capabilities'),
        ):
            if applies:
                diagnostics.append(_diagnostic(reason, warning=True))
        return ModelSpecResult({
            'schema': self.description_schema, 'provider': self.provider_id,
            'raw_spec': raw_spec, 'form': form,
            'requested': {'model': model, **{key: request[key] for key in OPTION_ORDER if key in request}},
            'omitted': [key for key in OPTION_ORDER if key not in request],
            'omitted_paths': [path for path in CONTROL_ORDER if path not in present],
            'documented_defaults': ({key: dict(value) for key, value in capability['documented_defaults'].items()}
                                    if capability else {}),
            'capability_check': {
                'revision': CAPABILITY_REVISION,
                'validation_scope': 'offline-grammar-and-reviewed-capabilities',
                'surface': SURFACE, 'model_status': 'known' if row else 'unknown',
                'identity_kind': (row['identity_kind'] if row else
                                  'historical-alias' if historical else 'unverified'),
                'documented_options': documented, 'unverified_options': unverified,
                'uncertainties': uncertainties, 'service_verified': False,
                'effective_defaults_resolved': False, 'alias_resolved': False,
            },
        }, tuple(diagnostics))


plugin = DeepSeekProvider()

__all__ = ['DeepSeekProvider', 'plugin']
