# Sequence moves and planning lifecycle — implementation backlog

**Current delivery status:** planning-state foundations and atomic sequence moves
are accepted through G24.1 and [G25.1](SEQUENCE-MOVE-ACCEPTANCE.md).
[Task 26.01](UNPLANNED-CAPTURE.md) implements direct unplanned capture;
[26.02](UNPLANNED-COMMITMENTS.md) exposes reversible existing-item commitments;
[26.03](UNPLANNED-REVIEW.md) implements live review and generated review documents;
[26.04](UNPLANNED-LIFECYCLE.md) preserves lifecycle and interchange provenance.
[26.05](UNPLANNED-QUALIFICATION.md) connects the end-to-end qualification, and
[G26.1](UNPLANNED-ACCEPTANCE.md) accepts the unplanned workflow.
[27.01](REJECTED-AUTHORING.md) adds explicit rejection and native rejected creation;
[27.02](REJECTED-AUTHORING.md#reconsider-a-rejected-feature) adds explicit reconsideration;
[27.03](REJECTED-AUTHORING.md#inspect-rejected-decisions) adds the rejected register;
[27.04](REJECTED-AUTHORING.md#edits-archives-comparisons-and-recovery) keeps rejections through lifecycle changes;
[27.05](PLANNING-LIFECYCLE-QUALIFICATION.md) qualifies the whole lifecycle and publishes the [user guide](PLANNING-LIFECYCLE.md);
[G27.1](REJECTED-ACCEPTANCE.md) accepts the rejected-items sequence;
later acceptance retains its sequence-27 ownership. The initial planning narrative below is retained as historical scope.

This is **planned work**, not a claim that the runtime already supports sequence
transfer, unplanned or rejected commands. The work is tracked through queuetie's
own catalogue. At backlog creation all 26 added items began pending: 22 implementation items
and four acceptance gates. The frozen initial backlog seed is not changed.

## User requirements

1. Move existing tasks between sequences and handle the associated actions.
2. Support an **unplanned** state that has no delivery commitment or gate
   membership, never enters implementation recommendations, and remains visible
   for review until explicitly planned or rejected. Items can enter and leave
   this state. It is not deferral.
3. Support a **rejected** state to retain features that are not going to be
   implemented. Items can enter and leave rejection, with the decision retained.

## The state model to implement

Planning disposition is a separate concern from completion, readiness, blocking,
selection, deferral, optional policy and retirement. The [24.01 contract](PLANNING-DISPOSITIONS.md) fixes the native values
`planned`, `unplanned` and `rejected`, one `disposition` metadata field and the
future `disposition` authoring verb. Runtime implementation remains later work. Existing ordinary tasks remain planned by default.

| Disposition | Delivery/gate participation | Implementation recommendation | Review/decision visibility |
| --- | --- | --- | --- |
| Planned | Explicitly committed, subject to validated scope and prerequisites | Eligible under ordinary scheduling; may still be blocked or deferred | Normal delivery and task inspection |
| Unplanned | None | Never, including optional overrides, fallback or elapsed waits | Persistent review inventory until explicitly planned or rejected |
| Rejected | None | Never | Retained searchable decision register with a reason and history |

An organizational section, numeric task ID or parent is not itself a delivery
commitment. Off-plan items must have no effective group or sequence gate
membership: do not merely hide them in a view while leaving live prerequisite
edges behind. Their stable identities and historical evidence remain available.

Deferral postpones a **planned** commitment; it does not release that commitment
or turn an item into unplanned/rejected work. Priority changes, dependency
references, review, label edits, optional inclusion and expiration of a wait must
not plan or reconsider a record automatically.

All six transitions between the three distinct values must be defined. Planning
and reconsideration into planned work are explicit fresh commitments. Unplanning
withdraws commitment into review. Rejection records a decision not to implement,
with a nonblank reason. Reconsideration can target either unplanned review or
planned delivery without erasing prior rejection reasons. Repeated equivalent
requests are safe no-ops rather than duplicate decision events.

Current state has one authority, while transition decisions have auditable
history separate from successful completion. A rejection is never a completed
implementation. A completed item needs deliberate execution-cycle and affected
closure reconciliation before changing its current commitment; historical
success records must not be rewritten to fit a later decision. Removal/restore
is independent and must preserve the saved disposition, not implicitly plan it.

## Moving sequences and associated actions

A transfer is one complete proposal over source and destination membership,
order edges, current planning state and any explicitly requested associated
operations. Cover moving between sequences, attaching, detaching, reordering and
ordered batches. Preserve IDs, aliases, text, notes, model overrides and history;
do not implement a move by deleting and recreating the task.

Insertion position and source membership must be explicit and revision-checked.
A stale source, missing destination, duplicate target, invalid batch member or
ambiguous gate effect must fail rather than publish a partial result. The same
proposal drives dry-run output and actual publication.

Sequence membership is not numeric grouping or organizational parentage. The
contract must state which gate and delivery obligations are retained or changed
by each permitted move mode. Display those effects. Any supported reopen,
selection-clear, withdrawal, planning, rejection, cancellation or scope-transfer
action must be named and validated, never a hidden cascade. Do not silently
renumber items or assume that moving a list entry changes all gate ownership.

Validate the final graph across both sequences: source/destination adjacency,
explicit requires/after links, optional policy, joint units, completed prefixes,
current selected work and closed delivery gates. A completed gate must not
silently certify newly assigned unfinished work. Reject partial unit operations
and incomplete affected sets unless the contract explicitly supports and
reconciles them. Preserve earlier closure evidence.

Moving into a delivery sequence cannot implicitly plan unplanned/rejected work.
A withdrawal/rejection proposal removes its active delivery membership and
eligibility only with explicit associated actions. Re-entry needs a fresh valid
placement; it does not resurrect old sequence positions, waits or selections.

## Dependency and reporting requirements

Do not satisfy a planned prerequisite by rejecting or unplanning its target.
Preserve explicit relationships and require an explicit valid proposal for any
affected dependent commitment. Incomplete reconciliation fails before writes.
Define gate-object and joint-unit transitions in 24.01 rather than allowing an
implementation shortcut to strand active delivery obligations.

“No planned work is recommendable” differs from “all requested features were
implemented.” Overviews must show unplanned review and rejected-decision counts.
Default review must continue to surface unplanned items; rejection moves an item
out of that review queue, not into successful completion. No gate is completed
automatically because its implementation scope became unplanned or rejected.

Every task/detail/context/sequence/history/compare view needs an explicit current
or as-of disposition, independent of execution-cycle status. Filters, counts and
pagination must remain coherent. ID-only recommendation output retains its narrow
contract. Render reasons safely; return detached structured data. Ordinary edits,
notes, snapshots, imports, retire/restore and recovery preserve disposition and
history. No provider validation or execution is needed to manage planning state.

## Implementation sequences

| Sequence | Work items | Gate | Entry prerequisite |
| --- | --- | --- | --- |
| `planning-dispositions` | 24.01–24.06 | G24.1 | Existing tracker foundation; no dependency on unfinished provider policy |
| `sequence-moves` | 25.01–25.06 | G25.1 | G24.1 |
| `unplanned-items` | 26.01–26.05 | G26.1 | G25.1 |
| `rejected-items` | 27.01–27.05 | G27.1 | G26.1 |

Within each sequence, the ordinary sequence edges define order. Each group owns
its acceptance gate. The foundations intentionally come first so sequence moves,
unplanning and rejection use one transition/proposal mechanism rather than
incompatible implementations. Gates qualify their own implemented scope; the
foundation gate does not claim later public commands already exist.

The detailed catalogue items cover contracts and fixtures, native metadata,
reversible decision history, planner/gate exclusion, review/reporting, atomic
transfers and associated actions, public commands, corruption/concurrency/recovery,
and real source/wrapper/installed acceptance. Preserve all existing regression
assertions; record actual commands and limitations. Reuse appropriate focused
coverage instead of adding duplicate broad audits.

These implementation tasks were created as ordinary **planned, pending** work.
Current progress is recorded by TASKS/state/DONE, not by this frozen planning narrative. The feature they describe is not being simulated using labels,
deferral or archives. No existing task has been moved to a new state or sequence,
and the initial planning update itself marked no implementation item or gate done.
