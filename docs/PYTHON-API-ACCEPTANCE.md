# Supported Python API acceptance review — G28.1

This review covers Group 28 at `ca088db3978e095fbee4b37e878be676e50624d9`
(`28.05: completed`), applying the [testing scope policy](TESTING.md#choose-the-verification-scope)
to the gate's full native definition. [TASKS.md](../TASKS.md#todo-g28-1) owns
completion and [DONE.md](../DONE.md) owns the eventual acceptance record. This
document prepares that decision; it does not complete the gate.

## Required members and evidence

All five required members have intact native completion cycles and nonempty
managed evidence, reviewed in the `python-api` sequence order:

| Member and completion commit | Delivered outcome | Current evidence |
| --- | --- | --- |
| 28.01 (`8cf2896`) | [Version-1 contract](PYTHON-API-CONTRACT.md): supported entrypoints, roots/results/errors, heterogeneous intent, limits and explicit lifecycle boundaries. | 65 composed design witnesses: 64 unchanged passing cases and the corrected budget-boundary case. These are protocol checks with supplied domain facts, not runtime qualification. |
| 28.02 (`ce5db83`) | [Supported facade](PYTHON-API.md): coherent detached queries, individual native operations, model policy and guarded writer admission. | 14 current API cases in 28.04's native scope; 31 unchanged shared lock/configuration/snapshot/comparison cases; paired source CLI/API scenario. The same individual scenario runs against the current wheel in 28.05. |
| 28.03 (`7ad5cc7`) | [Bounded combined previews](BULK-PREVIEWS.md): planned creates, different field values, ordinary sequences and native delivery impact. | All 19 current preview cases in 28.04's focused result; applicable allocation/batch/graph/native delivery results. |
| 28.04 (`6a74447`) | [Native publication](BULK-PUBLICATION.md): one catalogue replacement, exact identity, native children, validation authority and recovery. | 21 current publication cases: 17 unaffected cases from 28.04 plus four affected pending-recovery cases rerun in 28.05. Native transfer/composition/milestone/state checks retain their owners. |
| 28.05 (`ca088db`) | [Maintained public example and workflows](PYTHON-WORKFLOWS.md): delivery parity, explicit correction and source/installed use with actual competing writers. | One source workflow and one offline sdist-built-wheel workflow; four affected recovery cases and local links. The wheel also runs the individual API scenario and installed console strict check. |

The focused evidence overlaps; it is not a new aggregate suite run. Static
accounting covers the 123 case identities in the eight API/bulk feature modules.
The earlier individual installation case's package inputs have advanced: its
equivalent build/source-preservation/import/scenario checks are covered by the
current 28.05 installation owner, without claiming a new run of the old module.
The protocol design checks remain separate from actual native execution.

## Gate requirement crosswalk

| Requirement | Concrete verification |
| --- | --- |
| Supported application boundary | `test_explicit_roots_no_implicit_initialization_or_process_side_effects`, `test_frozen_typed_results_and_recursive_detachment`, query parity and captured comparison cases cover explicit canonical roots, immutable generations, detached records, structured errors and unchanged process state. API version 1 owns compatibility; private storage/locks/receipts are not exports. |
| CLI/Python equivalence | The individual scenario compares definitions, ownership, readiness and original/new acceptance cycles using native JSON and direct API values. The current bulk source/installed scenario compares complete filtered milestone/release and delivery reports before changes and after accepted correction. No human-output scraping implements the facade. |
| One final graph and explicit identities | `test_real_final_graph_edge_reversal_and_atomic_rejection`, frozen mixed-contract, alias-rebinding, field-conflict, new-owner/unit and new-gate cases use actual parsed native graphs. They accept valid combined changes with invalid intermediate states and reject final cycles, ambiguous references, duplicate field writers and partial ownership. Provisional substitutions affect structured task positions only. |
| Bounded work and read-only preview | Preview admission exercises exact UTF-8/depth/count/reference limits, invalid Python data, a 1000-create/10,000-reference boundary and constant generation capture/parse/render counts. Preview/no-op cases preserve files, modes/mtimes and missing locks; they reserve no allocation, key or event. The apply bound checks one catalogue replacement rather than per-row writers. |
| Reuse milestone operations | Mixed proposals pass through native delivery staging, obligation review, typed-reference resolution, graph/correction impact and the transfer writer. Native engine/composition/publication and legacy-compatibility owners verify the same semantics; no second migration planner, scheduler or client evidence store is introduced. |
| Explicit consent and separate completion | Missing/excess consent and protected completed-claim cases refuse all publication. The public example rejects disposition as a generic field, names obligation destinations and exact acknowledgements/reopenings, and separately records each gate's evidence. Native planning withdrawal, selection/hold cleanup and correction children retain their explicit reason/identity. Acknowledgement never accepts a gate. |
| Revision and retry identity | Current allocation/policy/alias/configuration/source cases reject stale review without writes. Exact key/rebound-alias/normalized-intent cases retain original allocation and operation identity, reject conflicting intent and later claims, and preserve no-op semantics. Actual CLI/Python writer races exercise the native admission lock. |
| Publication and interruption recovery | Boundary cases interrupt before/after intent, catalogue, settled state, TODO and configured views; exact retry/sync retains native event/planning/lifecycle identities and earlier evidence. Changed/forged recovery inputs are refused. Settled retries report authoritative stale views without repairing or overwriting them. Atomicity remains per file; there is no rollback claim. |
| Pending recovery completed by another writer | 28.05's source/installed scenario reproduces CLI sync winning before a pending Python retry obtains its lock. The fixed arm reloads native history, returns the retained result, and reports `stale_retry` after a subsequent CLI edit. No duplicate allocation/event or lost edit occurs. |
| Model policy and ordinary tracking | Actual required/auto/skip/clear cases keep validation outside locks, recheck host authority before durable intent and return detached observations. Exact retry/recovery does no new provider validation. Positive-control import guards and an installed venv with no runtime dependencies cover ordinary tracking without optional providers/UI. No model or task execution is claimed. |
| Identities, ownership, ordering and retained acceptance | The maintained example keeps canonical IDs, aliases, parent/unit identity, native sequence order and external execution prerequisites while transferring ownership. It preserves completed implementation history, original acceptance snapshots/messages and distinct reacceptance cycles. Native compatibility cases retain old state/event readers and unchanged journal meaning. |

## Evidence reuse and actual results

The final 28.05 manifests match current runtime, tests, fixtures, configuration
and build inputs. Only native member completion/gate selection and this review's
documentation differ. Those tracker changes do not affect the disposable
scenarios. Individual facade method bodies and shared lock/snapshot/comparison
inputs remain unchanged from 28.02; later API changes add bulk records/methods.
The design oracle/cases/tests remain unchanged since their boundary correction.
The gate audit binds these inputs, actual reports and member cycles explicitly.

Recorded source/installed execution used macOS 26.6.2 arm64 and CPython 3.14.5.
The installed build prepared requirements-dev.txt (setuptools 84.0.0, wheel
0.48.0, packaging 26.3), verified 907 sdist file hashes/modes, built from
extraction and installed offline. All 68 loaded workflow queuetie modules came
from isolated site-packages outside source without PYTHONPATH. Metadata required
no runtime dependencies; only pip and queuetie were present on that host.

Primary executed commands and outcomes, reused here without execution:

```bash
.venv/bin/python -B scripts/test.py --pattern test_python_bulk_workflow.py --json-report verification/task-28.05/source-final.json
.venv/bin/python -B verification/task-28.05/run-focused.py
.venv/bin/python -B scripts/test.py --pattern test_python_bulk_installation.py --json-report verification/task-28.05/installed-portable-final.json
python3 -B scripts/test.py --pattern 'test_bulk_*.py' --json-report verification/task-28.04/bulk-final.json
python3 -B verification/task-28.04/run-regressions.py
python3 -B verification/task-28.02/run-shared.py
```

- Source: **PASS**, one workflow, 8.467872583 seconds; six public-example phases,
  filtered report equality, actual stale/identical writers and three recovery paths.
- Installed: **PASS**, one workflow, 22.004845375 seconds; the same scenario,
  individual API scenario's four phases/19 native calls, console strict check,
  installed origins, dependency absence and source preservation.
- Affected pending recovery/local links: **PASS**, five cases, 19.618769042 seconds,
  no input changes. This replaces earlier evidence for the four changed recovery
  paths; this review's additional links receive fresh structural validation.
- 28.04: **PASS**, 37 bulk cases in 50.165340750 seconds and 198 native/API/state/
  link cases in 145.656978584 seconds. Three later edge cases and a corrected
  retry-tripwire rerun establish 238 distinct current member cases, not another
  whole-module rerun. 28.05 replaces the affected pending and link results and
  reuses the unaffected paths. Its evidence map records 283 distinct cases,
  including 43 unchanged allocation/batch cases from 28.03; do not add overlaps.
- Shared facade admission/read infrastructure: **PASS**, 31 cases, 9.447 seconds.
  The source individual scenario passed one case in 9.928 seconds; its unchanged
  individual-operation path is also exercised against the current installed wheel.
- Design: 64 completed passing witnesses plus the corrected budget case
  (**PASS**, 0.087 seconds). The initial 65-case aggregate retains its one error;
  it is not relabelled as passing. All 65 distinct design cases have evidence.

Full command/log/hash and branch-specific reuse records remain in
[28.01 evidence](../verification/task-28.01/README.md),
[28.02 evidence](../verification/task-28.02/README.md),
[28.03 evidence](../verification/task-28.03/README.md),
[28.04 evidence](../verification/task-28.04/README.md) and
[28.05 evidence](../verification/task-28.05/README.md), and in native member
completion messages. Failed development aggregates retain their actual status;
repaired cases use their subsequent passing evidence.

## Decision, checks and limits

No missing integration check was identified within G28.1's stated scope. Current
member evidence substantiates its documented API promises and the shared native
delivery/publication boundary. This gate adds review/navigation only: no runtime,
test, fixture or configuration behavior changed, so no new behavioral test or
build is needed. Explicit source/installed acceptance was actually executed by
the member tasks and remains applicable. The gate's own acceptance is still a
separate native completion after this review.

The structural audit checks native member definitions/history/order, current
input/report hashes, case ownership, documentation links/fragments, UTF-8 and
whitespace, and preservation of unrelated work. A fresh
`./queuetie check --generated --strict-evidence --json` validates the current
tracker. Exact review checks and receipts are in
[G28.1 evidence](../verification/task-G28.1/README.md).

No full suite/full baseline, new packaging build, wrapper/platform/minimum-Python
matrix, live provider execution or exact release artifact audit is claimed.
Historical broad failures in [TESTING-PLAN.md](TESTING-PLAN.md), including the
92-failure/792-error survey and path/stale-artifact findings, remain separate and
unresolved by this scope; broader acceptance including them still requires repair
and qualification. No unresolved task-scoped failure or external prerequisite
remains. API_VERSION stays 1 and development package version stays 0.21.0: this
review publishes no release, changes no older gate claim and admits none of the
unplanned Group 32 interfaces or later label/sequence-policy work.
