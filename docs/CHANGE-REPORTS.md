# Revision probes and change reports (45.01)

Long-running clients such as a terminal or browser view need to know when the
tracker changed, and what changed, without rereading everything on a timer,
watching tracker files or diffing rebuilt snapshots. queuetie provides:

- a **revision probe**: the current opaque revision, computed from the captured
  bytes without parsing the catalogue or building a tracker;
- a **conditional refresh**: the same Snapshot back while it is still current;
- **change reports**: bounded, net changes between two generations, by task and
  field, with the query scopes to refresh and the ledger events that caused them.

Everything here is read-only. Probing and reporting never create a lock,
upgrade a format or repair an interrupted publication.

## Python

```python
from queuetie.api import Project

project = Project("/abs/path/to/project")
snapshot = project.capture()

probe = project.probe()            # QueryResult; data: revision, cursor
if probe.revision != snapshot.revision:
    report = project.changes(snapshot)   # ChangeReport
    for row in report.data["tasks"]:
        ...                        # update the rows and cells that depend on row["fields"]
    snapshot = report.snapshot     # the generation the report ends at

snapshot = project.refresh(snapshot)     # `snapshot` itself if nothing changed
```

- `Project.probe()` returns a QueryResult whose `revision` equals the
  `Snapshot.revision` a capture would return now. Its data adds an opaque
  `cursor`.
- `Project.refresh(snapshot)` probes first and returns `snapshot` itself while
  its revision is current; otherwise it captures. It still refuses a snapshot of
  another root or optional policy.
- `Project.changes(since, *, limit=100)` returns a `ChangeReport`, a QueryResult
  with `snapshot`, `changed`, `precision` and `cursor`:
  - **Since a Snapshot:** the report is precise to task and field, and
    `report.snapshot` is the newly captured generation (or `since` itself when
    unchanged).
  - **Since a cursor:** the report names the changed scopes only, and
    `report.snapshot` is `None`.

An unchanged probe, refresh or report reads and hashes the managed files. Within
one `Project` or `watch` session, it reuses validated state-field digests and
claim data when the newly captured task-state bytes match exactly. It retains
only the latest byte string and those projections, not expanded history. Changed
bytes must be decoded and validated again; file timestamps never establish
sameness. Errors are not cached. Each probe still uses the native reader lock,
checks all configured inputs and observes Git HEAD, UTC date and lease expiry.
It does not parse the catalogue, build a tracker or compute a task report.
Independent CLI `revision` invocations have no shared cache.

On a changed generation, `Project.changes(snapshot)`, `Project.refresh(snapshot)`
and `watch` build the new native tracker from the probe's already captured bytes,
configuration, policy, HEAD and clock. They do not perform a second filesystem
capture and relabel the first observation. If task-state bytes exactly match
the held snapshot, its semantic state is copied for the new tracker instead of
decoded again. The old snapshot remains independent, and all normal catalogue,
state and graph validation still runs. When the probe decodes changed state,
it transfers that value together with its exact source bytes to the new tracker;
the tracker does not decode those bytes a second time. Its normal semantic
validation still runs. The probe's retained claim projection is independent of
the transferred state. Timestamps and sizes never establish equivalence. A writer publishing after
the capture is observed on the following probe, not mixed into this report.
This retains no additional expanded-history cache outside the held snapshots.
The watch retains its already computed previous-generation probe, and computes
one new tracker probe per update for both the change report and the next cursor.
The Python report likewise shares its new probe with its returned cursor. This
avoids serializing the same captured state repeatedly; the report's validated
captures and public fields are unchanged.
Strict JSON decoding checks finite floats during parsing and validates the input
as UTF-8. Only inputs containing possible surrogate escapes need a second walk
of decoded strings. Duplicate decoded keys are still refused, including keys
written with different escapes; valid objects avoid formatting an error for
every key. These decoding savings do not skip state or catalogue validation.

## CLI

