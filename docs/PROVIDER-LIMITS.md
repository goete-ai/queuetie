# Bounded provider execution and cancellation

**Owner: 14.04.** The internal [worker service](PROVIDER-WORKERS.md) now captures
immutable [limit policy](../src/queuetie/provider_limits.py), enforces it in the
host, and performs bounded original-process-group cleanup on every started
invocation. Only an explicitly approved, selected candidate can run.

Ordinary tracker operations remain provider-free. This is a callable service,
not new CLI switches or a new TOML format. Loading user/project configuration,
selecting trusted sources, and exposing CLI model policies remain the existing
15.xx and 16.xx owners. In particular, a project dictionary passed here cannot
approve code or increase user ceilings.

## Captured limits

```python
from queuetie.provider_worker import (
    CancellationToken, WorkerLimits, execute_provider,
)

cancel = CancellationToken()
user = WorkerLimits(timeout_seconds=10, capture_max_bytes=131072)
report = execute_provider(
    selected_target,  # WorkerTarget already selected and approved by the caller
    model_override={"provider": "example", "spec": raw_spec},
    config=explicit_provider_configuration,
    approved=True,
    user_limits=user,
    project_limits={"timeout_seconds": 3, "capture_max_bytes": 32768},
    cancellation=cancel,
)
```

`WorkerLimits` is frozen and validated. The following are implementation limits,
not performance claims or guarantees about arbitrary operating-system calls.

| Setting | Default | Allowed user range | Project policy |
| --- | --- | --- | --- |
| `timeout_seconds` | 5 seconds | 0.001–300 seconds, finite | May tighten only |
| `spec_max_bytes` | 16,384 | 1–16,384 decoded UTF-8 bytes | May tighten only |
| `result_max_bytes` | 1,048,576 | 1–1,048,576 complete-reply bytes | May tighten only |
| `capture_max_bytes` | 65,536 per stream | 0–1,048,576 bytes per stream | May tighten only |
| `description_max_depth` | 32 containers | 1–32 | May tighten only |
| `terminate_grace_seconds` | 0.2 seconds | 0–5 seconds, finite | User/host only |
| `reap_timeout_seconds` | 1 second | 0.001–5 seconds, finite | User/host only |

Omitted project fields inherit the user's value. Without explicit user policy,
the default record is the ceiling. `resolve_worker_limits(user=..., project=...)`
rejects unknown fields, wrong types, non-finite numbers, booleans posing as numbers,
unlimited sentinels, attempts to raise any ceiling, and project shutdown-policy
settings. It does not silently clamp a request. A user can deliberately raise the
time/capture defaults, but cannot raise native storage or strict JSON hard maxima.

Both policy inputs are captured before launch, and `WorkerExecution.limits`
returns the actual immutable effective values. Later caller mutations cannot
change an in-flight request. The limit record and cancellation object are not
sent to the plugin; enforcement does not depend on the plugin cooperating.

A tighter specification limit is an **execution** policy. It does not change
which task definitions queuetie accepts or rewrites. A structurally valid pair
that exceeds this execution budget receives `plugin_error/worker_input_limit`,
with `worker_spec_limit`, before provider code or a process is started. The exact
stored request remains available in the failure.

## Deadline, result and diagnostic budgets

One monotonic execution deadline begins immediately before process creation and
covers bootstrap, handshake, import, interface validation, parse, result transfer,
normal exit, and final acceptance. It is not restarted at phase transitions.
Checks continue while either protocol or incidental pipes are active; a child
which sends a valid result and then hangs during exit is not accepted as success.
The polling interval is bounded, but this is not a hard real-time scheduler.

The result budget counts the **entire provider reply**, including the raw pair,
identity, diagnostics and envelope. Both received UTF-8 bytes and its canonical
ASCII JSON representation must fit. The limit includes structured diagnostics;
there is no truncation into an apparently valid partial description/diagnostic.
Description depth counts its root container as one, separately from fixed
protocol/envelope containers. Existing strict JSON validation is unchanged.

The host uses a bounded frame reader. To allow very small result caps, handshake
and loaded-identity controls have up to 2,048 bytes of framing headroom; the actual
result is independently checked against the requested cap. The protocol retains
its absolute 1 MiB frame maximum. A too-large advertised frame is rejected from
its header without waiting for the body. Reads use at most 65,536 bytes, so frame
retention is bounded by the frame allowance plus one read chunk. Per-request
control sequencing prevents an endless stream of small valid frames. These are
retained-data limits, not total interpreter-memory or malicious-code quotas.

Incidental stdout and stderr each have a separate binary-prefix budget. The host
drains them concurrently with the protocol. A zero budget allows silence; the
first output byte fails the invocation. At the exact cap a complete stream can
succeed; the next observed byte returns `worker_output_limit` and marks that
prefix truncated. Captures are never forwarded to host stdout/stderr.

