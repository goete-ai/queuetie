# Release and milestone roadmap views — 40.01 contract

This is the design contract for roadmap views, implemented by
[40.02](../TASKS.md#todo-40-02) and qualified by [40.03](../TASKS.md#todo-40-03).
It describes planned behavior, not a working command. It changes no stored
format: roadmap views are generated reading views and read-only reports over the
existing graph, like the [delivery reports](DELIVERY-REPORTS.md).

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
   covered).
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
| `split` | `none` (default, one file) or `release` (see size bounds) |

Filters select displayed rows only. Counts, acceptance, coverage and readiness
always describe the complete scope, and blockers outside the filter stay visible
through the 39.01 blocker summary. The delivery tree always shows planned work.
Unplanned and rejected work appears only in its own sections. Unknown filter
names and invalid values are configuration errors, as for `labels_filters`.

The same structure is available as bounded JSON, through `status --roadmap` and
`snapshot.roadmap_status()`. Both take the same filters and support `--limit`
and `--offset` over releases. 40.02 defines the exact field names, reusing the
delivery, milestone and release report fields named above.

## Size bounds

- **Member rows:** at most `member_limit` per milestone, followed by
  "N more members", pointing to `status --milestone NAME --offset`.
- **Blockers:** the 39.01 `summary` level. Paths never appear by default.
- **Split output:** with `split = "release"`, the configured path becomes an
  index file listing every release and section with its counts. Each release,
  and the "in no release" and "unowned" sections, get their own file beside it.
  Links between them are relative.
- **No embedded raw report.** The roadmap does not embed the complete JSON
  report the delivery view embeds; JSON comes from `status --roadmap`.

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

1,290 tasks in 40 milestones across 3 releases, with long sequences. With
`split = "release"`, the index lists 3 releases plus the other sections with
counts. Each release file lists its milestones with at most 50 member rows
each, then "N more members". Blockers use the summary level. Under the bounds
above, each file stays proportional to the displayed rows (50 rows per
milestone at most), not to the catalogue. 40.02's scaling test must assert this
with a synthetic catalogue, as 39.01's does for reports.

## Contract review coverage

| 40.01 requirement | Covered by | Existing contract it builds on |
| --- | --- | --- |
| Release, milestone, members and gate structure; separate unowned, unplanned and rejected sections | Structure; examples 1 and 2 | [Release coverage](DELIVERY-REPORTS.md), [ownership coverage](MILESTONES.md), [review](UNPLANNED-REVIEW.md), [rejected register](REJECTED-AUTHORING.md#inspect-rejected-decisions) |
| Implementation and acceptance as separate fields | Structure table; examples 1 and 4 | [Acceptance states](MILESTONE-ACCEPTANCE.md#current-acceptance-and-retained-history) |
| Display order implies no dependency; real order with provenance | Ordering; example 3 | [Typed prerequisites and edge provenance](ENTITY-PREREQUISITES.md), [unordered membership](MILESTONE-CONTRACT.md) |
| Links, filters and size bounds | Links; filters; size bounds; example 5 | [Generated views](CONFIG.md), [bounded reports (39.01)](DELIVERY-REPORTS.md#blocker-detail-and-report-size) |
| Overlap, archived members and changed accepted scope without double counting | Counting; examples 2 and 4 | [Explicit corrections](MILESTONE-ACCEPTANCE.md#explicit-corrections), [frozen snapshots](MILESTONE-ACCEPTANCE.md#one-frozen-claim-per-native-cycle) |
| No stored-format change, rearrangement or automatic scheduling | Boundaries | [Milestone contract](MILESTONE-CONTRACT.md) |

This is a design-only contract. Its executable review checks that the existing
reports supply every fact the views will render. It does not test a roadmap
renderer, which 40.02 implements and 40.03 qualifies.
