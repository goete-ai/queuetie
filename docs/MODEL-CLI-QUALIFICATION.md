# End-to-end model CLI qualification

Task **16.08** adds one continuous local-provider workflow and a maintained runner.
The same scenario is executed against copied source, a fresh and subsequently
reused Bash wrapper, and an isolated console script installed from a wheel built
from the verified source distribution. It does not substitute tests of individual
helpers for public-command integration, replace the inherited focused suites, or
qualify the semantics of first-party providers.

## Reproduce

Use Python 3.11 or newer on a supported POSIX environment. No credentials, package
index, provider CLI, SDK, or live account is needed. Only the wheel mode, and so
the default run of all three modes, builds packages and needs the local build
prerequisites in `requirements-dev.txt` already installed. Source and wrapper
runs skip that setuptools/wheel probe and record `build_dependencies_required:
false` in the report's environment. A run that includes the wheel mode without the
backend still stops with `setup_error` (44.14).

```bash
# All three installation modes, retaining every command and its outcome:
python3 -B scripts/verify_model_cli.py --output /tmp/queuetie-model-cli
# A single installation mode during development:
python3 -B scripts/verify_model_cli.py --mode wrapper --output /tmp/queuetie-wrapper-cli
# Focused tests, including evidence validation and full-command regressions:
python3 -B scripts/test.py --pattern 'test_model_cli_workflow*.py'
# The complete bundled test suite (also includes the installed-wheel scenario):
python3 -B scripts/test.py --json-report /tmp/queuetie-full-tests.json
```

Use new evidence destinations. Existing evidence is never overwritten. A focused
run is not a complete-suite or multi-platform release result. `result.json`
records the actual Python executable/version, OS, architecture, Bash/Git/backend
versions, UID, timestamps, source manifest, per-mode outcomes, and unavailable
platform rows. A local runtime matching a row's Python/system/architecture does
**not** imply that its named CI runner was executed. Source input drift, setup
failures, incomplete execution, and interruption fail qualification rather than
becoming skips or placeholder passes.

## The continuous scenario

`tests/model_cli_workflow_scenario.py` owns eight ordered phases, **103 CLI
commands**, **40 named assertions**, **six coordinated concurrency checks**, and
**six host audit controls**. The project, requests, trust records, archived task,
and revision history carry forward between phases:

| Phase | Real-command coverage |
| --- | --- |
| Standalone | Missing/untrusted requests, strict failure with original request, no implicit CWD configuration, and no tracker creation. |
| Discovery and trust | Metadata-only list/show, explicit artifact review and fingerprint approval, revocation, and exact inline/file/stdin specifications. |
| Authoring | Auto/required/skip policies; project default versus invocation override; atomic pair replacement and clearing; identical-request no-op; shared batch preview and rejected batch without partial publication. |
| Inspection | Raw provider-free views versus explicit local resolution, provenance, selection, unchanged scheduling, exact text, escaped human output, and page-scoped interpretation. |
| Checks | Live/completed/archived/all scope, strict unvalidated failure, exact pair unit policy without workers, read-only checks, and retained archived failures after live repair. |
| Publication | Independent title edit, helper replacement, revocation, configuration rebinding, competing model pair, and an actual worker proving that the writer lock is not held around interpretation. |
| Ordinary workflow | Broken provider fixture beside help/version, authoring without model changes, raw inspection/planning/selection, notes, deferrals, completion/reopening, remove/restore, clearing, sync, and structural checks. |
| Controls | Deliberate blocked network attempts in the host and real fixture worker; deliberate forbidden imports, discovery, source reads, provider execution, and worker creation. A healthy request and final generated/evidence check follow. |

The specification contains BOM, Unicode, CRLF, whitespace, terminal controls,
Markdown delimiters, and shell-looking literals. Captured text is not normalized
or expanded. The synthetic provider returns local descriptions and controlled
invalid/crash outcomes; its private chatter cannot corrupt either CLI stream.

Every normal command has a real-PID, unique-token audit receipt and the canonical
version-1 success/error stream checks. Read-only operations compare project and
user configuration/trust files, including bytes, modes, and modification times.
Provider-free operations also compare fixture execution records. Rejected
publication compares the tracker against the state **after** the independent
writer/change, preserving the concurrent work rather than expecting rollback.
Bounded waits use actual handoff/worker readiness markers, not an assumed delay.

## Offline and isolation boundaries

Command/build environments are constructed from a small allowlist. Ambient
provider credentials, proxies, package-index settings, shell startup hooks, and
unrelated interpreter/runner settings are not forwarded. Private temporary HOME,
XDG configuration, and XDG state directories isolate trust from the caller.
Package installation explicitly uses `--no-index --no-deps`; setup and command
network hooks reject Python socket/DNS operations before I/O and are verified by
positive controls. Setup also denies pip's local loopback/ephemeral capability
probe before binding, records it separately from DNS/connections, and allows pip
to proceed without IPv6 capability; wildcard/nonlocal bindings remain failures.
The wrapper starts without a virtual environment, has no
runtime dependency downloads, and must preserve its bootstrap receipt on reuse.

The actual provider worker intentionally runs with `-I -S`, bypassing host
startup hooks and receiving the application's minimal worker environment. The
local synthetic fixture therefore has its own positively controlled socket/DNS
audit hook and asserts that no credential-bearing environment is present. These
are execution checks for this offline scenario, **not an operating-system sandbox
or a promise to contain arbitrary native code**. Wrapper bootstrap and the bundled
`venv`/`ensurepip` initialization use isolated Python startup; their local setup is
not represented as application-provider worker auditing. The existing read-only
`git -C <project> rev-parse --verify HEAD` probe is allowed; other subprocess work
is forbidden in ordinary/metadata-only command guards.

Instrumentation is test-only. It never alters a provider decision, approves code
implicitly, changes publication behavior, or persists an interpretation. Wrapper
startup hooks are created only in disposable source copies and removed in
`finally`; installed-wheel tests add only the test hook directory to `PYTHONPATH`,
never source runtime modules. Every actual command must report the expected
package origin and environment prefix. Copied source and installed package files
must remain unchanged.

## Evidence and scope

`source/`, `wrapper/`, and `wheel/` contain full scenario receipts and setup
commands, while the top-level result binds the source manifest and reports the
actual installation modes. Wheel evidence includes the source-distribution and
wheel hashes and verifies every curated source input before building from the
extracted distribution. Reports retain failures and incomplete phases; strict
validation rejects missing or duplicate commands, wrong PID/token/origin,
contaminated streams, unexercised guards, phantom barriers, and missing cleanup.

The baseline and complete-source test runs, implementation diff, preservation
checks, native tracking receipts, and current environment limitations are retained
under `verification/task-16.08/` in the task bundle. Exact-ZIP verification is kept
alongside the immutable ZIP rather than inserted into the artifact it verifies.

Task 16.08 completes this focused integration qualification only. The separate
[G16.1 acceptance crosswalk](MODEL-CLI-ACCEPTANCE.md) reviews the complete model-cli
sequence using this runner and current full-suite evidence; live gate status is
recorded in TASKS and DONE. Unexecuted platform gates and subsequent first-party
provider tasks remain open. Package version and CLI contracts remain unchanged
at **0.20.1**.
