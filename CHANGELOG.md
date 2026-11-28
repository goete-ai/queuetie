# Changelog

## Task 44.15 — Restore archived references through container renames

* Restoring an archived task whose definition names a release, milestone or
  sequence renamed natively after the removal now restores the reference under
  the container's current name. Previously the restore was refused with
  `unknown_identity`. `restore --dry-run` and the result list the mapping
  under `reference_mapping`.
* If the old name now belongs to a different container (for example after a
  swap), the restore is refused with `reused_reference` instead of silently
  rebinding. Archives and ledgers keep the names of their time.

## Task 47.07 — Insert a release into a release chain

* `queuetie reorder X --release --after A --chain` (or `--before B`) inserts a
  release into a chain in one publication. In one final graph it:
  - closes the gap the release leaves;
  - links the release to its new predecessor;
  - makes the next release wait for it;
  - moves its declaration.

  A gate ID names its release, so `--after G15.1` works.
* Links are start barriers (on the release or a committed milestone) or member
  and gate edges naming the previous release's acceptance or gate ID. Each
  keeps its form and spelling, and a release without links gains a start
  barrier. Branching chains are refused with `ambiguous_chain` and their links.
* The preview lists every removed and added edge and the equivalent
  `prerequisites --request-file` body. `reorder_containers(chain=True)` and
  bulk `reorder` operations with `chain` do the same. The docs show how to
  convert per-member links to start barriers with one request file.
* Editing a release's start barrier with `prerequisites` no longer drops its
  declared version (47.08).

## Task 47.06 — Reorder sequence, milestone and release declarations

* `queuetie reorder NAME --sequence|--milestone|--release --before|--after
  OTHER` (or `--first`, `--last`, or `--order N1,N2,...` for the whole kind)
  moves declarations within their kind as one previewed, revision-checked
  publication. Python callers use `reorder_containers`, and bulk requests take
  leading `reorder` operations.
* Blocks move among the positions their kind already holds and keep their
  bytes. Other kinds, group headings and tasks stay where they are.
* The preview shows the effect:
  - sequences: strict `next` and the first changed positions of the strict
    order;
  - releases: forecast ranks and, under `[planning] order = "release"`, the
    forecast head;
  - milestones: marked presentation-only.

  `compare` reports sequence and release order changes. Change reports mark
  moved declarations as `reordered` with their old and new position.

## Task 47.09 — Accept renames in bulk proposals

* A bulk request can start with `{"kind": "rename", "renames": [...]}`, so
  `queuetie apply` and `Project.apply` rename releases, milestones and
  sequences together with edits that use the new names, in one publication
  with one `renamed` scope-history event. Swaps work, and an exact retry is
  `already_applied`. The preview lists the renames and rewritten references.
* Refusals match `queuetie rename`. A rename must be the request's first and
  only rename, cannot share a request with a `delivery` operation, and a
  rename that a roadmap filter names is left to `queuetie rename`.
* Scope history now records a rename correctly when an interrupted publication
  had already written the renamed catalogue: recovery applies the rename to the
  recorded history.

## Task 47.05 — Rename sequences and milestones natively

* `queuetie rename` takes repeatable `--milestone OLD=NEW` and `--sequence
  OLD=NEW` beside `--release`. Kinds can be mixed, so a release, its milestone
  and its sequence are renamed in one publication. Milestones and sequences can
  be swapped. `rename_containers` accepts the same kinds.
* Release commitments naming a renamed milestone and typed `milestone:` and
  `sequence:` references, including start barriers, are rewritten.
  `views.roadmap_filters.milestones` is rewritten in place. A renamed
  sequence's epoch advances past its old name's, and the old name's epoch is
  kept.
* The `renamed` scope-history event carries milestone and sequence pairs.
  Release commitments follow a renamed milestone, so baselines and reports show
  no removal or addition.
* A milestone or sequence whose closing gate is complete is refused until
  reopened, as is a rename that changes another accepted scope, such as a
  sequence an accepted closure records. Accepted milestone names are not
  recycled.

## Task 47.08 — Give releases a version field instead of version text

* A release can declare its version as data: `"version"` in its metadata, set
  with `add`/`edit NAME --release --release-version VERSION` (`""` clears it),
  `change_release(version=...)` or a bulk `release` operation. The value is
  nonblank, single-line printable text, kept exactly as written.
* The version is shown in:
  - `status --release` and the delivery and roadmap reports;
  - the generated delivery table, roadmap pages and the split index;
  - each member task's `status ID` (`release_versions`).

  `compare` reports a version change.
* A declared version joins the release acceptance contract, so an accepted
  release's version changes only after its gate is reopened. Releases without
  a version, their output and their acceptance snapshots are unchanged.
  queuetie versions before 47.08 refuse a release that declares a version.
* The roadmap no longer fails to render a release whose task commitment no
  milestone owns; it names the task as uncovered.
* Migration: keep release names stable, rename version-named releases with
  `queuetie rename`, and stop putting versions in titles. See
  docs/DELIVERY-REPORTS.md.

## Task 47.04 — Rename releases natively, including swaps

* `queuetie rename --release OLD=NEW` (repeatable) renames releases as one
  previewed, revision-checked publication. Pairs apply simultaneously, so
  `--release v1=v2 --release v2=v1` swaps two names without temporary names.
  The Python API offers the same through `Project.command('rename_containers',
  {"renames": [...]})`.
* Typed `release:` references in task and gate prerequisites, dormant ones
  included, are rewritten in the same publication. So are container start
  barriers, `views.roadmap_filters.releases` in `queuetie.toml` (rewritten in
  place) and split roadmap pages. Titles, descriptions, DONE.md, ledgers and
  archived definitions keep the names of their time.
* Scope history records one `renamed` event (state schema 13) instead of an
  `unattributed` removal and addition. Baseline comparisons, scope reports and
  change reports follow the release and show `renamed_from`.
* A release whose gate is complete, or a rename that would change another
  accepted contract, is refused with `completed_claims` and `reopen_required`
  until reopened. A name recorded in an acceptance snapshot is never given to
  another release (`recycled_identity`).
* Previews no longer fail when a publication removes a generated page.
* Follow-ups: 47.09 (renames in bulk proposals) and 44.15 (restore archived
  references through renames).

## Task 44.14 — Run the source-mode model CLI integration without the build backend

* `test_model_cli_workflow_integration` failed in the integration scope on
  interpreters without setuptools, such as Homebrew's Python. Its source and
  wrapper runs reported `setup_error` from the shared platform preflight even
  though neither builds a package. `verify_model_cli` now requires the
  setuptools/wheel backend only when its selected modes include the wheel
  mode. Source and wrapper runs record `build_dependencies_required: false`.
  Real platform rows and wheel or default model CLI runs still require
  `requirements-dev.txt`.

## Task 44.13 — Accept Homebrew's interpreter in the integration startup probe

* The model integration gate's startup probe failed under Homebrew's Python
  even when the interpreter was clean. Homebrew's `sitecustomize` rewrites
  `sys.executable` to its opt path. The probe's own hook shadows it, so the
  child reported the Cellar path of the same binary, and the probe compared the
  two paths as strings. The probe now compares interpreters as files
  (`os.path.samefile`) and reports `executable_match` (`exact` or
  `same_file`). The hook and probe checks are unchanged, so a shadowed hook
  still stops the gate.

## Task 44.12 — Discover providers under Homebrew's Python

* Under Homebrew's Python, every provider failed with
  `provider_discovery_failed`, including the bundled ones. That broke `model
  describe`, model validation and model authoring. Homebrew keeps
  `site-packages` dist-info files as symlinks into its keg, and installed
  discovery refused all metadata symlinks, so the scan never completed.
  Discovery now follows a metadata symlink only when it resolves to a regular
  file inside the active interpreter's own prefixes or site directories, and
  still refuses links that leave the installation, dangling links and special
  files.
* Followed links appear as `link` on metadata receipts and as `installed_links`
  in discovery reports. Ordinary files report as before. An incomplete scan
  still blocks every provider.

## Task 48.05 — Serve repeated reads from one capture over stdin

* `queuetie read --json --stdin` answers one JSON request per input line (`method`,
  `args`, `options` and an optional echoed `id`) with one response line in the
  `read` envelope. It reuses one capture while the project revision is
  unchanged and captures again after a change. Every response names its
  capture.
* A malformed, over-long or refused line gets an error line and the loop
  continues. End of input exits 0. Nothing is written and no lock is held
  between requests.
* On a 1,441-task tracker an unchanged read took 0.095 s against 1.33 s for a
  fresh `read` process. `watch` start events advertise the loop as
  `read_reports.stdin: true`.

## Task 48.04 — Admit an unplanned group as a release in one proposal

* Bulk requests gain a `release` operation (`add`/`edit`) with the release
  editor's fields. Together with promotion (48.03), one request (`Project.apply`
  or `queuetie apply`) admits retained work as a new release. It creates the
  milestone and release gates, adds the sequence, promotes the members into it
  in order under a new milestone, sets their parents and declares the release,
  with every required action previewed at once. That replaces about 15 calls
  and the ownership switching they needed. The result has the same meaning as
  the separate native commands.
* Milestones are declared through the existing `delivery` operation, so there
  is no separate `milestone` kind. A `delivery` may now fill a sequence the
  same request adds. An ordinary `sequence` operation that also moves a
  delivery target is refused at preview; previously preview accepted it and
  publication failed.
* Fixed: a bulk publication that created tasks and also changed planning
  through a companion failed while recording its planning decision, because
  the decision's signature looked the new tasks up among the existing ones.
* Compatibility: requests keep `schema_version` 1, and settled receipts count
  `release` operations with the other kinds. An interrupted request can be
  recovered only by a version that knows them.

## Task 48.03 — Promote work in a bulk proposal

* A bulk `delivery` operation's `planning` companion can now promote
  unplanned or rejected work to `planned` while placing it in a sequence or
  group-only and adding it to a milestone, with the same rules as
  `move --request-file` (01.19). Previously the bulk API refused this with
  "unsupported combination". One request (`Project.apply` or `queuetie apply`)
  can now join tasks to an existing release under required ownership, with no
  ownership switching, and set their parents and priorities through `edit`
  operations. Withdrawal companions are unchanged.
* Compatibility: requests keep `schema_version` 1. queuetie releases before
  0.21.0 cannot read a delivery receipt with a planned companion (01.18 first
  read them). An interrupted request keeps its full text until recovery, so
  only a version that supports promotion companions can recover it. Retained
  01.19 receipts still read and retry.

## Task 48.02 — Apply bulk proposals from the CLI

* New verb `queuetie apply --request-file FILE` (or `-` for stdin). It runs the
  Python bulk proposal from the CLI: many creations, edits, sequence changes
  and delivery changes become one validated publication, so TASKS.md and
  task-state.json are written once and views regenerated once. `--dry-run` is
  `Project.preview` and applying is `Project.apply`, so both give the same data
  for the same request.
* Applying requires `--expected-revision`. That can be the preview's proposal
  revision, or the whole-generation token from `queuetie revision`, which
  binds the inputs but not the request, so a script can apply without paying
  for a preview. `Project.apply` accepts both. Any concurrent change makes
  either token stale, and consequences still need consent in the request's
  `actions`. An interrupted apply recovers on a retry with either token.
* The public vocabulary is now 31 verbs. The `disposition --help` epilogue no
  longer implies that `--expected-revision` is required.

## Task 49.01 — Show container obligations with their member tasks

* `status ID`, `status ID --context` and `read --method status` add
  `inherited_context`, which lists the descriptions of the task's sequence,
  milestones and releases. Text output shows each as "Inherited from milestone
  web — Web:". A policy such as web delivery or client coverage can be written
  once in a milestone or release description instead of in every task.
  Membership is the start-barrier membership, so a release's members include
  its committed milestones' items.
* Containers with an empty description, tasks in no container and inventory
  rows are unchanged. Editing the description changes what members show
  without writing to them. Acceptance already covers container descriptions,
  and completed members are unaffected.
* The roadmap report adds each release's and milestone's `description`, and
  the roadmap view prints it once under the container's heading.

## Task 44.11 — Routine tests no longer need the build backend

* Nine routine `test_release_tools` cases failed on interpreters without
  setuptools and wheel, such as CPython 3.12+ virtual environments and
  Homebrew's Python 3.14. Their platform-runner fixture rows stopped at the
  real row's build-dependency preflight before reaching the behavior under
  test. The fixtures now replace only that probe, which moved to
  `build_dependency_problems` in `scripts/verify_platform.py`. A real platform
  row still requires `requirements-dev.txt`, and a new test keeps that refusal
  covered.
* docs/TESTING.md records which tiers need `requirements-dev.txt`. The three
  other modules reported with 44.11 pass on 4311ed3 and on the current code,
  and their original failures did not reproduce.
* The test runner's heartbeat could miss a phase shorter than two intervals:
  its polls follow the monitor thread's start, not the phase's. On a loaded
  host, `test_test_scopes` failed for this reason during a routine run. The
  monitor now polls four times per interval, still at most every 5 seconds,
  so the default 60-second heartbeat polls exactly as before.

## Task 47.02 — Lead dependency cycle errors with the explicit edges

* A cycle error now names the loop's explicit edges first (`requires`, `after`,
  typed references, milestone gate membership and start barriers), then prints
  the full loop from the first of them with each run of implicit edges
  condensed, for example `01.10 to 01.04 by sequence long order (6 edges)`.
  Previously every edge printed alike, so one `after` edge was lost among
  dozens of sequence edges.
* A loop of only explicit edges reads as before, and a loop with no explicit
  edge says so. `details.cycle` is unchanged; `details.explicit_edges` lists
  its explicit subset. Exit and error codes are unchanged.

## Task 47.01 — Report declaration order changes in compare

* `compare` now reports `sequence_order_changes` when sequences are declared in
  a different relative order, and, with releases, `release_order_changes` when
  releases are. Both orders change what queuetie selects: strict `next` walks
  sequences as declared, and `[planning] order = "release"` ranks releases as
  declared. Previously, swapping two sequence blocks in TASKS.md compared as
  equivalent (exit 0) although `next` then chose different work; it now exits 1.
* Each entry gives the `local` and `incoming` order of the names declared on
  both sides. Added or removed containers are still reported only as definition
  changes. Milestone declaration order, JSON key order and dependency-list
  order remain equivalent. The CLI and `Snapshot.compare` give the same result.
* Container start barriers (37.01) are now part of the sequence, milestone and
  release definitions that `compare` reports, as `start`. Adding a barrier
  that blocked a sequence's next task used to compare as equivalent. The order
  of references within a barrier stays cosmetic, and catalogues without
  barriers produce exactly the same report as before.

## Task 44.10 — Exclude unavailable model requests from plans

* `plan --exclude-model PROVIDER SPEC`, also on `--next`, `--id` and `--ready`,
  leaves out units needing that exact stored request, so a runner that cannot use
  a model gets ranked work it can run. Excluded units stay pending and keep their
  dependants blocked. Queuetie does not judge availability, and stores nothing.
* JSON reports `model_exclusions`, and `plan --id` exits 3 when nothing else can
  be recommended. The Python API's `plan` and `ready_units` take `exclude_models`.

## Task 07.01 — Platform requalification after 01.12 and 01.16–01.19

* Both rows passed all 5,023 cases in 327 modules on the same 1,025 source
  inputs: macOS 26.6.2 arm64 with CPython 3.11.17 and system Bash 3.2, and
  Ubuntu 24.04.4 aarch64 with CPython 3.12.3 and Bash 5.2. See
  docs/PLATFORMS.md and verification/task-07.01-2026-10-30/.
* The mutation budgets are recalibrated (edit 8, planned add 8, done 11).
  01.12 made captures about 19% cheaper without changing mutation CPU, so the
  ratios rose past the old budgets. They still fail on the work removed by
  46.03.

## Task 01.19 — Promote and place work in one delivery reorganization

* A `move` request with `delivery` can carry a `planning` companion that
  promotes unplanned or rejected work to `planned`. The same publication places
  it in a sequence or group-only, assigns its milestone owner and records gate
  obligations. Previously it failed with "delivery reorganization admits
  explicit withdrawal, not fresh planning". Reconsidering rejected work keeps
  its earlier rejection in history. Off-plan-to-off-plan companions are still
  refused, and the heterogeneous bulk API is unchanged.
* This merges the unreleased fix b5fce74, which Plymux ran on October 28.
  Retained settled and pending receipts from that build validate, recover and
  retry unchanged; 01.18's read-only compatibility path is no longer needed.
* Reorganization summaries add `planning_changes` and `sequence_changes`.
  `status ID --history` links a planning decision to the transfer that
  published it, with the task's sequence and milestone changes.
* The public command vocabulary in docs/USAGE.md and two command-count tests
  now include `read`, added by 01.16.

## Task 01.17 — Share retained planning events in snapshot inspection

* A snapshot's private planning-inspection index shares the snapshot's
  retained events instead of copying them. Inventory rows no longer
  recursively copy the per-task detail row a second time. Public decisions,
  history, standalone indexes and inventory rows remain detached, and cache
  invalidation is unchanged.
* On the TUI's 1,502-row fixture the cache retains 14,800 fewer objects
  (1.83 MB). See docs/PERFORMANCE.md.

## Task 01.16 — Captured read reports

* `read --json --method status|inventory|next_task` returns one bounded
  API-v1 report with the root, revision and recovery cursor of the single
  capture it came from. Typed refusals carry the same identity. Requests are
  limited to 16 KiB; a response over 1 MiB, or an error over 64 KiB, is
  refused whole. `watch` start events advertise `read_reports`; older servers
  omit it, and existing command outputs are unchanged. See
  docs/CLI-CONTRACT.md.
* On the TUI's seed-715 1,500-task SSH writer workload with the current core,
  all three bursts met the <2000 ms freshness budget: 1,096, 623 and 626 ms,
  with native parity. The 01.16-only candidate measured 1,837 ms (pass), then
  3,081 and 3,512 ms (fail); those results are retained.

## Task 01.18 — Read retained promote-and-place transfer receipts

* Projects holding delivery reorganizations with a planned companion are
  readable again. Unreleased build b5fce74 wrote these receipts; Plymux retains
  two of them. Every native read refused them with "delivery reorganization
  admits explicit withdrawal, not fresh planning".
* Retained settled and pending receipts of that shape now validate and recover
  exactly. They still need their composition evidence and canonical form. New
  requests, previews and retries are still refused.
* A rejected retained transfer request now names its operation ID, request ID,
  position and underlying cause, without echoing the record's content. See
  docs/SEQUENCE-TRANSFERS.md.

## Task 01.12 — Reuse validated state in unchanged probes

* Repeated public `Project` probes and `watch` polls retain state-field digests
  and claim data while freshly captured task-state bytes match exactly. They
  keep the native reader lock and still check all managed inputs, Git HEAD,
  UTC date and lease expiry. Changed or malformed bytes are validated again;
  timestamps and cached errors never determine freshness.
* Expanded history is released after validation. Revision and change-report
  envelopes are unchanged; independent CLI invocations share no cache. See
  docs/CHANGE-REPORTS.md.
* Change reports share captured probe values with cursor generation. Watches
  retain the previous probe and compute each new tracker probe once, avoiding
  repeated serialization of the same state without skipping validation.