`stdout_complete` and `stderr_complete` mean EOF was actually observed on that
stream. On cancellation or failure an uncompleted capture is explicitly partial,
even if no excess byte was observed and `*_truncated` is false. Truncation flags
specifically identify observed dropped bytes. A read may already have supplied
bytes from another stream before the failure; the implementation does not try to
drain an unbounded producer during shutdown. Returned prefixes are still untrusted
binary data, not automatically safe terminal text or JSON.

The local host-generated failure report is not a provider reply. It retains the
exact request even when a deliberately tiny result cap could not contain that
request; it remains within the ordinary strict-outcome hard maximum.

## Cancellation and interrupts

`CancellationToken` is one-way and thread-safe. Another host thread can call
`cancel()` while the synchronous execution call is active. There is no reset,
serialized callback, worker handle, or project-selected signal handler.

Cancellation before launch returns `plugin_error/worker_cancelled` without a
worker. During handshake, import, parse or post-result exit it produces the same
reason after cleanup. It never becomes a model rejection or falls back to another
model. A token changed after an already completed call does not rewrite the
returned result.

A host `KeyboardInterrupt` propagates after cleanup, retaining the caller's normal
interrupt semantics. A child interrupt/SystemExit remains a worker failure.
Repeated interrupts encountered in cleanup's signal/wait/poll operations are
deferred until cleanup/resource closure finishes, within its fixed budget. No
global signal handlers, process-wide child reapers or SIGCHLD policies are
installed. This is best-effort exception cleanup, not immunity to SIGKILL or
arbitrary asynchronous exceptions at every Python instruction.

## Original process group and actual cleanup observations

Every worker starts a new POSIX session. On any started invocation, including a
successful result, cleanup closes the host's protocol and incidental pipe ends,
sends SIGTERM to the **original group ID**, allows the user-controlled grace,
then sends SIGKILL to that original group. It does not skip the group merely
because the leader has exited or was reaped. The direct child is also targeted
when necessary and waited for with a bounded reap budget. Closing pipes first
prevents shutdown from waiting on a producer which fills a pipe.

`WorkerExecution.cleanup` records `leader_reaped`, whether TERM/KILL were actually
sent, `group_state` (`absent`, `signalled`, or `unknown`), stable `errors`, and
whether an interrupt was deferred. `signalled` means signal delivery was attempted
successfully, **not** that every descendant has been waited for or that the group
is empty. An unconfirmed leader reap or cleanup error becomes `worker_terminated`
with `worker_not_reaped` or `worker_cleanup_failed`; success is not claimed.
The actual return code and PID are retained when available.

POSIX wait only reaps a process's own waitable children. Queuetie reaps its direct
worker. Other killed descendants are reaped by their actual parent or the OS's
orphan reaper; it does not alter the host's process-wide reaping policy or steal
another application's children. A descendant which leaves the original group
with a new group/session is outside this support boundary. Likewise, SIGKILL of
the host, an uninterruptible kernel operation, process-creation delays, filesystem
stalls, arbitrary resource allocation, and deliberate group escape cannot be
turned into bounded sandbox guarantees here. Approved Python retains the user's
OS permissions. See Python's [subprocess](https://docs.python.org/3.13/library/subprocess.html),
[process-group/wait APIs](https://docs.python.org/3.13/library/os.html), and
[signal semantics](https://docs.python.org/3.13/library/signal.html).

## Acceptance and reproduction

```bash
python3 -B scripts/test.py --pattern 'test_provider_limits.py'
python3 -B scripts/test.py --pattern 'test_provider_worker*.py'
python3 -B scripts/test.py --pattern 'test_provider_*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

[Policy tests](../tests/test_provider_limits.py) check primitive types, hard maxima,
user/project monotonicity, immutable capture, prelaunch cancellation and requests,
and advertised-frame limits. [Real worker tests](../tests/test_provider_worker_bounds.py)
cover exact byte/depth boundaries, near-1-MiB success, dual stream saturation,
import/parse/handshake/exit hangs, deterministic shared-deadline expiration,
barrier-controlled cancellation, actual host SIGINT, repeated cleanup interrupts,
malformed peers, startup/pipe errors and repeated descriptor/reaping checks.

The [shared process-tree scenario](../tests/provider_worker_limits_scenario.py)
runs from source, a fresh wrapper interpreter, and the installed wheel built from
the extracted source distribution. It qualifies an ignored TERM followed by KILL,
a leader exiting before its descendants, leftovers after success, flooding,
interruption, and an escaped descendant as an explicit negative control. The
negative control is killed by the **test**, not falsely credited to queuetie.

Only the isolated Linux test supervisor enables subreaping so it can collect its
fixture orphans even in containers with nonreaping PID 1. This is not production
behavior. Other POSIX systems report disappearance/nonrunning state rather than
claiming to reap unrelated descendants. Platform results qualify only the tested
system/interpreter; pending platform tasks remain pending.

## Native configuration (15.06)

[Provider configuration](PROVIDER-CONFIGURATION.md) resolves built-in, user, project
and explicit invocation limits. Project/invocation requests cannot exceed user
ceilings; cleanup policy remains user-only. Worker limits are still supplied as
captured data, not reread or expanded by the worker.
