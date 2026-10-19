# Milestone delivery acceptance review — G31.1

This review covers the Group 31 native CLI and shared callable delivery workflow
at `81330c128b325689ad18ddfe13288f2d4cdd3e89` (`31.05: completed`). It applies
the [verification scope policy](TESTING.md#choose-the-verification-scope) to the
gate's full native definition. [TASKS.md](../TASKS.md#todo-g31-1) owns completion;
[DONE.md](../DONE.md) owns the eventual gate evidence. This document does not
complete the gate or migrate this repository's existing gates.

## Required members and current evidence

All seven members have native managed completion messages and intact cycles,
reviewed in the declared `release-scopes` order:

| Member | Delivered outcome | Current verification owner |
| --- | --- | --- |
| 31.01 (`7468c54`) | [Contract](MILESTONE-CONTRACT.md) and [examples](MILESTONE-EXAMPLES.md): independent membership, ownership, ordering and acceptance. | Recorded design review and structural checks; runtime examples subsequently exercised below. |
| 31.02 (`b730e9c`) | One milestone definition, scoped gate edges, explicit prospective ownership and legacy reading. | 23 foundation cases rerun in 31.07's shared scope; five native CLI cases in 31.05's affected scope. |
| 31.03 (`2f80f11`) | Explicit acceptance, frozen evidence, stale-request refusal and native correction/recovery. | 20 domain and three CLI cases rerun in 31.07's shared scope. |
| 31.06 (`7234faa`) | Combined membership, obligation and gate changes with exact reconciliation and recoverable publication. | Current 19 domain and six publication cases in 31.05's affected scope. |
| 31.04 (`6892acb`) | Release commitments, coverage, external blockers and shared reading views. | 16 domain and seven CLI/view cases rerun in 31.07's shared scope. |
| 31.07 (`730869b`) | Typed completion/acceptance endpoints and final-graph prerequisite proposals. | 21 focused cases plus the final two-case inspection check, covering 22 distinct cases. |
| 31.05 (`81330c1`) | Connected migration, acceptance, correction and backward compatibility from source and installed wheel. | One source and one installed workflow test; each also executes 32 retained compatibility cases. |

These are overlapping, composed results, not a new single suite run. The gate
audit accounts for all 123 current cases in the twelve feature modules named by
`test_milestone*.py`, `test_delivery_reports*.py` and
`test_entity_prerequisites*.py`. Static case accounting only checks the evidence
map; the actual execution evidence comes from the recorded member runs.

## Requirement crosswalk

| Gate requirement | Concrete verification |
| --- | --- |
| Backward reading without implicit adoption | Each source/installed workflow executes the retained schemas 2–9, legacy prose/catalogue, compact/expanded state, journal and prior transfer/recovery cases, including the unchanged 391-task Plymux input. Foundation cases assert byte/mtime preservation. Acceptance cases retain old snapshot formats and unknown provenance. |
| One gate record with zero to N verification prerequisites | `test_zero_verification_sequence_selector_and_exact_retry` and `test_readiness_is_not_acceptance_and_snapshot_binds_exact_evidence` cover zero and multiple verification tasks. Each gate needs its own evidence; completing prerequisites never accepts it automatically. |
| Graph independence and one authoritative scope | Foundation round trips, same-prefix scoped gates, real sequence edges and whole-unit tests verify unordered exact membership, external prerequisites and derived gate edges. No second editable membership list, member start barrier or inferred version order is introduced. |
| Prospective ownership | Foundation report/required-policy, optional-scope, duplicate/partial-unit, historical overlap and renewed-commitment tests cover explicit catalogue adoption. The connected scenario adopts report policy and diagnoses unowned commitments. Off-plan capture remains outside delivery. |
| Explicit legacy migration and obligation accounting | Current reorganization cases and connected conversion replace lost final-group edges explicitly, move whole units, retain task locations/prose and require destinations or reasoned withdrawal. Active work, holds and completed consumers require exact decisions. |
| Frozen acceptance and preserved history | Acceptance, typed-reference and connected correction cases bind members, units, order, contracts, expanded prerequisites and native cycles. They refuse stale or forged evidence, retain earlier snapshots through correction/archival, and leave unknown historical acceptance unknown. |
| Typed entity prerequisites | The 22 distinct feature cases cover 32 endpoint pairs in both directions, aliases, ambiguity, gated/ungated/empty sequences, completion versus acceptance, cycles, external blockers, changed bindings and final combined proposals. CLI and callable paths share validation. |
| Release closure and truthful reports | All 23 delivery cases cover omitted gates, historical ownership context, explicit earlier-release requirements, deduplication, pagination, outside-filter blockers, hostile text and generated views. The connected workflow diagnoses an omitted milestone gate before explicit acceptance. |
| Safe native integration | Source and installed scenarios compare CLI/callable previews, reject premature/evidence-free acceptance and stale proposals, withdraw a commitment, transfer an accepted unit, interrupt after TASKS publication, recover through native sync and retry without writes. Reacceptance retains every prior claim. Current publication regressions cover the other interruption boundaries and competing writers. |

The connected scenario found and repaired typed legacy final-gate replacement
validation in 31.05. The retained record now resolves task, milestone and sequence
bindings from captured definitions. Its final three-kind regression and the full
affected reorganization/publication modules passed; wrong bindings remain refused.
The gate acknowledges that correction rather than treating the earlier isolated
feature checks as sufficient for this interaction.

## Reused checks and input binding

The final 31.05 manifest matches current runtime, test, fixture, configuration and
build inputs. Before this review's documentation edits, only TASKS, TODO, DONE and
task-state differed: native 31.05 completion and G31.1 selection. Those changes
do not alter the disposable behavioral scenarios. A fresh strict check validates
the current repository tracker; the older installed check does not certify the
bytes of a later release artifact.

The recorded host is macOS 26.6.2 arm64 with CPython 3.14.5, unchanged for this
review. The installed check prepared `requirements-dev.txt` in its build venv
(setuptools 84.0.0, wheel 0.48.0, packaging 26.3), verified sdist input hashes and
modes, built its wheel from extraction, installed offline and confirmed callable
origin in isolated `site-packages` outside the checkout without `PYTHONPATH`.

Exact primary commands and outcomes, reused without execution:

```sh
python3 -B scripts/test.py --pattern test_milestone_workflow.py --json-report verification/task-31.05/source-development-4.json
build/codette/31.05-build-env/bin/python -B scripts/test.py --pattern test_milestone_workflow_installation.py --json-report verification/task-31.05/installed-final.json
python3 -B verification/task-31.05/run-regressions.py
python3 -B scripts/test.py --pattern 'test_entity_prerequisites*.py' --json-report verification/task-31.07/focused-final.json
```

- Source: **PASS**, one connected test, 6.625527 seconds, seven phases, 33 native
  command outcomes (four expected refusals), plus 32 nested compatibility cases.
- Installed: **PASS**, one installed test, 20.690020 seconds, the same seven phases
  and 32 compatibility cases; source preservation and shipped-tracker check pass.
- Affected integration regressions: **PASS**, 244 executed cases in 98.174512
  seconds plus 33 individually completed passing cases reused from the interrupted
  recorder, exactly 277 cases across twelve modules. The guarded recorder reran
  the spawn-affected case and all remaining cases; the interrupted run itself is
  not a passing scope. Captured inputs were unchanged.
- Typed references: **PASS**, 21 cases in 16.376979 seconds. The recorded final
  two-case inspection check passes in 2.049 seconds, replacing one overlapping
  case and adding one, for 22 distinct cases.

31.07's shared command ran 362 cases: 361 passed and one obsolete public-command
count failed. Its recorded 30-case batch/vocabulary check passes in 6.225 seconds
after updating the expected count and asserting the added command. Reuse the
309 unaffected non-batch shared cases and that corrected 30-case check; 31.05's
current scope replaces the earlier 24 reorganization/publication cases. The only
subsequent runtime change is the captured-binding repair described above. The
exact shared commands, logs and branch-specific reuse rationale remain in
[31.07 evidence](../verification/task-31.07/README.md) and
[31.05 evidence](../verification/task-31.05/README.md), also summarized in their
native completion messages. Do not add overlapping counts into a suite total.

## Gate checks, decision and limits

No missing behavioral integration check was identified. This gate adds an
acceptance review and navigation only; no runtime, test, fixture or configuration
changes require new behavioral execution. Current evidence satisfies the stated
Group 31 integration scope. The gate's own completion remains a separate native
operation after this review.

The gate's structural audit checks native definitions/history and member order,
current input hashes/modes, actual recorded outcomes, complete feature-case
accounting, local links/fragments, UTF-8/whitespace and preservation of unrelated
work. `./queuetie check --generated --strict-evidence --json` validates the actual
tracker. Exact results and audit receipts are retained in
[G31.1 evidence](../verification/gate-G31.1/README.md).

No full suite, baseline suite, new build, wrapper/platform/minimum-Python matrix
or exact release archive audit is claimed. Historical broad failures in
[TESTING-PLAN.md](TESTING-PLAN.md), including the 92-failure/792-error survey and
path/stale-artifact findings, remain separate; any broader acceptance containing
unresolved failures still needs repair and qualification. No unresolved failure
within this gate's scope or external prerequisite remains. This review does not
close other release gates, require G28.1, implement the general Python facade or
promote any unplanned Group 32 interface or visualization.
