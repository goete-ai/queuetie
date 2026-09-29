"""First-party offline Claude request interpreter (grammar/API version 1).

Interpret only raw_spec, explicit non-secret configuration and revisioned package
knowledge. Never consult a Claude client, SDK, account, environment or service.
The normative language is docs/PROVIDER-CLAUDE-GRAMMAR.md; its independent test
reference is deliberately not a runtime dependency.

The artifact declaration captures every resource. In a worker, get_data reads
those captured bytes, not an ambient installation or client configuration file.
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
CAPABILITY_REVISION = 'claude-capabilities-2026-09-29.1'
CAPABILITY_SHA256 = '124fa358f747dfb686738c0b4d229038c177c03167491eafa7537e0a5993a639'
CAPABILITY_MAX_BYTES = 65_536
RAW_MAX_UTF8_BYTES = 16_384
JSON_MAX_DEPTH = 16
MODEL_MAX_LENGTH = 256
BUDGET_MINIMUM = 1_024
BUDGET_MAXIMUM = 9_007_199_254_740_991  # JSON interoperability bound, not a service limit.
OPTION_ORDER = ('effort', 'thinking')
PATH_ORDER = ('effort', 'thinking.type', 'thinking.budget_tokens')
_MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*(?:[/:@][A-Za-z0-9][A-Za-z0-9._-]*)*(?:\[1m\])?', re.ASCII)
_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', re.ASCII)
_JSON_SCALARS = frozenset(('null', 'true', 'false', 'NaN', 'Infinity', '-Infinity'))
_EFFORTS = frozenset(('low', 'medium', 'high', 'xhigh', 'max'))
_THINKING_TYPES = frozenset(('adaptive', 'enabled', 'disabled', 'between_tools'))
_MESSAGES = MappingProxyType({
    'config_type': 'Claude provider configuration must be a mapping.',
    'unknown_config': 'Unknown Claude provider configuration field.',
    'config_value': 'unknown_model_policy must be warn or reject.',
    'spec_type': 'Claude specification must be a string.',
    'spec_unicode': 'Claude specification contains prohibited Unicode characters.',
    'spec_size': 'Claude specification exceeds the UTF-8 byte limit.',
    'spec_blank': 'Claude specification must not be blank.',
    'invalid_json': 'Claude specification is not valid bounded strict JSON.',
    'duplicate_option': 'Duplicate decoded JSON fields are not allowed.',
    'object_required': 'Structured Claude specifications must be JSON objects.',
    'missing_model': 'Claude specification requires an explicit model.',
    'unknown_option': 'Unknown or excluded Claude model option.',
    'option_type': 'Claude model or thinking option has the wrong JSON type.',
    'model_identifier': 'Claude model identifier does not match the bounded token grammar.',
    'effort_value': 'Claude effort must be low, medium, high, xhigh or max.',
    'missing_thinking_type': 'Claude thinking requires an explicit type.',
    'thinking_value': 'Claude thinking type must be adaptive, enabled, disabled or between_tools.',
    'missing_budget': 'Enabled thinking requires an explicit integer budget_tokens.',
    'unexpected_budget': 'Only enabled thinking permits budget_tokens.',
    'budget_range': 'Thinking budget_tokens must be between 1024 and 9007199254740991 inclusive.',
    'unknown_model': 'Model identity is not established by the packaged capability review.',
    'unsupported_effort': 'Requested effort is unsupported by the reviewed exact model identity.',
    'unsupported_thinking': 'Requested thinking type is unsupported by the reviewed exact model identity.',
    'unsupported_combination': 'Requested effort and thinking combination is unsupported by the reviewed exact model identity.',
    'symbolic_model': 'The symbolic model request is preserved; its effective target is not resolved offline.',
    'unverified_capabilities': 'Model-specific or execution-context support for some requested options is not established.',
    'deprecated_thinking': 'The reviewed exact model identity documents this thinking type as deprecated.',
})


def _diagnostic(reason: str, *, warning: bool = False) -> Diagnostic:
    # Static messages neither echo raw input/configuration nor invent source spans.
    return Diagnostic('claude.' + reason, _MESSAGES[reason], 'warning' if warning else 'error')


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

    The digest pins the complete table, including classification, defaults and
    combination restrictions. Changing it requires a reviewed data revision, not
    a network refresh. The loader supports source, wheels and captured artifacts.
    """
    loader = __spec__.loader
    raw = loader.get_data(str(Path(__file__).with_name('claude_data') / 'capabilities.json'))
    if (type(raw) is not bytes or len(raw) > CAPABILITY_MAX_BYTES
            or hashlib.sha256(raw).hexdigest() != CAPABILITY_SHA256):
        raise RuntimeError('Claude packaged capability data failed its revision check.')
    table = json.loads(raw)
    if table['revision'] != CAPABILITY_REVISION or table['fixture_schema'] != 1:
        raise RuntimeError('Claude packaged capability data has an incompatible revision.')
    return _freeze(table['models'])


# Immutable per-worker knowledge, never mutable requests or ambient defaults.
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
    # Avoid interpreter-specific integer-digit limits. This rejection-only
    # sentinel exceeds the sole permitted numeric field's inclusive bound, so
    # it can NEVER escape in a successful description or round a requested budget.
    if len(token.lstrip('-')) > 16:
        return (-1 if token.startswith('-') else 1) * (BUDGET_MAXIMUM + 1)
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


