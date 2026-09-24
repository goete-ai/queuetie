"""Explicit approved-candidate execution in a fresh, isolated POSIX worker.

This internal service does not discover, approve, install or select providers.
No CLI path calls it automatically. Only strict data crosses the worker boundary;
incidental bytes are returned separately, never printed or used as result JSON.

Fixed emergency guards keep this primitive finite. Task 14.04 owns configurable
user ceilings and comprehensive timeout/cancellation/descendant qualification.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import sysconfig
import tempfile
import time
import uuid

from .provider_api import Diagnostic, PROVIDER_API_VERSION
from .provider_contract import PluginIdentity
from .provider_json import MESSAGE_MAX_DEPTH, ResultBoundaryError, decode_json_object, encode_json_object
from .provider_results import ModelResolution, _identity, _request
from .provider_transport import decode_worker_reply
from .provider_worker_protocol import (FrameReader, WorkerTarget, control, frame, read_control,
                                       read_identity, request_message, protocol_error)

# Internal bootstrap safeguards, not a project/user configuration interface.
WORKER_TIMEOUT_SECONDS = 5.0
CAPTURE_MAX_BYTES = 65_536  # Per stream; retained bytes never exceed this limit.

_BOOTSTRAP = '''import json, sys
for path in json.loads(sys.argv[1]):
    if path not in sys.path:
        sys.path.append(path)
from queuetie.provider_worker_process import main
raise SystemExit(main(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]))
'''


@dataclass(frozen=True, slots=True)
class WorkerExecution:
    resolution: ModelResolution
    stdout: bytes = field(default=b'', repr=False)
    stderr: bytes = field(default=b'', repr=False)
    returncode: int | None = None
    pid: int | None = None
    phase: str = 'not_started'
    stdout_truncated: bool = False
    stderr_truncated: bool = False


class _WorkerFailure(Exception):
    def __init__(self, reason: str, code: str, message: str) -> None:
        self.reason, self.code, self.message = reason, code, message


def _failure(request: dict, reason: str, code: str, message: str, identity=None) -> ModelResolution:
    return ModelResolution(model_override=request, status='plugin_error', reason=reason,
                           plugin=identity, diagnostics=(Diagnostic(code, message),))


def _worker_command(incoming: int, outgoing: int, token: str) -> list[str]:
    # Never forward sys.path, PYTHONPATH, user-site or the project working dir.
    # -S suppresses .pth/sitecustomize; explicitly expose the running package and
    # this interpreter's installation directories for installed dependencies.
    paths = [str(Path(__file__).resolve().parents[1])]
    for key in ('purelib', 'platlib'):
        value = sysconfig.get_path(key)
        if value and os.path.isabs(value) and value not in paths:
            paths.append(value)
    return [sys.executable, '-I', '-S', '-B', '-u', '-X', 'utf8', '-c', _BOOTSTRAP,
            json.dumps(paths), str(incoming), str(outgoing), token]


def _stop(process: subprocess.Popen) -> None:
    # A new session prevents signalling the caller's group. Approved code can
    # escape a process group: this is not a security or universal cleanup claim.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        pass  # The report retains returncode=None; 14.04 owns escalation policy.


def _exchange(process, incoming: int, outgoing: int, token: str, request: dict,
              payload: bytes, expected: PluginIdentity | None, deadline: float) -> WorkerExecution:
    reader = FrameReader()
    captures = {'stdout': bytearray(), 'stderr': bytearray()}
    truncated = {'stdout': False, 'stderr': False}
    pending = bytearray()
    identity = None
    phase = 'handshake'
    result = None
    state = 'hello'
    with selectors.DefaultSelector() as poller:
        streams = {outgoing: 'protocol', process.stdout.fileno(): 'stdout', process.stderr.fileno(): 'stderr'}
        for fd, name in streams.items():
            os.set_blocking(fd, False)
            poller.register(fd, selectors.EVENT_READ, name)
        os.set_blocking(incoming, False)

        def queue(message: bytes) -> None:
            pending.extend(frame(message))
            poller.register(incoming, selectors.EVENT_WRITE, 'input')

        def message(data: bytes) -> None:
            nonlocal identity, phase, state, result
            if state == 'hello':
                hello = read_control(data, 'hello', token, {'api_version'})
                if type(hello['api_version']) is not int or hello['api_version'] != PROVIDER_API_VERSION:
                    protocol_error()
                queue(payload)
                state, phase = 'loading', 'import'
                return
            if state == 'finished' or pending:
                protocol_error()
            # Peek only through strict JSON decoding; the selected codec then
            # enforces exact keys, primitive types, correlation and identity.
            kind = decode_json_object(data, max_depth=MESSAGE_MAX_DEPTH).get('kind')
            if kind == 'protocol_error':
                error = read_control(data, 'protocol_error', token, {'code'})
                if error['code'] != 'invalid_worker_request':
                    protocol_error()
                raise _WorkerFailure('worker_protocol_error', 'invalid_worker_request',
                                     'worker rejected its control request')
            if kind == 'loaded' and state == 'loading':
                loaded = read_control(data, 'loaded', token, {'plugin'})
                proposed_identity = read_identity(loaded['plugin'], request['provider'])
                if expected is not None and proposed_identity != expected:
                    protocol_error()
                identity = proposed_identity
                queue(control('parse', token))
                state, phase = 'parsing', 'parse'
            elif kind == 'model_resolution' and state in ('loading', 'parsing'):
                proposed = decode_worker_reply(data, request_id=token, model_override=request,
                                                expected_plugin=identity)
                if state == 'loading' and (proposed.status != 'plugin_error' or proposed.plugin is not None
                        or proposed.reason not in ('import_failed', 'missing_dependency', 'invalid_plugin_interface',
                            'unsupported_api_version', 'provider_identity_mismatch', 'worker_terminated')):
                    protocol_error()
                result, state = proposed, 'finished'
            else:
                protocol_error()

        try:
            while poller.get_map() or process.poll() is None:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise _WorkerFailure('worker_timeout', 'worker_timeout', 'worker exceeded the execution guard')
                for event, _mask in poller.select(min(remaining, 0.05)):
                    fd, channel = event.fd, event.data
                    if channel == 'input':
                        try:
                            count = os.write(fd, pending)
                        except BrokenPipeError:
                            raise _WorkerFailure('worker_terminated', 'worker_input_closed',
                                                 'worker closed its request channel') from None
                        del pending[:count]
                        if not pending:
                            poller.unregister(fd)
                        continue
                    data = os.read(fd, 65_536)
                    if not data:
                        poller.unregister(fd)
                        if channel == 'protocol':
                            reader.finish()
                        continue
                    if channel == 'protocol':
                        for packet in reader.feed(data):
                            message(packet)
                    else:
                        room = CAPTURE_MAX_BYTES - len(captures[channel])
                        captures[channel].extend(data[:room])
                        if len(data) > room:
                            truncated[channel] = True
                            raise _WorkerFailure('worker_output_limit', 'worker_output_limit',
                                                 'incidental worker output exceeded the capture guard')
            if result is None or process.returncode != 0:
                raise _WorkerFailure('worker_terminated', 'worker_terminated',
                                     'worker exited without a complete successful exchange')
        except ResultBoundaryError as error:
            result = _failure(request, 'worker_protocol_error', error.code, str(error), identity)
        except _WorkerFailure as error:
            result = _failure(request, error.reason, error.code, error.message, identity)
        except OSError:
            result = _failure(request, 'worker_terminated', 'worker_io_failed', 'worker channel failed', identity)
        finally:
            _stop(process)
    if process.returncode is None:
        result = _failure(request, 'worker_terminated', 'worker_not_reaped', 'worker cleanup did not finish', identity)
    return WorkerExecution(result, bytes(captures['stdout']), bytes(captures['stderr']),
                           process.returncode, process.pid, phase, truncated['stdout'], truncated['stderr'])


def execute_provider(target: WorkerTarget, *, model_override: dict, config: dict,
                     approved: bool, expected_plugin: PluginIdentity | None = None) -> WorkerExecution:
    """Run one explicit candidate after the caller's approval decision.

    ``approved`` is required and never inferred from the project or locator. False
    returns unvalidated/provider_untrusted without reading/importing the target or
    spawning. A real registry/trust service must make this decision (15.xx); this
    callable is not an authorization store. Caller values are captured as strict
    JSON before launch. Malformed host configuration yields a typed configuration
    error and never crosses as a live Python object. Host interruption propagates
    after worker cleanup; plugin SystemExit/interrupts are worker failures.
    """
    if type(target) is not WorkerTarget or type(approved) is not bool:
        raise ValueError('execution requires a WorkerTarget and an explicit boolean approval')
    target = WorkerTarget.from_dict(target.to_dict())
    pair = _request(model_override)
    if pair is None or pair[0] != target.provider_id:
        raise ValueError('worker target must match an explicit native model request')
    request = {'provider': pair[0], 'spec': pair[1]}
    if expected_plugin is not None:
        expected_plugin = _identity(expected_plugin, request['provider'])
    if not approved:
        return WorkerExecution(ModelResolution(model_override=request, status='unvalidated', reason='provider_untrusted'))
    try:
        captured_config = decode_json_object(encode_json_object(config))
    except ResultBoundaryError as error:
        return WorkerExecution(_failure(request, 'invalid_provider_config', error.code,
                                         'provider configuration is not bounded strict JSON'))
    token = uuid.uuid4().hex
    try:
        payload = request_message(target, request, captured_config, request_id=token, expected_plugin=expected_plugin)
    except ResultBoundaryError as error:
        return WorkerExecution(_failure(request, 'invalid_provider_config', error.code,
                                         'complete provider request exceeds the protocol budget'))
    if os.name != 'posix':
        raise ValueError('the provider worker currently requires POSIX file descriptors')
    descriptors = []
    process = None
    with tempfile.TemporaryDirectory(prefix='queuetie-provider-') as directory:
        try:
            request_read, request_write = os.pipe()
            descriptors.extend((request_read, request_write))
            result_read, result_write = os.pipe()
            descriptors.extend((result_read, result_write))
            command = _worker_command(request_read, result_write, token)
            deadline = time.monotonic() + WORKER_TIMEOUT_SECONDS
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, bufsize=0, close_fds=True, pass_fds=(request_read, result_write),
                cwd=directory, env={'HOME': directory, 'TMPDIR': directory, 'PATH': os.defpath, 'LANG': 'C'},
                start_new_session=True)
            for fd in (request_read, result_write):
                os.close(fd)
                descriptors.remove(fd)
            return _exchange(process, request_write, result_read, token, request, payload, expected_plugin, deadline)
        except OSError:
            return WorkerExecution(_failure(request, 'worker_terminated', 'worker_start_failed', 'worker could not start'))
        finally:
            if process is not None:
                if process.poll() is None:
                    _stop(process)
                process.stdout.close()
                process.stderr.close()
            for fd in descriptors:
                os.close(fd)


__all__ = ['WorkerTarget', 'WorkerExecution', 'execute_provider']
