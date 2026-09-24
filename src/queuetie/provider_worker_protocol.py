"""Private, strict worker-v1 control messages and length-prefixed frames.

No object deserialization, discovery, imports, environment or tracker handles are
sent over this protocol. The existing result codec owns terminal outcomes.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import PurePath
import re
import struct

from .model_overrides import PROVIDER
from .provider_api import PROVIDER_API_VERSION
from .provider_contract import PluginIdentity
from .provider_json import (RESULT_MAX_BYTES, MESSAGE_MAX_DEPTH, ResultBoundaryError,
                            decode_json_object, encode_json_object)
from .provider_results import _identity, _request
from .provider_transport import WORKER_PROTOCOL_VERSION, _request_id

_MODULE = r'[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*'
_ENTRY = re.compile(rf'({_MODULE}):({_MODULE})', re.ASCII)
_DIGEST = re.compile(r'[0-9a-f]{64}', re.ASCII)


def protocol_error() -> None:
    raise ResultBoundaryError('invalid_worker_message', 'worker control message violates the protocol')


def _path(value: object) -> bool:
    return (type(value) is str and 0 < len(value) <= 4096 and '\0' not in value
            and not any(0xd800 <= ord(c) <= 0xdfff for c in value)
            and PurePath(value).is_absolute() and '..' not in PurePath(value).parts)


@dataclass(frozen=True, slots=True)
class WorkerTarget:
    """An explicit candidate locator, NOT an approval or discovery mechanism.

    Files require a reviewed source SHA-256; the worker checks the bytes it will
    compile (never a cached pyc). Entry points carry a single module:object value
    and explicit import root chosen by the caller, not a name to rediscover.
    Entry-point roots/dependencies are trusted installation inputs, not a pinned
    entire-distribution identity. Registry provenance belongs to task 14.05.
    """

    provider_id: str
    kind: str
    target: str
    sha256: str | None = None
    import_root: str | None = None

    def __post_init__(self) -> None:
        if type(self.provider_id) is not str or PROVIDER.fullmatch(self.provider_id) is None:
            raise ValueError('target requires a native provider identifier')
        if type(self.kind) is not str or self.kind not in ('file', 'entry_point', 'artifact'):
            raise ValueError('target kind must be file, entry_point or artifact')
        if self.kind in ('file', 'artifact'):
            if (not _path(self.target) or not self.target.endswith('.py' if self.kind == 'file' else '.json')
                    or type(self.sha256) is not str or _DIGEST.fullmatch(self.sha256) is None
                    or self.import_root is not None):
                raise ValueError('file/artifact target requires an absolute path and reviewed SHA-256 only')
        elif (type(self.target) is not str or len(self.target) > 512
              or _ENTRY.fullmatch(self.target) is None or not _path(self.import_root)
              or self.sha256 is not None):
            raise ValueError('entry point requires module:object and an absolute import root only')

    def to_dict(self) -> dict:
        return {'provider': self.provider_id, 'kind': self.kind, 'target': self.target,
                'sha256': self.sha256, 'import_root': self.import_root}

    @classmethod
    def from_dict(cls, value: object) -> WorkerTarget:
        if type(value) is not dict or set(value) != {'provider', 'kind', 'target', 'sha256', 'import_root'}:
            protocol_error()
        try:
            return cls(value['provider'], value['kind'], value['target'], value['sha256'], value['import_root'])
        except ValueError as error:
            raise ResultBoundaryError('invalid_worker_target', 'invalid selected worker target') from error


def identity_data(identity: PluginIdentity | None) -> dict | None:
    if identity is None:
        return None
    return {'provider_id': identity.provider_id, 'api_version': identity.api_version,
            'plugin_version': identity.plugin_version, 'description_schema': identity.description_schema}


def read_identity(value: object, provider: str) -> PluginIdentity:
    if type(value) is not dict or set(value) != {'provider_id', 'api_version', 'plugin_version', 'description_schema'}:
        protocol_error()
    return _identity(PluginIdentity(value['api_version'], value['provider_id'],
                                   value['plugin_version'], value['description_schema']), provider)


def control(kind: str, request_id: str, **data) -> bytes:
    return encode_json_object({'protocol_version': WORKER_PROTOCOL_VERSION, 'kind': kind,
                              'request_id': _request_id(request_id), **data}, max_depth=MESSAGE_MAX_DEPTH)


def read_control(payload: bytes, kind: str, request_id: str, fields: set[str]) -> dict:
    value = decode_json_object(payload, max_depth=MESSAGE_MAX_DEPTH)
    if (set(value) != {'protocol_version', 'kind', 'request_id'} | fields
            or type(value['protocol_version']) is not int
            or value['protocol_version'] != WORKER_PROTOCOL_VERSION
            or value['kind'] != kind or value['request_id'] != _request_id(request_id)):
        protocol_error()
    return value


def request_message(target: WorkerTarget, model_override: dict, config: dict, *,
                    request_id: str, expected_plugin: PluginIdentity | None) -> bytes:
    return control('request', request_id, api_version=PROVIDER_API_VERSION,
                   target=target.to_dict(), model_override=model_override, config=config,
                   expected_plugin=identity_data(expected_plugin))


def read_request(payload: bytes, request_id: str) -> tuple[WorkerTarget, dict, dict, PluginIdentity | None]:
    value = read_control(payload, 'request', request_id,
                         {'api_version', 'target', 'model_override', 'config', 'expected_plugin'})
    if type(value['api_version']) is not int or value['api_version'] != PROVIDER_API_VERSION:
        protocol_error()
    target = WorkerTarget.from_dict(value['target'])
    request = _request(value['model_override'])
    if request is None or request[0] != target.provider_id:
        protocol_error()
    # Independently apply the ordinary configuration depth/size budget.
    encode_json_object(value['config'])
    identity = (read_identity(value['expected_plugin'], target.provider_id)
                if value['expected_plugin'] is not None else None)
    return target, {'provider': request[0], 'spec': request[1]}, value['config'], identity



def inspection_request_message(target: WorkerTarget, *, request_id: str,
                               expected_plugin: PluginIdentity | None) -> bytes:
    return control('inspect_request', request_id, api_version=PROVIDER_API_VERSION,
                   target=target.to_dict(), expected_plugin=identity_data(expected_plugin))


def read_inspection_request(payload: bytes, request_id: str) -> tuple[WorkerTarget, PluginIdentity | None]:
    value = read_control(payload, 'inspect_request', request_id,
                         {'api_version', 'target', 'expected_plugin'})
    if type(value['api_version']) is not int or value['api_version'] != PROVIDER_API_VERSION:
        protocol_error()
    target = WorkerTarget.from_dict(value['target'])
    identity = (read_identity(value['expected_plugin'], target.provider_id)
                if value['expected_plugin'] is not None else None)
    return target, identity


def frame(payload: bytes) -> bytes:
    if type(payload) is not bytes or not 1 <= len(payload) <= RESULT_MAX_BYTES:
        protocol_error()
    return struct.pack('!I', len(payload)) + payload


class FrameReader:
    """Incremental bounded framing; the caller also enforces message sequencing."""

    def __init__(self, *, max_bytes: int = RESULT_MAX_BYTES) -> None:
        if type(max_bytes) is not int or not 1 <= max_bytes <= RESULT_MAX_BYTES:
            raise ValueError('frame byte limit is outside the protocol bounds')
        self.max_bytes = max_bytes
        self.buffer = bytearray()
        self.length: int | None = None

    def feed(self, data: bytes) -> list[bytes]:
        self.buffer.extend(data)
        result = []
        while True:
            if self.length is None:
                if len(self.buffer) < 4:
                    break
                self.length = struct.unpack('!I', self.buffer[:4])[0]
                del self.buffer[:4]
                if not 1 <= self.length <= RESULT_MAX_BYTES:
                    protocol_error()
                if self.length > self.max_bytes:
                    raise ResultBoundaryError('worker_result_limit', 'worker frame exceeds the effective byte limit')
            if len(self.buffer) < self.length:
                break
            result.append(bytes(self.buffer[:self.length]))
            del self.buffer[:self.length]
            self.length = None
        return result

    def finish(self) -> None:
        if self.length is not None or self.buffer:
            protocol_error()


def _read_exact(fd: int, size: int) -> bytes:
    data = bytearray()
    while len(data) < size:
        part = os.read(fd, size - len(data))
        if not part:
            protocol_error()
        data.extend(part)
    return bytes(data)


def receive(fd: int) -> bytes:
    size = struct.unpack('!I', _read_exact(fd, 4))[0]
    if not 1 <= size <= RESULT_MAX_BYTES:
        protocol_error()
    return _read_exact(fd, size)


def send(fd: int, payload: bytes) -> None:
    pending = memoryview(frame(payload))
    while pending:
        count = os.write(fd, pending)
        if count <= 0:
            protocol_error()
        pending = pending[count:]