def _thinking(value: dict[str, Any]) -> None:
    if 'type' not in value:
        _invalid('missing_thinking_type')
    if any(key not in ('type', 'budget_tokens') for key in value):
        _invalid('unknown_option')
    if (type(value['type']) is not str
            or ('budget_tokens' in value and type(value['budget_tokens']) is not int)):
        _invalid('option_type')
    if value['type'] not in _THINKING_TYPES:
        _invalid('thinking_value')
    if value['type'] == 'enabled' and 'budget_tokens' not in value:
        _invalid('missing_budget')
    if value['type'] != 'enabled' and 'budget_tokens' in value:
        _invalid('unexpected_budget')
    if 'budget_tokens' in value and not BUDGET_MINIMUM <= value['budget_tokens'] <= BUDGET_MAXIMUM:
        _invalid('budget_range')


class ClaudeProvider:
    """Public API-v1 plugin; descriptions are request data, never execution proof."""

    __slots__ = ()
    api_version = 1
    provider_id = 'claude'
    plugin_version = '1.0.0'
    description_schema = 'queuetie.claude.model.v1'
    grammar_version = GRAMMAR_VERSION
    capability_revision = CAPABILITY_REVISION
    syntax_help = (
        'Use a bare ASCII model token or strict JSON object with required model, '
        'optional effort (low, medium, high, xhigh, max), and optional thinking '
        'object. thinking.type is adaptive, disabled, between_tools, or enabled; '
        'only enabled requires and permits integer budget_tokens (1024 through '
        '9007199254740991, a local JSON bound, not a service maximum). No duplicate '
        'or unknown keys. Raw UTF-8 limit: 16384 bytes; JSON container depth: 16; '
        'model token length: 256; exact terminal [1m] suffix allowed. Outer '
        'whitespace is space/tab/CR/LF only. Raw text is preserved; omissions, '
        'effort and thinking modes stay distinct. No aliases or effective defaults '
        'are resolved. Explicit configuration: unknown_model_policy=warn '
        '(default) or reject. Validation is offline grammar and reviewed exact '
        'capabilities, never live availability, account access or model execution.'
    )
    examples = (
        'claude-opus-4-6',
        '{"model":"claude-opus-4-6","effort":"high","thinking":{"type":"adaptive"}}',
        '{"model":"claude-haiku-4-5-20251001","thinking":{"type":"enabled","budget_tokens":4096}}',
        'default',
        'opusplan',
        'vendor/future-model@revision-7',
    )

    @property
    def configuration_schema(self) -> dict:
        """Declared non-secret settings; return fresh JSON on every access."""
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
            _invalid('spec_size')
        form, request = _parse(raw_spec)
        if 'model' not in request:
            _invalid('missing_model')
        if any(key not in ('model', *OPTION_ORDER) for key in request):
            _invalid('unknown_option')
        if (type(request['model']) is not str
                or ('effort' in request and type(request['effort']) is not str)
                or ('thinking' in request and type(request['thinking']) is not dict)):
            _invalid('option_type')
        model = request['model']
        if len(model) > MODEL_MAX_LENGTH or _MODEL.fullmatch(model) is None:
            _invalid('model_identifier')
        if 'effort' in request and request['effort'] not in _EFFORTS:
            _invalid('effort_value')
        if 'thinking' in request:
            _thinking(request['thinking'])

        # Exact keys only, including suffixes and case: no family inference,
        # account-dependent alias expansion, clamping or model substitution.
        row = _KNOWLEDGE.get(model)
        if row is None and policy == 'reject':
            _invalid('unknown_model')
        present = [path for path in PATH_ORDER
                   if (path == 'effort' and 'effort' in request)
                   or (path == 'thinking.type' and 'thinking' in request)
                   or (path == 'thinking.budget_tokens' and 'budget_tokens' in request.get('thinking', {}))]
        documented: list[str] = []
        if row is not None:
            if 'effort' in request and row['effort_values'] is not None:
                if request['effort'] not in row['effort_values']:
                    _invalid('unsupported_effort')
                documented.append('effort')
            if 'thinking' in request and row['thinking_types'] is not None:
                if request['thinking']['type'] not in row['thinking_types']:
                    _invalid('unsupported_thinking')
                documented.append('thinking.type')
            for restriction in row['forbidden_combinations']:
                if (request.get('thinking', {}).get('type') == restriction['thinking_type']
                        and request.get('effort') in restriction['effort_values']):
                    _invalid('unsupported_combination')
        # Even a reviewed manual mode needs execution context to check a budget.
        unverified = [path for path in present if path not in documented]
        diagnostics = []
        if row is None:
            diagnostics.append(_diagnostic('unknown_model', warning=True))
        elif row['symbolic']:
            diagnostics.append(_diagnostic('symbolic_model', warning=True))
        if unverified:
            diagnostics.append(_diagnostic('unverified_capabilities', warning=True))
        if row is not None and request.get('thinking', {}).get('type') in row['deprecated_thinking_types']:
            diagnostics.append(_diagnostic('deprecated_thinking', warning=True))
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
                'documented_options': documented, 'unverified_options': unverified,
                'service_verified': False, 'effective_defaults_resolved': False,
                'alias_resolved': False,
            },
        }, tuple(diagnostics))


plugin = ClaudeProvider()

__all__ = ['ClaudeProvider', 'plugin']
