# Planning-state foundation qualification — task 24.06

Task 24.06 qualifies the shared planning foundations through 24.05: native
metadata, reversible transition publication, retained evidence, effective
dependency and delivery scope, and read-only inspections. The qualification uses
a checked contract/fixture map, one integrated mixed-disposition scenario, real
publication/reader process barriers, the complete regression suite, and fresh
package workflows.

Current task completion is recorded in TASKS, task-state and DONE. The
[G24.1 acceptance guide](PLANNING-FOUNDATIONS-ACCEPTANCE.md) records the separate
foundation-sequence acceptance and its current evidence. Sequence moves and public
unplan/plan or reject/reconsider authoring remain the work of sequences 25–27.
The existing `plan` command remains an advisory implementation forecast.

## Contract and regression ownership

| Foundation | Contract and fixture ownership | Qualification meaning |
| --- | --- | --- |
| 24.01: separate state axes and transition rules | [Planning contract](PLANNING-DISPOSITIONS.md), [storage contract](PLANNING-DISPOSITION-STORAGE.md), [CLI/report contract](PLANNING-DISPOSITION-CLI.md), and the frozen `planning_dispositions` fixture corpus | Keep abstract contract witnesses distinct from production behavior. Future creation and CLI grammar witnesses do not implement public commands. |
| 24.02: native storage and captured identity | [Native storage guide](PLANNING-DISPOSITION-NATIVE.md), storage/lifecycle/revision tests | Validate one current disposition authority, absent planned defaults, raw metadata, archived definitions, snapshots, and strict rejection of malformed data. |
| 24.03: reversible decisions and explicit reconciliation | [Transition guide](PLANNING-TRANSITIONS.md), transition/state/publication tests | Exercise actual proposals, exact associated actions, retry/revision semantics, retained reasons, corruption refusal, publication failure and recovery. |
| 24.04: implementation and gate scope | [Scheduling guide](PLANNING-SCHEDULING.md), eligibility/dependency/scheduling tests | Preserve all-planned behavior; off-plan records cannot become recommended work, satisfy planned prerequisites or automatically close gates. |
| 24.05: current and historical inspections | [Inspection guide](PLANNING-INSPECTIONS.md), inventory/history/CLI tests | Preserve independent axes, truthful captured history, review/rejection visibility, composed filters, full counts, detached output and clean ID streams. |

The machine-readable map under `tests/fixtures/planning_foundations/` identifies
the normative clauses, concrete fixtures and exact maintained test identities
for these obligations. The checker in `scripts/check_planning_foundations.py`
distinguishes valid references from passing execution evidence. Its static
result has `map_valid: true` and `evidence: null`; static reference validation
alone never qualifies an implementation. With a recorded suite it resolves the
same references against actual complete, passing case rows and frozen inputs.

Final source qualification connects the map to the actual complete test run and
its frozen inputs. A missing test, a nonpassing outcome, incomplete execution, or
changed qualified input cannot count as evidence. The map does not replace the
tests, copy their assertions into a second implementation, or generate successful
results from acceptance prose.

## One integrated mixed-disposition workflow

The shared scenario uses planned, unplanned and rejected identities in one native
tracker. It combines organizational parentage and opaque model metadata with a
dependency diamond, an explicit gate prerequisite and genuinely completed scope.
The scenario is exercised through the source API, fresh/reused wrapper and an
isolated wheel built from the source distribution.

