# Native model metadata qualification

**Task 13.08.** This qualifies the native provider/specification field and its
existing task semantics. It does not implement provider validation, discovery,
trust configuration, first-party plugins, model execution, or a full release.
The group acceptance gate **G13.1** is a separate tracker item; this task does not
close it or the independent platform task **07.01**. The subsequent
[G13.1 acceptance](MODEL-ACCEPTANCE.md) reuses this workflow and records its own
full-suite and actual-installation evidence without changing these task boundaries.

## Reproduce the public workflow

Run from the source tree with Python 3.11 or newer and the local development
build prerequisites in `requirements-dev.txt`:

```bash
python3 scripts/test.py --pattern 'test_model_structural*.py'
python3 scripts/verify_model_metadata.py --output /tmp/queuetie-model-qualification
python3 scripts/test.py --json-report /tmp/queuetie-full-tests.json
```

Use new output paths. The qualification runner refuses to overwrite earlier
results. Its optional `--mode source`, `--mode wrapper`, or `--mode wheel` runs one
launch form for diagnosis; the default runs **all three**. A focused run is not
full-suite evidence, and a single launch row does not stand for all launch forms.
The maintained exact-ZIP verifier still runs the complete suite:

```bash
python3 scripts/verify_bundle.py /path/to/queuetie-source.zip \
  --output /tmp/queuetie-exact-archive
```

No package index is consulted by qualification. A missing build prerequisite is
reported as a setup error, not as a skipped success. Install prerequisites in the
chosen development interpreter explicitly before rerunning; the runner does not
install them for you. Run as a non-root user so permission regressions remain
meaningful. Use a normal temporary directory: an inherited setgid directory bit
can invalidate existing exact-mode editor assertions even when file permissions
are otherwise private. Preserve and explain such environmental results rather
than weakening those assertions.

## One scenario, three independent launch forms

`tests/model_structural_scenario.py` owns the complete public-command workflow.
It runs unchanged against a copied **source** module, a **fresh wrapper** whose
venv does not yet exist, and an isolated **wheel** installed from an extracted
source distribution. No copied source runtime is placed on the installed CLI's
Python path. The installed-module location is measured and checked against its
venv before the scenario starts.

The runner verifies every maintained source file's hash, size and mode inside
the sdist, rejects unsafe/duplicate archive members, and builds the wheel from
that extraction rather than from the development checkout. Source inputs must
remain unchanged. Build and install commands are recorded with their actual exit
statuses, logs and artifact hashes. Wrapper bootstrap is observed, not assumed
from the presence of a wrapper script.

The scenario checks ten connected phases:

| Phase | Public behavior exercised |
| --- | --- |
| Custom paths | TASKS, TODO, DONE, state and policy in nondefault paths; configured roadmaps, defaults, CRLF and file modes. |
| Authoring and agreement | Inline, file and stdin pairs with exact Unicode, BOM, whitespace, controls and comment delimiters; all four joint agreement states. |
| Batch edits, previews and no-ops | Explicit aliases, whole-pair replacement/clear, automatic IDs, exact before/after deltas and no unintended state/journal changes. |
| Invalid inputs | Partial/repeated/conflicting flags, malformed/oversized/blank text, nonexistent files and invalid batch members; no partial publication or reserved ID. |
| Inspection and comparison | Pair-or-null reports, filters/pagination, hierarchy, dependencies, gates/sequences, safe human/full generated views, exact model-only differences and equivalent source escaping. |
| Scheduling and optional work | Sequence-first strict next versus advisory planning, conflicts without model ranking, optional opt-in, selection, clearing, deferral and undefer. |
| Editors and notes | Description-only editing, editor/model composition and retryable progress notes without changing the request into execution evidence. |
| Completion and units | Completion/replay, partial joint completion, completed members in aggregation, membership edits and exact reopening. |
| Retirement and history | Preview, removal/restoration, reserved identities/aliases, historical versus current requests, completed-item archives and legacy absence. |
| Final integrity | Plugin-free read surfaces, strict generated/evidence checks, no pending receipts, retained handwritten history, CRLF and modes. |

All seventeen existing tracker verbs are exercised. The integrated workflow adds
to the earlier focused scenarios; it does not replace their detailed concurrency,
interrupted-publication, parser or scheduling-differential regressions.

## Prove provider independence, rather than merely omit plugins

The scenario creates deliberately broken matching candidates in the disposable
project directory, isolated user configuration directory, and the running
package's `provider_plugins` directory. Each location also contains a syntactically
invalid unrelated candidate. A real test distribution advertises a
`queuetie.providers` entry point targeting code that raises if executed. A second
provider identifier deliberately has no candidate anywhere.

These are **test fixtures**, not first-party plugins or a provider registry. They
are created only in disposable copies/installations. Existing hooks/candidate
files are never overwritten; fixture setup failures and scenario exit clean up
only the files the fixture created. User/source/runtime installations outside
those disposable locations are not modified.

A test-only startup hook blocks provider imports, dynamic imports, candidate-file
reads/execution, provider-directory enumeration, entry-point discovery and network
connection/name-resolution attempts. Every CLI process must produce a fresh
readiness receipt containing its actual PID and that invocation's nonce. An old
receipt cannot conceal a missing or failed hook. The wrapper's copied `src`
receives its hook because the wrapper correctly replaces ambient `PYTHONPATH`;
the installed row adds only the test-hook directory, never a source package.

Positive-control tests deliberately attempt the forbidden actions and require
detection. Other controls verify a failed startup, wrong process/nonce, changed
candidate, missing phase, absent command records and unexpected exit status cannot
produce passing qualification evidence. This instrumentation demonstrates the
specific exercised boundary; it is not a security sandbox for arbitrary code.

## Evidence and regression ownership

The runner writes `result.json`, one detailed JSON report for each selected launch
form, input fingerprints, and wheel build/install logs. Individual commands record
argv, actual/expected exit codes, stdout, stderr, elapsed time and guard receipt;
stdin inputs are identified by byte count and SHA-256. Reports are updated after
each command so a failed phase retains the command that led to it. All phases
must complete, every observed command must have its expected result, and source
and candidate checks must pass before a row is accepted.

`tests/fixtures/model_overrides/structural-coverage.json` records executable test
ownership. Its own tests prevent stale references or empty ownership:

| Owner | Detailed regression responsibility |
| --- | --- |
| 13.01 | Normative schema and executor fixtures. |
| 13.02 | Production validation, strict metadata parsing and comment-safe storage. |
| 13.03 | Atomic authoring, bounded file/stdin capture and editor composition. |
| 13.04 | Lifecycle snapshots and exact archived-definition recovery. |
| 13.05 | Raw reports, filters, generated views and semantic comparison. |
| 13.06 | Joint agreement, completed members and unchanged scheduling. |
| 13.07 | Stale-input detection, cooperating writers and publication failure/retry. |
| 13.08 | This integrated scenario, tripwire positive controls, evidence validation and all installation forms. |

The source/wrapper integration tests and the inherited distribution test execute
the same scenario. The latter still runs every earlier installed-wheel workflow.
All earlier fixtures, tests and completion history remain regression inputs;
none is deleted or relaxed to qualify the new field.

Actual delivery results and corrections are retained under
[task 13.08 evidence](../verification/task-13.08/README.md). They describe only the
recorded interpreter and platform. Linux results are not evidence of execution
on macOS or the minimum-supported Python 3.11. The package version remains 0.20.1
in this development snapshot; this qualification does not declare the larger
provider feature or the project complete.