* Strict JSON decoding avoids per-key diagnostic formatting on valid objects
  and a second traversal when UTF-8 input cannot contain decoded surrogates.
  Duplicate keys, invalid Unicode and non-finite numbers are still rejected;
  captured state, metadata and publication validation retain the same rules.
* On the TUI's 1,502-row fixture, an unchanged probe fell from 113–137 ms to
  11–13 ms of CPU on macOS and from 87–120 ms to 6–7 ms on Linux, and the
  terminal client's idle CPU at one-second polling from 12–33% to 3.0–3.7%,
  under its 5% budget. See docs/PERFORMANCE.md.

## Task 07.01 — Platform requalification of the current code

* Both rows passed all 4,982 cases in 324 modules on the same 1,006 source
  inputs: macOS 26.6.2 arm64 with CPython 3.11.17 and system Bash 3.2, and
  Ubuntu 24.04.4 aarch64 with CPython 3.12.3 and Bash 5.2. There were no
  failures, errors or skips.
* Test-infrastructure repairs found by the campaign; no product code changed:
  * a stale command count and two stale preview comparisons;
  * 600-second hang guards for whole-workflow scenario drivers;
  * mutation budgets that hold on CPython 3.11, measured as the best of five
    samples;
  * the start-barrier differential runs without Git history from a verified
    baseline archive (`QT_BASELINE_ARCHIVES`);
  * the first-execution fixture now covers modules that create executables
    through helper scripts.
* See docs/PLATFORMS.md.

## Task 01.15 — Idle watches stop when their consumer goes away

* `queuetie watch` exits with code 0 once its output's reader has gone away:
  a closed pipe, a cancelled or disconnected SSH client, or a closed terminal.
  It checks every 0.2 s, independent of `--interval` and even during a slow
  probe, and needs no further tracker change to notice. Previously an idle watcher could run,
  probing, for hours after its consumer had gone.
* Output envelopes, revision semantics, `--timeout`, `--max-reports` and
  signal handling are unchanged, and no heartbeat lines are added. See
  docs/CHANGE-REPORTS.md.

## Task 44.09 — First-run scan time in every installation test

* Every test module that copies sources or creates a venv imports one module
  fixture, `from first_execution import setUpModule`. While its tests run,
  each `subprocess.run` and each `Popen` timeout, including those in scenario
  runners, grants the
  macOS first-run scan allowance to the first execution of a new executable:
  three for a fresh launcher, and one for a new venv's interpreter.
  Later runs keep their short bounds.
* `test_first_execution_bounds` checks the bound and requires the fixture in
  every such module. See docs/TESTING.md.

## Task 44.08 — First-run scan time in more fresh-launcher tests

* Ten more installation test modules allow for macOS's first-run scan of a new
  executable. They cover disposition and model publication, stale model
  publication, sequence transfers, graphs, composition and moves, and
  unplanned capture, commitment and lifecycle. A fresh launcher's first run, a
  new venv, its first `pip install` and an installed entry point's first run
  each get the per-executable allowance; later runs keep their short bounds.
  Backlog item 44.09 covers the remaining modules.

## Task 46.04 — Progress phases on request

* `--progress` writes one JSON event per line on stderr when each phase starts
  and ends: validation, report, rendering, publication of authoritative files,
  and publication of generated views. Each event carries timings. stdout,
  files and failure envelopes are unchanged. Without the option nothing is
  reported.
* `Project.command`, `Project.preview` and `Project.apply` accept
  `progress=callable`, which receives the same events. See docs/PROGRESS.md.

## Task 46.05 — One state encoding per publication

* A publication now encodes its final task state once. Scope history records
  into the state object before encoding, instead of decoding the caller's text
  and encoding it again. Immediate recovery uses the receipt it has just
  published instead of decoding it, and off-plan creation no longer validates
  its receipt and input generations twice. A bulk result reuses the views its
  publication rendered.
* On a copy of Plymux's tracker, done drops from 3 encodings and 5 decodings
  of the whole state to 2 and 1, and off-plan add from 3 and 4 to 2 and 1. In
  CPU seconds, done fell from 21.7 to 19.2, off-plan add from 24.2 to 19.2 and
  bulk edit from 44.1 to 37.7. Published bytes are unchanged.
* `tests/test_mutation_budgets.py` has tighter budgets. See
  docs/PERFORMANCE.md.

## Task 46.03 — Faster small mutations at Plymux scale

* On a copy of Plymux's tracker, in CPU seconds: a note fell from 12.8 to 6.1,
  an edit from 11.8 to 8.5, a planned add from 23.5 to 8.8, done from 25.0 to
  16.3, an off-plan add from 33.0 to 18.4, and a bulk edit from 53.8 to 33.2.
  A capture took 2.1 s. Validation, revision checks and recovery are unchanged.
* What was removed: scope comparisons when no scope input changed, scope
  fingerprints nobody read, revalidation of byte-identical transfer history
  within a process, rebuilding the just-validated generation in immediate
  recovery (done, off-plan add, bulk apply), and re-preparing the same proposal
  under the lock. `Project.command` no longer builds a whole tracker before an
  unreviewed command.
* `tests/test_mutation_budgets.py` enforces a per-mutation budget in captures
  on a Plymux-shaped fixture. See docs/PERFORMANCE.md.

## Task 46.02 — Off-plan creation in bulk proposals

* Bulk create rows accept `disposition` (`unplanned` or `rejected`), `reason`,
  `resolution`, `resolution_target` (an ID or `$ref`), `evidence_notes` and
  `evidence_message`, with native `add`'s rules. Planned, unplanned and
  rejected items are created in one revision-bound publication with exact
  retry and recovery. Off-plan items are never published as planned work.
* Each off-plan item records the same native creation planning event as `add`.
  On a copy of Plymux's tracker, a 23-item batch (19 unplanned, 4 rejected)
  took about 2.4 minutes as one proposal, against about 77 s per item when
  added one at a time.

## Task 46.01 — Compact previews by default, with detail on request

* Bulk previews no longer include the full resulting catalogue, the references
  of unchanged owners or the effects of unchanged tasks and gates, unless
  `project.preview(request, detail=True)` asks for them. `effects` is no longer
  repeated at the top level of `BulkPreview.to_dict()`. On a copy of Plymux's
  tracker, a one-description preview fell from 38.8 MB to 55 KB.
* Native `--dry-run` previews expand only changed or named owners' references;
  `--detail` (API `detail=True`) expands all of them.
* Applying or recovering a bulk proposal no longer rebuilds its explanation.
  Release coverage and acceptance-scope fingerprints are computed once per
  analysis, and reference bindings reuse shared closures, with identical
  results. The same preview fell from 47–64 s to 15–19 s, and apply from 237 s
  to 61 s.

## Task 44.07 — First-run allowances in the remaining fresh-launcher tests

* The notes, rejection and planning-lifecycle installation tests now give the
  first run of a fresh wrapper, a new venv or an installed entry point the
  per-executable first-execution allowance (44.03). Before, fixed 90- and
  120-second bounds timed out while macOS scanned the new executables. In
  44.07, one first `--version` took 218 s of waiting and 0.19 s of CPU. Other
  runs keep their short bounds.

## Task 45.03 — Reviewed CLI revisions

* `add`, `edit`, `remove`, `reopen`, `restore`, `note` and `done` accept
  `--expected-revision SHA256`, the whole-generation token their `--dry-run`
  now reports as `generation_revision`. Select, defer and undefer already did
  (45.02).
* The token is the API's `expected_revision` token, checked by the same
  writer-lock guard. A concurrent change, commit, new day or lease expiry is
  refused as `stale_revision` before publication.
* Operation-specific tokens are unchanged: milestone and release proposals,
  rejected creation, disposition, move, prerequisites, claims, baselines and
  `--expected-acceptance`.

## Task 45.02 — Selection and deferral previews

* `select`, `defer` and `undefer` support `--dry-run` (API `dry_run=True`). The
  preview shows selection, eligibility, deferral lifetime and expiry, and
  forecast changes, and gives the revision it was evaluated at. It writes
  nothing and takes no lock.
* `--expected-revision SHA256` (API `expected_revision`) applies only that
  generation. A concurrent change, a new commit, a new UTC day or an expired
  lease refuses it as `stale_revision` before any write. Previews refuse exactly
  as applying does.

## Task 45.04 — Claim-aware lifecycle actions

* `select`, `defer`, `undefer` and `done` accept `--claimant NAME` (API
  argument `claimant`). They then refuse work that another claimant holds a
  live lease on, with `conflict` / `claimed_by_other` and the lease in the
  details, before writing anything. The check runs under the writer lock, so a
  claim taken or renewed after a review is never overwritten.
* The caller's own lease, expired leases and unclaimed work are admitted. No
  lease is acquired, renewed or taken over. Without the option, behavior is
  unchanged. `note` stays unguarded.

## Task 45.01 — Revision probes and change reports

* `Project.probe()` and `queuetie revision` return the current revision and an
  opaque change cursor without parsing the catalogue: about 45 ms on the Plymux
  tracker, against about 390 ms for a capture.
* `Project.refresh(snapshot)` now returns the same snapshot while its revision
  is current.
* `Project.changes(snapshot)` reports the net changes since a snapshot: changed
  items and fields with old and new values, derived consequences such as
  readiness, catalogue source ranges, the ledger events appended in between,
  and the queries to refresh. Rows are bounded, and reset, coalesced and scoped
  reports say so explicitly.
* `queuetie watch` streams the same reports as JSON lines from one long-running
  process, for example over SSH. `revision --since CURSOR` reports changed
  scopes without a held snapshot.
* Git, day and lease-expiry changes have their own scopes. An interrupted
  publication is reported as `recovery_pending`, as for capture.

## Task 35.06 — No trailing blank line after completion records

* `done` no longer ends DONE.md with a blank line, which `git diff --check`
  reported as "new blank line at EOF". A record now ends the file with a single
  newline. A record added to an earlier task's section still keeps a blank line
  before the next section.
* Existing journals are untouched: a trailing blank line already in the file
  becomes the separator before the next record. Payload digests are unchanged.

## Task 44.06 — Expired deferrals keep their band and release

* With bands or release order configured, an expired deferral now ranks after
  band and release and goes first only among work of its own band and release.
  Before, it outranked everything but the active unit, so a "later" item whose
  deferral expired went ahead of urgent repairs, and an expired item from a
  later release went ahead of earlier releases. Raised by the Plymux architect.
* Projects without bands or release order are unchanged: expired deferrals still
  come right after the active unit.

## Task 44.05 — Scheduling balance fixes

Reported by the Plymux architect against 44.02:
* Categories tied on completions ÷ weight now go to the one completed least
  recently, then declaration order. Before, declaration order alone decided, so
  with three equal categories one could be starved, even with a window equal to
  the total weight.
* A window shorter than the total category weight, and a total weight above
  1000, are refused. The default window (4 × the total weight) is capped at
  1000, the most a stored window may hold. Before, a large default eventually
  stored a window that later reads rejected, silently resetting balance.
* A joint unit is classified by all its members' labels, in the forecast as
  well as on completion, so it no longer changes category when some members
  are done.

## Task 44.04 — Worker-limits interrupt scenario under background launches

* The interrupt case of the worker-limits scenario failed with "host interrupt
  did not propagate" whenever the tests were started in the background from a
  non-interactive shell, which starts them with SIGINT ignored. The scenario's
  driver now installs Python's default SIGINT handler itself.
* A worker that misses the scenario's start barrier is now reported as
  "fixture barrier not reached" instead of as a lost interrupt. Cleanup
  tolerates macOS's EPERM for an exiting process group, so it no longer masks
  the original error.

## Task 44.03 — Fresh-launcher tests on loaded macOS

