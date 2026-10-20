# Milestones, scoped gates and release acceptance

## Decision and implementation status

The 2026-10-17 product refinement makes **delivery membership independent of
task IDs and execution order, with explicit acceptance**. It refines Group 31
of the [product evolution plan](PRODUCT-EVOLUTION-PLAN.md); it does not create a
second competing release system.

The [31.01 contract](MILESTONE-CONTRACT.md) and its
[worked examples](MILESTONE-EXAMPLES.md) specify the decisions below, including
prospective project adoption and legacy compatibility. The
[31.02 foundation](MILESTONES.md) implements native membership, scoped gates and
basic ownership policy. [31.03 acceptance](MILESTONE-ACCEPTANCE.md) adds frozen
scope/evidence, current-claim inspection and explicit corrections through native
completion and recovery. [31.06 reorganization](MILESTONE-REORGANIZATION.md) adds
combined membership, obligation and native correction proposals.
[31.04 delivery reports](DELIVERY-REPORTS.md) add declared releases, acceptance
coverage, filtered blocker explanations and generated reading views.
[31.07 typed prerequisites](ENTITY-PREREQUISITES.md) resolve explicit completion
and acceptance boundaries through the native graph and evidence machinery.
Later increments remain planned; [TASKS.md](../TASKS.md)
owns status.
The [31.05 connected workflow](MILESTONE-WORKFLOWS.md) documents source/installed
qualification and retained backward-reading compatibility; G31.1 remains its
own acceptance decision.
The existing numeric-group gate and ordered-sequence rules remain implemented
behavior until the corresponding changes are delivered and a project explicitly
adopts them. This planning document is not the command reference; use the
foundation guide for implemented commands and configuration.

## Execution order and delivery scope

| Concept | Contract |
| --- | --- |
| Task | Stable identity, definition, disposition and retained completion history. |
| Label | Classification and navigation; no dependency, ownership or acceptance effect. |
| Sequence | Ordered task membership; each step depends on its predecessor. |
| Milestone (planned) | Unordered explicit delivery membership with an acceptance gate. |
| Release (planned) | Explicit acceptance prerequisites across milestone gates, with summaries over the same graph and evidence. |

Inter-sequence dependencies already exist as explicit prerequisites between
member tasks or gates. A task in one sequence can require another sequence's
closing gate. The sequence container itself has no dependency field. Existing
`requires` and durable `after` relationships remain operative.

A task may belong to both a sequence and a milestone. The sequence supplies real
execution order; the milestone supplies delivery ownership and acceptance.
Milestones can span several sequences and include complete joint implementation
units. Listing A before B in a milestone introduces no A-to-B dependency.
Existing sequence order is not removed by assigning milestone membership;
changing it requires an explicit, previewed sequence edit.

For a sequence stored as `[A, B, C]`, the array itself supplies `B requires A`
and `C requires B`. Those derived edges combine with explicit prerequisites;
there is no separately maintained copy of the sequence's ordering edges.

Keep sequences ordered. An unordered sequence mode is outside this plan; shared
implementation helpers need not make the public concepts interchangeable.
Neither a sequence length cap nor labels substitute for delivery scope.

## One authoritative membership definition

A milestone records its identity, description, exact task members and associated
acceptance gate once. Derive its gate's member prerequisites from that definition.
Do not maintain a second editable copy in a gate dependency list or per-task
owner field. Derived indexes are allowed. Gate requirements on external tasks or
other acceptance gates remain explicitly authored dependencies.

Preserve task IDs, source locations, descriptions and history. Membership changes
do not move catalogue blocks. A milestone's gate is associated with the scope,
not an implementation member that depends on itself. Complete joint units must
move together; scope validation must use the same effective work-unit graph as
the planner.

Membership refers to exact task identities. Adding future tasks to a sequence,
numeric group or label never silently expands a milestone or an earlier release.
A prerequisite on work owned elsewhere does not copy it or transfer ownership.

## Ownership and coverage from the foundation

Within an explicitly adopted project delivery scope, every pending commitment
has one primary delivery owner. Define adoption and enforcement boundaries
before changing existing project validation. Unplanned/rejected proposals remain
outside committed delivery; capture does not implicitly promote or assign them.

Basic ownership validation ships with membership and scoped gates in 31.02:

- Detect unowned pending commitments in the adopted scope.
- Reject duplicate current ownership and partial joint units.
- Keep historical completed tasks outside the new ownership scheme when desired.
- Explain ownership decisions required when historical work is reopened.
- Preserve ordinary capture and legacy catalogues outside an adopted policy.

Historical membership in accepted scopes is not a second current owner. A
completed task can be referenced by a later delivery without rewriting its
implementation completion. Any renewed pending commitment requires an explicit
ownership decision under the adopted policy.

Release coverage checks compare declared release commitments with their relevant
acceptance closure. They identify omitted acceptance obligations without pulling
all pending project work or every later task into an earlier release. Diagnostics
never repair coverage by silently adding dependencies or withdrawing work.

