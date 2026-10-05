"""First-party offline Kimi interpreter (public API and local grammar version 1).

Only exact raw text, explicit non-secret configuration and the captured review
participate in interpretation. No client, SDK, account, environment or service is
consulted. See docs/PROVIDER-KIMI-GRAMMAR.md for the normative language; the
independent test reference and literal corpus are not runtime dependencies.

The artifact declaration includes all resources. The worker loader's get_data
reads captured bytes, never falling back to ambient installation/client files.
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
CAPABILITY_REVISION = 'kimi-capabilities-2026-10-05.1'
CAPABILITY_SHA256 = '24a308359e40a6a3eb0296fbf7c80c08819c55e96c249985a78905354b0cc668'
CAPABILITY_MAX_BYTES = 65_536
RAW_MAX_UTF8_BYTES = 16_384
JSON_MAX_DEPTH = 16
MODEL_MAX_LENGTH = 256
OPTION_ORDER = ('surface', 'reasoning_effort', 'thinking')
CONTROL_ORDER = ('surface', 'reasoning_effort', 'thinking.type', 'thinking.keep')
_MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*', re.ASCII)
_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', re.ASCII)
_JSON_SCALARS = frozenset(('null', 'true', 'false', 'NaN', 'Infinity', '-Infinity'))
_SURFACES = frozenset(('chat-completions', 'responses', 'messages',
                       'code-chat-completions', 'code-messages'))
_EFFORTS = frozenset(('low', 'high', 'max'))
_THINKING_TYPES = frozenset(('enabled', 'disabled'))
_MESSAGES = MappingProxyType({
    'config_type': 'Kimi provider configuration must be a mapping.',
    'unknown_config': 'Unknown Kimi provider configuration field.',
    'config_value': 'unknown_model_policy must be warn or reject.',
    'spec_type': 'Kimi specification must be a string.',
    'spec_unicode': 'Kimi specification contains prohibited Unicode characters.',
    'spec_too_large': 'Kimi specification exceeds the UTF-8 byte limit.',
    'spec_blank': 'Kimi specification must not be blank.',
    'invalid_json': 'Kimi specification is not valid bounded strict JSON.',
    'duplicate_option': 'Duplicate decoded JSON fields are not allowed.',
    'object_required': 'Structured Kimi specifications must be JSON objects.',
    'missing_model': 'Kimi specification requires an explicit model.',
    'unknown_option': 'Unknown or excluded Kimi model option.',
    'option_type': 'Kimi model option has the wrong JSON type.',
    'empty_thinking': 'Kimi thinking requires at least one of type or keep.',
    'model_identifier': 'Kimi model identifier does not match the bounded ASCII token grammar.',
    'surface_value': 'Kimi surface must be chat-completions, responses, messages, code-chat-completions or code-messages.',
    'effort_value': 'Kimi reasoning_effort must be low, high or max.',
    'thinking_value': 'Kimi thinking.type must be enabled or disabled.',
    'keep_value': 'Kimi thinking.keep must be JSON null or all.',
    'surface_required': 'Kimi controls require an explicit surface.',
    'unknown_model': 'Model identity is not established by the packaged capability review.',
    'unsupported_surface': 'The requested surface is unsupported by the reviewed exact model identity.',
    'unsupported_effort': 'The requested effort is unsupported by the reviewed model and surface.',
    'unsupported_thinking': 'The requested thinking control is unsupported by the reviewed model and surface.',
    'unsupported_keep': 'The requested thinking.keep is unsupported by the reviewed model and surface.',
    'symbolic_model': 'The symbolic model request is preserved; its effective target is not resolved offline.',
    'conflicting_documentation': 'The packaged documentation review contains conflicting evidence for the requested options.',
    'unverified_combination': 'Support for the requested thinking combination is not established by the packaged capability review.',
    'unverified_capabilities': 'Support for some requested options is not established by the packaged capability review.',
})


def _diagnostic(reason: str, *, warning: bool = False) -> Diagnostic:
    # Static messages do not echo raw/configuration values or invent spans.
    return Diagnostic('kimi.' + reason, _MESSAGES[reason], 'warning' if warning else 'error')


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
    """Load the bounded digest-pinned review; missing/corrupt data is a defect.

    The digest binds every profile, incompatibility, default and uncertainty.
    Updating this data requires a reviewed revision, not a network refresh.
    The same loader works in source, wheels and captured provider workers.
    """
    loader = __spec__.loader
    raw = loader.get_data(str(Path(__file__).with_name('kimi_data') / 'capabilities.json'))
    if (type(raw) is not bytes or len(raw) > CAPABILITY_MAX_BYTES
            or hashlib.sha256(raw).hexdigest() != CAPABILITY_SHA256):
        raise RuntimeError('Kimi packaged capability data failed its revision check.')
    table = json.loads(raw)
    if table['revision'] != CAPABILITY_REVISION:
        raise RuntimeError('Kimi packaged capability data has an incompatible revision.')
    return _freeze(table)


# Immutable knowledge only: no request cache or ambient defaults.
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
    # All integer positions are rejected in v1. This rejection-only sentinel
    # avoids dependence on Python's process-wide integer conversion digit limit.
    # It cannot escape in a successful request or description.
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


def _parse(raw_spec: str) -> tuple[str, dict[str, Any]]:
    text = raw_spec.strip(' \t\r\n')
    if not text:
        _invalid('spec_blank')
    # Reserve complete JSON scalars; bare 123 is not a model, but 01 is.
    # Malformed structured input is never retried as a bare identifier.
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


class KimiProvider:
    """API-v1 plugin describing intent, omissions and surface-scoped evidence."""

    __slots__ = ()
    api_version = 1
    provider_id = 'kimi'
    plugin_version = '1.0.0'
    description_schema = 'queuetie.kimi.model.v1'
    grammar_version = GRAMMAR_VERSION
    capability_revision = CAPABILITY_REVISION
    syntax_help = (
        'Use a bare ASCII model token or strict JSON object with required model. '
        'Optional surface is chat-completions, responses, messages, '
        'code-chat-completions or code-messages; controls require an explicit '
        'surface. reasoning_effort accepts low, high or max. thinking is a '
        'nonempty object with optional type (enabled or disabled) and keep '
        '(JSON null or all). These lexical values are not universal capabilities: '
        'the exact model and surface determine reviewed compatibility. No '
        'duplicate or unknown keys, API bodies, credentials or endpoint settings. '
        'Raw UTF-8 limit: 16384 bytes; JSON container depth: 16; model token '
        'length: 256; ASCII letters/digits, dot, underscore and hyphen, beginning '
        'with a letter/digit. Outer whitespace is space/tab/CR/LF only. Raw text '
        'and omissions remain exact; no surface, alias target, default or '
        'missing thinking field is filled in. Known incompatibilities are '
        'rejected without coercion; conflicting or unverified capabilities '
        'remain warnings. Explicit configuration: unknown_model_policy=warn '
        '(default) or reject. This is offline grammar and reviewed-capability '
        'validation, not live availability, account access, an API adapter or '
        'model execution.'
    )
    examples = (
        'kimi-k3',
        '{"model":"kimi-k3","surface":"chat-completions","reasoning_effort":"max"}',
        '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":null}}',
        '{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled","keep":"all"}}',
        '{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled"}}',
        '{"model":"kimi-for-coding","surface":"code-messages","reasoning_effort":"high"}',
        'kimi-future-2099',
    )

    @property
    def configuration_schema(self) -> dict:
        """The only non-secret setting; return fresh strict JSON on access."""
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
            expected_type = dict if key == 'thinking' else str
            if key in request and type(request[key]) is not expected_type:
                _invalid('option_type')
        thinking = request.get('thinking', {})
        if 'thinking' in request:
            if any(key not in ('type', 'keep') for key in thinking):
                _invalid('unknown_option')
            if not thinking:
                _invalid('empty_thinking')
            if 'type' in thinking and type(thinking['type']) is not str:
                _invalid('option_type')
            if 'keep' in thinking and thinking['keep'] is not None and type(thinking['keep']) is not str:
                _invalid('option_type')
            if 'type' in thinking and thinking['type'] not in _THINKING_TYPES:
                _invalid('thinking_value')
            if 'keep' in thinking and thinking['keep'] not in (None, 'all'):
                _invalid('keep_value')
        model = request['model']
        if len(model) > MODEL_MAX_LENGTH or _MODEL.fullmatch(model) is None:
            _invalid('model_identifier')
        surface = request.get('surface')
        if surface is not None and surface not in _SURFACES:
            _invalid('surface_value')
        if 'reasoning_effort' in request and request['reasoning_effort'] not in _EFFORTS:
            _invalid('effort_value')
        if surface is None and ('thinking' in request or 'reasoning_effort' in request):
            _invalid('surface_required')

        # Exact identity AND surface. Never borrow a Chat profile for a different
        # product/protocol, infer model families, or expand a symbolic selector.
        row = _KNOWLEDGE['models'].get(model)
        if row is None and policy == 'reject':
            _invalid('unknown_model')
        profile_id = None if row is None or surface is None else row['surface_profiles'][surface]
        if profile_id is False:
            _invalid('unsupported_surface')
        profile = _KNOWLEDGE['profiles'][profile_id or 'unverified']
        effort_values = profile['effort_values']
        if 'reasoning_effort' in request and effort_values is not None:
            if request['reasoning_effort'] not in effort_values:
                _invalid('unsupported_effort')
        if thinking and profile['thinking_shape'] == 'unsupported':
            _invalid('unsupported_thinking')
        for key, allowed_key, reason in (('type', 'thinking_types', 'unsupported_thinking'),
                                         ('keep', 'keep_values', 'unsupported_keep')):
            allowed = profile[allowed_key]
            if key in thinking and allowed is not None and thinking[key] not in allowed:
                _invalid(reason)

        uncertainties = []
        uncertain_thinking = False
        if profile['thinking_shape'] == 'full-or-conflict' and thinking and len(thinking) != 2:
            uncertainties.append('partial-k27-thinking-documentation-conflict')
            uncertain_thinking = True
        if profile_id == 'k26-chat' and thinking.get('type') == 'disabled' and thinking.get('keep') == 'all':
            uncertainties.append('k26-disabled-with-preserved-history-unverified')
            uncertain_thinking = True
        if row is not None and surface in row['surface_conflicts']:
            uncertainties.append('messages-model-list-and-integration-differ')

        present = [key for key in CONTROL_ORDER[:2] if key in request]
        present.extend('thinking.' + key for key in ('type', 'keep') if key in thinking)
        documented = []
        if profile_id is not None:
            documented.append('surface')
        if 'reasoning_effort' in request and effort_values is not None:
            documented.append('reasoning_effort')
        for key, allowed_key in (('type', 'thinking_types'), ('keep', 'keep_values')):
            if key in thinking and profile[allowed_key] is not None and not uncertain_thinking:
                documented.append('thinking.' + key)
        unverified = [path for path in present if path not in documented]
        diagnostics = []
        if row is None:
            diagnostics.append(_diagnostic('unknown_model', warning=True))
        elif row['symbolic']:
            diagnostics.append(_diagnostic('symbolic_model', warning=True))
        if any(item in uncertainties for item in ('partial-k27-thinking-documentation-conflict',
                                                  'messages-model-list-and-integration-differ')):
            diagnostics.append(_diagnostic('conflicting_documentation', warning=True))
        if 'k26-disabled-with-preserved-history-unverified' in uncertainties:
            diagnostics.append(_diagnostic('unverified_combination', warning=True))
        if unverified:
            diagnostics.append(_diagnostic('unverified_capabilities', warning=True))
        return ModelSpecResult({
            'schema': self.description_schema, 'provider': self.provider_id,
            'raw_spec': raw_spec, 'form': form,
            'requested': {'model': model, **{key: request[key] for key in OPTION_ORDER if key in request}},
            'omitted': [key for key in OPTION_ORDER if key not in request],
            'omitted_paths': [path for path in CONTROL_ORDER if path not in present],
            'documented_defaults': {key: dict(value) for key, value in profile['documented_defaults'].items()},
            'capability_check': {
                'revision': CAPABILITY_REVISION,
                'validation_scope': 'offline-grammar-and-reviewed-capabilities',
                'model_status': 'unknown' if row is None else 'known',
                'identity_kind': 'unverified' if row is None else row['identity_kind'],
                'surface_status': ('unspecified' if surface is None else
                                   'documented' if profile_id is not None else 'unverified'),
                'documented_options': documented, 'unverified_options': unverified,
                'uncertainties': uncertainties,
                'service_verified': False, 'effective_defaults_resolved': False,
                'alias_resolved': False,
            },
        }, tuple(diagnostics))


plugin = KimiProvider()

__all__ = ['KimiProvider', 'plugin']
