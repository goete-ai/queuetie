"""Version-one model-result reply codec, not a worker launcher or pipe reader.

Decode one already byte-bounded message and bind it to the caller's captured raw
request and correlation token. A later worker service owns stream framing, reads,
handshake, trust, import/call execution, timeouts and process cleanup.
"""
from __future__ import annotations

import re

from .provider_api import Diagnostic
from .provider_contract import PluginIdentity
from .provider_json import (ResultBoundaryError, MESSAGE_MAX_DEPTH,
                            decode_json_object, encode_json_object)
from .provider_results import (DIAGNOSTIC_MAX_COUNT, ModelResolution, _identity, _request)

WORKER_PROTOCOL_VERSION = 1
REQUEST_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', re.ASCII)


def _bad() -> None:
    raise ResultBoundaryError('invalid_worker_message', 'worker reply violates the versioned result contract')


def _keys(value: object, expected: set[str]) -> None:
    if type(value) is not dict or set(value) != expected:
        _bad()


def _request_id(value: object) -> str:
    if type(value) is not str or REQUEST_ID.fullmatch(value) is None:
        raise ValueError('request_id must be a bounded ASCII correlation token')
    return value


def encode_worker_reply(result: ModelResolution, *, request_id: str) -> bytes:
    """Encode a worker result; host-only delegation/availability cannot be forged."""
    token = _request_id(request_id)
    if type(result) is not ModelResolution:
        raise TypeError('expected a validated ModelResolution')
    if result.status not in ('valid', 'invalid', 'plugin_error'):
        _bad()
    return encode_json_object({'protocol_version': WORKER_PROTOCOL_VERSION,
                               'kind': 'model_resolution', 'request_id': token,
                               'data': result.to_dict()}, max_depth=MESSAGE_MAX_DEPTH)


def decode_worker_reply(payload: bytes, *, request_id: str, model_override: dict,
                        expected_plugin: PluginIdentity | None = None) -> ModelResolution:
    """Reject malformed/unbound replies rather than returning partial content.

    Exact keys and primitive types are required at every protocol layer. Duplicate
    keys (including differently escaped equal keys) fail before conversion to a
    dict. Expected caller input is checked independently of the untrusted message.
    ``expected_plugin`` optionally binds a previously captured full SDK identity;
    discovery artifact/configuration fingerprints remain a later service concern.
    """
    token = _request_id(request_id)
    request = _request(model_override)
    if request is None:
        raise ValueError('worker replies require an explicit model request')
    model_override = {'provider': request[0], 'spec': request[1]}
    if expected_plugin is not None:
        expected_plugin = _identity(expected_plugin, request[0])
    reply = decode_json_object(payload, max_depth=MESSAGE_MAX_DEPTH)
    _keys(reply, {'protocol_version', 'kind', 'request_id', 'data'})
    if (type(reply['protocol_version']) is not int or reply['protocol_version'] != WORKER_PROTOCOL_VERSION
            or reply['kind'] != 'model_resolution' or reply['request_id'] != token):
        _bad()
    data = reply['data']
    _keys(data, {'model_override', 'model_resolution'})
    value = data['model_resolution']
    _keys(value, {'status', 'reason', 'validation_scope', 'plugin', 'description_schema',
                  'description', 'diagnostics'})
    if value['validation_scope'] != 'local' or value['status'] not in ('valid', 'invalid', 'plugin_error'):
        _bad()
    identity = None
    plugin = value['plugin']
    if plugin is not None:
        _keys(plugin, {'provider', 'api_version', 'version'})
        identity = PluginIdentity(plugin['api_version'], plugin['provider'], plugin['version'],
                                  value['description_schema'])
    elif value['description_schema'] is not None:
        _bad()
    diagnostics = value['diagnostics']
    if type(diagnostics) is not list or len(diagnostics) > DIAGNOSTIC_MAX_COUNT:
        _bad()
    items = []
    for item in diagnostics:
        if type(item) is not dict:
            _bad()
        keys = set(item)
        if keys not in ({'code', 'message', 'severity'}, {'code', 'message', 'severity', 'start', 'end'}):
            _bad()
        # Offsets are optional by omission; an explicitly null/partial span is
        # malformed wire data, not a second spelling for absent offsets.
        if 'start' in item and (type(item['start']) is not int or type(item['end']) is not int):
            _bad()
        items.append(Diagnostic(item['code'], item['message'], item['severity'],
                                item.get('start'), item.get('end')))
    result = ModelResolution(model_override=data['model_override'], status=value['status'],
        reason=value['reason'], plugin=identity, description=value['description'], diagnostics=tuple(items))
    if result.model_override != model_override:
        raise ResultBoundaryError('request_mismatch', 'worker result does not match the captured raw request')
    if expected_plugin is not None and result.plugin != expected_plugin:
        raise ResultBoundaryError('identity_mismatch', 'worker result does not match the captured plugin identity')
    return result


def accept_worker_reply(payload: bytes, *, request_id: str, model_override: dict,
                        expected_plugin: PluginIdentity | None = None) -> ModelResolution:
    """Total response boundary for valid caller inputs, preserving the trusted pair.

    A malformed message yields plugin_error/worker_protocol_error, never invalid,
    a default choice, an echoed replacement request, or a partial description.
    Invalid host requests/options still raise instead of posing as plugin faults.
    """
    _request_id(request_id)
    request = _request(model_override)
    if request is None:
        raise ValueError('worker replies require an explicit model request')
    model_override = {'provider': request[0], 'spec': request[1]}
    if expected_plugin is not None:
        expected_plugin = _identity(expected_plugin, request[0])
    try:
        return decode_worker_reply(payload, request_id=request_id, model_override=model_override,
                                   expected_plugin=expected_plugin)
    except ResultBoundaryError as error:
        return ModelResolution(model_override=model_override, status='plugin_error',
            reason='worker_protocol_error', plugin=expected_plugin,
            diagnostics=(Diagnostic(error.code, str(error)),))


__all__ = ['WORKER_PROTOCOL_VERSION', 'encode_worker_reply', 'decode_worker_reply', 'accept_worker_reply']
