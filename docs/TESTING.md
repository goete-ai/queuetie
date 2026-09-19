# Verification — queuetie 0.10.0

## Run the tests

```bash
python3 scripts/test.py
```

This discovers every bundled unittest against local sources. Behavioral tests use
the standard library. The source-distribution/wheel installation test also needs
setuptools, declared in requirements-dev.txt; it explicitly skips only when that
backend is absent. The release environment supplies it, so distribution coverage
must actually run. Wrapper and installation tests disable package-index access.

The release's actual results, interpreter/platform, test count and exit status
are in [verification/result.json](../verification/0.10.0/result.json), with the
[full log](../verification/0.10.0/unittest.log). The input manifest records tested inputs;
the final [source manifest](../verification/0.10.0/source-inputs.json) records packaged
files. Fresh-extraction checks write their transcript and result to the requested output
path; the final report is distributed alongside the ZIP. A passing existing suite is not a claim that future roadmap
features or known audit repairs are implemented.

## Coverage

The inherited 46 workflow regressions remain in tests/test_workflow.py, adapted
to current command/API spelling. Product, command, removal, Plymux fixture,
wrapper and installation tests are all retained. None is replaced by a planning
check or deleted merely to make sequence ordering pass.

Sequence tests exercise create/edit/remove/inspect, no-Git use, ordered completion
and selection, independent branches, external dependencies, automatic gates,
optional-policy conflicts, completed prefixes, active-work guards, repeated edits,
unknown/retired IDs, invalid CLI combinations, CRLF/Unicode, fenced examples,
reserved structure, custom paths, interrupted publication and concurrent appends.
They assert preservation of task definitions, journal bytes and state when editing
or removing only the sequence container.

Backlog tests validate detailed acceptance/test/boundary text, full recommendation
coverage, nine distinct sequences and explicit optional Group 90. A real subprocess
run creates the entire frozen backlog through 51 public CLI invocations in a
fresh temporary target. Assertions compare its definitions, dependencies, actual
membership and generated TODO with the input. Repeated seeding or orphaned input
is refused without resetting or overwriting a user's project.

Integrity coverage adds lossless journal parsing, strict versus unknown-evidence
policy, repeated identical/no-message completion cycles, ledger corruption,
evidence-first recovery at all five before/after publication boundaries, conflicts
on every captured input, and repeated interruption. Shared-read tests use spawned
processes and explicit pipe barriers rather than sleep-based timing assertions.
Comparison cases cover scheduling metadata, task/sequence order, meaningful prose,
invalid input and byte/mtime preservation. Workflow fixtures now explicitly create
the required journal; interruption assertions inspect pending receipts rather
than treating partial publication as an ordinary readable state.

The test runner is import-safe for spawned workers, preventing child processes
from recursively executing the entire suite. Installed-wheel acceptance combines
handwritten notes, repeated identical completion cycles, a real installed-process
failure injection, sync recovery, strict checks, payload corruption and priority-only
comparison. All those commands run outside the source tree.

Distribution checks inspect source members and executable modes, build and install
a wheel in a clean venv, and exercise tasks/sequences from outside the source tree.
Source distributions include the root self-tracking files, seeder and its frozen
input; wheels contain the reusable runtime package, console entrypoint and optional Bash-completion asset.

Lifecycle coverage adds impact diamonds, unit inheritance, automatic/final gates,
sequence suffixes and optional branches; required rationale and exact decisions;
identical-message completion cycles, manual recheck detection, legacy evidence;
archived identity/CRLF/Unicode/deferral round trips, marker and dependency conflicts,
concurrent restoration, and no-side-effect previews. Before/after fault injection
covers each changed publication stage, exact command and sync recovery, repeated
interruption, changed inputs and semantically altered receipts. History tests cover
same-second ordering, unknown legacy provenance, retained prose and malformed data.
The installed-wheel scenario exercises correction/history with an actual sequence,
completed gate, independent active work and a recoverable process interruption.

Discovery tests exercise all lifecycle/eligibility combinations, detached rows,
validated archive reuse, Unicode/CRLF, literal phrase boundaries, repeated filters,
natural-ID and stable tie ordering, page counts/offsets and invalid combinations.
Dependency tests cover shortest-path diamonds, explicit and derived edge kinds,
sequence order independent of IDs, joint-unit inheritance, completed/removed items,
optional/deferral policy and planner-consistent conditional readiness. The complete
391-task Plymux fixture is inspected without changes.

`tests/discovery_scenario.py` is shared by the source CLI integration test, the
isolated installed-wheel test, and the reproducible gate runner. It creates mixed
pending/done/removed/optional work through commands, checks byte/mtime preservation,
and verifies the hypothetical ready delta against an actual single completion.

```bash
python verification/0.10.0/gate_acceptance.py
python verification/0.10.0/verify_archive.py /path/to/queuetie-0.10.0.zip --output /tmp/archive-check.json
```

## Scope and limits

Release execution here uses Linux x86-64 and Python 3.13.5. The minimum Python
version and macOS execution remain tracked in 07.01; neither is claimed as having
run in this environment. Native Windows and arbitrary network filesystems are not
supported by the current POSIX-locking implementation. Fault-injection tests show
specific recovery behavior, not universal multi-file atomicity or protection from
all noncooperating editors. See [architecture](ARCHITECTURE.md).

