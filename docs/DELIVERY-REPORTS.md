# Delivery coverage and release acceptance — 31.04

Delivery reports distinguish planning commitment, implementation, prerequisite
readiness and explicit acceptance. A milestone can have runnable work and blocked
work at the same time. Finishing its implementation does not accept its gate.

```sh
queuetie status --milestone foundation --json
queuetie status --release v1 --json
queuetie status --delivery --json
queuetie status --release v1 --label storage --state pending --limit 20 --offset 0
```

Scope reports accept the existing inventory filters: literal `--search`, repeated
`--state`, `--disposition`, `--parent`, `--group`, `--label`, provider/has-model,
priority bounds, `--sort`, `--limit` and `--offset`. Repeated labels retain their
existing any-of meaning (`--label-mode any`); `--label-mode all` requires every
normalized label. Empty lists impose no restriction. Task history, tree and
context modes remain separate. [Label discovery and grouped reading views](LABELS.md)
use the same membership rules without changing declared delivery scope.

Filters select implementation rows within the declared scope. Pagination applies
after filtering, with `total`, `matched`, `displayed` and `next_offset` describing
that captured page. Full scope counts, acceptance, coverage and blockers (at the requested detail)
remain visible, including when the page is empty. `matched_counts` describe the
filtered implementation independently. Filtering never changes prerequisites,
scope, ownership, readiness or acceptance.

Reports include:

- Separate implementation-task, gate and joint-unit counts; done, remaining,
  runnable, blocked and deferred work use native eligibility. Shared references
  count each implementation identity and work unit once. Per-scope gate counts
  cover the actual prerequisite closure including its own gate; omitted declared
  gates remain explicit coverage errors. Off-plan/archived references are
  diagnosed without entering current committed implementation counts.
- Implementation finished with acceptance still pending; gate prerequisite
  readiness, execution selectability and `acceptance_ready` remain distinct.
- Unfinished prerequisite paths for scope members and the acceptance gate, with
  edge provenance, `outside_scope` and `outside_filter`, at the requested
  [blocker detail](#blocker-detail-and-report-size). These diagnostics are
  computed before row filtering/pagination, so a hidden member's external
  blocker stays visible. A blocker is a graph prerequisite, not proof that a
  particular service or machine is unavailable.
- Current pending/accepted/stale/unknown acceptance and immutable prior snapshots.
  Current definitions never rewrite historical accepted scope or evidence.
- Separate live unplanned and rejected inventories and counts. Those retained
  proposals are outside committed implementation; report filters do not promote
  them. Archive inspection remains available through ordinary status/history.

## Declare a release

A release names an explicit gate and declared commitments. The gate's normal
`requires`/`after` prerequisites are the scheduling authority; commitments create
no graph edges. This independent declaration lets coverage detect an omitted
acceptance obligation. It does not duplicate milestone membership or ownership.

For existing milestone `foundation` at `G42.1` and existing pending gate `G44.1`,
save this UTF-8 JSON list as `commitments.json`:

```json
[
  {"milestone": "foundation"}
]
```

Preview and apply the declaration with concrete gate prerequisites:

```sh
queuetie add --release v1 --title "Version one" --gate G44.1 --convert-gate \
  --commitments-file commitments.json --requires G42.1 --dry-run --json
queuetie add --release v1 --title "Version one" --gate G44.1 --convert-gate \
  --commitments-file commitments.json --requires G42.1 --expected-revision SHA256
queuetie status --release v1 --json
```

Replace `SHA256` with the preview's revision. A preview reserves no identity;
application checks captured inputs under the native writer lock. Add/edit also
accept `--description`, `--description-file`, `--requires` and `--after`.
`--commitments-file -` reads stdin; it cannot share stdin with the description.
The commitment file is limited to 1 MiB and must be separate from managed outputs.
Duplicate JSON fields/commitments, malformed identities and unknown references
are rejected. No editor or provider runs.

The configured TASKS file owns the declaration:

```markdown
## Release v1 — Version one

<!-- release: {"commitments": [{"milestone": "foundation"}], "gate": "G44.1"} -->

Release acceptance contract.
```

## Release versions (47.08)

A release can declare its version as data instead of in names and titles:

```sh
queuetie add v1 --release --title "Version one" --gate G44.1 --convert-gate \
  --commitments-file commitments.json --release-version 2.1.0
queuetie edit v1 --release --release-version 2.2.0 --dry-run --json
queuetie edit v1 --release --release-version ""      # clear it
```

The metadata gains `"version": "2.1.0"` beside commitments, gate and start
barriers. The version is nonblank, single-line printable text. It is shown in
these places:
- `status --release NAME`, delivery and roadmap reports (`version`);
- the generated delivery table (`v1 (version 2.1.0)`);
- roadmap pages and the split index;
- every member task's `status ID` (`release_versions`, which also covers the
  release gate).

