# Planning-state foundation acceptance — gate G24.1

G24.1 accepts the six implementation members of `planning-dispositions`:
the planning contract, native storage, reversible decisions, effective delivery
scope, inspections and integrated qualification. The native catalogue and
completion journal record whether this gate has completed. The actual gate
execution is retained in [the G24.1 verification record](../verification/task-G24.1/README.md).

The accepted boundary is the shared foundation used by later public workflows.
Sequence 25 owns atomic sequence moves; sequences 26 and 27 own public unplanned
intake, planning, rejection and reconsideration. The existing `plan` command
continues to produce an advisory implementation forecast. Neither a specified
future command nor an unplanned/rejected example feature is completed delivery.

## Member acceptance and regression ownership

| Member | Accepted behavior | Maintained evidence |
| --- | --- | --- |
| 24.01 — contracts | Planning disposition is independent of completion, deferral, selection and retirement. Six distinct transitions, same-state requests, reasons, completed claims, gates and joint units have explicit contracts. | `tests/fixtures/planning_dispositions/` and `test_planning_disposition_contract.py`; the checked map distinguishes contract oracles from runtime witnesses and identifies future authoring as specification-only. |
| 24.02 — storage | One authoritative metadata value, absent planned defaults, strict canonical serialization, stable identities and opaque metadata; archived definitions and historical snapshots keep their captured values. | `test_disposition_storage.py`, `test_disposition_lifecycle.py`, `test_disposition_revision.py` and the storage integration scenario; malformed edits, Unicode/CRLF, modes, snapshots and retirement/restoration are covered. |
| 24.03 — decisions | Explicit reversible proposals preserve previous reasons and completion cycles. Exact associated actions reconcile selection, holds, membership, dependents and completed claims; retries and revisions retain their documented publication semantics. | Transition, state and publication suites, including interrupted writes, recovery, rehashed corruption, stale revisions, independent edits and real publication/reader process barriers. |
| 24.04 — delivery scope | Off-plan identities stay outside implementation recommendations, selection, completion, deferred fallback and effective gate obligations. Explicit prerequisites remain meaningful; withdrawing scope never certifies delivery. | Scheduling, graph, dependency and eligibility regressions; all-planned comparisons, diamonds, joint units, parents, optional inclusion, date/commit waits and empty implementation output. |
| 24.05 — inspection | Planning and lifecycle remain separate fields. Review and rejection inventories remain visible and distinct, with composed filters, deterministic pages, full counts, safe reasons, detached results and truthful history. | Inspection, history, CLI and review suites, plus the source/wrapper/installed inspection scenario. Captured unknown provenance is not replaced with present-day decisions. |
| 24.06 — qualification | A checked ownership map ties the preceding contracts to actual passing execution. One mixed fixture combines dependencies, closed scope, renewed commitment, snapshots, previews, stale input and provider-free operations. | `tests/fixtures/planning_foundations/contract-map.json`, `mixed.json`, the shared foundation scenario, three process-barrier tests and the complete recorded regression. |

The map contains 15 requirement groups, with 68 distinct contract identities and
88 distinct runtime identities. Those references are checked against maintained
test discovery and actual passing case rows. Static `map_valid: true` with
`evidence: null` establishes reference validity only. Execution acceptance also
requires complete discovery, exactly one result per test, successful subprocess
receipts, unchanged log hashes, and identical qualified source bytes and modes.

The retained 24.06 source run passed 2,847 tests across 161 modules. Its exact ZIP
receipt is reused as baseline evidence. G24.1 runs the current complete suite
again as required by this gate; its own counts, durations and outcomes come from
`verification/task-G24.1/source/report.json` and `QUALIFICATION.json`. Earlier
focused results retain their original outcomes. They are not relabelled as new
G24.1 executions or replaced with inferred passes.

## Integrated behavior and failure paths

The shared ten-identity mixed fixture has five declared phases. Its final live
inventory contains four planned, four unplanned and two rejected identities,
zero currently completed checkboxes, and three retained successful completion
cycles. This checks that a present commitment and past successful work remain
different facts. Planning decisions are not completion evidence.

