# Typed entity prerequisites

Task 31.07 adds explicit boundary references to the existing `requires` and
durable `after` lists. There is one scheduler, one gate checkbox and the native
completion journal. No providers, tests or task descriptions are executed.

## Reference grammar

| Spelling | Boundary |
| --- | --- |
| `task:01.01:completion` | One task's completion, with its native work-unit prerequisites. Task aliases are accepted on input and stored as canonical IDs. |
| `sequence:build:implementation` | Exact current ordinary members, including their units and real prerequisites. A closing gate is excluded unless an implementation member actually requires it. |
| `sequence:build:acceptance` | The final declared gate in that sequence. Ungated/empty sequences cannot supply acceptance. |
| `milestone:foundation:acceptance` | That milestone's associated gate and exact scope. |
| `release:v1:acceptance` | That release's associated gate and explicit scope. |
| `sequence:build:start`, `milestone:r2:start`, `release:v2:start` | Dependent only: a [start barrier](#container-start-barriers-3701) inherited by every current and future implementation member. Never valid as a prerequisite. |

All three components are required; boundaries have no implicit default. Names
are lowercase kebab-case, in separate typed namespaces. Titles are display text.
Legacy task IDs, aliases on authoring input, and `G12` gate-group shorthand keep
their existing meanings. A bare token is never inferred to be a container.
Missing, retired, wrong-kind and malformed targets fail. A typed task reference
cannot use gate-group shorthand. No gate is synthesized.

An empty implementation expansion is reported with `empty: true`, an empty
target list and no acceptance claim. Inspection's `complete` reports completion
of the expanded graph; it is not a substitute for recorded gate acceptance.
Published acceptance inspection additionally reports `acceptance`, distinguishing
pending, unknown historical, current accepted and stale claims. Staged previews
report proposed scope and impact without treating a proposal as recorded evidence.
Earlier gates in an ordered sequence remain actual prerequisites when later
implementation members depend on them.

A dependent container named with `acceptance` always means **its acceptance
gate**. It does not add prerequisites to implementation members. An ungated
sequence cannot be a dependent acceptance boundary. To constrain implementation
starts, name the container's explicit `start` boundary as the dependent; there is
no implicit barrier. Copied member prerequisites do not reach members added later.

## Container start barriers (37.01)

The [Group 37 acceptance review](START-BARRIERS-ACCEPTANCE.md) maps this
contract to its verification evidence.

A sequence, milestone or release can declare that none of its members may start
until prerequisites are met, for example "release r2 work waits for release r1
acceptance":

```bash
./queuetie prerequisites milestone:r2:start --requires release:r1:acceptance --dry-run --json
./queuetie prerequisites milestone:r2:start --requires release:r1:acceptance \
  --expected-revision REVISION --json
./queuetie prerequisites milestone:r2:start --json        # inspect the barrier
./queuetie edit build --sequence --start-after task:09.01:completion
./queuetie add v2 --release --title "Version two" --gate G45.1 --convert-gate \
  --start-requires release:v1:acceptance
```

`--requires`/`--after` (and `--start-requires`/`--start-after` on container
`add`/`edit`) replace that list; an empty list clears it. Values use the same
grammar as task prerequisites: task IDs/aliases (stored canonically), `G12`
shorthand and typed acceptance, completion or implementation boundaries.
A `start` boundary is valid only as a dependent. It is refused in task fields,
container `requires`/`after` fields and delivery reorganization gate keys.
Python callers use `change_prerequisites` with a `KIND:NAME:start` dependent, or
`start_requires`/`start_after` on `change_sequence`, `change_milestone` and
`change_release`.

**Storage.** The barrier is stored once, as an optional `start` object
(`{"requires": [...], "after": [...]}`, empty lists omitted) in the container's
own catalogue metadata. No member task definition changes. Catalogues without
barriers are byte-for-byte unchanged and older readers are not asked to read
the new field until a barrier is declared. `compare` reports a barrier change
as a `start` entry in the container's sequence, milestone or release
definition change; the order of references within a relation is cosmetic,
as for task `requires`/`after` (47.01).

**Derivation.** Each snapshot derives `requires`/`after` edges for every current
implementation member, the way sequence order is derived from the item list.
Implementation members are: a sequence's non-gate items; a milestone's items; and
a release's task commitments plus its committed milestones' items. Joint units
inherit as a whole, so a release task commitment naming one joint member brings
its partners. Only planned members inherit; off-plan release commitments stay
dormant. A task in several containers receives the union of their barriers.

**The closing gate is not a member.** A sequence's final gate and a milestone's or
release's acceptance gate are not given barrier edges. They already depend on
their implementation members, so the barrier reaches them through those members.
An empty container blocks nothing until members are added.

**Membership changes.** Members added later through `add --in-sequence`,
`add --in-milestone`, container `edit`, `move`, bulk requests or milestone
reorganization inherit the barrier with no per-task edit. Removing a member drops
exactly its inherited barriers. Moving, reordering or completing a sequence's
first item does not lift the barrier from the others. Removing the declaration
unblocks every member at once.

**Refusals.** A barrier cannot require its own container's acceptance or
implementation boundary, its members, its closing/acceptance gate, or (for a
release) a committed milestone's gate. These fail with
`details.reason = "barrier_self_reference"`, including when a later membership
change would pull a barrier target into the container. Any other cycle is
reported by the existing cycle detection after expansion. Barrier targets must be
planned, and required work cannot depend on optional work.

**Provenance.** Derived edges carry the relation plus a
`start barrier of KIND NAME` kind. They appear in `status ID --dependencies`
(also under `start_barriers`), `plan` blockers (and its human "waiting for"
text), the blocked `next` refusal's `details.blockers`, delivery/milestone/release
report blocker paths, inspection, and the Python API (`Tracker` and the `Project`
snapshot `status`/`plan`/`next_task` results and `ApiError.details`). Filtered delivery reports still list barrier blockers outside the
filter with `outside_filter: true`.

**Previews and freshness.** Every authoring preview includes `start_barriers`
(declaration changes) and `barrier_changes` (per-member inherited rows before and
after) whenever either generation declares a barrier, and omits both otherwise.
Review tokens bind all managed inputs, so a changed barrier or membership refuses
a stale apply with `stale_revision`. Publication is the ordinary prerequisite
authoring path below: an interrupted derived-view write leaves the authoritative
barrier in place for `sync`, and an exact retry is a no-op.

**Acceptance meaning.** A barrier naming an `acceptance` boundary keeps the 31.07
meaning: a member's completion requires current recorded acceptance of that gate,
and an unscoped historical checkbox is not retroactively accepted (adding such a
barrier is refused until the gate is explicitly reopened and accepted). Frozen
acceptance snapshots retain derived barrier edges, with their provenance kinds,
as part of the captured graph; barrier declarations are not separately frozen.

## CLI and shared callables

Existing `add`/`edit` task, milestone and release prerequisite fields accept
typed targets. The `prerequisites` command addresses all dependent boundary
kinds without looking up their gate IDs:

```bash
./queuetie prerequisites milestone:foundation:acceptance \
  --requires task:09.01:completion --dry-run --json
./queuetie prerequisites sequence:build:acceptance \
  --after milestone:foundation:acceptance --dry-run --json
./queuetie prerequisites task:10.01:completion \
  --requires release:v1:acceptance --dry-run --json
./queuetie prerequisites sequence:build:implementation --json
./queuetie status 10.01 --dependencies --json
```

Supply the preview's `revision` with `--expected-revision` when applying the
same request. Without assignments, the command inspects exact targets, captured
membership/binding, full prerequisite closure and unfinished blockers, including
external blockers. An empty `--requires` or `--after` explicitly clears that list.
Only supplied lists change. Repeated exact assignments are a no-op.

`queuetie.references.inspect(tracker, reference)` returns detached inspection
data. `queuetie.prerequisite_ops.change_prerequisites(root, request, *,
request_file=None, expected_revision=None, dry_run=False)` returns the proposed
or published `Tracker` and detached report. Supply exactly one request object or
separate UTF-8 JSON file; `"-"` means stdin. Files are acquired before locking and
their project/output bindings revalidated under the native writer lock.

## Different assignments in one final graph

`prerequisites --request-file proposal.json --dry-run --json` accepts:

```json
{
  "edits": [
    {"dependent": "milestone:foundation:acceptance", "requires": []},
    {"dependent": "release:v1:acceptance", "requires": ["milestone:foundation:acceptance"]}
  ]
}
```

There must be 1–1000 edits within the 1 MiB JSON input limit. Each names one
dependent and complete replacement `requires` and/or `after` lists. Duplicate
resolved dependents fail, including two spellings of the same gate. All edits
are staged against one source generation and the final graph is validated once;
valid edge reversals do not publish an intermediate cycle. This operation edits
prerequisites only. It does not imply lifecycle consent or general Group 28
heterogeneous authoring.

The [native delivery proposal](MILESTONE-REORGANIZATION.md) also accepts typed
prerequisite lists in `delivery.gates`. Its keys may name an acceptance boundary
instead of a gate ID. A simultaneously proposed milestone gate binding resolves
against the final declaration, and a prerequisite can name a milestone created
in that proposal. Existing exact obligation, acknowledgement, reopening,
selection and withdrawal decisions remain required. The same transfer writer,
receipts and recovery own publication.

## Release chains (47.07)

A release chain is a set of releases where each one waits for the acceptance of
the one before. Release B *waits for* release A when one of these names
`release:A:acceptance` or A's gate ID in `requires` or `after`:
- B's start barrier, or the start barrier of a milestone B commits to;
- one of B's implementation members, or B's own gate.

`reorder --chain` moves a release in the chain. The declaration move and the
rewiring publish together, and the final graph is validated once, so no
intermediate cycle is published:

```bash
./queuetie reorder r1b --release --after r1 --chain --dry-run --json
./queuetie reorder r1b --release --after G51.1 --chain --expected-revision TOKEN   # a gate ID names its release
./queuetie reorder r0 --release --before r1 --chain   # r0 becomes the head
```

Moving X after A (or before B) does the following:
- **Closes X's old gap:** X's old successor's links that named X now name X's old
  predecessor, or are removed if X was the head.
- **Links X:** X's own links now name its new predecessor. A release without
  links gains `release:X:start` requiring `release:A:acceptance`.
- **Rewires the neighbour:** the release that waited for A now waits for X. A new
  head's successor gains `release:NEXT:start` requiring `release:X:acceptance`.

Each link keeps its form and spelling. A barrier entry stays a barrier entry, a
member or gate entry stays where it was, a gate ID becomes the neighbour's gate
ID, a typed reference stays typed, and the relation (`requires` or `after`) is
kept. Edges that are not chain links are untouched.

The preview lists every removed and added value per dependent under
`edge_changes`. It also gives the same edits under `prerequisite_edits` as a
`prerequisites --request-file` body. A stale review publishes nothing.

The usual checks apply: cycles, completed scopes, active work and barrier
self-references. A release linked to several predecessors or successors is
refused with `ambiguous_chain`, which lists the links found. Rewire such a chain
in two steps: `prerequisites --request-file` with your own edits, then `reorder`
without `--chain`. Each step is validated.

**Converting per-member links to start barriers.** A barrier stores the link
once, and members added later inherit it. One request file replaces the
member and gate entries with a barrier. For example, if r2 waits for r1 through
`02.01 after G51.1` and `G52.1 requires milestone:m2:acceptance, G51.1`:

```json
{
  "edits": [
    {"dependent": "release:r2:start", "requires": ["release:r1:acceptance"]},
    {"dependent": "02.01", "after": []},
    {"dependent": "G52.1", "requires": ["milestone:m2:acceptance"]}
  ]
}
```

```bash
./queuetie prerequisites --request-file convert.json --dry-run --json
./queuetie prerequisites --request-file convert.json --expected-revision REVISION
```

Each edit replaces its whole list, so keep the gate's other prerequisites.
Python callers pass `chain=True` to `reorder_containers`. A bulk `reorder`
operation takes `"chain": true`.

## Scope, freshness and evidence

Metadata retains typed intent, not a second editable expansion list. Graph edges
retain the native `requires`/`after` reason plus `typed KIND REFERENCE` provenance.
Multiple references to one endpoint preserve distinct reasons without duplicate
edges. Unit contraction, optional restrictions, off-plan validation and cycle
witnesses use the existing graph.
Typed references on unplanned/rejected ideas remain dormant and do not adopt an
acceptance contract or create delivery obligations.

Previews expose `references` and `reference_changes`: exact membership, resolved
gate, units, transitive prerequisites and blockers. The prerequisite-only review
token binds all managed inputs and the exact request. Transfer/model/editor
capture also binds affected typed scope. Revalidation under the writer lock
refuses changed aliases, membership, gate bindings and other captured inputs.
Removing a referenced container fails until references are explicitly edited;
there is no silent rename or name reuse. Title-only changes are inert for claims.

Changed bindings or prerequisite closures expose completed consumers, including
ordinary tasks and downstream claims through pending nodes. Ordinary authoring
requires explicit reopening first. Delivery/sequence transfers preview and
compose the exact native correction set. Old completion cycles remain retained;
new acceptance never rewrites the old scope or evidence.

Typed acceptance targets require current recorded acceptance, not merely a
historical checkbox. Referenced sequence gates and gates consuming typed scope
use native frozen acceptance, including nonblank evidence, the same completion
receipt and exact retry/recovery. Existing unscoped historical completions are
not retroactively certified: explicitly reopen and accept the reviewed boundary.
A `task:G41.1:completion` reference deliberately requests ordinary completion.

Version-3 acceptance snapshots retain typed intent, exact expansions, provenance,
prerequisite closure and any sequence root boundary alongside the existing unit,
contract and completion-cycle evidence. They are checked against their frozen
graph, not today's names. Schema-1/2 snapshots and state schemas 2–9 remain
readable without rewriting. No new tracker state schema is introduced. Native
cycle identity and retained scope distinguish old and renewed claims; imported
history still has explicitly unknown provenance.

## Publication and verification limits

Prerequisite-only authoring replaces TASKS once and then publishes TODO and
configured reading views through the normal publisher. It never writes DONE or
selection state. If a derived write fails after TASKS succeeds, the authoritative
edit remains; inspect it and run `sync`. An exact assignment retry is a no-op,
not a repair of stale generated views. Native multi-file atomicity limits remain.

Focused tests cover all endpoint pairs in both directions, gated/ungated/empty
sequences, units, aliases, cycles, final-graph bulk edits, stale reviews, completed
claims, scope retargeting, frozen evidence, CLI parity, CRLF/custom paths and
native interruption/recovery. Start barriers are covered by `test_start_barriers.py`
and `test_start_barriers_cli.py`. Follow [the verification scope policy](TESTING.md).
Full-suite, installed-package, platform and release qualification remain separate
31.05/G31.1 obligations. No runtime release version is changed by this increment.
