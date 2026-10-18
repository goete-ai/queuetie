# Selected provider workers — protocol version 1

**Owner: 14.03.** The internal [host service](../src/queuetie/provider_worker.py)
now imports and calls one explicitly approved provider in a fresh process. It
uses the [SDK](PROVIDER-API.md), [strict outcome boundary](PROVIDER-RESULTS.md),
and the new [control/framing protocol](../src/queuetie/provider_worker_protocol.py).
The [private worker](../src/queuetie/provider_worker_process.py) is never the
ordinary CLI's import or execution path.

This is **not a sandbox**. Approved Python retains the user's operating-system
permissions and can deliberately open files, access networks, or escape a process
group. Isolation prevents accidental interpreter, stream, environment and handle
sharing; it does not turn arbitrary code into safe code. Offline, deterministic,
side-effect-free interpretation remains a plugin contract.

Discovery, stored approvals, artifact/configuration provenance, lazy resolution,
model CLI policies and first-party plugins remain with groups 14–21. Ordinary tracker commands never expose this service; the explicit
[provider administration family](PROVIDER-ADMINISTRATION.md) now uses it. Task 14.04 supplies [configurable user ceilings, cancellation and cleanup](PROVIDER-LIMITS.md).

## Explicit caller handoff

`WorkerTarget` is an immutable, strictly checked **locator**, not an approval:

| Kind | Required locator data |
| --- | --- |
| `file` | Native provider ID, absolute `.py` path, lowercase SHA-256 of the reviewed source; no import root. |
| `entry_point` | Native provider ID, one dotted `module:object` registration value, absolute installation root; no file digest. |

A file target exports `plugin`. It is read as a regular, nonsymlink file, checked
against the caller's digest, and compiled from those exact bytes rather than a
cached `.pyc`. Changed bytes fail before module execution. The temporary private
module name does not add the plugin's directory to `sys.path`. A standalone file
must therefore use installed dependencies rather than accidental sibling imports.
The initial source-file ceiling is 1 MiB.

An entry-point target is the **value already selected by the caller**, not a name
for the worker to rediscover. Its module/package chain must resolve below the
explicit installation root. No current-directory or other-installation fallback
is accepted. Regular package-relative dependencies and dotted exported objects
are supported; an already imported core module cannot be silently replaced.
The worker does not enumerate other registrations, inspect unrelated providers,
install missing dependencies, instantiate exported classes or call factories.

The explicit root and its dependencies are trusted installation inputs. This
interface does not fingerprint every file in a distribution or claim package-wide
immutability. Full provenance and trust-store integration remain separate work.
A future registry may use a file target for a reviewed source plugin or an
entry-point target for an explicitly selected packaged/bundled module; this task
does not implement any automatic bundled-directory search.

The call contract is:

```python
execute_provider(
    target,
    model_override={"provider": provider_id, "spec": raw_spec},
    config=explicit_json_configuration,
    approved=caller_approval_decision,
    expected_plugin=previously_captured_identity_or_none,
    user_limits=trusted_user_ceilings_or_none,
    project_limits=optional_tighter_project_limits,
    cancellation=optional_host_cancellation_token,
)
```

`approved` is mandatory and must be a boolean. False returns
`unvalidated/provider_untrusted` without reading the target or launching a child.
True represents an affirmative decision **already made by the trusted caller**;
a project must never derive it merely from the existence of a plugin or a setting
approving itself. This service is not a permission database or CLI approval action.

The target provider must match the native raw request. The host validates and
captures the exact raw pair and explicit JSON configuration before launch. No
Tracker, publication object, callable, credential environment or live mutable
mapping is serialized. Invalid configuration data is an
`invalid_provider_config` outcome before any child starts. Plugin mutation of its
private decoded configuration cannot affect the caller or another invocation;
plugins must nevertheless respect the SDK's read-only configuration contract.

`expected_plugin`, when supplied, binds the complete supported API/provider/
implementation/description-schema identity. Without it, the loaded identity is
captured and still independently bound to the provider and supported API. It is
not inferred to be an approval receipt or execution evidence.

