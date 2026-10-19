# Label workflow acceptance review — G29.1

This review applies the [testing scope policy](TESTING.md#choose-the-verification-scope)
to Group 29 at 48054aa08625477a3cbde73ffeaacd22f568251e (`29.03: completed`).
[TASKS.md](../TASKS.md#todo-g29-1) owns gate completion and
[DONE.md](../DONE.md) owns recorded evidence. This document prepares the decision;
native acceptance remains a separate completion after review.

## Members and delivered evidence

All three required members are complete in the label-workflows sequence, with
one intact native completion cycle and nonempty recorded evidence each:

| Member and commit | Delivered outcome | Applicable qualification |
| --- | --- | --- |
| 29.01 (`60cb210`) | [Incremental authoring](LABELS.md#incremental-edits--2901): single/explicit-batch/bulk deltas, normalized conflicts, compatible replacement, no-ops, generation binding and retry/recovery. | Eleven focused incremental cases and applicable labels/batch/API/transfer/bulk regressions. Current 29.03 source/installed workflows cover connected delivery/navigation use. |
| 29.02 (`8968e43`) | [All/any and grouped views](LABELS.md#used-labels-and-current-state-groups--2902): used-label discovery, scopes, counts and native generated reading output. | Fifteen feature cases plus affected inventory/frontier, labels, delivery, review/rejected, API, config/view and completion results. Resolved completion-discovery failure has a passing replacement. |
| 29.03 (`48054aa`) | [Runnable workflows](LABEL-WORKFLOWS.md): public example, actual CLI/Python/generated equality, completed review, real competing writers and recovery. | Current source workflow and verified offline sdist-built-wheel workflow; two bulk boundary/retry cases and current documentation links. |

The evidence overlaps. The review maps 216 distinct applicable passing behavioral
case results, including 28 cases in the incremental-label, grouped-report and current
source/installed workflow owners. This is neither a new aggregate run nor a
full-suite claim. The two older 29.01 source/installed owner executions remain
historical receipts; their package inputs have advanced. Current connected
source/installed acceptance is supplied by 29.03, without claiming a rerun of
those old modules. Case IDs, receipt hashes and reuse reasons are bound in the
local gate evidence and summarized in each member's native completion message.
The earlier documentation-link execution remains historical; the gate's fresh
structural audit validates the current prose and links.

## Gate requirement crosswalk

| Requirement | Concrete verification |
| --- | --- |
| Compatible replacement and default OR | The maintained example supplies the existing replacement set as an exact no-op, previews/applies normalized deltas and compares implicit OR with explicit any. Existing label cases cover replace/omit/clear, preserved fields and canonical Unicode/duplicate handling. |
| One normalized delta intent per explicit target | Incremental cases check different starting sets for single/also/bulk targets, duplicate writers/aliases, overlap and replacement/delta conflict, invalid targets and atomic refusal. Existing addition, absent removal and empty intent preserve bytes/mtimes, including valid stored labels: []. |
| Current generation and unrelated labels | Actual cooperating CLI writes are reloaded under native admission or cause a structured stale conflict. Source/installed bulk races pause before the lock, retain the CLI winner's unrelated label on repreview, and return one operation for identical requests. Mixed model edits bind the label base during unlocked validation. |
| Explicit all/any and composable scopes | Grouped-report cases exercise normalized duplicates, empty/unknown labels, cross-category AND, live/archive and off-plan records. Existing repeated-label OR stays default. CLI and supported captured Python compare complete ordinary and milestone/release reports in both modes. |
| Deterministic summaries and totals | Each task counts once per label. Tests distinguish implementation, gate, live/archive unit keys, lifecycle and disposition; archived keys never merge with current work. Distinct task totals and matched label totals precede group pagination, including out-of-range pages and unlabelled tasks. Overlap is explicitly not additive project work. |
| Generated reading views and safe reads | CLI/Python and parsed generated JSON use one report. Cases verify configured scope/mode, escaped hostile text, relative live links/archive history navigation, output ownership, config round-trip, normal refresh and interrupted-view sync. Captured results are detached and reads preserve bytes/modes/mtimes without provider imports. |
| Outside-filter blockers | Full milestone/release implementation, coverage, acceptance and prerequisite paths are computed before row filtering/pagination. Tests and both connected workflows retain 09.01 outside filter/scope for hidden blocked 01.02, including empty pages. Filters never change delivery membership or graph edges. |
| Ownership, planning, order and completed history | Label-only completed edits preserve original cycles, messages, captured definitions and accepted gate history. The public example reclassifies completed 01.03 while its new milestone/G43.1 remains acceptance-pending. It keeps ownership, actual sequence items, execution prerequisites and the idea's unplanned disposition unchanged. |
| Native publication/recovery | Bulk boundary and settled-retry checks preserve native children/event identity and refuse later stale work. Current source/installed scenarios interrupt after catalogue replacement, observe recovery_pending, recover via real CLI sync and repair the configured label view; exact retry creates no extra completion/history. Atomicity remains per file. |

## Actual results and reuse

Current source/installed qualification used macOS 26.6.2 arm64, CPython 3.14.5.
Each run passed six connected phases, six maintained-example phases and 30
native CLI commands. The example observed any matching 4 tasks versus all
matching 2, and a one-group page retained 5 matched groups/3 distinct tasks.
Completed labels became café/kept/review with the original cycle preserved and
new milestone acceptance pending.

Primary executed checks, reused without rerunning here:

```bash
.venv/bin/python -B scripts/test.py --pattern test_label_workflow.py --json-report verification/task-29.03/source-development.json
.venv/bin/python -B scripts/test.py --pattern test_label_workflow_installation.py --json-report verification/task-29.03/installed-final.json
.venv/bin/python -B verification/task-29.03/run-selected.py focused
.venv/bin/python -B verification/task-29.02/run-selected.py focused
.venv/bin/python -B verification/task-29.02/run-selected.py completion
```

- 29.03 source: PASS, 1 case in 10.988290958 seconds; 71 source module origins.
- 29.03 installed: PASS, 1 case in 20.333499208 seconds; verified 920 sdist input
  hashes/modes, built from extraction, installed offline without PYTHONPATH and
  preserved source. All 71 origins were site-packages; no runtime requirements,
  only pip/queuetie installed. Requirements-dev was prepared before the build.
- 29.03 focused: PASS, 3 cases in 15.166940625 seconds; bulk publication boundaries,
  settled retry/later work and documentation links; no input changes.
- 29.02 affected scope: 148 passed/1 failed among 149; the failed actual-parser
  flag-discovery case passed in the subsequent 2-case completion check. The 164
  distinct current member passes retain their individual receipts; the failed
  aggregate remains failed. No failure is relabelled as a successful suite.
- 29.01 incremental: all 11 distinct cases have current passing evidence, including
  the final 3-case no-op/CLI correction and mixed-model label guard. Its original
  failed development aggregate likewise retains its actual result.

The audit verifies current member definitions/history, actual passing rows/logs,
case ownership, source/fixture/config/dependency hashes and path-specific reuse.
Runtime code, existing tests and fixtures remain unchanged since 29.03; this gate
adds prose only. Delta engine/operations and the eleven incremental tests remain
unchanged since 29.01. Later API additions are captured query methods; original
command/query bodies are unchanged. Later status/grouping/completion/view branches
have their own current 29.02/29.03 qualification. Older no-view delta fixtures use
unchanged edit/publication semantics; their new combined-view boundary is covered
by current workflows. Original source/installed candidates do not qualify a final
release artifact merely because their relevant behavior remains covered.

Exact commands, failures, per-case results and omissions remain in native member
messages and [29.01 evidence](../verification/task-29.01/README.md),
[29.02 evidence](../verification/task-29.02/README.md),
[29.03 evidence](../verification/task-29.03/README.md) and
[gate review evidence](../verification/task-G29.1/README.md).

## Decision and limits

No missing integration check or unresolved failure was identified within G29.1's
stated acceptance scope. Required members and applicable integration checks pass.
This review changes no executable behavior, test, fixture or configuration, so
no new behavioral test or build is needed. Structural link/fragment, UTF-8,
whitespace, evidence/provenance and native strict checks cover the prose review.
Gate completion belongs to the later native completion step.

Completed optional 90.04 retains its definition, cycle and evidence. No unrelated
gate or unplanned visualization/browser/TUI interface is accepted by this review.
Labels remain current classification, not historical membership or progress.
API version 1/package 0.21.0 stay unchanged; no release is published.

No new full suite/baseline, build, packaging/platform/wrapper/minimum-Python matrix,
live provider/model or final release-artifact audit was run. Focused evidence
does not establish full-suite or release acceptance. Historical broad failures
in [TESTING-PLAN.md](TESTING-PLAN.md), including 92 failures/792 errors in 4,193 of
4,326 cases at old HEAD dbb4d57 and path/recursive-harness/stale-release findings,
remain separate; broader acceptance including them still requires resolution and
current qualification. No external prerequisite blocks this scoped review.
