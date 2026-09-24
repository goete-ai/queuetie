"""Provider-facing strict JSON API, shared with provider-free core configuration.

Public imports and object identities remain shared; implementation is in
strict_json so ordinary tracking never needs to import a provider module.
"""
from .strict_json import (RESULT_MAX_BYTES, DESCRIPTION_MAX_DEPTH, MESSAGE_MAX_DEPTH,
                          INTEGER_MAX_DIGITS, ResultBoundaryError, validate_text,
                          encode_json_object, decode_json_object)

__all__ = ['RESULT_MAX_BYTES', 'DESCRIPTION_MAX_DEPTH', 'MESSAGE_MAX_DEPTH', 'INTEGER_MAX_DIGITS', 'ResultBoundaryError', 'validate_text', 'encode_json_object', 'decode_json_object']
