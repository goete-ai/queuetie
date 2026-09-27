# Planned implementation scope — task 24.04

Scheduling now uses the authoritative task disposition to determine which live
identities are implementation commitments. `planned` is the default. `unplanned`
and `rejected` identities remain available for inspection and retain their raw
metadata, notes and history, while their implementation eligibility is empty.

The existing [transition API](PLANNING-TRANSITIONS.md) makes deliberate commitment
changes using one reconciled proposal. Public disposition commands and direct
off-plan creation remain assigned to sequences 26 and 27.

## One commitment boundary

`Tracker.planned(ID)` reads planning commitment. `Tracker.enabled(ID)` retains its
existing optional-policy meaning. Execution requires planned commitment as well
as the applicable optional, prerequisite, selection and wait rules. Including
optional groups does not plan their unplanned or rejected records.

The same boundary applies to these existing paths:

| Surface | Behavior for unplanned or rejected work |
| --- | --- |
| `plan`, `plan --ready`, `Tracker.pending_units()` and `ready_units()` | No implementation candidate or work unit. |
| Forecast deferred alternatives | No fallback candidate, including after a date or commit wait expires. |
| `next`, `next --id` and current execution focus | No selected or recommended implementation identity. |
| `select`, `defer`, `done` and `done --editor` | Refuse implementation authoring; no completion publication or editor launch. |
| Explicit sequence membership authoring | Refuse inactive members; an explicit planning proposal must establish delivery commitment first. |
| Dependency completion hypotheses | Completion is disallowed and cannot make another unit newly selectable. |
| Shell completion for execution/delivery targets | Offer only eligible planned identities under that command's existing rules. |

Priority, optional inclusion, clock passage, notes, organizational parentage and
ordinary metadata edits cannot change this boundary. Existing planned deferral
behavior remains intact, including the distinction between strict `next` errors
and advisory forecast alternatives. Planning a previously withdrawn task is a
fresh explicit decision; it does not revive a former hold or selection.

Reviewed editor drafts bind to the addressed planning decision history. A task
that leaves planned work and is later committed again cannot reuse an earlier
completion draft merely because its metadata and dependencies look the same.
Unrelated decisions on other tasks do not invalidate that addressed review.

## Effective prerequisites and gates

The effective graph contains active obligations on behalf of planned owners.
Explicit outgoing `requires` and durable `after` fields on off-plan owners remain
in raw metadata with their target identities validated. They are dormant until
an explicit fresh commitment reactivates them. A dormant cycle does not execute;
reactivation must pass ordinary graph and optional-policy validation.

A planned task or gate cannot depend explicitly on an unplanned or rejected
identity. A withdrawal must explicitly include the affected ordinary commitments,
or the relationship must be deliberately edited under the ordinary validated
authoring rules. Rejection never satisfies a prerequisite. Dependency diamonds
and joint-unit inherited prerequisites follow the same rule.

Implicit group-gate membership includes only planned ordinary tasks. Final group
gates still depend on earlier gates; named sequence ordering and numeric group
membership keep their separate meanings. Gate objects remain planned. Live
members of a joint unit must share one disposition, including members with
separate completion histories.

Off-plan membership in an active sequence is invalid. Reads and unrelated edits
do not silently filter the list or drop its order edges. The transition proposal
must explicitly detach the complete withdrawing membership and publish the new
list with the disposition change. Old and proposed relationships determine any
required reopening of completed claims.

Withdrawing a group's last implementation member leaves its pending gate pending.
An empty sequence is empty. A gate still requires an explicit completion with
the ordinary evidence rules; neither withdrawal nor a forecast accepts it.
Earlier successful completion and closure evidence remains retained.

## Empty implementation output

When retained off-plan identities exist but no authorized planned candidate
remains, the implementation queue reports `no-planned-work`. This can coexist
with outstanding unplanned review or retained rejection decisions. It does not
claim that those features were implemented.

For a catalogue containing only unplanned `01.01` and rejected `01.02`:

| Command or field | Result |
| --- | --- |
| `next --json` | `task: null`, `selection_status: "no-planned-work"`, `review_count: 1`, `rejected_count: 1`. |
| `next --id` or `plan --id` | Exactly `no_task` followed by one newline; exit 0 and empty stderr. |
| `plan --json` or `plan --id --json` | Empty forecast, zero planned-pending candidates, separate review/rejected counts. |
| Default overview and generated TODO | Explain the empty planned scope and retain visible review/rejection identities. |

ID-only output contains no review IDs or explanatory prose. The `no_task` token
only describes absence of an implementation candidate. With planned work still
blocked or deferred, strict `next` retains its established error behavior;
advisory `plan --id` retains exit 3 when there is authorized planned work but no
recommendation. Optional planned exclusions are reported as optional exclusions,
independently of retained off-plan counts.

Forecast `pending_tasks` counts unfinished authorized planned tasks.
`total_pending_tasks` includes unfinished planned tasks in excluded optional
groups, and `optional_excluded_pending` is the difference. Ordinary overview
lifecycle pending/done counts remain separate. Off-plan trackers include
`review_count` and `rejected_count` for their live identities; those are never
treated as completed implementation. Existing all-planned forecast shapes,
sorting and empty/completed outcomes remain unchanged. Inspection reports gain
the additive fields documented by task 24.05.

Status eligibility reports use `unplanned` or `rejected` and
`selectable: false`. Task 24.05 supplies [comprehensive inspections](PLANNING-INSPECTIONS.md),
including disposition filters, pagination, counts and captured history. Those
inspection additions do not feed into the scheduling algorithm.

## Legacy captured state and current decisions

State schemas 2–7 remain readable without automatic upgrades or invented decision
history. A legacy snapshot may capture an off-plan checkbox, selection or hold
from the earlier storage increment. Those raw axes remain inspectable and do not
grant current execution eligibility. Reading, forecasting or unrelated authoring
does not clean them up. New select/defer/done operations cannot use them as a
workaround. A deliberate cancellation remains separate from a planning decision.

Structural graph invariants apply across supported schemas: no mixed live unit,
active off-plan sequence membership, or planned explicit prerequisite on an
off-plan target is silently accepted. The transition API continues to require
coherent decision history and refuses to manufacture decisions for legacy
hand-edited off-plan metadata. Schema 8 retains its strict decision/current-state
consistency checks. Archived definitions retain their own captured disposition
and have no live execution scope.

No scheduler query writes persistent eligibility state, changes a disposition,
clears history, advances a clock, or loads a model/provider worker. Scheduling is
a derived view over one validated snapshot.

## Verification

The maintained regressions cover all-planned differential behavior, legacy
captures, optional/date/commit waits, raw dependencies and diamonds, parents,
joint units, completed gate scope, fresh placement, ID-only streams, direct
authoring refusals, and source/wrapper/installed scheduling workflows. Task
evidence and exact archive checks are recorded under `verification/task-24.04/`.

Run the complete maintained suite with:

```sh
python3 -B scripts/test.py --json-report /tmp/queuetie-all-tests.json
```

Focused disposition tests can be selected with
`--pattern 'test_disposition*.py'`. Focused results supplement the complete
regression run; they do not replace it.
