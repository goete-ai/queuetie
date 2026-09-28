# Planning dispositions and reversible transitions — contract 24.01

**Status: native metadata storage (24.02), shared transition/history publication
(24.03), planned-only scheduling/effective gate scope (24.04), and consistent
inspections, inventories and captured history (24.05) are implemented.**
The [transition guide](PLANNING-TRANSITIONS.md) identifies the Python API,
schema-8 evidence and recovery guarantees. The
[scheduling guide](PLANNING-SCHEDULING.md) describes runtime eligibility, legacy
captures and truthful empty implementation output. The
[inspection guide](PLANNING-INSPECTIONS.md) describes current fields, composed
filters, live/archive counts and historical provenance. The
[foundation qualification guide](PLANNING-FOUNDATIONS-QUALIFICATION.md) connects
these runtime contracts to checked fixtures and actual regression evidence.
The [G24.1 acceptance guide](PLANNING-FOUNDATIONS-ACCEPTANCE.md) records member
ownership and gate evidence. [Task 26.01](UNPLANNED-CAPTURE.md) implements direct
unplanned creation. Remaining sequence-26 and sequence-27 tasks own the later
public authoring workflows and rejected creation. `plan` remains the existing
advisory forecast. The requirements below specify the complete workflow across
those separately owned increments.

The normative companion documents are [storage and decision history](PLANNING-DISPOSITION-STORAGE.md)
and [CLI and report contracts](PLANNING-DISPOSITION-CLI.md). The [original accepted
requirements](PLANNING-LIFECYCLE-PLAN.md) remain the scope; this document settles
choices that that backlog explicitly delegated to 24.01.

## Independent state axes

`disposition` has exactly three native values: `planned`, `unplanned`, `rejected`.
Absent metadata means `planned`. No label, checkbox, optional-policy entry,
deferral, parent edge, archive marker or selection stands in for that field.

| Axis | Meaning; must not be inferred from another axis |
| --- | --- |
| Planning disposition | Whether this live identity is committed, awaiting a decision, or retained as a decision not to implement. |
| Completion/cycle | Whether the current execution cycle has successfully completed; old cycles remain evidence. |
| Deferral | An explicit hold on a planned commitment, not withdrawal of that commitment. |
| Optional policy | Whether a planned group is authorized in this invocation. Opting in cannot plan an item. |
| Selection | Current execution focus on eligible planned work, not a planning decision. |
| Retirement | Whether the definition is live or archived. Restoration retains its captured disposition. |
| Organization | ID, numeric group, parent and section; these preserve identity and discoverability, not delivery commitment. |
| Delivery membership | Effective group gates and explicit sequence order, derived/validated from planned commitment. |

A live unplanned/rejected ordinary task is incomplete, unselected, without any
stored current deferral (even an expired one), and outside all active sequence
membership. It remains a normal live identity: title, prose, aliases, parent,
labels, exact model request, notes, explicit relationships and historical evidence
survive. Off-plan joint-unit names can remain as retained association, but their
members have no execution eligibility. Archived snapshots describe their own
captured axes rather than inheriting the present.

`planned` means a commitment, not ready, selected, completed, authorized by optional
policy or promised a date. `unplanned` means no delivery commitment and an explicit
persistent review obligation. `rejected` means a retained decision not to
implement, with a nonblank rationale. Neither off-plan value can enter `plan`,
`plan --ready`, `next`, `select`, ID-only implementation output, expired-hold
promotion or deferred fallback. Priority, optional inclusion, labels, metadata
edits, provider resolution and time passage cannot change disposition.

## Transition matrix

All changes between distinct dispositions are deliberate. They require a
nonblank reason and produce one decision event for the complete explicit request.
No transition writes successful completion evidence. The full reconciliations
below apply to a batch just as to one task.

| From → to | Decision | Required delivery effects |
| --- | --- | --- |
| planned → unplanned | Withdraw commitment into review | Explicitly detach sequence membership, acknowledge changed gate scope, cancel stored holds and clear affected selection. Reconcile dependencies, units and completed cycles. |
| planned → rejected | Withdraw commitment and record nonimplementation | Same withdrawal checks; retain the rejection reason and remove from implementation, not from the catalogue. |
| unplanned → planned | Make a fresh commitment | Choose fresh group-only or explicit sequence placement; validate graph, optional policy, units and affected closures. Do not restore old positions, holds or selections. |
| unplanned → rejected | Resolve review with a nonimplementation decision | Retain identity and a nonblank rejection reason; leave active delivery scope empty. |
| rejected → unplanned | Reconsider into review | Keep every rejection reason; resume persistent review, not delivery or execution. |
| rejected → planned | Reconsider and commit directly | Same fresh-commitment checks as unplanned → planned; prior rejection remains history. |

### Creation, same-state requests and reasons