`compare` reports a version change as a release definition change. Python
callers pass `version` to `change_release`, and bulk `release` operations
accept a `version` field.

A declared version joins the release acceptance contract, so changing the
version of an accepted release is refused with `completed_claims` until its
gate is reopened. A release without a version has the same contract and
snapshots as before. Releases without a version, and their output, are
unchanged.

**Migrating from versions in text:**
- Keep release names stable and version-free.
- Rename existing version-named releases with `queuetie rename --release
  OLD=NEW` ([container renames](CONTAINER-RENAMES.md)), then declare the version.
- Stop putting versions in task, gate, milestone and sequence titles. Inserting
  or renumbering a release then changes one `version` field per later release
  instead of hundreds of text edits.
- Versions are not expanded in text and not derived from declaration order.
- queuetie versions before 47.08 refuse a release that declares a version, as
  versions before 44.01 refuse the `[planning]` table.

Release IDs use lowercase kebab-case. A release and milestone cannot share the
same acceptance gate. Conversion of a legacy gate is explicit and requires
preservation of its previous implementation/final-gate obligations through
authored prerequisites. Reopen completed claims before conversion or semantic
scope changes; release authoring never supplies implicit lifecycle consent.
Release gate identities cannot be silently reassigned. There is no release
remove operation. `queuetie rename --release OLD=NEW` renames releases,
including swaps, as one previewed change that rewrites typed references, start
barriers and roadmap filters and keeps scope history continuous. A release
whose gate is complete must be reopened first. See
[container renames](CONTAINER-RENAMES.md).

Commitment forms are `{ "milestone": "name" }`, `{ "task": "01.01" }`, and
`{ "task": "01.01", "milestone": "name" }`. Task aliases resolve during native
authoring. Task commitments refer to their milestone owner's acceptance, rather
than a second implementation membership. Historical completed tasks with several
owners need an explicit milestone context; unowned historical work needs a
deliberate milestone association. Commitments name complete joint units: list all
partners, or reference the owning milestone. Overlapping references are deduplicated.

A release can explicitly require milestone gates, extra verification tasks and
other release gates. For example, `edit --release v2 --requires G44.1 G45.1`
requires exactly those concrete boundaries. Names such as `v2` and `v1` introduce
no ordering; an unrelated future milestone never expands an earlier release.
The existing sequence named `release` and `--epoch`/`--series` keep their meanings.
[Typed entity prerequisites](ENTITY-PREREQUISITES.md), delivered in 31.07, can
name these acceptance boundaries directly; concrete gate IDs remain supported.

## Coverage and acceptance

`coverage` resolves each commitment to its required milestone gate and shows the
path from the release gate through the expanded graph. It reports omitted gates,
unowned/ambiguous commitments, off-plan or archived current commitments and split
units. A raw task prerequisite establishes completion, not its owner's acceptance.
Additional prerequisites are allowed and reported without transferring ownership.
Coverage does not pull every pending project task into a release.

An incomplete declaration remains inspectable. `check` reports coverage warnings;
it does not insert missing edges. New release acceptance refuses incomplete
coverage even if all currently authored prerequisites are done. Correct the
explicit prerequisites or deliberately revise the declared commitments.

Accept the release through its gate's own evidence:

```sh
queuetie done G44.1 --message-file release-checks.md --dry-run --json
queuetie done G44.1 --message-file release-checks.md --expected-acceptance SHA256
queuetie status G44.1 --history --json
```

Each required scoped prerequisite must have current recorded acceptance; a
historical completed checkbox with unknown acceptance cannot substitute for it.
The release's evidence records actual checks, results, omissions and scope limits.
Queuetie records the caller's claim and executes no tests itself. Empty scope,
withdrawal or a completed implementation count never implicitly accepts a gate.

Release-bearing snapshots use acceptance schema 2 in the existing native journal
and retain declared commitments, resolved ownership contexts, coverage, gate
contracts, expanded edges/units/order and prerequisite cycles. Coverage is
recomputed from the frozen graph/contracts when reading the snapshot. Earlier
schema-1 milestone snapshots keep their original meaning and bytes. The existing
completion receipt, freshness guard, exact retry and recovery preserve one cycle;
there is no parallel release-completed flag or evidence store.