The scenario checks explicit closed-scope withdrawal, acceptance of revised
scope, and the further gate reopening required by renewed commitment. An
incomplete reopen set or dependency reconciliation fails without publication.
Detached previews and captured trackers remain unchanged by later writes;
addressed stale revisions fail, while independent notes do not invalidate an
otherwise current request. Review/rejection counts and ID-only implementation
streams retain their separate meanings.

Real writer/reader barrier tests check all four planning publication stages.
A nonblocking shared-lock probe establishes the writer's operating-system lock;
explicit process acknowledgements establish when readers attempt and acquire
it. Interruption after catalogue replacement retains the pending diagnostic
until recovery. Interruption after authoritative state finalization can leave a
coherent decision with a stale generated view, requiring explicit synchronization.
Retries do not duplicate decisions or rewrite successful completion history.
These are the existing recovery guarantees, without a multi-file rollback claim.

The existing detailed tests remain the owners of malformed metadata, semantic
corruption even after recomputed hashes, stale request identities, partial
batches, fault injection, all-planned compatibility, read-only captures, modes
and control-character-safe output. The gate reuses those tests and the checked
map instead of introducing a second foundation implementation or duplicate audit
suite. Positive controls make forbidden provider imports/discovery observable;
ordinary operations require no provider worker, credentials or live service.

## Commands and supported installation modes

From the project root, the standard complete test command is:

```sh
python3 -B scripts/test.py
```

The gate's bounded module execution, environment controls and exact commands are
recorded in `verification/task-G24.1/README.md`. All runnable regressions must
pass with no skipped or nonpassing methods. Source Python, fresh/reused wrappers
and an isolated wheel built from the delivered source distribution exercise the
same maintained scenarios, with actual interpreter and module-origin checks.

Strict tracker validation includes generated views, retained evidence and all
model metadata, without executing models:

```sh
./queuetie check --generated --strict-evidence --strict-models \
  --model-scope all --single-model-units --json
```

The G24.1 records above retain that gate's actual accepted execution. To inspect
the delivered current source, which also includes task 25.01's transfer contract,
use its complete suite evidence and a fresh output filename:

```sh
python3 -B scripts/check_planning_foundations.py \
  --suite verification/task-25.01/source --allow-tracker-progress \
  --output /tmp/queuetie-current-foundations.json
```

Each pre-completion source gate disallows tracker changes. Its final archive
check permits only independently verified native progress for that increment.
The original G24.1 archive check allows named tracker files only and independently
verifies their native
meaning: one G24.1 completion, cleared current selection, the expected closed
seven-member sequence, and unchanged earlier identities and evidence. Code,
tests, fixtures, scripts, configuration, policy and qualified documentation must
still match their recorded inputs. A tracker allowance alone is not acceptance
of arbitrary edits.

## Completion, delivery and limits

The full source gate passes before queuetie records G24.1 done. A native dry-run
previews the gate completion; native publication records its evidence and closes
`planning-dispositions` at 7/7. Task 25.01 then becomes ready. No later checkbox,
platform hold or unrelated gate is completed by this action. Prior notes,
planning decisions, successful cycles and the earlier DONE prefix remain intact.

The final ZIP includes source, tests, documentation, native tracking and actual
verification records. Fresh extraction checks every manifest member and mode,
the qualified source identity, recomputed contract-map evidence, strict native
state and the ordinary/transition/scheduling/inspection/foundation workflows.
The exact archive report is produced beside the immutable ZIP. Extraction does
not claim another full-suite execution.

The actual interpreter, operating system, shell and build prerequisites are
reported by the G24.1 environment probe. Unexecuted Python versions, macOS/Bash
3.2, other operating systems, network filesystems and live provider services
remain outside this gate's execution evidence. Task 07.01, release gate G07.1
and later public feature sequences remain separately tracked. Package version
stays 0.20.1; this gate requires no production runtime or inherited test changes.
