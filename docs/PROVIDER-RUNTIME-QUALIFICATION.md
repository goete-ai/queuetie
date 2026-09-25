# Provider runtime qualification — 14.08

Task **14.08** adds integrated, offline evidence for the completed callable runtime
and public administration paths. It does not change production execution rules,
implement a first-party model provider, or close gates G14.1/G15.1. The focused
worker, registry, trust and conformance suites remain required.

## Reproduce

From a checkout or extracted source distribution with the local build backend
installed:

```sh
python3 -B scripts/verify_provider_runtime.py --output /tmp/queuetie-runtime-evidence
python3 -B scripts/verify_provider_runtime.py --mode wheel --output /tmp/queuetie-runtime-wheel
python3 -B scripts/test.py --pattern 'test_provider_runtime*.py'
python3 -B scripts/test.py
```

Use a new evidence directory for each attempt. Output belongs outside source
inputs, or under `build/` or `verification/`. The runner does not overwrite old
attempts. Missing prerequisites, interrupted runs, incomplete reports and changed
inputs are failures, not skipped or inferred passes. A one-mode run establishes
only that mode; `all` (the default) requires all three.

The runner creates disposable environments, uses local setuptools/wheel builds,
and disables index access and dependency installation. It never installs into the
invoking interpreter. There are no service credentials, live model requests,
automatic approvals of real plugins, or throughput thresholds.

## Three actual installation modes

| Mode | Application under test |
| --- | --- |
| `source` | A verified source copy, loaded by a fresh interpreter from an unrelated directory. |
| `wrapper` | The real Bash wrapper, newly bootstrapped and subsequently reused without changing its bootstrap marker. |
| `wheel` | An isolated installation of a wheel built from a verified, extracted source distribution containing all maintained inputs. No application source is on the target's import path. |

The same corpus, runtime driver, CLI probes and process-tree scenario run in every
mode. Reports verify the running package location and interpreter. Source and
installed application bytes are checked before and after. Qualification plugins
live in disposable projects, never in the delivered `provider_plugins` package.
The broader five-mode discovery/packaging matrix is owned by
[15.08](PROVIDER-DISCOVERY-QUALIFICATION.md), not duplicated here.

## A reusable hostile corpus

The [data corpus](../tests/fixtures/provider_runtime/matrix.json) and
[literal source template](../tests/fixtures/provider_runtime/hostile.py) supply 26
independent conditions. The host renders source bytes but never imports them.
All executable fixtures except the deliberately untrusted one are explicitly
captured and approved in a disposable user-local store. The disabled fixture
also has an approval, proving that authorization does not bypass disabling.

| Condition | Required resolution |
| --- | --- |
| Missing, untrusted, disabled | `unvalidated`, with distinct reasons and zero workers. |
| Healthy or bounded noisy plugin | `valid`, preserving the exact specification. |
| Invalid Python or import exception | `plugin_error / import_failed`. |
| Missing dependency | `plugin_error / missing_dependency`. |
| Missing export or invalid signature | `plugin_error / invalid_plugin_interface`. |
| Wrong provider identity or API version | Distinct identity/API errors, before parsing. |
| Unexpected parser exception | `plugin_error / plugin_exception`. |
| Expected specification rejection | `invalid / invalid_model_spec`. |
| Expected configuration rejection | `plugin_error / invalid_provider_config`. |
| Wrong result type, non-finite number, cycle, excessive depth or size | `plugin_error / invalid_plugin_result`, never a partial description. |
| Import or parser hang | `plugin_error / worker_timeout`. |
| Abrupt process exit | `plugin_error / worker_terminated`. |
| Stdout or stderr flood | `plugin_error / worker_output_limit`, with bounded captures. |
| Cancellation after an actual parse barrier | `plugin_error / worker_cancelled`, with completed cleanup. |

A valid provider executes **after every case**, including errors, to show that
unrelated providers remain usable. Every result retains the exact raw pair,
including BOM, Unicode, CRLF, significant whitespace and literal interpolation
syntax. Failed results have null descriptions. Binary import/parser chatter is
checked as separate captures, never accepted as protocol data or printed as CLI
output. Failure expectations belong to this test harness: they do **not** make a
crashing provider conformant.

## Bounded work, not a timing benchmark

Counters wrap real discovery and execution methods without substituting results.
Each direct resolution performs one discovery and at most one worker execution;
missing/untrusted/disabled cases perform no execution.

Within a coherent invocation, **64 identical successful requests use one worker**
and produce 63 cache hits. Each request retains the current two discovery checks
(before and after resolution), so the expected count is **128**, not zero or 64.
The check also requires detached results, bounded retained bytes and entries, and
release of cached entries at scope close. Two retries of an unexpected plugin
failure require two fresh workers and retain no cached result.

