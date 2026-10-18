"""Explicit approved-candidate execution in a fresh, isolated POSIX worker.

This internal service does not discover, approve, install or select providers.
No CLI path calls it automatically. Only strict data crosses the worker boundary;
incidental bytes are returned separately, never printed or used as result JSON.

User-bounded budgets and explicit cancellation apply to the whole exchange.
Cleanup targets the worker's original POSIX group, not escaped descendants; this
is fault containment for trusted code, never a sandbox or hard real-time promise.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace, fields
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
from .provider_limits import CancellationToken, WorkerLimits, resolve_worker_limits
from .provider_transport import decode_worker_reply
from .provider_worker_protocol import (FrameReader, WorkerTarget, control, frame, read_control,
                                       read_identity, request_message, protocol_error, inspection_request_message)
from .provider_inspection import ProviderInspection, decode_inspection_reply

# Default policy; explicit user ceilings are captured before worker creation.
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
    resolution: ModelResolution | ProviderInspection
    stdout: bytes = field(default=b'', repr=False)
    stderr: bytes = field(default=b'', repr=False)
    returncode: int | None = None
    pid: int | None = None
    phase: str = 'not_started'
    stdout_truncated: bool = False
    stderr_truncated: bool = False
    stdout_complete: bool = False
    stderr_complete: bool = False
    limits: WorkerLimits | None = None
    cleanup: WorkerCleanup | None = None


@dataclass(frozen=True, slots=True)
class WorkerInspection:
    """Import/interface observation and the same bounded capture/cleanup evidence."""
    inspection: ProviderInspection
    stdout: bytes = field(default=b'', repr=False)
    stderr: bytes = field(default=b'', repr=False)
    returncode: int | None = None
    pid: int | None = None
    phase: str = 'not_started'
    stdout_truncated: bool = False
    stderr_truncated: bool = False
    stdout_complete: bool = False
    stderr_complete: bool = False
    limits: WorkerLimits | None = None
    cleanup: WorkerCleanup | None = None


@dataclass(frozen=True, slots=True)
class WorkerCleanup:
    """Actual cleanup observations, not proof that every descendant was reaped.

    Only the direct worker is waitable here. A signalled original group may still
    contain zombies until its real parent/init reaps them. Escaped groups are not
    enumerated. Stable error codes carry no arbitrary exception or path text.
    """

    leader_reaped: bool
    term_sent: bool = False
    kill_sent: bool = False
    group_state: str = 'unknown'
    errors: tuple[str, ...] = ()
    interrupted: bool = False


class _WorkerFailure(Exception):
    def __init__(self, reason: str, code: str, message: str) -> None:
        self.reason, self.code, self.message = reason, code, message


def _failure(request: dict | str, reason: str, code: str, message: str, identity=None) -> ModelResolution | ProviderInspection:
    if type(request) is str:
        return ProviderInspection(request, 'plugin_error', reason, identity, (Diagnostic(code, message),))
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


def _stop(process: subprocess.Popen, limits: WorkerLimits) -> WorkerCleanup:
    """TERM the original group, then KILL even if its leader already exited.

    Pipes must be closed first; no communicate()/unbounded drain during cleanup.
    Repeated KeyboardInterrupt at the blocking operations is deferred until the
    caller has also closed its resources, without installing global handlers.
    """
    interrupted = False
    errors = []
    state = 'unknown'
    start = time.monotonic()
    final_deadline = start + limits.terminate_grace_seconds + limits.reap_timeout_seconds

    def guarded(call, default=None):
        nonlocal interrupted
        while True:
            try:
                return call()
            except KeyboardInterrupt:
                interrupted = True
                if time.monotonic() >= final_deadline:
                    errors.append('cleanup_interrupted')
                    return default
            except OSError:
                errors.append('cleanup_os_error')
                return default

    def group(sig):
        nonlocal state
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            state = 'absent'
            return False
        except PermissionError:
            # macOS reports EPERM, not ESRCH, for a group whose members have all
            # exited, or are still exiting, but are unreaped. Wait briefly for the
            # leader to finish, then retry; a refusal while it still runs after
            # the reap bound remains a cleanup error.
            try:
                process.wait(timeout=limits.reap_timeout_seconds)
            except subprocess.TimeoutExpired:
                raise PermissionError(1, 'process group refused a signal') from None
            try:
                os.killpg(process.pid, sig)
            except (ProcessLookupError, PermissionError):
                state = 'absent'
                return False
        state = 'signalled' if sig else state
        return True

    term = bool(guarded(lambda: group(signal.SIGTERM), False))
    grace_end = start + limits.terminate_grace_seconds
    while term and time.monotonic() < grace_end:
        guarded(process.poll)
        if not guarded(lambda: group(0), False):
            break
        guarded(lambda: time.sleep(min(0.01, max(0, grace_end - time.monotonic()))))
    # Never skip this because poll()/wait() reaped the leader: its group may live.
    killed = bool(guarded(lambda: group(signal.SIGKILL), False))
    if guarded(process.poll) is None:
        # Also target the direct child if signalling its original group failed.
        guarded(process.kill)
    while process.returncode is None:
        remaining = final_deadline - time.monotonic()
        if remaining <= 0:
            errors.append('worker_not_reaped')
            break
        try:
            guarded(lambda: process.wait(timeout=remaining))
        except subprocess.TimeoutExpired:
            errors.append('worker_not_reaped')
            break
    return WorkerCleanup(process.returncode is not None, term, killed, state,
                         tuple(dict.fromkeys(errors)), interrupted)


def _exchange(process, incoming: int, outgoing: int, token: str, request: dict,
              payload: bytes, expected: PluginIdentity | None, deadline: float,
              limits: WorkerLimits, cancellation: CancellationToken | None) -> WorkerExecution:
    # Small result caps must still allow the bounded handshake/loaded controls.
    # Actual result length is checked independently before decoding it.
    reader = FrameReader(max_bytes=max(2048, limits.result_max_bytes))
    captures = {'stdout': bytearray(), 'stderr': bytearray()}
    truncated = {'stdout': False, 'stderr': False}
    complete = {'stdout': False, 'stderr': False}
    pending = bytearray()
    identity = None
    phase = 'handshake'
    result = None
    state = 'hello'
    inspecting = type(request) is str
    provider = request if inspecting else request['provider']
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
            document = decode_json_object(data, max_depth=MESSAGE_MAX_DEPTH)
            kind = document.get('kind')
            if kind == 'protocol_error':
                error = read_control(data, 'protocol_error', token, {'code'})
                if error['code'] != 'invalid_worker_request':
                    protocol_error()
                raise _WorkerFailure('worker_protocol_error', 'invalid_worker_request',
                                     'worker rejected its control request')
            if kind == 'loaded' and state == 'loading':
                loaded = read_control(data, 'loaded', token, {'plugin'})
                proposed_identity = read_identity(loaded['plugin'], provider)
                if expected is not None and proposed_identity != expected:
                    protocol_error()
                identity = proposed_identity
                queue(control('inspect' if inspecting else 'parse', token))
                state, phase = 'parsing', 'inspect' if inspecting else 'parse'
            elif kind == ('provider_inspection' if inspecting else 'model_resolution') and state in ('loading', 'parsing'):
                if len(data) > limits.result_max_bytes:
                    raise _WorkerFailure('worker_output_limit', 'worker_result_limit',
                                         'worker reply exceeded the effective byte limit')
                proposed = (decode_inspection_reply(data, request_id=token, provider=provider,
                                                    expected_plugin=identity) if inspecting else
                            decode_worker_reply(data, request_id=token, model_override=request,
                                                expected_plugin=identity))
                if state == 'loading' and (proposed.status != 'plugin_error' or proposed.plugin is not None
                        or proposed.reason not in ('import_failed', 'missing_dependency', 'invalid_plugin_interface',
                            'unsupported_api_version', 'provider_identity_mismatch', 'worker_terminated')):
                    protocol_error()
                # Decoded JSON and canonical wire bytes both count; whitespace
                # or non-ASCII wire spelling cannot evade the configured budget.
                try:
                    encode_json_object(document, max_bytes=limits.result_max_bytes,
                                       max_depth=MESSAGE_MAX_DEPTH)
                    if proposed.description is not None:
                        encode_json_object(proposed.description,
                                           max_depth=limits.description_max_depth)
                except ResultBoundaryError as error:
                    if error.code not in ('json_too_large', 'json_too_deep'):
                        raise
                    code = 'worker_result_depth_limit' if error.code == 'json_too_deep' else 'worker_result_limit'
                    raise _WorkerFailure('worker_output_limit', code,
                                         'worker reply exceeded its effective result limits') from None
                result, state = proposed, 'finished'
            else:
                protocol_error()

        try:
            while poller.get_map() or process.poll() is None:
                if cancellation is not None and cancellation.cancelled:
                    raise _WorkerFailure('worker_cancelled', 'worker_cancelled', 'worker request was cancelled')
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise _WorkerFailure('worker_timeout', 'worker_timeout', 'worker exceeded the effective execution limit')
                for event, _mask in poller.select(min(remaining, 0.05)):
                    fd, channel = event.fd, event.data
                    if cancellation is not None and cancellation.cancelled:
                        raise _WorkerFailure('worker_cancelled', 'worker_cancelled', 'worker request was cancelled')
                    if channel == 'input':
                        try:
                            count = os.write(fd, pending)
                        except BlockingIOError:
                            continue
                        except BrokenPipeError:
                            raise _WorkerFailure('worker_terminated', 'worker_input_closed',
                                                 'worker closed its request channel') from None
                        del pending[:count]
                        if not pending:
                            poller.unregister(fd)
                        continue
                    try:
                        data = os.read(fd, 65_536)
                    except BlockingIOError:
                        continue
                    if not data:
                        poller.unregister(fd)
                        if channel == 'protocol':
                            reader.finish()
                        else:
                            complete[channel] = True
                        continue
                    if channel == 'protocol':
                        for packet in reader.feed(data):
                            message(packet)
                    else:
                        room = limits.capture_max_bytes - len(captures[channel])
                        captures[channel].extend(data[:room])
                        if len(data) > room:
                            truncated[channel] = True
                            raise _WorkerFailure('worker_output_limit', 'worker_output_limit',
                                                 'incidental worker output exceeded the effective capture limit')
            if cancellation is not None and cancellation.cancelled:
                raise _WorkerFailure('worker_cancelled', 'worker_cancelled', 'worker request was cancelled')
            if time.monotonic() >= deadline:
                raise _WorkerFailure('worker_timeout', 'worker_timeout', 'worker exceeded the effective execution limit')
            if result is None or process.returncode != 0:
                raise _WorkerFailure('worker_terminated', 'worker_terminated',
                                     'worker exited without a complete successful exchange')
        except ResultBoundaryError as error:
            reason = 'worker_output_limit' if error.code == 'worker_result_limit' else 'worker_protocol_error'
            result = _failure(request, reason, error.code, str(error), identity)
        except _WorkerFailure as error:
            result = _failure(request, error.reason, error.code, error.message, identity)
        except OSError:
            result = _failure(request, 'worker_terminated', 'worker_io_failed', 'worker channel failed', identity)
    return WorkerExecution(result, bytes(captures['stdout']), bytes(captures['stderr']),
                           process.returncode, process.pid, phase, truncated['stdout'], truncated['stderr'],
                           complete['stdout'], complete['stderr'], limits)


def _execute_worker(target: WorkerTarget, *, model_override: dict | None, config: dict,
                     approved: bool, expected_plugin: PluginIdentity | None = None,
                     user_limits: WorkerLimits | None = None, project_limits: dict | None = None,
                     cancellation: CancellationToken | None = None,
                     inspection: bool = False) -> WorkerExecution:
    """Interpret one already approved candidate, using captured host policy.

    User limits are explicit ceilings; project limits can only tighten execution
    budgets, never shorten host cleanup. This function reads no policy files.
    Cancellation is host-only, one-way and thread-safe. A cancelled operation
    returns a typed failure; host KeyboardInterrupt propagates after cleanup.
    Approval is still required and is never inferred from the locator/project.
    """
    if type(target) is not WorkerTarget or type(approved) is not bool:
        raise ValueError('execution requires a WorkerTarget and an explicit boolean approval')
    if cancellation is not None and type(cancellation) is not CancellationToken:
        raise ValueError('cancellation must be a CancellationToken')
    target = WorkerTarget.from_dict(target.to_dict())
    pair = _request(model_override)
    if not inspection and (pair is None or pair[0] != target.provider_id):
        raise ValueError('worker target must match an explicit native model request')
    request = target.provider_id if inspection else {'provider': pair[0], 'spec': pair[1]}
    if expected_plugin is not None:
        expected_plugin = _identity(expected_plugin, target.provider_id)
    if not approved:
        result = (ProviderInspection(target.provider_id, 'unvalidated', 'provider_untrusted') if inspection else
                  ModelResolution(model_override=request, status='unvalidated', reason='provider_untrusted'))
        return WorkerExecution(result)
    limits = resolve_worker_limits(user=user_limits if user_limits is not None else WorkerLimits(
        timeout_seconds=WORKER_TIMEOUT_SECONDS, capture_max_bytes=CAPTURE_MAX_BYTES), project=project_limits)

    def early(reason, code, message):
        return WorkerExecution(_failure(request, reason, code, message), limits=limits)

    if cancellation is not None and cancellation.cancelled:
        return early('worker_cancelled', 'worker_cancelled', 'worker request was cancelled before launch')
    if not inspection and len(pair[1].encode('utf-8')) > limits.spec_max_bytes:
        return early('worker_input_limit', 'worker_spec_limit', 'specification exceeds the effective request limit')
    try:
        captured_config = decode_json_object(encode_json_object(config))
    except ResultBoundaryError as error:
        return early('invalid_provider_config', error.code, 'provider configuration is not bounded strict JSON')
    token = uuid.uuid4().hex
    try:
        payload = (inspection_request_message(target, request_id=token, expected_plugin=expected_plugin)
                   if inspection else request_message(target, request, captured_config,
                         request_id=token, expected_plugin=expected_plugin))
    except ResultBoundaryError as error:
        return early('invalid_provider_config', error.code, 'complete provider request exceeds the protocol budget')
    if os.name != 'posix':
        raise ValueError('the provider worker currently requires POSIX file descriptors')
    descriptors = []
    process = None
    report = None
    cleanup = None
    with tempfile.TemporaryDirectory(prefix='queuetie-provider-') as directory:
        try:
            request_read, request_write = os.pipe()
            descriptors.extend((request_read, request_write))
            result_read, result_write = os.pipe()
            descriptors.extend((result_read, result_write))
            command = _worker_command(request_read, result_write, token)
            if cancellation is not None and cancellation.cancelled:
                return early('worker_cancelled', 'worker_cancelled', 'worker request was cancelled before launch')
            deadline = time.monotonic() + limits.timeout_seconds
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, bufsize=0, close_fds=True, pass_fds=(request_read, result_write),
                cwd=directory, env={'HOME': directory, 'TMPDIR': directory, 'PATH': os.defpath, 'LANG': 'C'},
                start_new_session=True)
            for fd in (request_read, result_write):
                os.close(fd)
                descriptors.remove(fd)
            report = _exchange(process, request_write, result_read, token, request, payload,
                               expected_plugin, deadline, limits, cancellation)
        except OSError:
            code = 'worker_start_failed' if process is None else 'worker_io_failed'
            report = early('worker_terminated', code, 'worker could not start or its channel failed')
        finally:
            # Closing channels first unblocks writers and never tries to drain
            # an unbounded producer. Captures lacking observed EOF stay partial.
            try:
                for fd in descriptors:
                    os.close(fd)
                if process is not None:
                    process.stdout.close()
                    process.stderr.close()
            finally:
                if process is not None:
                    cleanup = _stop(process, limits)
        if cleanup is not None:
            if cleanup.interrupted:
                raise KeyboardInterrupt
            if not cleanup.leader_reaped or cleanup.errors:
                code = 'worker_not_reaped' if not cleanup.leader_reaped else 'worker_cleanup_failed'
                report = replace(report, resolution=_failure(request, 'worker_terminated', code,
                    'worker cleanup could not be fully confirmed', report.resolution.plugin))
            report = replace(report, returncode=process.returncode, pid=process.pid, cleanup=cleanup)
    return report


def execute_provider(target: WorkerTarget, *, model_override: dict, config: dict,
                     approved: bool, expected_plugin: PluginIdentity | None = None,
                     user_limits: WorkerLimits | None = None, project_limits: dict | None = None,
                     cancellation: CancellationToken | None = None) -> WorkerExecution:
    """Interpret an explicitly approved request in a bounded, fresh worker."""
    return _execute_worker(target, model_override=model_override, config=config, approved=approved,
        expected_plugin=expected_plugin, user_limits=user_limits, project_limits=project_limits,
        cancellation=cancellation)


def inspect_provider(target: WorkerTarget, *, approved: bool,
                     expected_plugin: PluginIdentity | None = None,
                     user_limits: WorkerLimits | None = None, project_limits: dict | None = None,
                     cancellation: CancellationToken | None = None) -> WorkerInspection:
    """Import and check the interface only; never supply a spec or invoke its parser."""
    report = _execute_worker(target, model_override=None, config={}, approved=approved,
        expected_plugin=expected_plugin, user_limits=user_limits, project_limits=project_limits,
        cancellation=cancellation, inspection=True)
    return WorkerInspection(report.resolution, **{f.name: getattr(report, f.name)
        for f in fields(WorkerExecution) if f.name != 'resolution'})


__all__ = ['WorkerTarget', 'WorkerExecution', 'WorkerCleanup', 'WorkerLimits',
           'CancellationToken', 'resolve_worker_limits', 'execute_provider', 'inspect_provider', 'WorkerInspection']
