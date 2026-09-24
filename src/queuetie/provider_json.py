"""Bounded, strict JSON data boundary; no provider imports or object coercion.

Only exact built-in JSON types are inspected. The size budget counts canonical
ASCII JSON bytes (including escapes and punctuation), not Python object size.
This is data validation, not a worker, memory sandbox or streaming pipe reader.
"""
from __future__ import annotations

import json
import math

RESULT_MAX_BYTES = 1_048_576
DESCRIPTION_MAX_DEPTH = 32
MESSAGE_MAX_DEPTH = 36  # Description plus the fixed reply/envelope containers.
INTEGER_MAX_DIGITS = 640  # Independent of CPython's configurable conversion cap.
_INTEGER_LIMIT = 10 ** INTEGER_MAX_DIGITS


class ResultBoundaryError(ValueError):
    """Stable defect code with a fixed, terminal-safe message, never input text."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _fail(code: str, message: str) -> None:
    raise ResultBoundaryError(code, message)


def _limits(max_bytes: int, max_depth: int) -> None:
    if type(max_bytes) is not int or not 1 <= max_bytes <= RESULT_MAX_BYTES:
        raise ValueError('max_bytes must be an integer from 1 through RESULT_MAX_BYTES')
    if type(max_depth) is not int or not 1 <= max_depth <= MESSAGE_MAX_DEPTH:
        raise ValueError('max_depth must be an integer from 1 through MESSAGE_MAX_DEPTH')


def validate_text(value: object, *, maximum: int = RESULT_MAX_BYTES,
                  nonempty: bool = False) -> str:
    """Check Unicode scalars and a decoded UTF-8 budget; retain controls as data."""
    if type(value) is not str:
        _fail('invalid_text', 'text must be a built-in Unicode string')
    if nonempty and not value:
        _fail('invalid_text', 'text must not be empty')
    if len(value) > maximum:
        _fail('text_too_large', 'text exceeds the decoded UTF-8 limit')
    try:
        encoded = value.encode('utf-8')
    except UnicodeError as error:
        raise ResultBoundaryError('invalid_unicode', 'text contains a non-scalar Unicode value') from error
    if len(encoded) > maximum:
        _fail('text_too_large', 'text exceeds the decoded UTF-8 limit')
    return value


def encode_json_object(value: object, *, max_bytes: int = RESULT_MAX_BYTES,
                       max_depth: int = DESCRIPTION_MAX_DEPTH) -> bytes:
    """Validate and detach an object as deterministic strict ASCII JSON bytes.

    Root container depth is one. Lists/dicts increment depth; scalars do not.
    Shared noncyclic containers are permitted and serialized independently.
    Nothing invokes a default encoder, __iter__, __repr__ or conversion hook on
    unsupported objects/subclasses. Work on repeated containers is budgeted too.
    """
    _limits(max_bytes, max_depth)
    if type(value) is not dict:
        _fail('object_required', 'the JSON root must be a built-in object')
    output = bytearray()
    active: set[int] = set()

    def emit(token: str) -> None:
        if len(token) > max_bytes - len(output):
            _fail('json_too_large', 'canonical JSON exceeds the byte limit')
        output.extend(token.encode('ascii'))

    def text(item: str) -> None:
        if len(item) > max_bytes - len(output):
            _fail('json_too_large', 'canonical JSON exceeds the byte limit')
        validate_text(item)
        emit(json.dumps(item, ensure_ascii=True))

    def visit(item: object, depth: int) -> None:
        kind = type(item)
        if kind in (dict, list):
            if depth > max_depth:
                _fail('json_too_deep', 'JSON exceeds the container depth limit')
            if id(item) in active:
                _fail('cyclic_json', 'cyclic containers are not JSON values')
            # Each member needs at least a value byte; check before sorting keys.
            if len(item) > max_bytes - len(output):
                _fail('json_too_large', 'canonical JSON exceeds the byte limit')
            active.add(id(item))
            try:
                if kind is dict:
                    if any(type(key) is not str for key in item):
                        _fail('invalid_json_key', 'JSON object keys must be built-in strings')
                    # Bound key work before sorting: comparisons must not scan
                    # arbitrarily long common prefixes outside the byte budget.
                    key_bytes = 2
                    for key in item:
                        key_bytes += len(key) + 4  # Quotes, colon and minimal value.
                        if key_bytes > max_bytes - len(output):
                            _fail('json_too_large', 'canonical JSON exceeds the byte limit')
                    emit('{')
                    for index, key in enumerate(sorted(item)):
                        if index:
                            emit(',')
                        text(key)
                        emit(':')
                        visit(item[key], depth + 1)
                    emit('}')
                else:
                    emit('[')
                    for index, child in enumerate(item):
                        if index:
                            emit(',')
                        visit(child, depth + 1)
                    emit(']')
            finally:
                active.remove(id(item))
        elif item is None:
            emit('null')
        elif kind is bool:
            emit('true' if item else 'false')
        elif kind is str:
            text(item)
        elif kind is int:
            if not -_INTEGER_LIMIT < item < _INTEGER_LIMIT:
                _fail('number_too_large', 'integer exceeds the decimal digit limit')
            emit(str(item))
        elif kind is float:
            if not math.isfinite(item):
                _fail('non_finite_number', 'JSON numbers must be finite')
            emit(json.dumps(item, allow_nan=False))
        else:
            _fail('invalid_json_type', 'value is not an exact built-in JSON type')

    visit(value, 1)
    return bytes(output)


def decode_json_object(payload: object, *, max_bytes: int = RESULT_MAX_BYTES,
                       max_depth: int = DESCRIPTION_MAX_DEPTH) -> dict:
    """Decode one bounded UTF-8 object, rejecting duplicates at every depth.

    Bound wire size and lexical depth before stdlib decoding. UTF-16/32, BOM,
    trailing documents, NaN/Infinity, float overflow, surrogate escapes and
    oversized canonical encodings are not accepted. Whitespace is wire-budgeted.
    """
    _limits(max_bytes, max_depth)
    if type(payload) is not bytes:
        _fail('invalid_wire_type', 'JSON transport must be built-in UTF-8 bytes')
    if len(payload) > max_bytes:
        _fail('json_too_large', 'JSON transport exceeds the byte limit')
    try:
        text = payload.decode('utf-8')
    except UnicodeError as error:
        raise ResultBoundaryError('invalid_unicode', 'JSON transport is not valid UTF-8') from error
    depth, quoted, escaped = 0, False, False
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
        elif char in '[{':
            depth += 1
            if depth > max_depth:
                _fail('json_too_deep', 'JSON transport exceeds the container depth limit')
        elif char in ']}':
            depth -= 1

    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                _fail('duplicate_json_key', 'JSON object contains a repeated decoded key')
            result[key] = value
        return result

    def integer(token):
        if len(token.lstrip('-')) > INTEGER_MAX_DIGITS:
            _fail('number_too_large', 'integer exceeds the decimal digit limit')
        return int(token)

    def constant(_token):
        _fail('non_finite_number', 'JSON numbers must be finite')

    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_constant=constant,
                           parse_int=integer)
    except ResultBoundaryError:
        raise
    except (ValueError, RecursionError) as error:
        raise ResultBoundaryError('invalid_json', 'transport is not one valid JSON document') from error
    encode_json_object(value, max_bytes=max_bytes, max_depth=max_depth)
    return value


__all__ = ['RESULT_MAX_BYTES', 'DESCRIPTION_MAX_DEPTH', 'MESSAGE_MAX_DEPTH',
           'INTEGER_MAX_DIGITS', 'ResultBoundaryError', 'validate_text',
           'encode_json_object', 'decode_json_object']