Ordinary existing `add` continues to create planned, incomplete work under its
existing constraints. Explicit `add --disposition planned` has that same default
meaning; it is not a second planned representation. Direct unplanned creation
creates a live review item, not a temporarily planned task followed by withdrawal.
Its initial reason is optional. Direct rejected creation requires a nonblank
reason. Both off-plan forms append a creation decision whose before-disposition
is null and whose after-disposition is the chosen value. They cannot be created
completed, selected, deferred, or placed in a delivery sequence. A planned parent
or numeric group does not change those rules.

A same-state request without a new reason or associated actions is a true no-op:
no new event, timestamps, cycle, generated output, lockfile or changed mtime.
Supplying the same normalized latest reason is also a no-op. A different reason
without `--amend-reason` is a conflict, not a silently rewritten decision or an
accidentally repeated transition. Explicit reason amendment requires the same
state and an existing current decision event; it appends a `reason_amendment`
event, retaining every prior rationale. It cannot smuggle in a state change,
sequence move, reopen or cleanup. Repeating the same amendment is a no-op.
Legacy planned records with no planning event have no rationale to amend; use
an ordinary progress note instead of inventing a historic decision.

New reasons follow the existing lifecycle rule: require text, reject NUL and lone
surrogates, remove surrounding Unicode whitespace, and preserve internal text,
line endings, Unicode composition and punctuation. A provided blank reason is
invalid, including for optional creation reasons. There is no provider lookup or
shell interpolation. Human output escapes control/bidirectional characters;
JSON round-trips the stored text. Rationale is an assertion by the user, not proof
that a service ran or work was completed.

An atomic batch may include ordinary same-target no-op members. Record their
participation separately from actually changed members; do not create spurious
per-member transitions. An all-no-op batch publishes nothing. All targeted members
of a joint unit must be present whenever any member changes disposition. Aliases
resolve to canonical IDs before duplicate and affected-set validation.

## Explicit reconciliations: no hidden cascades

The complete captured proposal lists old/new disposition, source membership,
position, effective gate scope, selection, stored holds, completed-cycle impact,
raw and effective dependency changes, and required named actions. Dry-run and real
publication use that same validation, not independently implemented rules.

| Effect | Required acknowledgement; exact sets, not a wildcard |
| --- | --- |
| Selection | Clear a selected withdrawing member, or another selection made invalid by an explicitly reopened prerequisite. Preserve unrelated selection. |
| Deferrals | Cancel every current hold on a withdrawing target, including expired date/commit records. Preserve its historical events and unrelated holds. |
| Sequence | Detach each withdrawing member from its captured named sequence; preview source and position. Publish the resulting list and disposition together. |
| Gate scope | Name every gate whose effective implementation/sequence scope changes, even if still pending. Acknowledgement does not close it. |
| Completed work | Explicitly reopen the complete affected successful-claim set and retain all earlier cycle evidence. |
| Fresh placement | Name `group-only` or one existing sequence and an explicit insertion position. Validate the final combined graph. |

Extra/irrelevant, unknown and duplicate actions fail, not just missing actions.
Nothing is implicitly selected, renewed, restored, approved or executed.
Selection/deferral histories remain, while only their explicitly named *current*
projections change. Reentry does not reconstruct prior sequence positions from a
decision log. `group-only` explicitly consents to the normal gates of the task's
unchanged numeric group; it is not a way to renumber or bypass those gates.

Sequence removal connects the remaining neighbors in their retained order. It
removes only obsolete *implicit sequence* edges through an explicit detach
proposal. Explicit `requires` and `after` lists are never silently shortened,
converted into historical success, or interpreted as satisfied by rejection.
Appending/reordering unrelated members is not authorized by a disposition change;
sequence 25 owns the full move/attach/detach/reorder authoring contract.

## Incoming dependencies and final graph

An off-plan task's explicit outgoing relationships remain raw metadata but do
not create active obligations on its behalf. Their target identities and field
structure remain validated. Reactivating those edges on fresh commitment must
pass the real graph, optional and completed-claim rules. A retained dormant cycle
is not executable; fresh commitment that activates it is rejected.

A remaining planned task or gate may not acquire a live explicit prerequisite
on an off-plan identity. Withdrawing only the prerequisite fails. The caller
must explicitly withdraw the complete affected ordinary commitment set in the
same valid proposal, or deliberately revise that relationship with existing
authoring before trying again. No planning command silently deletes such a link.
This applies to both `requires` and durable `after`, dependency diamonds,
transitive planned dependents and unit-inherited external prerequisites.

If a planned gate has an *explicit* cross-group prerequisite on a task being
withdrawn, automatic-scope acknowledgement is insufficient. Gates cannot be
withdrawn by disposition authoring. Revise the genuine explicit requirement
under the existing edit/closure rules, or the transition fails. Administrative
convenience is not evidence of prerequisite satisfaction.

Parent links are organizational only. Changing a parent's disposition does not
change children, and a child's fresh commitment does not plan its parent. Stable
IDs and aliases do not cause membership inheritance. Revalidate real scheduler
cycles and required-to-optional restrictions after all proposed effects, not after
separate intermediate per-task writes.

