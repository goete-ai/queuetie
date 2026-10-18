"""Independent executable reference for the task-17.01 specification, NOT a plugin.

The future provider must replay the shared raw fixtures through the real SDK and
worker, not import this helper. Only controlled contract data is read at import;
interpret_spec consumes its arguments and already-loaded data without I/O. No
Codex configuration, credentials, model defaults or external SDK are consulted.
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

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'provider_codex'
PROFILE = json.loads((FIXTURES / 'contract.json').read_text(encoding='utf-8'))
KNOWLEDGE = json.loads((FIXTURES / 'capabilities.json').read_text(encoding='utf-8'))
DESCRIPTION_SCHEMA = json.loads((FIXTURES / 'description-schema.json').read_text(encoding='utf-8'))
OPTION_ORDER = tuple(PROFILE['optional_keys'])
MODEL = re.compile(PROFILE['model_pattern'], re.ASCII)
EFFORT = re.compile(PROFILE['effort_pattern'], re.ASCII)
JSON_NUMBER = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?', re.ASCII)
JSON_SCALARS = frozenset({'null', 'true', 'false', 'NaN', 'Infinity', '-Infinity'})
API_LEVEL_EFFORTS = frozenset(KNOWLEDGE['effort_layers']['api_reasoning_effort']['values'])


class ContractViolation(ValueError):
    """Expected classification; the real provider maps kind to the v1 SDK error."""

    def __init__(self, reason: str, *, kind: str = 'model_spec') -> None:
        self.kind = kind
        self.code = 'codex.' + reason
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


def _nonfinite(value: str) -> Any:
    raise ContractViolation('invalid_json')


def _float(value: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ContractViolation('invalid_json')
    return result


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
    """Bound containers independently of Python recursion settings, not JSON values."""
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
    # JSON scalar/number lookalikes are reserved, not ambiguous model aliases.
    # A numeric model identifier is still representable inside an object.
    structured = (text[0] in '{["' or text in JSON_SCALARS
                  or JSON_NUMBER.fullmatch(text) is not None)
    if not structured:
        return 'bare', {'model': text}
    _check_depth(text)
    # Integers can never occur in a valid request. A numeric sentinel avoids
    # interpreter-specific integer-digit limits changing their rejection class.
    try:
        request = json.loads(text, object_pairs_hook=_pairs,
                             parse_constant=_nonfinite, parse_float=_float,
                             parse_int=lambda token: 0)
    except ContractViolation:
        raise
    except (ValueError, RecursionError) as error:
        raise ContractViolation('invalid_json') from error
    if type(request) is not dict:
        raise ContractViolation('object_required')
    return 'object', request


def effort_evidence(row: Mapping[str, Any], effort: str) -> str:
    """Classify one effort from the separate evidence layers, not derived lists.

    Codex-advertised support wins. A documented Codex incompatibility rejects.
    An exhaustive API list speaks only for API-level reasoning.effort values, so
    it can neither establish nor exclude a client-level setting such as ultra.
    """
    if row['codex_effort_values'] is not None and effort in row['codex_effort_values']:
        return 'documented'
    if effort in row['codex_unsupported_effort_values']:
        return 'unsupported'
    if row['api_effort_values'] is not None and effort in API_LEVEL_EFFORTS:
        return 'documented' if effort in row['api_effort_values'] else 'unsupported'
    return 'unverified'


def interpret_spec(raw_spec: object, *, config: object) -> Interpretation:
    """Classify one request using grammar v1 and the bounded reviewed table.

    This is a test-only reference. It does not implement the plugin protocol,
    resolve aliases, generate commands, run providers, or authorize execution.
    """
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
    if any(key not in ('model', *OPTION_ORDER) for key in request):
        raise ContractViolation('unknown_option')
    if any(type(value) is not str for value in request.values()):
        raise ContractViolation('option_type')
    model = request['model']
    if len(model) > PROFILE['model_max_ascii_bytes'] or MODEL.fullmatch(model) is None:
        raise ContractViolation('model_identifier')
    if 'model_reasoning_effort' in request and EFFORT.fullmatch(request['model_reasoning_effort']) is None:
        raise ContractViolation('effort_syntax')
    if 'model_reasoning_summary' in request and request['model_reasoning_summary'] not in PROFILE['summary_values']:
        raise ContractViolation('summary_value')
    if 'model_verbosity' in request and request['model_verbosity'] not in PROFILE['verbosity_values']:
        raise ContractViolation('verbosity_value')
    row = KNOWLEDGE['models'].get(model)  # Never prefix, substring, case-fold or snapshot inference.
    if row is None and policy == 'reject':
        raise ContractViolation('unknown_model')
    present = [key for key in OPTION_ORDER if key in request]
    documented: list[str] = []
    if 'model_reasoning_effort' in present and row is not None:
        evidence = effort_evidence(row, request['model_reasoning_effort'])
        if evidence == 'unsupported':
            raise ContractViolation('unsupported_effort')
        if evidence == 'documented':
            documented.append('model_reasoning_effort')
    # No exhaustive per-model summary/verbosity matrix was established at this
    # revision. Neither generic config syntax nor missing facts imply support.
    unverified = [key for key in present if key not in documented]
    warnings: list[str] = []
    if row is None:
        warnings.append('codex.unknown_model')
    if unverified:
        warnings.append('codex.unverified_capabilities')
    return Interpretation(description={
        'schema': PROFILE['description_schema'], 'provider': 'codex', 'raw_spec': raw_spec,
        'form': form, 'requested': {'model': model, **{key: request[key] for key in present}},
        'omitted': [key for key in OPTION_ORDER if key not in request],
        'documented_defaults': {} if row is None else deepcopy(row['documented_defaults']),
        'capability_check': {
            'revision': KNOWLEDGE['revision'], 'model_status': 'known' if row else 'unknown',
            'identity_kind': row['identity_kind'] if row else 'unverified',
            'documented_options': documented, 'unverified_options': unverified,
            'service_verified': False, 'effective_defaults_resolved': False,
        },
    }, diagnostic_codes=tuple(warnings))


class DescriptionViolation(ValueError):
    """The versioned description's shape or relational invariants are invalid."""