| Phase | Behavior checked |
| --- | --- |
| Capture and inspect | Disposition, completion, organization, raw metadata, effective dependencies and implementation eligibility agree across captured API and available CLI views. |
| Withdraw previously accepted scope | Missing affected reopen actions fail without publication; the preview exposes exact detach, gate acknowledgement and reopen sets. The complete explicit proposal reopens the required claims while preserving their earlier successful evidence. |
| Accept and re-enter the changed scope explicitly | A later gate completion records new evidence for the revised scope while the withdrawn item remains off plan. Fresh commitment requires another explicit gate reopen; prior acceptance cannot certify newly pending work. |
| Reconcile adversarial dependencies | A partial dependency-diamond withdrawal fails. A gate's explicit prerequisite requires a deliberate authoring edit before a complete withdrawal can succeed. Dormant raw relationships remain present. |
| Preserve capture and revision boundaries | Preview and refused stale revisions do not mutate inputs. A captured tracker remains detached from later writes; unrelated notes do not invalidate an otherwise valid addressed revision. |
| Check the resulting project | Review/rejection inventories remain separate, implementation ID streams stay narrow, and generated views and retained completion evidence pass strict checks. |

Provider-free behavior is checked with positive controls: forbidden provider
imports and discovery are made observable in the scenario's API and CLI
processes. Stored model requests remain metadata. No planning or ordinary tracker
operation needs a provider worker, credentials or a live model call.

## Publication and recovery boundaries

Planning publication uses the existing writer/reader coordination and recovery
protocol. The new process-barrier coverage pauses a real writer around its
durable publication stages while a separate process attempts to capture a
tracker. It also checks reader release after an interrupted writer and subsequent
recovery. Synchronization uses explicit process communication, with bounded
lifetimes and child cleanup.

A writer lock protects cooperating readers from accepting a partly published
generation. An interrupted operation can leave a retained intent that refuses
ordinary inspection until recovery. A finalized authoritative generation can
also need derived-view repair. Those outcomes follow the existing recovery
contract; they do not imply multi-file rollback.

Existing tests retain ownership of the detailed malformed/rehash-corrupted
receipt matrix, every publication fault boundary, stale request/retry conflicts,
independent concurrent edits, captured snapshots, Unicode/CRLF and permissions,
all-planned compatibility and empty delivery scope. The checked map connects
these actual tests to the corresponding clauses, avoiding duplicate broad
qualification suites.

## Run and interpret the evidence

Run the complete maintained test suite from a source checkout:

```sh
python3 -B scripts/test.py
```

Check the map without claiming any tests were executed:

```sh
python3 -B scripts/check_planning_foundations.py \
  --output /tmp/queuetie-foundations-static.json
```

The delivered source ZIP retains the complete source-run directories. The
current 25.01 run covers the delivered transfer contract and documentation as
well as the unchanged foundation code. After separately verified native completion, check
that recorded execution with:

```sh
python3 -B scripts/check_planning_foundations.py \
  --suite verification/task-25.01/source --allow-tracker-progress \
  --output /tmp/queuetie-foundations-recorded.json
```

Use fresh output filenames. The source gate runs without
`--allow-tracker-progress`, requiring an exact input match. The archive gate
permits only the named tracker-file changes and separately verifies their native
completion history. The checker lists those changed tracker inputs and still
requires identical code, tests, documentation, fixtures and permissions. The
option alone does not verify the meaning of tracker edits.

For the recorded bounded full-run and package workflow, use the commands in
`verification/task-25.01/README.md`. Each invocation writes actual outcomes to
fresh evidence paths. Qualification checks the complete discovered inventory,
module exits and raw logs, the contract map, baseline preservation and unchanged
source/test/documentation inputs before native task completion.

The current source gate is `verification/task-25.01/QUALIFICATION.json`; the
original 24.06 and G24.1 receipts remain unchanged in their own directories. Exact ZIP
verification follows native completion: check the checksum, embedded file/mode
manifest, fresh extraction, qualified source identity, native task state, fresh
and reused wrapper, strict generated/evidence checks and extracted workflows.
This extraction check does not claim another execution of the complete suite.

Actual platform and interpreter details belong to the retained receipts. A
configured CI row, available plugin name or planned acceptance criterion is not
an executed pass. Unavailable platform prerequisites, task 07.01 and gate G07.1
remain separately tracked. The original 24.06 increment left G24.1 for separate
acceptance. Neither foundation qualification nor acceptance closes later public
feature gates, changes the package version, or synthesizes planning/completion
history in the self-tracker.