## Gate objects and joint units

**Gate objects are always planned.** They cannot be created off plan, targeted by
disposition transitions, or used as a same-state workaround. They remain governed
by normal `done`, `reopen`, retirement, dependencies and explicit sequence closure.
This deliberately rejects gate-disposition authoring rather than inventing a
fourth administrative closure state. Generic parsing accepts absent/explicit
planned metadata on gates, but rejects off-plan gate values.

Implicit group implementation membership includes only planned ordinary tasks.
The final group gate still depends on the group's earlier gates. Sequence closing
gates depend on their retained explicit sequence and ordinary group obligations;
neither parentage nor sequence names silently transfer numeric-group ownership.
A sequence can include members of other groups, so acknowledge both group and
sequence-closing scope where relevant.

Withdrawing the last implementation member leaves a pending gate pending. It may
have no implementation prerequisites but is **not automatically accepted**. An
empty sequence is empty, not delivered. A later explicit gate completion is a
new user-evidenced acceptance of its current scope, never proof that the retained
unplanned/rejected features were implemented.

All live members of a non-null joint unit must share one disposition, including
members whose execution cycles completed separately. Every disposition-changing
request names the entire live unit. A partial request fails; a stored mixed unit
is invalid data, not something the scheduler silently splits or partially runs.
Preserve unit identity when moving it off plan. Gate/multi-member-unit and
sequence/multi-member-unit restrictions remain unchanged. Explicitly change unit
membership under the ordinary validated authoring rules when separating work is
actually intended; disposition authoring does not dissolve units automatically.

## Completed cycles and closed sequences

A completed ordinary task cannot simply acquire an unchecked meaning while its
successful current checkbox still certifies delivery. Supply an explicit reopen
for it and every affected completed claim. Determine impact across **both old
and proposed relationships**: withdrawal must not hide a previously closed gate
by first deleting its implicit edge. Include completed downstream gates and
sequence successors; pending intermediates can transmit impact. Include the
complete target unit, while honoring ordinary separate-member completion rules.

A new planned member entering a closed group/sequence or preceding a completed
prefix requires explicit reopening of all affected successful claims. A gate
acknowledgement alone is not reopening. Another active selection that becomes
blocked requires its own explicit clear. Incomplete affected sets publish nothing;
there is no auto-reopen/auto-cascade option.

Reopening clears current successful checkboxes only through the existing lifecycle
semantics and begins the appropriate new cycle. It does not replace any earlier
completion message, turn that message into a rejection, or reuse it as a new
success. Withdrawal into either off-plan state cannot call `done` internally.
An exact same-state planned request on already completed work is a no-op and does
not reopen it. Restore and ordinary reopen retain the saved/current disposition;
neither is implicit reconsideration. Restore does not resurrect delivery positions.

## Executable coverage and implementation handoff

The frozen [fixture corpus](../tests/fixtures/planning_dispositions/README.md)
contains independently authored accepted/refused transitions, raw JSON storage,
future CLI syntax and report expectations. The test-only oracle makes these
promises executable. It does not parse Markdown, write files, emulate provider
workers, reproduce the full scheduler, qualify platform locks or implement
publication/recovery. Its integer event ordinals/cycle counters and revision
strings are **abstract witnesses**, not invented production evidence.

| Requirement | Fixture/test ownership | Production owner |
| --- | --- | --- |
| Absent planned, strict enum/canonical metadata | `storage.json`; `StorageFixtures` | 24.02 |
| Six directions, reasons, no-ops, creation | `transitions.json` tags `directions`, `reasons`, `noops`, `creation` | 24.03; public 26/27 |
| Selection and every kind of stored hold | tags `selection`, `deferral`; reentry invariant | 24.03–24.04 |
| Gates, closed sequences, completed cycles | tags `gates`, `closed`, `completed`; union-impact and final-gate invariants | 24.03–24.04; sequence 25 |
| Whole units and retained explicit prerequisites | tags `units`, `dependencies` | 24.02–24.04 |
| Independent identity/parent/retirement | tags `identity`, `organization`, `retired`; archive invariant | 24.02–24.05 |
| State/history mismatch and retry freshness | tags `history`, `corruption`, `concurrency`; replay invariants | 24.03; integrated 24.06 |
| Off-plan-only overview and ID-only promises | `reports.json`; `ReportingFixtures` | 24.04–24.05 |
| Nonconflicting authoring grammar | `cli.json`; `SyntaxFixtures` | 26.01–26.02; 27.01–27.02 |

Run `python3 -B scripts/test.py --pattern test_planning_disposition_contract.py`
for this contract or `python3 -B scripts/test.py` for the complete maintained
suite. Later production tests must reuse the raw fixtures through explicit
adapters; passing this oracle cannot be relabeled as runtime implementation.
The [task evidence](../verification/task-24.01/README.md) records actual execution.
