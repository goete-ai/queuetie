# Release and milestone roadmap views

Roadmap views show delivery scope as release, then milestone, then member tasks
and acceptance gate. Task 40.01 specified them, [40.02](../TASKS.md#todo-40-02)
implemented them and [40.03](../TASKS.md#todo-40-03) documented and qualified
them; see the [example project](#example-project-and-qualification) and the
[G40.1 acceptance review](ROADMAP-ACCEPTANCE.md). They change no stored format: the roadmap is a generated reading
view and a read-only report over the existing graph, like the
[delivery reports](DELIVERY-REPORTS.md).

## Use

```sh
queuetie status --roadmap
queuetie status --roadmap --json
queuetie status --roadmap --only-release v1 --label core --state pending --member-limit 10
queuetie status --roadmap --only-milestone parser --all-members
```

`status --roadmap` accepts `--label` (with `--label-mode`), `--state pending|done`,
`--sort catalogue|id|title`, `--member-limit N` or `--all-members`,
`--only-release NAME` and `--only-milestone NAME` (each repeatable), and
`--limit`/`--offset` over releases. Unknown names are errors. The Python API
offers the same report as `snapshot.roadmap_status(releases=..., milestones=...,
labels=..., label_mode=..., states=..., sort=..., member_limit=..., limit=...,
offset=...)`.

To keep a generated roadmap document current, configure an output path; it is
re-rendered by every native write and by `sync`, and `check --generated` keeps it
honest:

```toml
[views]
roadmap = "views/Roadmap.md"
roadmap_filters = { releases = ["v1"], labels = ["core"], member_limit = 20 }
```

On a 1,290-task catalogue with 40 milestones in 3 releases, the report takes
about 0.7 s and the generated document is about 265 KB.

## Example project and qualification

[`docs/examples/roadmap_views.py`](examples/roadmap_views.py) builds a small
project through the public Python API and walks six phases:

1. **The tree:** release `v1` commits to `parser` and `adapter`; `extra` is in
   no release; `04.01` is owned by no milestone; one unplanned and one rejected
   item sit in their own sections.
2. **Display order implies no dependency:** only `02.01` shows a constraint,
   `after 01.02 (sequence flow)`, and reordering `parser`'s members changes no
   constraint.
3. **Implementation is not acceptance:** completing every member leaves
   acceptance `pending` until the gate itself is completed.
4. **Changed accepted scope:** adding work to the accepted `adapter` requires
   reopening its gate; the roadmap then shows `pending` with
   "Last accepted scope: 02.01 (added since: 02.02)".
5. **Filters and bounds:** a milestone filter and `member_limit` select rows,
   while counts still describe the whole milestone.
6. **The generated document** in `views/Roadmap.md` follows every native write.

Run it against a fresh absolute directory:

```sh
python docs/examples/roadmap_views.py /tmp/roadmap-example
```

Its qualification runs the example, then checks through the CLI that
`status --roadmap --json` equals the API report, that filters and refusals
behave, that reads write nothing, and that `check --generated` detects a
hand-edited roadmap which `sync` repairs. It runs from source
(`tests/test_roadmap_workflow.py`), and from a fresh and a reused launcher and an
isolated offline wheel built from a hash-verified sdist
(`tests/test_roadmap_workflow_installation.py`, which needs the build backend
from `requirements-dev.txt`):

```sh
python3 -B scripts/test.py --pattern 'test_roadmap*.py'
```

## Why

The Plymux architect asked for this before adopting milestones (2026-10-20).
Today the generated work views group tasks only by sequence and put everything
else under "Unsequenced work". The delivery view is a summary table followed by
the complete JSON report. Neither shows unordered milestones or releases, so a
project organized by them has no readable map of its delivery scope.

## Structure

A roadmap has these sections, in this order:

1. **Releases.** Each declared release shows its acceptance gate and state, then
   each milestone it commits to, as resolved by the release report's
   `coverage.commitments` (commitment, owning milestone, required gate,
   covered). A release with a declared version (47.08) shows `Version X.` under
   its heading, `version` in the JSON row and `(version X)` in the split
   index. Releases without one are shown as before. To move versions out of
   titles, see the [migration note](DELIVERY-REPORTS.md#release-versions-4708).
   Uncovered commitments and missing gates appear as coverage errors in place,
   never silently dropped.
2. **Milestones in no release.** Milestones that no release commits to, so
   nothing appears only by omission.
3. **Planned work owned by no milestone.** From the ownership coverage's
   unowned work, so every pending planned commitment appears somewhere.
4. **Unplanned review** and **5. Rejected decisions:** counts and short
   inventories that link to `status --review` and `status --rejected`. They are
   never mixed into the delivery tree.

Each milestone entry shows, as separate fields that are never merged:

| Field | Source | Meaning |
| --- | --- | --- |
| Implementation | Milestone report `counts.implementation` | Done, remaining, runnable, blocked and deferred members |
| Gate readiness | Milestone report `gate` | Whether the gate's prerequisites are complete |
| Acceptance | Milestone report `acceptance.state` | `pending`, `accepted`, `stale` or `unknown` |
| Last accepted scope | Milestone report `acceptance_history` | The most recent frozen snapshot, if any, and what changed since |

Implementation complete is never shown as accepted. A release's gate is
accepted only by its own recorded acceptance, never by its milestones'.

Each member row shows the task ID linked to its canonical definition, the title
(safely escaped), state, readiness status, other milestones it belongs to, its
primary owner when ownership policy is on, and its ordering constraints (below).
The milestone's acceptance gate is listed after its members, with its gate-only
prerequisites (verification tasks and other acceptance gates).

## Ordering

**Display order is presentation only and implies no dependency.** Releases and
milestones appear in catalogue definition order. Members appear in catalogue
order by default, with `id` or `title` available as the inventory sort options.
Each rendered view states this rule once near its top.

Real ordering appears only where it exists in the graph, labelled with its
provenance from the effective dependency edges. Examples are
`after 02.01 (sequence ui-path)`, `requires 09.01 (requires)` and
`waits for milestone r1 (start barrier of milestone r2)`. Only each member's
nearest unfinished prerequisites are shown (the 39.01 `frontier` relation);
`status ID --dependencies` explains any one in full. Completed prerequisites are
omitted. A sequence that crosses milestones therefore shows its order on the
members it actually constrains, in whichever milestone they appear.

## Counting without double counting

- **Overlapping membership.** Only completed, historical work can belong to
  several milestones; each pending commitment has exactly one primary owner, and
  a second pending owner is refused. A completed task in several milestones is
  listed under each, marked "also in m2". It counts in each milestone's own
  scope, as the milestone report already does. Release and project totals count
  each implementation identity once, as release coverage already does, and
  state that milestone rows overlap and must not be summed.
- **Archived members.** Retired tasks are not current members and are not
  listed in the tree. A milestone with archived former members says how many,
  pointing to `status ID --history`. Frozen acceptance snapshots keep their old
  members, which appear only in the "last accepted scope" comparison.
- **Changed accepted scope.** Changing an accepted milestone's scope natively
  requires reopening its gate first, so the milestone shows acceptance `pending`
  with its last accepted snapshot, listing members added and removed since. A
  `stale` acceptance arises only from hand edits; it is flagged as an error that
  needs explicit correction, with the same comparison.
- **Gates and units.** Gates count separately from implementation tasks, and
  joint units count once per unit where the reports count units.

## Links

Task IDs link to their `TASKS.md` anchors, relative to the generated file's own
location, as the existing views do. Archived tasks point to
`status ID --history`. Completed tasks may also link to their `DONE.md` entry.
Milestones and releases link to their catalogue definitions.

## Filters and configuration

A `roadmap` output path in `[views]` enables the view. `roadmap_filters` takes:

| Filter | Effect |
| --- | --- |
| `releases`, `milestones` | Limit the tree to these declared names; the other sections still show their counts |
| `labels` with `label_mode` | Limit member rows, as in the label inventory |
| `states` | `pending` and/or `done` member rows |
| `sort` | Member order: `catalogue` (default), `id` or `title` |
| `member_limit` | Member rows per milestone (default 50; at least 1) |
| `split` | `"release"`: write an index plus one page per release and section (see [split pages](#split-pages)) |

Filters select displayed rows only. Counts, acceptance, coverage and readiness
always describe the complete scope, and blockers outside the filter stay visible
through the 39.01 blocker summary. The delivery tree always shows planned work.
Unplanned and rejected work appears only in its own sections. Unknown filter
names and invalid values are configuration errors, as for `labels_filters`.

The same structure is available as bounded JSON, through `status --roadmap` and
`snapshot.roadmap_status()`, with the same filters and `--limit`/`--offset` over
releases. Its fields:

| Field | Content |
| --- | --- |
| `releases` | Each with `release`, `title`, `gate`, `acceptance`, `implementation` (each task once), `coverage` (`valid`, `problems`, `missing_gates`, `commitments`) and `milestones` |
| `release_pagination` | `total`, `matched`, `displayed`, `limit`, `offset`, `next_offset` |
| `unreleased_milestones` | Milestones no release commits to |
| Each milestone | `milestone`, `title`, `gate` (with gate-only `prerequisites`), `implementation`, `implementation_complete`, `acceptance`, `last_accepted` (`members`, `added`, `removed`, `cycle`), `archived_members`, `members`, `members_total`, `members_matched`, `members_truncated`, `blocker_counts`, `blockers`, `blockers_truncated` |
| Each member | `task`, `title`, `state`, `status`, `also_in`, `primary_owner` (when ownership policy is on), `constraints` (`task`, `title`, `kinds`, `via`) |
| `unowned`, `unplanned`, `rejected` | `count`, bounded `items` and `truncated` |
| `ordering_notice`, `counting_notice`, `filters`, `totals` | The stated rules, the applied filters and overall counts |

Counts and acceptance come from the same helpers as the milestone and release
reports, so they always match those reports.

## Size bounds

- **Member rows:** at most `member_limit` per milestone, followed by
  "N more members", pointing to `status --milestone NAME --offset`.
- **Blockers:** the 39.01 `summary` level, listing at most `member_limit`
  outside blockers per milestone. Counts stay complete, and
  `status --milestone NAME` lists the full summary. Paths never appear.
- **Narrowing:** `releases`, `milestones`, `labels` and `states` filters, and
  release paging in JSON, select a smaller view of a large project.
- **No embedded raw report.** The roadmap does not embed the complete JSON
  report the delivery view embeds; JSON comes from `status --roadmap`.

Output therefore scales with the rows displayed, about 850 bytes of JSON per
member row, never with dependency paths. A large project can also split the
document into pages.

## Split pages

```toml
[views]
roadmap = "views/Roadmap.md"
roadmap_filters = { split = "release" }
```

With `split = "release"` (42.01), the configured path holds an index, and the
directory of the same name without `.md` (`views/Roadmap/`) holds one page per
release, `release-NAME.md`, plus `no-release.md` (milestones in no release) and
`unowned.md` (planned work owned by no milestone). The index lists every release
with its implementation count, acceptance state and milestone count, links to
each page, and keeps the unplanned and rejected sections. Each page links back to
the index and to the task definitions. The other filters apply to every page.

The page set is derived from the catalogue, so queuetie owns that directory:

- **Snapshots:** every `.md` file in it is a managed path, so writer
  snapshots, review revisions, receipts and the compare-and-swap check before
  each write cover pages as they cover fixed views.
- **Lifecycle:** adding a release writes its page and the index. Renaming one
  with `queuetie rename` ([container renames](CONTAINER-RENAMES.md)) writes the
  new page and removes the old one in the same publication, and rewrites a
  `roadmap_filters.releases` entry naming it (`roadmap_filters.milestones` for
  a renamed milestone, 47.05). Removing one, or renaming one by
  editing `TASKS.md`, which releases still allow, is published by the next
  ordinary write or `sync`, which writes the
  new page and removes the page that no longer belongs. Unchanged pages are not
  rewritten.
- **Checks:** `check --generated` reports `stale generated views` and
  `orphaned generated views` (a generated page with no release or section).
- **Unrelated files:** a file without the generated marker at a page path is
  never overwritten: publication is refused until it is moved. Other files in
  the directory are never touched or removed. A file that appears at a new
  page path while a write is publishing is not replaced either; the write
  stops with a conflict.
- **Recovery:** views are written last, after the state that completes an
  operation, so an interrupted publication leaves only stale or orphaned pages,
  which `sync` repairs. Receipt-based recovery is unchanged.

Measured on a 1,290-task catalogue with 40 milestones in 3 releases and the
default member limit: the index is about 1.4 KB, each release page about 40 KB
and the single document 114 KB.

## Boundaries

- Reads write nothing except configured generated views during `sync` and
  publication, load no providers, and change no scheduling.
- No physical rearrangement of `TASKS.md`, no automatic classification, and
  no scheduling inferred from names, versions, labels or display order.
- Text is escaped as in the existing views (controls, bidirectional text,
  Markdown and HTML).

## Contract examples

`A -> B` means A requires B. Braces are unordered milestone membership; square
brackets are sequence order. IDs are illustrative. The executable review
[test_roadmap_contract.py](../tests/test_roadmap_contract.py) builds examples 1-4
through the current API and checks every fact cited from the existing reports.

### 1. A release with several milestones

| Definition | Value |
| --- | --- |
| Milestone `parser` | `{01.01, 01.02}`, gate `G42.1` |
| Milestone `adapter` | `{02.01}`, gate `G43.1` |
| Release `v1` | Commits to `parser` and `adapter`; gate `G50.1`, which requires `G42.1` and `G43.1` |

The gates use separate numeric groups: two legacy gates in one group (say
`G42.1` and `G42.2`) would still carry the old final-group-gate edge until it is
explicitly replaced, which the view must show as a real edge. The release
section lists `v1` with gate `G50.1` and acceptance `pending`, then
`parser` and `adapter`, each covered by its gate. With `01.01` done, parser shows
implementation 1/2 and acceptance `pending`. Adapter shows 0/1. Neither
milestone nor the release is accepted until its own gate is completed. Listing
`parser` before `adapter` creates no edge between them.

### 2. Overlapping and unowned work

Pending `03.01` cannot join both `parser` and `adapter`: a pending commitment
has one owner. Once `03.01` is complete, it can belong to both. Add planned
`04.01`, owned by no milestone; unplanned `05.01`; and rejected `05.02`. Then:

- `03.01` appears under both milestones, marked "also in" the other. It counts
  in each milestone's scope, but once in release totals.
- `04.01` appears under "Planned work owned by no milestone".
- `05.01` and `05.02` appear only in the unplanned and rejected sections.

### 3. A sequence crossing milestones

Sequence `flow` is `[01.02, 02.01]`. Sequence order is the only edge,
`02.01 -> 01.02`. Under `adapter`, `02.01` shows
`after 01.02 (sequence flow)`, although `01.02` belongs to `parser`. No row in
`parser` shows an edge to `adapter`, and milestone listing order adds none.

### 4. An accepted milestone whose scope later changed

Complete `02.01` and accept `G43.1`; adapter shows `accepted`. Adding `02.02`
natively requires reopening `G43.1` first. Afterwards adapter shows
implementation 1/2, acceptance `pending`, and its last accepted scope `{02.01}`
with `02.02` added since. The earlier snapshot and its evidence are unchanged.
Had someone edited the catalogue by hand instead, acceptance would read
`stale`, shown as an error with the same comparison.

### 5. A large catalogue

1,290 tasks in 40 milestones across 3 releases, with long sequences. The
roadmap lists 3 releases with their milestones, each with at most 50 member rows
and 50 outside blockers, then "N more". Output stays proportional to the
displayed rows, not to the catalogue or its dependency paths: about 1.1 MB of
pretty-printed JSON for all 1,290 rows, under 300 KB at `--member-limit 5`, and a
265 KB generated document. `tests/test_roadmap_scale.py` asserts these bounds.

## Contract review coverage

| 40.01 requirement | Covered by | Existing contract it builds on |
| --- | --- | --- |
| Release, milestone, members and gate structure; separate unowned, unplanned and rejected sections | Structure; examples 1 and 2 | [Release coverage](DELIVERY-REPORTS.md), [ownership coverage](MILESTONES.md), [review](UNPLANNED-REVIEW.md), [rejected register](REJECTED-AUTHORING.md#inspect-rejected-decisions) |
| Implementation and acceptance as separate fields | Structure table; examples 1 and 4 | [Acceptance states](MILESTONE-ACCEPTANCE.md#current-acceptance-and-retained-history) |
| Display order implies no dependency; real order with provenance | Ordering; example 3 | [Typed prerequisites and edge provenance](ENTITY-PREREQUISITES.md), [unordered membership](MILESTONE-CONTRACT.md) |
| Links, filters and size bounds | Links; filters; size bounds; example 5 | [Generated views](CONFIG.md), [bounded reports (39.01)](DELIVERY-REPORTS.md#blocker-detail-and-report-size) |
| Overlap, archived members and changed accepted scope without double counting | Counting; examples 2 and 4 | [Explicit corrections](MILESTONE-ACCEPTANCE.md#explicit-corrections), [frozen snapshots](MILESTONE-ACCEPTANCE.md#one-frozen-claim-per-native-cycle) |
| No stored-format change, rearrangement or automatic scheduling | Boundaries | [Milestone contract](MILESTONE-CONTRACT.md) |

The executable contract review (`tests/test_roadmap_contract.py`) checks that the
existing reports supply every fact the views render. `tests/test_roadmap.py`
checks the implemented report and view against those reports, with hostile text,
overlapping and unowned work, filters and CLI validation, and
`tests/test_roadmap_scale.py` checks the size bounds. 40.03 qualifies the views
end to end.