def _schema_check(value: Any, rule: dict[str, Any], path: str = '$') -> None:
    """Validate the small, explicit vocabulary used by our fixture JSON Schema.

    This is NOT a general JSON Schema library. Unsupported validation keywords
    fail rather than silently passing; source/runtime never depends on it.
    """
    allowed = {'$schema', '$id', 'title', 'description', 'type', 'const', 'enum',
               'properties', 'required', 'additionalProperties', 'items',
               'uniqueItems', 'maxItems', 'minLength', 'maxLength', 'pattern'}
    if set(rule) - allowed:
        raise DescriptionViolation(path + ': unsupported schema keyword')
    if 'const' in rule and (type(value) is not type(rule['const']) or value != rule['const']):
        raise DescriptionViolation(path + ': const')
    if 'enum' in rule and not any(type(value) is type(item) and value == item for item in rule['enum']):
        raise DescriptionViolation(path + ': enum')
    types = {'object': dict, 'array': list, 'string': str}
    if 'type' in rule:
        if rule['type'] not in types or type(value) is not types[rule['type']]:
            raise DescriptionViolation(path + ': type')
    if type(value) is dict:
        props = rule.get('properties', {})
        if not set(rule.get('required', ())) <= set(value):
            raise DescriptionViolation(path + ': missing key')
        if rule.get('additionalProperties') is False and set(value) - set(props):
            raise DescriptionViolation(path + ': extra key')
        for key in value.keys() & props.keys():
            _schema_check(value[key], props[key], path + '.' + key)
    if type(value) is list:
        if len(value) > rule.get('maxItems', len(value)):
            raise DescriptionViolation(path + ': maxItems')
        if rule.get('uniqueItems') and len({json.dumps(item, sort_keys=True) for item in value}) != len(value):
            raise DescriptionViolation(path + ': uniqueItems')
        for i, item in enumerate(value):
            _schema_check(item, rule['items'], path + '[' + str(i) + ']')
    if type(value) is str:
        if not rule.get('minLength', 0) <= len(value) <= rule.get('maxLength', len(value)):
            raise DescriptionViolation(path + ': length')
        if 'pattern' in rule and re.search(rule['pattern'], value, flags=re.ASCII) is None:
            raise DescriptionViolation(path + ': pattern')


def validate_description(description: object) -> None:
    """Schema plus documented cross-field constraints, independent of parsing."""
    _schema_check(description, DESCRIPTION_SCHEMA)
    raw = description['raw_spec']
    if '\x00' in raw or any(0xD800 <= ord(c) <= 0xDFFF for c in raw) or len(raw.encode('utf-8')) > PROFILE['raw_max_utf8_bytes']:
        raise DescriptionViolation('raw_spec: Unicode/UTF-8 boundary')
    present = [key for key in OPTION_ORDER if key in description['requested']]
    if description['omitted'] != [key for key in OPTION_ORDER if key not in present]:
        raise DescriptionViolation('omitted: exact ordered complement required')
    if description['form'] == 'bare' and present:
        raise DescriptionViolation('bare form: no optional controls')
    cap = description['capability_check']
    documented, unverified = cap['documented_options'], cap['unverified_options']
    if (set(documented) & set(unverified) or set(documented + unverified) != set(present)
            or documented != [key for key in OPTION_ORDER if key in documented]
            or unverified != [key for key in OPTION_ORDER if key in unverified]):
        raise DescriptionViolation('capability_check: ordered partition required')
    if cap['model_status'] == 'unknown':
        if cap['identity_kind'] != 'unverified' or documented or description['documented_defaults']:
            raise DescriptionViolation('unknown model: capability or default claim')
    elif cap['identity_kind'] == 'unverified':
        raise DescriptionViolation('known model: identity kind required')
