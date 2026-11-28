# Milestone membership and acceptance contract — 31.01

Implementation update: [31.02's native foundation](MILESTONES.md) supplies
membership, scoped gate edges and ownership policy. [31.03 acceptance](MILESTONE-ACCEPTANCE.md)
adds frozen scope/evidence and native corrections. The reorganization,
reporting and typed-reference requirements below retain their later task owners.

This is the normative design for Group 31, refining the
[milestone plan](MILESTONES-PLAN.md) and [product decision](PRODUCT-EVOLUTION-PLAN.md).
It defines requirements for subsequent implementation; it adds no working CLI
option, catalogue field, state schema or Python API. The current
[format](FORMAT.md), [sequences](SEQUENCES.md), [planning transitions](PLANNING-TRANSITIONS.md)
and [moves](SEQUENCE-MOVE-CLI.md) continue to govern delivered behavior.
[TASKS.md](../TASKS.md#todo-31-01) owns task status.

The [worked examples](MILESTONE-EXAMPLES.md) give expected graph, ownership and
acceptance results. Names of records and boundaries below describe the domain
contract, not syntax to paste into today's tracker. Storage and authoring belong
to 31.02, acceptance to 31.03, reorganization to 31.06, reporting to 31.04,
typed references to 31.07, and runtime qualification to 31.05/G31.1. These shared
operations precede the general Python API in Group 28.

## Independent concepts and authorities

| Concept | Authority and meaning |
| --- | --- |
| Task | Existing canonical ID, definition, disposition and checkbox in TASKS; journal/state retain completion cycles and decisions. |
| Numeric group and parent | Organization. Unconverted numeric-group gates retain their existing automatic scope. Parentage creates no prerequisite. |
| Label | Classification only; no delivery, ordering or acceptance effect. |
| Sequence | Its one ordered member list derives predecessor edges. It remains an execution-order assertion. |
| Milestone | One definition owns stable identity, title/description, an unordered exact member set and one acceptance-gate association. |
| Gate | One existing gate-task identity, checkbox and completion history. It accepts a declared contract and can require additional work. |
| Release | One definition names stable identity, title/description, its gate and declared commitments; explicit prerequisites on that gate determine acceptance. |

Milestone and release IDs are stable, project-local, lowercase kebab-case
names in separate typed namespaces. Only the native rename changes an ID
([container renames](CONTAINER-RENAMES.md); releases since 47.04, milestones since 47.05). It rewrites
live references in the same publication, records continuity in scope history,
and is refused while the container's gate, or another accepted contract naming
it, is complete. Titles can change without renaming an ID.
They need no numeric relationship to member IDs or gates. Referenced or
historically accepted identities cannot be recycled to denote another delivery.
Deleting a container requires explicit handling of live references and
obligations; retained acceptance still resolves its original identity/snapshot.
This does not change legacy sequence-name reuse in projects without new references.

TASKS remains the current definition authority. State can retain adoption,
correction and acceptance provenance, but cannot become a second editable
membership source. There is no per-task authoritative owner field, copied gate
member list, label-derived scope or release-completed flag. Derived indexes and
frozen historical snapshots are permitted and must be identified as such.

## Membership and the effective graph

A milestone's members are exact canonical live ordinary task IDs, including
completed tasks when deliberately included. Resolve aliases before validation;
duplicate canonical IDs, missing/retired IDs and gates in implementation
membership are errors. An empty milestone is permitted and reports empty
implementation; its gate is still pending until explicitly accepted.

The associated gate must be a live planned gate task, deliberately created as a
scoped gate or explicitly converted from legacy scope. A gate is associated with
at most one milestone or release. An existing sequence may close on that same
gate: these are views of one acceptance identity, never separate claims. Its
sequence obligations remain operative even if they exceed the milestone scope.
An arbitrary reference to a legacy gate does not convert it.

For milestone M with members S and gate G, derive **G requires each member of S**.
Membership order creates no edges among members. A permutation of S changes no
semantic scope or revision. Writers may render it deterministically without
canonicalizing files on read. External `requires` and durable `after` obligations
remain explicitly authored on the actual dependent task/gate, with their
existing meanings. Do not copy the derived S edges into editable gate metadata.

The semantic scope revision binds canonical member identities, complete unit
membership, gate association, resolved prerequisites, relevant sequence order
and acceptance-contract text (the entity description and gate description).
Canonicalize unordered sets for this purpose; titles and labels do not define
scope. Changes to captured contract text require review without trying to infer
whether an English edit changes a requirement. Raw-file freshness guards can
remain stricter than semantic equality, as they are in existing authoring.

Use the existing expanded task graph and effective work units for validation,
readiness, completion, impact and reporting. Preserve each edge's provenance
(explicit, sequence, legacy group/final gate, milestone membership or typed
reference). Deduplicate endpoints without losing multiple reasons for an edge.
Reject self-dependencies, cycles and required-to-optional dependencies after
expansion. Optional inclusion is execution policy, not an exception to those
rules. No new scheduler, priority rule or selection policy is introduced.

Every milestone that includes a member of a multi-task joint unit must include
**all live members**, including already completed partners. Moving ownership
moves that complete unit. Units retain their current single-group restriction,
internal `requires` behavior and prohibition on internal `after`. Multi-task
unit members still cannot become individual sequence steps. A milestone can
span numeric groups and several sequences without weakening these rules.

Membership edits preserve task IDs, catalogue block locations, prose, labels,
parentage, model overrides, actual sequence order and history. Adding a child,
sequence step or label match never implicitly appends it to a milestone. A
dependency on another milestone's member or gate never transfers ownership.

## Prospective ownership adoption

Ownership enforcement is explicit project opt-in, separate from authoring or
referencing a milestone. The adoption boundary is the **configured catalogue**,
including optional groups, not a label, numeric prefix, selected sequence or
report filter. Outside an adopted project, legacy capture remains unchanged;
milestones may be introduced incrementally without requiring all unrelated work
to have an owner. Duplicate pending ownership and partial units are invalid
wherever milestones are used, even before project-wide adoption.

Within an adopted project, every live, planned, unfinished ordinary task has
exactly one primary milestone owner. This includes verification tasks, blocked
work, selected work and all kinds of deferred work. Optional planned work is a
commitment even when excluded from the current forecast. Unplanned and rejected
proposals are not commitments and cannot be current milestone members. Retired
identities have no live ownership. Gates are acceptance obligations: their owning
entity is their association, not a recursive implementation membership. Legacy
and standalone gates keep their explicit acceptance identities without requiring
a milestone that contains them.

Adoption previews the exact pending commitment inventory and owner assignments.
Publish it only when each such task has one owner, joint units are complete and
affected gates/claims are reconciled. It does not implicitly convert legacy gates
or assign a default owner. Legacy group acceptance can overlap milestone scope;
that is an additional acceptance obligation, not a second primary owner.

Once adopted, planned creation, fresh planning, restoration of pending work and
ownership edits must supply or retain a valid owner in the same proposal. An
ordinary planned capture without placement reports the missing owner before
writing; explicit unplanned capture remains available for ideas. Existing
group-only or sequence placement supplies organization/order, not milestone
ownership. A deferral cannot avoid ownership validation. Turning enforcement off
requires a deliberate policy change with visible coverage impact; it withdraws
no commitment or gate prerequisite and changes no historical acceptance.

Completed historical tasks may remain outside ownership indefinitely. Including
one in a new milestone neither reopens implementation nor backdates acceptance.
Completed members may be referenced by several deliveries; frozen historical
membership is not another current owner. For a renewed pending commitment,
reopening must explicitly retain or choose **one** current owner, remove any
other current membership of that renewed unit, and reconcile affected claims.
No old exemption, accepted snapshot or dependency chooses its owner. A completed
partner still travels with a reopened joint unit.

Ownership defects must be inspectable with exact IDs, candidate owners and unit
partners. Never repair them on read. A hand-edited invalid adoption cannot be
used to select or complete uncovered work; diagnostic inspection and explicit
repair must remain possible. Native recovery finishes its already authorized
intent under captured-input guards, without inventing placement or consent.

Withdrawal uses existing planning decisions and rationale, including explicit
dependent-commitment reconciliation. Remove current milestone membership in the
same proposal, retain history and acknowledge changed gates. Removing membership
or an edge alone never means that the commitment was withdrawn.

## One gate and zero to N verification prerequisites

The membership-derived implementation requirements and explicitly authored
external requirements combine on the same gate. A gate may require zero, one or
many additional verification tasks. Those tasks keep their own definitions,
owners and evidence. A sequence can order them; an independently owned milestone
can supply its own acceptance boundary. There is no gate-as-container type.

Finishing verification tasks does not finish the consuming gate. Requiring a
verification task's completion does not imply acceptance of its owner milestone;
require that milestone's gate when that stronger boundary is intended. Conversely,
requiring an external acceptance gate adds its transitive prerequisites without
copying its members into the consuming milestone. Zero extra verification tasks
and zero implementation members never waive explicit gate evidence.

## Typed prerequisite boundaries

A typed reference carries an entity kind, canonical identity and explicit
boundary. `requires` versus durable `after` remains the relationship kind; the
reference states what must be satisfied. Resolve through the same graph:

| Entity and boundary | Concrete prerequisite endpoint(s) |
| --- | --- |
| Ordinary task / completion | The named task's checkbox; effective unit prerequisites still apply. Completing one partner does not complete the rest. |
| Gate task / acceptance | That gate identity with its normal acceptance prerequisites and evidence provenance. |
| Sequence / implementation-complete | Every ordinary member of the captured sequence, excluding gate entries as direct endpoints. Preserve all actual predecessor and external edges, including intermediate gates on prerequisite paths. |
| Sequence / acceptance | The explicitly listed final gate under the existing closing-gate convention. Empty or ungated sequences cannot supply acceptance. |
| Milestone / acceptance | Its one associated gate. |
| Release / acceptance | Its one associated gate. |

There are no implicit defaults between sequence implementation and acceptance.
An empty implementation expansion reports empty, not accepted. No other
entity/boundary combinations are admitted by this increment. A missing,
ambiguous, retired or wrong-kind target fails; do not infer a gate from a name,
numeric prefix, label or last ordinary member. A sequence containing multiple
gates still has exactly its final gate as the declared closure; earlier gates
remain ordinary graph prerequisites, not competing inferred closures.

An ordinary task or gate can be the dependent. A sequence, milestone or release
used as the dependent means **its acceptance gate**, never every member. Thus
task-to-container, container-to-task and all acceptance-to-acceptance endpoint
pairs have one expansion rule. A sequence without a closing gate cannot be the
dependent container. To prevent implementation from starting, author explicit
member-task prerequisites; container-wide start barriers are outside scope.

The sole authored external relationship lives on the resolved dependent task or
gate; a container-facing adapter edits that same relationship, not a second
container dependency list. Retain typed target intent and resolved provenance.
Legacy string task IDs and gate-group shorthand retain their original meaning;
they are not silently reclassified or rewritten into new references.

Resolve current membership and gate bindings when forming a proposal, bind them
to its revision, and revalidate under the writer lock. A sequence
implementation-complete reference uses its exact current ordinary-member set,
not an unbound promise about future steps. Later membership/binding edits must
show changes to all affected references and edges; completed consumers require
the same explicit correction as direct dependency edits. Freeze the resolved
scope at acceptance. Do not store another editable expanded member list.
Renamed titles, reused sequence names, changed aliases or retargeted gates must
not silently rebind live references or historical claims; removal of a referenced
container requires explicit reference edits, and sequence incarnations remain
distinguishable in retained context.

## Legacy scope and deliberate conversion

Absent new metadata means existing behavior. A legacy gate depends on all live
planned ordinary tasks in its numeric group, including children; the last legacy
gate in catalogue order depends on preceding legacy gates. New scoped gates do
not enter that automatic legacy-gate ordering. Scoped gates have only their
declared membership and ordinary explicit/sequence prerequisites; sharing a
numeric prefix with another scoped gate adds nothing.

Conversion is a reviewed mutation, never a read, label edit or milestone
reference. It binds the exact old graph and proposes exact membership, gate
association and external requirements. Show both direct and transitive scope,
edge kinds, lost obligations and any final-legacy-gate change. Converting one
gate can affect the remaining legacy gates; analyze the whole affected group
and all downstream consumers, including release acceptance.

Every removed implicit final-group-gate edge needs an explicit decision: replace
it with a named gate prerequisite to preserve the obligation, transfer the
obligation to a named acceptance boundary, or deliberately withdraw it with
rationale and affected-claim reconciliation. Do not silently discard it because
the gates now have different scopes. New implicit edges caused by a different
remaining final legacy gate must likewise be shown and reconciled, or the
proposal must convert the affected gates together. Unrelated legacy groups
remain unchanged. See the [two-gate migration](MILESTONE-EXAMPLES.md#legacy-gate-conversion).

An implementation member removed from a gate needs a destination owner and
acceptance obligation, or explicit withdrawal. A destination owner's existence
alone does not preserve a release's acceptance requirement: show whether its
gate remains in the consuming acceptance closure. All choices are exact named
decisions under the existing transfer/planning impact rules, not blanket consent.

A completed legacy gate has no new scoped acceptance snapshot. Converting it
requires explicit reopening and subsequent acceptance under the new contract,
even if all members are already complete. Retain its original completion and
unknown/omitted provenance; never populate a historical snapshot from the
conversion-time definition. Correct downstream completed claims explicitly.

## Readiness, evidence and corrections

Report implementation completion, prerequisite readiness, execution eligibility
and acceptance separately. All members being done establishes only implementation
completion. Additional verification, external tasks/gates, sequence order or
durable `after` may still prevent gate readiness. Holds and optional policy can
prevent selection even when prerequisites are satisfied. Only explicit completion
of the gate records acceptance; a forecast or progress count cannot do so.

New scoped milestone/release acceptance requires nonblank supporting evidence.
The legacy `--no-message` completion remains valid historical/legacy behavior;
it cannot be used for a new scoped acceptance. Evidence states actual checks,
outcomes, omissions and scope limits, and can reference prior still-applicable
results. Queuetie records the caller's claim; it runs no tests, builds, models
or task descriptions and cannot certify that a claim is true.

The same rule applies when addressing the scoped gate directly or through a
sequence closure; an alternative selector cannot bypass its acceptance contract.

Each acceptance cycle must retain, as one coherent captured claim:

- Entity and gate identities, acceptance contract and semantic scope revision.
- Exact implementation members and unit membership, including completed members;
  applicable sequence order, typed bindings and expanded prerequisite edges.
- Direct and transitive acceptance prerequisites, the specific prerequisite gate
  cycles, and relevant member/verification-task completion cycles.
- Release commitments and their coverage result when accepting a release.
- The gate's own completion-cycle identity, exact evidence/digest and actual
  UTC/Git provenance, using existing journal/ledger conventions.

Legacy member evidence without a known cycle stays explicitly unknown (or uses
its retained legacy record identity); do not manufacture cycles, timestamps or
prior scoped acceptance. New acceptance can truthfully include such historical
implementation while exposing the evidence limit. Existing strict-evidence
validation still applies when requested. Referenced evidence must remain
resolvable through removal, repeated completions and corrections.

Current definitions and accepted snapshots are distinct. A semantic change to
accepted membership, gate binding, acceptance contract, relevant ordering or
prerequisites requires explicit reopening of every affected successful claim
before publication. Compute impact across the old **and** new graph, including
paths through pending intermediates, so removing an edge cannot hide a claim.
Acknowledging a changed scope does not accept it or substitute for reopening.
Title/classification-only edits do not manufacture new acceptance or reinterpret
the frozen contract; changing acceptance requirements is a semantic change.

Reacceptance records a new cycle bound to the new scope and cycles; previous
snapshots and evidence stay intact. An exact retry cannot create a second cycle
or attach old evidence silently to new scope. Current acceptance reports resolve
the current gate cycle, not any older successful checkbox or retained snapshot.
New future delivery normally gets a new milestone so earlier releases keep
their declared obligations.

## Releases and coverage

A release definition names one scoped gate and an explicit, unordered set of
declared commitments: milestone identities and/or ordinary task identities.
Task commitments resolve to their primary milestone acceptance obligation; they
are references for coverage, not a second membership/owner list. A completed
historical task with no owner needs deliberate inclusion in a milestone if a new
release claims its acceptance. If a completed task belongs to several current
milestones, require an explicitly named milestone acceptance context for that
commitment; do not choose one arbitrarily or treat historical membership as a
primary owner. Unit commitments name complete units. Before typed entity
authoring arrives in 31.07, implementations can name the concrete gate/task
prerequisites explicitly; both forms must resolve to this same graph.

The release gate's explicit prerequisites are the scheduling authority. They can
require milestone gates, verification tasks and explicitly named earlier release
gates using the same typed-reference and completion machinery. Declared
commitments alone create no edges. This separate declaration makes omissions
detectable rather than defining coverage as whatever the gate already happens
to require. Do not duplicate each milestone's member list in the release.

Coverage compares each declared commitment's required acceptance gate with the
release gate's transitive acceptance closure in the expanded graph. Reaching a
task's completion alone does not cover its owner's acceptance. Report omitted
gates, unowned commitments, split units, current versus accepted revisions and
outside-filter prerequisite paths. Additional dependencies are permitted and
reported; they do not transfer ownership. Missing coverage prevents new release
acceptance even when its currently authored prerequisites are all done. Diagnosis
never inserts an edge or withdraws a commitment automatically.

Release scope is explicit, not all pending project work. An unrelated future
milestone cannot enlarge an existing release. An edit to a referenced milestone
can affect a pending release and requires review; if the release was accepted,
its frozen claim remains historical and current claims need explicit correction.
An earlier release prerequisite binds the earlier acceptance cycle and snapshot
at acceptance. Names such as `v1-1` and `v1-0` carry no automatic version order.
A later release can be ready only after any **explicitly required** earlier gate
is accepted, and still needs its own evidence and completion.

Reports deduplicate task identities and distinguish implementation-task, gate
and work-unit counts. Filters never hide outside-scope blockers or coverage
errors. Unplanned/rejected counts stay separate from delivery progress; empty
or withdrawn scope never implies acceptance. The existing sequence named
`release` and the `--epoch`/`--series` sequence aliases retain their meanings.

## Publication and compatibility obligations

31.06 composes membership, ownership, scope conversion and external-edge changes
in one validated proposal, reusing [transfer composition](SEQUENCE-TRANSFER-COMPOSITION.md)
and [planning decisions](PLANNING-TRANSITIONS.md). Preview the final graph, old/new
scope, preserved/changed order, selection/holds, release coverage and exact
required acknowledgements, reopenings, cancellations and withdrawals. Validate
the final combined graph rather than publishing temporarily invalid steps.

Use captured revisions, native writer locking, durable typed receipts, exact
retries and semantic reconstruction during recovery. Pending publication is
diagnosed, not treated as coherent acceptance. No publication before the intent
and an authoritative change with stale generated views remain distinct outcomes.
Retain existing per-file atomicity limits. Ordinary membership/policy edits do
not write DONE; explicit gate completion uses its evidence-first transaction.
Group 28 must consume these operations, not create a parallel migration writer.

All catalogue/state/journal forms readable today remain readable with their
existing meaning and byte/mtime preservation. This includes state schemas 2–9,
expanded and compact planning evidence, legacy completion records and all pending
receipt versions. Pending receipts retain their existing refusal/recovery rules;
compatibility does not turn them into ordinary readable settled state. Missing
metadata never adopts ownership, converts gates or creates acceptance snapshots.
Unsupported/invalid inputs remain errors. Older binaries reading new formats are
outside scope. The [compatibility inventory](MILESTONE-EXAMPLES.md#legacy-format-compatibility)
identifies concrete forms and retained regression owners for later qualification.

No general Python facade, label-derived delivery, automatic version sequencing,
retrospective acceptance, unordered sequence mode, container-wide start barrier,
historical chart or UI is delivered by this contract.