## Scoped gates and compatibility

New milestone-scoped gates derive their implementation scope from declared
membership, independently of numeric prefixes. Their dependencies on other gates
are explicit. The current automatic final-group-gate relationships do not apply
merely because two scoped gates share a prefix.

Legacy gates keep their current group scope and implicit final-gate relationships
until a deliberate conversion. Introducing or referencing a milestone must not
reinterpret an existing gate. A conversion preview shows the old and new expanded
scope, every dependency added or removed, and any replacement for an implicit
gate relationship.

Retain one dependency engine, lifecycle model, evidence journal and recovery
protocol. The change reaches graph construction, validation, completion,
correction, inspection and history; it is not just a replacement of the
numeric-group expansion loop.

Backward reading compatibility is an acceptance requirement for these changes:
new versions must read every catalogue and state format supported today, retain
its dependency and evidence meaning, and leave bytes unchanged on read. Missing
new metadata means the existing behavior, not implicit milestone adoption or
gate conversion. Qualify this with retained legacy fixtures and mixed legacy/new
projects. Supporting older binaries reading newly introduced formats is outside
scope.

## Gate composition

A gate remains one explicit task identity and acceptance record. It can require
zero to N additional verification tasks alongside the scope it accepts. Use an
ordered sequence when those tasks form a real chain, or a milestone when they
need independent delivery ownership and their own acceptance boundary. Ordinary
task prerequisites already compose verification work; no gate-as-container type
is needed.

Zero additional verification tasks still requires the gate's own acceptance
evidence. Multiple verification tasks retain their individual histories and do
not automatically complete the gate. A prerequisite milestone's acceptance and
the consuming gate's acceptance are separate claims; neither replaces the other.

## Readiness, acceptance and retained history

Finishing all implementation members makes acceptance ready. The gate still
requires its own explicit completion and nonempty evidence for the declared
acceptance contract. Evidence is a caller claim; queuetie does not execute tests,
build artifacts or certify their results.

Bind each accepted scope to exact member identities, relevant completion cycles,
acceptance prerequisites, scope revision and supporting evidence. Reuse native
journal cycles and receipts. Preserve unknown historical provenance rather than
inventing an acceptance-time snapshot from today's definitions.

Current scope and previously accepted scope remain distinguishable. Adding,
removing or reopening requirements must expose the affected accepted claims and
require explicit reconciliation. Retain all earlier evidence through correction.
New future delivery work normally gets a new milestone; changes to a previously
accepted milestone cannot quietly become requirements of an earlier release.

Labeling completed tasks is classification only. Explicitly including completed
tasks in a new milestone can make its gate ready, but does not reopen their
implementation, rewrite their completion, or claim the new milestone was
historically accepted.

## Bulk reorganization and migration

31.06 extends the existing proposal, preview, freshness, transfer, planning and
claim-impact machinery. One proposal can assign existing tasks to several
milestones, transfer primary ownership, convert legacy gate scope and revise gate
relationships. Validate the final combined graph, not a series of separately
published intermediate catalogues.

The preview must show:

- Membership, ownership and effective dependency changes.
- Preserved or deliberately changed sequence ordering, active work and holds.
- Release prerequisites and acceptance closure affected by the change.
- Each obligation removed from a gate and its destination owner or explicit
  withdrawal with rationale.
- Completed acceptance claims requiring acknowledgement or correction.

Removing an edge does not discharge a commitment. Withdrawal uses the existing
planning rules, including dependent-commitment validation and retained rationale.
Reopening claims, clearing affected selection/holds and acknowledging scope
changes require exact, explicitly named companion decisions. No hidden
reconciliation is permitted.

Use native writer locking, captured-input checks, receipts, exact retries and
interruption recovery. Preserve the distinction between no publication and a
durable authoritative change whose generated views need recovery. Keep existing
per-file atomicity limits. Do not build a parallel migration engine or present a
loop of independent edits as one bulk operation.

Group 28 later exposes and composes this typed domain operation in the general
Python/bulk API. It must reuse these decisions and recovery semantics. Arbitrary
completion, retirement/restoration and unrelated disposition workflows are not
implicitly admitted into generic field-edit batches.

## Typed entity prerequisites

31.07 adds direct, unambiguous references to tasks, sequences, milestones and
releases. These references resolve into the existing task/gate graph; they do
not introduce another scheduler or require callers to look up gate IDs.

| Reference boundary | Resolution |
| --- | --- |
| Task completion | The named task's ordinary completion and prerequisites. |
| Sequence implementation complete | Explicit expansion to the exact implementation members, with their real prerequisites and the referenced scope bound to the proposal. This does not assert acceptance. |
| Sequence acceptance | Its explicitly declared closing gate; reject an absent or ambiguous gate. |
| Milestone acceptance | Its associated acceptance gate and authoritative member scope. |
| Release acceptance | Its declared gate and explicit acceptance prerequisites. |