## Isolated interpreter and channels

Each request uses the **running Python executable** with `-I -S -B -u -X utf8`.
The bootstrap exposes the running queuetie package and that interpreter's explicit
installation directories, not the host's arbitrary `sys.path`, `PYTHONPATH`, user
site, `.pth` execution, `sitecustomize`, or the project working directory. Installed
provider dependencies must be available through those explicit directories or the
selected package root. Arbitrary editable-dependency `.pth` hooks are not run.

The child works in a newly created private temporary directory. It receives a
minimal explicit environment: private HOME/TMPDIR, the platform's default PATH,
and C locale with Python UTF-8 mode. Ambient credentials and Python/Git/shell
configuration variables are not forwarded. Standard input is `/dev/null`.
Unrelated inherited file descriptors are closed. The worker's two protocol
handles are made non-inheritable before importing the plugin.

There are **four independent pipes**: host-to-worker control, worker-to-host
control/results, incidental stdout, and incidental stderr. Native writes to file
descriptors 1/2, import-time prints, `sys.__stdout__`, binary output and exit-time
chatter remain incidental bytes; none is interpreted as protocol JSON or emitted
automatically by the host. Captured bytes are returned separately. They are not
terminal-safe text and must not be dumped into a CLI envelope or terminal.

## Framing and state machine

Every control/result message is one bounded UTF-8 JSON object preceded by an
unsigned four-byte big-endian length. Empty or oversized frames, truncated data,
duplicate decoded keys, unknown fields, unsupported versions and extra terminal
messages fail explicitly. Complete request and result frames each have a 1 MiB
budget, including their envelopes; the existing description-depth limit remains
32 containers. The raw specification still has its native 16 KiB UTF-8 bound.

One fresh worker handles exactly one request:

1. **Hello.** Before any candidate import, the worker reports protocol/API version
   and the host-generated correlation token. Only a valid hello releases the
   captured request to the child.
2. **Load.** The worker checks the request, imports only the selected target, and
   validates the export, provider identity, supported API and parser interface.
   An import/interface failure returns a typed failure without a loaded identity.
3. **Loaded/parse acknowledgement.** The worker sends its complete checked SDK
   identity. The host independently verifies it and sends a parse acknowledgement.
   No parser call is made before this acknowledgement.
4. **Result.** The worker calls the parser once and passes its return/exception
   through the existing strict boundary. The host revalidates the reply against
   the correlation token, exact original pair and loaded identity.
5. **Finish.** A complete reply, clean protocol EOF and zero worker exit status are
   all required. A valid-looking reply followed by nonzero exit, another frame or
   trailing partial data is not accepted as success.

No pickle, shell command, expression evaluation, serialized callable or execution
request for a model is part of the protocol. JSON descriptions remain derived
interpretations, not authenticated API requests.

## Typed failures and returned report

`WorkerExecution` contains `resolution`, raw `stdout`/`stderr` bytes, the actual
worker PID/return code when available, the last host-observed phase, and separate
capture-truncation and observed-EOF completeness flags. Effective immutable limits
and actual cleanup observations are returned separately. Raw streams are excluded
from its representation.
Every model failure retains the host-captured pair and has a null description.

| Failure | Model outcome reason |
| --- | --- |
| Caller declined approval | `provider_untrusted` with status `unvalidated`. |
| Invalid host JSON configuration or plugin configuration rejection | `invalid_provider_config`. |
| Missing imported dependency | `missing_dependency`. |
| Unreadable, changed, mislocated, syntactically broken or failing import | `import_failed`. |
| Missing/wrong export or incompatible interface | `invalid_plugin_interface`. |
| Declared API not supported | `unsupported_api_version`. |
| Wrong provider or caller-bound implementation identity | `provider_identity_mismatch`. |
| Expected SDK model rejection | `invalid_model_spec` with status `invalid`. |
| Unexpected parser exception | `plugin_exception`. |
| Malformed SDK return/expected-error diagnostics | `invalid_plugin_result`. |
| Invalid handshake, acknowledgement, frame or bound reply | `worker_protocol_error`. |
| Worker launch/channel failure, `SystemExit`, child interrupt, abrupt exit or signal | `worker_terminated`. |
| Effective execution/result/capture/depth limit exceeded | `worker_timeout` or `worker_output_limit`. |
| Tighter host request limit exceeded before launch | `worker_input_limit`. |
| Host cancellation token set | `worker_cancelled`. |

