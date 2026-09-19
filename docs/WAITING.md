# Postponement without a scheduling service

## Three explicit waiting modes

```bash
queuetie defer 01.01 --reason "Waiting for the maintainer's response"
queuetie defer 01.01 --indefinite --reason "Waiting for the maintainer's response"
queuetie defer 01.02 --for-commits 5 --reason "Reconsider after integration"
queuetie defer 01.03 --until 2028-03-01 --reason "Review becomes available on this UTC date"
queuetie undefer 01.01
```

Omitting the lifetime flag means **indefinite**, regardless of whether Git exists.
A reason is required and cannot be blank or contain NUL. Choose at most one of
`--indefinite`, `--for-commits N`, and `--until YYYY-MM-DD`. A commit lifetime needs
a positive integer and a real Git HEAD. Neither indefinite nor date waiting needs
Git. No command creates a repository or invents a commit to enable postponement.

Indefinite means until explicitly undeferred. It has no expiration, timer,
synthetic commit count, polling process or hidden dependency. Neither completion
of another task nor sync/inspection ages it. Commit-based expiry uses actual
first-parent commits; a merge counts once. A missing/rewritten anchor resurfaces
that finite wait for reconsideration without silently renewing it.

## Calendar dates mean midnight UTC, not a deadline

`--until 2028-03-01` means **do not select before March 1, 2028 at 00:00 UTC**.
The date is not interpreted in the machine's local timezone, and it is not a
must-finish-by date. The human output always names UTC. This deliberate small
contract needs no timezone configuration, timezone database or daylight-saving
transition policy. Local displays of the same instant can be on another date.

Only an ASCII Gregorian calendar date in exact `YYYY-MM-DD` form is accepted.
Valid years are 0001–9999. Impossible dates, non-padded dates, week dates, basic
numeric dates, timestamps, natural-language dates and locale-dependent forms are
rejected. Leap days must actually exist. A date equal to or earlier than the
captured current UTC day is accepted and explicitly labelled **reconsider now**;
it is not rolled into another year or silently changed to a future wait.

Each project snapshot captures one UTC day. All task status, inventory,
dependency hypotheses, forecast iterations and derived views over that snapshot
use that same day. Staged mutations/previews preserve it. A new command captures a
new day. Running commands or completing tasks does not advance the clock, and a
forecast never assumes that future dates have arrived. The production clock has
no environment override; tests inject the small clock boundary instead of sleeping.

Eligibility is computed when a command runs. Crossing the date does **not** write
state, remove the deferral, complete a task, select work or launch any process.
The original date and rationale remain inspectable. `plan` sees the new
eligibility immediately; a committed TODO can lag a UTC boundary and
`check --generated` then reports it as stale. `sync` refreshes that derived view.
A host-clock rollback can make an uncancelled date wait future again; there is
no irreversible "timer fired" event or invented monotonic clock persisted to disk.
An already-active selection still follows the existing active-work policy.

No waiting mode sends reminders, notifies anyone, schedules an external command,
or implies the work has been completed. Calendars, due dates and recurrence
remain out of scope.

## Eligibility and visibility

A deferred task stays in the pending inventory. `status ID` reports its reason,
mode, and actual prerequisites; prerequisite-blocked status takes precedence over
deferred status, with the wait still present in the detail. `plan --ready`
means prerequisite-ready, not necessarily selectable: its output labels waits.

Reached dates use the existing reconsider-now preference of expired commit
waits; actual prerequisites and active selection still take precedence.
Normal recommendations exclude active deferrals. A short forecast may display
still-deferred alternatives without virtually completing them or unlocking their
dependants. Every outstanding wait in a joint work unit must be satisfied. A
unit with several date waits uses the latest date; mixed date/commit/indefinite
waits are displayed as a conjunction. An expired date does not hide a remaining
commit wait. Clearing one member never cancels another's wait.

Days and commits are incomparable. Deferred alternatives are grouped in this
fixed display order: commit-only, date-only, mixed finite clocks, then any
indefinite wait. Within each group they sort by actual remaining commits, days,
or (for mixed finite units) days then commits, followed by priority and catalogue
order. This is **not** a prediction that a commit wait expires sooner than a
calendar wait. The detailed deferral list puts already-reconsiderable records
first. There is no guessed conversion rate between days and commits.

`plan --id` can return a deferred fallback with an explicit stderr warning.
It is not authorization to select or complete it. `select` enforces deferrals
and prerequisites; `done` verifies actual prerequisites and records the caller's
explicit completion claim, including work actually finished while postponed.
Historical wait records do not themselves count as pending work.

An active selection cannot be deferred, including by addressing another member
of its joint unit. Finish the work or use `select --clear` first. Optional work
requires `--include-optional` to defer; `undefer` may clean up an existing record
even after completion or when its optional group is excluded.

## History and deliberate changes

```bash
queuetie status 01.01 --history
queuetie status 01.01 --history --json
```

Changing the reason, date or mode retains prior records in the renewal chain.
Cancellation removes the scheduling effect but retains that chain in history.
Removal archives the current deferral; restoration recovers the same task without
resurrecting its wait or selection. Reopening preserves an **uncancelled** live
wait and its original date; it does not renew the date or bring back a wait that
was explicitly cancelled. Another deliberate `defer` starts or revises waiting.

The history response keeps `history` (completion/correction chronology) and
`deferral_history` (recorded scheduling order) separate. `retained_deferral` is the
current live record or the removed task's historical record, or null. Imported
records are displayed as recorded; earlier unrecorded timestamps are not invented.
A real cancellation records its own time, not a guessed original deferral time.

Date records have `mode: "date"`, `until: "YYYY-MM-DD"`, `timezone: "UTC"`,
`reason`, `at_commit` and a `history` list. The Git identity is provenance only.
They have no stored `for_commits`. Evaluated views add `evaluated_on` (the captured
UTC date) and `remaining_days` (a nonnegative integer), while the three
inapplicable commit-count fields remain null. They never contain estimated
commits. Indefinite views likewise have null commit counts. Untagged historical
records retain their original commit-based meaning.

State schema remains **6**. Use **queuetie 0.12.0 or newer** after recording a date
wait, including one retained only in history or an archive; older releases reject
this new mode rather than reinterpret it. There is no rewrite of old records.

## Publication, retries, and verification

The current record and its history entry are published together in an atomic
state-file replacement under the writer lock. TODO follows; TASKS and DONE are
unchanged. A failed command may already have published state: inspect
`status ID --history` and run `sync` after resolving any reported conflict.
An exact `defer` retry with the same reason/mode/date/HEAD does not duplicate a
renewal, including after its date has passed. A different Git HEAD records a new
provenance-bearing renewal but never moves the absolute date. Repeated `undefer`
with no current record reports that no deferral exists; sync repairs a stale
TODO after an interrupted successful cancellation.

[Deferral tests](../tests/test_deferrals.py) retain indefinite/commit coverage.
[Date tests](../tests/test_date_deferrals.py) cover strict date validation, UTC
boundaries, leap days, offset/DST instants, a stable snapshot clock, mixed units,
optional/current work, archives, history, simultaneous writers and publication
failures. The [real-command scenario](../tests/date_waiting_scenario.py) is shared
by source CLI, fresh Bash-wrapper and isolated installed-wheel verification.