Support dependencies between all declared acceptance boundaries, from tasks to
those boundaries, and from those boundaries to tasks. A milestone gate can
require another milestone's acceptance; a task can require a release's
acceptance; a sequence's closing gate can require an external task. A container
used as the dependent means **its acceptance gate depends on the prerequisite**.
It does not automatically prevent every implementation member from starting.
Container-wide start barriers are outside this change; use explicit task
prerequisites where starting work genuinely depends on something else. A
follow-up decision on 2026-10-19 plans an explicit `start` boundary that
containers store once and every current and future member inherits, because
per-member copies silently miss later members:
[37.01](../TASKS.md#todo-37-01). It leaves the acceptance meaning above unchanged.

Sequence implementation completion and sequence acceptance must remain distinct,
including when the closing gate is itself listed in the sequence. Show exactly
which members and prerequisites an implementation-complete reference expands to.
An ungated sequence can supply that explicit completion boundary; it cannot
supply acceptance without a declared gate. Never synthesize a gate or infer one
from a name, numeric prefix, label or last ordinary task.

The native CLI, shared callable operations, bulk proposals and inspections share
resolution, edge provenance and validation. Detect cycles across every endpoint
combination after expansion and joint-unit handling. Resolve aliases explicitly;
reject missing or ambiguous targets. Capture membership and gate bindings in
previews and acceptance evidence so renaming, membership changes or retargeting
cannot silently alter an accepted claim or escape stale-input checks. A scope
change uses the same impact review and reconciliation as a direct gate edit.

This convenience is implemented by [31.07](ENTITY-PREREQUISITES.md). Direct
task/gate references retain their existing meanings alongside typed references.

## Releases and useful views

A release uses explicit acceptance prerequisites: for example, its gate can
require several milestone gates and an earlier release gate. Release naming or
version numbering creates no dependency by itself. There is no separate
scheduling engine or parallel release-completed flag.

Reports distinguish these dimensions rather than forcing every case into one
status:

| Dimension | Useful distinctions |
| --- | --- |
| Planning | Committed delivery versus separately retained unplanned/rejected proposals. |
| Implementation | Remaining work, runnable members and external prerequisites blocking members. |
| Acceptance | Implementation finished with acceptance pending, accepted scope and subsequent corrections. |
| Coverage | Owned commitments, missing owners, split units and omitted release acceptance obligations. |

An unfinished milestone can contain both runnable and externally blocked work.
A filtered view must still explain blockers outside the filter. Keep current and
accepted scope distinct, deduplicate referenced tasks, and report implementation,
gate and unit counts separately. CLI, callable and generated reading views use
the same graph and safe rendering rules.

These are current-state reports and retained acceptance history. Scope history,
review baselines and progress reports are planned as the `scope-history` sequence
(Group 38); charts and the browser and terminal interfaces belong to the separate
queuetie-web and queuetie-tui projects.

## Delivery order and verification

The stable sequence name remains `release-scopes`; its members are:

| Item | Deliverable |
| --- | --- |
| [31.01](../TASKS.md#todo-31-01) | Delivery model, ownership, gate compatibility and release contract. |
| [31.02](../TASKS.md#todo-31-02) | Membership and scoped gates together, with basic ownership validation. |
| [31.03](../TASKS.md#todo-31-03) | Explicit acceptance, retained scope/evidence and correction. |
| [31.06](../TASKS.md#todo-31-06) | One validated bulk reorganization and explicit legacy migration. |
| [31.04](../TASKS.md#todo-31-04) | Rich coverage, external-blocker reports and release summaries. |
| [31.07](../TASKS.md#todo-31-07) | Typed task, sequence, milestone and release prerequisite references. |
| [31.05](../TASKS.md#todo-31-05) | Source/installed integration, backward reading compatibility and documentation. |
| [G31.1](../TASKS.md#todo-g31-1) | Explicit acceptance of the implemented delivery workflow. |

31.06 and 31.07 are inserted before qualification without renumbering any existing
task. Group 31 uses delivered shared operations and has no dependency on Group
28. The general API consumes its contract, acceptance operations, reorganization,
typed references and reports as they become usable.

Group 29 follows with label deltas, compatible explicit all/any matching,
summaries and generated views. Labels cannot determine gate scope or promote
work. Group 30's optional sequence-size policy remains an independent later
convenience.

Implementation verification should demonstrate independent ready work, complete
joint units, all typed prerequisite endpoint combinations, zero to N additional
verification tasks per gate, legacy-gate conversion, moved or withdrawn
obligations, historical completed tasks, scope correction, release closure,
concurrent edits and interrupted recovery. Retained fixtures must establish that
all currently supported legacy formats still read without mutation or semantic
change. Reuse applicable existing graph, planning, transfer and journal checks;
record actual source/installed evidence. This planning edit itself establishes
none of those implementation claims.
