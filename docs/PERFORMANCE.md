# Mutation cost at scale (46.03, 46.05)

This records what small native mutations cost on a large tracker, what 46.03
and 46.05 removed, and the budget a test now enforces.

## Measurements (46.03)

The benchmark is a copy of Plymux's tracker at 69f586c: 1,435 tasks, 105
milestones, 13 releases, 2 MB of task state and 1.8 MB of journal, with a
configured roadmap view. Each mutation runs in-process through the Python API
and is timed in CPU seconds. The before and after runs used the same host load
(average 5–7), and a capture took 2.1 s in both.

| Mutation | Before | After | After, in captures |
| --- | --- | --- | --- |
| note | 12.8 | 6.1 | 2.9 |
| edit (priority) | 11.8 | 8.5 | 4.1 |
| planned add (into a milestone) | 23.5 | 8.8 | 4.2 |
| done | 25.0 | 16.3 | 7.8 |
| off-plan add | 33.0 | 18.4 | 8.8 |
| bulk edit (preview and apply) | 53.8 | 33.2 | 15.9 |

Profiled seconds by phase after 46.03 (phases overlap: report building
contains graph analysis; profiling roughly doubles times):

| Phase | note | edit | add | done | off-plan add | bulk apply |
| --- | --- | --- | --- | --- | --- | --- |
| total | 15.6 | 17.5 | 20.6 | 38.9 | 46.0 | 73.4 |
| report building (bulk prepare) | – | – | – | – | – | 32.3 |
| graph analysis | – | – | – | – | – | 13.4 |
| state encoding | 3.5 | – | 3.6 | 10.6 | 10.3 | 10.4 |
| state validation | 1.8 | 1.7 | 1.8 | 4.1 | 11.0 | 9.1 |
| scope history | 1.8 | 2.8 | 6.4 | 7.1 | 7.0 | 6.6 |
| view rendering | 3.5 | 4.5 | 3.8 | 4.2 | 4.1 | 8.7 |
| completed-scope checks | – | 4.9 | 4.5 | 5.1 | – | – |
| state decoding | 1.6 | 1.5 | 0.8 | 4.1 | 3.4 | 5.2 |
| catalogue parsing | 0.6 | 0.9 | 0.9 | 1.2 | 2.0 | 2.8 |
| forecast planning | – | 0.1 | 0.1 | 0.3 | 0.3 | 0.5 |
| journal validation | 0.4 | 0.1 | 0.2 | 0.6 | 0.7 | 1.0 |
| file writes | – | – | – | – | – | – |

A dash is under 0.05 s: an edit changes no task state, and file writes are
always small. The bulk column includes its preview. The scripts are in
`build/46.03/`: `bench.py`, `phases.py` and `calibrate.py`.

## What 46.03 removed

Each item is work that ran again on unchanged inputs. Revision checks,
validation and recovery are unchanged.

- **Completed-scope checks** compared every acceptance gate's scope even when
  nothing a scope reads could have changed. They now skip when the catalogue,
  configuration, optional policy, completion records and archives are
  unchanged: a note, selection or deferral. When gates do change, only their
  identities are computed, not two fingerprints of each scope, because the
  check needs only which gates changed.
- **Sequence-transfer history validation** ran in full for every tracker
  built in a process. Events byte-identical to an already validated event,
  validated against a subset of today's identities, are no longer validated
  again (the existing rule for derived trackers, now kept per process).
- **Evidence-first publication** published its intent receipt, then rebuilt
  the generation it had just validated. Done, off-plan creation and bulk apply
  now reuse that generation in the immediate recovery when the receipt, inputs
  and digests are exactly what it was built from. An interrupted publication
  still rebuilds from the receipt.
- **Off-plan creation** re-prepared a candidate that `add` had just prepared
  from the same generation under the same lock.
- **Bulk apply** prepared the proposal again under the writer lock after
  verifying that the generation was byte-identical to the one it had just
  prepared from.
- **`Project.command`** built and validated a whole tracker before every
  command. Without a reviewed revision or a dry run, it now captures only the
  bytes it needs to report the outcome; the command validates its own
  generation as before.

46.01 had already made previews compact, stopped apply rebuilding its
explanation, and cached release coverage and scope fingerprints.

## One encoding per publication (46.05)

