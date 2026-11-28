# Container renames, reordering and release insertion (47.03)

This records the decisions for Group 47's native container operations:

- renaming releases (47.04);
- renaming sequences and milestones (47.05);
- reordering declarations (47.06);
- inserting a release into a release chain (47.07).

Each section names the task that builds it. 47.07 implements section 6 as
`reorder --chain`. It also recognizes links held on the start barriers of
milestones a release commits to, and gate-ID anchors work for any release
reorder; see [release chains](ENTITY-PREREQUISITES.md#release-chains-4707).
47.06 implements section 5:
`queuetie reorder`, `reorder_containers` and the bulk `reorder` kind. Each
position keeps its own trailing separator, so a block that ended the file
without a blank line can move. Bulk reorders lead a request, after any rename,
and share its limits. 47.04 and 47.05 implement sections
1–4 for releases, milestones and sequences: `queuetie rename --release|--milestone|--sequence
OLD=NEW` and the `rename_containers` API command. The rest is planned, and [roadmap views](ROADMAP-VIEWS.md) and
[delivery reports](DELIVERY-REPORTS.md) describe what exists. Corrections made
while implementing 47.04 are marked "(47.04)".

## Why

Two users reported the same gap on 2026-11-27.

- **Renames.** A Plymux user renamed releases by editing their `## Release`
  headings and running `sync`. An implementor on another project asked for
  `edit --release OLD --rename NEW`. Swapping two names today takes two passes
  through temporary names.
- **Reordering.** Both users moved Milestone, Sequence and Release blocks by
  hand to keep sequences declared in release order. They then checked that no
  line was lost or changed.
- **Insertion.** The implementor inserts releases into a chain by rewiring
  barrier edges in separate edits. Done in the wrong order, those edits formed a
  dependency cycle three times in one session.

Hand edits bypass the writer lock, reviewed revisions and impact previews. A
hand rename has three further costs:

- **History.** Scope history records it as an `unattributed` removal of every
  member under the old name plus an addition under the new one
  (`scope_history.py`). Baselines and scope reports then show two unrelated
  scopes.
- **References.** Every typed `release:`, `milestone:` or `sequence:`
  reference, every release commitment naming a renamed milestone and every
  roadmap filter in `queuetie.toml` must also be edited by hand. Otherwise
  `sync` refuses with `unknown_identity`.
- **Acceptance.** If the container is inside an accepted scope, the next
  `check` or `done` reports `stale_acceptance`. The frozen contract records
  container names (`acceptance.py`).

The [milestone contract](MILESTONE-CONTRACT.md) says milestone and release IDs
are immutable, and [entity prerequisites](ENTITY-PREREQUISITES.md) say there is
"no silent rename or name reuse". The decisions below keep the second rule and
revise the first: IDs become **stable** rather than immutable. Only the explicit
native rename changes an ID, and it records continuity, rewrites live
references and never touches an accepted contract.

## 1. Identity continuity (47.04, 47.05)

**Decision.** A native rename publishes a `renamed` scope-history event. Replay
carries the container's membership from the old name to the new one, so there is
no removal and addition.

- One event per rename operation:
  `{"change": "renamed", "renames": [{"kind": "release", "from": "v1", "to": "v2"}, ...], "cause": {...}}`.
  The event also has the usual `position`, `recorded_at` and `head`. Every pair
  in it applies simultaneously, which is what makes a swap
  representable (section 4). `cause.operation` is `rename`, attributed like
  other container edits.
- The event is recorded even for an empty container, so continuity holds when
  members arrive later.
- **Baselines** keep only their position, as today. Comparing a baseline with
  the present maps each name at the baseline through later `renamed` events, so
  `v1` at the baseline and `v2` now are one row. Rows use the current name and
  add `renamed_from`.
- **Scope reports** follow the same lineage. A scope named by its current name
  includes events recorded under earlier names. A reused old name (section 4) is
  a different lineage from the point of reuse.
- **Change reports** (45.01) show a native rename as one container row with
  `renamed_from`, not a removed row and an added row.
- **Retained records stay as written.** These still hold the names of their
  time:
  - transfer receipts and sequence epochs;
  - planning placements and delivery compositions;
  - DONE.md acceptance snapshots.

  Reports that join them to live containers resolve names through the lineage.
  Names are never rewritten in history, which stays append-only.
- **Sequence epochs.** A renamed sequence's epoch counter moves to the new name
  and advances. The old name's record is retained, so a later sequence that
  reuses the name is a distinct incarnation, as [FORMAT](FORMAT.md) requires.
- **Compatibility.** The event needs a scope-history schema bump. Older queuetie
  versions refuse a history containing it, as they refuse the `[planning]` table
  (44.01). Projects that never rename are unchanged.

**Reasons.** Scope history is explicitly membership by `(kind, name)` and rules
out "inference from labels, names, versions or display order"
([scope history](SCOPE-HISTORY.md#boundaries)). Continuity therefore has to be
recorded by the operation that knows the intent. It cannot be guessed later.
A single event per operation, rather than one per pair, avoids a replay order in
which a swap would collide.

**Rejected.**
- Keeping the old name as an input alias, as task aliases do. Aliases
  never rewrite references, and two live spellings of one container would
  weaken the "no silent rebinding" rule.
- Rewriting history to the new name. That breaks append-only replay and the
  digest-bound acceptance snapshots.

## 2. Accepted scopes (47.04, 47.05)

**Decision.** A rename is refused when it would change any current acceptance
contract. The renamed container's gate must first be reopened with the existing
`queuetie reopen`. The same applies to every other accepted container whose
contract names it. The rename never reopens anything itself.

- **The container's own gate.** A release, a milestone or a sequence whose
  closing gate is complete cannot be renamed. This includes a historical
  checkbox without a snapshot: its name may still be the identity that DONE.md
  and other projects refer to.
- **Contracts that name it.** Renaming a milestone committed to an accepted
  release changes that release's contract, so the release is reopened too.
  Renaming a sequence recorded in an accepted closure (`sequences` in the
  snapshot) has the same effect, as does renaming a container named by a typed
  reference in an accepted scope.
- **Mechanism.** The preview and the apply both refuse with `completed_claims`.
  The refusal's `details.reopen_required` lists the gates to reopen (47.04).
  - A changed contract is caught by `validate_completed_scopes`, which
    already runs on every catalogue change.
  - The own-gate rule is a direct check in the rename operation with the same
    code. That rule also covers unscoped historical checkboxes, which have no
    contract to compare.

  After reopening and renaming, the gate is accepted again under the new name,
  with a new snapshot. The old snapshot is retained.
- **Old names stay with their gate.** A milestone or release name recorded in
  any acceptance snapshot may afterwards be held only by the container with
  that snapshot's gate. A rename that would give it to another container is
  refused (`recycled_identity`). This keeps the contract rule that "historically
  accepted identities cannot be recycled to denote another delivery". Renaming a
  reopened container back to its original name is allowed.

**Reasons.** The acceptance contract includes the container `id`, and its
snapshot is digest-bound in DONE.md. A rename therefore changes what was
accepted, and the [milestone contract](MILESTONE-CONTRACT.md) requires explicit
reopening for "a semantic change to accepted membership, gate binding,
acceptance contract". Refusing keeps one rule for every edit to an accepted
scope. It matches 47.08, where changing an accepted release's version needs its
gate reopened. The reported use, renaming releases whose version is
embedded in the name, concerns pending releases. 47.08 removes the need to put
versions in names at all.

**Rejected.**
- Allowing the rename and translating names inside the staleness check through
  the lineage. Frozen graphs contain names inside edge kinds and typed
  references. Translating them would mean reinterpreting a frozen contract.
- Reopening inside the rename request. That would be implicit lifecycle consent,
  which authoring never supplies.

## 3. References (47.04, 47.05)

**Decision.** A rename rewrites every live reference to the renamed container in
the same publication, and nothing retained.

**Rewritten (live inputs):**
- Typed references `KIND:OLD:BOUNDARY`, for every boundary of the renamed
  kind, in:
  - the `requires` and `after` of every task, gates included;
  - container start barriers (`start.requires` and `start.after`, 37.01).

  This covers dormant references on unplanned and rejected ideas, which can
  be promoted and must not resurface with a dangling name.
- Release `commitments` that name a renamed milestone, in both
  `{"milestone"}` and `{"task", "milestone"}` forms.
- `views.roadmap_filters.releases` and `.milestones` in `queuetie.toml`. The
  configuration is already a managed input, and the milestone editor already
  rewrites its `ownership` line in place. A filter the rewrite cannot change
  safely in place is refused with a message to edit the configuration first.
- Generated views. The release page `release-NAME.md` is renamed through the
  existing page lifecycle: the new page is written and the old one removed.

**Not rewritten:**
- Titles and descriptions. They are literal text, as 47.08 decides for
  versions.
- DONE.md completion messages and acceptance snapshots.
- task-state.json ledgers and receipts (section 1).
- Archived task definitions (47.04). Validation requires each live removal
  archive to equal its lifecycle history, so an archive is a retained record.
  Restoring one maps instead (44.15). A typed reference to a container renamed
  natively after the removal is restored under the container's current name,
  and the preview and result list `reference_mapping`. If the old name now
  belongs to another container, for example after a swap, the restore is
  refused with `reused_reference` rather than rebinding silently. The archive
  and the lifecycle ledger keep the old name.
- Bare task IDs and gate IDs. A release's `gate` is a task ID and does not
  change.
- Derived edge kinds such as `sequence NAME` and `start barrier of release NAME`.
  They are recomputed from the catalogue.

**Preview.** The preview lists:
- every rewritten reference as `rewritten_references` rows (holder, field,
  before, after). The existing `reference_changes` field keeps its meaning of
  changed bindings (47.04);
- the configuration change;
- view path changes;
- the history event;
- any `reopen_required` gates.

**Reasons.** Today every dangling reference stops `sync` with `unknown_identity`,
so a native rename that left any behind would not publish. Retained records keep
their names because they are evidence of what was true at the time (section 1).

## 4. Set renames (47.04, 47.05)

**Decision.** One operation takes a set of `(kind, from, to)` pairs and applies
them simultaneously, so names can be swapped or rotated in one publication.

- **CLI.** A new verb:

  ```bash
  queuetie rename --release v1=v2 --release v2=v1 --dry-run --json
  queuetie rename --release r2=r3 --milestone r2=r3 --sequence r2-work=r3-work \
    --expected-revision TOKEN --json
  ```

  `--release`, `--milestone` and `--sequence` are repeatable and can be mixed,
  so a release, its milestone and its sequence are renamed together.
- **Review token (47.04).** Applying requires `--expected-revision`. The token
  is the whole-generation `generation_revision` that `--dry-run` reports, the
  same token `queuetie revision` prints, as for `edit` (45.03). Direct Python
  callers of the shared callable may pass its proposal `revision` instead.
- **Python.** `Project.command('rename_containers', {"renames": [...]})` and
  the shared callable behind it.
- **Bulk (47.09).** A `rename` operation lets `queuetie apply` and
  `Project.apply` combine renames with other changes in one generation. Later
  operations use the new names. Implementation added three limits:
  - It must be the request's first and only rename, so staging stays one
    renamed base generation.
  - It cannot share a request with a `delivery`, whose transfer receipt binds the
    published names.
  - It refuses a rename that a roadmap filter names, because bulk receipts never
    write `queuetie.toml`.

  Recovery after an interruption records the one `renamed` event.
- **Validation.** All pairs are checked against the final name set:
  - every `from` exists;
  - every `to` matches the name pattern;
  - no name appears twice as a `from` or twice as a `to`;
  - a `to` may equal another pair's `from`, which allows swaps and cycles;
  - no `to` collides with a container of the same kind that is not renamed
    away;
  - no accepted identity is recycled (section 2).

  A pair whose `from` equals its `to` is refused. Namespaces stay separate per
  kind: a release and a milestone may share a name, as today.
- **Retries (47.04).** A swap applied twice would swap back, so a rename is not
  idempotent. The required review token is the retry guard: once the rename is
  published, the same token is refused with `stale_revision` and nothing is
  written.

**Reasons.** A separate verb, rather than `edit NAME --release --rename NEW`,
because `edit` addresses one container by its positional name, and swaps need
several pairs. A set also keeps a swap free of temporary names, which the
implementor called out. The `rename` bulk kind follows 48.01, where every native
change should be expressible in one proposal.

## 5. Reorder (47.06)

**Decision.** Sequence, milestone and release declarations can be reordered
within their kind. A new verb moves whole declaration blocks:

```bash
queuetie reorder release-v1 --sequence --before release-v2 --dry-run --json
queuetie reorder r3 --release --after r2 --expected-revision TOKEN --json
queuetie reorder m4 --milestone --first
queuetie reorder --release --order r1,r1b,r2,r3 --dry-run --json
```

- **Kinds and meaning:**
  - Sequences: strict `next` walks them in declaration order.
  - Releases: under `[planning] order = "release"` the forecast ranks them in
    declaration order ([release order](RELEASE-ORDER.md)).
  - Milestones: their order affects only presentation, such as roadmap and
    status listings ([FORMAT](FORMAT.md)). They are included because the
    reported hand edits moved Milestone blocks with their releases.
- **Positions.**
  - `--before NAME` and `--after NAME` name another container of the same
    kind.
  - `--first` and `--last` place the block before the first or after the last
    block of that kind.
  - `--order` lists every container of the kind and permutes the blocks among
    the positions they already occupy.

  Blocks of other kinds, group headings and task definitions never move, even
  where kinds are interleaved in TASKS.md.
- **Bytes.** Each moved block, from its heading up to the next anchor, is
  byte-identical after the move. Only the blank-line separator at the block's
  old and new boundaries may be normalized, so that the file keeps one blank
  line between blocks.
- **Preview.** The preview shows:
  - the declaration order before and after;
  - for sequences, the strict `next` task before and after, and the first
    changed positions of the strict order;
  - for releases, each release's forecast rank and the head of the forecast
    before and after, when `order = "release"`, and a note that ranking is
    unaffected otherwise;
  - for milestones, `presentation_only: true`.
- **Records.** `compare` against the earlier catalogue reports
  `sequence_order_changes` and `release_order_changes`, as 47.01 implemented.
  Milestone order stays unreported there, because it changes no selection.
  Change reports (45.01) name the reordered kind, so clients refresh. Scope
  history records membership, not order, so a reorder adds no scope event.
- **Python and bulk.** The `reorder` operation kind and the shared callable,
  with the same positions.

**Reasons.** A new verb rather than `move --sequence X --before Y`, as one user
suggested. `move` is the task-transfer command, with `--source`, `--to`,
`--position`, receipts and its own request schema. It changes membership,
while a reorder changes only declaration position. Moving blocks among the
positions their kind already holds keeps every other line in place. That is
the property the users checked by hand.

## 6. Insertion (47.07)

**Decision.** Insertion is a reorder of a release that also rewires the chain.
The reorder and the rewiring are staged in one publication, and the final graph
is validated once:

```bash
queuetie reorder r1b --release --after r1 --chain --dry-run --json
queuetie reorder r1b --release --after G15.1 --chain --expected-revision TOKEN --json
```

- **Chain links.** Release B *waits for* release A when B declares, by either
  form:
  - a start-barrier entry `release:B:start` naming `release:A:acceptance` or
    A's gate ID;
  - per-member entries: a `requires` or `after` entry on one of B's
    implementation members, or on B's gate, naming the same.

  A release names its neighbour by name. A gate ID in `--after` or `--before`
  that is exactly one release's gate resolves to that release, so the reported
  `--after G15.1` works.
- **Rewiring `X --after A`:**
  - Each of A's successors' links that name A is retargeted to X.
  - X's own links that name its old predecessor P are retargeted to A.
  - If X had no link, it gains a start barrier
    `release:X:start --requires release:A:acceptance` (the 37.01 form).
  - X's old successor N has its links that name X retargeted to P, or removed
    when X had no predecessor. This closes the gap X leaves.
  - X's block is moved after A's, as in section 5.

  `--before B` inserts between B and its predecessor. When B is the chain head,
  X becomes the new head.
- **Form and spelling.** Retargeting keeps each link's form and spelling:
  - a start-barrier entry stays a barrier, and a per-member entry stays on its
    member;
  - a gate ID becomes the new neighbour's gate ID, and a typed reference
    becomes the new neighbour's typed reference;
  - each entry keeps its relation (`requires` or `after`).

  The operation never converts forms. It also leaves edges unrelated to the
  chain untouched.
- **Refusals.** The operation refuses rather than guesses:
  - `ambiguous_chain` when A has several successors, or X has several
    predecessors or successors (a branching chain). The preview lists the links
    found.
  - When a needed neighbour has no gate to wait for.
  - Every existing check applies to the final graph: cycles, completed scopes
    (`completed_claims` when a rewired edge touches an accepted scope, as in
    section 2), the active unit and barrier self-reference.
- **Preview.** It lists every removed and added edge per dependent, and the same
  edits as a `prerequisites --request-file` body under `prerequisite_edits`.
  A stale review publishes nothing.

**Relation to `prerequisites --request-file`.** Insertion computes exactly the
edits a user would put in a request file. It then stages them through the same
final-graph validation, so reversing a link never publishes an intermediate
cycle ([entity prerequisites](ENTITY-PREREQUISITES.md#different-assignments-in-one-final-graph)).
It adds only the declaration move. A chain that does not fit the link pattern
(for example, a branching one) is rewired with a request file and then
reordered with `reorder` without `--chain`. That takes two publications, each
validated.

**Converting to start barriers.** Per-member chain links are converted with one
request file. Set `release:B:start` to require `release:A:acceptance`, and
replace the lists of the members and gate that carried the old entries, all in
the same request. 47.07 documents this with an example. A barrier stores the
link once, and new members inherit it.

**Reasons.**
- `--chain` is an option of `reorder` because insertion always includes the
  declaration move. Without the option, a reorder never touches edges.
- Retargeting existing links, rather than imposing one form, keeps projects
  that chain through gates working unchanged.
- Releases only, because that is what was reported. Milestone chains through
  `milestone:NAME:start` can follow the same pattern if asked for.
- No release names or versions are renumbered (47.08).

## 7. Hand edits (47.04–47.06)

**Decision.** `sync` keeps accepting hand-edited renames and reorders, and they
are reported as today.

- **Hand rename.** Recorded as an `unattributed` removal and addition. `check`
  warns `unrecorded-scope-change` until the next write records it. `sync`
  infers no rename from matching contents, consistent with scope history's
  no-inference rule. As today, dangling references stop `sync` with
  `unknown_identity`, and a renamed container inside an accepted scope makes
  the next `check` report `stale_acceptance`.
- **Hand reorder.** Not recorded in scope history, which has no order. It is
  visible by running `compare` against a copy of the earlier catalogue before
  `sync` (47.01).
- **Documentation.** Once the native commands exist, roadmap views, delivery
  reports, [FORMAT](FORMAT.md) and USAGE recommend them. They say what the
  hand route loses: continuity, previews and the review token.

**Reasons.**
- TASKS.md is authoritative and hand editing is a documented route, covered by
  `tests/test_roadmap_split.py`. Refusing it would break existing projects and
  older workflows.
- Inferring renames from equal membership would be wrong whenever a container
  is replaced by another with the same members.
- Reporting a hand reorder at `sync` would need a stored copy of the previous
  declaration order. That is new state for a case `compare` already covers.

## Task scope changes

- **47.04:**
  - the `rename` verb and `rename_containers`, for releases first. The bulk
    kind moved to 47.09;
  - the `renamed` scope-history event with lineage in baselines, scope
    reports and change reports;
  - the reference rewriting of section 3, including roadmap filters in
    `queuetie.toml`;
  - the refusals of section 2, including `recycled_identity`;
  - revising the immutability sentence of the
    [milestone contract](MILESTONE-CONTRACT.md) to "stable, changed only by
    native rename".
- **47.05:** the same operation for milestones and sequences. This covers
  rewriting release commitments, the sequence epoch rule of section 1, and the
  section 2 rule for milestones committed to accepted releases and sequences
  inside accepted closures.
- **47.06:**
  - the `reorder` verb and the `reorder` bulk kind for all three kinds;
  - the positions and byte rule of section 5;
  - the previews;
  - change-report coverage.
- **47.07:** `--chain` on `reorder` for releases, with the link definition,
  rewiring, refusals and preview of section 6, and the barrier-conversion
  example.
- **47.09** (added by 47.04): the `rename` bulk request kind for all three
  kinds.
- **44.15** (added by 47.04): restoring an archived definition maps typed
  references through the rename lineage.
