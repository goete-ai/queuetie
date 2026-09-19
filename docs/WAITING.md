# Postponement without a scheduling service

## Two explicit meanings

```bash
queuetie defer 01.01 --reason "Waiting for the maintainer's response"
queuetie defer 01.01 --indefinite --reason "Waiting for the maintainer's response"
queuetie defer 01.02 --for-commits 5 --reason "Reconsider after integration"
queuetie undefer 01.01
```

The first two express the same indefinite wait; the omitted flag is the default,
regardless of whether Git exists. A reason is required and cannot be blank or
contain NUL. `--for-commits N` requires a positive integer and a real Git HEAD.
It cannot be combined with `--indefinite`. No command initializes Git or invents
a commit to make postponement available.

Indefinite means until explicitly undeferred. It has no due date, timer, synthetic
commit count, polling process, reminder, or hidden dependency. Neither completion
of another task nor sync/inspection ages it. Commit-based expiry is unchanged:
only real first-parent commits count; a merge counts once. A missing/rewritten
anchor resurfaces that finite wait for reconsideration, without silently renewing
it. No waiting mode implies that task work has been completed.

## Eligibility and visibility

A deferred task stays in the pending inventory. `status ID` reports its reason,
mode, and actual prerequisites; prerequisite-blocked status takes precedence over
deferred status, with the deferral still present in the detail. `plan --ready`
means prerequisite-ready, not necessarily selectable: its output labels waits.

Normal recommendations exclude active deferrals. A short forecast may display
still-deferred alternatives for review without virtually completing them or
unlocking their dependants. Finite waits are sorted by remaining commits before
indefinite alternatives, then by priority and catalogue order. A joint unit with
an indefinite member remains indefinite even when another member's finite wait
expires. Clearing one member's wait never cancels another's.

`plan --id` can still return a deferred fallback with an explicit stderr warning.
It is not an authorization to select or complete it. `select` enforces deferrals
and prerequisites; `done` verifies actual prerequisites and records the caller's
explicit completion claim, even when work actually finished while postponed.
Historical records of that wait remain available and do not count as pending work.

A valid active selection cannot be deferred, including by addressing a different
member of its joint unit. Finish the work or use `select --clear` first. Optional
work requires explicit `--include-optional` to defer; `undefer` may clean up an
existing record even after completion or when its optional group is excluded.

## History and deliberate changes

```bash
queuetie status 01.01 --history
queuetie status 01.01 --history --json
```

Changing reason or mode retains prior records in the current renewal chain.
Cancelling removes eligibility effects but retains that chain in scheduling
history. Removing a task archives its current deferral; restoration recovers the
same identity without resurrecting its wait or selection. Another deliberate
`defer` starts the next wait while earlier cancellation/removal records remain.

The history response keeps `history` (completion/correction chronology) and
`deferral_history` (recorded scheduling order) separate. `retained_deferral` is the
current live record or the removed task's historical record, or null. Imported
records are displayed as recorded; unrecorded earlier timestamps are not invented.
A real cancellation records its own time, not a guessed original deferral time.

New stored records use an explicit mode. An indefinite stored record has no
`for_commits` field. Evaluated JSON views use null, never zero or infinity, for
its three inapplicable commit-count fields. Historical untagged records still
mean commit-based waiting. The first new deferral write uses state schema 6;
use queuetie 0.9.0 or newer with that project afterward.

## Publication, retries, and tests

The current record and its new history entry are published in the same atomic
state-file replacement under the existing writer lock. TODO follows; no TASKS or
DONE bytes are changed. A failed command may already have published its state:
inspect `status ID --history` and run `sync` after resolving any reported conflict.
An exact `defer` retry with the same reason/mode/HEAD does not duplicate a renewal.
A repeated `undefer` with no current record reports that no deferral exists; sync
repairs a stale TODO after an interrupted successful cancellation.

Focused tests cover both modes, default and explicit selection, absent Git,
unborn repositories, merges, rewritten anchors, renewal/cancellation history,
active/optional/joint units, sequence forecasts, custom paths, invalid records,
concurrent writers, and faults before and after each changed publication stage.
`tests/waiting_scenario.py` is reused by the source integration and isolated wheel
installation tests. Dates, recurrence, notifications, and daemons are out of scope.