Semantic edits require explicit reopening of affected completed claims through
the old and new graph. Frozen evidence stays inspectable after correction and
after referenced implementation is withdrawn/archived. Titles and unordered
commitment/prerequisite permutations do not change semantic acceptance scope.
`compare incoming.md` reports release definition, coverage and semantic
acceptance-revision changes, using the existing catalogue comparison contract,
and `release_order_changes` when releases are declared in a different relative
order, because [release order](RELEASE-ORDER.md) ranks by declaration.

## Shared callable and generated reading view

```python
from queuetie.release_ops import change_release
from queuetie.tracker import Tracker

tracker, preview = change_release(root, "edit", "v1", title="Version one", dry_run=True)
tracker, result = change_release(root, "edit", "v1", title="Version one",
                                 expected_revision=preview["revision"])
report = Tracker(root).release_status("v1", labels=["storage"], limit=20)
milestone = Tracker(root).milestone_status("foundation", groups=["01"])
delivery = Tracker(root).delivery_status()
```

Results are detached data. Calls read coherent captured definitions/state/journal
without selecting, completing, migrating or rewriting files. Group 28 can expose
these shared operations through its future general API facade.

Opt in to a generated reading view in `queuetie.toml`:

```toml
[views]
delivery = "views/Delivery.md"
delivery_title = "Delivery coverage and acceptance"
```

Run `queuetie sync`. The native renderer shows summary counts/table and the same
unfiltered delivery report as `status --delivery --json`. Authored strings are
escaped safely, including fence text, terminal controls, HTML and bidi characters.
This projection does not replace TASKS, DONE or state. Existing output ownership,
path validation, per-file atomicity and stale-view checks apply. If a canonical
write succeeds before a view failure, inspect the authoritative declaration and
use `sync` to repair the view; do not repeat an already recorded acceptance cycle.

Focused checks are `test_delivery_reports.py` and `test_delivery_reports_cli.py`,
with affected milestone, acceptance, parser, comparison, transfer, view and CLI
regressions. Follow [the testing policy](TESTING.md). Source checks do not establish
full-suite, installed-package, platform or release qualification; 31.05/G31.1
retain broader acceptance. Dynamic label membership, historical charts and
browser/TUI work remain outside this delivery.

## Blocker detail and report size

Since 39.01, ordinary report queries return counts and bounded pages, and
dependency explanations are explicitly requested. Label, milestone, release and
delivery reports take a `blocker_detail` option, name it in their result, and
always include `blocker_counts`:

| Level | `blockers` rows | Request |
| --- | --- | --- |
| `summary` (default) | Each distinct blocking task outside the filter or scope, once, with `task`, `title`, `status`, `outside_scope`, `outside_filter` and `blocked_members`; no paths | Default |
| `frontier` | For each member, its *nearest* unfinished prerequisites (reachable through completed work only), with `member`, `task`, `title`, `path`, `outside_scope`, `outside_filter` and `status` | `blocker_detail="frontier"`, CLI `--blocker-detail frontier` |
| `paths` | Every unfinished transitive prerequisite of every member, in the frontier row shape: exactly the rows reported before 39.01 | `blocker_detail="paths"`, CLI `--blocker-paths` |

`blocker_counts` reports `members_blocked`, `blocking_tasks`, `outside_filter`
and `outside_scope`, counted over each member's nearest blockers, so they are
the same at every level. Every unfinished prerequisite is either a nearest
blocker or waits behind one, so nothing is hidden: the summary still names
every blocker outside the filter or scope, and `status ID --dependencies` or
`prerequisites` explains any one in full. At the default level output stays
small; `frontier` grows linearly with the members; `paths` grows roughly with
the cube of sequence length (a 1,287-task catalogue produced about 95 MiB).
In frontier and summary mode, `blocker_notice` says how to request more.

The delivery report's `members` page lists 50 rows by default, like the review
and rejected inventories; pass `--limit`/`--offset` to page, or `limit=None`
through the Python API for every member. Its embedded milestone and release
reports use the same page. Counts, coverage and acceptance never depend on the
page or the blocker level.

**Migration.** Before 39.01, `blockers` always held every transitive pair and
the delivery `members` page was unbounded. Both defaults changed deliberately
because they made routine label and delivery queries impractically large.
Consumers that need the complete rows pass `blocker_detail="paths"` (CLI
`--blocker-paths`); consumers that read `member` or `path` from each row pass
`blocker_detail="frontier"` or `"paths"`. Every report states which detail
produced it in `blocker_detail`.