A publication now encodes its final task state once. Callers hand `_publish`
the state as an object (`state_storage.ProposedState`) instead of text. Scope
history records its events into that object, and the publication then encodes
it, keeping the caller's encoding rules: unchanged bytes are kept, and sync
writes the compact layout. Before, scope history decoded the caller's
freshly encoded text and, when it recorded an event, encoded the whole state
again. Intent receipts are passed the same way, so scope history no longer
decodes a receipt to learn that it is pending.

Immediate recovery reuses what the command already holds:

- **Done:** recovery uses the receipt state just published instead of
  decoding identical bytes. The check for a pending receipt at the start
  hands its decoded state to the command's load.
- **Bulk and native transfers:** recovery likewise uses the receipt state just
  published.
- **Off-plan creation:** recovery reuses the receipt generation validated
  before publishing it, while the bytes, catalogue and optional policy are
  unchanged. When the prepared generation matches the receipt, it no longer
  builds and validates the input generation it would rebuild from.
- **Bulk reports:** the bulk result reuses the views its publication has just
  rendered from the same tracker and generation, instead of rendering them
  again to report stale views. A retry or recovery from another process still
  renders.

Published bytes are unchanged. `build/46.05/identical.py` runs each
publication through the code before 46.05 on the same inputs and compares
its outputs. It covers note, edit, add, select, defer, undefer, claim,
release, done, reopen, off-plan and rejected add, sync, disposition, removal
and bulk edit. All 24 publications were identical, on the budget fixture and
on the Plymux copy with its roadmap view.

Whole-state work per mutation on the Plymux copy, before and after 46.05:

| Mutation | Encodings | Decodings | View renderings |
| --- | --- | --- | --- |
| note | 1 → 1 | 2 → 1 | 1 → 1 |
| edit | 0 → 0 | 2 → 2 | 1 → 1 |
| planned add | 1 → 1 | 1 → 1 | 1 → 1 |
| done | 3 → 2 | 5 → 1 | 1 → 1 |
| off-plan add | 3 → 2 | 4 → 1 | 1 → 1 |
| bulk edit (preview and apply) | 3 → 2 | 7 → 4 | 3 → 2 |

The remaining encodings are the intent receipt and the final state, which
evidence-first publication writes as two generations. Planned add encoded
once before as well; its scope history no longer decodes the proposed state.

Profiled seconds by phase, before and after 46.05, in one session
(`build/46.05/phases.py`; profiling roughly doubles times, and host load
varies):

| Phase | note | edit | add | done | off-plan add | bulk |
| --- | --- | --- | --- | --- | --- | --- |
| total | 18.2 → 18.3 | 25.7 → 27.4 | 29.8 → 27.6 | 66.4 → 52.1 | 79.6 → 57.9 | 107.1 → 88.0 |
| state encoding | 3.7 → 4.2 | – | 5.4 → 4.9 | 18.3 → 11.4 | 17.7 → 11.6 | 14.4 → 7.8 |
| state decoding | 1.6 → 1.0 | 2.3 → 2.6 | 1.1 → 1.1 | 6.5 → 1.0 | 5.6 → 1.2 | 7.6 → 4.8 |
| scope history | 2.1 → 1.4 | 4.0 → 2.7 | 9.4 → 2.4 | 12.6 → 3.2 | 11.7 → 2.7 | 9.0 → 2.0 |
| state validation | 1.9 → 2.4 | 2.9 → 3.1 | 2.6 → 2.9 | 6.8 → 6.1 | 18.9 → 12.5 | 14.3 → 12.9 |
| view rendering | 5.1 → 4.2 | 6.2 → 7.9 | 6.0 → 5.3 | 8.0 → 8.4 | 6.9 → 6.5 | 13.2 → 11.5 |

In CPU seconds without profiling (`build/46.03/bench.py`, both runs under a
host load of about 15, capture 2.75 s): done 21.7 → 19.2, off-plan add
24.2 → 19.2, bulk edit 44.1 → 37.7, note 8.2 → 7.7, edit 11.1 → 10.7 and
planned add 11.6 → 11.4.

## Budget

`tests/test_mutation_budgets.py` (integration scope) builds a Plymux-shaped
fixture through native operations (`tests/mutation_scale_fixture.py`: about
530 tasks, 40 milestones with gates, 8 releases, typed references, completions
and notes). It requires each mutation's CPU time, the best of five samples, to
stay within a multiple of a capture of the same generation. The best sample
replaced the median of three in 07.01, because contention on a loaded host only
adds cost. The table's measurements are medians in captures, with the 46.03
and 46.05 columns remeasured in one session:

| Mutation | Budget | Before 46.03 | After 46.03 | After 46.05 |
| --- | --- | --- | --- | --- |
| note | 3.5 | 5.4 | 2.5 | 2.5 |
| edit | 8 | 5.7 | 3.2 | 3.2 |
| planned add | 8 | 9.6 | 3.6 | 3.5 |
| done | 11 | 11.7 | 6.0 | 5.6 |
| off-plan add | 11 | 12.8 | 8.6 | 6.0 |

The ratio holds on faster and slower machines, but a median still varies by
up to about 1.5 captures under heavy host load (edit measured 3.0 to 5.0).
The table's medians are CPython 3.14. Relative costs differ by interpreter: on
CPython 3.11, the supported minimum, the same fixture measured note 2.5, edit
3.5, planned add 4.0, done 6.4 and off-plan add 8.2 captures. In the loaded
07.01 platform row (four module workers, host load average above 100), edit
reached 5.8 and off-plan add 9.5. The 46.05 budgets of 5.5 for edit and 7.5 for
off-plan add, calibrated on 3.14 alone, failed there. They are now 7 and 11, so
every budget holds on each supported runtime under that load.

01.12 then made a capture about 19% cheaper (on 3.11, about 115 to 95 ms)
without changing the mutations' CPU, so every ratio rose. The 2026-10-30 macOS
platform row measured planned add 6.1 and done 9.6, over their budgets of 6 and
9. A diagnosis at load average 20–60 on CPython 3.11 measured, as best of five,
the current core at edit 6.4, planned add 6.5 and done 9.1. The pre-01.12 core
measured 5.6, 5.5 and 8.3, with the same mutation CPU time. Edit, planned add
and done budgets are now 8, 8 and 11. Planned add and done stay below their
cost before 46.03.

Note, planned add, done and off-plan add budgets still fail with the code
before 46.03. Off-plan add no longer separates the code before 46.05, which
measured 8.1 to 9.4 on 3.14, and edit's budget only bounds gross regressions.
The fixture has no generated views, and its state is smaller than Plymux's. As
a result, the 46.05 savings for done and planned add there are within
run-to-run variation, and their budgets keep headroom for that variation.

## Unchanged revision probes (01.12)

A terminal client polling once a second spent most of its idle CPU in native
unchanged probes: the TUI's 07.09 study measured 12.4–15.7% client CPU on
macOS and 13.9–32.8% on Linux, against its 5% budget. 01.12 reuses validated
state within a `Project` or `watch` session while the captured task-state bytes
are identical, builds a changed generation from the probe's own capture, shares
each computed probe between a report and its cursor, and decodes strict JSON
with one pass where possible. Every probe still takes the reader lock, reads
and hashes every managed file, and observes Git HEAD, the UTC date and lease
expiry. [Change reports](CHANGE-REPORTS.md) describes the contract.

Measured on the TUI's seed-715 fixture (1,502 rows, 3,077 dependency edges),
three paired samples per platform on fresh fixture copies, before (42fa8ed)
and after, CPU per call or steady idle CPU at one-second polling:

| Measure | macOS 26.6.2, CPython 3.14.5, before → after | Linux 6.8 aarch64 VM, CPython 3.12.3, before → after |
| --- | --- | --- |
| unchanged `Project.probe()` | 113–137 ms → 11–13 ms | 87–120 ms → 5.7–6.7 ms |
| unchanged `Project.changes(snapshot)` | 109–125 ms → 11–12 ms | 88–112 ms → 5.7–7.0 ms |
| fresh `queuetie revision` process | 364–405 ms → 222–254 ms | 262–351 ms → 248–275 ms |
| idle `queuetie watch --interval 1` | 9.2–11.9% → 1.7–1.9% | 7.7–10.0% → 0.7–1.0% |
| actual TUI idle client CPU, poll mode | 12.4–15.7% → 3.0–3.5% | 13.9–32.8% → 3.6–3.7% |

The core rows isolate queuetie in one process; the TUI rows are the whole
client, measured by its own study with idle, churn and writer phases and
writer freshness under 2 s. A fresh `revision` process shares no cache, so it
gains only from faster decoding; process startup dominates it. No run wrote a
file during unchanged probes. System-call and read-byte counts are not
measured: the platforms' process counters do not report them reliably.

