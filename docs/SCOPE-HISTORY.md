# Scope history, review baselines and reports

queuetie records how delivery scope changes over time: which tasks join or
leave each label, sequence, milestone, release and the project, and where
completions, reopenings and planning decisions fall among those changes. Named
review baselines pin a moment in that history, and reports compare any two
moments. queuetie records the data and reports; clients such as queuetie-tui
and queuetie-web draw the charts. Recording (38.02), baselines (38.03) and
reports (38.04) are implemented and qualified (38.05); the storage is
specified in [FORMAT.md](FORMAT.md#scope-history-and-state-schema-11).

## Quick start

```sh
queuetie baseline record sprint-12 --note "Sprint 12 review"
# ... plan, edit, complete and reopen work as usual ...
queuetie baseline show sprint-12                  # what changed per scope since then
queuetie baseline report --since sprint-12 --label ui --milestone parser --identities
queuetie baseline report --project --series --json  # daily committed and done counts
queuetie baseline retire sprint-12 --reason "Review held"
```

Nothing needs enabling. Every native write records its membership changes;
[baseline commands](#baseline-commands) and the [report command](#report-command)
describe the options. The maintained Python example is
[examples/scope_history.py](examples/scope_history.py).

## Limits

- **History starts when it is first observed. Nothing before that is known.**
  A project's history begins at its first native write that changes membership
  (or its first recorded baseline) after upgrading to a version with scope
  history. queuetie never reconstructs earlier membership from the current
  catalogue. Reports refuse a start time before the observation
  (`before_observation`), series begin on the observation day, and work completed
  earlier is reported only as "completed before observation".
- **Hand edits are recorded late and without a cause.** A membership change made
  by editing TASKS.md is recorded at the next native write (or `sync`) with cause
  `unattributed` and that write's time. A checkbox or disposition changed by hand
  is not a recorded event, so reports do not include it. `unrecorded_changes`
  and `check` (`unrecorded-scope-change`) show pending differences.
- **Positions, not timestamps, order events.** Timestamps have one-second
  resolution and serve only for time-based endpoints and daily series.
- **One history per copy.** Branches and clones each keep their own history, and
  merging diverged histories is not supported. A `history_id` from another copy
  is refused.
- **Older projects that need reconciliation stay as they are.** A legacy state
  with records that newer schemas reject (for example, off-plan metadata without
  a planning decision) does not start a history until those records are
  reconciled; recording a baseline there is refused (`history_unavailable`).
- **Sequence order is not scope.** Reordering is not recorded here; moves remain
  in their own ledger.
- **History grows with the project.** The observation start holds one snapshot
  (about 29 KB of compact JSON for 1,500 tasks) and each later change adds one
  event to task-state.json.

## Consuming reports in clients

- Use the Python API (`Project.capture().scope_report(...)`,
  `baseline_status(...)`) or `--json` CLI output. The CLI's `data` equals the API
  result. Field names are stable; new fields may be added, so ignore unknown ones.
- Identify a history by `history_id` and a moment by its `position`. A client's
  own "since I last looked" is a stored `{history_id, position}` passed back as
  `history_id` and `from_position`; shared team moments are named baselines.
- Counts are `{tasks, gates}` everywhere; gates are acceptance records, not work.
  Never sum overlapping scope rows; use `combined`, which counts each identity
  once.
- Reports are read-only and bounded: counts by default, identities on request
  (`identities`, `member_limit`, `more`). A series has one point per UTC day from
  `history_begins`; earlier days are absent, not zero.
- Reports describe the recorded history. Show `unrecorded_changes` when it is
  nonzero; `sync` records the differences.

## Example project and qualification

[examples/scope_history.py](examples/scope_history.py) builds a small release
plan, records a baseline, makes label, milestone, disposition, completion and
reopen changes, checks the report against the project, draws the series and
retires the baseline without changing the report. The connected scenario
`tests/scope_history_scenario.py` runs it and then the CLI: report and baseline
parity with the API, read-only reports, an interrupted publication caught up by
`sync` as `unattributed`, an interrupted baseline recorded once by its retry key,
and adoption of a recorded legacy catalogue whose earlier completions are
reported only as completed before observation.

- `test_scope_history_workflow` (integration): from source.
- `test_scope_history_workflow_installation` (release): from a fresh and a reused
  launcher, and from an isolated offline wheel built from a hash-verified sdist.
  Needs `requirements-dev.txt`.

The design contract below (38.01) records the decisions behind the feature.

# Design contract (38.01)

## What is recorded today, and what is not

Before 38.02, a probe of the writers (see the executable review below) showed
the following. Scope history now records the changes marked **No** as scope
events, leaving every existing record unchanged.

| Change | Retained today | Where |
| --- | --- | --- |
| Completion, including repeated cycles | Yes, with `recorded_at` | `completions` ledger and DONE.md |
| Reopen, removal, restore | Yes, with `recorded_at` | `lifecycle` events |
| Disposition decisions, including unplanned and rejected creation | Yes, with `recorded_at` | `planning_events` |
| Sequence moves through `move` | Yes, with `recorded_at` | `sequence_transfers` |
| Creating a planned task | **No** | Only the catalogue's current text |
| Label changes | **No** | Only the current label set |
| Sequence creation, membership and order edits outside `move` | **No** | Only the current item list |
| Milestone creation and membership edits | **No** | Only the current item list |
| Release declarations and commitment edits | **No** | Only the current commitments |

Current membership therefore cannot say what a scope contained last week. That
past is lost unless it is recorded when it happens, which is why this sequence
ranks ahead of the visualizations that need it.

## Recorded scope events

38.02 adds an append-only scope history in a new state schema, 11, introduced
the way schemas 3 to 10 were: lazily, on the first native write, never by a
read. Existing keys keep their meaning and no catalogue or journal format
changes.

**One hook, every write.** At each native publication the writer compares the
scope membership of the generation being published with the membership the
history currently records, and appends one event per difference. Every
authoring path (add, edit, incremental labels, sequence and milestone edits,
release edits, moves, bulk proposals, reorganization, disposition changes,
removal and restore) is covered by construction, because each publishes through
the native writer. A difference found that no operation explains, for example
after a hand edit of TASKS.md, is recorded at the next write with cause
`unattributed` and the detection time. It is never backdated.

Writes that today leave state untouched (such as adding a planned task) will
publish state too, so their history is kept. That is the only behavior change,
and it adds data without altering any existing record.

Each event has:

| Field | Meaning |
| --- | --- |
| `position` | Monotonic integer, 1, 2, 3 and so on, within this history |
| `recorded_at`, `head` | UTC time and Git commit, as other events record them |
| `scope` | `{"kind": "label" \| "sequence" \| "milestone" \| "release" \| "project", "name": ...}` |
| `change` | `added` or `removed` (for a release: a commitment added or removed); `record` for a ledger reference |
| `task` or `commitment` | The task ID, or the release commitment |
| `cause` | `{"operation": ..., "operation_id": ...}` naming the native operation, or `{"operation": "unattributed", "operation_id": null}` |

The `project` scope is the set of live task identities, so creation, retirement
and restore are membership events of `project`. A release's membership is its
commitments. Its task scope at any position is derived from the commitments and
the committed milestones' members at that position, never stored twice.
Sequence **order** is not scope membership and is not recorded here; order
changes from `move` remain in `sequence_transfers`.

**Renames (47.04, state schema 13).** A native `queuetie rename` appends one
`renamed` event instead of a removal and an addition:

```json
{"position": 42, "recorded_at": "...", "head": "...", "change": "renamed",
 "renames": [{"kind": "release", "from": "v1", "to": "v2"},
             {"kind": "release", "from": "v2", "to": "v1"}],
 "cause": {"operation": "rename", "operation_id": null}}
```

Pairs may name releases, milestones and sequences (47.05). Every pair applies
at once, so a swap replays without a collision, and the event is recorded even
for an empty container. Replay moves each scope's members to the new name, and
release commitments naming a renamed milestone name its new name, so neither
the milestone nor the releases committing it lose or gain members. The first rename upgrades state to schema 13;
queuetie versions that read only schemas up to 12 refuse it. Earlier events keep
the names of their time. A hand edit of a heading is still a removal and an
addition with cause `unattributed`: nothing infers a rename from matching
contents. See [container renames](CONTAINER-RENAMES.md).

Disposition, completion and reopening are **not** re-recorded. Reports read
them from `planning_events`, the `completions` ledger and `lifecycle`. To place
those records exactly, each publication that writes one also appends a `record`
event referencing it (`{"ledger": "completions", "task": ..., "cycle": ...}`,
`{"ledger": "lifecycle", "operation_id": ...}`,
`{"ledger": "planning_events", "operation_id": ...}` or
`{"ledger": "sequence_transfers", "operation_id": ...}`). Their own `recorded_at`
has one-second resolution, so several records can share a second; positions,
not timestamps, decide what happened before a baseline. Timestamps are used only
for time-series days.

## Observation start

History begins when a project first writes with scope history support. That
first write records an **observation start** before applying its own change:

- a fresh `history_id` (random, identifying this history),
- the time and Git commit,
- a snapshot of every scope's membership, release commitments, and each live
  task's disposition, completion state and gate flag, as they are at that moment,
- the length of each append-only ledger at that moment (planning events,
  lifecycle events, and completion cycles per task), so every earlier record is
  known to precede the observation.

Position 0 is the observation start. Anything before it is reported as
**unknown**: queuetie never reconstructs earlier membership from current
membership. Completions recorded before observation are still facts. Reports show
them as "completed before observation" for the tasks that were members at the
start, without dating them into scopes they may not have been in.

A project that never writes again after upgrading has no history; reports say so
instead of inventing one.

## Review baselines

**Decision: baselines are named, shared and stored in the tracker. Personal
last-review positions are not.**

- **Named baselines** (38.03) record a team decision such as "sprint 12 review":
  `{name, position, history_id, recorded_at, head, note}`. They are created,
  listed, inspected and retired through native commands with the usual previews,
  request IDs and revisions. Retiring one marks it retired; nothing is deleted,
  and history is never rewritten.
- **Personal positions** belong to clients. A user's "since I last looked" is
  per person, changes constantly and would turn every glance into a shared
  write. Clients keep their own `{history_id, position}` and pass it to reports.

A baseline is identified by its name and pinned to a history **position**, not a
time. Reports also accept `since_position` (with `history_id`) and `since_time`,
which resolves to the last position recorded at or before that time. A position
from a different history, such as another clone's, is refused because its
`history_id` differs.

A baseline captures only its position; everything it means is reconstructed
from the history at that position. Nothing is copied, so a baseline cannot drift
from the history it refers to.

### Baseline commands

```sh
queuetie baseline record sprint-12 --note "Sprint 12 review" --dry-run --json
queuetie baseline record sprint-12 --note "Sprint 12 review" --expected-revision SHA256 --request-id review:12
queuetie baseline list [--all]
queuetie baseline show sprint-12 [--scope label:ui]
queuetie baseline retire sprint-12 --reason "Superseded by sprint 13"
```

- `record` pins the current history position. It first records any membership
  change not yet in the history (as `unattributed`), so the position follows
  everything that happened before it. A project without history starts its
  observation here; a legacy state that cannot carry the history yet is refused
  with reason `history_unavailable`.
- `show` reconstructs membership at the baseline's position and compares it
  with the current catalogue: per changed scope, `at_baseline`, `now`, `added`
  and `removed` counts; with `--scope` (`label:NAME`, `sequence:NAME`,
  `milestone:NAME`, `release:NAME` or `project`), the identities added and
  removed. A release's members are its commitments. `unrecorded_changes` counts
  current differences that the next write will record. Overlapping scopes are
  reported separately and must not be summed.
- `retire` marks the baseline retired with time, commit and optional reason.
  History, the position and the comparison are unchanged; `list` omits retired
  baselines unless `--all`. Names are permanent: a retired name is not reused.
- Writes follow the native conventions: `--dry-run` previews return a
  `revision`, `--expected-revision` refuses a changed project with
  `stale_revision`, and `--request-id` is a project-wide key whose exact retry
  replays the original result (`already_applied`) and whose reuse with other
  inputs is refused (`stale_retry`). Each write is one state publication, so an
  interrupted write either recorded nothing or is replayed by its retry key.
- Python: `Project.command("record_baseline", {"name": ..., "note": ...})`,
  `retire_baseline`, and `Snapshot.baseline_status(name=None,
  include_retired=False, scope=None)`.

## Report semantics

38.04's reports describe one or more scopes between two positions (a baseline or
position, and now by default). For each scope:

| Measure | Meaning |
| --- | --- |
| `added`, `removed` | Identities that joined or left the scope, each with its cause |
| `withdrawn`, `recommitted` | Members whose disposition left `planned` or returned to it in the interval (from `planning_events`) |
| `completed` | Members with completion cycles in the interval; `cycles` counts every cycle, so a task completed, reopened and completed again counts once in `completed` and twice in `cycles` |
| `reopened` | Members reopened in the interval (from `lifecycle`) |
| `committed`, `done` | Scope size and completed members at each end of the interval |

- **Tasks and gates are counted separately** everywhere. Gates are acceptance
  records, not implementation work.
- **Overlapping scopes** are reported independently, and a combined report
  deduplicates identities: a task in label `ui` and in release `v1` counts once
  in the combined totals. Overlapping scope rows must not be summed, and every
  report says so.
- **Time series** of committed and completed scope are per UTC day from the
  observation start. Each point uses the membership, dispositions and completion
  state reconstructed at the end of that day. Days before the observation start
  are absent, not zero.
- **Bounded output**: reports list identities only on request, with the 39.01
  conventions (counts by default, then pages), and stable JSON for clients.
- **Renamed scopes** (47.04) are reported under their name at the end of the
  interval, with `renamed_from` naming them at the start. Their membership is
  compared across the rename, so a rename alone adds and removes nothing. A
  requested name means the scope that holds it at the end. A name that was
  renamed away and is not held at the end means its successor. Daily series use
  each day's name. `baseline show NAME` compares under current names, adds
  `renamed_from` to changed rows, and lists every rename since the baseline
  under `renamed`.

### Report command

```sh
queuetie baseline report --since sprint-12 --label ui --milestone m --release v1 [--identities] [--json]
queuetie baseline report --from-position 0 --until-position 40 --project
queuetie baseline report --since-time 2026-03-01 --project --series --json
```

- The interval starts at `--since BASELINE`, `--from-position N` or
  `--since-time TIME` (the last position recorded at or before it; default: the
  observation start) and ends at `--until`, `--until-position` or
  `--until-time` (default: the latest position). `--history-id` refuses
  positions from another history (`history_mismatch`). A time before the
  observation start is refused (`before_observation`): that history is unknown.
- Scopes: repeatable `--label`, `--sequence`, `--milestone`, `--release` and
  `--project`; without any, every scope that has members at either end.
- Each scope row has `since` and `until` ends (`members`, `committed` (planned
  members) and `done` (completed committed members)) and the interval measures
  `added`, `removed`, `withdrawn`, `recommitted`, `completed` (with `cycles`) and
  `reopened`. Every count is `{tasks, gates}`. From the observation start, a row
  adds `completed_before_observation`. `--identities` lists identities, bounded
  by `--member-limit` (default 50) with `more`, and causes for added and
  removed identities.
- With more than one scope, `combined` deduplicates identities and `notice`
  warns that rows must not be summed.
- `--series` adds end-of-day `committed` and `done` per UTC day from
  `history_begins` (the observation day) to the interval's end, for the named
  scopes (or the project). Earlier days are absent, not zero.
- `unrecorded_changes` counts current differences not yet in the history;
  reports never include them. Without history, the report says so.
- Python: `Snapshot.scope_report(since=None, from_position=None, since_time=None,
  until=None, until_position=None, until_time=None, history_id=None,
  labels=None, sequences=None, milestones=None, releases=None, project=False,
  identities=False, member_limit=50, series=False)`; the JSON `data` is the same.

Completion at a position is replayed from the observation snapshot, completion
cycles, reopen events (including reopenings by disposition changes and moves)
and restores (which return the archived completion state). Disposition is
replayed from planning decisions. A checkbox or disposition changed by hand is
not a recorded event and is not reported.

## Boundaries

- No change to the meaning of existing catalogue, state or journal records; the
  history is additive, behind schema 11.
- No backdating, no reconstruction before observation, and no inference from
  labels, names, versions or display order.
- No charts; clients render the reports.
- Branches and clones each keep their own history. Merging histories from
  diverged branches is out of scope; a mismatched `history_id` is refused.

## Contract examples

IDs are illustrative. Positions follow the order of the steps.

### 1. Each event kind

Starting from an observation start at position 0:

| Step | Recorded scope events | Read from existing records |
| --- | --- | --- |
| `add 01.01 --labels ui` | 1: `project` added `01.01`; 2: `label ui` added `01.01` | — |
| `edit 01.01 --remove-labels ui --add-labels core` | 3: `label ui` removed; 4: `label core` added | — |
| `add --sequence flow --items 01.01` | 5: `sequence flow` added `01.01` | — |
| `add --milestone m --items 01.01 --gate G42.1` | 6: `milestone m` added `01.01` | — |
| `add v1 --release` committing `m` | 7: `release v1` commitment `m` added | Release task scope derived: `{01.01}` |
| `done 01.01`, `reopen 01.01`, `done 01.01` | 8 to 10: `record` of each cycle and of the reopen | `completions` (two cycles), `lifecycle` (reopen) |
| `edit --milestone m --items` (dropping `01.01`) and `edit --sequence flow --items` | 11: `milestone m` removed `01.01`; 12: `sequence flow` removed `01.01` | — |
| `disposition 01.01 --to unplanned` | 13: `record` of the planning decision | `planning_events` (withdrawn) |
| `remove 01.01` | 14 and 15: removed from `project` and `core`; 16: `record` of the removal | `lifecycle` (remove) |
| Hand edit of TASKS.md adding label `ui` to `02.01`, then any write | `label ui` added `02.01`, cause `unattributed` | — |

### 2. A project adopted mid-history

A project with 1,287 live tasks, many already completed in DONE.md, upgrades.
Its next native write records the observation start: a snapshot of every scope
at that moment, then the write's own events from position 1. A report on release
`v1` since observation shows its committed and completed counts at position 0,
"completed before observation" for the members already done, and every change
since. A time series starts on the observation day. Asking what label `ui`
contained a month earlier returns `unknown`.

### 3. Overlapping label and release scopes

`02.01` is labelled `ui` and is a member of milestone `m`, which release `v1`
commits to. Completing `02.01` counts once in the `ui` report's `completed`, once
in the `v1` report's, and once in a combined `ui`+`v1` report. The combined
report does not show 2, and the two scope rows carry a notice that they overlap.

### 4. A baseline compared across scope changes

Baseline `review-1` is recorded at position 40, when milestone `m` holds
`{01.01, 01.02, 01.03}`. Afterwards:

- `01.04` and `01.05` join `m` (two membership events);
- `01.03` is withdrawn to unplanned (a planning event);
- `01.01` is completed, reopened and completed again (two cycles, one reopen);
- `01.02` is completed.

The report on `m` since `review-1` gives `added` `01.04` and `01.05`; `withdrawn`
`01.03`; `completed` `01.01` and `01.02` (2 tasks, 3 cycles); and `reopened`
`01.01`. Scope at the baseline is reconstructed from history as
`{01.01, 01.02, 01.03}`, not taken from today's milestone. Retiring
`review-1` later does not change this report's history; it only removes the name
from active listings.

## Contract review coverage

| 38.01 requirement | Covered by | Builds on |
| --- | --- | --- |
| Recorded event kinds, including those not retained today | "What is recorded today", "Recorded scope events", example 1 | [Completion cycles](JOURNAL.md), [lifecycle](LIFECYCLE.md), [planning decisions](PLANNING-DISPOSITION-STORAGE.md), [sequence transfers](SEQUENCE-TRANSFER-ENGINE.md), [state schemas](FORMAT.md#cooperative-claims-and-state-schema-10) |
| Observation start; nothing reconstructed before it | "Observation start", example 2 | Lazy schema upgrades in [FORMAT.md](FORMAT.md) |
| Named shared baselines versus personal positions; identity and capture | "Review baselines", example 4 | Native previews, request IDs and revisions |
| Report semantics: tasks and gates, overlap, additions, withdrawals, reopening, repeated cycles | "Report semantics", examples 3 and 4 | [Bounded reports (39.01)](DELIVERY-REPORTS.md#blocker-detail-and-report-size) |
| No change to existing file meanings | "Recorded scope events", "Boundaries" | [FORMAT.md](FORMAT.md) |

The executable review
[test_scope_history_contract.py](../tests/test_scope_history_contract.py) checks
the premises this design relies on against the current storage: which changes
leave no record today, and that the records the reports will reuse (completion
cycles, reopen and removal events, planning decisions) carry the timestamps and
ordering the reports need. [test_scope_history.py](../tests/test_scope_history.py)
tests the recording itself (38.02): every authoring path, interrupted
publication, legacy adoption and corruption detection.
