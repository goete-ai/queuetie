"""Task 18.01 executable specification, NOT the production Claude provider.

The independent raw corpus is the contract input for 18.02. Production must not
import this test helper or use it in discovery. Only these controlled fixture
files are read at import; interpretation consumes arguments and captured data.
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

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'provider_claude'
PROFILE = json.loads((FIXTURES / 'contract.json').read_text(encoding='utf-8'))
KNOWLEDGE = json.loads((FIXTURES / 'capabilities.json').read_text(encoding='utf-8'))
DESCRIPTION_SCHEMA = json.loads((FIXTURES / 'description-schema.json').read_text(encoding='utf-8'))
OPTION_ORDER = tuple(PROFILE['optional_keys'])
PATH_ORDER = tuple(PROFILE['option_paths'])
MODEL = re.compile(PROFILE['model_pattern'], re.ASCII)
JSON_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', re.ASCII)
JSON_SCALARS = frozenset({'null', 'true', 'false', 'NaN', 'Infinity', '-Infinity'})


class ContractViolation(ValueError):
    """Expected rejection: mapped to separate public SDK errors by task 18.02."""

    def __init__(self, reason: str, *, kind: str = 'model_spec') -> None:
        self.kind = kind
        self.code = 'claude.' + reason
        super().__init__(self.code)


@dataclass(frozen=True)
class Interpretation:
    description: dict[str, Any]
    diagnostic_codes: tuple[str, ...]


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
    # No accepted integer may exceed 16 decimal digits. A rejection-only sentinel
    # avoids Python's configurable integer-digit limit. It can NEVER be returned
    # in a successful description: every numeric field checks its exact range.
    if len(token.lstrip('-')) > 16:
        return (-1 if token.startswith('-') else 1) * (PROFILE['budget_maximum'] + 1)
    return int(token)


def _configuration(config: object) -> str:
    if not isinstance(config, Mapping):
        raise ContractViolation('config_type', kind='provider_config')
    if any(type(key) is not str or key != 'unknown_model_policy' for key in config):
        raise ContractViolation('unknown_config', kind='provider_config')
    policy = config.get('unknown_model_policy', 'warn')
    if type(policy) is not str or policy not in ('warn', 'reject'):
        raise ContractViolation('config_value', kind='provider_config')
    return policy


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
    if type(request) is not dict:
        raise ContractViolation('object_required')
    return 'object', request


def _thinking(value: dict[str, Any]) -> None:
    if 'type' not in value:
        raise ContractViolation('missing_thinking_type')
    if set(value) - {'type', 'budget_tokens'}:
        raise ContractViolation('unknown_option')
    if type(value['type']) is not str:
        raise ContractViolation('option_type')
    if 'budget_tokens' in value and type(value['budget_tokens']) is not int:
        raise ContractViolation('option_type')
    if value['type'] not in PROFILE['thinking_values']:
        raise ContractViolation('thinking_value')
    if value['type'] == 'enabled' and 'budget_tokens' not in value:
        raise ContractViolation('missing_budget')
    if value['type'] != 'enabled' and 'budget_tokens' in value:
        raise ContractViolation('unexpected_budget')
    if 'budget_tokens' in value and not PROFILE['budget_minimum'] <= value['budget_tokens'] <= PROFILE['budget_maximum']:
        raise ContractViolation('budget_range')


def _paths(request: dict[str, Any]) -> list[str]:
    return [path for path in PATH_ORDER
            if (path == 'effort' and 'effort' in request)
            or (path == 'thinking.type' and 'thinking' in request)
            or (path == 'thinking.budget_tokens' and 'budget_tokens' in request.get('thinking', {}))]


def interpret_spec(raw_spec: object, *, config: object) -> Interpretation:
    """Interpret v1 request data only. No alias expansion, defaults, or execution."""
    policy = _configuration(config)
    if type(raw_spec) is not str:
        raise ContractViolation('spec_type')
    if '\x00' in raw_spec or any(0xD800 <= ord(c) <= 0xDFFF for c in raw_spec):
        raise ContractViolation('spec_unicode')
    if len(raw_spec.encode('utf-8')) > PROFILE['raw_max_utf8_bytes']:
        raise ContractViolation('spec_size')
    form, request = _decode(raw_spec)
    if 'model' not in request:
        raise ContractViolation('missing_model')
    if set(request) - {'model', *OPTION_ORDER}:
        raise ContractViolation('unknown_option')
    if (type(request['model']) is not str
            or ('effort' in request and type(request['effort']) is not str)
            or ('thinking' in request and type(request['thinking']) is not dict)):
        raise ContractViolation('option_type')
    model = request['model']
    if len(model) > PROFILE['model_max_ascii_bytes'] or MODEL.fullmatch(model) is None:
        raise ContractViolation('model_identifier')
    if 'effort' in request and request['effort'] not in PROFILE['effort_values']:
        raise ContractViolation('effort_value')
    if 'thinking' in request:
        _thinking(request['thinking'])
    row = KNOWLEDGE['models'].get(model)  # Exact only, including any suffix/case.
    if row is None and policy == 'reject':
        raise ContractViolation('unknown_model')
    present = _paths(request)
    documented: list[str] = []
    if row is not None:
        if 'effort' in request and row['effort_values'] is not None:
            if request['effort'] not in row['effort_values']:
                raise ContractViolation('unsupported_effort')
            documented.append('effort')
        if 'thinking' in request and row['thinking_types'] is not None:
            if request['thinking']['type'] not in row['thinking_types']:
                raise ContractViolation('unsupported_thinking')
            documented.append('thinking.type')
        for restriction in row['forbidden_combinations']:
            if (request.get('thinking', {}).get('type') == restriction['thinking_type']
                    and request.get('effort') in restriction['effort_values']):
                raise ContractViolation('unsupported_combination')
    # A numeric budget also needs execution context (max_tokens, transport,
    # interleaving); a valid local minimum never proves its service legality.
    unverified = [path for path in present if path not in documented]
    warnings: list[str] = []
    if row is None:
        warnings.append('claude.unknown_model')
    elif row['symbolic']:
        warnings.append('claude.symbolic_model')
    if unverified:
        warnings.append('claude.unverified_capabilities')
    if row and request.get('thinking', {}).get('type') in row['deprecated_thinking_types']:
        warnings.append('claude.deprecated_thinking')
    return Interpretation(description={
        'schema': PROFILE['description_schema'], 'provider': 'claude',
        'raw_spec': raw_spec, 'form': form,
        'requested': {'model': model, **{key: deepcopy(request[key]) for key in OPTION_ORDER if key in request}},
        'omitted': [key for key in OPTION_ORDER if key not in request],
        'documented_defaults': {} if row is None else deepcopy(row['documented_defaults']),
        'capability_check': {
            'revision': KNOWLEDGE['revision'],
            'validation_scope': 'offline-grammar-and-reviewed-capabilities',
            'model_status': 'known' if row is not None else 'unknown',
            'identity_kind': row['identity_kind'] if row else 'unverified',
            'documented_options': documented, 'unverified_options': unverified,
            'service_verified': False, 'effective_defaults_resolved': False, 'alias_resolved': False,
        },
    }, diagnostic_codes=tuple(warnings))


class DescriptionViolation(ValueError):
    """Invalid description shape, unsafe claim, or relational inconsistency."""


def _schema_vocabulary(rule: dict[str, Any]) -> None:
    """Fail closed, including unused oneOf/not branches; not a generic validator."""
    allowed = {'$schema', '$id', 'title', 'description', 'type', 'const', 'enum',
               'properties', 'required', 'additionalProperties', 'items',
               'uniqueItems', 'maxItems', 'minLength', 'maxLength', 'pattern',
               'minimum', 'maximum', 'oneOf', 'not'}
    if type(rule) is not dict or set(rule) - allowed:
        raise DescriptionViolation('unsupported schema keyword')
    for child in rule.get('properties', {}).values():
        _schema_vocabulary(child)
    for child in rule.get('oneOf', []):
        _schema_vocabulary(child)
    for key in ('not', 'items'):
        if key in rule:
            _schema_vocabulary(rule[key])


def _validate(value: Any, rule: dict[str, Any], path: str) -> None:
    if 'const' in rule and (type(value) is not type(rule['const']) or value != rule['const']):
        raise DescriptionViolation(path + ': const')
    if 'enum' in rule and not any(type(value) is type(v) and value == v for v in rule['enum']):
        raise DescriptionViolation(path + ': enum')
    types = {'object': dict, 'array': list, 'string': str, 'integer': int}
    if 'type' in rule and (rule['type'] not in types or type(value) is not types[rule['type']]):
        raise DescriptionViolation(path + ': type')
    if 'oneOf' in rule:
        matches = 0
        for branch in rule['oneOf']:
            try:
                _validate(value, branch, path)
            except DescriptionViolation:
                continue
            matches += 1
        if matches != 1:
            raise DescriptionViolation(path + ': oneOf')
    if 'not' in rule:
        try:
            _validate(value, rule['not'], path)
        except DescriptionViolation:
            pass
        else:
            raise DescriptionViolation(path + ': not')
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
        for i, item in enumerate(value):
            _validate(item, rule['items'], path + '[' + str(i) + ']')
    if type(value) is str:
        if not rule.get('minLength', 0) <= len(value) <= rule.get('maxLength', len(value)):
            raise DescriptionViolation(path + ': length')
        if 'pattern' in rule and re.search(rule['pattern'], value, flags=re.ASCII) is None:
            raise DescriptionViolation(path + ': pattern')
    if type(value) is int and not rule.get('minimum', value) <= value <= rule.get('maximum', value):
        raise DescriptionViolation(path + ': integer range')


def _schema_check(value: Any, rule: dict[str, Any]) -> None:
    """Only the explicit schema vocabulary above is implemented, by design."""
    _schema_vocabulary(rule)
    _validate(value, rule, '$')


def validate_description(description: object) -> None:
    """Closed schema plus exact raw, presence, partition and evidence invariants."""
    _schema_check(description, DESCRIPTION_SCHEMA)
    raw = description['raw_spec']
    if ('\x00' in raw or any(0xD800 <= ord(c) <= 0xDFFF for c in raw)
            or len(raw.encode('utf-8')) > PROFILE['raw_max_utf8_bytes']):
        raise DescriptionViolation('raw_spec: Unicode/UTF-8 boundary')
    try:
        form, requested = _decode(raw)
    except ContractViolation as error:
        raise DescriptionViolation('raw_spec: invalid input') from error
    if form != description['form'] or requested != description['requested']:
        raise DescriptionViolation('raw_spec: exact form and decoded request required')
    if description['omitted'] != [k for k in OPTION_ORDER if k not in requested]:
        raise DescriptionViolation('omitted: ordered exact complement required')
    present = _paths(requested)
    cap = description['capability_check']
    documented, unverified = cap['documented_options'], cap['unverified_options']
    if (set(documented) & set(unverified) or set(documented + unverified) != set(present)
            or documented != [p for p in PATH_ORDER if p in documented]
            or unverified != [p for p in PATH_ORDER if p in unverified]):
        raise DescriptionViolation('capability_check: ordered partition required')
    row = KNOWLEDGE['models'].get(requested['model'])
    if cap['revision'] != KNOWLEDGE['revision']:
        raise DescriptionViolation('capability_check: wrong evidence revision')
    if cap['model_status'] != ('unknown' if row is None else 'known'):
        raise DescriptionViolation('capability_check: wrong model status')
    if cap['identity_kind'] != ('unverified' if row is None else row['identity_kind']):
        raise DescriptionViolation('capability_check: wrong identity kind')
    if description['documented_defaults'] != ({} if row is None else row['documented_defaults']):
        raise DescriptionViolation('documented_defaults: wrong evidence')
    expected_documented = []
    if row is not None:
        for path, vocabulary, value in (
            ('effort', row['effort_values'], requested.get('effort')),
            ('thinking.type', row['thinking_types'], requested.get('thinking', {}).get('type')),
        ):
            if path in present and vocabulary is not None:
                if value not in vocabulary:
                    raise DescriptionViolation('known unsupported option')
                expected_documented.append(path)
        for restriction in row['forbidden_combinations']:
            if (requested.get('thinking', {}).get('type') == restriction['thinking_type']
                    and requested.get('effort') in restriction['effort_values']):
                raise DescriptionViolation('known unsupported combination')
    if documented != expected_documented:
        raise DescriptionViolation('capability_check: unsupported capability claim')