## Snapshot planning-inspection retention (01.17)

A snapshot's private planning-inspection index copied every retained planning
event, so a long-lived snapshot kept two copies of its planning history. The
index now shares the snapshot's own events. Public decisions and history, and
standalone `planning_index` results, still return detached copies. Inventory
rows stop recursively copying the per-task detail row a second time. Cache
reuse remains tied to state and list identity, append count and the final
event.

Measured on the TUI's seed-715 fixture (1,502 rows) in the Linux 6.8 aarch64
VM with CPython 3.12.3. The before tree is the current source with the 01.17
files reverted. After inventory, status and next-task reads, measured as
objects reachable through `gc.get_referents`:

| Retained by one snapshot | Before | After |
| --- | --- | --- |
| planning-inspection cache, total | 99,871 objects / 10,420,383 bytes | 85,071 / 8,587,551 |
| the same, beyond the shared state | 15,991 / 1,954,012 | 1,191 / 121,180 |
| whole tracker beyond the state | 59,984 / 9.83 MB | 45,184 / 8.00 MB |

That removes 14,800 redundant objects and 1.83 MB. Shallow sizes overlap and
are not RSS. Full-process exit of the real TUI module, in three alternating
pairs, measured 92.6, 72.8 and 92.4 ms before and 88.6, 70.5 and 58.0 ms
after. All are under the TUI's 200 ms budget on a quiet VM, but the sample is
too small to establish a speedup. Earlier loaded-host exit failures (224–486 ms)
remain recorded under the TUI's 07.16.

## Many edits from the CLI (48.02)

`queuetie apply` publishes a bulk request in one CLI process. The script that
reported the problem appended one paragraph to 210 task descriptions with 210
separate `edit` calls. The same change was measured three ways, in real CLI
processes, on a [synthetic fixture](../tests/mutation_scale_fixture.py) of 999
tasks, 55 milestones and 9 releases. The fixture is built in one bulk request,
whose 1,000-operation limit keeps it below Plymux's 1,435 tasks. The run used
CPython 3.14.5 on macOS 26.6.2 arm64 (`build/48.02/bench.py`):

| Route | Wall s | CPU s |
| --- | --- | --- |
| 210 separate `edit` calls (mean of 10, times 210) | 318.8 | 307.0 |
| `queuetie revision` plus one `apply` of 210 edits | 3.1 | 3.1 |
| `apply --dry-run` plus one `apply` of 210 edits | 6.1 | 5.8 |

One separate edit took 1.39–1.75 s. A whole-generation token from
`queuetie revision` costs 0.2 s, so applying with it instead of a preview
token halves the bulk route. The fixture is smaller and simpler than Plymux's
tracker, so absolute times on Plymux are higher, but each separate edit
repeats the same full cycle that one `apply` performs once.

## Repeated reads from one process (48.05)

A script that reads a task before editing it paid for a whole capture on every
CLI call. `read --stdin` keeps one capture and probes the revision before each
request. The test tracker had 1,441 tasks, 55 milestones and 9 releases: the
[synthetic fixture](../tests/mutation_scale_fixture.py) plus 442 tasks from a
second bulk request, to pass its 1,000-operation limit. The run used real CLI
processes on CPython 3.14.5, macOS 26.6.2 arm64 (`build/48.05/bench.py`):

| Read | Wall s |
| --- | --- |
| Fresh `read --method status` process (median of 5) | 1.33 |
| `read --stdin`: first request, which captures | 1.22 |
| `read --stdin`: unchanged request (median of 50) | 0.095 |
| `read --stdin`: unchanged request, 95th percentile | 0.19 |
| `read --stdin`: first request after a concurrent write (new capture) | 0.67 |

Unchanged reads are about 14 times faster than fresh processes, and a change
costs one new capture.

## What remains

- **Evidence-first publication** encodes the whole state twice: once for the
  intent receipt and once for the final state. Making either incremental
  needs a storage format that can append to the state rather than rewrite it.
- **View rendering** runs once per publication, plus once in a bulk preview.
  It is a full render of the roadmap.
- **Edit** decodes the published state once more to check that the view
  snapshot matches it, because an edit writes no state of its own.
- **Bulk reports** (graph analysis and report building) dominate bulk apply.
