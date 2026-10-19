# Sequence size policy acceptance review — G30.1

This review applies the [testing scope policy](TESTING.md#choose-the-verification-scope)
to Group 30 at `48edc2d699178d2e0876b5d9b5b071da9b9977f5`
(`30.03: completed`). [TASKS.md](../TASKS.md#todo-g30-1) owns gate completion;
[DONE.md](../DONE.md) owns the eventual native acceptance record. This document
records the review after every required member is complete. Native gate completion
remains a separate step.

## Members and current evidence

All three required members have one intact native completion cycle and nonempty
managed evidence, in the `sequence-size-policy` order:

| Member and completion commit | Delivered outcome | Applicable evidence |
| --- | --- | --- |
| 30.01 (`f699332`) | [Project configuration, counts and decision contract](SEQUENCE-SIZE.md#configuration): disabled defaults, both bases, warnings/enforcement and readable oversized work. | Its original 47 attributable passes include 11 feature cases and 36 affected configuration/default/init/sequence-context/link checks. All 11 feature cases subsequently passed against the integrated implementation in 30.02; use those later results for current feature acceptance. |
| 30.02 (`e5a6252`) | [Native final-count admission](SEQUENCE-SIZE.md#final-count-admission-contract): append/sequence/move/planning/bulk integration, freshness, truthful correction and retained recovery. | 107 attributable passes: ten unaffected initial passes, three corrected cases and 94 focused regressions. All 24 size feature cases and current API, transfer/publication/legacy, planning and selected batch/bulk paths are covered. Failed or stopped attempts remain distinct. |
| 30.03 (`48edc2d`) | [Runnable example and repair guidance](SEQUENCE-SIZE.md#run-a-complete-example): independent labels, declared release scope and actual source/installed CLI/Python use. | Source and offline sdist-built-wheel scenarios, plus current member evidence. The 109-case map combines 106 unchanged 30.02 passes with those two workflows and one documentation-link case. |

For this review, **108 distinct passing behavioral case results** remain applicable:
the 106 current focused cases plus the two source/installed workflows. These include
all **26 cases** in the four size feature/workflow owners. The older documentation
test is historical; the gate's structural audit checks today's links and review
anchors. Counts overlap between members and are not a new aggregate suite run.
The original 30.01 regression run retains its provenance; this review does not
claim every older case was rerun after native integration.

## Gate requirement crosswalk

| Requirement | Concrete behavior and verification |
| --- | --- |
| Disabled, project-only policy | Current settings cases cover missing/empty/threshold-free tables, round-trip/init preservation, detached settings, malformed keys/types/selectors, positive integer thresholds and refusal of user-provider overrides. Omitting max_members leaves report shapes and admission defaults unchanged. |
| Exact counting | Current cases cover gates, completed prefixes, both bases, nonmembers and empty sequences. The shared counter iterates the complete listed membership without filtering optional/deferred work; inspection confirms those flags cannot change its selected basis/count. Both counts and the chosen basis remain visible; labels do not supply membership. |
| Lowering limits and inspecting existing work | Cases and the maintained example lower the cap on an unchanged oversized sequence in both modes/bases. Status/check remain readable, warn on oversize and preserve evidence; strict evidence still checks actual integrity. No-growth metadata/exchanges and reducing edits remain available. |
| Shared final admission | Append, sequence add/edit/remove, atomic moves, explicit planning batches and heterogeneous bulk proposals assess final membership. At-cap work is allowed; authoring growth above an enforcement cap is refused. An atomic cross-sequence exchange is judged as one final state rather than invalid intermediate appends. |
| CLI/Python results and atomic refusal | Focused cases and both workflows compare assessments, warnings and native conflict reason sequence_size_exceeded/publication not-started. Move/planning/bulk previews retain can_apply=false. Refusal preserves bytes/mtimes/modes and reserves no ID, event or successful subset; warning publication reports the reviewed assessment. |
| Freshness and original authority | Changed configuration invalidates held reviews before and under the writer lock. Current source/installed scenarios pause a separate real writer before admission, change configuration and verify stale refusal without overwriting the winner. Size never supplies missing gate/reopen/selection/deferral consent. |
| Completion and truthful correction | Current cases perform real completion/reopening and retain original DONE/cycle data. Required composed reopen sets adjust only the unfinished admission baseline for existing members, with truthful before_count/growth and explicit correction_count/admission_before_count. Additional membership growth remains checked; total-member counting needs no adjustment. |
| Recovery and exact retry | Actual interrupted completion/transfer/bulk, every selected publication boundary, sync and exact retry retain one native event/allocation. Current/legacy receipt checks refuse forged or conflicting inputs. Changed bound configuration refuses recovery; preserving/restoring the original inputs permits native CLI sync. Size exceptions do not weaken receipt checks or per-file atomicity. |
| Independent grouping and real order | The public example has five v1-labelled ordinary tasks but only explicitly listed sequence members count. Independent 01.03 shares milestone delivery scope with ordered work. Release v1 commits that milestone, requires its gate and keeps its own G43.1 pending. Explicit 09.01 prerequisites, milestone membership, original claims and the idea's unplanned disposition remain intact. Reopening correctly restores current prospective ownership. |
| Predictable repair | The guide supplies exact count outcomes, source/installed reproduction and inspection/repair steps. Users can retain genuine order with an appropriate cap/warning/disabled policy or explicitly review membership changes; no automatic splitting, reordering, dependency removal or rewritten history occurs. |

## Actual results and evidence reuse

The relevant executions used macOS 26.6.2 arm64 and CPython 3.14.5. These commands
were run by the members and are reused without executing them again here:

```bash
.venv/bin/python -B verification/task-30.02/run-selected.py repairs
.venv/bin/python -B verification/task-30.02/run-selected.py focused
.venv/bin/python -B verification/task-30.03/run-selected.py source
.venv/bin/python -B verification/task-30.03/run-selected.py installed
```

- 30.02 repairs: PASS, 3/3 in 1.383901667 seconds. Corrected only three test
  fixtures: provisional-ID spelling, an absent older pending-state key and the
  explicit CLI batch flag. The ten other initial passes have unchanged methods
  and helpers; the initial 13-case aggregate remains failed.
- 30.02 focused: PASS, 94/94 in 44.340879792 seconds, no input changes. Includes
  11 settings/count cases, 14 API, 34 transfer publication, six retained transfer
  compatibility, 19 planning publication, five batch, four bulk publication and
  one documentation case. The stopped unguarded local-helper attempt contributes
  no accepted results; its guarded replacement passed this same selection.
- 30.03 source: PASS, 1/1 in 4.005828375 seconds, no input changes. All 70 loaded
  product module origins are under src/. Six public-example phases and five
  qualification phases passed with 16 real CLI calls.
- 30.03 installed: PASS, 1/1 in 9.486443459 seconds, no input changes. Same phases
  and CLI calls from an offline sdist-built wheel: 929 source input hashes/modes
  verified, fresh venv, no PYTHONPATH, all 70 origins in site-packages, empty
  runtime requirements, pip/queuetie installed and source unchanged. Its installed
  console strict check also passed. Requirements-dev was installed before building.

Both workflows observed unfinished counts 2 → 3 under warning growth; lowering
the cap to 1 left count 3 inspectable. An explicitly acknowledged reduction gave
count 2; switching to total gave count 3; truthful reopen restored unfinished
count 3. The original DONE bytes/cycle survived. Interrupted bulk recovery
allocated 01.06 exactly once. Two initial example assumptions were corrected
(gate acknowledgement and prospective ownership after reopening); the subsequent
source/installed passes supersede them without relabelling the failed aggregates.

The gate audit binds current native definitions/cycles/messages, passing case
rows, receipt hashes and relevant inputs. Runtime, existing tests/fixtures,
configuration, dependencies and maintained example/scenario are unchanged since
30.03; its native completion and this gate selection only change root bookkeeping.
The tests use disposable projects. This gate adds prose only, which does not
invalidate their behavioral results. The wheel remains qualification of its
recorded package generation, not of a new exact final release artifact.

Exact commands, failures, hashes and omissions remain in native member messages,
[30.01 evidence](../verification/task-30.01/README.md),
[30.02 evidence](../verification/task-30.02/README.md),
[30.03 evidence](../verification/task-30.03/README.md) and
[gate evidence](../verification/task-G30.1/README.md).

## Decision and limits

The required outcomes and applicable integration checks satisfy G30.1's stated
review scope. No missing integration check, unresolved acceptance-scoped failure
or external prerequisite was identified. Native gate completion belongs to the
later hook; this document does not complete it.

No new behavioral test or build is needed: only prose/navigation changes, with
unchanged behavior, tests, fixtures and configuration. Structural link/anchor,
UTF-8/whitespace, evidence/input/provenance and native strict generated/evidence
checks cover this review. The stale planned wording in sequence navigation is
updated to point to the already delivered milestone, prerequisite and size guides.

API version 1/package 0.21.0 stay unchanged. No other gate, historical claim,
optional work or unplanned visualization/browser/TUI interface is accepted.
Task definitions, scheduling, selection and completion evidence remain preserved.
No new full suite/baseline, packaging, wrapper/platform/minimum-Python runtime
matrix, live provider/model or final release-artifact audit ran. Focused evidence
establishes neither full-suite nor release acceptance. Historical
[TESTING-PLAN](TESTING-PLAN.md) findings at dbb4d57 remain separate: 92 failures/
792 errors in 4,193 of 4,326 cases, including path/recursive-harness/stale-release
issues. Broader acceptance including those failures still requires repair and
applicable current qualification.
