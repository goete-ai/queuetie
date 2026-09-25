# Provider runtime and conformance acceptance — G14.1

G14.1 accepts the typed, bounded, lazy provider-execution contract delivered by
**14.01–14.08**, with reusable third-party authoring and installation evidence.
It is an acceptance gate, not a new model executor or a whole-project release.
[TASKS](../TASKS.md#todo-g14-1) and [DONE](../DONE.md) own the live completion state;
[gate evidence](../verification/gate-G14.1/README.md) records the actual commands,
per-case outcomes, accepted input identities and platform limitations.

The declared package version remains **0.20.1** for this development snapshot.
Original 0.20.1 installations do not provide this extension API. Group 15 supplies
the implemented discovery, trust, configuration and administration dependencies;
this gate does not close **G15.1**. Group 16 task-model policy integration and the
five production first-party providers remain separate work. In particular, raw
model overrides still work without a plugin, and ordinary task operations do not
invoke providers even when an authoring policy has been configured.

## Acceptance crosswalk

Each row names maintained contracts, executable regression owners, and concrete
failure/boundary evidence. The gate checks these owners against **actual passing
case records from the current complete suite**, rather than accepting a filename,
a completed checkbox, or an old test count as proof. The machine-readable
crosswalk and its checked result are retained with the gate evidence.

| Member | Accepted contract | Continued executable ownership and boundary evidence |
| --- | --- | --- |
| 14.01 | [API v1](PROVIDER-API.md): structural `ProviderPlugin`, explicit interface checks, independent API/implementation/description versions, result and diagnostic types, distinct specification/configuration exceptions. | `test_provider_sdk.py` and its integration suite check implementations without inheritance, missing/wrong members, synchronous call signatures, provider/API mismatch, annotation safety, public exports and packaged `py.typed`. |
| 14.02 | [Strict results](PROVIDER-RESULTS.md): object-only bounded JSON, finite values, exact raw requests, detached typed outcomes, local validation scope and structured diagnostics. | Results/transport suites and installed acceptance cover duplicate decoded keys, non-finite numbers, cycles, size/depth limits, Unicode, spans, malformed replies and terminal controls. Failures retain the pair and a null description. |
| 14.03 | [Worker protocol](PROVIDER-WORKERS.md): selected approved code is loaded outside the host, identity acknowledged before parsing, private framed control/results independent of incidental output. | Worker/protocol/integration suites exercise import chatter and failures, dependencies, exports, identity/API mismatch, premature/trailing/malformed replies, `SystemExit`, abrupt termination and unrelated poisoned candidates. No mutable tracker/publication handle reaches the worker. |
| 14.04 | [Limits and cleanup](PROVIDER-LIMITS.md): one deadline across startup/import/parse/exit, user-bounded result/capture/depth budgets, cancellation and scoped process-group cleanup. | Limits, worker-bounds and process-tree integration suites cover near-limit success, floods, hangs, leader exit, supported descendants, host interrupts, pipe handling, reaping and explicit incomplete/truncated capture observations. Project settings cannot raise user ceilings. |
| 14.05 | [Lazy resolution](PROVIDER-RESOLUTION.md): selection plus independent authorization, host-assembled artifact/dependency/configuration provenance, typed absence/disabled/untrusted/ambiguous/failure reasons and no fallback. | Resolution/integration tests plus registry/trust/configuration owners check all origins, bindings, loaded identities, changed source/helpers/approval/configuration, detached results, standalone/task callers and no work for absent/inspect/skip requests. |
| 14.06 | [Coherent invocation reuse](PROVIDER-INVOCATIONS.md): exact request and implementation identities, bounded invocation-local retention, detached reports, generation checks before reuse. | Invocation/integration tests check repeated calls, provider/config/version/schema differences, Unicode/whitespace/line endings, helper and approval changes, eviction, concurrent callers, cancellation and mutation isolation. A reused result retains its original worker provenance. |
| 14.07 | [Author conformance](PROVIDER-CONFORMANCE.md): strict data-only expectations, positive/negative cases, explicit authorization, fresh-worker repetition and loaded-identity checks. | Conformance/integration suites and installed-distribution acceptance build/install both teaching examples, reject malformed corpora before execution, and detect changed artifacts, nondeterminism and identity/version mismatch. A crash cannot be declared a conforming negative example. |
| 14.08 | [Integrated runtime qualification](PROVIDER-RUNTIME-QUALIFICATION.md): reusable hostile corpus, interleaved healthy providers, provider-free CLI paths, bounded work and teardown observations in three installation modes. | Runtime-qualification/integration suites run the same 26-condition matrix, 37 CLI commands and six positive guard controls per mode, with actual process/package receipts and the unchanged six-case process-tree scenario. Evidence validators reject missing or corrupted observations. |

These owners augment, rather than replace, the complete inherited test suite.
Group 15 dependency tests are checked where they support runtime guarantees; their
presence does not implicitly complete group 15's gate or any other task.

## Concrete fixtures and installation evidence

The [hostile runtime corpus](../tests/fixtures/provider_runtime/matrix.json),
[literal plugin template](../tests/fixtures/provider_runtime/hostile.py),
[runtime driver](../tests/provider_runtime_driver.py),
[public command scenario](../tests/provider_runtime_scenario.py) and
[process-tree scenario](../tests/provider_worker_limits_scenario.py) are reusable
inputs, not successful-results placeholders. Every fault is followed by a fresh
healthy interpretation. Missing, untrusted and disabled providers do not run.
Import/parse hangs, noisy binary output and cancellation are real child processes.

The teaching providers deliberately use different languages:
[demo_tokens](examples/providers/file/demo_tokens.py) accepts a model token with
an optional effort suffix; the [demo_json package](examples/providers/entry-point/README.md)
accepts strict JSON with profiles and numeric options. Their data corpora contain
14 and 19 cases respectively. The installed example is actually built from a
source distribution and installed in a disposable environment; listing does not
execute either example. They are not Codex, Claude, Grok, Kimi or DeepSeek plugins.

The maintained integrated runner executes copied source, a fresh/reused wrapper,
and an isolated installed wheel built from a verified, extracted source
distribution. It records actual interpreter and package locations, build commands,
all expected-success and expected-failure command outcomes, input preservation,
positive guard controls and process cleanup. A nonzero expected CLI outcome is
not a failed unit test; missing or incorrect evidence is.

Structural counters verify that 64 identical requests use one worker and 63 cache
hits, while retaining 128 before/after discovery checks. Thirty no-override,
inspection-only and skip requests perform no discovery or worker execution.
Unexpected failures are retried through new workers, not cached. These are
call-count and bounded-retention assertions, not throughput or process-RSS claims.

## Reproduce and close the gate

Use a non-root development interpreter with local `requirements-dev.txt`
prerequisites and ordinary, non-setgid temporary directories. Fresh output paths
preserve previous attempts. The integrated runner never downloads dependencies
or invokes a remote model service:

```bash
python3 -B scripts/verify_provider_runtime.py --output /tmp/queuetie-runtime-gate
python3 -B scripts/test.py --json-report /tmp/queuetie-runtime-full-suite.json
./queuetie check --generated --strict-evidence
./queuetie status --sequence provider-runtime --json
```

The integrated report's owner remains task 14.08; executing it is evidence, not an
automatic completion operation. The complete suite includes all focused owners,
conformance/example installation tests and the source/wrapper/wheel runtime cases.
The gate's recorded full run may split **whole test modules** into isolated groups;
it must reconcile the exact discovered case IDs against outcomes, once each, and
require zero failures, errors, skips, expected failures and unexpected successes.

Before completion, verify all eight members are complete, the qualified code and
fixtures match the reviewed source, every mapped owner passed, all promised
installation modes passed and the strict generated-view check succeeds. Only
then use `done G14.1 --message-file ...` through queuetie's own CLI. The completion
message names actual commands, fixtures, observed outcomes and limitations. It
must not mark G15.1, platform items or downstream tasks done.

## Delivery and preservation

Build using `scripts/build_bundle.py` and verify the exact ZIP, not a reconstructed
source tree. The gate evidence binds the source test generation to the delivered
code, tests, fixtures, documentation and executable modes. Between qualification
and completion only tracker-owned files may change. Prior task definitions,
completion records, journal bytes and earlier verification files are preserved.
Generated TODO and state are updated by queuetie, never by hand.

The final archive is checked for CRC and manifest agreement, freshly extracted,
and used for wrapper bootstrap/reuse, strict self-tracker checks and regression
execution. Exact commands and outcomes are recorded in the adjacent delivery
report; that report is not inserted back into the archive it identifies.
An identical rebuild confirms reproducibility for the same packaged inputs and
compressor, not a cross-toolchain reproducible-build guarantee.

## Accepted limitations and unqualified work

**Fault containment is not a sandbox.** The interpreter, standard library and
queuetie installation are trusted. Reviewed declared code/helpers/resources are
captured for approved execution; this is not proof of an arbitrary dependency
closure or a restriction on all actions trusted Python could perform.

Worker cleanup covers the direct child and supported original process group.
A deliberately detached child is outside that boundary and is cleaned by the
disposable test supervisor. Production installs no process-wide subreaper or
signal handler to claim stronger containment. Linux descriptor observations do
not establish equivalent measurements on other operating systems.

Finite conformance corpora and repeat checks are evidence for tested inputs, not
proof of universal determinism, absence of side effects or network isolation.
A valid local description is neither a ready authenticated API request nor proof
of credentials, model availability, account access or actual model execution.

The recorded qualification environment is **Linux x86-64, CPython 3.13.5,
non-root, offline local builds**. Python 3.11 grammar checks are not Python 3.11
interpreter tests. Python 3.11 and macOS execution remain unqualified; **07.01 and
G07.1 remain pending**. G15.1, group 16 policy integration, production first-party
plugins and all broader integration/release gates retain their own live status.