```bash
queuetie revision --json                      # data: revision, cursor
queuetie revision --since CURSOR --json       # adds data.changes, scopes only
queuetie watch --json [--interval 1] [--limit 100] [--max-reports N] [--timeout SECONDS]
```

- `revision` is the probe. With `--since`, it also reports which scopes changed
  since the cursor.
- `watch` holds one captured generation in a long-lived process, so it gives
  precise reports, for example over one SSH session:
  - **Output:** one compact JSON envelope per line. It starts with
    `{"event": "start", "revision", "cursor"}`, then prints
    `{"event": "change", "revision", "cursor", "report"}` for each change.
    Start events also advertise optional `read_reports: {version: 1, methods:
    ["status", "inventory", "next_task"], stdin: true}` for [captured CLI reports](CLI-CONTRACT.md#captured-read-reports-0116).
    `stdin` (48.05) means `read --stdin` serves many such reports from one
    process, each naming its capture; pair a report's cursor with
    `revision --since` to see which scopes changed.
    Older servers omit this capability. These individual read reports identify
    their own capture so clients need no separate probes around a set whose
    identities all match the expected watch generation. They are not a shared
    cross-command snapshot or a replacement for gap recovery.
  - **Polling:** unchanged polls only probe.
  - **Errors:** an error, such as an interrupted publication, is printed once as
    an ordinary failure envelope, and watching continues from the last good
    generation. The next report therefore still covers every change since then.
  - **Stopping:** `--max-reports` and `--timeout` end the stream with exit code 0,
    so `watch --max-reports 1 --timeout 30` waits up to 30 seconds for the next
    change (a long poll).
  - **Consumer lifetime (01.15):** a watch stops with exit code 0, writing
    nothing more, once its output's reader has gone away: a closed pipe, a
    cancelled or disconnected SSH client, or a closed terminal. It checks every
    0.2 seconds, whatever `--interval` is and even while a probe of a large
    tracker is running, so no further tracker change is needed to notice the
    loss (a watch only reads, so stopping mid-probe is safe). SIGINT still ends it with exit code
    130 and the `interrupted` error envelope, and SIGTERM and SIGHUP still end
    it as usual. No heartbeat lines are added. Output to a regular file or a
    device such as `/dev/null` has no reader to lose, so the watch runs until
    its options or a signal end it.
  - **Platform limits:** the check needs `poll()` and an output that reports a
    hang-up (pipes, sockets and terminals on macOS and Linux). Elsewhere, such
    as on Windows, a watch still notices a lost consumer only when it next
    writes a change; bound it with `--timeout` or `--max-reports`.

A `watch` report is identical to `Project.changes(snapshot)` between the same
two generations.

## The report

| Field | Meaning |
| --- | --- |
| `from_revision`, `to_revision`, `changed` | The two generations compared. |
| `precision` | `unchanged`, `precise`, `coalesced`, `scoped` or `reset`; see below. |
| `recapture` | True when some change is not itemized, so the listed `queries` must be recaptured rather than patched. |
| `scopes` | The inputs that changed; see the table below. |
| `queries` | Snapshot query names whose results may differ. |
| `tasks`, `task_count` | Changed items, live or archived, at most `limit` rows. |
| `containers`, `container_count` | Changed sequences, milestones and releases, at most `limit` rows. |
| `events`, `event_count` | Ledger records appended between the generations, at most `limit` rows. |
| `unknown` | `{scope, reason}` for each change the report cannot itemize. |
| `limit` | The requested bound. |

Python reports and `revision --since` reports also carry the current `cursor`
(in `data`; a `watch` line carries it beside the report).

**Task rows.** Each row has:

- `task`, and `change`: `added`, `removed` or `modified`.
- `fields`: the changed keys of the item's status row, the same row that
  `status ID` and `inventory` return. Derived fields are included, so completing
  `01.01` also reports `01.02`'s `status` going from `blocked` to `ready`.
  Rows also use three report-only fields:
  - `history`: the item's ledger records changed (notes, completions, lifecycle,
    deferral, planning, claim, selection or scope-history events);
  - `journal`: its section of the completion journal changed, including frozen
    acceptance;
  - `source`: only the catalogue bytes of its block changed.