Thirty no-override, inspect-only and skip-mode requests require **zero discovery
calls and zero workers**. These are structural call-count assertions, not claims
about wall-clock speed, RSS, or universal provider determinism. The deliberately
blocking fixtures use tighter worker deadlines; generous outer deadlines detect
a hung qualification run rather than serving as performance thresholds.

Every recorded direct worker must already have been reaped, have no cleanup
errors, and retain no more than the configured capture budget. On systems with
`/proc/self/fd`, the driver additionally checks that descriptor counts do not grow.
Where that interface is absent, the report says the observation is unavailable;
it does not claim a file-descriptor measurement.

## Public commands and positive audit controls

Each mode executes eleven ordinary tracker probes, two metadata-only provider
views, twelve hostile/healthy administration probes and twelve interleaved healthy
inspections: **37 actual CLI commands**. Tracker authoring, raw inspection,
planning, synchronization, checking, context, completion and reopening must remain
usable with the hostile corpus present. The stored request deliberately names a
hanging provider, without triggering provider validation.

Read-only administration is checked against both tracker and user-authorization
bytes. `show --load` verifies interface-only behavior; parser faults are exercised
by `check --suite` with positive-echo and negative-rejection expectations, each
run twice in fresh workers. A
crash or rejection therefore fails conformance, while the typed reason remains
available. The next healthy inspection must still succeed. Success and failure
retain the existing JSON envelope, exit status and stdout/stderr separation.

A temporary startup hook guards ordinary and metadata-only commands. The wrapper
uses its disposable source startup directory because it intentionally replaces
ambient `PYTHONPATH`; other modes prepend only the isolated hook location. Receipts
bind the hook to the actual CLI PID, a unique invocation token, package location
and interpreter. Forbidden attempts are logged even if application code were to
catch the hook's exception. Ordinary tracking must not import provider-service
modules, scan candidate directories, read or execute provider source, start a
worker, or access the network. Metadata administration may use discovery services,
but still may not read/execute source or start workers.

Six deliberately failing subprocesses positively test service imports, directory
discovery, source reads, direct execution, worker launch and network lookup. Their
specific audit events and nonzero results are required evidence. The hook is
removed in `finally`. Instrumentation applies to these test invocations; it is not
an operating-system security boundary or a proof about arbitrary startup code.

## Process-tree scope

The qualification reuses the existing
[14.04 process-tree scenario](../tests/provider_worker_limits_scenario.py)
unchanged under each interpreter. Its six cases cover cancellation, leader exit,
success with a child, flooding, a host interrupt, and a deliberately detached child.
Workers and supported process-group descendants must be stopped. The direct
worker must be reaped; Linux's disposable **test supervisor only** acts as a
subreaper to observe and reap orphaned fixture descendants.

A child that deliberately creates a new session is an explicit negative scope
control. It remains outside product process-group cleanup and is killed by the
test supervisor. Production does not acquire a global signal handler or subreaper.
This remains fault containment for trusted code, **not a sandbox**. Results record
the actual process scope rather than inferring stronger isolation.

## Evidence and regression ownership

The runner records the corpus fingerprints, complete typed results, per-call
counts, bounded worker observations, CLI channels, audit receipts/positive
controls, process-tree observations, build commands, package identity and input
preservation. Validators reject missing or repeated cases, changed raw requests,
wrong outcomes, extra worker calls, missing teardown, exceeded budgets and partial
runs. The source tests include negative evidence mutations and guard controls.

| Existing owner | Continued responsibility |
| --- | --- |
| `test_provider_worker*.py`, `test_provider_limits.py` | Worker protocol, exact boundaries, phase deadlines, cancellation and cleanup fault injection. |
| `test_provider_registry.py`, `test_provider_trust.py` | Ambiguity, bindings, independent authorization, changed artifacts and revocation. |
| `test_provider_results.py`, `test_provider_transport.py` | Strict JSON and typed wire/result validation, including hostile frames. |
| `test_provider_resolution.py`, `test_provider_invocation.py` | Host provenance, coherent freshness, bounded reuse and mutation isolation. |
| `test_provider_conformance.py`, `test_provider_admin.py` | Explicit finite corpora, identity/determinism checks and administration semantics. |
| `test_provider_runtime_qualification.py`, `test_provider_runtime_integration.py` | This combined fault/fast-path corpus and actual installation workflow. |

Record OS, Python version, privilege level and build prerequisites for each run.
Linux evidence does not establish macOS or minimum-Python runtime acceptance.
Those platform gates, final provider gates and production first-party plugins
remain separate tasks.
