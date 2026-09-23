"""Test-only reference for the 13.01 native override contract (not a runtime parser).

Future catalogue tests should apply the shared fixture corpus to the real parser.
This independent reference makes expected structure and wire representations
executable now, without prematurely adding 13.02 or any provider loading to src/.
It validates only the new field; existing scheduling fields retain their own rules.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
from typing import Any

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'model_overrides'
PROFILE = json.loads((FIXTURES / 'contract.json').read_text(encoding='utf-8'))
BLANK_CODEPOINTS = frozenset(
    point for first, last in PROFILE['blank_codepoint_ranges']
    for point in range(first, last + 1)
)
PROVIDER = re.compile(PROFILE['provider_pattern'], re.ASCII)


class ContractViolation(ValueError):
    """Fixture classification, not a newly promised CLI error-code family."""

    def __init__(self, reason: str, field: str | None = None):
        self.reason, self.field = reason, field
        super().__init__(reason + (': ' + field if field is not None else ''))


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractViolation('duplicate_key', key)
        result[key] = value
    return result


def _constant(value: str) -> Any:
    raise ContractViolation('nonfinite_json')


def _float(value: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ContractViolation('nonfinite_json')
    return result


def decode_metadata(text: str) -> dict[str, Any]:
    """Decode strict fixture JSON, retaining duplicates/malformed input as errors."""
    try:
        value = json.loads(text, object_pairs_hook=_object,
                           parse_constant=_constant, parse_float=_float)
    except json.JSONDecodeError as error:
        raise ContractViolation('invalid_json') from error
    if not isinstance(value, dict):
        raise ContractViolation('metadata_type')
    return value


def inspect_override(metadata: dict[str, Any]) -> dict[str, str] | None:
    """Validate the override and return its detached, raw inspection projection."""
    if 'model_override' not in metadata:
        return None
    value = metadata['model_override']
    if not isinstance(value, dict):
        raise ContractViolation('override_type', 'model_override')
    if set(value) != set(PROFILE['required_pair_keys']):
        raise ContractViolation('override_keys', 'model_override')
    provider, spec = value['provider'], value['spec']
    if not isinstance(provider, str):
        raise ContractViolation('provider_type', 'model_override.provider')
    if PROVIDER.fullmatch(provider) is None:
        raise ContractViolation('provider_identifier', 'model_override.provider')
    if not isinstance(spec, str):
        raise ContractViolation('spec_type', 'model_override.spec')
    if any(ord(char) == 0 or 0xD800 <= ord(char) <= 0xDFFF for char in spec):
        raise ContractViolation('spec_codepoint', 'model_override.spec')
    if not spec or all(ord(char) in BLANK_CODEPOINTS for char in spec):
        raise ContractViolation('spec_blank', 'model_override.spec')
    if len(spec.encode('utf-8')) > PROFILE['spec_max_utf8_bytes']:
        raise ContractViolation('spec_size', 'model_override.spec')
    return {'provider': provider, 'spec': spec}


def comment_for(metadata: dict[str, Any]) -> str:
    """Contract example for safe single-line metadata, not a source-span editor."""
    inspect_override(metadata)
    encoded = json.dumps(metadata, ensure_ascii=True, allow_nan=False)
    encoded = encoded.replace('<', r'\u003c').replace('>', r'\u003e')
    return '<!-- task: ' + encoded + ' -->'


def unit_summary(overrides: list[dict[str, str] | None]) -> dict[str, Any]:
    """Contract-only aggregation: exact pairs, no resolution/inheritance/ranking.

    The list represents all live members of a nonempty unit, including completed
    members. Existing units are nonempty; an empty caller list is an error.
    """
    if not overrides:
        raise ValueError('a work unit must have at least one member')
    pairs = {(value['provider'], value['spec']) for value in overrides if value is not None}
    if not pairs:
        return {'status': 'delegate', 'model_override': None}
    if len(pairs) > 1:
        return {'status': 'conflict', 'model_override': None}
    if any(value is None for value in overrides):
        return {'status': 'mixed', 'model_override': None}
    provider, spec = next(iter(pairs))
    return {'status': 'uniform', 'model_override': {'provider': provider, 'spec': spec}}
