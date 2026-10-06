"""Task 21.01 executable specification, not a discoverable DeepSeek provider.

Only fixed review/schema resources are read at import. Interpretation depends on
explicit arguments and revisioned observations, not credentials, clients or the
network. The literal corpus is independent of this reference. Task 21.02 owns the
public runtime implementation and must replay the corpus independently.
"""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
from typing import Any

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'provider_deepseek'
PROFILE = json.loads((FIXTURES / 'contract.json').read_text(encoding='utf-8'))
KNOWLEDGE = json.loads((FIXTURES / 'capabilities.json').read_text(encoding='utf-8'))
DESCRIPTION_SCHEMA = json.loads((FIXTURES / 'description-schema.json').read_text(encoding='utf-8'))
OPTION_ORDER = tuple(PROFILE['optional_keys'])
CONTROL_ORDER = tuple(PROFILE['control_paths'])
MODEL = re.compile(PROFILE['model_pattern'], re.ASCII)
JSON_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', re.ASCII)
JSON_SCALARS = frozenset({'null', 'true', 'false', 'NaN', 'Infinity', '-Infinity'})


class ContractViolation(ValueError):
    """Expected model/config rejection, distinct from an implementation defect."""

    def __init__(self, reason: str, *, kind: str = 'model_spec') -> None:
        self.kind = kind
        self.code = 'deepseek.' + reason
        super().__init__(self.code)


@dataclass(frozen=True)
class Interpretation:
    description: dict[str, Any]
    diagnostic_codes: tuple[str, ...]


def _configuration(config: object) -> str:
    if not isinstance(config, Mapping):
        raise ContractViolation('config_type', kind='provider_config')
    if any(type(key) is not str or key != 'unknown_model_policy' for key in config):
        raise ContractViolation('unknown_config', kind='provider_config')
    value = config.get('unknown_model_policy', 'warn')
    if type(value) is not str or value not in ('warn', 'reject'):
        raise ContractViolation('config_value', kind='provider_config')
    return value


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ContractViolation('duplicate_option')
        result[key] = value
    return result


def _nonfinite(token: str) -> Any:
    raise ContractViolation('invalid_json')


def _float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ContractViolation('invalid_json')
    return value


def _integer(token: str) -> int:
    # V1 has no numeric positions. Keep oversized integers a wrong-type error
    # independent of Python's digit limit. This rejection-only sentinel can
    # never enter an accepted description.
    return 0 if len(token.lstrip('-')) > 10 else int(token)


def _check_depth(text: str) -> None:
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
            if depth > PROFILE['json_max_depth']:
                raise ContractViolation('invalid_json')
        elif char in '}]':
            depth -= 1


def _unicode(value: Any) -> None:
    if type(value) is str:
        if '\x00' in value or any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise ContractViolation('spec_unicode')
    elif type(value) is dict:
        for key, child in value.items():
            _unicode(key)
            _unicode(child)
    elif type(value) is list:
        for child in value:
            _unicode(child)


def _decode(raw: str) -> tuple[str, dict[str, Any]]:
    text = raw.strip(PROFILE['outer_whitespace'])
    if not text:
        raise ContractViolation('spec_blank')
    structured = (text[0] in '{["' or text in JSON_SCALARS
                  or JSON_NUMBER.fullmatch(text) is not None)
    if not structured:
        return 'bare', {'model': text}
    _check_depth(text)
    try:
        request = json.loads(text, object_pairs_hook=_pairs, parse_constant=_nonfinite,
                             parse_float=_float, parse_int=_integer)
    except ContractViolation:
        raise
    except (ValueError, RecursionError) as error:
        raise ContractViolation('invalid_json') from error
    _unicode(request)
    if type(request) is not dict:
        raise ContractViolation('object_required')
    return 'object', request