* A fresh launcher's first run executes three new files (the copied script, the
  venv's `python3.14` and its `python` link). macOS assesses each separately,
  and under load each assessment took 35-57 seconds, so the tests' single
  300-second allowance could run out. Those tests and `test_docs`' first example
  now allow 300 seconds for each first execution
  (`release_support.FIRST_LAUNCH_TIMEOUT`). The selected-shell test allows two.
  Second-run bounds and all assertions are unchanged. See
  [TESTING.md](docs/TESTING.md#new-executables-on-macos-4305).

## Task 44.02 — Optional scheduling policy: bands and balanced categories

* `[planning]` can declare priority `bands` with strict precedence and weighted
  `categories` assigned by ordered first-match label `rules` (all/any/none) with
  a `fallback`. Within one band and release, the forecast picks the category
  furthest below its weighted share of the last N completed units, then
  priority and catalogue position. See [scheduling policy](docs/SCHEDULING-POLICY.md).
* `done` records each completed unit's category in a bounded `scheduling`
  window in task state, and `reopen` removes it. A missing or invalid window
  restarts balancing from empty, with a warning for an invalid one.
* Forecast entries report `band`, `category`, `rule`, `skipped` categories with
  reasons, and `decided_by` (now also `band` and `balance`). `plan --policy FILE`
  previews a policy without changing anything. `check` warns about unreachable
  rules.
* Without a policy, output and state are unchanged.
* The launcher's bootstrap now allows a newly created virtual environment's
  interpreter the same 300 seconds for its first run as the tests do (macOS scans
  new executables). It previously timed out after 30 seconds under load.

## Task 44.01 — Optional release order for advisory planning

* `[planning] order = "release"` in `queuetie.toml` ranks eligible work by the
  earliest declared release that needs it, then priority, then catalogue
  position. Prerequisites of a release's work rank with that release; work in
  no release comes last. See [release order](docs/RELEASE-ORDER.md).
* Forecast entries then report their `release` and `decided_by` (continuity,
  reconsider, release, priority or catalogue), in JSON, human `plan` output and
  the TODO view.
* The default `order = "priority"` leaves output unchanged. Eligibility,
  deferrals, the active unit and strict `next`/`select` are unchanged. Earlier
  queuetie versions refuse the new `[planning]` table.
* On Plymux's tracker, 24 of the first 25 recommendations fall in the earliest
  open release (v0-2), against 8 before, plus the active unit.

## Task 43.08 — Settled bulk proposals keep digests

* A settled bulk proposal's attachment (version 2) keeps the retry digests (the
  normalized `intent` and `request_sha256` of the exact request), its key, a
  summary and the captured bindings, no longer the submitted field values.
  Pending receipts keep the full request until settled. See
  [what a settled bulk proposal retains](docs/BULK-PUBLICATION.md#what-a-settled-bulk-proposal-retains-4308).
* Retries behave exactly as before, including `stale_retry` versus
  `request_id_conflict`. Earlier version-1 attachments are validated and
  converted when loaded.
* Plymux's state goes from 8.9 MB to 5.7 MB.

## Task 43.07 — Defaults and unchanged entries implied

* Task-state storage schema 3 no longer repeats the default per-task context of
  tasks with no history, or unchanged before/after entries in reorganization
  records. Decoding restores identical records, so validation, recovery and
  reports are unchanged and no retained record is rewritten. See
  [FORMAT.md](docs/FORMAT.md#defaults-and-unchanged-entries-on-disk-storage-schema-3).
* Plymux's state goes from 10.5 MB to 8.9 MB.
* Unknown storage schemas now report that queuetie must be upgraded.

## Task 43.06 — One line per history record

* Task state is written in a canonical layout: mappings indented, scalar lists
  inline, and one compact record per line in every list of records.
* `sync` rewrites an older layout once, with no change to any decoded value;
  read-only commands never rewrite it.
* Plymux's compacted state goes from 571,575 lines (18.8 MB) to 8,163 lines
  (10.5 MB), and a selection changes 2 lines. See
  [state file layout](docs/FORMAT.md#state-file-layout).

## Task 43.05 — New executables on macOS

* Intermittent timeouts in the selected-shell and fresh-launcher tests came from
  macOS Gatekeeper scans of newly created executables, which queue under load.
  The agent sandbox was ruled out.
* `release_support.FIRST_EXECUTION_TIMEOUT` (300 seconds) now bounds first
  executions in those tests. Later executions keep their short bounds, and the
  tests' guarantees are unchanged.
* [TESTING.md](docs/TESTING.md#new-executables-on-macos-4305) explains the
  diagnosis, and the Developer Tools exemption that avoids the delay.

## Task 43.04 — Decode and validate task state once per command

* `sync` decodes the published state once to find pending receipts, runs only
  the recoveries that are needed, and reuses that decode for its load.
* Decoding expands freshly parsed state in place, and view publication reuses
  scope history's decode of the proposed state.
* A derived tracker no longer validates retained transfer events again. It
  skips only events byte-identical (marshal) to those its source validated,
  against the same or more known identities. Everything else, and every
  history-wide check, still runs.
* Scope history reuses the tracker's membership when the catalogue is
  unchanged, and decodes the old state only when the history starts or drifted.
* `validate_completed_scopes` returns early when neither the catalogue nor the
  state changed.
* Views, delivery counts and `check` use `acceptance.state`, which computes a
  scope fingerprint only for a done gate with frozen acceptance.
* On a copy of Plymux's tracker, `sync` takes 6.8 s, down from 24-28 s, and an
  edit 7.8 s. On the new history fixture each takes about 1 s; HEAD took about
  2.3 s with twice the history.

## Task 43.02 — Changed-only milestone reorganization records

* New milestone reorganizations retain version-2 delivery records:
  - only the gates whose acceptance closure or explicit prerequisites change, or
    that the proposal or an explicit replacement names;
  - only changed sequence order (plus order that a kept prerequisite resolves
    through) and cancelled holds;
  - `unchanged` counts of what was left out.
  Their version-3 compositions record cycle context and postconditions only for
  the tasks the operation can change.
* Previews and inspection carry the same smaller record.
* Records written earlier (version 1 in version-2 compositions) still validate,
  inspect and retry, and their pending receipts, including bulk ones, recover
  as version 1.

## Task 43.03 — Write validation at Plymux scale

* Write validation, views, reports and `check` no longer recompute the
  project-wide typed bindings for every acceptance gate. `acceptance.shared`
  computes them, and the acceptance gate set, once per loop over gates.
* The acceptance gate set uses one reverse traversal, not one closure per gate.
* On a copy of Plymux's tracker, `sync` takes 24 s, down from more than ten
  minutes. On the scale fixture, `sync` takes 0.9 s and an edit 0.8 s, down from
  11.6 s and 13.0 s. The remaining cost grows with retained history (43.04).

## Task 43.01 — Compact milestone reorganization evidence

* Task-state storage schema 2 also stores the evidence retained by milestone
  reorganizations once:
  - acceptance closures, ownership, sequence order and milestone items;
  - obligation decisions, as one line each with each decision stored once.
  Splice deltas cover scattered changes. See
  [shared evidence on disk](docs/FORMAT.md#shared-planning-evidence-on-disk).
  Plymux's state after twelve release reflows shrinks from 53 MB to 16.5 MB with
  no change to its expanded state, through any write or `sync`.
* Planning-only states keep their schema-1 encoding byte for byte.
* `test_state_storage_scale` bounds stored growth per reorganization at Plymux
  scale.

## Task 42.01 — Split roadmap pages

* `roadmap_filters = { split = "release" }` writes the roadmap as an index plus
  one generated page per release, milestones in no release and unowned work, in
  the directory named after the index. See
  [split pages](docs/ROADMAP-VIEWS.md#split-pages).
* Generated views may now be a content-derived set: the owned directory's pages
  join the managed snapshot, publication removes orphaned pages and never
  creates over a file outside its snapshot, `check --generated` reports orphaned
  views, and unrelated files are never overwritten or removed.

## Gate G38.1 — Scope history accepted

* Reviewed 38.01-38.05 in the [acceptance review](docs/SCOPE-HISTORY-ACCEPTANCE.md),
  with full routine and integration scopes on the integrated tree.
  `test_scope_history_json` pins the client-facing JSON field names.

## Task 38.05 — Scope history documented and qualified

* [SCOPE-HISTORY.md](docs/SCOPE-HISTORY.md) is now the user guide: quick start,
  plainly stated limits (history starts at its first observation and nothing
  earlier is known; hand edits are recorded late and unattributed; one history
  per copy), how clients consume reports, and the qualification. The 38.01
  design contract follows it.
* `docs/examples/scope_history.py` is the maintained Python example. The
  connected scenario runs it with the CLI, an interrupted publication, an
  interrupted baseline and legacy adoption from source, a fresh and a reused
  launcher, and an offline wheel built from a verified sdist.

## Task 38.04 — Scope history reports

* `queuetie baseline report` and `Snapshot.scope_report` report, per label,
  sequence, milestone, release and project, what changed between a baseline,
  position or time and a later one: additions and removals with causes,
  withdrawals, recommitments, completions with repeated cycles, reopenings, and
  committed and done scope at each end. Tasks and gates are counted
  separately; several scopes add a deduplicated combined total and an overlap
  notice. `--series` adds end-of-day committed and done counts per UTC day from
  the observation start. Everything is replayed from recorded events; times
  before the observation are refused. See
  [report command](docs/SCOPE-HISTORY.md#report-command).

## Task 38.03 — Review baselines

* `queuetie baseline record|list|show|retire` and the Python operations
  `record_baseline` and `retire_baseline`, with `Snapshot.baseline_status`,
  manage named, shared review baselines (state schema 12). A baseline pins the
  current scope-history position after recording any unrecorded change; `show`
  reconstructs membership at that position and compares it with the current
  catalogue, per scope or for one scope's identities. Retiring marks a
  baseline retired and never alters history; names are permanent.
* Writes use the native conventions: `--dry-run` revisions, `stale_revision`
  refusals, and project-wide request IDs with exact replay. See
  [baseline commands](docs/SCOPE-HISTORY.md#baseline-commands).

## Task 38.02 — Scope membership history

* Native writes now record scope membership history (state schema 11; see
  [FORMAT.md](docs/FORMAT.md#scope-history-and-state-schema-11) and
  [SCOPE-HISTORY.md](docs/SCOPE-HISTORY.md)). One hook in publication compares
  the label, sequence, milestone, release-commitment and project membership
  being published with the history and appends an event per difference, naming
  the operation; completion, lifecycle, planning and transfer records written
  by the same publication are placed by `record` events. Differences from hand
  edits or interrupted publications are recorded as `unattributed` at the next
  write, never backdated.
* History starts at a project's first membership change with an observation
  snapshot (membership, task dispositions, completion and gate flags, ledger
  lengths); nothing earlier is reconstructed. Reads never upgrade, writes that
  change no membership leave legacy states as they are, and a legacy state
  whose records the stricter schemas would reject stays legacy.
* Adding a planned task, and label, sequence, milestone and release edits, now
  publish `task-state.json` too. The catalogue is published before the state
  that records it.
* `check` rejects a history that does not replay and warns
  `unrecorded-scope-change` when membership differs from it; `sync` records the
  difference.
* Fixed in place: `test_batch_edits` still pinned 22 CLI commands from before
  the claim commands (36.02).

## Task 38.01 — Scope history contract

* Specified scope history and review baselines in
  [SCOPE-HISTORY.md](docs/SCOPE-HISTORY.md): an append-only history (state
  schema 11) recording label, sequence, milestone, release and project
  membership changes at every native write, with references that place existing
  completion, lifecycle and planning records by position; an observation start
  that never reconstructs the past; named shared baselines pinned to positions,
  with personal positions left to clients; and report semantics for tasks and
  gates, overlap, additions, withdrawals, reopening and repeated cycles. Design
  only: no behavior changed.
* `tests/test_scope_history_contract.py` checks the premises against today's
  storage, including that label, sequence, milestone and release edits leave no
  record and that existing records are timestamped only to the second.

## Task 41.01 — Migration impact summaries

* Milestone reorganization previews now include a compact `summary`: ownership
  changes, gate obligations gained and lost, newly blocked and unblocked work,
  reopened work, impact on the active task, and the before and after next-25
  forecast. It restates the full preview, which stays authoritative, and adds
  no validation. `queuetie move --request-file FILE --dry-run --summary` prints
  just the summary; JSON and the Python API always include it. See
  [impact summary](docs/MILESTONE-REORGANIZATION.md#impact-summary).
* Fixed `docs/examples/python_bulk.py`, which still read per-member report
  blocker rows that 39.01 moved to the explicit `frontier` level.

## Gate G40.1 — Roadmap views accepted

* [Acceptance review](docs/ROADMAP-ACCEPTANCE.md) of 40.01-40.03 against
  their criteria, with every roadmap module passing together on the
  integrated tree, including the launcher and offline-wheel qualification.
  One file per release remains deferred to 42.01.

## Task 40.03 — Roadmap views documented and qualified

* Added the maintained example [roadmap_views.py](docs/examples/roadmap_views.py)
  and documented it in [roadmap views](docs/ROADMAP-VIEWS.md#example-project-and-qualification):
  the release and milestone tree, display order without dependencies,
  implementation separate from acceptance, changed accepted scope, filters, and
  the generated document.
* Qualified the example with CLI parity, read-only reads and generated-view
  stale detection and repair, from source, a fresh and a reused launcher, and an
  isolated offline wheel built from a hash-verified sdist.

## Task 40.02 — Roadmap views by release and milestone

* New `queuetie status --roadmap` (JSON and human), `snapshot.roadmap_status()`
  and a `roadmap` generated view with `roadmap_filters`. Each shows releases
  with their gates, acceptance and coverage, then milestones and their members
  and gate, then milestones in no release, planned work owned by no milestone,
  and the unplanned and rejected inventories. Implementation, gate readiness,
  acceptance and the last accepted scope are separate fields.
* Display order is presentation only and implies no dependency; each pending
  member shows only its real nearest constraints with their provenance, for
  example "Waits for 01.02 (sequence flow)".
* Filters: `--only-release`, `--only-milestone`, `--label`, `--state`, `--sort`,
  `--member-limit`/`--all-members`, and `--limit`/`--offset` over releases.
  Member rows and outside blockers are bounded per milestone; on a 1,290-task
  catalogue with 40 milestones the report takes about 0.7 s and the generated
  document is about 265 KB. See [roadmap views](docs/ROADMAP-VIEWS.md).
* One file per release (`split`) is deferred to 42.01: it needs the generated-view
  durability model extended to content-derived output paths.

## Task 40.01 — Roadmap view contract

* Specified release and milestone roadmap views in
  [ROADMAP-VIEWS.md](docs/ROADMAP-VIEWS.md): a release, milestone, member and
  gate tree with separate unowned, unplanned and rejected sections; display order
  that implies no dependency, with real order shown with its provenance;
  implementation separate from acceptance; links, filters and size bounds.
  Design only: no stored format or behavior changed.
* `tests/test_roadmap_contract.py` builds the contract's examples through the
  current API and checks that existing reports supply every fact the views will
  render. It caught two corrections now in the contract: only completed work may
  belong to several milestones, and two legacy gates in one numeric group keep
  their final-group-gate edge until it is explicitly replaced.

## Task 39.01 — Bounded label and delivery reports

* **Changed defaults (migration):** ordinary label, milestone, release and
  delivery queries now return counts and bounded pages. `blockers` defaults to a
  `summary`: each distinct blocking task outside the filter or scope, once, with
  `blocked_members` and no paths. Every report adds `blocker_counts`. Previously
  it held every transitive pair, which grew cubically: a 1,287-task catalogue's
  `status --labels --limit 5` produced about 95 MiB. Request
  `--blocker-detail frontier` for each member's nearest blockers with paths, or
  `--blocker-paths` (`blocker_detail="paths"`) for the previous complete rows.
  The delivery report's `members` page defaults to 50 rows (`limit=None` lists
  all). See [blocker detail](docs/DELIVERY-REPORTS.md#blocker-detail-and-report-size).
* Label groups list at most 50 members by default (`--member-limit N`,
  `--all-members`, `member_limit`), with `items_total` and `items_truncated`;
  group counts stay complete. Configured label views accept `member_limit` and
  `blocker_detail` in `labels_filters`.
* Report generation caches task status per blocker and no longer walks each
  member's full prerequisite closure unless `paths` is requested. On a
  1,290-task catalogue of long sequences the label query above returns about
  60 KB in under half a second (600 KB at `frontier`).
* Fixed `tests/scopes.json` missing `test_start_barriers` (routine) and
  `test_start_barriers_cli` (integration), which made the scope check fail.
* Fixed the command-vocabulary and versioned-success tests, which still listed
  the verbs from before 36.02's `claim`, `renew`, `release` and `takeover`.

## Planning — Plymux adoption requests

* Revised 39.01 so ordinary report queries return counts and bounded pages:
  blockers default to a deduplicated `summary`, with `frontier` and complete
  `paths` opt-in, and label groups and the delivery `members` page default to
  50 rows.
* Planned the `roadmap-views` sequence (40.01-40.03, G40.1) for navigable
  release, milestone, task and gate views, and 41.01 for a compact
  migration-impact summary in reorganization previews. See the
  [product evolution plan](docs/PRODUCT-EVOLUTION-PLAN.md#plymux-adoption-requests).
  No behavior changed.

## Planning — 2026-10-20

* Moved the browser frontend and terminal interface to separate client
  projects, [queuetie-web](https://gitgud.com/name.natechan/tool/queuetie-web) and [queuetie-tui](https://gitgud.com/name.natechan/tool/queuetie-tui), each with its own queuetie-tracked milestones.
  Rejected 32.02 and 32.03 here with reasons naming the new projects.
* Split progress visualization: planned the `scope-history` sequence (38.01-38.05,
  G38.1) to record membership history, review baselines and progress reports, and
  rejected 32.01 as superseded by 38.01. Charts belong to the client projects.
  No behavior changed.

## Gate G37.1 — Container start barrier acceptance review

* Map 37.01 to its native criteria, regression ownership and retained evidence,
  with limits stated and gate completion left to the later hook.
* Reuse the member's focused and regression results, bound to unchanged inputs.
  Execute the published start-barrier examples, and check 14 real-catalogue
  views against the pre-feature commit. No runtime or version change, and no
  full-suite, platform or release claim.

## Task 37.01 — Container start barriers

* Add an explicit dependent-only `start` boundary for sequences, milestones and
  releases (`KIND:NAME:start`). Author it with `prerequisites`, container
  `add`/`edit --start-requires/--start-after`, or the matching Python
  `start_requires`/`start_after` arguments. Dependent containers named with
  `acceptance` keep their 31.07 gate meaning, and no barrier is implicit.
* Store each barrier once in the container's catalogue metadata and derive
  `requires`/`after` edges for every current implementation member at snapshot
  time. Joint units inherit whole, overlapping containers take the union, and the
  closing gate is reached through its members. Members added later through any
  authoring path inherit with no per-task edit. Removing the declaration unblocks
  all members at once.
* Refuse self-referencing barriers (own acceptance, implementation, members or
  gate) with `barrier_self_reference`, and other cycles through the existing
  detector. Show `start barrier of KIND NAME` provenance in dependencies, `next`,
  plan, delivery reports, inspection and the Python API. Previews report `start_barriers` and
  `barrier_changes` only when barriers exist. Catalogues without barriers are
  unchanged, verified against the pre-feature commit.

## Gate G36.1 — Typed resolution and task claim acceptance review

* Map both completed native members, public examples, regression ownership and
  retained evidence to the Group 36 criteria, with explicit limits and native
  gate completion left to the later hook.
* Reuse current integrated and source/launcher/wheel results with input/receipt
  bindings. Check ten complete next/plan results against the commit before both
  features and execute the published resolution/claim examples in disposable
  projects, preserving task definitions, rejection history and completion evidence.
* Add acceptance/navigation/testing guidance without runtime or version changes.
  No full-suite, platform or final release acceptance is asserted; historical
  broader failures and audits remain separately recorded.

## Task 36.02 — Cooperative claims and expiring leases

* Add atomic `claim`, `renew`, `release` and `takeover` commands and Python
  equivalents with validated unauthenticated claimant tokens, UTC deadlines,
  native writer locking, review tokens, exact retries and recoverable publication.
* Keep claims separate from selection, planning, completion, deferral and
  retirement. Acquire whole pending joint units under ordinary selectability
  rules; explicitly end claims on completion, withdrawal/rejection or removal.
* Show retained active/expired leases in status, next and plan, and retain
  administrative history through reopening/removal/restoration. Add
  `next --claimant` with explained skips while preserving default next/plan.
* Add schema 10 on claim authoring; retain legacy read behavior and zero runtime
  dependencies. Qualify real competing/killed processes, controlled expiry,
  interrupted recovery and a connected source/launcher/installed-wheel workflow.
  Keep the development package version unchanged pending release qualification.

## Task 36.01 — Typed non-success resolutions

* Add optional rejection resolutions for won't-fix, infeasibility, failed attempts,
  duplicates and superseded work through CLI and Python authoring. Resolve links
  to live canonical non-gate IDs and retain failed-attempt notes/messages without
  adding successful completion evidence.
* Preserve prior decisions through explicit resolution/reason amendments,
  reconsideration and archive/restore. Show kinds, links and later rejected or
  retired replacements in status/history and the filtered rejected register.
* Extend previews, exact retries, review tokens and native interrupted-publication
  recovery to typed decisions and rejected creation, retaining legacy untyped
  rendering and leaving DONE and unrelated delivery commitments intact.
* Complete resolution kinds and live link targets in the existing shell lookup;
  suppress the new task options in incompatible sequence/commitment contexts.
* Keep the current development version: release versioning/qualification remains
  with the release owner. This change adds no new task state or execution workflow.
  Remove the rejection guide's stale package-version claim while documenting the
  additive JSON fields; the version-1 envelope remains unchanged.

## Planning — 2026-10-19

* Planned group 36: typed non-success resolutions for rejected items (36.01)
  and multi-agent task claims with expiring leases (36.02), accepted by G36.1.
* Planned group 37: container start barriers inherited by every current and
  future member (37.01), accepted by G37.1.
* The [product evolution plan](docs/PRODUCT-EVOLUTION-PLAN.md) records ideas
  08–10 and the start-barrier follow-up. No behavior changed.

## Task 35.05 — Retain cancellation through nested qualification

* Keep an actual SIGINT requested by active suite owners when a nested helper
  catches its exception, stop subsequent cases/fixtures, and restore prior
  handlers after nested or exceptional runs. Caught synthetic exceptions remain
  ordinary test behavior.
* Run registered case/class/module cleanup before publishing interrupted partial
  results, preserving completed cases and real cleanup failures. Module workers
  save those results and exit 130; standalone helper interruption receipts retain
  their existing meaning.
* Exercise real signals and owned child-group cleanup in bounded subprocesses.
  Isolate the existing provider-worker host-interrupt control while preserving
  every pipe, descriptor and reaping assertion. Historical G07.1 failed and
  interrupted archive evidence remains unchanged.

## Gate G07.1 — Small-product release acceptance

* Reconcile completed prerequisites and current platform/distribution evidence
  with the public product crosswalk, preserving original completion history.
* Qualify a frozen source archive through its real system-Bash bootstrap,
  public-command workflow and complete extracted suite; retain exact manifests,
  commands, outcomes and unexecuted platform limitations outside that archive.
* Correct stale product/version/planning descriptions without changing runtime
  behavior, expanding the three unplanned interfaces or publishing a release.
  Native gate completion and committing remain separate operations.
* Quote the epoch-editor fixture's command arguments and exercise a filename
  containing spaces. Preserve its stale-revision, explicit closure and history
  assertions; the private temporary path exposed the unquoted fixture command.
* Give the first input-integrity initialization a separate offline-bootstrap
  allowance, preserving ordinary-command, FIFO and closed-pipe checks.
  Record nested qualification cancellation under [35.05](TASKS.md#todo-35-05)
  without expanding this gate into a test-runner redesign.
* Let exact-archive qualification reuse the platform runner's bounded module
  recorder with `--workers`, preserving sequential defaults, full discovery,
  actual per-case receipts, source preservation and runtime/group identity checks.

## Task 07.01 — Supported-platform verification

* Record actual CPython 3.11/macOS and CPython 3.13/Linux qualification with
  the system Bash, isolated build dependencies and stable source snapshots.
* Fix human `plan --ready` output crashing when sequence-size warning rendering
  receives a list; retain existing plan and date-waiting regression assertions.
* Avoid rescanning completion dependencies when an edit changes no acceptance
  scope or typed reference; retain the organizational-edit regression and the
  checks that reject changes to completed claims.
* Exercise the exited, unreaped worker cleanup regression on macOS by observing
  its real zombie state when Python does not expose `os.waitid`.
* Give the directory-membership race fixture an observable initial mtime so its
  real mutation remains deterministic on filesystems with coarse inode clocks.
  Retain its changed-scan and empty-candidate assertions without adding sleeps.
  Apply the same fixture precondition to installed entry-point root mutations.
* Exercise typed prerequisites in the release walkthrough and JSON contract,
  and retain explicit coverage of every canonical command, including disposition.
  Actual platform outcomes and unexecuted rows remain separate evidence claims.
* Refresh disposable source-copy timestamps while preserving bytes and modes,
  so archived empty markers are not treated as stale temporary files by macOS
  cleanup. Retain strict source-preservation failures and add regression coverage.
* Keep the manually triggered CI matrix bounded with four module workers and
  explicit whole-row/job hang guards sized for the enlarged release suite.
  Prepare private user-state and temporary directories for each row rather than
  inheriting an unsafe state ancestor; keep production trust validation unchanged.
* Let the Claude/Codex integration harness wait for a command's requested
  conformance timeout, using the shared watchdog helper. The public conformance
  deadlines, fixture cases, repetitions and result assertions remain unchanged.
* Size the complete Grok/Kimi CLI corpus checks to the existing 300-second
  public allowance and give their parent watchdogs the same margin. Preserve
  every literal expectation and worker attempt; these checks are not benchmarks.
  Use that same allowance for the complete DeepSeek/Grok/Kimi callable corpora.

## Task 33.01 — Native per-task testing guidance

* Add optional guidance with independent run/new-test decisions, inherited defaults
  and required rationale for not_needed; validate/expose it through task CLI,
  Python, bulk, status/context/history and semantic comparison.
* Preserve guidance through edits, lifecycle and publication/recovery, retaining
  completion/acceptance claims and freshness checks.
* Maintain a representative consumer and concrete separately pending Codette
  handoff. Local prompts read advisory guidance; they do not enable the legacy
  no-tests branch. No test execution, workflow engine, scheduling or automatic
  completion/acceptance exemption is introduced.

## Gate G30.1 — Sequence size acceptance review

* Map all three completed members to current configuration/count, native final
  admission, truthful correction and source/installed CLI/Python evidence.
* Verify native completion provenance, current inputs/receipts, public examples
  and regression ownership while preserving definitions, scheduling and history.
* Refresh stale planned wording in sequence navigation with delivered guides.
  This prose-only review uses structural/native checks and records why no new
  tests/build are needed. Native gate completion remains separate; no full-suite,
  platform, unrelated gate or final release-artifact acceptance follows.

## Task 30.03 — Sequence size workflow guidance and qualification

* Maintain a runnable public API example for disabled defaults, both bases,
  warning/enforcement, lowered caps, no-growth/reducing authoring and truthful
  correction. Preserve independent labels, release scope and original claims.
* Document predicted counts, CLI inspection and explicit repair under existing
  gate, revision and recovery rules. Sequence size never supplies acceptance or
  decides whether real execution order is appropriate.
* Qualify the same source/installed CLI/Python workflow, real stale configuration
  writer and native interrupted recovery; reuse current focused member evidence.
  No runtime/version change or full-suite, platform or release acceptance follows.

## Task 30.02 — Native sequence size admission

* Apply one final-count policy across appends, sequence authoring, moves, explicit
  planning placement and heterogeneous bulk proposals; refuse enforcement growth
  before publication while retaining no-growth/reducing edits to oversized work.
* Report enabled diagnostics and warnings through native CLI/Python previews and
  results; keep configuration bound to existing revision/publication checks.
* Preserve truthful standalone/composed reopening and retained receipt recovery
  without changing frozen evidence, consent or stale-input checks. Keep actual
  before counts visible when authorized reopening adjusts the admission baseline.
* Qualify focused native and compatibility paths. Connected source/installed
  workflow qualification remains 30.03; no full-suite or release claim is made.

## Task 30.01 — Optional project sequence size contract

* Parse and preserve disabled-by-default project thresholds, warning/enforcement
  modes and total/unfinished bases; count every listed ID including gates.
* Add shared final-count decisions and current CLI/Python/check diagnostics while
  keeping oversized catalogues and retained completion/correction/recovery readable.
* Define no-growth/reduction and truthful lifecycle exceptions with focused checks.
  Mutation admission integration remains 30.02; source/installed qualification
  remains 30.03. No automatic splitting, ordering or historical claims change.

## Gate G29.1 — Label workflow acceptance review

* Map incremental authoring, compatible replacement/OR, explicit all/any groups,
  generated views and external blockers to concrete member outcomes/evidence.
* Review native member cycles, source/installed qualification, current input/report
  hashes and preserved ownership, planning, execution and acceptance history.
* Record scoped evidence reuse and limitations with structural checks; this
  prose-only review changes no runtime/version or earlier 90.04/gate evidence.
  Native completion and broader release qualification remain separate.

## Task 29.03 — Connected label navigation qualification

* Maintain runnable incremental-edit, compatible replacement/OR, explicit all/any,
  grouped-count and generated-view examples using the supported Python API.
* Qualify identical source/installed CLI/Python/bulk workflows, delivery blockers,
  real cooperating writers and native interrupted publication/view recovery.
* Demonstrate current classification of completed implementation preserves its
  original cycle while a newly declared milestone still awaits acceptance; keep
  ownership, planning and execution relationships unchanged.
* Document observed outcomes, regression ownership and historical-membership
  limits. Reuse valid focused evidence; no runtime/version change or full-suite,
  platform matrix, release or native gate acceptance is implied.

## Task 29.02 — Label filters, summaries and reading views

* Add explicit all/any label matching across inventory, review/rejected and
  delivery reports, retaining repeated-label OR and unrestricted empty defaults.
* Discover used labels with live/archive scope, composable filters, overlapping
  task groups and separate implementation/gate/live-unit/archive-unit counts.
  Totals precede group pagination; outside-filter blockers remain visible.
* Share CLI, supported captured Python and opt-in generated label views, with
  safe links/text, ordinary output ownership and native refresh/sync recovery.
  Keep classifications, graph, disposition and accepted history unchanged.
* Add focused acceptance and regression checks and document the boundary;
  API version 1 and development package 0.21.0 remain. Workflow qualification
  and gate/release acceptance retain their separate scope.

## Task 29.01 — Incremental label authoring

* Add edit-only `--add-labels`/`--remove-labels` and matching Python/bulk changes,
  sharing normalization and current-generation per-target set calculation.
* Reject normalized overlap, replacement/delta mixing and duplicate bulk writers;
  retain compatible replacement, empty/existing/absent no-ops, exact preview
  diffs and native retry/recovery without label metadata or schema additions.
* Preserve concurrent labels or report stale review, bind mixed model edits to
  the label base, and keep ownership, ordering, disposition and acceptance intact.
* Add focused and source/installed CLI/Python parity checks, completion support
  and documentation; update stale batch prose to the delivered bulk boundary.
  API version 1 and development package 0.21.0 remain; no release is published.

## Gate G28.1 — Supported Python API acceptance review

* Map all five members to native completion evidence, actual CLI/Python parity,
  bounded final-graph validation, explicit consent and native retry/recovery.
* Bind current source/installed workflows and focused regression ownership,
  including the competing-recovery fix, without repeating unchanged tests/builds.
* Record structural review, evidence limits and unresolved broader baseline
  findings. This documentation review changes no executable behavior or version;
  native gate completion remains separate.

## Task 28.05 — Supported Python and bulk workflows

* Maintain a public API script for heterogeneous task edits, typed prerequisites,
  delivery coverage, outside-filter blockers, ownership transfer and explicit
  acceptance correction while retaining IDs, dependencies and prior evidence.
* Qualify the same example, CLI parity, real cooperating writers and interrupted
  recovery from source and an offline sdist-built wheel without optional provider
  or UI dependencies; document focused regression ownership and evidence limits.
* Recheck native history under the writer lock when another writer finishes a
  captured pending bulk intent first. Return the retained exact result, or a
  structured stale retry after subsequent edits, instead of unpacking no result.
* Keep API version 1 and development package 0.21.0. Release publishing and the
  Group 28 acceptance decision remain separate work.

## Task 28.04 — Native heterogeneous publication

* Add supported `Project.apply` and detached `BulkResult`, requiring reviewed
  revisions and revalidating complete proposals under the native writer lock.
* Extend native transfer intent/receipts with bulk allocation and retry identity;
  retain real delivery/planning/correction children, prior evidence and unrelated
  bytes through interruption recovery. Publish one catalogue replacement.
* Keep model validation outside locks and check native authority before intent.
  Exact retries do no provider work or writes; report authoritative results with
  stale views and explicit sync recovery. True no-ops reserve nothing.
* Add focused concurrency, fault-boundary, policy, preservation and script checks.
  28.05 retains source/installed qualification; no version bump yet.

## Task 28.03 — Heterogeneous catalogue previews

* Add supported `Project.preview`/`BulkPreview` over one captured generation,
  bounded planned creates, per-item edits, sequences and native delivery intent.
* Resolve captured aliases and provisional references, reserve explicit numeric
  candidates before allocation, reject field conflicts, and inspect final-only
  graph validity through shared transfer/delivery and typed-reference machinery.
* Expose exact obligations, acceptance corrections, selection/holds, release
  effects, model-policy reports and opaque review revisions without publication.
* Share native allocation reservations and task edit spans; extend transfer impact
  to new tasks/containers while retaining ordinary writer/recovery semantics.
* Add focused contract/domain, bounds, constant-count and read-only checks plus
  documentation. Bulk publication/retries remain 28.04; no version bump yet.

## Task 28.02 — Supported Python queries and individual operations

* Add `queuetie.api` version 1 with explicit-root Projects, coherent Snapshots,
  frozen detached query/operation results and structured native errors.
* Wrap delivered task, sequence, milestone/release, planning, lifecycle and
  acceptance operations through the existing validators, locks and recovery.
  Normalize retained note retries into the uniform `already_applied` result.
* Recheck optional reviewed generations at the native writer-lock boundary,
  preserve captured query bytes/ancestry, and share semantic snapshot comparison.
  Keep native model validation outside locks with final authority checks.
* Add paired CLI/Python source and installed-wheel workflows, boundary/concurrent
  edit checks and documentation. Bulk validation/publication remains later work;
  the package version stays unchanged until complete API qualification.

## Task 28.01 — Supported Python API and bulk proposal contract

* Inventory delivered Python entrypoints and define the planned explicit-root
  facade, detached typed results, structured errors and compatibility policy.
* Specify heterogeneous planned creation, field edits, ordered sequence changes
  and native delivery proposals with bounded final-graph validation, provisional
  references, exact reconciliation consent and preserved model authority.
* Add executable protocol witnesses for fresh requests, retained retries,
  recovery and client-visible failures. Runtime implementation and release
  qualification remain with subsequent Group 28 tasks; the version is unchanged.

## Gate G31.1 — Milestone delivery acceptance review

* Map all seven required members to current native completion evidence and
  source/installed workflow qualification, including the typed legacy-gate
  correction found during integration.
* Record evidence reuse, requirement coverage and the boundary between Group 31
  integration acceptance and outstanding full-suite, platform and release work.
  This documentation review changes no executable behavior or release version.

## Task 31.05 — Connected milestone workflow qualification

* Add a shared source/installed scenario for legacy final-gate conversion,
  explicit ownership adoption, typed prerequisites, whole-unit transfers,
  withdrawal, release closure and retained acceptance through native recovery.
* Qualify the delivered scenario from an offline sdist-built wheel, with source
  input preservation and 32 retained legacy-format cases in each interpreter.
  Document reproduction, regression ownership and the later Python facade.
* Fix retained legacy final-gate replacement validation to resolve typed task,
  milestone and sequence acceptance bindings from captured definitions instead
  of comparing authored strings with gate IDs. Wrong bindings remain refused.
* Keep the runtime version unchanged for this qualification increment. Actual
  host/runtime evidence remains distinct from full-suite, platform and release
  acceptance; this task does not migrate this project's completed gates.

## Task 31.07 — Typed entity prerequisites

* Resolve explicit task completion, sequence implementation/acceptance and
  milestone/release acceptance through the existing graph, preserving typed
  intent and every distinct edge reason. Container dependents address their gate.
* Add native CLI/callable inspection and bounded prerequisite-only bulk edits,
  validating one final graph under captured revisions and the native publisher.
  Compose typed references and proposed milestone bindings in delivery transfers.
* Bind exact scope, units and transitive prerequisites to previews, correction
  impact and schema-3 native acceptance evidence. Guard completed consumers and
  stale aliases/bindings; retain legacy formats and exact completion recovery.
* Cover endpoint combinations, scope changes, CLI parity and publication recovery
  with focused source checks. The runtime version stays unchanged for this
  implementation increment; 31.05/G31.1 retain broader release qualification.

## Task 31.04 — Delivery reports and release acceptance coverage

* Add declared release commitments and explicit gate prerequisites using the
  native catalogue, graph and authoring publisher. Audit omitted acceptance
  gates, ownership ambiguity, split units and additional prerequisites without
  changing ownership or inferring version order.
* Share filtered CLI/callable delivery reports with an opt-in generated reading
  view. Keep full coverage and outside-filter blocker paths visible; distinguish
  implementation, gate/unit counts, readiness, acceptance and off-plan inventory.
* Freeze release commitments/coverage in version-2 native acceptance snapshots,
  recompute them against retained contracts, and preserve prior scope/evidence
  through correction and archival. Existing milestone snapshots remain readable.
* Add semantic release/acceptance-scope comparison, native completion candidates
  and focused domain/CLI/view checks. Typed references and broad workflow
  qualification remain 31.07 and 31.05/G31.1; no release version is changed by
  this implementation increment.

## Task 31.06 — Combined milestone reorganization

* Extend the native move/transfer proposal with exact milestone and gate edits,
  whole-unit ownership transfers and explicit legacy conversions. Validate and
  publish the final combined graph through the existing writer and receipt.
* Account for removed obligations, destination acceptance and explicit scope or
  commitment withdrawal. Preview all gate closures, sequence ordering, holds,
  selection and affected completed claims; require exact companion decisions.
* Retain native planning/lifecycle children, completion evidence and frozen
  acceptance. Add version-2 transfer receipts/composition records while retaining
  existing state schemas and ordinary/compound transfer recovery behavior.
* Document the shared callable and native JSON request. Focused source checks
  cover stale reviews, exact/concurrent retries, interruptions and compatibility;
  broader qualification remains with 31.05/G31.1. No release version is changed
  by this implementation increment.

## Task 31.03 — Frozen milestone acceptance and corrections

* [Scoped acceptance](docs/MILESTONE-ACCEPTANCE.md) now freezes the exact members,
  unit membership, relevant sequence order, expanded prerequisites, contract text
  and completion evidence in the native journal. The cycle ledger retains its
  digest; the existing evidence-first receipt reconstructs and recovers the claim.
* Added `done --expected-acceptance` and matching callable/preview operands.
  Stale scope or prerequisite evidence refuses the request; exact and concurrent
  retries retain one cycle. Direct and sequence selectors require the gate's
  own nonblank evidence. Legacy records keep unknown provenance.
* Milestone inspection distinguishes pending, accepted, stale and unknown scope;
  task history retains every snapshot through reopening, withdrawal and retirement.
  Ordinary authoring and sequence-transfer impact require explicit correction of
  affected claims, including through pending intermediates. Labels, display titles
  and reordered unordered member lists leave acceptance intact.
* Added focused native/CLI, correction, compatibility and interruption coverage.
  Scoped reference validation shares the existing single scan of journal records,
  preserving the bounded legacy-history check verified by journal-index tests.
  Compound reorganization, release reporting, typed references and broader
  qualification remain with their subsequent Group 31 tasks.

## Task 31.02 — Native milestones and ownership foundation

* Added [milestone authoring](docs/MILESTONES.md) through native add/edit/status
  selectors and shared callable operations, with one catalogue definition,
  read-only previews, revision guards and ordinary publication safeguards.
* Scoped gates derive unordered member edges and preserve explicit/sequence
  prerequisites. Conversion is explicit and requires retained acceptance
  obligations; legacy groups keep their existing behavior. Complete joint units,
  pending-owner uniqueness, active work and completed claims remain validated.
* Added off/report/required prospective ownership policy over the configured
  catalogue, native coverage inspection/check diagnostics and atomic planned
  creation with `--in-milestone`. Historical exemptions and off-plan capture stay
  intact. Existing schemas 2–9 and retained evidence remain readable.
* Retained parser-derived flag discovery when adding milestone completion;
  conditional value/selector completion and authored human output remain safe.
  Acceptance snapshots, compound reorganization and richer release work retain
  their later task owners; this foundation does not qualify a full release.

## Task 31.01 — Milestone and release contract

* Defined [milestone ownership and acceptance](docs/MILESTONE-CONTRACT.md),
  with [worked examples](docs/MILESTONE-EXAMPLES.md) for independent work,
  complete joint units, prospective adoption, historical completions, typed
  prerequisites, explicit legacy-gate conversion and releases requiring earlier
  acceptance. This is a design contract; runtime authoring and acceptance remain
  subsequent Group 31 work. Existing catalogue/state/journal formats retain their
  meaning, including schemas 2–9 and compact planning evidence.
* Corrected the format guide's stale supported-state range and documented the
  already implemented schema-9 transfer fields and their existing guides.

## Gate G27.1 — Rejected items accepted

* [G27.1 acceptance](docs/REJECTED-ACCEPTANCE.md) maps 27.01–27.05 to their
  contracts and 92 runtime cases. `scripts/check_rejected_items.py` binds that
  map to a complete recorded suite, and the gate also verifies the extracted
  bundle.

## Task 27.05 — Lifecycle qualification and guide

* New [lifecycle guide](docs/PLANNING-LIFECYCLE.md) that walks one project
  through planned moves, withdrawal to review, rejection, reconsideration, fresh
  placement and completion.
* One connected scenario qualifies the whole lifecycle from source, guarded
  source, launchers and an offline wheel. It uses a real killed writer, a real
  lock barrier and an all-planned differential.
* A requirement map with `scripts/check_planning_lifecycle.py` binds each
  acceptance clause to exact tests and a complete recorded suite. See the
  [qualification record](docs/PLANNING-LIFECYCLE-QUALIFICATION.md).
* The human `status` summary again lists the rejected inventory command
  (`status --disposition rejected --state pending --state done`) next to the
  rejected register hint. 27.03 had replaced that line, breaking existing
  inspection assertions.

## Task 27.04 — Rejected decisions across lifecycle and interchange

* Verified and documented that a rejection is kept across ordinary edits,
  notes, removal and restore (with the reason current at each removal), clones,
  held snapshots and catalogue-only adoption, without planning the item, reusing
  its identity or inventing history. `compare` keeps disposition changes apart
  from completion and prose. Rejecting completed work keeps its journal entry and
  needs an explicit `--reopen`. `check` and recovery refuse mismatched or
  rewritten decisions. See [rejected authoring](docs/REJECTED-AUTHORING.md#edits-archives-comparisons-and-recovery).

## Task 27.03 — Rejected decision register

* `queuetie status --rejected` pages through live rejected features with their
  current reason, rejection count and every retained decision (rejections,
  reconsiderations, amendments), oldest first. It composes with the inventory
  filters, pagination and `--id`, keeps archives separate, and never presents
  rejected work as review, pending implementation or delivery. JSON adds
  `inventory_scope: "live-rejected"`, `rejected_count`, and per-row `rejection`
  and `decision_history`.

## Task 27.02 — Reconsider rejected features

* `queuetie disposition ID --to unplanned|planned` now reconsiders a rejected
  feature explicitly: to unplanned review with no delivery commitment, or to
  planned as a fresh commitment with explicit placement and all ordinary checks.
  Earlier rejection reasons stay in the planning history; reports name each prior
  rejection in a new `reconsideration` list. Restore, reopen, notes, edits and
  inspection never reconsider, and stale holds, selections, positions and
  completion claims are not revived.

## 0.21.0 — Native model overrides and provider plugins

Feature release (task 23.04) of the native model/provider system: optional
per-task model overrides, the public provider SDK with bounded workers, provider
discovery/trust/configuration, model CLI commands, and five bundled offline
providers (Codex, Claude, Grok, Kimi, DeepSeek), together with planning
dispositions, sequence moves, unplanned/rejected items and the work recorded
below since 0.20.1. Version chosen as a minor bump for a feature release.
Tested artifacts, provider revisions and limitations are in the
[release summary](docs/RELEASE-0.21.0.md).

* macOS fixes found by the release qualification: provider worker cleanup treats
  an exited or exiting process group (`EPERM` on macOS) as gone instead of a
  cleanup failure, which had misreported correctly classified worker outcomes as
  `worker_terminated`; tests compare canonical paths and interpreter locations,
  emulate non-UTF-8 file names that APFS cannot store, decode compacted state
  before comparing events, and use a portable no-op editor.
* Release builds run under `umask 022` with Git-recorded file modes; a restrictive
  umask had made 286 working-tree files owner-only and produced owner-only wheel
  members. The harness now honors a command's own `--timeout` for long corpus
  checks instead of a fixed 90 seconds.
* Fix lost provider-trust updates on macOS: creating the store's lock file could
  fail with `ENOENT` while another process created it, and the writer then
  continued without the lock, so concurrent approvals could silently overwrite
  each other (11 of 30 racing rounds). Writers now retry lock creation and never
  write unlocked; persistent failure is `trust_lock_unavailable`.
* `scripts/test.py` and `verify_bundle.py` restore an inherited ignored SIGINT
  (a detached `cmd &` launch), which otherwise made interrupt tests fail falsely;
  test reports record `restored_ignored_sigint`.
* `verify_bundle.py` defaults to a six-hour suite bound; the former 30 minutes
  stopped the complete extracted suite after 492 passing cases.

## Task 35.03 — Routine, integration and release test scopes

* `tests/scopes.json` assigns every test module one tier; `scripts/test.py
  --scope routine|integration|release` selects cumulatively and records the
  selection, exclusions, coverage limits and manifest hash. Routine/integration
  reports are labelled `scope:<name>` and rejected as complete-suite evidence. New,
  removed or misclassified modules stop scoped runs; unfiltered discovery and
  `--scope release` remain complete.
* Case rows carry monotonic `seconds`/`setup_seconds`, reports add
  `module_timings`; `--progress`, `--heartbeat` and `--hang-timeout` make slow
  setup and stalls visible, and interrupts publish completed cases. Consumers
  (`verify_platform`, planning-foundation checks) accept only these numeric
  extensions. `run_qualification.py` progress lists running modules and module
  seconds while the run continues.
* `test_model_release_matrix` runs in about half the time on the same host by not
  copying retained `verification/` evidence and reusing one derivation for
  value-only mutations.
* Fixture path-identity fixes for macOS temporary roots in shared managed-file
  helpers, scenario drivers and the planning evidence checkers.

## Task 35.04 — Release-matrix freshness separated from checker regressions

* `test_model_release_matrix.py` regressions mutate a plan freshly derived from
  the checkout, so each control reaches its intended invariant and asserts the
  specific stale section, even when the retained matrix is stale. Previously six
  failures and three errors stopped at the stale `source_identity`, and several
  negative cases passed only because staleness raised first.
* The explicit release audit names every stale section with changed, added or
  removed files/rows (bounded) and how to refresh.
* `--refresh-candidate PATH` writes a reviewable planned-only candidate to a new
  file; it never replaces the retained matrix or a report. `docs/RELEASING.md`
  documents the 23.04 refresh after final inputs settle. The retained matrix is
  unchanged.

## Task 35.02 — Portable temporary paths on macOS

* User configuration, the trust store and directory policies follow only
  host-managed ancestor aliases: root-owned links in root-owned, non-writable
  directories such as macOS `/var`, `/tmp` and `/etc`. Other ancestor symlinks
  are still refused. Previously the default macOS temporary root failed as
  `configuration_unreadable_or_unsafe` or an unsafe trust directory.
* Project containment for user configuration and the trust store now compares
  canonical paths; an aliased spelling inside the project is still refused.
* Fixtures compare canonical identities (`tests/path_fixtures.py`), the model
  CLI workflow guard and `verify_model_cli.py` compare canonical paths and
  prefixes, and the release-matrix sdist extraction check compares canonical
  roots. Qualification reports record the temporary root and policy used.
* The demo provider fixture accepts the macOS-injected
  `__CF_USER_TEXT_ENCODING` variable.

## Task 35.01 — Bounded qualification admission

* `check_model_integration.py` and `verify_five_provider_lifecycle.py` compare
  canonical source and output paths through a shared `outside_source` helper.
  Outputs at the source, under it or reached through a symlink or macOS
  `/var`/`/private/var` alias are refused before any snapshot, startup probe,
  discovery or execution. Previously a resolved output escaped an unresolved
  source and a negative test launched the real G22.1 suite recursively.
* A running G22.1 qualification marks its scope in the child environment; a
  nested start of the same scope is refused. Enclosing scopes are retained.
* Admission tests replace snapshot, startup, discovery and execution with
  sentinels, so a bypassed admission check is a bounded failure, and they
  exercise the unresolved default temporary spelling and symlink aliases.

## Task 34.01 — Codex reasoning efforts from Codex evidence

* Accept supported Codex client efforts such as
  `{"model":"gpt-6-astra","model_reasoning_effort":"ultra"}`, which the
  2026-09-26 table rejected because it treated the API model's effort list as
  the complete Codex contract. The exact requested effort is kept: never
  clamped to `max`, never a different model.
* Replace the bundled table with revision `codex-capabilities-2026-10-17.1`
  (schema 2). Each row separates API `reasoning.effort` evidence, Codex client
  evidence and documented Codex incompatibilities. Add exact `gpt-6.1-sol`.
  API-level values outside an API list stay unsupported; Luna `ultra` is
  documented as unsupported; efforts on API-only rows that are neither listed
  nor excluded are now unverified warnings.
* Refresh the dated source record (2026-10-17), including a review-time
  observation of the Codex CLI 0.163.0 bundled catalogue. Validation stays
  offline and deterministic. Plugin version 1.0.0 and description schema v1
  are unchanged.

## Compact repeated planning evidence

* Share repeated ordered planning-evidence lists within each state file, including
  gate-scope deltas, without changing expanded event semantics or public reports.
* Read existing expanded JSON without side effects; compact on native writes and
  explicit sync after ordinary pending-operation recovery. Preserve task/journal
  content, selection history, request identities and receipt validation.
* Cover nine-gate promotion storage size, exact retries, old-state preservation,
  interrupted standalone/compound publication and invalid-receipt refusal.

## Task 23.01 — frozen model-provider release acceptance matrix

Add a [requirement-to-check release plan](docs/MODEL-RELEASE-MATRIX.md), exact
provider knowledge/artifact/configuration pins and read-only preceding-gate
receipt validation. The auditor rejects omissions, stale identities, empty or
substituted owners and passing claims embedded in a plan. Negative controls and
maintained source/installed documentation checks remain executable. No runtime,
provider grammar, dependency/version, protected tracker or later platform/release
status is changed.

## Gate G22.1 — integrated native-model and five-provider verification

* Add a [focused gate runner](docs/MODEL-INTEGRATION-ACCEPTANCE.md) connecting
  all six integration members to real distribution, corpus, lifecycle, offline,
  bounded-work and documented-command owners, without repeated shared suites.
* Preserve exact test inventories, per-case/member outcomes, installation receipts,
  source identities and the supplied-root generated-view check. Reject missing,
  duplicate, skipped or inconsistent evidence; retain failures and interruptions.
* Probe real interpreter startup before qualification and diagnose shadowed test
  hooks with a clean-environment remedy, without removing host hooks or weakening
  the lifecycle, concurrency or bounded-work guards.
* Keep frozen provider resources, runtime/dependency versions and protected tracker
  state unchanged. No live service, other platform or later release acceptance
  is inferred from this local gate.

## Task 22.06 — native model user, author and executor documentation

Start with the [user/executor guide](docs/NATIVE-MODELS.md),
[provider-author workflow](docs/PROVIDER-AUTHORING.md) and
[capability/test crosswalk](docs/MODEL-COVERAGE.md).

* Reconcile stale pre-integration claims across the README, format, CLI, product,
  lifecycle, discovery, configuration, trust and SDK guides. Document all five
  frozen grammars/schemas, offline scope, exact requests, typed outcomes, policies,
  provenance, bounds and wrong-environment diagnosis without extending vendor facts.
* Add verbatim executable user and provider-author workflows, a non-executing
  fail-closed executor hand-off example and a maintained capability-to-task/test
  crosswalk. Exercise source and isolated sdist-built installed CLI paths, including
  the two independently approved teaching grammars and expected policy failures.
* Retain the narrow local-validation plugin exception only: no workflow scripting,
  model execution, credential handling, old-0.20.1-reader promise, dependency or
  package-version change. G22.1, group 23 and unrelated platform work retain their
  separate acceptance; task ledgers and configuration are not changed here.

## Gate G20.1 — Kimi provider acceptance (0.20.1 development snapshot)

* Add a member-by-member acceptance crosswalk for the frozen grammar, functional
  bundled plugin and source/fresh-reused-wrapper/installed-wheel workflows,
  including the separate supplied-root generated-view requirement.
* Bind integrated launch receipts to the requested mode, observed interpreter
  and prefix, and mode-specific wrapper/source-isolation flags. Add negative
  controls using altered records from real execution.
* Preserve the captured capability revision, literal corpus, runtime plugin,
  dependency versions and protected tracker state. Local offline qualification
  does not establish live service access or complete other provider/platform gates.

## Task 20.01 — Kimi grammar and capability fixtures (0.20.1 development snapshot)

* Specify strict bare/object model requests, explicit product/API surfaces,
  model-dependent effort/thinking/history controls and omission-versus-default
  behavior, with no alias expansion or silent compatibility repair.
* Pin an October 5, 2026 primary-source review, preserving contradictory partial
  K2.7 guidance, incomplete surface knowledge and symbolic Code routing as
  diagnostic uncertainty rather than service facts.
* Add a closed v1 JSON description schema, a test-only offline interpreter and
  378 literal cases with provenance, positive descriptions and typed refusals.
  Runtime provider work (20.02), installed workflows (20.03), G20.1 and unrelated
  gates remain separate; no package version or dependency change.

## Task 27.01 — explicit rejection authoring (0.20.1 development snapshot)

* Expose planned/unplanned rejection through `disposition --to rejected`, with
  mandatory reasons, named delivery reconciliation, exact retries and amendments.
* Add native rejected creation through `add --disposition rejected`, preserving
  definition/history and reusing validated recoverable off-plan creation recipes.
* Add explicitly requested bounded reason editors with private retained drafts,
  unlocked editing and whole-managed-generation freshness checks; keep reason
  files/inline text bounded and providers outside rejection transitions.
* Extend help/completion and document the unchanged completion/forecast boundary.
  Qualify real publication loss/concurrency and source/launcher/offline-wheel CLI
  workflows. Public reconsideration, G27.1 and platform/release gates remain open.

## Gate G26.1 — unplanned intake acceptance (0.20.1 development snapshot)

* Accept 26.01–26.05 with exact per-area runtime ownership, native fixture files,
  contract headings and all member source/fresh-reused-launcher/offline-wheel cases.
* Add a maintained acceptance checker that binds the entire recorded regression
  to its frozen inputs, module outcomes and logs; static map validation is not
  execution evidence and checker/contract witnesses cannot substitute for runtime.
* Add negative evidence and coverage controls; preserve inherited runtime code,
  tests, fixtures, task identities, journal and prior decision/completion history.
* Update current delivery documentation without rewriting historical gate scope.
  Only G26.1 closes here; sequence-27 rejection and unrelated platform/release
  gates remain separate. No dependency, public verb or package version changes.

## Task 26.05 — connected unplanned qualification (0.20.1 development snapshot)

* Connect capture, persistent review, explicit batch commitment, atomic transfer,
  interrupted withdrawal and later fresh commitment in one actual CLI workflow.
* Differentially compare all-planned and mixed inventories across scheduling,
  joint units, optional scope, selection, planned deferrals, expiry and real gate
  completion. Keep historical snapshots separate from current commitments.
* Exercise the workflow through source, fresh/reused launchers and a verified
  source-distribution-built offline wheel, including provider-import/discovery
  positive controls around every workflow command in source and wheel modes.
* Retain complete command output, refusals, killed-process recovery, frozen inputs
  and a reproducible workflow recorder. No runtime verb, dependency or version
  change; gate G26.1 and sequence-27 rejection authoring remain separate.

## Task 26.04 — unplanned lifecycle preservation (0.20.1 development snapshot)

* Bind new removal receipts to retained planning/note/execution history, configured
  paths and unchanged managed inputs, in addition to exact archived definitions.
  Refuse changed recovery inputs without overwriting them; retain exact legacy
  receipt compatibility without claiming missing provenance can be verified.
* Qualify authoring and stale drafts, dormant selections/waits, completion/reopen,
  repeated retirement/restoration, aliases, closed gates, native raw models,
  CRLFs, file modes and custom paths without implicit delivery commitment.
* Verify coherent complete-project clones and catalogue-only adoption, captured
  historical snapshots and read-only comparisons without invented evidence.
* Add real killed/competing-writer and publication-boundary coverage plus connected
  source, fresh/reused launcher and offline-sdist-built-wheel lifecycle workflows.
  Keep inherited tests intact, version 0.20.1 and later acceptance scope open.

## Task 26.03 — live unplanned review (0.20.1 development snapshot)

* Add `status --review` and `Tracker.review()` for a bounded, filterable live
  unplanned inventory, excluding archives and retaining raw metadata, independent
  completion state and captured history without provider execution.
* Add explicit paged review `--id` output while preserving delivery-only `next`
  and `plan` streams; distinguish empty pages, empty projects, archive-only state,
  completed planned work and retained off-plan work in human output.
* Add an optional full `review` reading view with native output ownership,
  snapshot, mode and publication safeguards. Group review by organization, never
  implementation sequence, and expose it from TODO and pending reading views.
* Cover large inventories, filters, notes, explicit entry/exit, stale captured
  snapshots, dormant waits, read-only files, no-provider controls, quiet pipes,
  static completion, source/fresh-reused-launcher/offline-wheel workflows.


## Task 26.02 — explicit planned/unplanned commitments (0.20.1 development snapshot)

- Expose canonical `disposition` and Python `disposition_tasks` over the common
  planning proposal, history, graph validation and recoverable writer.
- Require explicit ordered targets, exact cleanup/gate/reopen consent and fresh
  group or sequence placement; share the transfer membership algebra.
- Add bounded file/stdin rationale, safe previews, affected-input revisions,
  keyed retries, no-ops/amendments and parser-derived shell completion.
- Preserve identities, raw models, descriptions, notes and successful cycles;
  never restore earlier selection/deferral/membership or manufacture completion.
- Exercise real publication faults, killed/competing writers and connected
  source/launcher/offline-sdist-wheel workflows alongside every inherited test.
- Keep advisory `plan`, version 0.20.1 and separate rejection/reconsideration scope.

## Task 26.01 — native unplanned capture (0.20.1 development snapshot)

- Add explicit unplanned creation through the public CLI and Python API while
  preserving ordinary planned defaults, stable allocation and descriptive fields.
- Record one native creation decision through a typed recoverable planning
  intent, with no transient planned membership, reopened gate or completion claim.
- Keep captured work outside delivery recommendations and gate obligations,
  including closed numeric groups, parents, aliases and optional overrides.
- Bound unplanned descriptions, reason sources and editor results; retain strict
  stream/error contracts, raw model requests and explicit validation policy.
- Preserve unplanned metadata/history through ordinary editing and existing
  adoption/comparison paths. Add source/launcher/offline-wheel and recovery
  coverage, with full inherited-plus-new regression before native completion.
- Keep package version 0.20.1; later public commitment and rejection workflows
  remain owned by their existing tasks.

## Gate G25.1 — atomic sequence-move acceptance (0.20.1 development snapshot)

- Accept the complete 25.01–25.06 transfer contract, membership engine, graph
  checks, explicit associated actions, public CLI/API and recovery qualification.
- Maintain a checked requirement/fixture/runtime-test map and fail-closed evidence
  validation. Static contract checks remain distinct from actual passing tests.
- Preserve all inherited tests and native completion/decision history; record a
  fresh complete regression and verify the exact source/test download.
- Close the sequence through the ordinary Queuetie gate completion operation.
  Standalone planning/rejection workflows and unrelated release/platform gates
  retain their own tasks. Package version remains 0.20.1.

## Task 25.06 — end-to-end sequence-move qualification (0.20.1 development snapshot)

- Add one connected mixed-state workflow through real source, fresh/reused
  launcher and offline sdist-built-wheel commands, covering transfer, attachment,
  detachment, reordering, ordered batches and explicit lifecycle/gate actions.
- Check identity, aliases, notes, requested model metadata, completion and
  decision history, dependencies, units and generated views across the workflow.
- Exercise process termination and competing recovery attempts against durable
  compound publication, while retaining the existing write-boundary, freshness,
  reader/writer and legacy sequence regression assertions.
- Retain complete per-case test outcomes, input preservation and fresh archive
  verification. Record completion through the native tracker only after the
  complete inherited-plus-new suite passes. Version remains 0.20.1; G25.1 and
  later standalone planning-workflow gates remain separate tasks.

## Task 25.05 — public atomic move commands and adapters (0.20.1 development snapshot)

- Expose canonical `move` and Python `move_tasks` through the composed writer,
  with exact ordered targets/aliases, explicit source assertions and insertion
  positions, and bounded complete JSON input from a file or stdin.
- Preserve the version-1 envelope and typed errors; return old/new memberships,
  gate effects, exact companion consent, safe complete human previews and
  explicit current-proposal versus retained-receipt evidence.
- Capture input once before locking, recheck project/output bindings at the
  writer boundary, and retain true no-op, exact retry and durable recovery rules.
- Bind managed editor drafts to local membership generations, including an
  away-and-back move, while allowing unrelated edits to finish independently.
- Add parser-derived safe Bash completion and actual source, fresh/reused-wrapper
  and sdist-built-wheel command scenarios for success and applicable typed
  failures. Legacy sequence editing and advisory plan retain their contracts.
- Keep version 0.20.1; sequence-wide qualification and G25.1 acceptance remain
  separate later work.

## Task 25.03 — complete transfer graph and delivery-claim analysis (0.20.1 development snapshot)

- Validate the complete post-transfer graph, preserving raw dependencies and
  group/parent identity; expose typed cycle witnesses rather than classifying
  errors by their message text.
- Report exact changed gate contexts, numeric obligations, completion-prefix
  corrections, downstream completion paths and selection effects after the
  hypothetical corrections. Retain historical closure and completion records.
- Validate exact named consent and a reopening rationale without silently
  publishing unsupported lifecycle changes. Compound publication remains 25.04.
- Bind affected gate and completion definitions in new reviews while preserving
  independent edits, exact older receipt retries and verified 25.02 recovery.
- Exercise real parsed contract cases, adversarial graph/freshness cases and
  source, fresh/reused launcher and offline installed-wheel scenarios. Version
  remains 0.20.1; public transfer adapters and final acceptance stay open.

## Task 25.02 — ordinary atomic transfer engine (0.20.1 development snapshot)

- Publish ordered multi-source moves, attachments, detachments and reorders in
  one validated TASKS replacement, preserving task identities and unrelated bytes.
- Add detached previews, affected-input revision tokens, true no-op behavior,
  keyed retry receipts, and semantic recovery through explicit retry or sync.
- Introduce lazy state schema 9 for transfer intents/history and local generation
  invalidation, preserving older readers' input forms and existing history.
- Exercise write boundaries, real cooperating reader/writer processes, CRLF,
  Unicode, custom paths, modes, generated views and isolated installed workflows.
- Fail closed on needed gate/lifecycle/planning companion actions. Detailed action
  composition and public command/API adapters remain 25.03–25.05; no move CLI
  or complete sequence-move acceptance is claimed. Version stays 0.20.1.

## Task 25.01 — atomic sequence-transfer contract (0.20.1 development snapshot)

- Specify explicit source membership, destination and insertion position for
  move, reorder, attach, detach and deterministic ordered batches.
- Define identity-preserving proposals, omitted/empty inputs, no-ops, revision
  checks, receipt-backed retries and stable error families with precise reasons.
- Define sequence-induced gate effects independently of unchanged numeric group
  and parent identity. Require named acknowledgements, completed-claim reopening,
  selection/hold reconciliation and deliberate planning for off-plan re-entry.
- Add independently expected contract fixtures and a test-only proposal model;
  retain inherited runtime, tests, fixtures and accepted foundation evidence.
  Runtime transfer publication and public commands remain 25.02–25.06. Package
  version stays 0.20.1.

## Gate G24.1 — planning-state foundation acceptance (0.20.1 development snapshot)

- Record acceptance and regression ownership for all six planning-state
  foundation members, using the maintained checked map and actual execution.
- Qualify the complete current regression, source/wrapper/installed scenarios,
  strict native checks and final extracted archive while retaining earlier
  focused evidence, identities, decisions and successful completion cycles.
- Complete only the foundation acceptance gate through queuetie after evidence
  passes. Public sequence moves, unplanned intake, rejection/reconsideration
  and unexecuted platform/release gates remain separately tracked.
- Preserve production runtime, inherited tests and fixtures, prior verification
  records and package version 0.20.1.

## Task 24.06 — planning-state foundation qualification (0.20.1 development snapshot)

- Add a checked contract/fixture map covering 24.01–24.05 and connect exact
  maintained test identities to actual complete passing execution evidence.
  Distinguish future authoring/creation specification witnesses from implemented
  runtime behavior.
- Add one mixed planned/unplanned/rejected workflow combining closed-gate
  correction, adversarial dependencies, explicit reconciliation, retained
  completion history, snapshots, previews and revision boundaries. Exercise it
  through source, fresh/reused wrapper and an isolated sdist-built wheel with
  positive provider-free controls.
- Add real process barriers around planning publication and reader capture,
  including interrupted publication and derived-view repair. Reuse existing
  corruption, retry, all-planned and detailed fault-injection coverage.
- Bind source qualification and exact extracted-package checks to the verified
  baseline, preserved inherited tests/evidence and recorded runtime limitations.
  Gate G24.1 and later public workflows remain separate. Version stays 0.20.1.

## Task 24.05 — planning inspections and decision inventories (0.20.1 development snapshot)

- Expose planning disposition independently from lifecycle, blocking, optional
  authorization and current delivery membership in task, context, tree, sequence
  and dependency inspections. Preserve raw metadata and organizational identity.
- Add repeatable disposition and direct-parent inventory filters, composed with
  labels, provider identifiers and existing filters. Preserve deterministic
  ordering, detached rows and full live/archive counts before pagination.
- Show all three live disposition counts and persistent unplanned review in
  normal overviews and generated pending views, with a separate discoverable
  rejected-decision register. Off-plan records never enter delivery projections.
- Expose retained decision reasons, amendments and reconsideration history with
  actual provenance; distinguish captured historical state from unknown state
  without projecting present values into old events.
- Extend semantic comparison with disposition-bearing definition differences
  while preserving empty comparison and exit-status semantics.
- Add source, wrapper, installed-wheel, historical, composed-filter and rendering
  regression coverage. Foundation qualification remains 24.06/G24.1 and public
  authoring remains sequences 26/27. Version stays 0.20.1.

## Task 24.04 — planned implementation scope (0.20.1 development snapshot)

- Exclude unplanned and rejected identities from forecasts, ready units, current
  execution focus, strict next/select, ID-only recommendations and deferred
  fallback, independently of optional policy, priority and elapsed waits.
- Use one effective graph builder for supported state schemas. Keep off-plan
  raw relationships dormant, reject planned prerequisites on off-plan targets,
  reject mixed live units and retained off-plan sequence membership, and retain
  planned-only group gate scope without automatic acceptance.
- Guard direct completion, deferral, editor and sequence authoring paths; make
  dependency hypotheses and implementation completion suggestions respect the
  same commitment boundary. Preserve ordinary inspection and captured history.
- Distinguish no planned implementation work from delivered work, retain visible
  review/rejection identities, and preserve all-planned output contracts.
- Add differential, source/wrapper/installed and scheduling regression coverage.
  Full disposition inspection/filter integration remains task 24.05; public
  authoring workflows remain sequences 26/27. Version stays 0.20.1.

## Task 24.03 — auditable planning transitions (0.20.1 development snapshot)

- Add a shared provider-free Python proposal/publication API for all six
  disposition changes, reason amendments, true no-ops and explicit retry keys.
- Require exact selection, stored-hold, sequence-detach, gate-scope and reopen
  actions; preserve unit identity, explicit dependencies, prior reasons and
  successful completion evidence. Re-entry requires fresh placement.
- Store strictly validated schema-8 decision events and localized recovery
  intents; revalidate complete proposals at publication/recovery and bind retry
  keys to current decision and completion context. No planning write targets DONE.
- Add production fixture adapters, stale/concurrent request tests, corruption and
  publication-boundary tests, plus a shared installed-wheel scenario.
- Public authoring/creation workflows, comprehensive recommendation exclusions and
  full disposition reporting remain their separately tracked tasks. Version stays
  0.20.1; no provider execution or automatic task/gate completion is introduced.


## Task 24.02 — native planning-disposition storage (0.20.1 development snapshot)

- Validate one optional TASKS `disposition` field with exact planned/unplanned/
  rejected values; legacy absence means planned and canonical authored metadata
  omits that default. Reject malformed/duplicate/unknown/competing representations.
- Preserve task identity, Unicode/CRLF, permissions, model requests, notes and
  completion cycles through ordinary edits, snapshots, removal and restoration.
  Read captured history from its archived definition rather than a live value.
- Treat distinct dispositions as metadata in comparison/proposals and include
  them in model-publication revision guards; missing/explicit planned compare
  equally. Existing byte-bound editor protection remains strict.
- Add storage, lifecycle, recovery, provider-free, revision and shared source/
  wrapper/installed-wheel regressions. No decision event schema, reconciled
  transition command, scheduling projection or full reporting/filter expansion
  is implemented by this storage-only increment.

## Task 24.01 — planning-disposition specification (0.20.1 development snapshot)

- Specify separate planned/unplanned/rejected commitment state, reversible
  transition/reason/history rules, direct off-plan creation and safe no-op retries.
- Define native metadata authority, reserved state evolution, explicit gate/unit/
  dependency/completed-cycle reconciliation, future nonconflicting CLI syntax and
  truthful review/decision versus implementation reporting.
- Add executable contract/storage/syntax/report witnesses and independent
  preservation/retry invariants. They are test-only; no runtime feature, provider,
  scheduler, default behavior or state-schema change is enabled in this increment.


## Gate G17.1 — first-party Codex provider acceptance

- Add a three-member acceptance crosswalk for the frozen grammar/fixtures,
  functional bundled provider and source/wrapper/installed-use qualification.
- Rerun the complete application suite and maintained three-mode Codex workflow;
  bind per-case, command, worker, package-data and installation evidence to the
  unchanged implementation. Reuse scoped historical evidence without relabeling
  it as fresh execution or a live capabilities review.
- Add a read-only gate-evidence reviewer with positive and deliberate-corruption
  controls. Preview and complete only G17.1 through queuetie after checks pass.
- Preserve production code, all inherited tests/fixtures/scripts and historical
  evidence. No runtime, scheduling, provider semantics or version change. Other
  provider sequences and unexecuted platform gates remain open.

## Task 17.03 — Codex examples, errors and installed-use qualification

- Add one 81-command workflow for the documented valid/invalid examples,
  standalone and task-bound interpretation, raw text, strict rejection, provider
  configuration, bundled/external candidate selection, pinned approval/revocation
  and provider-free ordinary tracking.
- Reuse installation qualification for source, fresh/reused wrapper and an
  isolated wheel built from a verified source distribution. Run all 238 direct
  SDK fixtures and 223 public cases twice per mode, with full-value comparisons,
  packaged-data checks, package origins and positive offline audit controls.
- Maintain source/wrapper regression and installed-distribution acceptance,
  including negative checks against real execution receipts. Record setup and
  command output rather than inferring success from phase labels or hashes alone.
- Document runnable syntax, warnings versus strict policy, explicit root/trust
  behavior and finite local/platform limitations. Preserve the frozen 17.01
  corpus and all 17.02 production bytes; no runtime, scheduling or version change.
  G17.1 and unexecuted platform gates remain open.

## Task 17.02 — bundled offline Codex validation and description

- Implement the supported `plugin` export: API 1, implementation 1.0.0,
  `queuetie.codex.model.v1`, grammar help, examples and non-secret configuration.
- Parse the frozen 17.01 grammar once, preserving raw requests and separating
  requested values, omissions, documented defaults and uncertain capabilities.
  Keep invalid specifications, invalid configuration and plugin defects distinct.
- Ship the bounded revisioned capability table, description schema and source
  record as declared artifact dependencies in source, source distributions and
  wheels. Read captured loader bytes, pin the reviewed table's digest, and never
  infer capabilities from model-name substrings or refresh through a service.
- Add independent direct corpus, public conformance and real-worker tests,
  controlled offline import/parse checks, data-integrity checks and an installed
  wheel smoke check. Preserve inherited case identities; adapt empty-inventory
  and positional-provider fixtures for the first genuine bundled provider.
- No vendor CLI/SDK dependency, account lookup, automatic approval, client-state
  inference, model execution, scheduling change or package-version bump.
  Comprehensive provider workflows remain task 17.03; platform gates stay open.

## Task 17.01 — Codex grammar, capability scope and executable fixtures

- Specify the plugin-owned bare/strict-JSON model language and the documented
  model reasoning/summary/verbosity subset; reject duplicates, unknown keys,
  wrong types and unsupported reviewed model/effort combinations.
- Preserve exact raw text and explicit options, separating omissions and
  descriptive API defaults from unresolved effective Codex settings.
- Add a dated primary-source review, bounded revisioned exact-identity table,
  unknown/partial-capability policy, closed description schema and reusable
  positive/negative fixtures with an independent test-only reference.
- Retain all inherited runtime and test behavior. Task 17.02 owns the bundled
  production plugin and worker validation; downstream/platform gates stay open.
  No credentials, client-state inference, live model calls or version bump.

## Gate G16.1 — model validation and description CLI acceptance

- Added the eight-member acceptance crosswalk and current gate evidence for
  authoring policies, raw/resolved inspection, standalone description, catalogue
  checks, safe presentation/completion, typed stream/exit contracts and stale
  publication rejection with workers outside the writer lock.
- Qualify the unchanged implementation with the complete maintained suite and
  continuous source, fresh/reused-wrapper and verified-sdist-built-wheel workflow;
  retain real failure-path, source-identity and installation receipts.
- Complete only G16.1 through native queuetie after review and generated/evidence
  checks. Preserve runtime, tests, fixtures, maintained scripts, previous evidence
  and downstream work. No new API, provider semantics, scheduling change or
  version bump; unexecuted platform and first-party provider gates remain open.



## Task 16.08 — end-to-end model CLI qualification

- Added one reusable continuous 103-command workflow spanning standalone
  description, discovery/trust, model authoring policies, raw/resolved inspection,
  catalogue-wide checks, publication conflicts and provider-free ordinary work.
- Added `scripts/verify_model_cli.py` to qualify source, fresh/reused wrapper and
  isolated sdist-built wheel with audited local execution, credential-free
  environments, offline installs, exact input/origin checks and retained failures.
- Added focused full-command and evidence-validation regressions; retained all
  inherited tests and extended the installed-wheel acceptance scenario.
- No runtime contract, scheduling behavior, provider semantics or version change.
  Group/platform gates are separate from this focused qualification.

## Task 16.07 development snapshot (package version remains 0.20.1)

- Carry immutable host-only validation receipts from unlocked authoring into the
  final publication boundary; recheck the exact proposal and current generation.
- Recheck captured user/project configuration, requested/canonical discovery
  bindings, candidate selection, code/dependency closure, and authorization tokens.
  Metadata-only checks include negative selection results and fail closed on change.
- Reject stale inputs once with conflict and publication=not-started, retaining
  the original complete validation report; no implicit revalidation or approval.
- Keep workers and user hooks outside the writer lock. Preserve independent field
  edits, batches, automatic candidate conflicts, editor drafts, preview/no-op
  behavior, interruption, existing per-file CAS, durability and recovery boundaries.
- Add focused barrier/adversarial regressions and a real CLI concurrency scenario
  shared by source, fresh/reused wrapper and the sdist-built installed wheel.
  Subsequent acceptance and unexecuted platform gates remain open.


## Task 16.06 development snapshot (package version remains 0.20.1)

- Finalize the single version-1 CLI contract; model/provider adapters now use the
  shared success/error writers and preserve exact raw/resolution/policy reports.
- Distinguish provider configuration, selection, trust, artifact and plugin
  failures with origin-typed codes; retain precise reasons, selection/report data,
  existing conflict categories, and model_validation_failed for policy rejection.
- Retain the parser-selected canonical command on trailing/nested usage errors,
  without interpreting command-like option values as a dispatched command.
- Honor typed and host interruptions consistently (exit 130), including early
  parsing/adapter validation; keep quiet EPIPE exit 0 on either output stream,
  including buffered argparse help/error exits, without retrying mutations.
- Add frozen field/reason snapshots and shared real source/wrapper/sdist-wheel
  scenarios covering Unicode, binary plugin chatter, complete policy failures,
  five barrier-based host interruptions and seven closed-pipe cases per mode.
- Keep scheduling, local provider semantics, trust policy and publication behavior
  unchanged; stale-input task 16.07 and subsequent acceptance/platform gates remain
  separate. No compatibility output mode or old-code aliases are introduced.


## Task 16.05 development snapshot (package version remains 0.20.1)

- Complete metadata-only provider-name and candidate-ID completion with native
  configuration scope, repeated directories and stored inventory provider names.
- Keep help, flags, fixed choices and version discovery-free; no plugin execution,
  trust reads/writes, artifact review, model API calls or completion caches.
- Complete standalone specification-file paths in Bash, preserving spaces/equals;
  prune contradictory inventory model flags and retain free explicit identifiers.
- Reconstruct literal Readline arguments and replacement prefixes for quoted roots,
  escaped spaces, equals and candidate colons; verify actual Tab-key insertion.
- Escape dynamic human errors and all CLI JSON controls/bidi reversibly; retain
  exact raw requests, existing compact/full presentation and scheduling behavior.
- Document model filters, separate tree mode, raw/resolved statuses, interpreter
  scope and credential boundaries; qualify real source/wrapper/wheel workflows.

## Task 16.04 development snapshot (package version remains 0.20.1)

- Add explicit `check --models` over all live tasks, including completed and
  optional definitions; invalid/plugin errors fail and unvalidated outcomes warn.
- Add `--strict-models` (implies resolution) and `--model-scope live|archived|all`,
  retaining exact archived requests and identifying interpretations as current.
- Add independent, provider-free `--single-model-units` policy over complete live
  units: delegate/uniform pass, mixed/conflict fail without changing scheduling.
- Return complete deterministic task/unit issue reports, scope and counts; error
  envelopes retain the entire structural check plus raw requests and diagnostics.
- Reuse bounded read-only resolution and shared-pair caching; preserve ordinary
  check output, structural-first validation and unlocked provider execution.
- Add focused tests and a common source/wrapper/sdist-built-wheel workflow; retain
  inherited tests, evidence and independent platform/release gates.


## Task 16.03 development snapshot (package version remains 0.20.1)

- Add `model describe --provider ... --spec ...|--spec-file ...` for standalone,
  bounded exact UTF-8 interpretation, including stdin, without tracker discovery.
- Reuse task inspection's raw/resolution structure, setup/late-failure handling,
  authorized local workers, transient provenance and safe human rendering.
- Add explicit project scope, native user/source/trust options and `--strict`:
  unsuccessful required resolution retains complete data in an exit-2 error.
- Cover no-write paths, exact byte limits, strict outcomes, source, cold/reused
  wrapper and installed sdist-built wheel; retain inherited regression assertions.
- No first-party provider grammars, live requests, automatic trust or model execution
  are added. Other tasks and platform gates retain their existing scope.

## Development: task 16.02

- Add opt-in `--resolve-model` to task status/inventory/context/sequence/tree/history,
  plan/ready, next and explicit selection, preserving exact raw metadata and decisions.
- Attach typed local descriptions and host provenance after pagination and scheduling;
  invalid/unavailable results remain successful inspection data without fallback.
- Keep non-uniform unit aggregates unresolved while retaining every member request;
  historical definitions are interpreted as captured, not replaced by current choices.
- Preserve provider-free raw/ID-only modes, reject incompatible flags before writes,
  and keep metadata copies, stored state and journal evidence free of interpretations.
- Add focused coverage and one source/wrapper/installed-wheel acceptance workflow.

## Development: task 16.01

- Apply auto/required/skip provider policies to explicitly supplied model pairs,
  including same-pair no-ops, batches, previews, files/stdin and description editors.
- Retain unchecked/unvalidated outcomes explicitly, reject validation failures
  before publication, and return detached command-only reports with safe diagnostics.
- Keep clearing, unrelated edits and lifecycle operations provider-free; explicit
  skip preserves structural-only authoring without optional user/provider I/O.
- Add real worker and source/wrapper/installed-wheel regression coverage; retain
  the final provider/trust publication interval as the separate task 16.07.

## Development: G15.1 and planning lifecycle backlog

- Record discovery/trust gate acceptance against actual current qualification.
- Add 26 pending items in four sequences for shared planning dispositions, atomic
  sequence moves, unplanned intake/review and reversible rejection decisions.
- Specify no delivery/gate commitment or implementation recommendation off plan,
  persistent review visibility, explicit reconsideration and preserved reasons.
- Preserve runtime, tests, initial seed, prior definitions and existing sequences;
  this backlog update does not implement or complete any new planning feature.

## Development: gate G14.1

- Accept the completed typed, bounded, lazy provider-runtime and conformance scope
  with a per-member regression and failure-path crosswalk.
- Record current full-suite and actual source/wrapper/sdist-built-wheel runtime
  qualification, preserving prior evidence and honest platform/containment limits.
- Keep production runtime, tests, fixtures and maintained scripts unchanged; only
  G14.1 is eligible for completion after verification. Other gates remain separate.

## Development: task 14.08

- Add a reusable 26-condition hostile runtime corpus with exact typed outcomes,
  raw-request preservation, per-call work counts and interleaved healthy providers.
- Qualify zero-work inspection/skip paths, bounded invocation reuse, captured
  streams, direct-worker reaping and the existing scoped process-tree matrix.
- Exercise real ordinary and provider-administration CLI commands with actual-PID
  audit receipts, positive controls and unchanged task/authorization bytes.
- Ship an offline source/wrapper/sdist-built-wheel qualification runner with
  fail-closed evidence checks; production runtime behavior remains unchanged.

## Development: task 15.08

- Qualify one public discovery fixture across source, physical relocation, real
  editable install, verified sdist-built wheel and fresh/reused wrapper.
- Package poisoned bundled fixtures only into disposable application copies and
  retain hashes through sdist, wheel and installed origins.
- Exercise native disabling, hostile external lookalikes, binding/approval rules,
  revocation and missing/unsafe roots without loading providers.
- Record per-process audit receipts and six forbidden-operation positive controls;
  reject incomplete qualification evidence and preserve prior attempts.
- Add a reusable offline runner and regression tests; runtime code is unchanged.

## Development: task 15.07

- Expose metadata-only provider list/show with candidate origins, recorded trust,
  selection previews and active-interpreter diagnostics, without loading source.
- Add explicit import/interface inspection with a separate no-model protocol;
  bind identity and apply the same worker limits, output isolation and cleanup.
- Connect explicit data corpora to fresh-worker conformance checks; do not claim
  model validation or conformance from interface-only inspection.
- Require reviewed candidate fingerprints for artifact approval, and expose
  independently scoped directory policy plus stored-record/key revocation.
- Keep provider help/completion and ordinary tracking provider-free, preserve
  the single JSON contract, and qualify actual source/wrapper/installed commands.
- Automatic task-model policies and production first-party plugins remain pending.

## Development: task 14.07

- Publish a strict, versioned conformance corpus and independently authorized
  fresh-worker check API, with exact result/diagnostic/identity and repeat checks.
- Provide explicit metadata-only listing and provider checks through the author
  module command, without automatic approval or ordinary tracker integration.
- Ship a standalone token-grammar plugin and a separately installable strict-JSON
  entry-point example with declared helper data and positive/negative corpora.
- Qualify the shipped examples via real discovery, sdist/wheel installation and
  isolated workers under source, wrapper and installed queuetie environments.
- Teaching examples are not first-party production provider implementations.

## Development: task 14.06

- Add explicitly scoped deterministic provider reuse with exact raw/configuration,
  artifact/dependency, authorization and loaded-plugin identity keys.
- Recheck metadata, configuration and independent approval on hits; discard
  results and invalidate scopes after observable generation changes.
- Bound serialized result bytes, entry counts and provider pins; use deterministic
  LRU eviction and preserve pins even when caching is disabled or cleared.
- Serialize concurrent requests, retain original-worker provenance on hits and
  return detached data without persistent descriptions or provider imports.
- Qualify real source, wrapper and installed-wheel workflows; CLI wiring and
  plugin conformance examples remain later tasks.

## Development: task 14.05

- Connect captured configuration, lazy registry selection, independent artifact
  trust and bounded workers in one explicit provider-resolution service.
- Preserve unavailable/selection/specification/execution failure distinctions and
  exact raw requests; never fall back or persist generated descriptions.
- Return detached source, artifact/dependency, configuration, approval-generation
  and runtime provenance; discard output after source/trust/configuration changes.
- Keep absent/inspection/skip and ordinary tracker paths provider-free.
- Qualify all discovery origins through source, wrapper and sdist-built wheels.
- Invocation-local caching, administration/model CLI and first-party providers
  remain assigned to their subsequent tasks.

## Development: task 15.06

- Accept a strict native providers table without an old-reader compatibility mode.
- Capture bounded user/project configuration with invocation precedence, per-provider
  data isolation, accumulated discovery/disabled policy and user-enforced limits.
- Reject authority fields and recognizable credential settings without echoing values.
- Record effective/provider-setting and input-generation fingerprints; detect stale
  files without creating user state, granting trust or importing provider code.
- Extend source/wrapper/sdist-built-wheel qualification with a real authorized
  provider, semantic configuration errors and ordinary provider-free CLI commands.
- Provider administration and authoring-policy CLI wiring remain 15.07/group 16.

## Development: task 15.05

- Add immutable provider captures with explicit helper/resource declarations.
- Add private user-local fingerprint approvals, revoke, and distinct directory policy.
- Execute digest-bound reviewed bytes, rechecking grant generations around workers.
- Add concurrent-writer, publication-race and real installed-provider qualification.
- No provider CLI/configuration integration or first-party plugins in this task.


## Unreleased — Deterministic provider bindings (15.04)

- Add one captured registry for bundled, file and installed candidates, retaining
  stable IDs, origins, disabled state and detached inspection data without imports.
- Select a sole eligible trusted candidate or report typed ambiguity. Bindings do
  not grant trust; stale, mismatched, disabled or untrusted bindings never fall back.
- Require explicit binding and independent authorization for external replacement
  of a bundled candidate, including when the bundled implementation is disabled.
- Reject conflicting same-ID observations and misleading partial-scan uniqueness;
  distinguish optional-root absence from unreadable/unknown registration contents.
- Bind worker locators and loaded identity checks to the selected registration.
  Qualify source/wrapper/sdist-built-wheel workflows with real installed fixtures.
  Stored trust, captured artifact approval, configuration and CLI remain pending.

## Unreleased — Installed entry-point capture (15.03)

- Capture conventional filesystem/ZIP `queuetie.providers` installation metadata
  from the active interpreter without loading provider code, import finders,
  installers or dependencies. Report its actual executable, prefixes and paths.
- Retain competing registrations/distributions with deterministic location/target
  identities. Reject malformed registrations and distinguish observed absence
  from incomplete capture. Combine with mandatory bundled and captured file roots.
- Record bounded exact installation-metadata receipts and declared requirements,
  explicitly not verified source, dependency closure, signatures or authorization.
  Keep external candidates untrusted and disabled candidates visible.
- Qualify actual tiny plugin-wheel installation, wrong-interpreter absence,
  malformed metadata, no-load controls and source/wrapper/sdist-built-wheel paths.
  Registry selection, trust and provider CLI remain separate later tasks.

## Unreleased — Captured user and project file providers (15.02)

- Add explicit immutable file-location capture with XDG/HOME/account fallback,
  project-root-relative paths and absolute additional directories. No caller-CWD
  resolution, implicit project search, filesystem writes or trust grants.
- Deduplicate canonical locations while retaining request origins. Keep different
  provider registrations visible and the bundled root mandatory. Reject escaped
  project-relative paths without suppressing independently valid directories.
- Strengthen scanning to reopen every canonical ancestor without following links;
  report unsafe/missing/unreadable/changed roots, reject partial scans, and close
  all directory descriptors. Never read provider files, traverse nested packages,
  open special files as source, import plugins or automatically install packages.
- Qualify source, fresh/reused wrapper, actual editable and sdist-built-wheel
  environments. Config-file precedence, entry points, trust/selection and provider
  CLI integration remain later tasks; the declared version remains 0.20.1.

## Unreleased — Mandatory bundled provider discovery (15.01)

- Establish the installation-owned `queuetie/provider_plugins` package and an
  explicit metadata-only service anchored to the running module, never CWD,
  project/launcher path, configuration, environment or plugin module imports.
- Always include the required root, even empty/missing/unsafe; retain disabled
  candidates with immutable location identity and detached reporting. Explicit
  absolute extra roots cannot replace bundled discovery or gain bundled trust.
- Enumerate regular safe-named `.py` files without reading/importing source or
  package initializers. Report unsafe entries and incomplete scans, pin directory
  handles, reject observed root replacement, and close descriptors on all paths.
- Qualify relocated/symlinked source, fresh/reused wrapper, actual offline
  editable installation and the sdist-built wheel with broken candidates and
  untrusted project lookalikes. No provider placeholder, CLI/config policy,
  worker integration, runtime dependency or declared-version change.

## Unreleased — Bounded provider workers and cancellation (14.04)

- Capture validated user ceilings and project-only tightening for the complete
  execution deadline, UTF-8 request size, complete reply bytes, binary capture
  prefixes and description depth; preserve existing hard storage/JSON maxima.
- Add explicit one-way cancellation without provider execution or global signal
  handlers. Preserve host KeyboardInterrupt after cleanup and distinguish input,
  cancellation, timeout, output, protocol and cleanup failures.
- Close pipes and terminate the original POSIX group, escalate after a bounded
  grace even when its leader exited, and report actual signal/reap observations.
  Captures separately report known truncation and observed EOF/completeness.
- Qualify boundary success, flooding/hangs, shared deadlines, real interrupts,
  repeated cleanup, descendant groups and explicit escape limitations in source,
  fresh-wrapper and installed-wheel workflows. No sandbox, CLI policy, provider
  discovery, dependency or declared package-version change.

## Unreleased — Isolated selected-provider worker protocol (14.03)

- Add an explicit caller-approved worker service with strict file/entry-point
  locators, reviewed file-byte hashes, a private isolated interpreter, captured
  JSON configuration and no ambient project/user import paths or inherited handles.
- Require versioned hello, checked loaded identity and host acknowledgement before
  parsing. Bind terminal results to the raw request/correlation/full SDK identity,
  clean framing EOF and successful process exit; reject partial/forged exchanges.
- Capture incidental stdout/stderr independently from protocol pipes from process
  startup, including import-time prints and binary writes. Preserve distinct typed
  import/interface/config/specification/result/protocol/termination outcomes.
- Add basic fixed execution/capture guards and cleanup, without claiming a sandbox
  or closing 14.04's configurable limits and full cancellation/descendant scope.
- Qualify file and packaged entry-point execution through source, a fresh wrapper
  and the isolated wheel; no dependency, model CLI or declared-version change.

## Unreleased — Strict provider results and outcomes (14.02)

- Validate bounded object-only JSON, exact built-in types, scalar Unicode, finite
  numbers, deterministic size/depth and integer budgets, cycles and duplicate
  decoded transport keys. Never coerce arbitrary plugin objects or truncate data.
- Add enforced six-state local outcomes, stable reasons, bound SDK identities,
  diagnostic checks/code-point spans, detached raw/result reports, expected versus
  unexpected failure conversion and reversible terminal-safe presentation.
- Add a versioned result-reply codec with exact schema, correlation/request/identity
  binding and typed malformed-message failures that preserve the captured pair.
  No worker launch, discovery, provider call, CLI policy or fabricated provenance.
- Qualify the same data boundary through source, a fresh wrapper interpreter and
  an isolated sdist-built wheel, retaining the original SDK and regression tests.
  No new dependency or declared package-version change.

## Unreleased — Versioned provider SDK (14.01)

- Publish `queuetie.provider_api` with a structural Protocol, JSON/configuration
  aliases, result/diagnostic containers and distinct expected specification and
  configuration failures. Keep API, implementation and description identities separate.
- Add explicit checks for already-loaded file/entry-point objects: required member
  types, registered identity, supported API, captured metadata/callable and strict
  synchronous signatures, without parser calls or annotation-string evaluation.
- Ship the inline-typing marker and source/wrapper-interpreter/installed-wheel SDK
  tests. Ordinary tracker commands remain provider-free; strict JSON outcomes,
  workers, discovery/trust and first-party plugins remain pending.
- Document the API and its trust/result boundaries. No runtime dependency or
  declared package-version change.

## Unreleased — Native model acceptance gate (G13.1)

- Accept the plugin-independent 13.01–13.08 scope through the existing guarded
  source, fresh-wrapper and sdist-built-wheel workflow and complete regression
  suite; record actual commands and error-path coverage rather than adding a
  duplicate workflow or weakening inherited tests.
- Add the acceptance crosswalk, qualified-input checks and preservation evidence,
  and close only G13.1 with queuetie's own completion command after source checks
  pass. No runtime, fixture, original test or package-version change.
- Keep provider discovery/validation/trust, first-party plugins, 07.01/G07.1 and
  the full release pending. Exact archive qualification remains a separate
  post-packaging result.

## Unreleased — Integrated native model qualification (13.08)

- Add one shared real-CLI scenario for all native structural paths, custom files,
  optional work, exact unit agreement, editors, comparisons and lifecycle history.
  Execute it from source, a fresh wrapper and the existing isolated sdist-built
  installed-wheel test without replacing inherited acceptance workflows.
- Plant broken matching/unrelated project, user, bundled and entry-point provider
  candidates. Require a fresh PID/nonce guard receipt for every CLI invocation;
  add positive controls for provider loading/discovery and network boundaries.
- Add `scripts/verify_model_metadata.py` to record all three launch modes, observed
  commands and results, source preservation, guarded sdist extraction, installation
  origin and build identities. Incomplete reports cannot masquerade as success.
- Record and test regression ownership; document qualification separately from
  G13.1, provider implementation, platform qualification and the full release.
  No runtime behavior or declared package version is changed by this task.


## Unreleased — Guarded native model publication (13.07)

- Pin CLI model-edit targets, exact prior pairs, explicitly edited fields and
  reference aliases before slow input; reject stale requests and retain safe
  independent edits, existing editor revisions, modes and source line endings.
- Share complete add/edit preparation between ordinary publication and an
  internal immutable model preflight; run hooks outside all tracker locks and
  recheck relevant identities/fields before rebuilding the current generation.
- Guard automatic candidate identities, preserve whole-set/no-op semantics, and
  retain existing exact recovery and per-file CAS publication boundaries.
- Exercise real concurrent source/wrapper/installed commands, hook barriers and
  before/after canonical/generated-write failures. No provider runtime or policy
  is introduced; plugin/trust fingerprint integration remains task 16.07.
  The package remains 0.20.1 pending release qualification.

## Unreleased — Exact joint-unit model requests (13.06)

- Add detached `unit_model` reports with delegate/uniform/mixed/conflict states,
  exact pair comparison, and every captured live member, including completed ones.
- Expose aggregates in addressed status/context, plan/ready, strict-next and
  explicit selection results without changing scheduling, deferrals or ID output.
- Keep raw task requests separate from aggregate agreement; do not inherit model
  settings, equate plugin descriptions, synthesize winners or persist reports.
- Show safe compact agreement indicators in human and TODO forecast output;
  retain full requests in detail/JSON and report no fabricated historical unit.
- Add independent-contract and scheduling differential tests, copy/snapshot and
  work-bound regressions, plus source/fresh-wrapper/installed-wheel acceptance.
  Provider validation and opt-in strict executor policy remain pending. Version
  remains 0.20.1 for this development snapshot.

## Unreleased — Raw model reports, filters and projections (13.05)

- Expose detached `model_override` pairs or null across individual definition
  reports, context, sequence/tree members, strict-next and historical archives.
- Add plugin-free `status --model-provider`, `--has-model` and `--no-model` filters
  with exact identifiers, stable ordering/pagination and no registry requirement.
- Classify exact model changes as metadata in comparisons/previews, including
  before/after values; preserve no-ops, raw whitespace and Unicode distinctions.
- Render safe compact indicators, full detail/reading-view requests and an exact
  pending-request appendix in TODO. Escape Markdown/HTML and terminal controls,
  including hand-edited model metadata, without changing the stored string.
- Add guarded unit and source/fresh-wrapper/installed-wheel acceptance tests.
  Unit aggregation and provider runtime remain pending; version remains 0.20.1.

## Unreleased — Model-override lifecycle and definition snapshots (13.04)

- Preserve complete native requests across completion/reopen and removal/restore,
  with provider-free lifecycle, old-archive, snapshot and editor-revision coverage.
- Bind post-removal recovery archives to the original catalogue hash by reconstructing
  the before generation; refuse altered model metadata or source escaping before
  writing. Share exact retirement-marker resolution with explicit restoration.
- Add a before/after fault matrix, no-provider tripwires, and source/fresh-wrapper/
  installed-wheel acceptance including an actual interrupted removal command.
- Retain historical journal semantics and requested-versus-executed boundaries.
  No new provider runtime, state schema or package version is introduced.


## Unreleased — Atomic model-override authoring (13.03)

- Add `--model-provider` with exactly one `--model-spec`/`--model-spec-file`
  source, and `--clear-model`, to task add/edit. Reject partial, conflicting and
  repeated model options, two stdin consumers and sequence-container use.
- Preserve exact decoded UTF-8, BOMs, mixed line endings and significant
  whitespace; capture files/stdin once before editors and writer locks with a
  16,384-byte bound. Refuse nonregular specification files and managed-file aliases;
  validate captured configuration/bindings again before publication.
- Apply native whole-pair edits through explicit alias-aware multi-item sets,
  the existing description editor and before/after previews. Preserve genuine
  no-ops, unrelated source bytes/modes and description-only edits; do not reserve
  preview IDs or publish a successful subset of invalid batch requests.
- Add model-file Bash completion, 47 focused tests and a shared source/fresh-wrapper/
  installed-wheel acceptance scenario. Provider discovery/validation is not invoked;
  authoring policy remains task 16.01. Runtime version remains 0.20.1 for this
  development snapshot.

## Unreleased — Native model-override storage (13.02)

- Parse the native optional `model_override` as a strict atomic provider/spec pair;
  reject unknown or duplicate keys, invalid identifiers, null/partial pairs,
  blank specifications, NUL/surrogates and decoded UTF-8 size-limit violations.
- Share metadata validation and single-line ASCII/comment-safe serialization across
  catalogue reads and existing add/edit rewrites, preserving exact decoded strings
  and unrelated source spans, line endings and modes without provider imports.
- Reject early/nested comment delimiters and malformed orphan comments; treat
  Unicode separators inside JSON strings as data rather than Markdown fence lines.
- Reuse the unchanged 88-case contract corpus against production storage and add
  source-span, no-publication and source/wrapper/installed-wheel regression coverage.
- Keep new model-authoring flags, lifecycle/inspection completion and provider
  execution in their later tasks. This is a development snapshot, not a new
  package release; the declared version remains 0.20.1 pending qualification.

## Unreleased — Native model-override contracts (13.01)

- Define normative native pair storage and raw/null inspection contracts, with
  exact provider grammar, a 16,384-byte decoded UTF-8 limit, a frozen nonblank
  predicate, exact multiline/BOM handling and safe scalar/comment escaping.
- Fix executor delegation, no-inheritance/scheduling boundaries, joint-unit
  interpretation, validation-versus-execution semantics and historical provenance.
- Add a versioned test fixture profile, 88 golden metadata cases, and independent
  executable contract checks for positive/negative shapes and edge conditions.
- Link format, CLI, testing and implementation guidance without claiming runtime
  support: parser/storage remains task 13.02 and the runtime stays 0.20.1.

### Earlier model/provider backlog creation

- Add 11 self-hosted sequences with 58 implementation items and 11 acceptance
  gates for native model overrides, a trusted provider runtime/discovery/CLI,
  five first-party providers, integration and release qualification.
- Specify always-present package-relative discovery from
  `src/queuetie/provider_plugins/`, alongside explicit external provider sources.
- Include dedicated codex, claude, grok, kimi and deepseek delivery sequences,
  detailed acceptance/verification criteria and executable prerequisite edges.
- Record the accepted native-format design without 0.20.1 reader compatibility;
  the initial backlog-only update kept runtime/source/tests unchanged and all
  new items pending. It delivered no provider implementation or model command.

## 0.20.1 — Parent-edge correctness and measured performance

- Preserve the selected parent identity across an external editor session. If its
  alias is reassigned or the parent disappears, fail with a typed conflict, retain
  the draft and publish no edge. Unrelated parent prose edits remain admissible.
- Assemble batch catalogue edits with one ordered splice rather than repeatedly
  copying the full text; preserve untouched spans, Unicode and CRLF line endings.
- Skip completed-prerequisite comparison for fields that cannot alter dependency
  edges, including parent-only changes. Still fully validate every proposed
  catalogue, dependency graph and parent forest; mixed dependency edits retain
  the completed-claim safety checks.
- Bound human/generated tree indentation at 16 levels, annotating every deeper
  row with its exact depth and canonical parent. Omit no items and impose no
  hierarchy depth limit; flat JSON and dependency semantics are unchanged.
- Add differential edge-mutation, editor/installed-CLI, copied-character and deep
  output regression tests plus a reproducible before/after benchmark script.
- Track the audit through queuetie task 12.02 and its organizational children;
  explicit acceptance dependencies remain separate. Platform tasks 07.01 and
  G07.1 remain open.

## 0.20.0 — Independent organizational parentage

- Persist optional canonical parent metadata. Support automatic and explicit-ID
  child creation, alias resolution, reparenting, clearing and atomic batch edits.
- Validate live parent references and reject self/indirect cycles independently
  of dependencies, using linear iterative validation with no fixed depth cap.
- Add `status --tree` and subtree inspection, flat JSON preorder, parent/children/
  depth status fields, queue hierarchy and canonical parent links in roadmap views.
- Preserve scheduling, sequence/gate rules, state and completion semantics.
  Refuse orphaning removal; retain archived parents and validate parent-first restore.
- Extend previews, comparison, editor/recovery checks and shell completion;
  preserve legacy catalogues without inferring parents from dotted IDs.
- Add focused deep-tree/concurrency/independence regressions and a shared actual
  CLI acceptance scenario also executed from the source-distribution-built wheel.
  Independent minimum-Python/macOS release acceptance remains open.

## 0.19.0 — Native strict workflows and roadmap views

- Add opt-in `next` / `next --id`: declaration-order, non-skipping authorized
  selection, explicit blocked/deferred/other-active failures and true completion.
  The advisory planner and existing default behavior remain unchanged.
- Add explicit native task aliases, canonicalized task/dependency/sequence
  operands, archived alias reservation, editor-revision checks and retry recovery.
- Add configurable full pending/completed/deferred projections to the native
  publication and generated-check paths, preserving descriptions, gates and
  current completion commentary without a project shim or manifest.
- Expose containing sequence/gate context in native task inspection. Preserve
  private-operation locking, validation, dry runs, exact retries and recovery.
- Move reusable regression coverage into queuetie; replace the Neovim adapter
  with native CLI configuration and a tiny submodule launcher.
- Qualify the supported local execution environment without claiming new macOS
  or minimum-interpreter acceptance; existing platform gates remain open.

## 0.18.0 — Evidence-backed epoch closure

- Add `done --sequence NAME`, also spelled `--epoch` or `--series`, to close an
  explicitly declared final gate with supporting commentary. Never auto-complete
  unfinished members or invent a gate for an ungated sequence.
- Retain existing sequence descriptions and expose closing-gate status/evidence
  lookup. Reuse the same completion journal, optional-policy guard, exact retries,
  dry runs, reopening cycles and interrupted-publication recovery.
- Support editor-authored gate commentary with sequence and gate revision checks.
- Document the distinction between authoritative completion journals and generated
  roadmap documents. Add targeted closure, refusal, recovery and editor tests.
- Qualification records describe the executed environment; existing unsupported
  platform/minimum-interpreter acceptance remains independent and pending.


## 0.17.0

- Fixed delayed broken output pipes (including help/version and error reporting): flush inside the CLI boundary and avoid shutdown exit 120 without replaying mutations.
- Reject FIFO/symlink/directory lock files before blocking reads, share regular-file
  descriptor admission, and reject writer lock identities changed while waiting.
- Read optional configuration through a nonblocking, regular-file-only descriptor;
  a FIFO named `queuetie.toml` cannot hang project discovery/inspection. Fix descriptor
  leaks when configuration/editor file-wrapper construction fails.
- Index journal records by task and cycle once per parse. Evidence checks,
  lifecycle counts, notes and history reuse exact, immutable record references;
  whole-project reopening cutoffs are collected once rather than per record.
- Compare configured incoming catalogues under the reader lock without consulting
  unrelated incoming state, journal, TODO, Git history or policy bytes. Local
  policy and the caller's captured day remain authoritative for comparison.
- Share strict JSON parsing across state, policy and task/sequence metadata;
  non-finite numbers, lone surrogate escapes and numeric/depth parser failures
  produce typed invalid-data errors without changing process-wide limits.
- Add focused and public-command regressions, including the sdist-built installed
  wheel. No command, dependency or persisted schema changes. The platform acceptance
  work remains open; see `docs/HARDENING-017.md` and `verification/0.17.0/`.

## 0.16.0

- Replace recursive cycle validation with an explicit stack; preserve actual
  task/kind cycle diagnostics without a recursion-limit workaround or size cap.
- Separate forecasting into a disposable dependency-frontier scheduler. Prepare
  blockers/waits once, order eligible units deterministically, and release only
  affected dependants. Retain active work, optional policy, joint-unit, sequence,
  gate, deferral and original-blocker semantics; alternatives never unlock work.
- Filter and page inventory before constructing detailed rows. Reuse validated
  description offsets and the existing catalogue fence mask instead of repeated
  Markdown parsing. Preserve counts, stable ordering, UTF-8/CRLF and raw source.
- Fix full-context reports that exposed internal membership/edge lists, and
  fenced fake group headings/anchors that redirected or truncated real context.
- Add deep-graph, differential planner/inventory, work-count and context isolation
  regressions plus real source/wrapper/installed delivery coverage. Preserve all
  existing test methods and original fixtures. No new verbs, aliases, dependencies,
  file-format migration or state-schema change (still 7).
- Track the maintenance under Group 08; do not waive the open minimum-Python/macOS
  execution or final product acceptance requirements.

## 0.15.0

- Adopt optional task label sets after an evidence-led self-catalogue evaluation.
  Add/edit `--labels` replaces the set; `status --label` filters exact normalized
  membership across live and archived items. No new verbs or command aliases.
- Normalize Unicode NFC before/after case folding, deduplicate and sort; reject
  malformed tokens and metadata. Reads do not rewrite raw catalogue bytes.
- Include labels in status, previews, semantic comparison and read-only Bash
  completion. Removal/restoration retain the original set; labels have no effect
  on dependencies, gates, selection, deferrals, completion or history.
- Reuse explicit batch edits, writer locks and conflict checks. State schema 7
  and runtime requirements are unchanged; label-bearing catalogues require 0.15.0.
- Add focused, source/wrapper/installed and unchanged-Plymux verification. Keep
  real minimum-Python/macOS execution and final release acceptance open.

## 0.14.0

- Extend `edit` with `--also ID ...` for one shared set of fields on explicitly
  named live tasks. Validate all targets and the final combined graph before
  one atomic catalogue write; regenerate TODO afterward without touching state
  or DONE. Preserve existing schemas and the 16 canonical verbs.
- Reuse previews, UTF-8 file/stdin authoring, writer locking, input-conflict
  detection, and parser-driven Bash completion. Reject duplicate/removed/unknown
  targets, editor fan-out and sequence-container fan-out.
- Require explicit reopening before an edit introduces an unmet prerequisite
  into a completed claim, including an unedited joint-work peer.
- Add focused all-request and interruption coverage and a shared installed/source
  scenario. Keep completion messages task-specific and existing removal/reopen
  receipts intact; no batch language or general transaction API.
- Keep real minimum-Python/macOS verification and final release acceptance open.

## 0.13.0

- Add the canonical `note` verb for explicit append-only observations; require
  inline/file/stdin/editor text, preserve definitions/checkmarks and DONE, and
  expose honest provenance and event kind in `status --history`.
- Support optional project-wide request IDs for exact retries without content-only
  deduplication. New notes require live identities; retained requests can replay
  across completion, reopening, removal and restoration.
- Add state schema 7, structural timeline positions and validation. Single-file
  atomic publication does not need a recovery receipt. Waiting operations preserve
  higher schemas. Notes do not satisfy strict completion-evidence checks.
- Integrate safe previews, shared authoring, JSON results, Bash completion, the
  all-verb walkthrough, source-wrapper scenarios and sdist-built wheel testing.
- Keep real minimum-Python/macOS verification and final core acceptance open.


## 0.12.0

- Add explicit `defer --until YYYY-MM-DD` with a fixed 00:00 UTC day boundary,
  strict Gregorian date validation, and a captured eligibility clock per snapshot.
- Integrate date waiting with planning, mixed joint units, history, cancellation,
  archives, lifecycle/recovery, and human/JSON views; never estimate commits from days.
- Keep indefinite waiting as the default, state schema 6, all 15 canonical verbs,
  and zero third-party runtime dependencies. No reminders or background service.
- Test calendar boundaries, simultaneous writers, publication faults and the real
  source-wrapper/installed-wheel path. Fix the renewal-history formatter for date records.
- Reschedule only optional 90.01 onto delivered waiting/packaging prerequisites
  while 07.01 and G07.1 remain pending for real platform evidence.


## 0.11.0

- Add a reusable real-platform runner with source identities, explicit expected
  interpreter/OS checks, exact Bash selection, complete per-test outcomes, and
  failure/skip/interruption reporting. Configure a manually triggered four-row CI
  matrix without claiming that hosted or unavailable runtime rows ran.
- Deliver complete deterministic source ZIP construction and guarded exact-archive
  verification, including manifest hashes/modes, fresh wrapper bootstrap/reuse,
  the whole extracted test suite and all canonical verbs in a shared walkthrough.
- Build the installed wheel from the actual sdist and verify all source/test inputs,
  original fixtures, executable assets and self-tracking files in that distribution.
- Add executable newcomer/maintainer examples, maintained local-link checks, and
  a capability-to-owner/test crosswalk documenting the deliberate product boundary.
- Track harness delivery in 07.01.1, allowing packaging/documentation before final
  platform acceptance. Python 3.11, real macOS and Bash 3.2 execution remain open in
  07.01; G07.1 is not complete. No optional feature is implied by this release.
- Retain all 15 public verbs, state schema 6 and zero third-party runtime dependencies.

## 0.10.0

- Deliver a version-1 JSON success/error contract with explicit stable failure codes,
  preserved exit meanings, actual created IDs, and publication/draft diagnostics.
- Add side-effect-free proposals to add/edit/done and sequence authoring; enrich
  removal/reopen/restore previews with the same validated field/file/graph effects.
- Persist exactly three project defaults: forecast length, new-task priority and
  default group, with shared renderer resolution and explicit CLI precedence.
- Ship optional parser-backed Bash completion in source and wheel distributions,
  without bootstrapping a venv, modifying tracker files or executing task content.
- Retain the 15 canonical verbs and state schema 6. Platform acceptance and optional
  follow-ups remain tracked separately; no runtime dependencies were added.

## 0.9.0

- Deliver 05.01: reasoned indefinite deferral is the same default in ordinary
  directories, unborn repositories, and Git-backed projects. `--indefinite` is
  explicit; `--for-commits N` keeps first-parent expiry as a separate choice.
- Distinguish manual waiting from numeric expiry throughout status, plans, joint
  units, dependency inspection, generated TODO, and human/JSON output. Indefinite
  filler is last, never completes work virtually or unlocks a dependant.
- Retain renewal/mode-change and cancellation reasons in state schema 6, including
  history after removal/restoration. Preserve existing journals and imported
  commit records. Exact identical deferral retries do not duplicate history.
- Add focused waiting validation, Git/no-Git, concurrency, and publication-failure
  cases plus a shared public-command scenario for source and installed packages.
- Keep the 15 canonical verbs and dependency-free runtime. Date waiting, reminders,
  scheduling services, and the still-pending polish/release queue are not delivered.

## 0.8.0

- Finish the capture sequence: optional automatically allocated numbered task IDs,
  explicit group/child creation, stdin descriptions/messages, and explicit editor
  sessions through the existing add/edit/done verbs.
- Allocate above live, archived and retained-anchor numeric prefixes under the
  writer lock; return the actual ID and report its candidate on publication error.
- Acquire slow text input without a writer lock and revalidate configuration/file
  bindings before publication. Exact `-` is stdin; `./-` remains a literal file.
- Run VISUAL/EDITOR with private drafts and no shell interpolation. Reject stale
  target/lifecycle revisions, preserve unrelated writers, retain drafts on failure,
  and leave completed evidence unchanged unless an ordinary new completion occurs.
- Add capture, stdin, real-editor and installed-package integration regressions;
  preserve existing tests, fixtures, command vocabulary, and state schema 5.


## 0.7.0

- Complete the self-tracked discovery sequence (03.01–03.03 and G03.1), extending
  `status` without adding command aliases or top-level verbs.
- Add a shared read-only live/archived inventory, independent lifecycle and
  eligibility fields, explicit archival provenance, and `status --all`.
- Add literal NFC/case-folded title/description search, lifecycle/group unions,
  inclusive priority bounds, stable catalogue/ID/priority/title ordering, and
  explicit limit/offset pagination with matched/displayed counts.
- Add `status ID --dependencies`: direct/transitive paths, inherited joint-unit
  requirements, sequence position, and single-checkbox hypothetical readiness.
  Do not silently finish other prerequisites, clear deferrals or enable optional work.
- Reuse validated archive objects and lifecycle graph primitives; preserve all
  task/journal/state bytes during inspection. A completed joint-unit member is
  no longer labelled active merely because its partner remains selected.
- Cover mixed/archived Unicode catalogues, filtering/error boundaries, graph
  semantics, the complete Plymux fixture and source/installed CLI acceptance.
  Verification details and current queue state are in verification/0.7.0 and DONE.md.
- Retain state schema 5 and the existing on-disk format. No data migration is required.

## 0.6.0

- Added explicit `reopen` with a required reason, exact `--also` decisions, and
  read-only preview; `status ID --impact` explains completed downstream claims.
- Added `restore` for the same archived identity, preserving exact definitions,
  completion history and old deferral/selection records without reactivating them.
- Added schema-5 lifecycle events and conflict-checked, localized recovery receipts.
  `sync` and exact retries recover interrupted corrections; DONE remains unchanged.
- Added `status ID --history` with actual messages, reasons, recorded identities,
  original provenance and retained section context; unknown history stays unknown.
- Current removals retain real operation identities and each archived definition.
  Repeated restore cannot overwrite later edits, and manually rechecked explicit
  reopens cannot reuse old evidence as current verification.
- Retained all previous tests; extended installed-wheel lifecycle acceptance and
  added focused impact, correction, restoration, history and recovery regressions.
- Completed the self-tracked lifecycle sequence through the CLI, with evidence in
  DONE.md and verification/0.6.0. Other roadmap sequences remain pending.


## 0.5.0 — Journal integrity and recoverable completion

- Lossless managed-journal parsing and evidence-aware checks, with explicit unknown-history warnings and strict-evidence mode.
- Distinct completion cycles and a retained ledger, detecting altered payloads/provenance and missing managed records.
- Durable completion intent and evidence-first publication; sync or an exact retry recovers recognized generations without the original message file.
- Shared-lock project snapshots with no read-time lock creation, bounded conflict detection, and captured-byte validation.
- Semantic comparison includes all scheduling fields, task tie-break order and named sequences; no lossy prose normalization.
- Development is selected and completed through queuetie's own commands. Root TASKS/DONE/state/TODO track this release; future lifecycle work remains pending.
- Retained all existing workflow regression scenarios, adding integrity, concurrency, recovery and installed-CLI coverage.

## 0.4.0

- Named ordered sequences use the existing add/edit/remove/status verbs; task creation can append atomically.
- Planning, selection and completion enforce sequence edges with graph and completed-prefix validation.
- Source-root self-tracking is created through the public CLI from a frozen, guarded seed.
- Added sequence, command-driven backlog and isolated-installation regressions.
- The feature-audit roadmap remains pending; this release does not implement its lifecycle or integrity repairs.

## 0.3.0 — Canonical spellings only

Deleted command-migration handling. Argument parsing recognizes only the 13
documented verbs and their current options; unknown inputs receive ordinary
argument errors with no special translations, warnings, or replacement hints.

Aligned the implementation with that vocabulary: completion uses `done_task`
with keyword-only `message_file`; selections use `change_state` with the
`select` operation and an explicit `clear` mode. Item inspection uses
`Tracker.status(..., context=True)` and prerequisite-ready queries use
`Tracker.ready_units`. Removed redundant interfaces and unused arguments,
without leaving aliases.

Replaced conversion documentation with current-command guidance for existing
projects. Retained the entire inherited behavioral suite under
`tests/test_workflow.py`, updated its callers, and added regression checks for
the exact parser surface, ordinary rejection without file access, internal
interface removal, and canonical option handling. User-supplied fixture bytes
and completion history remain untouched.

## 0.2.0 — Explicit removal and one verb per responsibility

Kept `add` as the only creation verb and added `remove ID [ID ...]`, with a
non-mutating preview and explicit permission for completed-item removal.
Definitions move to a durable state archive, old link anchors/IDs remain reserved,
DONE stays byte-for-byte unchanged, and selected/deferred/history records are
handled without dangling references. External explicit prerequisites block
removal; batched IDs are never expanded through an implicit cascade.

Consolidated the public CLI to 13 commands. `status --context`, `plan --id`,
`plan --ready`, `select --clear`, and `sync --next` provide the inspection
and maintenance modes without parallel synonymous verbs. `init` alone
creates missing state.

Added schema-3 removal archives and state-first recovery receipts. Interrupted
removal can roll forward through `sync` or a retry, while a changed catalogue
fails without being overwritten. Ordinary schema-2 use/adoption remains unchanged.
Retained-anchor reuse is blocked and additions reuse an existing empty group
section after removal. Updated existing tests to canonical command spellings;
added removal, vocabulary, failure/recovery, real Plymux, installed-package and
wrapper coverage. No runtime dependencies or license were added.

## 0.1.0 — First standalone queuetie refactoring

Extracted the user-supplied tracker into a standard `src/` Python package with
`pyproject.toml`, a console-script entrypoint, `python -m queuetie`, an explicit
runtime `requirements.txt`, a Bash source wrapper, documentation, and tests.

Added idempotent `init`, task/project `status`, localized `edit`, and `add`.
Edits support title, priority, Markdown description,
prerequisites, ordering dependencies, and joint-work-unit membership.

Added `done -m/--message`, `--message-file`, and explicit `--no-message`,
append-only journal integration, and evidence-first retry recovery.

Made all tracker file locations configurable through `queuetie.toml` and init
flags, with nested relative links and path-collision/alias protections. Removed
host-project branding and checkpoint ownership assumptions. Basic workflows no
longer need Git or an initial commit; only commit-based deferral creation does.

Retained dependency/gate/joint-unit planning, first-parent deferral expiry,
selection history, advisory forecasts, and legacy schema-2 state. Added fenced
Markdown handling, exact source spans, explicit UTF-8 publication, preserved file
modes, input-change detection, isolated launcher imports, and tests against the
complete Plymux sample.

The original 46 regression cases remain represented. Four foreign-checkpoint
cases and the checkpoint branch of first-sync testing now assert isolation and
preservation rather than Projector-specific refusal. No license was selected.
