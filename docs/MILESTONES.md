# Milestone membership and scoped gates — 31.02

Milestones provide unordered delivery ownership with one acceptance gate.
[Sequences](SEQUENCES.md) provide execution order; [labels](LABELS.md) classify
work. These native operations implement the foundation of the
[31.01 contract](MILESTONE-CONTRACT.md). [Acceptance snapshots and corrections
(31.03)](MILESTONE-ACCEPTANCE.md) and [combined reorganization
(31.06)](MILESTONE-REORGANIZATION.md) extend this foundation.
[Delivery reports and release coverage (31.04)](DELIVERY-REPORTS.md) add filtered
reading views and declared releases. [Typed prerequisite selectors (31.07)](ENTITY-PREREQUISITES.md)
address task, sequence, milestone and release boundaries through the same graph.
[TASKS.md](../TASKS.md#todo-31-02) owns status.

## Create and inspect

In a disposable initialized project:

```sh
queuetie add 01.01 --title "Implement interface"
queuetie add 02.01 --title "Implement storage"
queuetie add G42.1 --title "Accept the foundation"
queuetie add --milestone foundation --title "Foundation" --gate G42.1 \
  --convert-gate --items 02.01 01.01 --description "Accept both capabilities."
queuetie status --milestone foundation --json
queuetie status --milestone
queuetie status 01.01 --json
```

Both tasks can start independently. Their IDs, catalogue locations, descriptions,
actual sequences and earlier history remain intact. The gate derives prerequisites
on the exact members. Reordering `--items` creates no dependency, semantic change
or file rewrite. Existing sequence edges and explicit task/gate `requires` and
durable `after` remain operative.

`status --milestone` lists definitions and prospective catalogue-wide ownership
coverage. With a name it includes description, exact members, implementation
progress, member statuses and gate readiness/completion. An empty milestone
reports empty implementation; its gate remains pending. Implementation completion
and gate completion are separate fields. Current gate completion uses native
journal evidence and [frozen acceptance-time snapshots](MILESTONE-ACCEPTANCE.md).

Task status/context/inventory adds `milestones`, `primary_owner` and
`acceptance_milestone` within `delivery_membership` when milestones or ownership
policy are present. Completed historical membership can overlap; a renewed
pending commitment must have one primary owner. Legacy projects retain existing
report shapes when the new feature is absent.

### Obligations every member shares (49.01)

Write a policy that applies to all of a milestone's or release's work, such as
delivery, integration or client-coverage requirements, once in the container's
description instead of copying it into each task:

```bash
queuetie edit web --milestone --description-file web-obligations.md --dry-run --json
```

Each member's `status ID`, `status ID --context` and `read --method status`
then show it under `inherited_context` ("Inherited from milestone web" in
text), and the roadmap view prints it once under the container's heading. A
release's members include its committed milestones' items. Editing the
description changes what every member shows without writing to any member.

Acceptance already covers this text: a milestone or release acceptance contract
includes the container description. An accepted container's description can be
changed natively only after reopening its gate, and a hand edit makes the
acceptance stale. Completed member tasks are unaffected; their completion
evidence stays as recorded. Labels carry no text. Put a policy shared by
unrelated containers in a document that the descriptions link to.

## One catalogue definition

The configured TASKS file owns each milestone once:

```markdown
## Milestone foundation — Foundation

<!-- milestone: {"items": ["01.01", "02.01"], "gate": "G42.1"} -->

Accept both capabilities.
```

The exact fields are `items` and `gate`. Members are unique canonical live
ordinary IDs; the gate is an existing canonical gate ID. Authoring resolves
aliases before checking duplicates and writes deterministic unordered membership.
The milestone's lowercase kebab-case ID is independent of numeric groups. No
membership/owner map is stored in state or copied into gate dependency metadata.

The explicit metadata marker after the heading adopts this syntax. Legacy prose
headings without such metadata remain prose; fenced examples are inert. Invalid
or orphan comments, duplicate keys and unknown fields fail without repair on read.
LF/CRLF, custom paths, modes and unrelated source spans are retained. Descriptions
must fence reserved catalogue syntax. Schemas 2–9, compact/expanded evidence,
legacy journals and existing receipt recovery retain their meanings. No logical
state schema is added or upgraded by milestone authoring or reading. Scoped
completion extends the native event with a snapshot digest and uses a version-2
completion receipt; its frozen snapshot lives in the journal.

## Edit, preview and apply

```sh
queuetie edit --milestone foundation --title "Foundation delivery" \
  --description-file scope.md --dry-run --json
```

`--items` replaces exact membership; omission preserves it. An empty list is
structurally valid, subject to obligation/ownership guards. Description input
accepts inline UTF-8 or `--description-file`, including `-` for stdin. The
single-milestone operation has no editor or remove. Rename milestones with
`queuetie rename --milestone OLD=NEW` (47.05), which rewrites release
commitments, typed `milestone:` references, start barriers and roadmap
filters, keeps scope history continuous, and is refused while the milestone's
gate, or an accepted release committing it, is complete. See
[container renames](CONTAINER-RENAMES.md). Use
[combined reorganization](MILESTONE-REORGANIZATION.md) for gate reassignment and
multiple memberships. Ordinary task editors remain available.

CLI and shared callable operations use the same proposal and publisher:

```python
from queuetie.milestone_ops import change_milestone

arguments = dict(title="Foundation delivery", description="Reviewed contract.")
_, proposal = change_milestone(root, "edit", "foundation", dry_run=True, **arguments)
tracker, result = change_milestone(
    root, "edit", "foundation", expected_revision=proposal["revision"], **arguments
)
```

At the CLI, apply identical operands with `--expected-revision SHA256` from the
preview. Revisions conservatively bind intent and all captured managed inputs,
including catalogue, configuration, evidence, policy, selection and holds.
Changed inputs require another preview. A preview reserves no identity, creates
no lock/state/view file and never finishes an interrupted operation.

Results include catalogue diff, changed files, membership/ownership changes,
added/removed dependency edges with provenance, gate contexts, eligibility and
selection effects. Invalid proposals use normal structured errors with exact
missing owners or unit partners. Human output escapes authored controls and
Unicode formatting; these operations do no provider discovery or execution.

## Explicit conversion and external prerequisites

A gate keeps legacy numeric-group scope until deliberately converted using
`--convert-gate`. Conversion needs a pending gate and an explicit association
with one milestone. An already scoped gate cannot be converted again. A label,
dependency or reference does not convert it.

Scoped gates derive only declared milestone member edges. Sharing their numeric
prefix creates no automatic final-group edge. Remaining legacy gates retain
implementation scope and final-gate ordering among legacy gates. Adding a child
still enlarges those legacy scopes, not milestone membership.

`--requires` and `--after` on milestone authoring deliberately edit the fields
on its gate task. They are explicit additional requirements rather than a second
member list. They can name zero to N verification tasks or external gates.
External prerequisites do not transfer ownership. An acceptance prerequisite on
the gate does not create a start barrier on every member. To block member starts,
declare an explicit barrier with `--start-requires`/`--start-after` or
`prerequisites milestone:NAME:start`. It is stored once on the milestone and
inherited by current and future members; see
[container start barriers](ENTITY-PREREQUISITES.md#container-start-barriers-3701).

The foundation shows graph changes and refuses lost acceptance obligations.
Every removed implicit final-group-gate edge requires an explicit `requires` or
`after` replacement on its dependent gate. Supply this gate's replacements with
the milestone operation; edit another affected legacy gate explicitly first.
A narrower member set may preserve obligations through explicit prerequisites.
Use [31.06's combined proposal](MILESTONE-REORGANIZATION.md) to move or withdraw
obligations together with exact decisions and native correction history.

Every milestone containing a joint-unit member includes all live partners,
including completed ones. Unit restrictions, cycles, optional-policy constraints,
real sequence edges and off-plan restrictions use existing validators. Ordinary
creation, unit edits, dependencies, removal, planning and lifecycle operations
also validate milestone scope. A new unit partner can use
`add ... --in-milestone NAME` to keep final membership complete atomically.

Changes cannot newly block selected work. Clear the affected selection explicitly
first. Reopen completed gates/consumers natively before changing scope/contracts,
even when proposed members are already done; previous evidence remains intact.
Scoped gate completion requires a nonblank message through either direct or
sequence selectors and never follows automatically from implementation progress.

## Prospective ownership policy

Coverage defaults to `off`; creating a milestone does not adopt project-wide
ownership. Configure it natively with an existing milestone:

```sh
queuetie edit --milestone foundation --ownership report
queuetie status --milestone --json
queuetie check
queuetie edit --milestone foundation --ownership required --dry-run --json
```

The setting is `[delivery] ownership = "off" | "report" | "required"` in
queuetie.toml. Its explicit scope is the complete configured catalogue, including
optional groups, blocked work and deferred commitments. `report` exposes unowned
IDs and emits check warnings. `required` refuses adoption or authoring that
leaves planned pending ordinary tasks unowned. Disabling enforcement is explicit
and changes no gate obligation. Unrelated TOML settings are preserved.

Duplicate pending ownership and split units are invalid in every mode. Historical
completed tasks may remain unowned; unplanned/rejected capture remains outside
ownership. Gates retain acceptance associations rather than becoming implementation
members. New planned creation under `required` supplies `--in-milestone NAME`
(callable `in_milestone=...`), optionally alongside actual sequence placement.

Reopening historical work must retain or establish one complete current owner;
multiple completed references never choose it automatically. Assign an unowned
completed unit to its chosen scope before reopening. Fresh planning, withdrawal
and restoration cannot bypass coverage or leave off-plan milestone members.
Compound placement/withdrawal and ownership transfers use [31.06](MILESTONE-REORGANIZATION.md).
Its explicit `planning` companion can promote reviewed work and assign its owner
and sequence in one final proposal, including under required ownership (01.19). Unsupported incomplete
proposals are refused before publication.

If manually configured required coverage has missing owners, milestone/task
inspection still identifies them. Execution/checking refuses uncovered work;
explicit membership authoring can repair coverage. Reading never assigns an
owner, promotes a proposal or rewrites a file.

## Publication and verification

The native writer lock, captured-input comparisons and complete graph validation
protect publication. TASKS precedes derived views. Policy adoption publishes valid
membership before enabling enforcement; disabling enforcement precedes a scope
change. This definition operation adds no journal event/state receipt and makes
no filesystem-wide transaction claim.

Before TASKS replacement, retry a failed publication. After TASKS succeeds,
inspect persisted membership and use edit to finish any policy change; `sync`
repairs stale generated views. Repeating add on an existing name is a duplicate
error; unchanged edits are idempotent. Existing completion/planning/transfer and
lifecycle receipts retain their own native recovery.

Focused acceptance lives in `test_milestones.py` and `test_milestone_cli.py`, with
old graph/sequence/storage checks retained. The [testing policy](TESTING.md)
separates these results from later installed-package, full-suite, platform and
release qualification.
