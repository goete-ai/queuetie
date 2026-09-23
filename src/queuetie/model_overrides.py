"""Provider-independent structural contract for native model requests.

This module deliberately does not discover/import providers or interpret specs.
A specification is authoritative Unicode data, never an instruction to execute.
"""
from __future__ import annotations

import re

from .errors import TaskError, require

PROVIDER_PATTERN = r'[a-z][a-z0-9_-]{0,63}'
PROVIDER = re.compile(PROVIDER_PATTERN, re.ASCII)
SPEC_MAX_UTF8_BYTES = 16_384
# Frozen by queuetie.model-override.v1, independent of Python's Unicode tables.
BLANK_CODEPOINTS = frozenset(
    (*range(0x09, 0x0E), *range(0x1C, 0x21), 0x85, 0xA0, 0x1680,
     *range(0x2000, 0x200B), 0x2028, 0x2029, 0x202F, 0x205F, 0x3000)
)


def validate_model_override(value: object, *, name: str = 'model_override') -> None:
    """Reject invalid pairs without coercing, normalizing or mutating the input.

    Absence is the enclosing metadata object's responsibility. In particular,
    passing None is an error, not a request to delegate or clear a stored pair.
    Diagnostics identify the field without echoing arbitrary specification text.
    """
    require(isinstance(value, dict), f'{name}: must be an object with provider and spec')
    require(set(value) == {'provider', 'spec'},
            f'{name}: must contain exactly provider and spec')
    provider, spec = value['provider'], value['spec']
    require(isinstance(provider, str) and PROVIDER.fullmatch(provider) is not None,
            f'{name}.provider: must match {PROVIDER_PATTERN}')
    require(isinstance(spec, str), f'{name}.spec: must be a Unicode string')
    require('\x00' not in spec, f'{name}.spec: NUL is not permitted')
    # Every scalar occupies at least one UTF-8 byte. Reject definitely oversized
    # strings before allocating an encoding; the actual limit is bytes, not chars.
    require(len(spec) <= SPEC_MAX_UTF8_BYTES,
            f'{name}.spec: exceeds {SPEC_MAX_UTF8_BYTES} decoded UTF-8 bytes')
    try:
        size = len(spec.encode('utf-8'))
    except UnicodeError as error:
        raise TaskError(f'{name}.spec: must contain Unicode scalar values (no surrogates)') from error
    require(size <= SPEC_MAX_UTF8_BYTES,
            f'{name}.spec: exceeds {SPEC_MAX_UTF8_BYTES} decoded UTF-8 bytes')
    require(any(ord(char) not in BLANK_CODEPOINTS for char in spec),
            f'{name}.spec: must not be empty or contain only frozen blank characters')