- `values`: `{field: {old, new}}`, except fields listed in `omitted_values`
  because either value encodes to more than 4096 bytes. `journal` and `source`
  have no values.
- `source` (when the catalogue block changed): `{old: [start, end], new: [start, end]}`,
  as code-point offsets of the block in each generation's catalogue, `null` on
  the side where the block does not exist.

`head` and `catalogue` are the same in every row, so changes to them are
reported as scopes, not per row.

**Container rows** have `kind`, `name`, `change` (`added`, `removed`,
`modified`, `renamed` or `reordered`), `fields` (other than offsets) and `source`
ranges. A declaration whose position among its kind changed (47.06) has
`position: {old, new}`. These indices count only declarations present in both
generations, so adding or removing one does not move its neighbours. The row's
change is `reordered` when nothing else changed; otherwise `position` joins its
`fields`. A
native rename recorded between the two generations (47.04) is one `renamed`
row under the new name, with `renamed_from`, not a removed row and an added
row. Its `fields` list what else changed, never the name itself.

**Events** have `ledger`, `operation`, `operation_id`, `tasks` and
`recorded_at` (plus `cycle` for completions), in ledger order. They are the only
causes reported:

- A definition edit records no ledger event, whether `edit` or a text editor
  made it, so such a change appears in `tasks` with no event: it is
  unattributed, not guessed.
- Reports describe the net difference between two generations. Intermediate
  generations, and changes made and then undone between them, are not
  reported. For example, a selection cleared by a later completion does not
  appear as `active`.

**Precision.**

| Value | Meaning | What to do |
| --- | --- | --- |
| `unchanged` | Same revision. | Nothing. |
| `precise` | Every change is itemized. | Update the listed rows and fields; recompute other open views among `queries`. |
| `coalesced` | More rows than `limit`; `unknown` says how many were left out. | Recapture the listed `queries`. |
| `scoped` | Scopes are known, rows are not (a cursor report, or a state field without a change model). | Recapture the listed `queries`. |
| `reset` | Root, optional policy, `queuetie.toml` or the optional-group policy file changed. | Recapture everything. |

**Scopes.**

| Scope | Input | Queries |
| --- | --- | --- |
| `catalogue` | The task catalogue. | All |
| `journal` | The completion journal. | All |
| `generated_views` | TODO and other generated views. | `check` |
| `notes` | Progress notes. | `check`, `status` |
| `selection`, `deferrals`, `completions`, `claims`, `scheduling`, `lifecycle`, `planning`, `archive`, `sequences`, `scope_history`, `baselines` | The task-state fields of that kind. | All |
| `format` | The task-state schema version (an upgrade on a native write); content changes are reported by their own scopes. | All |
| `head` | The Git HEAD. | All |
| `day` | The UTC date (deferrals until a date). | All |
| `claims` | Also: a lease passing its expiry. | All |
| `state` | A task-state field without a change model. | All, and `precision` is `scoped` |
| `root`, `include_optional`, `config`, `policy` | Project identity and configuration. | All, and `precision` is `reset` |

## Revision, time and errors

The revision is the existing opaque Snapshot revision. It covers every managed
file, the Git HEAD, the UTC date and whether each lease has expired, so a commit,
a new day or an expired lease changes it even when no file did. It still does
not change with the passing seconds of a live lease.

The cursor is opaque too:

- it carries short digests of the separately invalidated inputs, never task
  content;
- it is valid for any later probe of the same project;
- a malformed cursor is refused (`invalid_arguments`, reason `invalid_cursor`).

An interrupted publication is an error, as it is for capture: the probe,
refresh, `changes`, `revision` and the start of `watch` report
`recovery_pending` until `sync` or the exact retry completes it. They never
report a half-published generation as a change.