Original Plymux fixtures are unchanged regression inputs. Their historical command
text and implementation evidence do not assert present queuetie capabilities,
and no Plymux application test is run by this project. Negative tests intentionally
exercise invalid arguments, failed dependency installation and injected writes;
those expected outcomes are neither test failures nor skipped tests.


## Capture verification

`test_allocation.py` and `test_capture.py` cover automatic/explicit ID capture,
live and archived numeric reservations, retained anchors, large decimal components,
concurrent callers, interruption candidates, groups/children, optional policy and
sequence appends. `test_text_input.py` exercises stdin/file equivalence, Unicode,
CRLF, empty/invalid/broken input, literal dash filenames, binding changes, and a
real slow-pipe barrier with an independent writer.

`test_authoring.py` uses the bundled deterministic `fake_editor.py` executable.
It checks seed text, private permissions, argv quoting, no implicit invocation,
non-TTY use, cancellation/failure, atomic saves, invalid/nonregular outputs,
unchanged text, cleanup and publication errors, target/lifecycle conflicts,
unrelated writer progress, and delayed allocation. Tests explicitly release
barriers; timeouts are hang guards, not performance assertions.

`capture_scenario.py` combines newcomer capture, retirement, sequences, four
simultaneous additions, stdin, editor completion and concurrent conflict recovery.
The ordinary CLI test and the isolated installed-wheel test run the same scenario.
Fresh-wrapper acceptance for this release exercises the combined polish and JSON scenarios;
source and installed-package capture remain in the full suite. The final
counts/outcomes are recorded under verification/0.10.0 rather than assumed here.
Linux execution is evidence only for the recorded interpreter/platform; macOS
and Python 3.11 execution remain pending in task 07.01.


## Waiting verification

`tests/test_deferrals.py` covers indefinite and commit modes, actual Git ancestry,
no-Git and unborn directories, explicit-mode validation, mixed joint-unit waits,
optional/current work, completed and archived histories, schema preservation,
concurrency, and failures before and after state/TODO publication. Earlier commit
expiry regressions now explicitly request five commits instead of relying on the
previous default; those assertions and cases remain in the suite.

`tests/waiting_scenario.py` is the shared real-command acceptance case. The source
CLI integration test, installed-wheel test, and fresh-wrapper gate execute it in
separate disposable projects. It checks no-Git sequence eligibility and retained
notes, unborn repositories, real first-parent merge counting, rewritten anchors,
mode changes, cancellation, and restoration without silently reinstating waits.

The release-specific evidence is under `verification/0.10.0/`. Earlier exploratory
runs are retained with their actual outcomes; only the final full run is release
passing evidence. Platform execution is limited to the interpreter/OS recorded in
that result. The pending platform-matrix task is not closed by this feature work.


## Command-contract and polish verification

The current `test_contract.py` cases exercise every canonical verb and distinguish
valid empty data, comparison differences, usage errors, identity/prerequisite
failures, publication conflicts, pending recovery, broken pipes and interruption.
Expected errors are assigned codes at their source, not classified by English text.
The editor regressions retain diagnostic output separately on JSON-mode failures
with redirected stderr, exposing the private draft/output paths as structured data.
Interactive editors retain TTY access. JSON success diagnostics do not enter stdout.

`test_previews.py` checks the shared staged-generation path for tasks and sequences,
exact field/message/diff output, no-op and retry cases, no reserved ID, graph and
journal validation, changed inputs, pending recovery, and byte/mtime preservation
including a missing lock file. Previews cannot invoke an editor or finish recovery.

`test_defaults.py` verifies all three settings, partial/builtin fallback, explicit
flag precedence, raw-config preservation, rejection of invalid values, and every
mutation's regenerated TODO. Changing default priority/group affects new items,
not existing task identities or priorities. `test_shell_completion.py` exercises
parser-derived vocabulary, appropriate task/sequence candidates, choices and path
quoting through the real Bash asset, with isolated Python lookup and no bootstrap,
repair, content execution or project writes.

`tests/polish_scenario.py` combines nondefault paths/settings, JSON and human-facing
command responsibilities, previews and actual publication, lifecycle cycles,
completion lookup and journal preservation. The source module and isolated installed
wheel run it through the suite. `verification/0.10.0/gate_acceptance.py` additionally
runs it and `contract_scenario.py` through a freshly bootstrapped source wrapper.
`verify_archive.py` tests the exact ZIP and verifies its packaged input hashes.

Run `python verification/0.10.0/run_checks.py` to record a full-suite log and hashes
before and after execution; the report rejects a changing set of tested inputs.
Development failures remain in the evidence directory with their actual outcomes.
They do not count as passing evidence. Only a completed final run and its explicit
installed-package and wrapper checks establish this release's verification.

Bash completion is shipped for Bash only. The script uses Bash 3.2-compatible syntax,
but this release's executable shell evidence is Bash 5.2 on Linux. macOS, Bash 3.2,
zsh and fish are not claimed as tested; the latter two have no shipped asset.