def interpret_spec(raw_spec: object, *, config: object) -> Interpretation:
    """Check the local selector language and exact-name Chat observations.

    Contradictory controls fail as local intent, not a guessed service rejection.
    Unknown models and documentation gaps retain bounded, explicit uncertainty.
    """
    policy = _configuration(config)
    if type(raw_spec) is not str:
        raise ContractViolation('spec_type')
    _unicode(raw_spec)
    if len(raw_spec.encode('utf-8')) > PROFILE['raw_max_utf8_bytes']:
        raise ContractViolation('spec_too_large')
    form, request = _decode(raw_spec)
    if 'model' not in request:
        raise ContractViolation('missing_model')
    extra = set(request) - {'model', *OPTION_ORDER}
    if extra - set(PROFILE['excluded_options']):
        raise ContractViolation('unknown_option')
    if extra:
        raise ContractViolation('unsupported_option')
    for key in ('model', *OPTION_ORDER):
        if key in request and type(request[key]) is not (dict if key == 'thinking' else str):
            raise ContractViolation('option_type')
    thinking = request.get('thinking', {})
    if 'thinking' in request:
        if set(thinking) - {'type'}:
            raise ContractViolation('unknown_option')
        if 'type' not in thinking:
            raise ContractViolation('missing_thinking_type')
        if type(thinking['type']) is not str:
            raise ContractViolation('option_type')
    model = request['model']
    if len(model) > PROFILE['model_max_ascii_bytes'] or MODEL.fullmatch(model) is None:
        raise ContractViolation('model_identifier')
    if thinking and thinking['type'] not in PROFILE['thinking_types']:
        raise ContractViolation('thinking_value')
    effort = request.get('reasoning_effort')
    if 'reasoning_effort' in request and effort not in PROFILE['effort_values']:
        raise ContractViolation('effort_value')
    if thinking and effort is not None:
        requested_mode = 'disabled' if effort == 'none' else 'enabled'
        if thinking['type'] != requested_mode:
            raise ContractViolation('conflicting_controls')

    row = KNOWLEDGE['models'].get(model)  # Never infer from prefixes or alias labels.
    historical = model in KNOWLEDGE['historical_aliases']
    if row is None and policy == 'reject':
        raise ContractViolation('unknown_model')
    capability = KNOWLEDGE['profiles'][row['profile']] if row else None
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
    warnings = []
    if row and row['identity_kind'] == 'compatibility-alias':
        warnings.append('deepseek.model_alias')
    if historical:
        warnings.append('deepseek.historical_alias')
    if row is None:
        warnings.append('deepseek.unknown_model')
    if capability and (effort in capability['effort_aliases'] or gap):
        warnings.append('deepseek.effort_alias')
    if gap:
        warnings.append('deepseek.documentation_gap')
    if unverified:
        warnings.append('deepseek.unverified_capabilities')
    return Interpretation(description={
        'schema': PROFILE['description_schema'], 'provider': 'deepseek', 'raw_spec': raw_spec,
        'form': form,
        'requested': {'model': model, **{key: deepcopy(request[key]) for key in OPTION_ORDER if key in request}},
        'omitted': [key for key in OPTION_ORDER if key not in request],
        'omitted_paths': [path for path in CONTROL_ORDER if path not in present],
        'documented_defaults': deepcopy(capability['documented_defaults']) if capability else {},
        'capability_check': {
            'revision': KNOWLEDGE['revision'],
            'validation_scope': 'offline-grammar-and-reviewed-capabilities',
            'surface': PROFILE['surface'], 'model_status': 'known' if row else 'unknown',
            'identity_kind': (row['identity_kind'] if row else
                              'historical-alias' if historical else 'unverified'),
            'documented_options': documented, 'unverified_options': unverified,
            'uncertainties': uncertainties, 'service_verified': False,
            'effective_defaults_resolved': False, 'alias_resolved': False,
        },
    }, diagnostic_codes=tuple(warnings))


class DescriptionViolation(ValueError):
    """Description shape or exact request/evidence invariants were violated."""


def _schema_vocabulary(rule: dict[str, Any]) -> None:
    """Fail closed rather than silently ignoring unsupported schema keywords."""
    allowed = {'$schema', '$id', 'title', 'description', 'type', 'const', 'enum', 'properties',
               'required', 'additionalProperties', 'items', 'uniqueItems', 'maxItems',
               'minLength', 'maxLength', 'pattern'}
    if type(rule) is not dict or set(rule) - allowed:
        raise DescriptionViolation('unsupported schema keyword')
    for child in rule.get('properties', {}).values():
        _schema_vocabulary(child)
    if 'items' in rule:
        _schema_vocabulary(rule['items'])


def _validate(value: Any, rule: dict[str, Any], path: str) -> None:
    if 'const' in rule and (type(value) is not type(rule['const']) or value != rule['const']):
        raise DescriptionViolation(path + ': const')
    if 'enum' in rule and not any(type(value) is type(v) and value == v for v in rule['enum']):
        raise DescriptionViolation(path + ': enum')
    types = {'object': dict, 'array': list, 'string': str}
    if 'type' in rule and (rule['type'] not in types or type(value) is not types[rule['type']]):
        raise DescriptionViolation(path + ': type')
    if type(value) is dict:
        props = rule.get('properties', {})
        if not set(rule.get('required', ())) <= set(value):
            raise DescriptionViolation(path + ': missing key')
        if rule.get('additionalProperties') is False and set(value) - set(props):
            raise DescriptionViolation(path + ': extra key')
        for key in value.keys() & props.keys():
            _validate(value[key], props[key], path + '.' + key)
    if type(value) is list:
        if len(value) > rule.get('maxItems', len(value)):
            raise DescriptionViolation(path + ': maxItems')
        if rule.get('uniqueItems') and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
            raise DescriptionViolation(path + ': uniqueItems')
        for index, child in enumerate(value):
            _validate(child, rule['items'], path + '[' + str(index) + ']')
    if type(value) is str:
        if not rule.get('minLength', 0) <= len(value) <= rule.get('maxLength', len(value)):
            raise DescriptionViolation(path + ': length')
        if 'pattern' in rule and re.search(rule['pattern'], value, flags=re.ASCII) is None:
            raise DescriptionViolation(path + ': pattern')


def _schema_check(value: Any, rule: dict[str, Any]) -> None:
    _schema_vocabulary(rule)
    _validate(value, rule, '$')


def validate_description(description: object) -> None:
    """Closed schema plus exact raw, omission, source and capability invariants.

    Relational validation does not construct the literal corpus and is not a
    substitute for independently replaying those expectations in task 21.02.
    """
    _schema_check(description, DESCRIPTION_SCHEMA)
    try:
        expected = interpret_spec(description['raw_spec'], config={}).description
    except ContractViolation as error:
        raise DescriptionViolation('raw_spec: invalid request') from error
    if json.dumps(description, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True, allow_nan=False):
        raise DescriptionViolation('raw, presence or capability relationship mismatch')