Only expected SDK rejection messages enter structured diagnostics. Unexpected
exception strings and tracebacks are not copied into model diagnostics. A child
may independently print a traceback or other content to its captured stderr;
that stream remains untrusted data, not the resolution message.

Host-side `KeyboardInterrupt` propagates after attempted worker cleanup rather
than being relabelled as an invalid model. Child `SystemExit(0)` is still an
unsuccessful interpretation, even though zero is normally a successful process
exit. If a child calls `os._exit` or is signalled, the actual exit code is retained.

## Bounded containment and remaining work

Task 14.04 replaces fixed emergency-only handling with a captured policy and
qualified cancellation/cleanup service. Defaults remain five seconds, 16 KiB raw
specifications, 1 MiB replies, 32-container descriptions and 64 KiB incidental
prefixes per stream. Projects cannot weaken user ceilings or change shutdown
budgets. A result is not accepted after timeout/cancellation or a failed cleanup.

See [limits and cleanup](PROVIDER-LIMITS.md) for exact ranges, host API, EOF versus
truncation, TERM/KILL/reap behavior, and the original-group versus escaped-group
boundary. It remains fault containment for explicitly trusted code, not a
security sandbox. Configuration discovery, stored trust and lazy provenance are
separate tasks. Task 16.01 now connects workers to explicit model authoring
according to policy; model-free and explicit-skip operations remain provider-free.

## Verification and reproduction

```bash
python3 -B scripts/test.py --pattern 'test_provider_worker*.py'
python3 -B scripts/test.py --pattern 'test_provider_*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

[Real-worker tests](../tests/test_provider_worker.py) cover exact requests,
configuration isolation, binary/import/parse logs, source hashes and stale pyc,
file and package selection, missing dependencies, interface errors, expected and
unexpected parse failures, SystemExit/interrupts/signals, inherited handles,
ambient import/environment traps and basic emergency guards.

[Protocol tests](../tests/test_provider_worker_protocol.py) use real adversarial
peer processes to verify hello/loaded/ack sequencing, premature or forged success,
wrong identities, malformed/truncated/duplicate messages and post-result exits.
The [same scenario](../tests/provider_worker_scenario.py) runs in source, a fresh
wrapper interpreter, and the isolated wheel built from a verified extracted sdist.
Its host must emit exactly one JSON document with no plugin chatter, and report
both host and worker module origins from the actual tested installation.

Python's [interpreter options](https://docs.python.org/3.13/using/cmdline.html),
[subprocess API](https://docs.python.org/3.13/library/subprocess.html), and
[import machinery](https://docs.python.org/3.13/library/importlib.html) describe the
underlying mechanisms and limitations. Tests qualify this implementation only on
the recorded interpreter/platform; they do not claim universal sandboxing or
close the independently tracked platform work.

## Separate interface inspection (15.07)

`inspect_provider(target, approved=..., expected_plugin=..., user_limits=...)`
returns a `WorkerInspection` with a strict `ProviderInspection`, not a fake model
resolution. The distinct request kind `inspect_request` carries only the exact
target, API/protocol versions, correlation and optional expected plugin identity.
It contains no raw model pair or provider configuration. After the worker imports
and validates the object, the host acknowledges the loaded identity with `inspect`
(not `parse`). The response is a strict `provider_inspection` message whose scope
is `import_and_interface`, with `parser_called: false` and no description.

Premature success, wrong phase/correlation/identity, unexpected model replies,
extra fields, trailing frames and abnormal termination are rejected. The same
execution deadline, user ceilings, private pipes, captured stdout/stderr, cancellation
and bounded process-group cleanup apply. Import-time user code can have arbitrary
effects; interface inspection is not a sandbox, validation or conformance claim.
Unapproved inspection never opens or executes a candidate.
