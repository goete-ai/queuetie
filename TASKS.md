# Task catalogue

This file owns task definitions and completion checkboxes.
Use `queuetie add`, `queuetie edit`, `queuetie remove`, and `queuetie done` to maintain it.

## Sequence bootstrap — Sequences and self-hosted planning

<!-- sequence: {"items": ["00.01", "00.02"]} -->

Deliver and verify the small sequence prerequisite, then initialize queuetie’s own catalogue through its public CLI. Only these bootstrap items are eligible to be marked done in the 0.4.0 delivery; recording future work is not implementing it. Root TASKS.md is the evolving authority; scripts/backlog-seed.json is only the frozen creation input.

## Sequence integrity — Trustworthy journals, recovery, reads, and comparison

<!-- sequence: {"items": ["01.01", "01.02", "01.03", "01.04", "01.05", "01.06", "G01.1"]} -->

First repair the concrete 0.3.0 audit findings. Establish journal parsing, evidence-aware checks, distinct completion cycles and recoverable publication before lifecycle consumers depend on them. Then make cooperating reads coherent and compare all authoritative metadata. No database, distributed lock service or fabricated historical evidence.

## Sequence lifecycle — Correct mistakes without losing history

<!-- sequence: {"items": ["02.01", "02.02", "02.03", "02.04", "G02.1"]} -->

Implement impact inspection, reopening, restoration of the same archived identity and readable lifecycle history. Begin after the usable integrity interfaces named on each task, not an artificial wait for every unrelated integrity change. Preserve completion messages and require explicit choices for affected completed gates; never silently cascade.

## Sequence discovery — Find and inspect existing work

<!-- sequence: {"items": ["03.01", "03.02", "03.03", "G03.1"]} -->

Give status a searchable catalogue, including completed and removed items, then expose reverse dependencies and sequence-order explanations. Status describes what exists; plan recommends what to work on next. No resurrected synonyms, query language, saved-report subsystem or analytics platform.

## Sequence capture — Capture and author tasks with little bookkeeping

<!-- sequence: {"items": ["04.01", "04.02", "04.03", "04.04", "G04.1"]} -->

Add safe automatic IDs, a three-task small-project workflow, composable standard input and explicit editor invocation. Advanced groups, gates and work units remain optional concepts. Explicit IDs and noninteractive commands stay available; descriptions never execute as code.

## Sequence waiting — Postpone work without requiring Git

<!-- sequence: {"items": ["05.01", "G05.1"]} -->

Make indefinite, reasoned postponement work in ordinary directories and Git checkouts while preserving the existing commit-based mode. External waits are deferral reasons, not a second dependency subsystem. Date-based waiting is an optional follow-up; due dates, reminders and schedulers are outside this core sequence.

## Sequence polish — Predictable CLI contracts and small conveniences

<!-- sequence: {"items": ["06.01", "06.02", "06.03", "06.04", "G06.1"]} -->

Specify machine-readable results/errors, consistent safe previews, a few persistent defaults and shell completion. Reuse the same commands and validators as interactive work. Do not turn configuration into a rules engine or JSON output into a hosted API.

## Sequence release — Verify and document a complete small product

<!-- sequence: {"items": ["07.01.1", "07.02", "07.03", "07.01", "G07.1"]} -->

Verify the declared Python/POSIX support matrix, installation and source distributions; then close a bounded user-workflow and scope crosswalk. Required delivery includes Groups 01–07 only. Optional Group 90 neither blocks release nor becomes approved implementation merely by appearing in the backlog. Stop expanding scope without a concrete user need.

## Sequence followups — Optional, demand-led improvements

<!-- sequence: {"items": ["90.01", "90.02", "90.03", "90.04"]} -->

These lower-priority items are explicitly excluded by default. Date-based deferral, small progress notes and explicit batches may follow core delivery; labels require demonstrated need after search and grouping are usable. None enables deadlines, recurrence, discussions, custom fields or arbitrary workflows. Review priority between items rather than treating this list as a commitment.

## 00 — Tasks

<a id="todo-00-01"></a>

- [x] **00.01 — Add explicit named sequences to the existing command vocabulary**

<!-- task: {"requires": [], "after": [], "priority": 0, "unit": null} -->

**Outcome:** Represent real ordering in the authoritative catalogue, without introducing synonymous verbs or another database.

**Implementation scope:**
1. Store each sequence once in TASKS as a stable lowercase name, title, description and ordered list of live task IDs. Use add/edit/remove/status with an explicit sequence selector, and allow task creation to append to a named sequence in the same publication.
2. Translate adjacent members into labeled ordering edges in the existing dependency graph. Enforce order during planning, selection and completion; reject cycles, duplicate membership, unknown IDs, incompatible joint units, optional-to-required dependencies and inconsistent completed prefixes.
3. Preserve task definitions and DONE during sequence edits/removal. Require explicit membership edits before task retirement, expose ordered progress, and regenerate TODO using the existing writer lock and conflict checks.

**Acceptance criteria:** New and installed CLIs can create, inspect, revise and remove a sequence. Invalid requests do not publish task or journal changes. No old command spellings or hidden aliases reappear.

**Verification and completion evidence:** Run sequence graph/CLI tests, concurrent append and interruption regressions, the existing suite, and installed-package checks. Record actual results before completing this item; do not claim completion of the future lifecycle or integrity work.

**Dependencies and boundaries:** This is the prerequisite explicitly requested for self-tracking. A sequence orders individual tasks; it is not a joint work unit, automatic task executor or new numeric group.

<a id="todo-00-02"></a>

- [x] **00.02 — Initialize and verify queuetie’s own detailed backlog through its CLI**

<!-- task: {"requires": ["00.01"], "after": [], "priority": 0, "unit": null} -->

**Outcome:** The source root contains a working task catalogue, generated remaining-work view, completion journal, state and explicit optional policy created by queuetie itself.

**Implementation scope:**
1. Use init, add --sequence and add --in-sequence, with description-file inputs, to create every planned task and its actual dependency metadata. Retain the creation input and subprocess transcript so the method is reproducible without direct file generation.
2. Cover every recommendation from the feature audit, including lower-priority ideas and deliberate exclusions. Give items concrete deliverables, acceptance criteria, focused verification obligations and dependency rationale; do not convert speculative labels or deadline management into core requirements.
3. Keep unimplemented work pending. Record bootstrap completion via done with actual implementation/test evidence, keep future selection clear, and validate generated TODO plus sequence membership and acyclicity in a fresh extraction.

**Acceptance criteria:** Every seed item is present once with its full description, ordered membership and declared prerequisites. Optional work is excluded from the normal plan; recording the roadmap does not claim any of its features are delivered.

**Verification and completion evidence:** Exercise the real command-driven seeder in a disposable directory, verify its safe refusal to overwrite initialized data, check the source-root catalogue and generated view, and include all sources/tests/generated files in the bundle.

**Dependencies and boundaries:** Depends on usable sequences. The frozen seed is reproducibility input only; subsequent implementation must edit root TASKS through queuetie, not rerun a generator over user changes.

## 01 — Tasks

<a id="todo-01-01"></a>

- [x] **01.01 — Parse and validate managed completion records without altering handwritten history**

<!-- task: {"requires": [], "after": [], "priority": 5, "unit": null} -->

**Outcome:** A reusable read-only journal parser distinguishes trustworthy managed records from ordinary Markdown and malformed evidence.

**Implementation scope:**
1. Parse task sections, managed opening/closing markers, recorded timestamps and commit provenance, and payload bytes without executing content or rewriting whitespace. Preserve separate treatment of handwritten notes, fenced examples and machine-managed content.
2. Reject invalid UTF-8, duplicate/conflicting managed identities, mismatched or unterminated markers, malformed IDs and payload-hash mismatches with locations and task IDs. Specify normalization precisely so CRLF and non-ASCII evidence cannot create false integrity claims.
3. Expose structured records to checking, lifecycle history and completion recovery. Missing historical provenance is explicitly unknown rather than inferred from filenames, present HEAD or the filesystem timestamp.

**Acceptance criteria:** Valid mixed handwritten/managed journals round-trip untouched; altered managed payloads and structural corruption are observable errors. Read-only inspection changes neither bytes nor mtimes.

**Verification and completion evidence:** Turn the audit’s altered-payload and non-UTF-8 DONE cases into focused failing-then-passing regressions. Cover fenced marker examples, duplicate headings, partial records, Unicode and CRLF, with assertions on diagnostics and unchanged input files.

**Dependencies and boundaries:** The 0.3.0 audit established that check currently misses these failures. This item supplies the parser; 01.02 owns project validation policy and 02.04 owns presentation. It must not manufacture messages for manually checked tasks.

<a id="todo-01-02"></a>

- [x] **01.02 — Make check validate journal presence, managed evidence, and unresolved operations**

<!-- task: {"requires": ["01.01"], "after": [], "priority": 5, "unit": null} -->

**Outcome:** A successful project check no longer overlooks missing or corrupted completion evidence or unfinished publication.

**Implementation scope:**
1. Use the journal parser to validate the configured DONE path, managed task identity references, recorded payload integrity and applicable state/journal consistency. Include configured nested paths and archived task identities rather than hard-coded filenames.
2. Define clear diagnostics for manually checked/imported tasks with no machine-managed evidence. Provide an explicit strict-evidence mode where useful; distinguish unknown historical evidence from damage to a record whose existence is tracked.
3. Keep generated-view checking separate from evidence checking while checking unresolved operation receipts in normal validation. Report recoverable interruption with a concrete safe action; never claim an incidental journal entry proves the current checkbox is correct.

**Acceptance criteria:** The missing-DONE, altered-message and invalid-UTF-8 probes no longer silently pass the applicable checks. Imported or manual completions retain their truthful provenance and are not automatically rewritten.

**Verification and completion evidence:** Exercise check and check --generated against fresh, manually edited, imported and interrupted projects. Assert exit codes, diagnostics, strict-mode behavior, configured paths and complete absence of filesystem mutations.

**Dependencies and boundaries:** Depends on 01.01’s parser. Receipt checks grow with 01.04; this item must expose an integration seam rather than declaring recovery complete. Lifecycle history may legitimately include old completions on pending tasks.

<a id="todo-01-03"></a>

- [x] **01.03 — Give each completion cycle an identity distinct from message content**

<!-- task: {"requires": ["01.02"], "after": [], "priority": 5, "unit": null} -->

**Outcome:** A retried completion is idempotent, while a genuine later completion records a new event even when the message is identical.

**Implementation scope:**
1. Represent completion cycles and operation identities explicitly in the file-based state/journal contract. Keep a payload digest for integrity, but stop treating that digest alone as the identity of all future completions.
2. Define normal done, retry-after-success, interrupted retry and a later reopened cycle. Preserve the explicit no-message payload and required-message default; the tool records the supplied claim without certifying it.
3. Retain earlier handwritten and managed evidence and identify old imported records honestly. No compatibility aliases or arbitrary migration framework are required; explicitly document the accepted on-disk contract and recovery expectations.

**Acceptance criteria:** A second invocation for the same operation adds no duplicate record, but completion after a real reopen creates a second distinct record with an identical message or identical --no-message choice.

**Verification and completion evidence:** Add focused same-message and no-message cycle tests, concurrent duplicate invocation, differing-message conflict tests and managed-payload corruption checks. Use an explicit cycle fixture until the public reopen consumer lands, then rerun through that command.

**Dependencies and boundaries:** Depends on parsed journal identities and validation policy. 02.02 owns public reopening; this item defines the shared cycle mechanism without introducing a generic event-sourcing or undo platform.

<a id="todo-01-04"></a>

- [x] **01.04 — Recover interrupted completion publication from an explicit durable receipt**

<!-- task: {"requires": ["01.03"], "after": [], "priority": 5, "unit": null, "labels": ["publication-review"]} -->

**Outcome:** An interruption between DONE, TASKS, state and TODO is recognized and safely recoverable through sync or an exact retry.

**Implementation scope:**
1. Extend the existing receipt-based publication approach with completion intent, cycle/operation identity and exact before/after input identities. Validate the full proposal before publishing and preserve evidence-first checkbox ordering.
2. Define recovery at every publication boundary, including failure after replacement/fsync. Readers diagnose pending work without recovering it; unrelated writes cannot accidentally finish another request. Exact retries converge once.
3. Make sync inspect the receipt and roll forward only recognized generations. Refuse noncooperating editor conflicts, changed messages or mismatched config/policy without overwriting them; report what was committed and what remains.

**Acceptance criteria:** The audit’s DONE-first interruption no longer leaves a silently accepted ambiguous project. Recovery does not mistake an old completion for a current one and never writes a completed checkbox before its intended evidence.

**Verification and completion evidence:** Inject failures before and after each write for ordinary/no-message completions, run sync and exact retries, and verify one event, one checked task and a current TODO. Add conflicting editor generations, concurrent completions and reader-during-interruption cases.

**Dependencies and boundaries:** Depends on cycle identity and journal validation. Reuse storage primitives and removal lessons; no database, transactional filesystem claim or automatic rollback of arbitrary editor changes.

<a id="todo-01-05"></a>

- [x] **01.05 — Give cooperating readers a coherent validated project snapshot**

<!-- task: {"requires": ["01.04"], "after": [], "priority": 10, "unit": null} -->

**Outcome:** A single queuetie inspection cannot combine a catalogue from one publication with state or journal data from another.

**Implementation scope:**
1. Choose shared locking or validated snapshot retry against the actual publication protocol. Specify when a reader waits, retries or reports unresolved publication, and avoid introducing writes or new lock-file creation as a side effect of a read-only command.
2. Capture TASKS, state, journal, config/policy and applicable Git identity consistently enough for status, plan, check and compare. Editor-driven changes that do not honor locks must be detected where possible with an honest remaining race boundary.
3. Keep writer/editor interactions bounded and avoid deadlocks through nested operations or read-to-write upgrades. Reuse already captured inputs rather than repeatedly rereading files within one result.

**Acceptance criteria:** Cooperating readers return one valid snapshot or an explicit recoverable conflict, not a mixed result or fabricated completion. Reading an unwritable initialized project remains supported where no mutation is required.

**Verification and completion evidence:** Use synchronization barriers to pause a writer at each publication step while readers run; assert coherent results or documented diagnostics without arbitrary sleeps. Cover missing lock files, read-only directories, interrupted receipts and stable captured Git identity.

**Dependencies and boundaries:** Depends on the completion receipt contract. Local POSIX filesystem semantics remain the supported boundary; distributed locking and arbitrary network-filesystem durability are not promised.

<a id="todo-01-06"></a>

- [x] **01.06 — Compare authoritative scheduling metadata and sequence order as well as task prose**

<!-- task: {"requires": ["01.05"], "after": [], "priority": 10, "unit": null} -->

**Outcome:** Read-only comparison detects material definition, lifecycle and scheduling changes instead of ignoring metadata-only differences.

**Implementation scope:**
1. Compare priority, requires, after and joint-unit membership with defined set/order semantics, alongside titles, descriptions, task presence and completion state. Compare sequence names, titles, descriptions and member order now that sequences are authoritative.
2. Remove normalization shortcuts that silently rewrite arbitrary TODO/TASKS text in user prose. Distinguish cosmetic formatting from semantic content with documented rules, and reject invalid incoming metadata rather than substituting defaults.
3. Return deterministic structured differences and appropriate process status for identical, different and invalid inputs. Preserve both catalogues and do not apply a merge, rename identities or import an external issue service.

**Acceptance criteria:** Priority-only, dependency-only, work-unit-only and sequence-order-only changes are reported. Equivalent metadata key ordering is not a false difference; prose filenames are not silently normalized into equivalence.

**Verification and completion evidence:** Promote both audit comparison probes to regressions, then cover edge additions/removals, task removal, empty catalogues, sequences, Unicode/CRLF, malformed incoming records, reproducible JSON ordering and zero byte/mtime changes.

**Dependencies and boundaries:** Depends on coherent snapshot reading. Comparison stays a focused inspection verb, not a bidirectional synchronization or merging framework. 06.01 owns shared machine-error formatting.

<a id="todo-01-07"></a>

- [ ] **01.07 — Document or expose API v1 commit-lifetime deferral**

<!-- task: {"requires": [], "after": [], "priority": 60, "unit": null, "disposition": "unplanned"} -->

Observed while implementing queuetie-tui 03.02 through API v1. PYTHON-API.md lists defer native ident/reason/lifetime/count as appropriate, but does not give a supported recipe for CLI --for-commits N. Public probes: Project.command("defer", {"ident":"01.01", "reason":"Wait", "count":2}, dry_run=True) succeeds with deferral.after.mode=indefinite and for_commits=null; for_commits, commits, mode and lifetime keyword arguments are rejected as unexpected. Date deferral with until works. No tracker internals were inspected, and the client does not send count with guessed semantics.

Please document and qualify the exact supported API v1 arguments for all three deferral lifetimes; if commit mode is not expressible, expose it. Avoid silently converting an explicitly requested commit wait into an indefinite wait. Acceptance: a public-API-only example on a Git-backed disposable project previews/applies a two-commit wait with the same refusal/result semantics as documented CLI JSON, including positive-count/no-HEAD validation and guarded stale-review refusal. Give an explicit input-shape example in PYTHON-API.md or STATE-PREVIEWS.md.

Priority 60; unplanned follow-up. TUI 03.02 can deliver its required select/defer/undefer/done workflows with documented indefinite/date waits, while leaving commit-count entry unavailable pending a supported recipe. Probe records: /tmp/queuetie-tui/verification/03.02-fj3ttp87/evidence/*probe.json; retained with the TUI verification case when completed. Core HEAD 59870a949803312bd19274ff90e2f21d3033b7ce.

<a id="todo-01-08"></a>

- [ ] **01.08 — Frame streamed CLI text before remote reviewed publication**

<!-- task: {"requires": [], "after": [], "priority": 60, "unit": null, "disposition": "unplanned", "labels": ["cli", "input-integrity", "ssh"]} -->

**Outcome:** CLI JSON clients can stream large descriptions, notes and completion evidence without accepting a truncated but valid prefix as the reviewed request.

**Finding:** queuetie-tui 06.03 reproduced a native note preview containing BEGIN plus END, followed by an actual SSH invocation of note --message-file=- --expected-revision=<generation> with EOF after the valid BEGIN prefix. Native command exited 0 and history recorded only the prefix. This is the existing stdin EOF contract, not a generation-token failure: the revision binds project inputs, not the body. Raw command, stdout/history and limits are retained for 06.03 under /tmp/queuetie-tui/verification/06.03-7hsqzy44/evidence/core-stdin-probe (temporary; the TUI Ledgislate case will retain it).

**Scope:** Design and document an optional native framing or expected-byte-length/digest contract for CLI text inputs; validate the complete input before publication. Preserve Unicode/multiline bytes and normal native normalization. Bind framing assertions to preview/apply intent and keep typed diagnostics, expected revisions, keyed-note retries and gate acceptance semantics. Do not require remote client helpers or raw tracker writes.

**Acceptance:** EOF/truncation, length/digest mismatch, invalid UTF-8 and interruption before complete input produce no mutation. Complete input has the same result/refusal as existing native operations. Real stdin/SSH tests cover loss before and during acquisition and concurrency before publication. Document finite bounds and safe recovery.

**Priority/boundary:** Priority 60, unplanned capability proposal. Larger streaming authoring in queuetie-tui requires this contract. Current 06.03 uses the supported literal CLI operands in a complete SSH exec request, limited to 64 KiB after quoting, and refuses oversized inputs without writing; it does not depend on a private framing workaround. No core implementation or task completion is requested by this capture.

<a id="todo-01-09"></a>

- [ ] **01.09 — Bound large-project milestone status latency for remote clients**

<!-- task: {"requires": [], "after": [], "priority": 30, "unit": null, "disposition": "unplanned", "labels": ["api", "performance"]} -->

**Problem:** During queuetie-tui 06.04 diagnosis on a real 1,428-task tracker, the supported remote CLI command `queuetie --root PROJECT status --milestone --json` exceeded the TUI's 30-second command deadline. Version/status/watch worked; bounded inventory pages took roughly 6–12 seconds each. The exact timing/command/error capture is under /tmp/queuetie-tui/verification/ssh-startup-o4h19dim/evidence/latour-browse/28.command.json. The corresponding TUI repair loads only the requested view and 50 task rows, so a slow unrequested milestone query no longer prevents initial browsing.

**Investigation/scope:** Reproduce large-project milestone-summary cost with public API/CLI inputs, profile native work and output separately from SSH overhead, and optimize or expose a documented bounded summary/paging capability as needed. Retain scoped acceptance, readiness and canonical IDs. Do not require clients to read tracker internals or synthesize native reports.

**Acceptance:** Document and verify a practical latency/output bound for large milestone listings, preserve public-report parity, and retain a scalable reusable fixture and measured results. This is a prioritized follow-up, not a claim that the slow remote installation has been repaired or that a particular algorithm is at fault.

<a id="todo-01-10"></a>

- [ ] **01.10 — Expose coherent batched read reports for remote UI caches**

<!-- task: {"requires": [], "after": [], "priority": 40, "unit": null, "disposition": "unplanned", "labels": ["api", "performance", "ssh"]} -->

**Need:** queuetie-tui 07.08/07.10 proposes loading a coherent task/relationship cache and keeping it current over SSH so detail, tag and graph navigation need not issue a new expensive command for each interaction.

**Observed public boundary:** API v1 Project.capture creates an in-process Snapshot with native inventory/status/dependencies/plan/container queries. Documented CLI status --all is a complete single-report inventory, and watch --json provides revision start/change envelopes, but the documented facade has no portable Snapshot export/import or coherent multi-query bootstrap/subscribe transport. Do not serialize Snapshot internals, copy tracker files or reimplement scheduling to fill this gap. Full inventory alone may suffice for some views; preserve it as the simple fallback.

**Proposed scope:** An additive, documented read-only batch/bootstrap interface returning selected native reports from one capture/revision, with capability/schema negotiation and a supported handoff to causal changes. Prefer detached public reports over a new client-side scheduler. Explicitly support large task descriptions and effective relationship/barrier data needed for graphs, and a native forecast when requested, while making expensive histories/containers optional. Bounded/chunked responses need completeness and consistent revision semantics, cancellation and a documented restart path when no retained generation is available.

**Acceptance for a future implementation:** API/CLI parity against the same capture, no mixed-generation results during concurrent writers, a bootstrap/watch handoff without missed changes, explicit limits/omitted values/reset recovery, and no tracker writes or private-state exposure. Measure first-result/full-cache latency, bytes, capture/query count and memory on 1,500+ task projects. Keep core dependency-free and existing clients working; any TUI cache may derive presentation indexes but not silently substitute different planning/filter semantics.

**Priority/context:** Unplanned capability proposal, priority 40 after the 07.08 measurements, requested by the TUI workspace discussion. Related core 01.09 records a real 30-second milestone-status timeout; this batch proposal does not replace that performance repair. Deliverable selection needs a supported interface decision; no implementation or completion is claimed here. Sources: docs/PYTHON-API.md, docs/DISCOVERY.md and docs/CHANGE-REPORTS.md.

**07.08 measured refinement (2026-10-26):** The 1,502-item / 3,077-effective-edge seed 715 fixture matched native reports over real loopback SSH. Single documented status --all was 4,290,688 bytes (1 command, p50/p95 1.946/2.218 s with an explicit test-only 32 MiB response bound), exceeding the current TUI 1 MiB cap. An installed API-v1 experiment returned first 50 planned/pending rows, native next/refusal, complete inventory, native 20-unit forecast request, eight native tag reports, and one context/dependency report from one capture: bulk first/cache p95 9.572 s and about 9.063 MB; first-view-first p95 4.443 s, covered-cache p95 11.541 s and about 9.204 MB. Both used 1 SSH command / 14 native queries; actual cancellation 40.500 ms and worker peak <= 110.157 MiB. Hydration input p95 161.028 ms missed 50 ms; the tested default remains demand loading. These are bounded prototype/memory-sink results, not portable client transport or physical-display qualification.

**Required refinement before a TUI can enable hydration:** Make requested-view report ordering explicit; bound both chunks and aggregate bytes/count/time, with completeness tokens per requested native query/forecast prefix, cancellation/backpressure and one-generation identity. Specify a gap-free revision/cursor handoff or explicit inability/restart, including concurrent publication, omitted values, coalesced/scoped/reset reports, HEAD/day/lease changes and interrupted native publication. A result must not imply all arbitrary queries/graph/acceptance/history coverage merely because inventory is complete. Enforce native sorting/filtering/forecast authority and compatibility fallback. Do not ship an unbounded JSON object or undocumented Python script as a client API. Measure both consumer responsiveness during chunk admission and producer query/capture cost on the shared fixture; report unavailable physical/client integration work separately.

**Follow-through:** Related TUI 07.17 is an unplanned integration proposal dependent on TUI 07.08 and availability of this documented core capability. This core item remains unplanned at priority 40; no interface implementation or promotion is implied. Evidence is retained in /tmp/queuetie-tui/verification/07.08-snapshot-u9xmr3xf, with candidate/core hashes, exact commands and raw JSON/terminal records; TUI 07.08 progress will cite the Ledgislate case/results. The temporary path is not a durable substitute for those owned ledger artifacts.

**Split (2026-11-27):** An implementor on another project asked for fast repeated reads from scripts. That smaller, script-facing read loop is planned as 48.05, with its interface decided in 48.01. This item keeps the remote UI cache and bootstrap scope.

<a id="todo-01-11"></a>

- [ ] **01.11 — Expose supported notification targets and semantic wakeup deadlines**

<!-- task: {"requires": ["45.01"], "after": [], "priority": 40, "unit": null, "disposition": "unplanned", "labels": ["api", "performance", "watch"]} -->

**Need:** queuetie-tui 07.09 is evaluating optional filesystem-event wakeups around public Project.probe/changes. API v1 and CLI revision/watch provide authoritative revisions but no documented complete watch-target plan or next semantic time boundary. CLI status files is a useful file-location summary, not a contract covering config/optional files, Git common-dir/worktree refs/packed refs, absent/recreated parents, recovery artifacts or UTC/claim lease wakeups. Clients must not inspect tracker or Snapshot internals or assume a recursive ordinary-root watch is complete.

**Scope:** Define an additive read-only API/CLI JSON notification plan, bound to project/capability/revision, for external event adapters. Supply supported target directories/files (including external Git identity inputs and nonexistent-parent coverage), plan invalidation/reconfiguration semantics, and a native next-deadline or conservative maximum reconciliation interval covering UTC day and earliest active lease expiry. Return explicit unsupported/uncertain states. Events stay wakeup hints; native probe/change reports own all semantics. Core stays dependency-free and existing polling/watch clients keep working.

**Acceptance:** Public API/CLI parity; alternate configured locations; nested Git roots, worktrees and common dirs; atomic replace/rename/delete/recreate; root/config/optional-policy changes; interrupted native publication; time-only UTC/lease transitions; bounded planning cost and no private state exposure. Document periodic reconciliation, event loss/overflow and fallback semantics. Use 1500+ task fixtures and exact revision/causal parity. Coordinate with core 01.10's portable helper/bootstrap without making either implementation silently mandatory.

**Disposition/priority:** Unplanned, priority 40. Needed before a portable client may rely on selective notification targets or relax its existing time-driven safety polling. TUI 07.09 will record measured whole-root experiments using explicit test-owned targets; this proposal is not an implementation or a blocker to that investigation.

<a id="todo-01-12"></a>

- [x] **01.12 — Reduce unchanged revision-probe cost on large projects**

<!-- task: {"requires": ["45.01"], "after": [], "priority": 25, "unit": null, "labels": ["api", "performance", "watch"]} -->

**Finding/owner:** TUI 07.09's local notification investigation observes that unchanged native Project.changes(snapshot) / probe work dominates the existing one-second local polling budget on the shared 07.15 1,500-task, 3,077-edge fixture. The retained 07.15 macOS client idle sample was 16.626% CPU; 07.09 is collecting separate macOS/Linux paired cohorts under /tmp/queuetie-tui/verification/07.09-watch-j0r8dxma. The current five-second Linux baseline sample also exceeds the predeclared <5% client idle CPU budget. No catalogue queries, full captures, layout work or terminal writes occur during those idle polls. Absolute I/O bytes/syscalls and isolated core-only CPU are not established by process block counters. Investigate the native unchanged probe cost, not a TUI rendering workaround.

**Scope:** Profile public Project.probe/changes and CLI revision/watch on the same stable large inputs. Separate file observation/hash/decoding, revision/time evaluation, lock/publication checks and process overhead. Implement a measured core optimization if chosen, preserving authoritative opaque revision and causal-change semantics for existing API-v1 and CLI clients. TUI consumers must not parse tracker internals or implement their own mtime/time-based revision. Coordinate with core 01.11's supported target/deadline plan; do not make fswatch a mandatory core dependency or merely move polling into a daemon and call it free.

**Dependencies/priority:** Requires 45.01; priority 25, unplanned pending selection. 07.09 is an investigation and does not silently implement this optimization. Final measurements and Ledgislate references will be linked from its repository decision.

**Acceptance:** Retain pre-optimization raw measurements and use the same seeded 1,502-row/3,077-edge fixture, declared Python/OS/core identities, one-second polling and three paired idle/burst samples on macOS and Linux. Demonstrate unchanged public responses and native CLI/API parity; unchanged probes must avoid full catalogue parsing/query work and all writes. Aim for the existing <5% client idle CPU bound in the actual TUI, reporting core-only and total client/child costs separately and naming unavailable counters. Preserve detection of atomic replacement, content restored with misleading size/mtime, rename/delete/recreate, configured paths, optional policy, external Git/worktree changes, UTC day and lease expiry without filesystem writes, active/interrupted publication and coherent recovery refusals. Keep documented read-only guarantees and stale-cursor/reset behavior. Record actual outcomes and source-bound evidence; never weaken correctness or time freshness to manufacture a cheaper probe.

<a id="todo-01-13"></a>

- [ ] **01.13 — Expose an optional client-owned query and watch session**

<!-- task: {"requires": ["01.10", "45.01"], "after": [], "priority": 45, "unit": null, "disposition": "unplanned", "labels": ["api", "performance", "ssh"]} -->

**Need:** TUI 07.10 evaluates amortizing capture/process startup across queries while retaining native causal reports over one client-owned SSH channel. Core 01.10 covers coherent bootstrap/batch semantics, but there is no documented duplex query/watch session command with owned lifetime, cancellation and bounded backpressure. Do not ship a client-injected script or read private tracker storage as a substitute.

**Scope:** An optional additive, dependency-free native session transport over SSH stdio, capability/version negotiated, one project/optional-policy identity and session nonce. Reuse 01.10 for coherent requested-report bootstrap, then ordered native changes with explicit revision, sequence and completeness. Bound frames, aggregate queued bytes, outstanding requests, query cost and retained generations. Define duplicate/request replay, gap/reset recovery, cancellation acknowledgements versus actual in-call cancellation, heartbeat/idle expiry and disconnect behavior. Immutable snapshots and expected-revision write preview/apply remain authoritative; a read-only session may explicitly refuse writes and leave existing CLI mutations in use.

**Ownership:** Default to one channel-owned process per client, no port or daemon installation. EOF, channel loss, idle expiry and normal stop release only that session's resources. Never stop another client's process or terminate an uncertain write. If sharing is proposed later, scope identity by authenticated OS principal, project/config/policy and protocol; use server-issued leases, authorization and per-client bounds, and separately specify host service installation/upgrade/authentication. Retain ordinary CLI plus watch fallback for unsupported cores.

**Dependencies/priority:** Requires 01.10 and 45.01; priority 45, unplanned. This is a capability proposal before the TUI experiment, not authorization for a persistent service. Core 01.11's target/time plan is needed only for optional notification wakeups; retain one-second native polling without it.

**Acceptance:** API/CLI parity and coherent bootstrap/change handoff under concurrent writers, bounded malformed/oversized/flooded input/output, slow-reader backpressure, request cancellation and idempotent cleanup, client crash/EOF/idle expiry, independent concurrent clients, stale sessions and reconnect. Keep cached data explicitly stale/read-only and forbid blind mutation replay. Compare startup and steady CPU, sampled/peak memory, native capture/query counts, SSH command count and response latency on the shared 1,500-task TUI fixture; retain failures and measurement boundaries. Required behavior must be documented and available as a native command before client activation.

<a id="todo-01-14"></a>

- [ ] **01.14 — Investigate public writer cost on large projects with active readers**

<!-- task: {"requires": [], "after": [], "priority": 25, "unit": null, "disposition": "unplanned", "labels": ["api", "performance"]} -->

**Outcome sought:** Determine and bound the public API cost of a single-field edit on a large tracker while a documented reader is active. This is a core performance investigation proposal; it does not adopt a cache, watcher or helper design.

**Observed failure:** G07.1's 1,502-item/3,077-edge seeded workspace fixture timed out at its 180-second writer safety deadline. Six public preview/apply/probe cycles ultimately completed in 51.088, 40.852, 40.773, 38.631, 46.376 and 33.691 seconds wall time. Writer-thread CPU was 8.975–10.019 seconds per cycle, excluding other reader-thread CPU but including the whole preview/apply/probe cycle. This does not isolate apply alone. The warm production reader used Project.changes/capture/status/inventory with a 25 ms stress admission loop; inclusive Project.changes calls reached 24.430 seconds. No valid final publication-to-reader freshness measurement was obtained because polling stopped at timeout. All disposable titles were restored through the API and native fixture validation passed.

**Environment/reproduction:** Python 3.14.5, macOS 26.6.2 arm64; core HEAD a99e8f70f779bddc18062828d28304059f929641, actual source-set sha256 154fa8627d5da8ff3f0b144cfb3d16cbaeebf7f69810ae28da4c593c1963f3bd; API v1/core 0.21.0. Host load was uncontrolled (initial 24.9/27.9/26.2); no quiet-host or unchanged-HEAD A/B reproduction is claimed. Exact source identities, public calls, thread CPU/publication samples, raw trace and driver are retained in /tmp/queuetie-tui/verification/G07.1-rows-m27cna8v/writer-final and writer_probe.py. Driver invocation: PYTHONPATH=src:tests:../queuetie/src /tmp/queuetie-tui/verification/05.01-80blvmff/final/wheel314/bin/python -B /tmp/queuetie-tui/verification/G07.1-rows-m27cna8v/writer_probe.py, from queuetie-tui. Ledgislate candidate qual_2f2cb996a6608667c80ad655350f9521; result reference follows in a note after owned evidence import. Reusable inputs are queuetie-tui/tests/performance_fixture.py, seed 715/count 1500; captured state is not a required fixture source.

**Implementation scope:** First reproduce and separate preview, apply, revision probe, observer, competing-reader and scheduling costs through the supported API/CLI. Compare idle-reader and warm-reader cases on fixed input sizes before choosing a core optimization. Do not infer a lock defect or bypass native publication semantics from inclusive durations. Core 01.12 owns unchanged probes and 01.10 coherent read batches; coordinate rather than duplicating their interfaces. TUI 07.20 owns reader convergence after the final publication.

**Acceptance / verification:** Retain exact core/input/runtime identities and all failures; measure at least three repeated single-field and six-edit campaigns on the shared small/1500 fixtures with and without the reader, including writer-thread CPU and per-operation wall time. Declare latency/resource targets before implementing an optimization, retaining the existing TUI <2 s publication-to-admission bound as a separate constraint. Preserve reviewed revisions, stale refusal, atomic publication/recovery, no-op behavior, causal changes, API/CLI parity and read-only guarantees. Test changed behavior and supported deployment paths; report unobservable counters and reference-host limits explicitly.

**Boundary:** Priority 25, unplanned pending a core planning decision. No core implementation, prerequisite change, TUI scope expansion or acceptance waiver follows from this capture.

<a id="todo-01-15"></a>

- [x] **01.15 — Stop idle watch processes when their output consumer disconnects**

<!-- task: {"requires": [], "after": [], "priority": 10, "unit": null, "labels": ["cli", "performance", "resource-lifetime", "watch"]} -->

G07.1 found idle native watch processes surviving their consumers. Fifteen watch
processes still referenced disposable queuetie-tui verification projects; fourteen
had parent PID 1, with elapsed lifetimes of roughly one to five hours and ongoing
CPU use. Their exact filtered process records are retained in
`/tmp/queuetie-tui/verification/G07.1-writer-boundary-lrbn1e08/surviving-fixture-watchers.json`.
This is a resource-lifetime defect, distinct from 01.12's cost per revision probe
and 01.13's optional query-session proposal. No undocumented tracker or remote
shell workaround was added to the TUI.

A direct reproduction using the documented CLI starts `watch --interval .25
--limit 100 --json` on a disposable 42-item tracker, reads its valid start
envelope, closes the stdout consumer, and observes the process still running
after three seconds with an unchanged tracker. The reproduction always terminates
and reaps the process it created. Exact command, start envelope, process state,
cleanup and input fingerprint assertion are retained in
`watch-pipe-reproduction.json` and `watch-pipe-command.json` beside the script.
Ledgislate case: `qual_0483038a7a8020d1cea9d33c243231fd` under
`/tmp/queuetie-tui/ledgislate` (manually imported provenance).

Investigate and deliver a supported watch-consumer lifetime contract. An idle
watch must stop after its output consumer goes away, including an SSH client
cancellation/disconnect; it must not need another tracker change to notice the
closed output. Preserve documented CLI JSON v1 start/change/error envelopes and
revision semantics. Do not add unsolicited heartbeat envelopes, require private
storage inspection, or make a speculative daemon/session architecture a prerequisite.
If a distinct bounded lease or disconnect capability is needed, expose and
document it through the supported API/CLI for the TUI to consume.

Acceptance: on disposable small and 1,500-item fixtures, run repeated start/idle/
disconnect cycles via a pipe and real loopback SSH. With a 250 ms interval, require
no live native watcher within two seconds of consumer loss, no growing process or
descriptor count, and no continuing probe CPU. Include unchanged and concurrently
modified trackers, normal SIGINT/termination, existing timeout/max-report options,
valid output/error envelopes and read-only fingerprints. Record exact process
ownership and cleanup; do not kill unrelated processes. Report platform limits
explicitly. The task is an unplanned priority-10 follow-up, not a waiver or an
automatic expansion/completion of queuetie-tui G07.1.

<a id="todo-01-16"></a>

- [x] **01.16 — Expose captured revision identity on bounded CLI read reports**

<!-- task: {"requires": ["45.01"], "after": [], "priority": 25, "unit": null, "labels": ["api", "performance", "ssh"]} -->

**Outcome:** Expose the generation identity of individual native CLI read reports so remote clients can validate coherent report sets without separate full revision probes around every read. This is a required repair for queuetie-tui G07.1 / 07.20, not adoption of snapshot hydration or a helper.

**Observed failure:** On the shared seed-715 1,502-item fixture, TUI overlap/cancellation repairs preserve native parity but SSH writer convergence remains 2515.204 / 2894.368 / 2705.201 ms against the predeclared <2000 ms target. Each separate CLI read captures and parses the tracker, including the before/after probes; the versioned CLI currently returns report data without its capture revision. Evidence: /tmp/queuetie-tui/verification/G07.1-query-cost-9p78_bh0, Ledgislate qual_aed0cf0d4047e7d678abef2f21581023. The prior supported API already returns QueryResult.root/revision/data; the TUI must not read private storage or ship remote Python snippets.

**Implementation scope:** Add a documented, bounded read-only CLI command for the existing API-v1 status, inventory and next_task reports, including same-capture root/revision/cursor and typed report refusals. Advertise its version/methods in the documented watch start event so older clients ignore it and newer clients can fall back against older cores. Strictly validate method/args/options before dispatch; bind only supported public methods, keep existing commands unchanged, and bound request/response bytes. No scheduler, cache serialization, batch/bootstrap/daemon or implicit unlimited inventory. Related larger batch/hydration proposal 01.10 remains separate and unplanned.

**Acceptance:** Compare status context/dependencies/history, bounded inventory filters/pages and next/refusal data with API-v1 reports from the identified generation. Confirm exactly one capture per read and no recapture merely for its identity. Retain captured identity if a native writer publishes after capture, so clients reject mismatched generations; demonstrate watch/cursor recovery without claiming an atomic cross-command transaction. Reject malformed/oversized/unsupported requests, preserve typed errors and zero tracker writes, and leave old CLI outputs unchanged. Test the current TUI admission, cancellation and old-core fallback at the public boundary, then measure the same large SSH writer workload and retain both passing and failed budgets. Keep core dependency-free. Full-cache hydration, physical-display and broad release/platform qualification are out of scope.

**Verification:** Focused CLI/API parity, limits, concurrent publication and compatibility tests; exact candidate/input/environment and raw results retained under /tmp/queuetie-tui/ledgislate. No completion/commit during the repair turn.

<a id="todo-01-17"></a>

- [x] **01.17 — Avoid duplicate planning-event retention in snapshot inspection**

<!-- task: {"requires": ["45.01"], "after": [], "priority": 25, "unit": null, "labels": ["inspection", "performance", "tui"]} -->

**Finding:** G07.1/07.16 ownership census on the common 1,500-task fixture identifies redundant full planning-event copies in Tracker._planning_inspection_cache. The cache reaches 99,871 objects / 10,420,383 bytes including already-owned state (83,880 objects / 8,466,371 bytes). Snapshot state and the cache survive until TUI teardown. Kernel clocks separate model release from interpreter finalization; ordinary Linux full-process exit still has a retained 224.280006 ms failure against 200 ms. Evidence: /tmp/queuetie-tui/verification/G07.1-finalize-6_okzad7 and preceding Ledgislate qual_fa97971bb484aa9ed85e4f660f6b631a.

**Repair scope:** Measure and remove redundant planning-event copies in the snapshot-local internal inspection index while preserving the standalone detached planning_index behavior and all public API v1 / CLI JSON outputs. Cache reuse must remain tied to state/list identity, append count and final event identity. Native command/history/lifecycle semantics and detached caller outputs must remain unchanged. No TUI private-storage access, new cache architecture, GC-policy change or timing-boundary change.

**Acceptance:** Focused disposition-inspection/history and public API/regression checks pass, including mutation isolation of returned decisions/history and standalone indexes, historical snapshots, append/replacement invalidation and API/CLI parity. Retain before/after ownership and full-process exit measurements on unchanged seeded inputs; establish the reduction in redundant retained structures directly, without claiming it alone meets the 200 ms TUI budget. Keep previous failed budgets, exact commands/candidate hashes and Ledgislate references. This necessary priority-25 core repair contributes to G07.1; no completion or commit in the work turn.

<a id="todo-01-18"></a>

- [x] **01.18 — Diagnose and repair unreadable Plymux retained transfer history**

<!-- task: {"requires": [], "after": [], "priority": 20, "unit": null, "labels": ["bug", "history", "recovery"]} -->

**Outcome:** Restore supported native inspection of the Plymux tracker after diagnosing its rejected retained sequence-transfer record; preserve historical decisions and validation guarantees.

**Observed failure:** On 2026-10-30, the real SSH command `ssh -T -n -oBatchMode=yes -oStrictHostKeyChecking=yes -oConnectTimeout=10 root@100.67.182.34 'exec /mnt/queuetie/queuetie --root /mnt/plymux status --json'` reproducibly exits 2 with `invalid_data: invalid retained sequence-transfer request: delivery reorganization admits explicit withdrawal, not fresh planning`. The TUI correctly surfaces this as `No remote data | remote_command`. SSH authentication and the explicit executable path work. Remote Queuetie HEAD is 42fa8ed0db89a50d6edbe32e4ac6c9a91ee564ef; the two relevant validator modules have no remote diff from HEAD.

**Finding:** `sequence_transfer_state.validate_event` feeds retained canonical requests into `sequence_transfers.normalize_request`; a request containing delivery plus planning disposition planned is rejected. The wrapper loses the offending event identity and underlying structured error details. The rule existed when delivery reorganization was introduced (484635e); an upgrade regression, writer bug, migration fault or hand-edited record has NOT been established. No remote tracker files were read directly or changed, and no validator bypass was attempted.

**Scope:** Locate the offending operation/request using an appropriate supported core diagnostic; establish the original writer and schema semantics. If a valid historical native record is rejected, implement narrow compatible validation and regression coverage. If the record is malformed, provide an auditable supported recovery preserving unrelated task, completion, planning and delivery history. Improve the public error to identify the offending retained operation and cause without exposing unrelated content. Do not simply allow forbidden fresh planning in delivery reorganization, silently drop receipts, or add a TUI storage workaround.

**Acceptance/verification:** Retain the failing reproduction and candidate identity; cover a minimized matching receipt and legitimate historical round trips, malformed-record rejection, pending recovery and unchanged neighboring history. On a repaired disposable candidate, native status and strict generated/evidence checks pass and the TUI can obtain remote data using documented JSON. Any real project recovery must be separately reviewed against its exact inputs. Preserve the current core selection, runner checkpoints and unrelated work; no broad qualification rerun or unsupported deployment is implied.

**Priority/evidence:** Priority 20 because all native reads of the affected project fail. Ledgislate /tmp/queuetie-tui/ledgislate: qual_4ee13d654e6e4305aced1ceaece93ee4 / result:4d7148de2d9f50a19b802282fe18d5b6 (FAILED remote status, not completion). Exact read-only commands/stdout/stderr, remote HEAD and validator sources retained as owned captures from /tmp/queuetie-tui/verification/plymux-retained-transfer-1617h45g. Manual import of executed diagnostics; no product repair has yet been validated.

<a id="todo-01-19"></a>

- [x] **01.19 — Support atomic planning promotion with delivery reorganization**

<!-- task: {"requires": ["31.06"], "after": [], "priority": 25, "unit": null, "labels": ["delivery", "planning", "recovery"]} -->

**Outcome:** Support an explicit promotion to planned and delivery reorganization in one atomic native operation, through the supported Python API and documented CLI JSON. A caller can commit previously unplanned work and place it into a sequence or milestone, with the associated gate obligations, without requiring an intermediate separately published planning transition.

**User request/context (2026-10-30):** Support the combination currently rejected as `delivery reorganization admits explicit withdrawal, not fresh planning`. Related [01.18](#todo-01-18) diagnoses and recovers the unreadable Plymux historical receipt; this item deliberately extends the supported authoring contract. Coordinate historical validation with that investigation without assuming every existing rejected receipt is valid.

**Starting point:** Begin from commit b5fce74 on `origin/fix/planned-milestone-placement` ("[planning] Promote reviewed work with its milestone owner", 2026-10-28). It was never merged; its `Task: 31.06` trailer is stale, so credit this item. It removes the two rejections in `src/queuetie/sequence_transfers.py`: the normalizer's "delivery reorganization admits explicit withdrawal, not fresh planning", and the proposal check, which now admits only commit or withdraw companions. It also adds `tests/test_milestone_promotion.py` (identity, history and active work with exact retry; ownership and whole-graph requirements; stale preview refusal; API/CLI parity; interrupted recovery) and docs (`docs/MILESTONE-PLANNING-REPAIR.md`, updates to MILESTONE-REORGANIZATION, MILESTONES, UNPLANNED-COMMITMENTS and TESTING). Its own record reports 110 focused tests passing. It merges onto main with one CHANGELOG conflict. Its tests exercise milestone ownership only. This item still has to add sequence placement, an explicit rule for rejected sources, settled and pending combined receipts with valid older records, and the combined preview/history view, and to rerun its evidence on the current code.

**Implementation scope:** Extend composed sequence/delivery requests to admit an explicit planning companion with disposition planned. Resolve task identities, planning changes, sequence placement, milestone ownership, gate obligations and effective dependencies against the same proposed final state. Keep explicit source/placement assertions, reasons, expected revision and required gate acknowledgements/reopens; reject cycles, invalid membership, partial joint units and incompatible decisions before publication. Define supported source dispositions, including explicit reconsideration of rejected work under the existing rejection rules. Preview the complete combined impact and publish either the whole operation or none. Preserve request identity, idempotent retries, interrupted-publication recovery and associated planning/transfer audit history. Document the updated API/CLI and retained-record compatibility contract.

**Acceptance:** A real public preview/apply can promote unplanned work and place it into a sequence or milestone with valid gate updates in one publication. Reopening the project, native status/history and strict generated/evidence checks accept the resulting retained receipt. Request retries create no duplicate events; injected interruption recovers the same intended state. Stale revisions, cycles, invalid ownership/placement, missing acknowledgement/reopen, unsupported source dispositions and malformed receipts remain rejected with no partial changes. Existing withdrawal-only reorganization and valid older receipts continue to work. The combined planning and delivery changes are explicit in preview and history.

**Verification:** Focused native request/proposal, API/CLI parity, publication/retry/recovery and retained-history compatibility tests using reusable fixtures. Include both settled and pending combined receipts and representative valid older records. Reuse unaffected results and retain exact candidate-bound evidence; a blanket relaxation of the normalizer is insufficient.

**Priority/boundary:** Planned, priority 25, following existing delivery-reorganization capability 31.06. Related 01.18 remains the higher-priority incident diagnosis/recovery task. No automatic promotion, silent rewrite/deletion of historical records, client-side tracker access, or deployment is part of this planning change.

<a id="todo-g01-1"></a>

- [x] **G01.1 — Verify the integrated evidence and recovery contract**

<!-- task: {"requires": ["01.06"], "after": [], "priority": 80, "unit": null} -->

**Outcome:** Integrity checks, repeated completion, recoverable interruptions, coherent reads and metadata comparison operate together through the installed/public CLI.

**Implementation scope:**
1. Exercise the delivered public commands in a fresh directory and in a populated catalogue; reuse still-valid focused evidence from the preceding items instead of rerunning unrelated expensive tests.
2. Check the combined file ownership contract: TASKS remains authoritative, TODO contains only appropriate pending work, DONE retains historical messages, and state has no unresolved publication receipt.
3. Record the tested build, exact commands, outcomes and limitations. A missing runtime, platform, feature or required check is an explicit limitation and never passing evidence.

**Acceptance criteria:** Close only when every implementation item in this numeric group and all listed prerequisites are complete. A planning document, mock-only test or passing isolated helper is not the integrated delivery.

**Verification and completion evidence:** Run one mixed handwritten/managed catalogue through normal completion, duplicate retry, injected interruption plus sync, deliberate payload corruption and metadata-only comparison. Assert honest validation outcomes, no lost notes, no stale receipt and no false equivalence.

**Dependencies and boundaries:** This is a bounded integration checkpoint, not a new feature, automatic certification service, fixed-duration soak or duplicate global audit. Add discovered defects to the owning group and rerun only invalidated evidence.

## 02 — Tasks

<a id="todo-02-01"></a>

- [x] **02.01 — Compute lifecycle impact and require explicit choices for affected completed claims**

<!-- task: {"requires": ["01.04"], "after": [], "priority": 20, "unit": null} -->

**Outcome:** Before changing a completed task, queuetie can explain which completed dependants or gates would become inconsistent.

**Implementation scope:**
1. Traverse explicit prerequisites, durable ordering, automatic group gates and sequence edges using the same validated graph as planning. Keep explanatory paths and distinguish direct impact from transitive effects without inventing dependencies from prose links.
2. Specify the affected-set policy for reopening: identify completion assertions that must be reconsidered, require explicit named decisions, and reject incomplete sets before any publication. Avoid assuming every downstream pending task needs a state change.
3. Expose a reusable impact result for reopening and safe previews. Keep old completion evidence intact and account for completed prefixes of sequences, optional work and joint units.

**Acceptance criteria:** No reopen operation can silently invalidate a passed group gate or sequence completion claim. The user sees the specific affected IDs and relationship kinds; arbitrary dependency trees are never silently reopened.

**Verification and completion evidence:** Test diamond graphs, automatic/final gates, completed sequence suffixes, joint units, optional branches and no-impact cases. Assert deterministic affected sets, readable paths and refusal of omitted/conflicting decisions.

**Dependencies and boundaries:** Depends on 01.04’s lifecycle-ready publication mechanism. This is an internal/public inspection capability supporting reopen, not a generic undo verb; actual checkbox changes belong to 02.02.

<a id="todo-02-02"></a>

- [x] **02.02 — Implement reopen with a reason, preserved evidence, and a new completion cycle**

<!-- task: {"requires": ["02.01", "01.04"], "after": [], "priority": 20, "unit": null, "labels": ["publication-review"]} -->

**Outcome:** Completed work can return to pending through an explicit command without manual checkbox editing or destruction of its history.

**Implementation scope:**
1. Add the single precise reopen verb, with required nonempty rationale or an equally explicit policy for omission. Validate the target and any affected completed set using 02.01 before changing files.
2. Preserve prior DONE records; record the reopen transition, advance the completion-cycle identity, update canonical checkboxes/state and regenerate TODO. Do not silently select reopened work or reset unrelated deferrals.
3. Define retry, already-pending, unknown/removed ID, optional-task and interrupted-publication behavior. Reuse shared recovery and keep the real CLI and Python operation semantics aligned.

**Acceptance criteria:** A done → reopen → done cycle records two distinct completions even with the same message or --no-message; exact retry of each operation remains idempotent. Required gate/sequence consistency is maintained and no unrelated item changes.

**Verification and completion evidence:** Exercise the public command across ordinary tasks, group gates, affected completed sequence suffixes, manually imported completion and preserved historical notes. Inject interruption at each changed file, test recovery and verify messages remain required for ordinary done.

**Dependencies and boundaries:** Depends on impact analysis and 01.03/01.04’s cycle/receipt contracts. This reverses completion, not removal; restore owns removed identities. No generic undo stack or automatic test execution.

<a id="todo-02-03"></a>

- [x] **02.03 — Restore a removed task as the same archived identity**

<!-- task: {"requires": ["02.02"], "after": [], "priority": 20, "unit": null, "labels": ["publication-review"]} -->

**Outcome:** A mistaken retirement is reversible without recycling its ID for unrelated work or losing removal history.

**Implementation scope:**
1. Add restore as the precise inverse of task removal. Recover the archived title, full description, metadata and historical completion state while retaining a durable removal/restoration trail and canonical link identity.
2. Validate missing prerequisites, retired dependencies, existing task/tombstone collisions, groups/gates and sequence membership explicitly. Do not automatically recreate sequence membership dropped before removal or resurrect obsolete selection/deferral state.
3. Publish the restored definition and state with conflict detection and recoverable intent; regenerate TODO where appropriate and leave existing completion notes untouched. Define exact retries and attempts to restore a never-removed/already-restored ID.

**Acceptance criteria:** Restore recovers the original task identity and definition, not a new task sharing its number. Invalid dependency or identity conflicts refuse without partial writes; unrelated history and active selection survive.

**Verification and completion evidence:** Round-trip pending and completed tasks with Unicode, CRLF, handwritten notes, archived deferral renewals and historical selections. Exercise missing dependencies, retained anchors, repeated restore and interruption recovery, then assert stable IDs and journal bytes.

**Dependencies and boundaries:** Depends on explicit lifecycle transitions and safe publication. Restoration is not permission to reuse archived IDs or silently rebuild a removed planning sequence; any membership restoration needs an explicit valid placement.

<a id="todo-02-04"></a>

- [x] **02.04 — Expose completion and lifecycle history through status**

<!-- task: {"requires": ["02.03", "01.01"], "after": [], "priority": 30, "unit": null} -->

**Outcome:** A user can inspect recorded work, correction rationale and identity history without manually searching DONE or state JSON.

**Implementation scope:**
1. Add a history view under status for live, completed and removed tasks, using the journal parser and lifecycle records. Include actual messages, omission markers, timestamps, cycle/operation IDs and commit provenance only when recorded.
2. Order events deterministically while preserving unknown/legacy provenance. Distinguish current lifecycle state from earlier completions; a reopened task can validly have historical completion evidence.
3. Render readable human output and structured JSON without changing the description, rewriting DONE or claiming tests ran merely because a message says they did. Keep ordinary status concise unless history is requested.

**Acceptance criteria:** The same ID remains inspectable across done, reopen, remove and restore, with all prior messages and reasons available. Missing historic fields are labeled unknown rather than synthesized.

**Verification and completion evidence:** Test multi-cycle identical messages, no-message events, removal/restoration, mixed handwritten history, absent timestamps and malformed managed records. Verify display/JSON agreement and unchanged source bytes/mtimes.

**Dependencies and boundaries:** Depends on delivered reopen/restore and parsed journal provenance. Progress notes are a separate optional feature; history must not introduce a threaded discussion, activity analytics system or second source of truth.

<a id="todo-g02-1"></a>

- [x] **G02.1 — Verify correction and history through ordinary commands**

<!-- task: {"requires": ["02.04"], "after": [], "priority": 80, "unit": null} -->

**Outcome:** Users can complete, explicitly reopen, retire and restore work while preserving trustworthy history and a valid dependency graph.

**Implementation scope:**
1. Exercise the delivered public commands in a fresh directory and in a populated catalogue; reuse still-valid focused evidence from the preceding items instead of rerunning unrelated expensive tests.
2. Check the combined file ownership contract: TASKS remains authoritative, TODO contains only appropriate pending work, DONE retains historical messages, and state has no unresolved publication receipt.
3. Record the tested build, exact commands, outcomes and limitations. A missing runtime, platform, feature or required check is an explicit limitation and never passing evidence.

**Acceptance criteria:** Close only when every implementation item in this numeric group and all listed prerequisites are complete. A planning document, mock-only test or passing isolated helper is not the integrated delivery.

**Verification and completion evidence:** Run a fresh CLI lifecycle scenario with a sequence and completed gate, an explicit affected-set decision, identical repeated completion messages, archived restoration and status history. Include one interruption/recovery and prove that no other task or handwritten note changed.

**Dependencies and boundaries:** This is a bounded integration checkpoint, not a new feature, automatic certification service, fixed-duration soak or duplicate global audit. Add discovered defects to the owning group and rerun only invalidated evidence.

## 03 — Tasks

<a id="todo-03-01"></a>

- [x] **03.01 — Build a deterministic inventory of live and archived task records**

<!-- task: {"requires": ["01.05"], "after": [], "priority": 30, "unit": null} -->

**Outcome:** Inspection has a complete catalogue rather than only a known-ID lookup or the planner’s forecast.

**Implementation scope:**
1. Create one read-only inventory representation for pending/done/removed identity and current eligibility attributes. Keep lifecycle state distinct from ready, blocked, active, deferred and excluded so filters do not conflate different concepts.
2. Expose stable ID, title, description, group, priority, sequence, current completion and archive provenance from captured inputs. Archived records must remain distinguishable from pending work and must never enter the active plan.
3. Define stable ordering and empty-result behavior, and reuse the single-item status implementation where appropriate without reparsing the entire catalogue for every row.

**Acceptance criteria:** Every live and removed task appears exactly once in the appropriate inventory, with deterministic results and no false counts from groups, sequences or joint units. Plan remains solely advisory scheduling.

**Verification and completion evidence:** Test mixed lifecycle and eligibility states, removed records, optional groups, current selections and sequences. Assert stable ordering, accurate totals, non-ASCII content and unchanged input bytes/mtimes.

**Dependencies and boundaries:** Can begin after the usable coherent-reader contract, independently of completion of all lifecycle features. New history fields integrate when available; no list/show/why aliases or custom query language.

<a id="todo-03-02"></a>

- [x] **03.02 — Add title and description search, practical filters, and predictable result limits to status**

<!-- task: {"requires": ["03.01"], "after": [], "priority": 30, "unit": null} -->

**Outcome:** Users can find forgotten tasks and inspect subsets without already knowing their IDs.

**Implementation scope:**
1. Extend status with text search over titles/descriptions and filters for lifecycle state and numeric group; include removed/completed records explicitly. Add priority bounds, stable sort choices and a result limit only as small composable options.
2. Specify case/Unicode behavior, combination semantics and matching of archived descriptions. Keep plain text search literal unless a separately justified mode is introduced; do not silently treat input as a regular expression or expression language.
3. Provide readable results and full structured JSON using the shared inventory, reporting total matched versus displayed when limited. Validate contradictory flags, malformed values and unknown groups predictably.

**Acceptance criteria:** The user can find a phrase, inspect remaining work in a group, list completed/removed tasks and page through a limited result deterministically. Filters describe existence, not implied priority recommendations.

**Verification and completion evidence:** Add CLI tests for combined filters, Unicode/case, absent phrases, title-only versus description matches, removed items, empty results, sort ties, zero/negative limits and JSON consistency. Reads must remain side-effect free.

**Dependencies and boundaries:** Depends on 03.01 inventory. Use status rather than resurrecting redundant verbs; no joins, saved reports, query DSL or analytics dashboard. Labels remain demand-led optional work.

<a id="todo-03-03"></a>

- [x] **03.03 — Explain reverse dependencies, sequence position, and what a task would unblock**

<!-- task: {"requires": ["03.02", "02.01"], "after": [], "priority": 30, "unit": null} -->

**Outcome:** Inspection helps users understand the consequences of completing, editing or retiring an item.

**Implementation scope:**
1. Expose direct dependants and useful transitive impact paths with relationship kinds for requires, after, group gates and named sequence edges. Distinguish a direct dependant from one that becomes ready only after other prerequisites finish.
2. Show sequence position and the next outstanding member without treating numeric ID order as execution order. Include current blockers and optional/excluded policy so readiness explanations agree with plan.
3. Reuse lifecycle impact primitives where useful, keeping read-only dependency inspection separate from any mutation decision or cascade. Return deterministic human and JSON views under status.

**Acceptance criteria:** What blocks this task and what this task would unblock agree with the same planner graph. A task with two unfinished prerequisites is not falsely advertised as immediately unlocked by completing just one.

**Verification and completion evidence:** Cover diamonds, mixed edge kinds, final gates, independent sequences, removed IDs, optional branches and joint-unit boundaries. Verify direct/transitive distinction and consistency with a simulated completion forecast without writing the project.

**Dependencies and boundaries:** Depends on searchable inventory and 02.01’s impact vocabulary, not on the whole lifecycle delivery gate. Do not add a separate blocker-management service, graph UI or redundant why command.

<a id="todo-g03-1"></a>

- [x] **G03.1 — Verify catalogue discovery without changing scheduling semantics**

<!-- task: {"requires": ["03.03"], "after": [], "priority": 80, "unit": null} -->

**Outcome:** Searchable status, ordered sequences and dependency explanations work together on a realistically populated catalogue.

**Implementation scope:**
1. Exercise the delivered public commands in a fresh directory and in a populated catalogue; reuse still-valid focused evidence from the preceding items instead of rerunning unrelated expensive tests.
2. Check the combined file ownership contract: TASKS remains authoritative, TODO contains only appropriate pending work, DONE retains historical messages, and state has no unresolved publication receipt.
3. Record the tested build, exact commands, outcomes and limitations. A missing runtime, platform, feature or required check is an explicit limitation and never passing evidence.

**Acceptance criteria:** Close only when every implementation item in this numeric group and all listed prerequisites are complete. A planning document, mock-only test or passing isolated helper is not the integrated delivery.

**Verification and completion evidence:** Run public CLI searches and combined filters across pending/done/removed/optional tasks; inspect a forgotten phrase and a reverse dependency. Compare status explanations with plan results and assert no changes to TASKS, DONE, state, policy or TODO.

**Dependencies and boundaries:** This is a bounded integration checkpoint, not a new feature, automatic certification service, fixed-duration soak or duplicate global audit. Add discovered defects to the owning group and rerun only invalidated evidence.

## 04 — Tasks

<a id="todo-04-01"></a>

- [x] **04.01 — Allocate stable automatic task IDs under the existing writer lock**

<!-- task: {"requires": ["01.04"], "after": [], "priority": 40, "unit": null, "labels": ["publication-review"]} -->

**Outcome:** Adding a task can omit its ID without creating duplicates or forcing users to manage a numbering scheme.

**Implementation scope:**
1. Define a deterministic numbered-ID allocator using the selected/default group. Inspect live IDs, archived identities and retained retirement anchors under the same writer lock used for insertion; preserve explicit numbered IDs as an intentional option.
2. Make allocation and publication one operation that returns the actual assigned ID in human and JSON output. Concurrent additions cannot choose the same number; interrupted publication must provide an inspectable result or safe retry path without ID reuse.
3. Handle multi-part IDs, numeric gaps and group exhaustion/invalid group values according to a documented narrow contract. Never renumber existing tasks or treat a missing state archive as permission to reuse a retained anchor.

**Acceptance criteria:** A fresh project accepts add with only a title and returns a fresh stable ID. Concurrent creation and archived/tombstoned IDs cannot collide; explicit-ID behavior remains available.

**Verification and completion evidence:** Run concurrent CLI additions, archives with missing gaps, retained anchors, explicit/automatic mixed usage, large IDs, Unicode titles and write-failure cases. Validate the reported ID against the real canonical block and generated TODO.

**Dependencies and boundaries:** Depends on safe reader/publication foundations. Keep the existing numbered identity format; arbitrary ID schemes and importing every Markdown checkbox are not required.

<a id="todo-04-02"></a>

- [x] **04.02 — Make a three-task project usable without learning gates or work units**

<!-- task: {"requires": ["04.01"], "after": [], "priority": 40, "unit": null} -->

**Outcome:** The default capture workflow is simple while structured projects can still choose a group or parent deliberately.

**Implementation scope:**
1. Wire automatic IDs into add, documented defaults and example workflows. A user can initialize, capture three tasks, inspect them and complete one without specifying metadata, Git history, gates or joint units.
2. Support explicit group selection coherently with numbered IDs and optional policy. Evaluate a small explicit child-of option for creating a fresh child identity only where it reduces actual bookkeeping; do not imply parent completion propagates to children.
3. Preserve sequence append as an optional organization choice, reporting assigned identity and membership clearly. Validate conflicts between explicit ID, group, parent and sequence choices before any write.

**Acceptance criteria:** The minimal workflow works offline from an ordinary directory, and advanced options do not change identity or create implicit dependencies. Group/child behavior is documented as identity organization, not a hidden workflow engine.

**Verification and completion evidence:** Exercise the exact newcomer commands through the wrapper and installed CLI, plus conflicting explicit-ID/group/parent inputs, retired parent IDs, optional groups and sequence appends. Show returned IDs and the generated remaining-work view.

**Dependencies and boundaries:** Depends on the allocator. Persistent customization belongs to 06.03; this item must have useful fixed defaults without requiring that later task. Parent convenience is bounded and should be omitted with an explicit rationale if not justified.

<a id="todo-04-03"></a>

- [x] **04.03 — Read description and completion-message files from standard input with dash**

<!-- task: {"requires": ["04.02"], "after": [], "priority": 40, "unit": null} -->

**Outcome:** Shell pipelines can supply rich task text without temporary user-managed files.

**Implementation scope:**
1. Treat the exact file argument - as stdin for descriptions and completion messages, preserving ordinary filesystem behavior for other paths. Apply the same UTF-8, NUL, reserved-structure and nonempty-message checks as inline/file input.
2. Read stdin once and define behavior for noninteractive EOF, empty descriptions, empty required messages and competing stdin consumers. Do not prompt unexpectedly or interpret text as shell commands.
3. Keep input acquisition outside the writer lock where appropriate, then validate against the captured current project before publication. Ensure slow or broken input cannot leave a partially created task or falsely completed checkbox.

**Acceptance criteria:** A pipeline to done --message-file - records exactly the supplied message; add/edit description input behaves equivalently. An explicit --no-message remains the only normal omission choice for completion.

**Verification and completion evidence:** Test piped Unicode, CRLF, empty input, invalid UTF-8/NUL, reserved markers, literal filenames that resemble options, broken pipes and slow input with a concurrent writer. Assert stdin/file equivalence and no mutation on rejection.

**Dependencies and boundaries:** Depends on the capture path and safe publication. The audit’s literal-dash-file failure is the baseline reproducer. This does not introduce arbitrary import formats, interactive prompting or a shell execution engine.

<a id="todo-04-04"></a>

- [x] **04.04 — Add explicit editor authoring with optimistic conflict detection**

<!-- task: {"requires": ["04.03", "01.05"], "after": [], "priority": 40, "unit": null} -->

**Outcome:** Long descriptions and completion messages can be authored in the user’s editor without holding up unrelated project writes.

**Implementation scope:**
1. Add an explicit editor option with a documented editor selection/argument policy. Create a private UTF-8 temporary file seeded with the appropriate text and invoke the editor without evaluating task content or unsafe shell interpolation.
2. Release project locks before the interactive session. On successful editor exit, reload and compare the target identity/revision, validate text and publish through ordinary operations; detect concurrent target changes and retain useful recovery text instead of overwriting them.
3. Define cancellation, unchanged input, nonzero editor exit, empty completion text, terminal absence and temporary-file cleanup. Preserve inline and stdin alternatives for automation; never launch an editor merely because a script omitted an argument.

**Acceptance criteria:** Editor-driven edits/completion obey the same validation and evidence contracts as noninteractive input. Another writer can make progress during editing; conflicting target changes do not get silently replaced.

**Verification and completion evidence:** Use deterministic fake-editor executables for argument spaces, Unicode, cancellation, failure, unchanged text and concurrent edits. Verify lock release with process barriers and verify no checkbox change after rejected editor output.

**Dependencies and boundaries:** Depends on composable text acquisition and conflict-aware publication. This is not a full-screen task interface, editor plugin framework or command runner.

<a id="todo-g04-1"></a>

- [x] **G04.1 — Verify lightweight capture and composable authoring**

<!-- task: {"requires": ["04.04"], "after": [], "priority": 80, "unit": null} -->

**Outcome:** A new user and a shell script can capture and maintain work without bookkeeping or unsafe interactive behavior.

**Implementation scope:**
1. Exercise the delivered public commands in a fresh directory and in a populated catalogue; reuse still-valid focused evidence from the preceding items instead of rerunning unrelated expensive tests.
2. Check the combined file ownership contract: TASKS remains authoritative, TODO contains only appropriate pending work, DONE retains historical messages, and state has no unresolved publication receipt.
3. Record the tested build, exact commands, outcomes and limitations. A missing runtime, platform, feature or required check is an explicit limitation and never passing evidence.

**Acceptance criteria:** Close only when every implementation item in this numeric group and all listed prerequisites are complete. A planning document, mock-only test or passing isolated helper is not the integrated delivery.

**Verification and completion evidence:** Run the minimal three-task workflow, simultaneous automatic additions, a piped description/message and a deterministic editor conflict. Check stable returned IDs, sequence membership, validation refusals, required completion evidence and clean temporary-file handling.

**Dependencies and boundaries:** This is a bounded integration checkpoint, not a new feature, automatic certification service, fixed-duration soak or duplicate global audit. Add discovered defects to the owning group and rerun only invalidated evidence.

## 05 — Tasks

<a id="todo-05-01"></a>

- [x] **05.01 — Support indefinite reasoned deferral in ordinary and Git-backed projects**

<!-- task: {"requires": ["01.05"], "after": [], "priority": 40, "unit": null} -->

**Outcome:** Users can intentionally postpone work until undefer even when the project has no Git history.

**Implementation scope:**
1. Add an explicit indefinite deferral mode and settle an unambiguous default without removing the separate commit-count mode. Persist the reason and mode; do not fabricate a commit or use task completions as elapsed commits.
2. Integrate eligibility, current-work guards, forecast filler, status, history and generated TODO. Indefinite work must be visibly deferred without fake remaining-commit values; expired/rewritten Git history retains its existing reconsideration semantics.
3. Keep undefer as the precise cancellation operation, preserve renewal/change history, and validate incompatible lifetime flags. External waits are reasons on the same feature, not a new blocker state or dependency type.

**Acceptance criteria:** A non-Git directory supports defer-with-reason and explicit undefer. Pending deferred tasks are not counted as finished, active work is not silently abandoned, and neither planning nor sync silently resets the postponement.

**Verification and completion evidence:** Test ordinary directories, unborn repositories, real history, rewritten history, mode changes, optional tasks, current units, dependent sequences and generated labels. Assert read-only live computation and preserved rationale through completion/removal where applicable.

**Dependencies and boundaries:** Depends on 01.05’s coherent reads. Optional date waiting is 90.01; deadlines, recurring tasks, reminders and a scheduler are excluded.

<a id="todo-g05-1"></a>

- [x] **G05.1 — Verify consistent postponement and reconsideration behavior**

<!-- task: {"requires": ["05.01"], "after": [], "priority": 80, "unit": null} -->

**Outcome:** Deferral modes integrate with sequences and dependencies without requiring Git or inventing progress.

**Implementation scope:**
1. Exercise the delivered public commands in a fresh directory and in a populated catalogue; reuse still-valid focused evidence from the preceding items instead of rerunning unrelated expensive tests.
2. Check the combined file ownership contract: TASKS remains authoritative, TODO contains only appropriate pending work, DONE retains historical messages, and state has no unresolved publication receipt.
3. Record the tested build, exact commands, outcomes and limitations. A missing runtime, platform, feature or required check is an explicit limitation and never passing evidence.

**Acceptance criteria:** Close only when every implementation item in this numeric group and all listed prerequisites are complete. A planning document, mock-only test or passing isolated helper is not the integrated delivery.

**Verification and completion evidence:** Run indefinite defer/undefer in a no-Git project and commit-based expiry in an isolated repository. Compare plan, status and generated TODO across dependent sequence steps, blocked work and optional groups; no deferred task may unlock a dependant through forecast filler.

**Dependencies and boundaries:** This is a bounded integration checkpoint, not a new feature, automatic certification service, fixed-duration soak or duplicate global audit. Add discovered defects to the owning group and rerun only invalidated evidence.

## 06 — Tasks

<a id="todo-06-01"></a>

- [x] **06.01 — Specify and implement stable JSON success and error contracts**

<!-- task: {"requires": ["01.06"], "after": [], "priority": 50, "unit": null} -->

**Outcome:** Scripts can distinguish ordinary workflow failures without parsing English prose or losing process-status meaning.

**Implementation scope:**
1. Define a small documented error-code vocabulary for unknown identity, invalid arguments/data, unmet prerequisites, conflicts and pending recovery. Choose one JSON error stream/envelope policy and apply it consistently when --json is requested.
2. Document success shapes by command/view, including actual created IDs, lifecycle state versus eligibility, sequence order, preview outcomes and partial-publication diagnostics. Keep deterministic ordering and explicit nullable/unknown provenance.
3. Preserve sensible exit codes for success, comparison difference, no eligible recommendation and invalid/error outcomes. Keep usage validation ahead of project access, avoid raw tracebacks for user errors and preserve broken-pipe behavior.

**Acceptance criteria:** Automation can distinguish a missing ID from a dependency block or publication conflict using stable structured fields. Human output remains readable; JSON output contains no accidental status chatter or aliases.

**Verification and completion evidence:** Test every canonical command’s JSON success and failure paths, unknown flags before project discovery, empty results, comparison differences, non-UTF-8 inputs and recovery conflicts. Exercise console script and module invocation with captured stdout/stderr and exit codes.

**Dependencies and boundaries:** Depends on stable integrity contracts, not a whole new server interface. No HTTP API, SDK framework, agent-specific protocol or schema registry; document a small versioned contract and intentional changes.

<a id="todo-06-02"></a>

- [x] **06.02 — Provide side-effect-free previews for consequential catalogue and lifecycle changes**

<!-- task: {"requires": ["06.01", "02.03"], "after": [], "priority": 50, "unit": null} -->

**Outcome:** Users can inspect exactly what will change before applying an edit, completion, reopening or restoration.

**Implementation scope:**
1. Extend the existing removal preview pattern across consequential mutations, including sequence membership/order edits and the implemented lifecycle transitions. Use the same validation/proposal logic as actual execution rather than a separate approximate path.
2. Report affected IDs, fields/files, order/dependency/gate consequences and message/omission behavior. Do not create tracker files, temporary evidence, receipts, selections or lock files solely to preview; do not recover an unrelated interrupted operation.
3. Revalidate inputs when applying after a preview, since a preview is not a reservation or authorization token. Make stale-editor and pending-receipt cases explicit, and align machine output with 06.01.

**Acceptance criteria:** Every preview either explains a valid proposed change or refuses with the same meaningful conflict as the actual command, while all project bytes/mtimes remain unchanged. Application checks the current generation again.

**Verification and completion evidence:** Snapshot files/mtimes before each preview across valid, invalid, removed/complete, optional, affected-gate and sequence cases. Change the target after preview and assert safe rejection or recomputed validation, never blind publication.

**Dependencies and boundaries:** Depends on implemented reopen/restore and structured output. Do not add a general transaction scripting language, implicit batch selection or durable preview reservation system.

<a id="todo-06-03"></a>

- [x] **06.03 — Persist only useful project defaults with clear precedence**

<!-- task: {"requires": ["06.02", "04.02"], "after": [], "priority": 60, "unit": null} -->

**Outcome:** A project can choose forecast length, new-task priority and default group without repeating flags or maintaining a policy framework.

**Implementation scope:**
1. Extend queuetie.toml with these narrowly scoped defaults, validating types/ranges and documenting explicit CLI override versus project default versus built-in fallback. Do not overload optional-group policy or sequence membership as a hidden default.
2. Apply the forecast default consistently to plan, sync, check --generated and mutations that refresh TODO so a customized forecast does not make ordinary updates immediately stale.
3. Apply capture defaults only to new tasks; changing configuration must not rewrite existing priority, group, identity or history. Reject invalid settings before publication and preserve user formatting where configuration mutation is offered.

**Acceptance criteria:** Configured defaults affect the intended operation only, CLI overrides win, and generated-view validation agrees with the view produced by ordinary mutations. Existing task definitions never change merely because defaults changed.

**Verification and completion evidence:** Cover absent, explicit and invalid values, zero/negative lengths, boolean-as-integer rejection, nested paths, conflicting overrides and repeated initialization. Include a full add/done/sync/check cycle using a nondefault forecast length.

**Dependencies and boundaries:** Depends on capture and the small CLI result contract. Limit scope to these actual defaults; no templating language, inherited workspace hierarchy, custom policy expressions or arbitrary configuration editor.

<a id="todo-06-04"></a>

- [x] **06.04 — Ship lightweight shell completion for supported commands and identities**

<!-- task: {"requires": ["06.03"], "after": [], "priority": 60, "unit": null} -->

**Outcome:** Interactive users can discover current verbs, flags and relevant task/sequence IDs without a new UI.

**Implementation scope:**
1. Provide completion for the documented supported shells with a small maintenance surface. Complete canonical verbs/options only and offer task IDs or sequence names appropriate to the object selector and operation.
2. Read identities through an intentionally read-only interface, preserving quoting, spaces and current project discovery. Empty/uninitialized/corrupt projects must fail quietly without initializing files, repairing state or executing descriptions.
3. Document explicit installation/removal of completion assets and include them in relevant source packages. Keep completion optional and independent of the Bash wrapper’s environment bootstrap where repeated startup would be costly.

**Acceptance criteria:** Tab completion recognizes the actual parser vocabulary and does not suggest removed spellings. Identity suggestions are safe and relevant, and completion never changes tracker data or executes external task content.

**Verification and completion evidence:** Check script syntax with available shells, test fixture completions for flags/tasks/sequences and paths with spaces, verify no writes, and compare suggested verbs with COMMANDS. State shells/platforms not executed instead of claiming universal support.

**Dependencies and boundaries:** Depends on settled command/default behavior. No interactive dashboard, full-screen TUI, editor integration suite or plugin mechanism; additional shells need a concrete maintenance justification.

<a id="todo-g06-1"></a>

- [x] **G06.1 — Verify the documented command contract for people and scripts**

<!-- task: {"requires": ["06.04"], "after": [], "priority": 80, "unit": null} -->

**Outcome:** Structured results, previews, configured defaults and optional shell completion are mutually consistent and remain a small CLI.

**Implementation scope:**
1. Exercise the delivered public commands in a fresh directory and in a populated catalogue; reuse still-valid focused evidence from the preceding items instead of rerunning unrelated expensive tests.
2. Check the combined file ownership contract: TASKS remains authoritative, TODO contains only appropriate pending work, DONE retains historical messages, and state has no unresolved publication receipt.
3. Record the tested build, exact commands, outcomes and limitations. A missing runtime, platform, feature or required check is an explicit limitation and never passing evidence.

**Acceptance criteria:** Close only when every implementation item in this numeric group and all listed prerequisites are complete. A planning document, mock-only test or passing isolated helper is not the integrated delivery.

**Verification and completion evidence:** Use a nondefault project to preview/edit/complete work, validate TODO, inspect JSON failures and invoke available shell completions. Check exact parser vocabulary, absence of old aliases, stable IDs and no side effects from previews or completion lookup.

**Dependencies and boundaries:** This is a bounded integration checkpoint, not a new feature, automatic certification service, fixed-duration soak or duplicate global audit. Add discovered defects to the owning group and rerun only invalidated evidence.

## 07 — Tasks

<a id="todo-07-01"></a>

- [x] **07.01 — Run a modest supported-platform and minimum-Python verification matrix**

<!-- task: {"requires": ["00.01", "07.01.1"], "after": [], "priority": 70, "unit": null} -->

**Outcome:** The declared Python 3.11+ POSIX support contract is backed by executed evidence instead of a single interpreter claim.

**Implementation scope:**
1. Add a maintainable Linux/macOS verification matrix covering the minimum Python version and an explicitly chosen supported newer interpreter. Exercise the real suite, writer locks, file replacement, wrapper bootstrap and isolated installed package where those facilities exist.
2. Inventory test prerequisites and distinguish runnable tests, genuine skips and environmental setup failures. Do not hide a failing test behind an unconditional platform skip or describe an unavailable macOS runner as a pass.
3. Keep expensive compatibility campaigns out of every tiny change: use focused regressions during implementation and a bounded matrix at release. Record exact interpreter/OS versions and independently executed results.

**Acceptance criteria:** At least the supported minimum runtime and a real macOS execution are evidenced before claiming the corresponding support row. Unexecuted rows remain explicit release limitations, not inferred successes.

**Verification and completion evidence:** Run documented commands on available runners, retain concise logs and exercise a clean installation plus the Bash wrapper from a path containing spaces. Reuse stable source-fixture tests; investigate platform-specific failures rather than deleting coverage.

**Dependencies and boundaries:** May be prepared after bootstrap, independently of feature implementation; final delivery verifies current code. Native Windows and arbitrary network filesystems are not promised, and no benchmark campaign is required.

<a id="todo-07-02"></a>

- [x] **07.02 — Verify complete source distributions and isolated installation without bundled runtime cruft**

<!-- task: {"requires": ["07.01.1"], "after": [], "priority": 70, "unit": null} -->

**Outcome:** Every release can be installed and tested from its delivered source bundle without depending on the author’s checkout.

**Implementation scope:**
1. Ensure source ZIP/sdist contain all runtime modules, tests, original fixtures, documentation, requirements, executable wrapper and self-tracking files. Keep virtual environments, caches, local locks, build products and unrelated historical release dumps out.
2. Build/install the package in isolation and exercise current canonical commands, sequences, lifecycle and configured paths with no source PYTHONPATH leakage. Verify launcher permissions, dependency declarations and offline behavior when runtime requirements are empty.
3. Retain compact build/test evidence and input hashes tied to the actual final source, and verify the final archive by fresh extraction. Don’t silently invent a license or claim coverage for optional tools not present.

**Acceptance criteria:** A fresh extraction runs the documented tests and wrapper, and an isolated installed package runs outside the source tree. The bundle includes authoritative self-tracking state without executable environment artifacts.

**Verification and completion evidence:** Build a source distribution and wheel, inspect members/modes, install into a fresh venv, run representative workflows and verify hashes. Check original Plymux fixture bytes and that the installed wheel does not accidentally ship project-specific test data.

**Dependencies and boundaries:** Depends on the platform harness, with final workflow exercise repeated after feature gates. Source/test completeness is the goal, not a release manager, package registry publisher or automatic updater.

<a id="todo-07-03"></a>

- [x] **07.03 — Close the core usability crosswalk and document the deliberate product boundary**

<!-- task: {"requires": ["07.02", "G01.1", "G02.1", "G03.1", "G04.1", "G05.1", "G06.1"], "after": [], "priority": 80, "unit": null} -->

**Outcome:** Queuetie has an evidence-backed small-product finish line rather than an expanding checklist of unrelated capabilities.

**Implementation scope:**
1. Map each required recommendation to its delivered command behavior, focused tests and actual completion record. Include capture, search, reverse dependencies, correction/history, waiting, previews/errors, defaults and installation; identify any remaining gap explicitly.
2. Document a newcomer workflow and a maintainers’ workflow using only canonical verbs. Explain TASKS/TODO/DONE ownership, sequences versus groups/joint units, lifecycle inverses, evidence limits, recovery actions and optional policy.
3. State deliberate exclusions: hosted accounts/permissions/cloud sync, realtime collaboration, Kanban/Gantt/calendar/reminders/recurrence, estimates/time tracking/workload analytics, automatic task or test execution, AI agents, issue-service sync, plugins and arbitrary workflow scripting. Readable files and a composable CLI are the extension boundary.

**Acceptance criteria:** Every required capability has a real owner and verification; all unfinished optional ideas remain labeled optional. No documentation example suggests a planned flag is implemented, and no unexecuted test is reported as passing.

**Verification and completion evidence:** Run the documented end-to-end CLI workflows from a fresh source extraction and isolated install, check local documentation links and help examples, inspect the capability-to-task crosswalk, and confirm the default plan excludes Group 90.

**Dependencies and boundaries:** Depends on required feature gates and package verification. Defer deadlines and arbitrary checkbox imports until concrete need; labels remain demand-led. Close the small product and stop adding scope without new evidence.

<a id="todo-07-01-1"></a>

- [x] **07.01.1 — Deliver a reusable release-platform harness and honest per-row evidence**

<!-- task: {"requires": ["00.01"], "after": [], "priority": 65, "unit": null} -->

**Outcome:** Contributors can execute a real, repeatable release verification row on their chosen Python and Bash and obtain machine-readable evidence tied to the exact sources, without mistaking configured CI for executed platform coverage.

**Implementation scope:**
1. Deliver a standard-library platform runner with prerequisite preflight, explicit expected Python/OS checks, a source manifest, complete unittest outcomes including skips and unexpected successes, and durable reports for failed or interrupted runs. Use the actual selected Bash for wrapper and completion checks; do not silently substitute a newer shell.
2. Add a small manually triggered Linux/macOS CI matrix using Python 3.11 and 3.13. Preserve per-row reports even on failure. Do not run a whole matrix on every small change or introduce a release service, credentials, registry publishing, or runtime dependencies.
3. Run the complete suite and real clean-wrapper/installed-package workflows on available local interpreters. Record unavailable interpreters, network setup failures, and unexecuted macOS rows as limitations. A local passing result cannot complete 07.01 or G07.1 by itself.

**Acceptance criteria:** The runner is import-safe, reports exact discovery and execution counts, fails closed for missing prerequisites, zero tests, failures, skips, truncated execution, or source drift, and never mutates the source-root tracker or claims an unexecuted platform. Tests cover the reporting and failure decisions separately from actual execution evidence.

**Verification and completion evidence:** Run focused harness regressions and the complete available-host suite, exercise a selected Bash in a path containing spaces, and retain the actual local report. Verify that the configured macOS/minimum-Python rows remain pending until someone runs them on the required environments.

**Dependencies and boundaries:** Refines the infrastructure portion of 07.01, requiring the completed bootstrap. 07.02 consumes this usable harness rather than depending on unavailable platform execution. The release sequence schedules final platform acceptance after packaging and documentation, while G07.1 still requires every Group 07 implementation, including 07.01. This is staged delivery, not a relaxation of support acceptance.

<a id="todo-g07-1"></a>

- [x] **G07.1 — Accept the verified small-product release without optional scope creep**

<!-- task: {"requires": ["07.03", "G08.1", "G09.1"], "after": [], "priority": 80, "unit": null} -->

**Outcome:** The required product is complete, documented, installable and verified on every platform claimed for this release.

**Implementation scope:**
1. Exercise the delivered public commands in a fresh directory and in a populated catalogue; reuse still-valid focused evidence from the preceding items instead of rerunning unrelated expensive tests.
2. Check the combined file ownership contract: TASKS remains authoritative, TODO contains only appropriate pending work, DONE retains historical messages, and state has no unresolved publication receipt.
3. Record the tested build, exact commands, outcomes and limitations. A missing runtime, platform, feature or required check is an explicit limitation and never passing evidence.

**Acceptance criteria:** Close only when every implementation item in this numeric group and all listed prerequisites are complete. A planning document, mock-only test or passing isolated helper is not the integrated delivery.

**Verification and completion evidence:** Reuse the current required-group, platform and distribution evidence; run one clean-source user workflow and verify the final bundle manifest. List limitations and optional pending work explicitly, with no duplicate broad soak or hidden future core obligation.

**Dependencies and boundaries:** This is a bounded integration checkpoint, not a new feature, automatic certification service, fixed-duration soak or duplicate global audit. Add discovered defects to the owning group and rerun only invalidated evidence.

## 90 — Tasks

<a id="todo-90-01"></a>

- [x] **90.01 — Optionally support simple defer-until dates without a scheduler**

<!-- task: {"requires": ["G05.1", "07.02"], "after": [], "priority": 200, "unit": null} -->

**Outcome:** A future command can make postponed work eligible on a chosen date without turning the tracker into a reminder service.

**Implementation scope:**
1. Define an explicit ISO-date waiting mode and deterministic timezone/day-boundary semantics, with a clock seam for tests. Evaluate eligibility only when a command runs; no daemon or background notification is implied.
2. Integrate date waiting with reason/history, explicit undefer, current-work guards, optional groups, sequences and plan/TODO labels. Do not represent a future date as guessed remaining commits or age it when tasks complete.
3. Reject ambiguous/invalid dates and conflicting duration modes. Document that defer-until means do not select before this date, not must finish by this date.

**Acceptance criteria:** When explicitly adopted, before/on/after-date behavior is clear and consistent without an always-running process. Required product delivery remains complete without this optional capability.

**Verification and completion evidence:** Use a fake clock for day boundaries, leap dates, timezone transitions and renewal/cancellation; test non-Git projects, dependent sequences and read-only status/plan. Record real command examples and never claim reminders are delivered.

**Dependencies and boundaries:** Optional and excluded by default. The 0.12.0 scheduling decision permits implementation after the delivered core waiting and packaging work (G05.1 and 07.02), while 07.01 waits for real platform execution. This removes only the release-first scheduling dependency; it does not complete 07.01 or G07.1, waive platform evidence, or make optional work required for release. Due dates, calendars, reminders and recurrence remain out of scope.

<a id="todo-90-02"></a>

- [x] **90.02 — Optionally append small progress notes without changing definitions or completion state**

<!-- task: {"requires": ["02.04", "07.02"], "after": [], "priority": 210, "unit": null} -->

**Outcome:** Users can record a useful progress observation without replacing the task description or claiming work is done.

**Implementation scope:**
1. Choose one nonduplicative note operation or mode after checking the existing verb responsibilities. Require a task identity and explicit text; support the shared text-input validators rather than a parallel parser.
2. Store append-only notes with recorded provenance and expose them in status history. Preserve removal/restoration history and distinguish notes from completion evidence or reopening rationale.
3. Define idempotence/retry and interruption behavior, unknown/retired target handling and note visibility. Do not silently append notes from arbitrary logs or perform notifications.

**Acceptance criteria:** An adopted note workflow preserves the canonical description and checkbox, is inspectable through history, and cannot be mistaken for completion. Core release does not wait on this feature.

**Verification and completion evidence:** Test repeated notes, Unicode, stdin/file input, concurrent append, removed/restored identities and interrupted publication. Assert unchanged task definitions/checkmarks, no lost existing evidence and truthful event kind/provenance.

**Dependencies and boundaries:** Optional after core history and installed-package foundations; real platform verification (07.01) and final core release acceptance (G07.1) remain open and are not waived; this is not threaded discussion, mentions, attachments, comments hosting, activity analytics or a general messaging subsystem.

<a id="todo-90-03"></a>

- [x] **90.03 — Optionally apply narrowly scoped batch changes to explicitly named IDs**

<!-- task: {"requires": ["06.02", "07.02", "G02.1"], "after": [], "priority": 220, "unit": null, "labels": ["publication-review"]} -->

**Outcome:** A repetitive edit or transition can target a deliberate named set without hidden search-based bulk mutation.

**Implementation scope:**
1. Identify the small operations that genuinely benefit from batches, using existing edit/lifecycle validators. Require an explicit list of task IDs, reject duplicates/conflicting targets, and validate the whole proposed graph before publishing.
2. Define all-request validation, publication/recovery and completion-message semantics clearly. Reuse preview output to show every affected item, including sequence/gate impacts, and require explicit affected-set choices rather than cascading.
3. Make partial publication diagnosable and retryable under the receipt contract. Do not treat shell globs, a status filter or every search match as implicit authorization for a mutation.

**Acceptance criteria:** An adopted batch operation either refuses the proposed set before mutation or publishes a coherent validated result with a safe recovery path. A single invalid member cannot silently leave a successful-looking partial result.

**Verification and completion evidence:** Test mixed valid/unknown/removed IDs, dependency diamonds, explicit completed-gate sets, sequence order, duplicate IDs, simultaneous writers and interruption at each file. Verify previews list exactly the named effects and preserve unrelated work.

**Dependencies and boundaries:** Optional after core previews/lifecycle/release. No batch scripting language, transaction DSL, implicit cascade or arbitrary command execution; retain individual commands for ordinary use.

<a id="todo-90-04"></a>

- [x] **90.04 — Evaluate simple labels only after search and grouping reveal a concrete need**

<!-- task: {"requires": ["G03.1", "G06.1", "07.02"], "after": [], "priority": 220, "unit": null} -->

**Outcome:** Cross-cutting labels are either justified by actual use and delivered narrowly, or explicitly deferred without weakening the core product.

**Implementation scope:**
1. Collect a small concrete use case that cannot be handled comfortably with text search, groups or sequences, such as bug versus documentation across groups. Record an adopt/defer decision and its rationale; this task is not automatic permission to add custom fields.
2. If adopted, implement a small set-of-strings label field with clear normalization, add/edit/status filters, compare semantics and archive preservation. Keep identity, prerequisites and priority independent of labels.
3. Document limits and test schema/CLI behavior with real examples. If deferred, preserve the rationale and leave unrelated core tasks complete rather than inventing labels solely to close an optional backlog row.

**Acceptance criteria:** There is an explicit evidence-backed disposition. Adoption requires usable production commands and focused tests; a schema sketch alone is insufficient. Deferral does not imply the feature exists.

**Verification and completion evidence:** For adoption, cover label normalization/duplicates, search intersections, Unicode, removals/restoration, comparison and unchanged scheduling. For deferral, document the actual usage evidence and the existing workflow that suffices.

**Dependencies and boundaries:** Optional after delivered discovery, command-contract and packaging foundations. This independent evaluation does not waive real platform verification or final release acceptance under 07.01/G07.1. Do not expand into arbitrary custom fields, reports, workflow rules, assignees/permissions or an extensible project-management platform.

## Sequence hardening — Measured architecture, performance, and correctness repairs

<!-- sequence: {"items": ["08.01", "08.02", "08.03", "08.04", "G08.1"]} -->

Source-driven maintenance on the 0.15.0 implementation. Preserve the public verbs, file authority, historical evidence, and scheduling semantics. Fix reproduced defects and use bounded, identical-input measurements rather than speculative framework expansion.

## 08 — Tasks

<a id="todo-08-01"></a>

- [x] **08.01 — Validate deep dependency graphs without Python recursion**

<!-- task: {"requires": ["01.06"], "after": [], "priority": 10, "unit": null} -->

Outcome: valid finite dependency chains must not fail because of Python's call-stack limit; actual cycles retain useful edge diagnostics.

Observed defect: verification/0.16.0/baseline-probes.json records RecursionError for 1,500 pending tasks ordered before their prerequisites.

Implementation: replace recursive graph traversal with an explicit stack over the existing contracted work-unit graph. Preserve source order, joint-unit internal-requires handling, illegal internal ordering rejection, optional-group barriers, gate semantics, and actual task/kind cycle messages. Do not raise the interpreter recursion limit or cap the catalogue.

Acceptance: forward and reverse deep acyclic graphs validate; a late deep back-edge yields a normal invalid-data error with the concrete cycle, not a traceback. Ordinary CLI checking supports the same input without writes.

Verification: regression tests exceeding the default recursion depth, cycle diagnostics, a graph with disconnected branches and declared joint units; preserve existing graph tests. Record focused results before completion.

<a id="todo-08-02"></a>

- [x] **08.02 — Plan using a per-call dependency frontier rather than whole-queue rescans**

<!-- task: {"requires": ["08.01"], "after": [], "priority": 10, "unit": null} -->

Outcome: full and partial forecasts do work proportional to the pending dependency graph and emitted recommendations rather than repeated scans of all remaining tasks.

Observed cost: the baseline 600-task forecast performs 604 pending scans and 182,100 blocker queries. This is redundant work, not a reason to truncate valid results.

Implementation: prepare a disposable planner graph for one captured snapshot; maintain missing external prerequisite counts and deterministic priority ordering, releasing dependants when a whole pending work unit is hypothetically completed. Separate forecasting from Tracker snapshot validation. Do not cache across calls, advance Git/time, complete excluded tasks, or treat deferred alternatives as completed.

Acceptance: preserve the complete plan object, not just task order: active priority, reconsidered waits, numeric priority and catalogue ties, source blockers, original ready labels, partially completed joint members, optional policy, short forecasts, mixed date/commit/indefinite alternatives, and after_forecast meaning must agree with the former semantics.

Verification: differential checks against a test-only reference planner over seeded acyclic graphs and varied states; deterministic operation-count bounds; same-input medians on small, large, chained, and real Plymux catalogues. No wall-clock thresholds in ordinary regression tests.

<a id="todo-08-03"></a>

- [x] **08.03 — Filter and paginate inventory before building detailed inspection rows**

<!-- task: {"requires": ["08.02"], "after": [], "priority": 10, "unit": null} -->

Outcome: searching for one item or asking for a small page must not deep-copy and hydrate every task's dependencies, history, and eligibility first.

Observed cost: a 600-task search matching one item materializes 600 full status rows. The parser also rediscovers descriptions that already have validated metadata positions.

Implementation: filter and stably sort lightweight live/archive task references, calculate truthful total and matched counts, apply pagination, and only then construct detached normal-status rows for the requested page. Reuse parsed description boundaries rather than rerunning fence/metadata parsing per access. Avoid persistent mutable caches.

Acceptance: inventory/status row equality, ordering (including archive times, Unicode and leading-zero identities), all filter combinations, group validation, counters, offsets, labels and current snapshot eligibility remain unchanged. Read-only filters neither query irrelevant deferral history nor bypass state validation. Preserve exact original Markdown, CRLF and fenced examples.

Verification: parity tests over live/removed/optional/blocked/deferred items, zero and oversized pages, stable ties, Unicode search, and parser positions. Instrument row construction to require only displayed rows; compare bounded baseline/candidate measurements.

<a id="todo-08-04"></a>

- [x] **08.04 — Isolate context reports and ignore fenced group-heading examples**

<!-- task: {"requires": ["08.03"], "after": [], "priority": 10, "unit": null} -->

Outcome: inspection data cannot mutate an already validated graph, and full context must identify the real owning group rather than a code example.

Observed defects: mutating members/dependency kinds returned by status(context=True) changes Tracker.units and Tracker.edges. A fenced fake group heading wins over the actual group introduction.

Implementation: return detached nested membership/edge collections at the shared detail boundary. Locate group-context spans using the same offset-preserving fence mask as catalogue parsing, then slice the original text to retain formatting. Keep grouping independent of sequence ordering and task prerequisites.

Acceptance: modifying any returned context membership or edge-kind list leaves future plan/status/impact unchanged. Fenced fake headings and anchors cannot redirect or truncate real group context, while actual prose and fenced example bytes remain intact. Normal command output remains compatible in shape.

Verification: explicit before/after mutation checks, context with only a fenced fake heading, actual introductions containing fenced anchors/headings, CRLF and Unicode source preservation, and existing context/CLI regressions.

<a id="todo-g08-1"></a>

- [x] **G08.1 — Verify the combined hardening delivery and package measured evidence**

<!-- task: {"requires": ["08.04"], "after": [], "priority": 10, "unit": null} -->

Outcome: ship the graph, planning, inventory, and context repairs together without regressions or unverified performance claims.

Scope: reuse focused defect/regression evidence; run the complete runnable test suite on the combined source, exercising the existing installed wheel built from its source distribution and actual wrapper workflows. Verify the exact final bundle's manifest, fresh extraction, tracker state, and public CLI results. Compare deterministic source ZIP rebuilds. Preserve all original test methods, original Plymux fixtures, previous completion messages, and frozen backlog seed.

Performance acceptance: record same-environment medians, workload definitions/hashes, reference/candidate semantic agreement, and structural work-count reductions. Distinguish isolated in-process algorithm measurements from CLI end-to-end behavior; do not claim all commands accelerate by the same ratio.

Tracking: all work must be added, selected, noted and completed through queuetie's CLI. Only evidence-supported items close. Keep 07.01 and G07.1 pending without pretending Linux execution establishes macOS, Bash 3.2, or minimum-Python acceptance.

Verification artifacts: full suite log/structured case outcomes, focused tests, before/after probes and benchmark report, source/fixture preservation report, exact archive verification, and a short architecture/bug-fix rationale.

## Sequence input-integrity — Robust inputs, scoped snapshots, and indexed evidence

<!-- sequence: {"items": ["09.01", "09.02", "09.03", "09.04", "09.05", "09.06", "G09.1"]} -->

Repair reproduced input and locking failures and remove repeated completion-history scans without changing command vocabulary, file ownership, or release acceptance requirements.

## 09 — Tasks

<a id="todo-09-01"></a>

- [x] **09.01 — Reject special lock files and changed lock identities**

<!-- task: {"requires": [], "after": [], "priority": 15, "unit": null} -->

Outcome: readers and writers use ordinary stable lock inodes only, without blocking on a FIFO or locking a directory/device.

Implementation: share descriptor admission between read and write locking, open nonblocking with no symlink following, validate the descriptor as a regular file, and reject stale writer inodes after waiting. Keep persistent lock files and coherent reader retry behavior; do not claim safety against arbitrary hostile noncooperating directory mutation.

Acceptance: FIFO, symlink, directory and exchanged-inode cases fail promptly and leave managed inputs unchanged. Existing absent-reader-lock and concurrent publication semantics still pass. The actual CLI emits a structured error without a traceback or indefinite open.

Verification: descriptor-type and cleanup unit tests; isolated CLI FIFO repro with a subprocess guard; existing reader/writer barrier and failure-recovery tests. No lock inode deletion on normal success.

<a id="todo-09-02"></a>

- [x] **09.02 — Index completion records once per parsed journal**

<!-- task: {"requires": [], "after": [], "priority": 15, "unit": null} -->

Outcome: evidence checks and history assembly avoid repeated whole-journal scans as completed work accumulates.

Implementation: build immutable per-task and per-cycle indexes alongside the parsed journal, preserving record order, exact payload bytes, line/span data and provenance. Count completions and compute reopening evidence cutoffs once; reuse indexes in lifecycle, notes, completion retries and history lookup. Keep all indexes tied to one parsed input, without a persistent filesystem cache.

Acceptance: checks, histories, retry decisions and corruption diagnostics match the original behavior. Old evidence cannot certify reopened/rechecked tasks. Unknown cycle, missing history, altered payload and order violations remain rejected. Detached public reports cannot mutate an index.

Verification: work-count assertions and semantic oracle comparisons including multi-cycle reopen/restore histories, notes, archives, CRLF and legacy evidence. Measure identical before/after workloads with raw samples; do not use wall-clock test thresholds or claim whole-CLI ratios for snapshot queries.

<a id="todo-09-03"></a>

- [x] **09.03 — Compare configured catalogues without consulting unrelated incoming state**

<!-- task: {"requires": [], "after": [], "priority": 15, "unit": null} -->

Outcome: comparison depends on incoming definitions, their configuration binding and local optional-group policy, not the incoming selection, journal, recovery state or optional policy.

Implementation: capture configured incoming catalogue bytes under the same coherent shared-lock protocol, with before/after configuration and content checks; avoid reading unrelated state, journal, TODO, Git history and policy bytes. Preserve standalone and self-snapshot comparison behavior; reject path-binding changes rather than silently comparing a different file.

Acceptance: valid incoming definitions compare with missing or malformed incoming state and differently configured optional policy; invalid definitions still fail under local policy. Readers wait for cooperating writers and never recover another project or create a missing lock.

Verification: CLI and direct API tests for independent state/policy, read-set assertions, writer barriers, configuration rebinding and repeated-edit conflicts, self comparison and standalone files. Both projects remain byte- and mtime-unchanged by successful or rejected reads.

<a id="todo-09-04"></a>

- [x] **09.04 — Use one strict JSON input boundary for state and catalogue metadata**

<!-- task: {"requires": [], "after": [], "priority": 15, "unit": null} -->

Outcome: malformed numeric or Unicode JSON input produces a structured invalid-data error before publication rather than a raw ValueError/RecursionError or deferred encoding crash.

Implementation: consolidate task and sequence metadata and state/policy decoding, retaining duplicate-key detection and contextual file/item diagnostics. Reject non-finite numbers and lone Unicode surrogates; translate parser numeric-size/depth failures to TaskError without changing process-wide limits. Do not restrict string task IDs or silently normalize retained source text.

Acceptance: valid Unicode, escaped surrogate pairs, ordinary numbers and supported nesting retain meaning; NaN/Infinity, exponent overflow, oversized numeric literals, lone surrogates and malformed data fail without any managed-file writes. Unknown metadata fields remain errors and malformed input never escapes the JSON response contract.

Verification: direct decoder tests and CLI state, task/sequence, policy and incoming-comparison cases; byte-preservation checks including completion and removal attempts. Existing duplicate-key, catalogue and recovery tests remain intact.

<a id="todo-09-05"></a>

- [x] **09.05 — Reject special configuration files before reading bytes**

<!-- task: {"requires": [], "after": [], "priority": 15, "unit": null} -->

Follow-up review reproduced the same blocking-open hazard when queuetie.toml itself is a FIFO: Config.load reads it before general path validation. Add descriptor-based nonblocking regular-file admission for optional configuration reads, preserve missing-file behavior and exact bytes, reject special files without any tracker mutation, and close descriptors on errors. Verify stable FIFO and descriptor-substitution cases, ordinary and missing configuration, and the public JSON error outcome. Do not change ordinary snapshot publication or text stdin semantics.

Review extension: descriptor ownership must include failures while constructing the Python file wrapper, not only failures inside the with body. Apply the same correction to the existing private editor-draft reader. Directory substitution and injected fdopen failure must close the OS descriptor exactly once and retain draft/source bytes.

<a id="todo-09-06"></a>

- [x] **09.06 — Finish closed-output-pipe handling before interpreter shutdown**

<!-- task: {"requires": ["09.05"], "after": [], "priority": 15, "unit": null} -->

Outcome: a consumer that closes stdout or stderr early does not turn an otherwise completed queuetie command into Python exit 120, an ignored shutdown exception, or a traceback. Actual piped status inspection exposed the delayed-buffer-flush case after the earlier in-body BrokenPipe handler returned.

Implementation: place an explicit flush boundary around the canonical CLI entrypoint, including argparse help/version exits; neutralize only a demonstrably broken output descriptor before interpreter teardown. Preserve ordinary JSON/error exit codes, avoid a process-wide SIGPIPE handler, and never replay a mutation after output failure. In-process redirected StringIO must continue to work.

Acceptance: small buffered and large immediate writes, help/version, stderr errors, early-closing consumers, and a completed mutation with closed output terminate cleanly. Accepted completion evidence appears exactly once. Normal readable streams and non-pipe errors retain their existing behavior.

Verification: actual subprocess pipes with no readers or a consumer that closes after the first line, plus in-process contract regression tests. Record the failing 0.17 candidate reproduction before the fix; run the complete suite again on the final repaired source.

<a id="todo-g09-1"></a>

- [x] **G09.1 — Verify integrated input hardening and evidence scalability**

<!-- task: {"requires": [], "after": [], "priority": 15, "unit": null} -->

Deliver all five Group09 repairs through source CLI, real Bash wrapper and isolated installation. Run all runnable tests with no unreported skips; retain original fixtures and prior history. Verify exact delivered archive, input hashes, permissions and wrapper reuse. Record measured scope accurately; do not close 07.01 or G07.1 without their required external platform evidence.

## Sequence epoch-delivery — Evidence-backed epoch closure and roadmap migration

<!-- sequence: {"items": ["10.01", "10.02", "G10.1"]} -->

Support explicit closing of a named sequence/series/epoch through its final gate, preserving descriptions and managed completion commentary. Validate the neovim-for-obsidian migration workflow and qualify a source release without claiming unavailable platform acceptance.

## 10 — Tasks

<a id="todo-10-01"></a>

- [x] **10.01 — Close named epochs through their final gate with commentary**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Add done --sequence with epoch/series selector aliases. Resolve and validate the final gate under the writer lock; preserve evidence-first recovery, exact retries, dry runs, editor conflict protection, optional policy and reopening semantics. Keep descriptions in sequence metadata and use the gate task as the single closure identity. Test premature/no-gate closure, messages, retry/recovery, aliases, editor changes and optional gates.

<a id="todo-10-02"></a>

- [x] **10.02 — Document and qualify the epoch closure release**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Document descriptions, final-gate closure, progress and evidence lookup, and independent generated roadmap projections. Validate the supplied roadmap migration with stable legacy IDs and deferred boundaries. Run all runnable product tests and exact-bundle verification, preserve existing unsupported-platform qualification items, and package version 0.18.0 with source/tests/docs and honest execution records.

<a id="todo-g10-1"></a>

- [x] **G10.1 — Accept evidence-backed epoch closure release**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Close only after 10.01 and 10.02 pass their scoped acceptance criteria. Record full runnable-suite results, migration checks and exact candidate bundle qualification. Do not close independent pending macOS/minimum-Python qualification.

## 11 — Tasks

<a id="todo-11-01"></a>

- [x] **11.01 — Provide strict native selection and explicit task aliases**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Implement opt-in native next selection in declared sequence order; never skip blocked or still-deferred first production work, never report blocked as complete, and exclude optional groups unless explicitly authorized. Preserve advisory plan behavior. Add explicit, validated task alias metadata with canonical resolution in reads and locked mutations, retaining aliases through removal/restore; eliminate title-parsing requirements. Cover validation, joint units, nonnumeric sequence order, completion and alias lifecycle with focused regressions.

<a id="todo-11-02"></a>

- [x] **11.02 — Generate and validate configurable roadmap views natively**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Add opt-in pending/completed/deferred Markdown projections, preserving descriptions, sequence descriptions, gate contracts and exact completion commentary. Keep completion journal separate. Use native snapshots and writer publication for freshness, automatic mutation regeneration, dry runs, path collision/symlink/unrelated-file protection and recoverable interrupted publication; no project-private imports or required migration backups. Keep all default behavior unchanged.

<a id="todo-11-03"></a>

- [x] **11.03 — Replace the Neovim adapter with native commands and project data**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Update the supplied neovim-for-obsidian overlay to native queuetie operations and a minimal submodule launcher. Preserve all canonical task identities, order, requirements and completion history; convert aliases to explicit metadata. Remove runtime dependencies on roadmap.py and historical migration fixtures, retain focused small-fixture integration coverage, and archive migration provenance separately. Preserve non-prompt Codette settings and unrelated instructions.

<a id="todo-11-04"></a>

- [x] **11.04 — Qualify and package native workflow release**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Run all runnable inherited and added tests, verify installed and checkout CLI paths and exact packaged artifacts, preserve original tests, record scope and failures honestly, and package complete 0.19.0 sources/tests/docs plus Neovim update without vendoring dependency source in the maintained parent. Do not claim unavailable macOS/minimum-Python/runtime qualification or publication to the private Git remote.

<a id="todo-g11-1"></a>

- [x] **G11.1 — Accept native workflow integration**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Close after 11.01 through 11.04 have passed scoped criteria, the project adapter can be removed with all required behavior native, and exact source bundle/integration checks pass. Record evidence without closing independent platform acceptance 07.01/G07.1.

## Sequence native-workflow — Native strict selection, aliases and roadmap views

<!-- sequence: {"items": ["11.01", "11.02", "11.03", "11.04", "G11.1"]} -->

Replace the Neovim project tracker shim with reusable opt-in queuetie capabilities and project configuration. Preserve default clients, evidence-first lifecycle recovery and historic Neovim requirements.

## 12 — Tasks

<a id="todo-12-01"></a>

- [x] **12.01 — Add cycle-safe organizational parentage independent of dependencies**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

Support one optional live parent per task at arbitrary depth. Keep the organizational forest independent of dependency/sequence/gate scheduling. Prevent self and indirect parenthood cycles on all loads and writes; handle batch, alias, editor, concurrent, preview and recovery paths. Expose parent/children/depth and a tree/subtree view without recursive JSON. Preserve legacy dotted IDs, exact archived metadata and independent completion/deferral semantics; refuse orphaning removals and validate restoration. Verify inherited and added tests, actual source and installed CLI workflows, source integrity and a complete downloadable bundle. Record implementation and execution evidence without closing independent 07.01/G07.1 platform acceptance.

<a id="todo-12-02"></a>

- [x] **12.02 — Audit and optimize independent parent edges with self-hosted evidence**

<!-- task: {"requires": ["12.02.01", "12.02.02", "12.02.03"], "after": [], "priority": 100, "unit": null} -->

Use queuetie itself to track this audit. Verify explicit parent assignment, replacement and clearing, cycle rejection without writes, arbitrary-depth forests and independent dependency scheduling. Find and reproduce correctness defects; optimize measured hierarchy-related hotspots without weakening validation, transactional publication or lifecycle safety. Deliver complete sources, tests, documentation and retained evidence. Leave 07.01 and G07.1 open until their external platform evidence is available.

<a id="todo-12-02-01"></a>

- [x] **12.02.01 — Repair editor parent-identity conflicts and audit edge correctness**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "parent": "12.02"} -->

Reproduce parent alias retargeting during add/edit editor sessions. Preserve the intended parent identity through optimistic concurrency checks while allowing unrelated changes. Test add, replace, clear, self/indirect cycles, aliases, batch edits, dry runs, read-only rejection, and dependency independence. Retain failing baseline evidence and passing regression tests.

<a id="todo-12-02-02"></a>

- [x] **12.02.02 — Optimize hierarchy editing and deep-tree presentation**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "parent": "12.02"} -->

Measure and remove repeated full-catalogue copies in batch editing and unnecessary completed-dependency scans for organizational-only changes. Bound indentation expansion in generated and human hierarchy views without imposing a model depth limit or truncating nodes. Retain stable order, exact depth/parent information and full validation; record before/after timings and output sizes with reproducible benchmarks and deterministic regression coverage.

<a id="todo-12-02-03"></a>

- [x] **12.02.03 — Qualify and bundle the parent-edge audit release**

<!-- task: {"requires": ["12.02.01", "12.02.02"], "after": [], "priority": 100, "unit": null, "parent": "12.02"} -->

Run the untouched inherited baseline, all runnable updated tests and exact source-bundle verification, installed-wheel and wrapper coverage. Record actual platform scope and counts, keep unrelated platform acceptance open, update hierarchy documentation and changelog, complete tracked work only with supporting evidence, and deliver source/tests/docs/evidence plus checksums.

## Sequence model-overrides — Native model metadata and task semantics

<!-- sequence: {"items": ["13.01", "13.02", "13.03", "13.04", "13.05", "13.06", "13.07", "13.08", "G13.1"]} -->

Implement the optional atomic provider/spec pair as native task metadata, without 0.20.1 compatibility. Preserve source fidelity, lifecycle and scheduling independence. This sequence does not require provider plugins to execute.

## Sequence provider-runtime — Versioned plugin API and bounded validation runtime

<!-- sequence: {"items": ["14.01", "14.02", "14.03", "14.04", "14.05", "14.06", "14.07", "14.08", "G14.1"]} -->

Deliver a public parse-and-validate API, strict result protocol, explicit outcomes, bounded workers, provenance and conformance tools. Runtime safety is fault containment for trusted code, not a sandbox.

## Sequence provider-discovery — Always-present bundled discovery and explicit trust

<!-- sequence: {"items": ["15.01", "15.02", "15.03", "15.04", "15.05", "15.06", "15.07", "15.08", "G15.1"]} -->

Always include src/queuetie/provider_plugins/ relative to the running source/package, alongside user/configured file and entry-point sources. Keep discovery separate from execution and trust; repositories cannot approve their own code.

## Sequence model-cli — Model authoring policies and consumer-facing CLI

<!-- sequence: {"items": ["16.01", "16.02", "16.03", "16.04", "16.05", "16.06", "16.07", "16.08", "G16.1"]} -->

Connect native metadata to explicit validation/description/checking while retaining the existing JSON/stream contract, raw inspection and plugin-free tracking. Validate outside publication locks against captured inputs.

## Sequence provider-codex — First-party Codex provider

<!-- sequence: {"items": ["17.01", "17.02", "17.03", "G17.1"]} -->

Deliver a real, bundled codex provider at src/queuetie/provider_plugins/codex.py using the public plugin API. Audit its grammar, implement offline interpretation, and qualify source/installed behavior independently of the other provider sequences.

## Sequence provider-claude — First-party Claude provider

<!-- sequence: {"items": ["18.01", "18.02", "18.03", "G18.1"]} -->

Deliver a real, bundled claude provider at src/queuetie/provider_plugins/claude.py using the public plugin API. Audit its grammar, implement offline interpretation, and qualify source/installed behavior independently of the other provider sequences.

## Sequence provider-grok — First-party Grok provider

<!-- sequence: {"items": ["19.01", "19.02", "19.03", "G19.1"]} -->

Deliver a real, bundled grok provider at src/queuetie/provider_plugins/grok.py using the public plugin API. Audit its grammar, implement offline interpretation, and qualify source/installed behavior independently of the other provider sequences.

## Sequence provider-kimi — First-party Kimi provider

<!-- sequence: {"items": ["20.01", "20.02", "20.03", "G20.1"]} -->

Deliver a real, bundled kimi provider at src/queuetie/provider_plugins/kimi.py using the public plugin API. Audit its grammar, implement offline interpretation, and qualify source/installed behavior independently of the other provider sequences.

## Sequence provider-deepseek — First-party DeepSeek provider

<!-- sequence: {"items": ["21.01", "21.02", "21.03", "G21.1"]} -->

Deliver a real, bundled deepseek provider at src/queuetie/provider_plugins/deepseek.py using the public plugin API. Audit its grammar, implement offline interpretation, and qualify source/installed behavior independently of the other provider sequences.

## Sequence model-integration — Five-provider packaging and integrated product acceptance

<!-- sequence: {"items": ["22.01", "22.02", "22.03", "22.04", "22.05", "22.06", "G22.1"]} -->

Integrate all five first-party providers, native tracker workflows, offline constraints, documentation and clean installation paths. Close only after the framework and every provider meet their own acceptance criteria.

## Sequence model-release — Evidence-backed model/provider release qualification

<!-- sequence: {"items": ["23.01", "23.02", "23.03", "23.04", "23.05", "G23.1"]} -->

Run all runnable inherited/new tests, qualify real available environments, verify exact artifacts and close feature gates with honest evidence. Existing independent minimum-Python/macOS gates remain independent and open without their actual evidence.

## 13 — Tasks

<a id="todo-13-01"></a>

- [x] **13.01 — Specify native override schemas and executor boundaries**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Turn the accepted model/provider design into normative format and executor contracts before implementing storage.

**Acceptance criteria.** Define an optional model_override object with exactly provider and spec; absent storage means delegation and JSON inspection emits null. Require lowercase provider identifiers matching [a-z][a-z0-9_-]{0,63}, nonblank Unicode specs and documented limits. Preserve the decoded raw string without trimming, interpolation or canonical replacement. Explicitly remove old-reader compatibility and extension/sidecar workarounds; old catalogues with no override remain naturally valid.

**Verification.** Add contract fixtures for absent, complete, partial, null, extra-key and wrong-type objects. Document whether all remaining scalar controls are rejected or safely escaped, with byte-limit and multiline rules.

**Boundaries.** No default model, inheritance, phase overrides, credentials, ranking, execution, network checks or persisted derived description.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-13-02"></a>

- [x] **13.02 — Parse and serialize strict native model overrides**

<!-- task: {"requires": ["13.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Extend catalogue validation, source spans and serialization to the new native field.

**Acceptance criteria.** Reject partial pairs, unknown nested fields, duplicate keys, invalid identifiers, blank specs, invalid Unicode and limit violations. Round-trip the exact decoded specification, including leading/trailing significant text, Unicode and multiline input. Escape comment delimiters and reserved Markdown structure safely; localized changes preserve unrelated task bytes, line endings and modes.

**Verification.** Exercise malformed nested JSON, delimiter-like strings, NUL/surrogates, boundary sizes, CRLF, fenced examples and repeated parse/write cycles. Verify failures publish nothing.

**Boundaries.** No provider imports in parsing or structural checks.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-13-03"></a>

- [x] **13.03 — Author and clear atomic overrides across task edit paths**

<!-- task: {"requires": ["13.02"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Add structural model authoring to add/edit and explicit-set batch/editor/preview paths.

**Acceptance criteria.** Provide --model-provider plus exactly one of --model-spec or --model-spec-file; - reads UTF-8 stdin once. Require the whole pair on replacement, reject conflicting/missing options, and make --clear-model remove the entire object. Support aliases and explicit multi-item sets, dry-run before/after data, editor changes and genuine no-ops. Description edits preserve metadata; one invalid target rejects the proposed set.

**Verification.** Test add/edit/batch/editor, clear/absent clear, string/file/stdin, Unicode/newlines, aliases, conflicting inputs and previews without reserved IDs or writes.

**Boundaries.** Provider authoring policy is integrated in 16.01; do not add independent provider/spec mutation semantics.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-13-04"></a>

- [x] **13.04 — Preserve overrides throughout lifecycle and definition snapshots**

<!-- task: {"requires": ["13.02"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Carry native model metadata through completion, reopening, removal, restoration, archived definitions and recovery snapshots.

**Acceptance criteria.** Complete/reopen retain the pair. Remove/restore round-trip exact metadata even when a provider is absent or now rejects the spec. All definition snapshots, receipts and revision identities include the field; archived requests are not execution evidence. Preserve journal semantics and unrelated historical notes.

**Verification.** Cover complete/reopen cycles, retired identities, restore, custom paths, old archives without the field, interrupted publication and recovery with provider loading made to fail if called.

**Boundaries.** Do not revalidate unchanged historical overrides or retroactively describe them as successfully executed.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-13-05"></a>

- [x] **13.05 — Expose raw overrides in inventory views and semantic comparisons**

<!-- task: {"requires": ["13.03", "13.04"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Include native model requests in detached task reports, working context, comparisons and derived views.

**Acceptance criteria.** Return model_override consistently as a pair or null, support provider and override-presence filters without plugins, and render compact human indicators with safe escaping. Comparisons and previews identify model_override changes separately from prose and include before/after values. Regenerated TODO/roadmap projections preserve request information without persisting resolution results.

**Verification.** Test every definition-output builder, empty inventories, filtering/sorting/pagination, detached mutation isolation, context, view freshness, changed-only pairs and raw-string differences.

**Boundaries.** No plugin imports, model ranking or reclassification as description changes.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-13-06"></a>

- [x] **13.06 — Summarize joint-unit requests without changing scheduling**

<!-- task: {"requires": ["13.05"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Define per-member and aggregate model information for jointly implemented units.

**Acceptance criteria.** Emit delegate when all pairs are absent, uniform when every member has the same pair, mixed for explicit-plus-absent members with one pair, and conflict for distinct explicit pairs. Compare exact stored pairs, retain all members, and never synthesize inheritance. All actual task/gate items may have overrides; parent/group/sequence relations, readiness, priorities and optional policy remain independent.

**Verification.** Cover every aggregate, differing specs with equal plugin descriptions, parent/gate/sequence cases, partial completion and unit membership edits. Differentially verify unchanged scheduling, deferrals and selection.

**Boundaries.** Mixed/conflict remains valid catalogue data; strict executor policy is opt-in and owned by 16.04.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-13-07"></a>

- [x] **13.07 — Protect override publication and localized concurrent edits**

<!-- task: {"requires": ["13.03", "13.04"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Apply existing coherent-snapshot and writer/publication protections to model metadata.

**Acceptance criteria.** Validate complete proposed generations; protect pair identity across aliases/editor sessions and concurrent same-field updates while allowing independent safe edits. Include overrides in stale-input comparisons and recovery artifacts, preserve file modes/CRLF and deterministic no-ops, and provide a clean pre-publication hook for later model validation.

**Verification.** Exercise cooperating writers, external editors, alias retargeting, stale snapshots, failure injection before/after individual file replacement and recovered exact retries.

**Boundaries.** No plugin execution under the writer lock and no new claim of multi-file database transactions.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-13-08"></a>

- [x] **13.08 — Qualify structural model metadata through real CLI workflows**

<!-- task: {"requires": ["13.06", "13.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Provide a shared source/wrapper/installed acceptance scenario for plugin-free metadata behavior.

**Acceptance criteria.** Run the scenario across all structural authoring, inspection, comparison and lifecycle paths, including joint-unit summaries, custom files and optional work. Establish regression ownership for the new field without weakening inherited tests. Ordinary tracker operations succeed with missing or deliberately broken provider candidates.

**Verification.** Execute focused regressions and the same public workflow from source, a fresh wrapper and an isolated sdist-built wheel; retain commands and actual results.

**Boundaries.** This gate qualifies storage and task semantics, not provider validation or the full release.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g13-1"></a>

- [x] **G13.1 — Accept native model metadata and semantics**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept the complete native, plugin-independent task override lifecycle and scheduling contract.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 14 — Tasks

<a id="todo-14-01"></a>

- [x] **14.01 — Publish the versioned provider plugin SDK contract**

<!-- task: {"requires": ["13.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Create supported Protocol/result/diagnostic/exception types for file and entry-point plugins.

**Acceptance criteria.** Require an exported plugin object with api_version, provider_id, plugin_version, description_schema and parse_model_spec(raw_spec, *, config). One operation validates and describes. Distinguish invalid-spec, invalid-config and unexpected failures; keep implementation/API/description versions separate. Pass only explicit non-secret configuration and raw text, not tracker objects.

**Verification.** Test conforming implementations without inheritance, missing/wrong members, call signatures, identity mismatch, unsupported versions and documented exceptions.

**Boundaries.** Use explicit runtime enforcement rather than assuming Protocol membership checks types. No credentials, execution payloads or runtime third-party requirement.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-14-02"></a>

- [x] **14.02 — Validate strict JSON descriptions and typed model outcomes**

<!-- task: {"requires": ["14.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Implement the data boundary for model resolution and plugin diagnostics.

**Acceptance criteria.** Represent not_applicable, unchecked, valid, unvalidated, invalid and plugin_error with stable reason codes; expose local validation scope. Validate an object-only description, string keys, finite numbers, valid Unicode and bounded depth/size; reject arbitrary objects/cycles and malformed worker messages. Failed resolution has description null and never loses the raw pair. Diagnostics include code, severity, message and optional offsets.

**Verification.** Cover each outcome, warnings, NaN/Infinity, repeated keys at transport decode, cyclic/oversized/deep payloads, bad Unicode, invalid spans and output containing attempted terminal controls.

**Boundaries.** A valid description is not an API request or proof of remote model access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-14-03"></a>

- [x] **14.03 — Load and execute plugins through an isolated worker protocol**

<!-- task: {"requires": ["14.02"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Keep plugin module initialization and parse calls outside the CLI process.

**Acceptance criteria.** Execute only the selected approved candidate in a worker using a narrow versioned protocol; bind declared identity and API before accepting results. Capture incidental stdout/stderr separately from the result channel. Prevent workers from receiving mutable task/publication handles and avoid accidental imports from the working directory. Handshake/import/config/parse failures remain typed.

**Verification.** Test import-time prints/errors, missing dependencies, wrong exports, SystemExit, malformed replies, worker termination and unrelated broken candidates. Verify no plugin output reaches JSON stdout.

**Boundaries.** A worker is not a security sandbox or assurance that arbitrary Python is harmless.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-14-04"></a>

- [x] **14.04 — Bound worker time output cancellation and process cleanup**

<!-- task: {"requires": ["14.03"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Contain plugin hangs, excessive output and interrupted executions.

**Acceptance criteria.** Apply configurable user-bounded limits to import plus execution, result bytes, captured diagnostics and nesting. Use proposed starting limits of 16 KiB spec, 1 MiB result, depth 32 and five seconds per request, refined with evidence. Terminate/reap workers and supported descendant process groups on timeout/interruption; report truncation and failure explicitly. Project config cannot weaken user ceilings.

**Verification.** Use sleeping, flooding, malformed, prematurely exiting and descendant-spawning fixtures; verify no stale process/pipes, deadlocks, unbounded retained output or corrupt CLI streams. Test near-limit success.

**Boundaries.** No host-speed assertions or sandbox claim; document OS-specific cleanup limits honestly.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-14-05"></a>

- [x] **14.05 — Resolve providers lazily with complete provenance and failure reasons**

<!-- task: {"requires": ["14.04", "15.04", "15.05", "15.06"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Connect registry selection, worker execution and typed resolution into one reusable service.

**Acceptance criteria.** Load only a requested trusted candidate; differentiate absent/disabled/untrusted/ambiguous providers from invalid specs and plugin failures. Return raw request, detached result, selected source, plugin versions, artifact/dependency identities and non-secret configuration fingerprint. No override does not discover/load plugins; ordinary reads/plans/lifecycle paths remain plugin-free.

**Verification.** Exercise all statuses and discovery origins, configured bindings, unrelated broken plugins, config failures, provenance changes and per-task versus standalone callers.

**Boundaries.** Never fallback silently, classify a missing plugin as invalid, or persist the result in metadata.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-14-06"></a>

- [x] **14.06 — Deduplicate deterministic resolution within coherent invocations**

<!-- task: {"requires": ["14.05"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Avoid repeated work without creating a stale persistent description store.

**Acceptance criteria.** Key invocation-local results by exact raw string, provider identity, code/dependency artifact identity and captured configuration. Return detached data; do not let one caller mutate another result. Use one coherent input snapshot, bound cache growth and invalidate changed identities. Require declared packaged interpretation data/config rather than ambient network, clock, random or account-dependent rules.

**Verification.** Count calls for repeated pairs, different providers/config/versions, changed helpers, empty overrides and large inventories. Test result mutation isolation and bounded memory behavior without brittle timing targets.

**Boundaries.** No persistent cache or silent raw canonicalization; deterministic plugin behavior remains part of the trusted-code contract.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-14-07"></a>

- [x] **14.07 — Ship plugin conformance tooling and two genuinely different examples**

<!-- task: {"requires": ["14.06", "15.03"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Make third-party provider authoring a supported, testable public extension point.

**Acceptance criteria.** Provide reusable conformance cases, a standalone file example and an installed entry-point example with different specification grammars. Document contract/versioning/configuration/diagnostics and offline determinism. Validate examples through real discovery/workers and strict JSON; expose explicit provider checks without executing examples during basic listing.

**Verification.** Build/install the entry-point example in isolation and run both through positive/negative corpus cases, identity/version failures and deterministic repeat checks.

**Boundaries.** Examples are not production providers and must not be advertised as the five first-party implementations.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-14-08"></a>

- [x] **14.08 — Qualify the runtime fault matrix and plugin-free fast paths**

<!-- task: {"requires": ["14.07", "15.08"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Run integrated fault-containment and structural performance coverage over the completed runtime.

**Acceptance criteria.** Cover absent, untrusted, disabled, malformed, crashing, hanging and noisy plugins without breaking unrelated providers or basic commands. Establish bounded work/call-count assertions and clean worker teardown. Retain a reusable hostile-fixture corpus and actual platform scope.

**Verification.** Run focused worker/registry/conformance tests plus public CLI probes with adversarial fixtures; verify typed errors, raw-data availability, clean streams and no load during ordinary tracking.

**Boundaries.** No live model calls and no declaration of security isolation beyond implemented containment.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g14-1"></a>

- [x] **G14.1 — Accept versioned provider runtime and conformance**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept the typed, bounded, lazy provider execution contract, with reusable third-party authoring evidence.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 15 — Tasks

<a id="todo-15-01"></a>

- [x] **15.01 — Always discover the bundled source and installed plugin directory**

<!-- task: {"requires": ["14.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Establish src/queuetie/provider_plugins/ as the conventional first-party plugin package.

**Acceptance criteria.** Every provider-discovery operation includes the bundled directory, independent of CWD, project root, extra directories, environment configuration, invocation path or absent project config. Resolve relative to the running queuetie package so source, editable and wheel installs behave alike. Enumerate candidates without imports. Keep discovery visible even for explicitly disabled candidates; configuration cannot remove this root.

**Verification.** Test arbitrary working directories, --root elsewhere, spaces/Unicode paths, wrapper/source/installed entry points, no project, empty and missing bundled directories, additional roots and intentionally broken candidate files.

**Boundaries.** Always discover does not mean import on ordinary status. Only code shipped with the running queuetie installation receives bundled trust; a project lookalike directory does not.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-15-02"></a>

- [x] **15.02 — Discover configured user and project file providers without importing**

<!-- task: {"requires": ["15.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Add optional file-based candidate locations around the immutable bundled root.

**Acceptance criteria.** Support the XDG user provider directory with the documented fallback and explicit additional directories. Resolve project-relative paths from the captured project root, never the caller CWD. Match safe provider filenames and ordinary files, deduplicate resolved candidates, and define symlink/special-file behavior without traversal or hangs. Project discovery marks code untrusted until approval.

**Verification.** Test safe/unsafe names, relative paths, empty/nonexistent/unreadable locations, Unicode, symlink escapes, special files and import-time sentinel files that must remain unexecuted.

**Boundaries.** No recursive arbitrary filesystem search, self-approved project code or automatic package install.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-15-03"></a>

- [x] **15.03 — Discover installed entry-point providers in the active interpreter**

<!-- task: {"requires": ["15.02", "14.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Support the queuetie.providers entry-point group via package metadata.

**Acceptance criteria.** Discover registration name, object target and distribution identity without loading plugin code. Use the interpreter actually running queuetie and expose its environment to diagnostics. Reject unsafe/malformed registrations and retain duplicate candidates for deterministic resolution. Capture dependency/source identity sufficient for trust and provenance.

**Verification.** Build a tiny distribution in an isolated environment; test present/absent/wrong-interpreter installs, duplicates, malformed metadata and no module import during listing.

**Boundaries.** Do not install, update or fetch plugins or require third-party SDKs during discovery.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-15-04"></a>

- [x] **15.04 — Resolve duplicate provider registrations through explicit bindings**

<!-- task: {"requires": ["15.03"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Implement one deterministic registry for bundled, file and packaged candidates.

**Acceptance criteria.** Use stable candidate identities and explicit provider-to-candidate bindings. Without a binding select the only eligible trusted candidate; multiple eligible candidates yield a typed ambiguity error. Untrusted candidates cannot shadow trusted ones, no filesystem-order precedence applies, and explicit external replacements remain distinguishable from bundled providers. Verify a loaded provider_id matches its registration.

**Verification.** Test all source combinations, duplicate IDs, disabled candidates, stale bindings, untrusted lookalikes, enumeration-order changes and explicitly replacing a bundled provider.

**Boundaries.** Neither trust grants nor project path settings silently authorize replacement of the selected provider.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-15-05"></a>

- [x] **15.05 — Approve revoke and fingerprint external plugin trust safely**

<!-- task: {"requires": ["15.04"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Keep executable-code authorization outside repository-controlled configuration.

**Acceptance criteria.** Store project-plugin approval in user-local state and bind it to the resolved approved artifact, including declared local helpers/data/dependencies. Review and execute the same captured artifact; changed code invalidates pinned approval. Support explicit revoke and deliberate trusted-user-directory policy with distinct visible scope. Bundled trust belongs to the running installation, not project names. Refuse unapproved dependency expansion.

**Verification.** Cover approval/revoke, content replacement, symlink retargeting, helper changes, approval TOCTOU, malformed trust state, copied projects, and attempts by project TOML to self-approve.

**Boundaries.** Code fingerprints are identities, not signatures or a sandbox. Describe remaining installed-package dependency trust honestly.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-15-06"></a>

- [x] **15.06 — Validate provider configuration and user-controlled execution policy**

<!-- task: {"requires": ["15.05", "14.02"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Add native provider configuration without old-reader accommodation.

**Acceptance criteria.** Define discovery/settings/bindings/disabled candidates/authoring policy and execution limits with documented CLI, user, project and built-in precedence. Always retain bundled discovery; project settings cannot grant trust or raise user ceilings. Pass only provider-scoped explicit non-secret data to the selected plugin. Separate structural config errors from selected-provider config failures and fingerprint captured effective settings.

**Verification.** Test defaults, each override layer, invalid values, cross-provider isolation, captured config changes, secret-like prohibited settings, user limit enforcement and no provider imports in ordinary config parsing.

**Boundaries.** No separate compatibility config file, credential store, network profile or model default hierarchy.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-15-07"></a>

- [x] **15.07 — Expose provider discovery inspection checks and trust administration**

<!-- task: {"requires": ["15.06", "14.04"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Provide public provider list/show/check and explicit approve/revoke operations.

**Acceptance criteria.** List candidate origin, stable ID, selected/bound/disabled/trust state and running interpreter without importing modules. Show --load and check explicitly invoke the selected trusted provider and its conformance examples, returning structured diagnostics. Approval/revoke operates only on user authorization state and names the actual code scope; project commands cannot mutate trust implicitly.

**Verification.** Exercise human/JSON outputs, empty registries, all candidate sources, ambiguous/missing providers, explicit loading, help/completion no-load behavior, approval/revoke failures and stdout purity.

**Boundaries.** No installation, auto-upgrade or accidental arbitrary module import in read-only discovery.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-15-08"></a>

- [x] **15.08 — Qualify bundled-root invariants and safe discovery across installations**

<!-- task: {"requires": ["15.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Prove that the built-in provider location cannot disappear behind user/project configuration.

**Acceptance criteria.** Exercise one shared discovery fixture from source, relocated source, editable install, sdist-built wheel and fresh wrapper with CWD/project outside the installation. Always report bundled candidates, including disabled ones, while preserving trusted external selection rules. Verify packaging discovery and no import during metadata-only inspection.

**Verification.** Run focused path, registry, trust, entry-point and configuration tests with absent optional dependencies and hostile project lookalikes. Record actual source and installed results.

**Boundaries.** Production provider contents are delivered in Groups 17-21 and whole-package qualification in Group 22.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g15-1"></a>

- [x] **G15.1 — Accept unconditional bundled discovery and trust policy**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept always-present package-relative discovery, explicit candidate binding, import-free inspection and external trust administration.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 16 — Tasks

<a id="todo-16-01"></a>

- [x] **16.01 — Integrate auto required and skip policies into model authoring**

<!-- task: {"requires": ["13.03", "14.05", "15.06"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Apply provider validation only when supplying or changing an override.

**Acceptance criteria.** Expose --model-validation auto|required|skip and project default policy. Auto validates an available trusted provider; invalid/plugin_error rejects, unavailable/disabled/untrusted permits explicit unvalidated storage. Required accepts only valid; skip performs structure-only validation and labels unchecked. Ambiguous selection fails explicitly rather than choosing arbitrarily. Clear and unrelated edits do not load plugins; batch failure prevents intentional partial edits.

**Verification.** Test each policy against every resolution outcome, file/stdin/editor/batch changes, same-pair validation, no-op storage, warnings and failure without publication.

**Boundaries.** Do not persist validation status or require a plugin for completion, reopen or unchanged archive restoration.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-16-02"></a>

- [x] **16.02 — Resolve model descriptions in task context and selection outputs**

<!-- task: {"requires": ["13.05", "13.06", "14.05"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Add explicit --resolve-model inspection while preserving cheap raw requests.

**Acceptance criteria.** Status, inventories, context, relevant plan/next/selection results expose pair or null consistently; explicit resolution adds typed description/provenance without erasing raw data. Unit outputs retain every member and aggregation. Successful inspection may report an invalid/unvalidated result as data; ID-only modes remain exactly ID-only. Keep resolution opt-in and define incompatible flag combinations.

**Verification.** Test all public output paths, no-override, every resolution status, partial inventories, unit disagreements, detached results and untouched ordinary/ID-only output.

**Boundaries.** No plugin-driven scheduling changes or implicit fallback.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-16-03"></a>

- [x] **16.03 — Describe standalone specifications without creating a tracker**

<!-- task: {"requires": ["14.05", "15.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Provide model describe for direct provider/spec interpretation.

**Acceptance criteria.** Accept --provider and one of --spec or --spec-file, with - for UTF-8 stdin. Work without project initialization and use bundled/user sources plus explicitly supplied project context. Return the same raw/resolution structure as task inspection. A strict option fails for any unsuccessful required resolution, without creating tracker, trust or cache files.

**Verification.** Exercise source/wrapper/installed commands from nonproject directories, stdin/multiline input, unknown providers, invalid specs, strict/non-strict outcomes, limits and byte-identical no-write checks.

**Boundaries.** No live requests, SDK dependency, automatic trust or ambient credential/config inference.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-16-04"></a>

- [x] **16.04 — Check all model requests and optional single-model-unit policy**

<!-- task: {"requires": ["16.02", "16.03"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Integrate model validation into explicit catalogue checks.

**Acceptance criteria.** check --models covers all live tasks including completed ones and reports invalid/plugin_error as failures, unvalidated as warnings. --strict-models also fails for unvalidated. Provide explicit archived scope and --single-model-units to reject mixed/conflict requests when one aggregate choice is required. Report every issue in stable order with scope and counts; preserve raw input and diagnostics.

**Verification.** Test empty/live/completed/archived scopes, multiple failures, shared pairs, missing providers, joint-unit states, strict policies and exit/status/report completeness.

**Boundaries.** Ordinary check remains structural and plugin-free; unit conflicts do not globally invalidate scheduling.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-16-05"></a>

- [x] **16.05 — Complete human presentation filters help and safe shell completion**

<!-- task: {"requires": ["16.04", "13.05"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Make model requests discoverable without requiring users to parse task Markdown.

**Acceptance criteria.** Expose provider and has/no-override inventory filters, compact indicators and safely escaped full details. Document raw versus resolved views and status meanings. Complete command/flag/provider candidates using metadata-only discovery; never execute plugin code for help, version or shell completion. Avoid leaking credentials or unsanitized terminal controls in diagnostics.

**Verification.** Exercise filters with existing labels/tree/paging, multiline/control-containing raw specs, help/error text, Bash completion and malicious plugin sentinel files.

**Boundaries.** Do not add model-quality rankings or invoke provider APIs to populate completion.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-16-06"></a>

- [x] **16.06 — Finalize stable model CLI envelopes reason codes and exit behavior**

<!-- task: {"requires": ["16.05"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Extend the one existing CLI contract instead of inventing a second result format.

**Acceptance criteria.** Keep successful JSON on stdout, expected error documents on stderr with empty stdout, one trailing newline and stable command identity. Report model policy failures as model_validation_failed with all result details; distinguish plugin/config/usage/trust failures through typed codes. Inspection can succeed with an unsuccessful resolution; required checks/authoring fail with exit 2. Define interruption and broken-pipe behavior.

**Verification.** Snapshot command/field presence and outcomes across task inspection, standalone describe, provider administration and checks; verify plugin chatter cannot corrupt streams and English messages are not error classifiers.

**Boundaries.** No old-output mode or compatibility aliases solely for 0.20.1.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-16-07"></a>

- [x] **16.07 — Reject stale validation before publication without locking workers**

<!-- task: {"requires": ["13.07", "14.06", "16.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Bind accepted model edits to the exact task/config/plugin/trust inputs that were validated.

**Acceptance criteria.** Capture inputs, run workers outside the writer lock, then recheck relevant task generation, configuration, candidate binding, code/dependency identity and trust before publication. Revalidate boundedly or return an explicit conflict when inputs change. Preserve independent edits and original recovery/durability guarantees; approval/validation cannot race a code replacement.

**Verification.** Use barrier-based concurrent writers/editors, changed plugin helpers, revocation, config rebinding, alias retargeting, cancellation and injected publication failures. Verify workers never execute under the writer lock.

**Boundaries.** Do not claim rollback of already published files beyond existing recovery semantics.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-16-08"></a>

- [x] **16.08 — Qualify end-to-end model workflows in source wrapper and wheel**

<!-- task: {"requires": ["16.06", "16.07", "14.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Create one reusable real-command scenario for the complete metadata/runtime/CLI integration.

**Acceptance criteria.** Cover setting, replacing, clearing, auto/required/skip, raw and resolved outputs, check scopes, standalone describe, discovery/trust and publication conflicts with local fixtures. Repeat from source, fresh wrapper and an isolated installed wheel with index/network use disabled and no provider credentials.

**Verification.** Execute the scenario and focused full-command regression cases, recording exact environment, outcomes and unavailable platform rows. Verify old ordinary workflows remain plugin-free.

**Boundaries.** Local synthetic providers establish framework behavior; first-party semantics are qualified separately.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g16-1"></a>

- [x] **G16.1 — Accept model validation and description CLI integration**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept public authoring/inspection/checking/admin contracts and concurrency-safe validation with actual source/wrapper/wheel evidence.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 17 — Tasks

<a id="todo-17-01"></a>

- [x] **17.01 — Specify Codex grammar capability scope and fixtures**

<!-- task: {"requires": ["13.01", "14.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Specify Codex-oriented model identifiers and only documented model/reasoning controls, preserving requested values separately from any described defaults. Do not confuse the queuetie provider ID codex with Codex internal model-provider selection, profiles or execution policy.

**Acceptance criteria.** Review official Codex model/configuration documentation and capture retrieval date, source revision when available, supported options, model-dependent restrictions and bounded known-model knowledge. Do not infer support from model-name substrings or import local Codex settings. Define an unambiguous plugin-owned grammar for bare model names and structured options, version the JSON description schema, reject unknown/duplicate options and record omission-versus-explicit-default behavior. Prepare positive and negative fixture expectations, including aliases and unknown-model policy. Starting reference: https://developers.openai.com/codex/config-reference/.

**Verification.** Review fixture cases against primary sources; include malformed grammar, wrong types, unsupported known options/combinations, duplicates, whitespace/Unicode, aliases and future-looking model identifiers. Record uncertainty instead of making fixtures assert unverified service facts.

**Boundaries.** Unknown well-formed models/aliases follow an explicit forward-compatible syntax-versus-known-capability policy; unsupported known combinations are rejected rather than silently downgraded. Never emit shell commands or read auth, approval, sandbox or unrelated Codex configuration.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-17-02"></a>

- [x] **17.02 — Implement bundled Codex validation and description**

<!-- task: {"requires": ["17.01", "14.05", "14.07", "15.01", "15.06"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Implement src/queuetie/provider_plugins/codex.py as a first-party provider exporting the supported plugin object.

**Acceptance criteria.** Use provider_id codex, API/implementation/description versions, syntax help, examples and declared configuration. Parse/validate once and return strict deterministic JSON plus structured warnings; preserve the raw spec and distinguish invalid input from plugin/config failure. Ship any capability tables as bounded revisioned package data. Work offline with the standard-library core and without a Codex CLI, SDK or API key.

**Verification.** Run provider unit/corpus and public conformance tests, then resolve the provider through bundled discovery and a real worker. Verify no account, network, environment-model defaults or local client configuration are consulted.

**Boundaries.** Unknown well-formed models/aliases follow an explicit forward-compatible syntax-versus-known-capability policy; unsupported known combinations are rejected rather than silently downgraded. Never emit shell commands or read auth, approval, sandbox or unrelated Codex configuration.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-17-03"></a>

- [x] **17.03 — Qualify Codex plugin errors examples and installed use**

<!-- task: {"requires": ["17.02", "16.03", "15.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Finish supported syntax documentation and execution evidence for the bundled codex plugin.

**Acceptance criteria.** Run documented valid/invalid examples through standalone describe and task authoring/inspection from source, fresh wrapper and an isolated installed wheel. Validate deterministic descriptions, warnings, strict rejection, raw preservation and provenance. Ensure the plugin remains discoverable from arbitrary CWD/project roots and no optional vendor software is needed.

**Verification.** Exercise the complete provider corpus, selected/bundled/external-binding behavior, malformed config, unknown-model policy, absent credentials/network, package-data presence, description schema and all returned JSON values. Retain exact commands and results.

**Boundaries.** Do not label local syntax/capability checks as live account or service verification.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g17-1"></a>

- [x] **G17.1 — Accept first-party Codex provider**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept a functional codex plugin shipped in the unconditional source/package directory, not a stub, example-only file or deferred external dependency.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 18 — Tasks

<a id="todo-18-01"></a>

- [x] **18.01 — Specify Claude grammar capability scope and fixtures**

<!-- task: {"requires": ["13.01", "14.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Specify Claude-oriented model identifiers/aliases and supported effort/thinking settings as model-request data, without reproducing a full Claude Code execution configuration.

**Acceptance criteria.** Review official Claude model/configuration documentation. Record which aliases are symbolic, which fields depend on model/client revision, and how request data maps into the versioned description without reading account or user settings. Define an unambiguous plugin-owned grammar for bare model names and structured options, version the JSON description schema, reject unknown/duplicate options and record omission-versus-explicit-default behavior. Prepare positive and negative fixture expectations, including aliases and unknown-model policy. Starting reference: https://code.claude.com/docs/en/model-config.

**Verification.** Review fixture cases against primary sources; include malformed grammar, wrong types, unsupported known options/combinations, duplicates, whitespace/Unicode, aliases and future-looking model identifiers. Record uncertainty instead of making fixtures assert unverified service facts.

**Boundaries.** Do not silently expand account-dependent aliases, clamp effort, substitute another model or equate all thinking/budget modes. Preserve symbolic requests and report the limited offline validation scope explicitly.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-18-02"></a>

- [x] **18.02 — Implement bundled Claude validation and description**

<!-- task: {"requires": ["18.01", "14.05", "14.07", "15.01", "15.06"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Implement src/queuetie/provider_plugins/claude.py as a first-party provider exporting the supported plugin object.

**Acceptance criteria.** Use provider_id claude, API/implementation/description versions, syntax help, examples and declared configuration. Parse/validate once and return strict deterministic JSON plus structured warnings; preserve the raw spec and distinguish invalid input from plugin/config failure. Ship any capability tables as bounded revisioned package data. Work offline with the standard-library core and without a Claude CLI, SDK or API key.

**Verification.** Run provider unit/corpus and public conformance tests, then resolve the provider through bundled discovery and a real worker. Verify no account, network, environment-model defaults or local client configuration are consulted.

**Boundaries.** Do not silently expand account-dependent aliases, clamp effort, substitute another model or equate all thinking/budget modes. Preserve symbolic requests and report the limited offline validation scope explicitly.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-18-03"></a>

- [x] **18.03 — Qualify Claude plugin errors examples and installed use**

<!-- task: {"requires": ["18.02", "16.03", "15.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Finish supported syntax documentation and execution evidence for the bundled claude plugin.

**Acceptance criteria.** Run documented valid/invalid examples through standalone describe and task authoring/inspection from source, fresh wrapper and an isolated installed wheel. Validate deterministic descriptions, warnings, strict rejection, raw preservation and provenance. Ensure the plugin remains discoverable from arbitrary CWD/project roots and no optional vendor software is needed.

**Verification.** Exercise the complete provider corpus, selected/bundled/external-binding behavior, malformed config, unknown-model policy, absent credentials/network, package-data presence, description schema and all returned JSON values. Retain exact commands and results.

**Boundaries.** Do not label local syntax/capability checks as live account or service verification.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g18-1"></a>

- [x] **G18.1 — Accept first-party Claude provider**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept a functional claude plugin shipped in the unconditional source/package directory, not a stub, example-only file or deferred external dependency.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 19 — Tasks

<a id="todo-19-01"></a>

- [x] **19.01 — Specify Grok grammar capability scope and fixtures**

<!-- task: {"requires": ["13.01", "14.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Specify Grok model requests and locally check documented model-specific reasoning/parameter combinations.

**Acceptance criteria.** Review official xAI model and reasoning documentation. Record API-surface distinctions and allowed/unsupported controls by pinned capability knowledge; never assume another provider's effort scale or generic OpenAI-compatible fields have identical semantics. Define an unambiguous plugin-owned grammar for bare model names and structured options, version the JSON description schema, reject unknown/duplicate options and record omission-versus-explicit-default behavior. Prepare positive and negative fixture expectations, including aliases and unknown-model policy. Starting reference: https://docs.x.ai/developers/model-capabilities/text/reasoning.

**Verification.** Review fixture cases against primary sources; include malformed grammar, wrong types, unsupported known options/combinations, duplicates, whitespace/Unicode, aliases and future-looking model identifiers. Record uncertainty instead of making fixtures assert unverified service facts.

**Boundaries.** Do not accept unsupported known combinations by silently dropping fields or changing requested effort. Unknown well-formed models are handled through the documented policy without claiming current availability.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-19-02"></a>

- [x] **19.02 — Implement bundled Grok validation and description**

<!-- task: {"requires": ["19.01", "14.05", "14.07", "15.01", "15.06"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Implement src/queuetie/provider_plugins/grok.py as a first-party provider exporting the supported plugin object.

**Acceptance criteria.** Use provider_id grok, API/implementation/description versions, syntax help, examples and declared configuration. Parse/validate once and return strict deterministic JSON plus structured warnings; preserve the raw spec and distinguish invalid input from plugin/config failure. Ship any capability tables as bounded revisioned package data. Work offline with the standard-library core and without a Grok CLI, SDK or API key.

**Verification.** Run provider unit/corpus and public conformance tests, then resolve the provider through bundled discovery and a real worker. Verify no account, network, environment-model defaults or local client configuration are consulted.

**Boundaries.** Do not accept unsupported known combinations by silently dropping fields or changing requested effort. Unknown well-formed models are handled through the documented policy without claiming current availability.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-19-03"></a>

- [x] **19.03 — Qualify Grok plugin errors examples and installed use**

<!-- task: {"requires": ["19.02", "16.03", "15.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Finish supported syntax documentation and execution evidence for the bundled grok plugin.

**Acceptance criteria.** Run documented valid/invalid examples through standalone describe and task authoring/inspection from source, fresh wrapper and an isolated installed wheel. Validate deterministic descriptions, warnings, strict rejection, raw preservation and provenance. Ensure the plugin remains discoverable from arbitrary CWD/project roots and no optional vendor software is needed.

**Verification.** Exercise the complete provider corpus, selected/bundled/external-binding behavior, malformed config, unknown-model policy, absent credentials/network, package-data presence, description schema and all returned JSON values. Retain exact commands and results.

**Boundaries.** Do not label local syntax/capability checks as live account or service verification.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g19-1"></a>

- [x] **G19.1 — Accept first-party Grok provider**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept a functional grok plugin shipped in the unconditional source/package directory, not a stub, example-only file or deferred external dependency.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 20 — Tasks

<a id="todo-20-01"></a>

- [x] **20.01 — Specify Kimi grammar capability scope and fixtures**

<!-- task: {"requires": ["13.01", "14.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Specify Kimi model requests with model-dependent thinking/reasoning controls and explicit symbolic model handling.

**Acceptance criteria.** Review official Kimi/Moonshot model parameter, thinking and reasoning documentation; distinguish controls accepted on different model families/API surfaces and pin knowledge revisions. No single shared thinking switch or effort enum is presumed to apply to every model. Define an unambiguous plugin-owned grammar for bare model names and structured options, version the JSON description schema, reject unknown/duplicate options and record omission-versus-explicit-default behavior. Prepare positive and negative fixture expectations, including aliases and unknown-model policy. Starting reference: https://platform.kimi.ai/docs/guide/use-thinking-models.

**Verification.** Review fixture cases against primary sources; include malformed grammar, wrong types, unsupported known options/combinations, duplicates, whitespace/Unicode, aliases and future-looking model identifiers. Record uncertainty instead of making fixtures assert unverified service facts.

**Boundaries.** Do not derive current models from a live catalogue during validation, read credentials or silently rewrite incompatible controls. Any capability uncertainty must remain visible in offline diagnostics.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-20-02"></a>

- [x] **20.02 — Implement bundled Kimi validation and description**

<!-- task: {"requires": ["20.01", "14.05", "14.07", "15.01", "15.06"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Implement src/queuetie/provider_plugins/kimi.py as a first-party provider exporting the supported plugin object.

**Acceptance criteria.** Use provider_id kimi, API/implementation/description versions, syntax help, examples and declared configuration. Parse/validate once and return strict deterministic JSON plus structured warnings; preserve the raw spec and distinguish invalid input from plugin/config failure. Ship any capability tables as bounded revisioned package data. Work offline with the standard-library core and without a Kimi CLI, SDK or API key.

**Verification.** Run provider unit/corpus and public conformance tests, then resolve the provider through bundled discovery and a real worker. Verify no account, network, environment-model defaults or local client configuration are consulted.

**Boundaries.** Do not derive current models from a live catalogue during validation, read credentials or silently rewrite incompatible controls. Any capability uncertainty must remain visible in offline diagnostics.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-20-03"></a>

- [x] **20.03 — Qualify Kimi plugin errors examples and installed use**

<!-- task: {"requires": ["20.02", "16.03", "15.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Finish supported syntax documentation and execution evidence for the bundled kimi plugin.

**Acceptance criteria.** Run documented valid/invalid examples through standalone describe and task authoring/inspection from source, fresh wrapper and an isolated installed wheel. Validate deterministic descriptions, warnings, strict rejection, raw preservation and provenance. Ensure the plugin remains discoverable from arbitrary CWD/project roots and no optional vendor software is needed.

**Verification.** Exercise the complete provider corpus, selected/bundled/external-binding behavior, malformed config, unknown-model policy, absent credentials/network, package-data presence, description schema and all returned JSON values. Retain exact commands and results.

**Boundaries.** Do not label local syntax/capability checks as live account or service verification.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g20-1"></a>

- [x] **G20.1 — Accept first-party Kimi provider**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept a functional kimi plugin shipped in the unconditional source/package directory, not a stub, example-only file or deferred external dependency.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 21 — Tasks

<a id="todo-21-01"></a>

- [x] **21.01 — Specify DeepSeek grammar capability scope and fixtures**

<!-- task: {"requires": ["13.01", "14.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Specify DeepSeek model requests and documented reasoning/thinking parameter constraints without conflating output reasoning data with request configuration.

**Acceptance criteria.** Retrieve and verify current official DeepSeek API/model documentation at implementation time; planning retrieval was unsuccessful. Record sources, actual observation date, model/alias rules and cross-field restrictions before freezing supported behavior or concrete examples. Define an unambiguous plugin-owned grammar for bare model names and structured options, version the JSON description schema, reject unknown/duplicate options and record omission-versus-explicit-default behavior. Prepare positive and negative fixture expectations, including aliases and unknown-model policy. Starting reference: https://api-docs.deepseek.com/.

**Verification.** Review fixture cases against primary sources; include malformed grammar, wrong types, unsupported known options/combinations, duplicates, whitespace/Unicode, aliases and future-looking model identifiers. Record uncertainty instead of making fixtures assert unverified service facts.

**Boundaries.** Do not invent provider constraints from remembered versions, claim live model support, read credentials or accept unknown parameter typos silently. Keep semantic knowledge revisioned and diagnostics honest.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-21-02"></a>

- [x] **21.02 — Implement bundled DeepSeek validation and description**

<!-- task: {"requires": ["21.01", "14.05", "14.07", "15.01", "15.06"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Implement src/queuetie/provider_plugins/deepseek.py as a first-party provider exporting the supported plugin object.

**Acceptance criteria.** Use provider_id deepseek, API/implementation/description versions, syntax help, examples and declared configuration. Parse/validate once and return strict deterministic JSON plus structured warnings; preserve the raw spec and distinguish invalid input from plugin/config failure. Ship any capability tables as bounded revisioned package data. Work offline with the standard-library core and without a DeepSeek CLI, SDK or API key.

**Verification.** Run provider unit/corpus and public conformance tests, then resolve the provider through bundled discovery and a real worker. Verify no account, network, environment-model defaults or local client configuration are consulted.

**Boundaries.** Do not invent provider constraints from remembered versions, claim live model support, read credentials or accept unknown parameter typos silently. Keep semantic knowledge revisioned and diagnostics honest.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-21-03"></a>

- [x] **21.03 — Qualify DeepSeek plugin errors examples and installed use**

<!-- task: {"requires": ["21.02", "16.03", "15.07"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Finish supported syntax documentation and execution evidence for the bundled deepseek plugin.

**Acceptance criteria.** Run documented valid/invalid examples through standalone describe and task authoring/inspection from source, fresh wrapper and an isolated installed wheel. Validate deterministic descriptions, warnings, strict rejection, raw preservation and provenance. Ensure the plugin remains discoverable from arbitrary CWD/project roots and no optional vendor software is needed.

**Verification.** Exercise the complete provider corpus, selected/bundled/external-binding behavior, malformed config, unknown-model policy, absent credentials/network, package-data presence, description schema and all returned JSON values. Retain exact commands and results.

**Boundaries.** Do not label local syntax/capability checks as live account or service verification.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g21-1"></a>

- [x] **G21.1 — Accept first-party DeepSeek provider**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept a functional deepseek plugin shipped in the unconditional source/package directory, not a stub, example-only file or deferred external dependency.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 22 — Tasks

<a id="todo-22-01"></a>

- [x] **22.01 — Ship all five providers and resources in every distribution**

<!-- task: {"requires": ["15.08", "17.02", "18.02", "19.02", "20.02", "21.02"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Make the complete first-party set part of source ZIP, sdist, wheel and editable installations.

**Acceptance criteria.** Include codex.py, claude.py, grok.py, kimi.py and deepseek.py under src/queuetie/provider_plugins/ with required package markers and revisioned resources. Ensure build manifests and package discovery include them by default without absolute checkout paths. Inventory and compare provider IDs, content identities and resource access across distribution types.

**Verification.** Build from a clean source copy; install a wheel built from the sdist and inspect/resolve every provider from outside the source tree. Test relocated checkout, wrapper and configurable extra roots while bundled discovery persists.

**Boundaries.** No vendored SDKs, automatic downloads, placeholders or compatibility sidecars.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-22-02"></a>

- [x] **22.02 — Cross-check provider schemas corpora and interpretation boundaries**

<!-- task: {"requires": ["17.03", "18.03", "19.03", "20.03", "21.03", "14.08"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Verify that common plumbing does not erase provider-specific semantics.

**Acceptance criteria.** Maintain a shared acceptance corpus covering every first-party provider and at least two distinct third-party grammars. Check versioned descriptions, diagnostics, known/unknown model policies, aliases, omitted/default controls and invalid combinations. Document which facts are syntax-only, locally known or deliberately unverifiable offline.

**Verification.** Run all provider corpus/conformance suites with stable expected JSON and no service calls; verify updating one provider cannot change another or require a queuetie-core grammar change.

**Boundaries.** No universal effort mapping, model-quality ordering, pricing or live-model catalogue guarantee.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-22-03"></a>

- [x] **22.03 — Qualify lifecycle concurrency and failure behavior with all providers**

<!-- task: {"requires": ["G13.1", "G14.1", "G15.1", "G16.1"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Exercise native overrides together with real bundled plugins and controlled failures.

**Acceptance criteria.** Cover authoring policy, raw/resolved inspection, joint-unit summaries, selection outputs, generated views, completion/reopen, remove/restore and comparison. Simulate unavailable, disabled, untrusted and broken candidates without blocking ordinary tracking. Reject stale task/config/code/trust validation at publication.

**Verification.** Run one integrated CLI scenario over all providers with hostile fixture substitutions, coherent snapshot checks, batch failures and recovery; record unchanged scheduling and journal semantics.

**Boundaries.** Do not rewrite old completion evidence to imply any model actually ran.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-22-04"></a>

- [x] **22.04 — Verify no-network no-vendor-dependency installs and discovery**

<!-- task: {"requires": ["22.01", "22.03"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Qualify the installation-level product promise rather than only in-process unit tests.

**Acceptance criteria.** Repeat real source/wrapper/sdist-wheel and editable workflows with empty user provider configuration, unrelated CWD, alternate --root, spaces/Unicode and no model SDKs/CLIs/credentials. Enumerating providers remains import-free; resolving all five works offline. Include inherited smoke scenarios and complete manifest/content checks.

**Verification.** Use blocked network access or explicit failing network sentinels for first-party tests and PIP_NO_INDEX during isolated installs; record installed interpreter and packages. Verify optional plugin absence does not affect core.

**Boundaries.** Do not simulate real macOS or minimum-Python execution using a different host.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-22-05"></a>

- [x] **22.05 — Measure bounded lookup validation and reporting work**

<!-- task: {"requires": ["22.04", "14.06"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Protect ordinary tracker costs and explicit large-catalogue resolution budgets.

**Acceptance criteria.** Establish call-count/structural guards for no imports during basic commands, only requested loads, deduplicated repeated specs, bounded cache/output and linear report construction. Cover large unit/member sets and adversarial strings. Capture useful before/after measurements without brittle elapsed-time release thresholds.

**Verification.** Run bounded representative catalogues and hostile providers; verify memory/output limits, cancellation cleanup and no unrelated provider work. Retain measurements and regression assertions.

**Boundaries.** No fixed-duration soaking, exhaustive model combinations or performance claims beyond measured environments.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-22-06"></a>

- [x] **22.06 — Document native models provider authoring and executor consumption**

<!-- task: {"requires": ["22.05"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Publish complete user/developer/executor documentation and capability-to-test coverage.

**Acceptance criteria.** Update README, FORMAT, CLI-CONTRACT, CONFIG/discovery/trust guidance, product scope, lifecycle, plugin SDK/example guides and release notes. Document built-in directory invariance, all five grammars/schemas, offline guarantees, exact raw preservation, statuses/reasons, auto|required|skip, checks, provenance, limits and troubleshooting wrong environments. Replace blanket no-plugin scope only with this narrow validation exception.

**Verification.** Run maintained local-link and exact documented-command examples against source and installed CLI, and audit the feature-to-task/test crosswalk for omissions.

**Boundaries.** No 0.20.1 reader promise, speculative supported models, arbitrary workflow scripting or claims of delivered tasks without evidence.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g22-1"></a>

- [x] **G22.1 — Accept integrated native models and five bundled providers**

<!-- task: {"requires": ["G17.1", "G18.1", "G19.1", "G20.1", "G21.1"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept all public and packaging behavior for the five-provider product with complete coverage mapping.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## 23 — Tasks

<a id="todo-23-01"></a>

- [x] **23.01 — Freeze the model-provider release acceptance matrix**

<!-- task: {"requires": ["G22.1"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Make final release evidence traceable to the accepted requirements and provider capabilities.

**Acceptance criteria.** Map storage, lifecycle, unit policy, API/runtime, every discovery/trust source, CLI status/error behavior, all five providers, packaging, documentation and performance guards to executable checks. Pin tested provider knowledge/artifact/configuration identities and preserve known limitations. Verify all preceding group gates are satisfied.

**Verification.** Audit coverage for every requirement in MODEL-OVERRIDES-PLAN.md and every task acceptance section; reject placeholder, live-service-dependent or unavailable-platform evidence presented as passing.

**Boundaries.** A matrix is a test plan, not execution evidence or a reason to close 07.01/G07.1.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-23-02"></a>

- [x] **23.02 — Run all inherited and new runnable regressions and acceptance scenarios**

<!-- task: {"requires": ["23.01"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Execute complete discovery against the integrated implementation.

**Acceptance criteria.** Run the full inherited suite, all metadata/plugin/provider/concurrency regressions and shared CLI scenarios; preserve source/tests/fixtures and fix discovered regressions. Record commands, exits, individual results, complete discovery counts, durations and prerequisite-based skips without converting missing coverage into passes.

**Verification.** Use the maintained full-suite runner and conformance tools with actual installed-wheel and fresh-wrapper coverage. Re-run failures and retain both failure and successful final logs.

**Boundaries.** No deleting/skipping failing tests to force a gate or treating focused tests as the complete suite.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-23-03"></a>

- [x] **23.03 — Qualify actual available platform rows and preserve external gaps**

<!-- task: {"requires": ["23.02"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Verify the promised runtime and process behavior on the real environments available for release.

**Acceptance criteria.** Execute supported local Python/shell/OS rows that are actually available, including worker termination, file/trust paths and installed package behavior. Clearly identify unexecuted rows and leave existing platform acceptance pending until real evidence exists. New feature qualification must not falsely inherit historical platform results.

**Verification.** Run the maintained platform runner and inspect actual interpreter/OS/shell identities and complete outcomes. Cross-reference 07.01/G07.1 rather than editing away their requirements.

**Boundaries.** Do not block unrelated usable implementation prerequisites on unavailable host rows or claim Linux is macOS evidence.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-23-04"></a>

- [x] **23.04 — Build and verify the exact complete model-provider release bundle**

<!-- task: {"requires": ["23.03"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Produce versioned source and distribution artifacts containing every implementation and test.

**Acceptance criteria.** Update runtime/project versions consistently for the actual feature release, changelog and manifests. Build complete ZIP/sdist/wheel including first-party code/resources, docs, tests and retained evidence; exclude venv/cache/build cruft. Verify hashes/modes/membership and fresh extraction, rerun exact-artifact acceptance and use a non-root account where possible.

**Verification.** Run existing bundle/build/verify tools against the final candidate and record archive SHA-256, exact command exits and clean-extraction test results; retain external verification reports beside the archive they identify.

**Boundaries.** Do not mark this planning-only 0.20.1 bundle as the feature release or imply unexecuted prerequisites passed.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-23-05"></a>

- [x] **23.05 — Reconcile final evidence documentation and task closure**

<!-- task: {"requires": ["23.04"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Prepare truthful completion records and a consumer-ready release summary.

**Acceptance criteria.** Match the exact tested artifact and configuration/provider revisions to the acceptance crosswalk. Record actual implemented behavior, remaining limitations and unavailable checks. Close only items with verified criteria using queuetie done and implementation notes, regenerate views and verify journal/state/catalogue consistency.

**Verification.** Run check --generated, inspect every feature sequence and gate, and compare scope against delivered source/tests/docs/manifest and exact-artifact report. Confirm unrelated pending work and previous DONE evidence remain intact.

**Boundaries.** Never auto-complete unfinished work, use acceptance prose as fabricated evidence, or declare the entire project complete.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

<a id="todo-g23-1"></a>

- [x] **G23.1 — Accept the native model/provider feature release**

<!-- task: {"requires": ["G13.1", "G14.1", "G15.1", "G16.1", "G22.1"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Close the final feature gate only after the complete metadata/plugin system and all five bundled providers are implemented, tested, packaged and documented with actual evidence.

**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.

**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.

**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.

**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).

## Sequence planning-dispositions — Planning state and decision-history foundations

<!-- sequence: {"items": ["24.01", "24.02", "24.03", "24.04", "24.05", "24.06", "G24.1"]} -->

Shared native planning-disposition, transition/history, scheduling/gate and inspection foundations. Distinguish commitment from completion, deferral and retirement; public workflows are separately owned.

## Sequence sequence-moves — Atomic sequence moves and associated workflow actions

<!-- sequence: {"items": ["25.01", "25.02", "25.03", "25.04", "25.05", "25.06", "G25.1"]} -->

Atomic move, attach/detach and reorder of existing sequence members, with explicit gate/dependency/selection/planning effects, stable identity and complete proposal/recovery handling.

## Sequence unplanned-items — Unplanned intake and explicit delivery commitments

<!-- sequence: {"items": ["26.01", "26.02", "26.03", "26.04", "26.05", "G26.1"]} -->

No delivery commitment or gate membership; excluded from every implementation recommendation; persistently visible for review until explicitly planned or rejected. Entry and exit are explicit and reversible, not a timer or deferral.

## Sequence rejected-items — Rejection decisions and reversible reconsideration

<!-- sequence: {"items": ["27.01", "27.02", "27.03", "27.04", "27.05", "G27.1"]} -->

Retain features not intended for implementation with explicit reasons and decision history. Support rejection and reconsideration into unplanned review or planned delivery without false completion, deletion or hidden resurrection.

## 24 — Tasks

<a id="todo-24-01"></a>

- [x] **24.01 — Specify planning dispositions and reversible transition contracts**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Define planned, unplanned and rejected as planning dispositions separate from completion, deferral, optional policy, selection and retirement. Publish a state-transition matrix, storage/CLI contracts and executable contract fixtures before implementing projections.

**Acceptance criteria.** Unplanned has no delivery commitment or effective group/sequence gate membership, never enters implementation recommendations, and stays in an explicit review inventory until planned or rejected. Rejected is a retained decision not to implement, not successful completion or deletion; it can explicitly return to unplanned or planned. Existing items default to planned. Specify direct unplanned/rejected creation, all six changes between distinct dispositions, no-ops, reason/history requirements and completed-task reconciliation. Keep the existing plan command as an advisory forecast; choose nonconflicting authoring syntax. Define gate-object and joint-unit restrictions explicitly.

**Verification.** Include accepted and rejected transition fixtures covering ordinary tasks, gates, completed cycles, deferred/selected tasks, mixed units, incoming dependencies and closed sequences. Review default and ID-only reports for a tracker containing only unplanned/rejected items.

**Boundaries.** Do not represent either new disposition using defer, optional-group exclusion, remove/archive or a synthetic completed checkbox. Identity and organizational placement must not imply a delivery commitment.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-24-02"></a>

- [x] **24.02 — Store native planning dispositions without losing item identity or evidence**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Extend authoritative task metadata and supported archives/snapshots with one validated planning-disposition representation. Define one authority for the current value, independently of retained decision events.

**Acceptance criteria.** Preserve IDs, aliases, descriptions, model overrides, notes and completion-cycle evidence. Reject unknown values, wrong types and conflicting representations. Absent metadata means planned for existing tasks; serialize a documented canonical form. Parse and round-trip unplanned/rejected records without requiring provider plugins. Make archived and historical records report their actual captured disposition rather than projecting the present. Update semantic comparisons and revision identities; do not confuse disposition changes with prose or completion.

**Verification.** Exercise missing/explicit values, malformed and duplicate metadata, Unicode, CRLF and file modes; snapshot/retire/restore round trips; comparisons, detached results and old records with no disposition. Verify invalid edits publish nothing.

**Boundaries.** No second authoritative task list, regenerated completion history, compatibility-mode proliferation or implicit reassignment of IDs. Public transition commands are completed by their owning later sequences.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-24-03"></a>

- [x] **24.03 — Implement auditable reversible planning transitions and explicit reconciliation**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Build the shared proposal and publication path for disposition changes, with structured decision history and common previews used by later CLI workflows.

**Acceptance criteria.** Every transition preserves previous reasons and captures old/new state, affected identity and decision evidence separately from successful completion. Rejecting requires a nonblank reason; repeated identical requests are idempotent. Require explicit reconciliation of selection, active waits/deferrals, membership, joint units, incoming dependents and completed cycles. Clear or suspend eligibility-specific state only through named, previewed associated actions; retain its audit history. Re-entry does not silently restore old sequence positions, expired waits or selections. Completed work requires deliberate reopen/affected-gate handling, never rewritten past evidence.

**Verification.** Test all transition directions, same-state retries, changed reasons, fresh and stale revisions, concurrent independent edits, rejected partial batches and interruption at every existing publication boundary. Assert no false DONE completion and no half-applied membership/disposition changes.

**Boundaries.** Use the existing writer/recovery guarantees without claiming multi-file rollback. No silent cascade, arbitrary execution or creation of provider workers.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-24-04"></a>

- [x] **24.04 — Exclude non-planned work from implementation and effective gate membership**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Derive scheduling and effective delivery scope from planning disposition while keeping organizational identity and review records intact.

**Acceptance criteria.** Unplanned and rejected items are excluded from every implementation forecast, recommendation, next/select path, ID-only recommendation and deferred fallback, including optional overrides, changed priorities and wait expiry. Neither contributes required work to group or sequence gates. Existing planned deferral semantics stay intact. Never satisfy a planned prerequisite by rejecting or unplanning its target: require explicit reconciliation of affected planned dependents or fail. Guard partial joint units and direct gate transitions. Remove inactive sequence order edges only through an explicit complete proposal. Distinguish no planned work from all work implemented, and never auto-complete a gate because its scope was withdrawn.

**Verification.** Run differential tests proving all-planned trackers behave unchanged. Cover dependency diamonds, parents, joint units, implicit group gates, sequence closure, optional groups, dates and commit waits, current selection, forecast limits and trackers with only off-plan items. Assert no automatic promotion or accidental delivery claim.

**Boundaries.** Unplanned is not delayed implementation. Rejected is not a satisfied dependency. Do not erase explicit relationships or closure evidence to make a graph validate.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-24-05"></a>

- [x] **24.05 — Expose planning and decision state consistently in inspections and history**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Add disposition-aware task, sequence, overview, context, comparison and historical reports, plus review and decision inventories.

**Acceptance criteria.** Expose current disposition independently of completion and blocking status, with stable machine fields and explicit counts of planned, unplanned and rejected items. Keep unplanned work visible in normal overview/review flows until an explicit transition; retain rejected decisions in a discoverable separate inventory, not as outstanding implementation or unplanned review. Provide combinable filters and safely rendered reasons/history. Project only current eligible obligations into delivery views; retain organizational information and raw metadata everywhere appropriate. Preserve deterministic sorting, pagination, full counts, detached JSON and read-only behavior.

**Verification.** Test mixed inventories, no planned tasks, all rejected tasks, filters composed with labels/providers/parents, pagination, removed/historical items, Unicode/control characters and source/wrapper/installed views. Check that ID-only implementation output remains unpolluted.

**Boundaries.** Do not hide records by default so effectively that unplanned work disappears, merge rejected with removed, or persist derived recommendation or provider-validation state.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-24-06"></a>

- [x] **24.06 — Qualify planning-state foundations and preserve existing workflow behavior**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Qualify the common storage, transition, history, graph and reporting foundations before public feature-specific workflows rely on them.

**Acceptance criteria.** Maintain a checked contract/fixture map covering 24.01–24.05 and actual passing evidence. Qualify provider-free ordinary operations, captured snapshots, previews, stale input, publication failure/recovery and all-planned behavior. Verify withdrawn scope is not interpreted as completed delivery and historical evidence remains truthful. Run the complete regression suite and package-sensitive smoke checks; retain unavailable platform prerequisites as limitations, not passes.

**Verification.** Use one mixed planned/unplanned/rejected fixture plus adversarial dependencies and closed gates. Run real source and installed APIs/available CLI projections, corruption and process-barrier tests, and strict generated-view checks on fresh extraction.

**Boundaries.** This accepts foundations, not the yet-unimplemented public sequence-move, unplan/plan or reject/reconsider commands. Reuse valid focused coverage instead of duplicate broad audits.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-g24-1"></a>

- [x] **G24.1 — Accept planning state and decision-history foundations**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept the completed implementation members of planning-dispositions with their recorded contracts and regression ownership.

**Acceptance criteria.** Every member in this group meets its acceptance criteria. Record actual commands, results, relevant fixtures, failure paths and supported installation modes. Verify pending new functionality is not represented as completed work. Preserve existing task identities, prior completion/decision history, and the separation of planning disposition from execution, deferral and retirement.

**Verification.** Run the integrated checks for this sequence, all runnable regressions and queuetie check --generated. Check source/wrapper/installed evidence and final extracted artifacts; reuse valid focused evidence rather than inventing placeholder results or duplicate broad audits.

**Boundaries.** Complete only this gate after evidence passes. Do not close unrelated platform/release gates or later sequences, and do not mark rejected/unplanned example features implemented.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

## 25 — Tasks

<a id="todo-25-01"></a>

- [x] **25.01 — Specify atomic sequence transfers and their associated actions**

<!-- task: {"requires": ["G24.1"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Define a first-class transfer proposal for existing tasks between sequences, into a sequence, out of a sequence and within a sequence, rather than requiring separate detach/add writes.

**Acceptance criteria.** Specify explicit source/destination, insertion point, deterministic batch ordering, omitted versus empty inputs, no-ops, revision checks and stable error codes. Preserve task IDs and distinguish sequence membership from numeric group and organizational parent. Enumerate effective source/destination gate obligations and define permitted explicit scope-transfer/reopen/cancel actions; never silently renumber or infer new gate ownership. Include membership effects of unplanning/rejecting and require explicit planning before inactive items become delivery members. Keep previews and actual execution on one proposal path.

**Verification.** Supply contract examples for move/reorder/attach/detach, aliases, stale source membership, missing destinations, empty sequences, completed prefixes, gates, partial joint units and unplanned/rejected tasks. Check ordinary transfer cannot create two memberships or lose a task.

**Boundaries.** Moving a task is not remove/recreate, task completion or implicit planning. Administrative membership changes must not silently accept or reopen a delivery.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-25-02"></a>

- [x] **25.02 — Publish multi-sequence membership transfers as one validated generation**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Implement the transfer engine using exact captured identities and localized source edits across every affected sequence.

**Acceptance criteria.** Remove each named member from its validated source and insert it once at the explicit destination position in one proposed TASKS generation. Support ordered batches, attach/detach and reordering without creating an observable intermediate duplicate or unowned transfer. Resolve aliases to stable IDs, check expected membership/revisions, preserve unrelated bytes and sequence descriptions, and regenerate all derived views. Reapplying an identical move is a true no-op; stale assumptions fail rather than moving a different item.

**Verification.** Exercise empty/source-equals-target cases, first/middle/last insertion, duplicate IDs, mixed invalid batches, CRLF, Unicode, modes, unrelated concurrent edits and interruption before/after each publication stage. Verify exact retry and synchronization recovery against existing guarantees.

**Boundaries.** No loop that publishes successful members before a later member fails; no renumbering, deletion/recreation or hidden cleanup of unrelated sequence containers.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-25-03"></a>

- [x] **25.03 — Validate move effects on order dependencies units and delivery gates**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Validate the complete post-transfer graph and delivery obligations, not independently edited source/destination lists.

**Acceptance criteria.** Recompute adjacency/order edges while preserving explicit requires/after links. Reject cycles, optional-policy violations, duplicate memberships, invalid completed prefixes and partial joint-unit operations. Show the exact affected gates, current selection and downstream completed work. Require an explicit valid affected set for any supported reopen or delivery-scope adjustment; preserve historical closure records. A move must not leave a completed gate silently certifying newly assigned unfinished work or discard a source gate obligation without an explicit decision.

**Verification.** Test cross-sequence diamonds, opposing dependencies, completed source/destination gates, completed members moved across pending prefixes, selected tasks and changed gates during preview. Include sequence membership versus numeric-group identity and no-change all-planned cases.

**Boundaries.** Do not solve validation failures by silently dropping dependencies, expanding scope, resetting completion or choosing a different destination.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-25-04"></a>

- [x] **25.04 — Compose sequence transfers with explicit lifecycle and selection actions**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Integrate transfer proposals with the shared planning-transition engine and existing selection/reopen/recovery paths.

**Acceptance criteria.** Allow one explicit proposal to perform all required membership, planning-state, selection and permitted gate adjustments, with a complete human/JSON preview. Unplan/reject transitions detach active delivery membership without losing the record. Replanning or reconsidering must explicitly choose a fresh commitment and valid destination rather than silently reviving old positions. Reject incompatible combinations and incomplete affected sets. Preserve decision history and model overrides; all checks use the same captured generation and perform no provider work.

**Verification.** Exercise move plus clear-selection, explicit affected reopen, detach into unplanned/rejected, re-entry into delivery, invalid companion actions, races, retries and failure after each write. Verify unrelated task/decision/selection history is unchanged.

**Boundaries.** Associated actions are opt-in and enumerated. No automatic promotion from unplanned/rejected and no blanket cascade through dependents or gates.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-25-05"></a>

- [x] **25.05 — Expose safe move commands previews and structured change reports**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Add the contracted public CLI/API workflow for transfers and update completion/help and documentation.

**Acceptance criteria.** Support exact task/alias targeting, ordered batch inputs and explicit insertion options. Return old/new memberships, gate effects, associated actions and unchanged-state/no-op results through the existing JSON envelope. Preview remains read-only; publication validates the same proposal again. Human output escapes unsafe text and never hides affected commitments. Help/completion must not read provider code or mutate the tracker. Keep existing sequence authoring operations valid without suggesting their separate writes are an atomic transfer.

**Verification.** Run actual source, fresh-wrapper and installed-wheel commands for success and every typed failure, plus stdout/stderr purity, editor/revision interactions, static completion, explicit stdin/file input and no task-history loss.

**Boundaries.** Do not overload the existing advisory plan command or invent compatibility aliases without a deliberate public contract.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-25-06"></a>

- [x] **25.06 — Qualify sequence moves and associated-action recovery end to end**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Qualify one mixed-state transfer workflow across source and packaged installations, with fault and concurrency coverage.

**Acceptance criteria.** Demonstrate cross-sequence move, attach/detach, reorder, batch transfer and explicit accompanying lifecycle/gate actions. Verify preserved identities, notes, model requests, completion/decision history and generated views. Prove invalid proposals write nothing and interrupted successful publications are diagnosable/recoverable without a false delivery claim. Run the full suite, record commands/outcomes, and retain the legacy sequence checks without weakening assertions.

**Verification.** Use real CLI commands, process barriers and publication failure injection; include closed gates, mixed dependency/unit cases and review-state transitions. Check a freshly extracted bundle and strict tracker validation.

**Boundaries.** Do not claim platform support from grammar checks, or close the later unplanned/rejected public-workflow gates through this sequence.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-g25-1"></a>

- [x] **G25.1 — Accept atomic sequence moves and associated workflow actions**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept the completed implementation members of sequence-moves with their recorded contracts and regression ownership.

**Acceptance criteria.** Every member in this group meets its acceptance criteria. Record actual commands, results, relevant fixtures, failure paths and supported installation modes. Verify pending new functionality is not represented as completed work. Preserve existing task identities, prior completion/decision history, and the separation of planning disposition from execution, deferral and retirement.

**Verification.** Run the integrated checks for this sequence, all runnable regressions and queuetie check --generated. Check source/wrapper/installed evidence and final extracted artifacts; reuse valid focused evidence rather than inventing placeholder results or duplicate broad audits.

**Boundaries.** Complete only this gate after evidence passes. Do not close unrelated platform/release gates or later sequences, and do not mark rejected/unplanned example features implemented.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

## 26 — Tasks

<a id="todo-26-01"></a>

- [x] **26.01 — Create and capture unplanned work without delivery obligations**

<!-- task: {"requires": ["G25.1"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Expose explicit unplanned creation/import/editing backed by the common planning disposition model.

**Acceptance criteria.** A new unplanned item keeps a stable ID, description, aliases, labels, notes and optional raw model request but has no delivery commitment, implementation-sequence membership or effective group/sequence gate membership. It remains visible for review and never enters recommendations, including force/optional/fallback paths. Keep ordinary creation planned by default. Reject contradictory options such as unplanned creation plus delivery placement unless an explicit transition to planned is requested. Preserve structured errors and bounded file/stdin/editor input.

**Verification.** Exercise standalone capture, numeric groups that already have closed gates, parents, aliases, empty delivery queues, imports and missing provider plugins under source/wrapper/wheel. Verify capture never reopens a gate or fabricates completion.

**Boundaries.** Do not emulate capture by deferring indefinitely, placing items in an optional group, removing them or marking them done.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-26-02"></a>

- [x] **26.02 — Unplan and explicitly plan existing items with atomic obligation changes**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Expose reversible planned-to-unplanned and unplanned-to-planned actions using the common transition and sequence-transfer proposal paths.

**Acceptance criteria.** Unplanning removes effective delivery/gate membership and excludes every implementation path while preserving history and review visibility. Require explicit handling of selected work, memberships, dependent commitments and completed cycles. Planning is a deliberate fresh commitment: explicitly validate the intended sequence position and gate scope and reconcile rejected/unplanned prerequisites, closed gates and prior waits. Do not auto-restore old memberships, selections or expired deferrals. Support named batches, previews and safe idempotent retries.

**Verification.** Test both directions, repeated commands, whole-unit/partial-unit cases, incoming dependencies, closed gates, stale previews, interrupted publication and concurrent independent changes. Verify a deferred item stays planned until explicitly unplanned, and unplanned work stays unplanned when a timer expires.

**Boundaries.** The existing plan command continues to forecast, not mutate commitment. Never silently change another task to make the requested transition legal.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-26-03"></a>

- [x] **26.03 — Keep unplanned review visible without polluting delivery recommendations**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Provide a persistent review inventory, overview counts and generated presentation for unplanned work.

**Acceptance criteria.** Default overview clearly surfaces items awaiting review even when no planned work remains. Allow searching/filtering/pagination, notes and detailed raw task metadata without reintroducing implementation order or gate membership. Explicit planning moves the item out of review into delivery; rejection moves it into the decision register, not completed work. Explain no planned recommendation separately from no remaining records or all work completed. Keep review grouping separate from implementation sequences.

**Verification.** Exercise all-unplanned and mixed inventories, labels/providers/parents, large pages, quiet and ID-only output, generated TODO/roadmap sections, historical snapshots and read-only/no-provider guards.

**Boundaries.** No automatic planning due to review, priority changes, dependency references, saved views, group changes or deferral expiry.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-26-04"></a>

- [x] **26.04 — Preserve unplanned state across editing retirement import and recovery**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Carry unplanned disposition and decision provenance through every existing task lifecycle and interchange path.

**Acceptance criteria.** Description/model/label edits and note operations retain unplanned state. Retirement/removal and restoration preserve the stored disposition; restoration does not imply planning. Imports, clones, snapshots and comparisons retain exact current/historical meanings. Reopen and done keep their execution-cycle semantics: off-plan completion is refused, and old success evidence is not rewritten as a planning decision. Document dormant waits and selected-state handling, including repeat/recovery paths. Preserve literal IDs and aliases across all operations.

**Verification.** Test custom file paths, CRLF/modes, snapshots, retired aliases, complete/reopen reconciliation, publication interruption, concurrent edits and oldest supported missing-field records defaulting to planned.

**Boundaries.** Removal is not an unplanned state transition; a restored unplanned record must not silently enter delivery.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-26-05"></a>

- [x] **26.05 — Qualify unplanned capture review and commitment workflows**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Run one end-to-end unplanned intake/review/planning workflow, including withdrawal from delivery and subsequent reconsideration.

**Acceptance criteria.** Cover all user invariants with actual CLI results and explicit failure evidence: no delivery commitment or gate membership, no implementation recommendation, persistent review visibility, and reversible entry/exit. Differentially preserve all-planned scheduling and planned deferral behavior. Verify counts and empty-queue semantics, no hidden promotion, no false completed gate and provider-free task operations. Run all runnable tests and document actual platform coverage.

**Verification.** Exercise source, fresh/reused wrapper and an installed wheel from a verified source distribution; include atomic transfers, hostile dependency/closure cases, stale snapshots and interrupted publication. Run strict generated-view checks on fresh extraction.

**Boundaries.** Qualify implemented unplanned behavior only; rejection’s distinct reason/decision workflow has its own subsequent acceptance gate.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-g26-1"></a>

- [x] **G26.1 — Accept unplanned intake and explicit delivery commitments**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept the completed implementation members of unplanned-items with their recorded contracts and regression ownership.

**Acceptance criteria.** Every member in this group meets its acceptance criteria. Record actual commands, results, relevant fixtures, failure paths and supported installation modes. Verify pending new functionality is not represented as completed work. Preserve existing task identities, prior completion/decision history, and the separation of planning disposition from execution, deferral and retirement.

**Verification.** Run the integrated checks for this sequence, all runnable regressions and queuetie check --generated. Check source/wrapper/installed evidence and final extracted artifacts; reuse valid focused evidence rather than inventing placeholder results or duplicate broad audits.

**Boundaries.** Complete only this gate after evidence passes. Do not close unrelated platform/release gates or later sequences, and do not mark rejected/unplanned example features implemented.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

## 27 — Tasks

<a id="todo-27-01"></a>

- [x] **27.01 — Reject features with explicit reasons and no implementation commitment**

<!-- task: {"requires": ["G26.1"], "after": [], "priority": 100, "unit": null} -->

**Scope.** Provide a real rejected planning state and user-facing rejection action, not a spelling of remove, defer or successful completion.

**Acceptance criteria.** Reject planned or unplanned items through an explicit validated transition requiring a nonblank reason. Retain the complete identifiable feature record and an auditable decision event; exclude it from implementation recommendations and effective gate/delivery membership. Reconcile any active sequence, selected work, completed cycle or dependent commitment through explicitly named actions. Support explicit rejected creation with a reason. Reports must never call rejected features implemented or accepted delivery.

**Verification.** Test both source states, missing/blank/Unicode reasons, file/editor inputs, idempotent repeats, changed decision notes, closed gates, partial units, dependent planned work and unknown aliases. Verify no partial writes or false DONE record.

**Boundaries.** Reason edits and rejection history are decisions, not evidence that implementation ran. An item remains inspectable until separately retired.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-27-02"></a>

- [x] **27.02 — Reconsider rejected items into unplanned or explicitly planned work**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Expose reversible rejected-to-unplanned and rejected-to-planned transitions while preserving earlier decisions.

**Acceptance criteria.** Reconsidering into unplanned restores review visibility without any delivery/gate commitment or recommendation. Reconsidering into planned requires explicit fresh scope/placement and all dependency, gate, unit and selection checks. Retain every earlier rejection reason and record the reconsideration context instead of erasing history. Do not reuse stale sequence positions, active holds or prior completion receipts. Make repeated equivalent transitions safe and reject conflicting requests before publication.

**Verification.** Exercise rejected-to-unplanned-to-planned, rejected-to-planned directly, repeated rejection/reconsideration cycles, retired/restored items, changed targets, explicit accompanying moves and batch failures. Verify late configuration/source changes cannot publish stale decisions.

**Boundaries.** Restore, reopen, note edits and ordinary inspection do not implicitly reconsider a rejected feature. Reconsideration never grants provider trust or starts execution.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-27-03"></a>

- [x] **27.03 — Expose rejected decisions and reasons as a separate searchable register**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Add rejected inventories, counts, filters, contextual links and chronological decision inspection.

**Acceptance criteria.** Show the current rejection reason and full retained decision/reconsideration history, including snapshots after multiple cycles. Make rejected features discoverable without presenting them as unplanned review, pending implementation or completed delivery. Compose search and pagination with existing IDs, aliases, labels, parents, model providers and history modes. Generate safe human and detached JSON output with stable error/field contracts and correct empty-view summaries.

**Verification.** Test all-rejected projects, mixed dispositions, pagination/counts, changing current reasons, restored archived decisions, Unicode/control characters, ID-only output and read-only/provider-free guards.

**Boundaries.** No deletion of rationale on reconsideration, hidden merging of rejected and removed inventories, or automatic resurfacing into recommendations.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-27-04"></a>

- [x] **27.04 — Integrate rejected decisions with archives comparisons edits and recovery**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Carry rejected state and its evidence through existing editing, completion-cycle and archival boundaries.

**Acceptance criteria.** Ordinary metadata edits retain rejection. Removal/restore preserves rejection and historical reasons, does not plan the item and never reuses its identity. Comparisons and snapshots distinguish current disposition changes from completion or prose changes. Reopening a past implementation cycle cannot silently reverse a decision. Validate current-state/history agreement, detect damaged or mismatched decision receipts, and recover interrupted transitions with the existing durability model. Preserve all original completion and model metadata.

**Verification.** Exercise real custom-path projects, completed-then-rejected features with explicit reopen reconciliation, archives, cloned snapshots, conflicting concurrent actions, corruption, file-mode/CRLF preservation and every publication failure boundary.

**Boundaries.** Do not retrofit historical successful completion as rejection, forge new success evidence, or claim a multi-file transaction beyond current publication guarantees.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-27-05"></a>

- [x] **27.05 — Qualify the complete move unplanned and rejected lifecycle**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Qualify all three requested workflows together and publish the user-facing lifecycle guide.

**Acceptance criteria.** Run a single scenario spanning planned moves, withdrawal to unplanned review, explicit rejection, reconsideration to review, fresh planning/placement, completion and historical inspection. Verify both directions between unplanned/planned and rejected states; no delivery/gate membership off plan; no recommendation or automatic resurrection; visible review versus retained rejected decisions; and no identity/evidence loss. Include public CLI help/JSON, source/wrapper/wheel packaging and full-suite regression evidence. Map each requirement to actual passing tests.

**Verification.** Use real process barriers and fault injection for multi-sequence/state changes, invalid dependent commitments, closed gates and mixed units. Verify exact artifact extraction, generated views and unchanged unrelated history. Include all-planned differential behavior and no-planned-work summaries.

**Boundaries.** Passing this feature gate does not close unrelated platform/release tasks or claim unsupported modes. Keep unavailable prerequisites explicit and preserve every existing regression assertion.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

<a id="todo-g27-1"></a>

- [x] **G27.1 — Accept rejection decisions and reversible reconsideration**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

**Scope.** Accept the completed implementation members of rejected-items with their recorded contracts and regression ownership.

**Acceptance criteria.** Every member in this group meets its acceptance criteria. Record actual commands, results, relevant fixtures, failure paths and supported installation modes. Verify pending new functionality is not represented as completed work. Preserve existing task identities, prior completion/decision history, and the separation of planning disposition from execution, deferral and retirement.

**Verification.** Run the integrated checks for this sequence, all runnable regressions and queuetie check --generated. Check source/wrapper/installed evidence and final extracted artifacts; reuse valid focused evidence rather than inventing placeholder results or duplicate broad audits.

**Boundaries.** Complete only this gate after evidence passes. Do not close unrelated platform/release gates or later sequences, and do not mark rejected/unplanned example features implemented.

**Design reference:** [sequence transfers and planning lifecycle](docs/PLANNING-LIFECYCLE-PLAN.md).

## Sequence python-api — Supported Python API and heterogeneous bulk changes

<!-- sequence: {"items": ["28.01", "28.02", "28.03", "28.04", "28.05", "G28.1"]} -->

Expose a supported Python facade over shared task and milestone operations, then compose bounded heterogeneous catalogue proposals. Reuse Group 31's delivery-reorganization decisions and publication/recovery machinery. Milestone implementation does not wait for this whole API sequence. See [the accepted product plan](docs/PRODUCT-EVOLUTION-PLAN.md#python-api-and-bulk-updates).

## Sequence label-workflows — Incremental labels and cross-cutting inventory views

<!-- sequence: {"items": ["29.01", "29.02", "29.03", "G29.1"]} -->

Extend the existing label set with incremental edits, explicit all/any filtering, discovery, summaries and generated current-state reading views. Labels remain independent of primary delivery ownership, gate scope and scheduling; these conveniences follow the delivery foundation. See [the accepted product plan](docs/PRODUCT-EVOLUTION-PLAN.md#labels-and-grouping).

## Sequence sequence-size-policy — Optional project sequence size guidance and enforcement

<!-- sequence: {"items": ["30.01", "30.02", "30.03", "G30.1"]} -->

Add independent, disabled-by-default project guidance and optional admission enforcement for genuinely ordered sequences. This later convenience does not substitute for milestone delivery membership or gate scope. Oversized historical catalogues remain readable and can be completed, corrected and reduced. See [the accepted product plan](docs/PRODUCT-EVOLUTION-PLAN.md#sequence-size-policy).

## Sequence release-scopes — Milestone delivery scoped gates and release acceptance

<!-- sequence: {"items": ["31.01", "31.02", "31.03", "31.06", "31.04", "31.07", "31.05", "G31.1"]} -->

Separate unordered delivery ownership and explicit acceptance from numeric IDs and actual sequence ordering. Deliver milestone membership with scoped gates and basic coverage checks, retain acceptance scope/evidence, then add native bulk reorganization, release reports and typed entity prerequisites using the same graph. Preserve task identities and historical claims; the stable sequence name remains release-scopes. See [milestones and scoped gates](docs/MILESTONES-PLAN.md).

## 28 — Tasks

<a id="todo-28-01"></a>

- [x] **28.01 — Define the supported Python API and bulk proposal contract**

<!-- task: {"requires": ["31.01"], "after": [], "priority": 120, "unit": null, "labels": ["python-api"], "aliases": ["python-api-contract"]} -->

**Outcome:** Give external scripts a supported application boundary consistent with milestone and scoped-gate semantics.

**Implementation scope:**

1. Inventory delivered query/mutation entrypoints and define explicit roots, detached typed results, structured errors and compatibility without exposing storage internals.
2. Specify capture/proposal/preview/apply for planned task creation, different per-item edits, ordinary sequence changes and the typed delivery-reorganization operation owned by 31.06, with the explicit entity-reference boundaries specified in 31.01.
3. Bind revisions and provisional references, final-graph validation, bounded work, exact retry/recovery and model-validation policy. Separate arbitrary lifecycle operations from the explicit reconciliation actions admitted by the delivery proposal.

**Acceptance criteria:** Executable contract cases distinguish supported catalogue operations, explicit delivery-reconciliation consent, unsupported combinations and a retry versus a fresh request.

**Verification and completion evidence:** Review representative mixed proposals, conflicting generations and client-visible failures against existing authoring, move, planning and milestone contracts.

**Dependencies and boundaries:** 31.01 supplies the delivery model. Milestone implementation proceeds through shared operations independently of this general facade; no workflow interpreter or duplicated reorganization planner.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-28-02"></a>

- [x] **28.02 — Expose supported query and single-operation Python interfaces**

<!-- task: {"requires": ["31.03"], "after": [], "priority": 120, "unit": null, "labels": ["python-api"]} -->

**Outcome:** Let scripts inspect and mutate projects through the same supported rules as the native CLI, including delivered milestone operations.

**Implementation scope:**

1. Expose explicit-root coherent snapshots and single-operation APIs with detached typed results, structured errors and named compatibility commitments.
2. Adapt delivered milestone membership, gate readiness and acceptance operations alongside existing task operations; reuse validators, locking, publication and recovery.
3. Define refresh/no-op/stale-snapshot behavior and preserve provider-free ordinary tracking, with explicit model-validation policy and no optional UI dependencies.

**Acceptance criteria:** Python and CLI workflows yield equivalent definitions, readiness, ownership and retained acceptance evidence without scraping human output.

**Verification and completion evidence:** Run paired CLI/Python examples, detached-result and concurrent-edit checks, plus source and installed-package imports/use with recorded origins.

**Dependencies and boundaries:** 31.03 supplies usable delivery acceptance operations. Missing reconsideration remains Group 27 work; the facade does not redefine scheduling, storage or consent.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-28-03"></a>

- [x] **28.03 — Validate heterogeneous bulk catalogue and delivery proposals**

<!-- task: {"requires": ["31.07"], "after": [], "priority": 120, "unit": null, "labels": ["python-api"]} -->

**Outcome:** Prepare one inspectable final catalogue from different per-item values and supported delivery changes.

**Implementation scope:**

1. Support bounded planned task creation, field edits and ordinary sequence changes against a captured snapshot, with explicit alias resolution and proposed new-item references.
2. Reuse 31.06's typed milestone/gate proposal, 31.07's entity references and exact reconciliation decisions; validate the combined graph, ownership, joint units, gates, sequence prefixes and current acceptance claims once.
3. Return per-item differences, dependency and obligation destinations, active-work/release effects and revision tokens without persistent ID reservation or per-item full-catalogue reloads.

**Acceptance criteria:** Combined edits may be valid despite invalid intermediate states; one invalid operation or missing consent prevents all publication. Preview remains read-only.

**Verification and completion evidence:** Exercise mixed creation/edit/membership proposals, alias rebinding, delivery reorganization, final-graph-only validity, protected completed claims and bounded work.

**Dependencies and boundaries:** Do not reimplement milestone migration. Completion and arbitrary lifecycle/planning transitions remain separate; only the bounded explicit reconciliation actions defined by 31.06 compose into delivery changes.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-28-04"></a>

- [x] **28.04 — Publish bulk proposals with revision checks retries and recovery**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["python-api"]} -->

**Outcome:** Apply an accepted heterogeneous proposal without partially accepting member changes or overwriting concurrent work.

**Implementation scope:**

1. Revalidate captured inputs under the existing writer protocol and publish one authoritative catalogue generation, reusing native state/receipts for coordinated delivery reconciliation.
2. Reuse 31.06's operation semantics and recovery identities rather than layering another migration protocol; define exact request retry and durable-catalogue/stale-view reports.
3. Run requested model validation outside writer locks and recheck authority before publication. Preserve unrelated edits and all prior completion/acceptance evidence.

**Acceptance criteria:** Stale or invalid proposals publish nothing; accepted proposals and retries have deterministic reports and documented recovery at each affected boundary.

**Verification and completion evidence:** Exercise competing CLI/Python writers, exact retry, injected failures and a mixed field/milestone script workflow while preserving unrelated source and journal content.

**Dependencies and boundaries:** Retain per-file atomicity limits. No caller callbacks under locks, loop of separately committed edits presented as bulk, or implicit lifecycle consent.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-28-05"></a>

- [x] **28.05 — Document and qualify supported Python and bulk workflows**

<!-- task: {"requires": ["31.07"], "after": [], "priority": 120, "unit": null, "labels": ["python-api"]} -->

**Outcome:** Provide maintained script examples and evidence for the supported API over task and delivery operations.

**Implementation scope:**

1. Document imports, roots, compatibility, capture/preview/apply, errors, retries and recovery using heterogeneous task edits and milestone reorganization and typed entity prerequisites.
2. Exercise delivery coverage, outside-filter blockers and explicit reconciliation through the public facade, matching the CLI and shared operations delivered by Group 31.
3. Verify source and installed-package workflows with concurrent writers and no optional provider/UI dependencies; map promises to focused regression ownership.

**Acceptance criteria:** Examples run against the delivered package and preserve identities, ownership, execution dependencies and acceptance history. General edits and explicit lifecycle decisions are distinguishable.

**Verification and completion evidence:** Run maintained examples and affected query, authoring, batch, move, planning, milestone and recovery checks; reuse applicable packaging evidence and state actual results.

**Dependencies and boundaries:** 31.07 supplies typed references and includes the earlier reports. This task qualifies the supported facade; Group 31's domain acceptance does not depend on completing this group.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-g28-1"></a>

- [x] **G28.1 — Accept supported Python API and heterogeneous bulk changes**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["python-api"]} -->

**Outcome:** Accept the supported Python facade and heterogeneous proposal contract over the delivered shared operations.

**Implementation scope:**

1. Review concrete outcomes and evidence for 28.01 through 28.05, including reuse of milestone reorganization.
2. Verify CLI/Python parity, explicit reconciliation consent, bounded final-graph validation and preserved publication/recovery semantics.
3. Record this gate's own acceptance after all required member work and applicable integration checks pass.

**Acceptance criteria:** Maintained package examples and applicable checks substantiate the documented API promises with no unacknowledged regression.

**Verification and completion evidence:** Reuse current member evidence and run missing integration checks; record actual outcomes and platform limitations.

**Dependencies and boundaries:** This gate neither gates the initial milestone foundation nor closes other release gates or unplanned interface work.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

## 29 — Tasks

<a id="todo-29-01"></a>

- [x] **29.01 — Add incremental label changes to CLI and Python authoring**

<!-- task: {"requires": ["28.04"], "after": [], "priority": 130, "unit": null, "labels": ["label-workflows"], "aliases": ["incremental-labels"]} -->

**Outcome:** Add or remove labels while preserving every unrelated classification on each explicitly named task.

**Implementation scope:**

1. Define additive/removal inputs alongside compatible complete-set replacement, preserving normalization and rejecting conflicting input.
2. Share single-item, explicit same-change-set and heterogeneous bulk semantics; compute deltas against the validated publication generation.
3. Expose exact before/after label changes while leaving milestone ownership, gate scope, task disposition, execution dependencies and acceptance evidence unchanged.

**Acceptance criteria:** Existing-label addition and absent-label removal are defined no-ops. Invalid intent fails as a whole, and unrelated concurrent labels survive or cause an explicit conflict.

**Verification and completion evidence:** Exercise normalization, empty sets, duplicate intent, explicit targets, stale previews, completed-task classification and source/installed CLI/Python parity.

**Dependencies and boundaries:** Use the existing labels field. Label conveniences are not a prerequisite for milestone delivery; no label-driven ownership, dependencies, planning promotion or gate reconciliation.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-29-02"></a>

- [x] **29.02 — Expose all-or-any label filters summaries and generated views**

<!-- task: {"requires": ["31.04"], "after": [], "priority": 130, "unit": null, "labels": ["label-workflows"]} -->

**Outcome:** Support explicit label-set matching and navigable current-state catalogue summaries.

**Implementation scope:**

1. Add explicit all-of and any-of matching while preserving current repeated --label OR behavior as the default; define empty-input, normalized duplicate and cross-filter semantics.
2. Provide deterministic used-label discovery, grouped counts and generated reading views with live/archive scope, lifecycle/disposition filters and totals before pagination.
3. Keep external blockers visible through milestone/release filters. Count each task once per label and distinguish implementation, gates and units; overlapping groups do not sum to distinct project work.

**Acceptance criteria:** CLI/Python and generated views agree on match mode, scope and totals without mutating data or hiding relevant outside-filter blockers.

**Verification and completion evidence:** Exercise all/any matching, overlapping labels, empty/unknown labels, archived and off-plan records, filter composition, safe rendering and read-only behavior.

**Dependencies and boundaries:** 31.04 supplies delivery reports. No historical charts, saved dashboard system, label registry, hierarchy or dependency/acceptance semantics.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-29-03"></a>

- [x] **29.03 — Document and qualify incremental label and grouped review workflows**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["label-workflows"]} -->

**Outcome:** Demonstrate useful label navigation independently of delivery ownership and execution order.

**Implementation scope:**

1. Document runnable incremental-edit, explicit all/any-filter, summary and generated-view examples, including compatible existing replacement and OR defaults.
2. Qualify source/installed CLI, Python and bulk behavior with milestone/release filtering, outside-filter blockers and concurrent publication.
3. Show classification of completed work preserving its completion cycle and leaving new milestone acceptance pending; explain current-state versus historical membership limits.

**Acceptance criteria:** Maintained examples match supported interfaces and preserve unrelated labels, ownership, planning, scheduling and acceptance history.

**Verification and completion evidence:** Run affected label, inventory, view, bulk and lifecycle checks and record actual example outcomes.

**Dependencies and boundaries:** Keep 90.04's completed scope/evidence intact. Historical visualization and optional interfaces remain unplanned.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-g29-1"></a>

- [x] **G29.1 — Accept incremental labels and cross-cutting inventory views**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["label-workflows"]} -->

**Outcome:** Accept incremental label authoring and explicit current-state navigation without delivery side effects.

**Implementation scope:**

1. Review concrete outcomes and evidence for 29.01, 29.02 and 29.03.
2. Verify compatible replacement/OR defaults, explicit all/any matching, summaries/generated views and outside-filter blocker explanations.
3. Record gate acceptance only after required members and applicable integration checks pass.

**Acceptance criteria:** CLI/Python and generated views agree while label edits preserve milestone ownership, dependencies, disposition and acceptance history.

**Verification and completion evidence:** Reuse current member evidence and run missing integration checks with actual results and limitations.

**Dependencies and boundaries:** This gate does not alter completed 90.04, expand unrelated acceptance gates, or commit unplanned interfaces and charts.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

## 30 — Tasks

<a id="todo-30-01"></a>

- [x] **30.01 — Define and configure optional project sequence size policy**

<!-- task: {"requires": ["06.03"], "after": [], "priority": 140, "unit": null, "labels": ["sequence-size-policy"], "aliases": ["sequence-size-policy"]} -->

**Outcome:** Let each project choose useful sequence-size guidance without a universal length limit.

**Implementation scope:**
1. Specify a disabled-by-default project threshold; warnings are the configured default and admission enforcement is explicit opt-in.
2. Define total-member and unfinished-member bases, defaulting to unfinished when enabled; count all member IDs including gates and report the chosen basis.
3. Keep existing oversized catalogues readable. Define lowered caps, no-growth edits, completion, corrections and interrupted recovery.

**Acceptance criteria:** Configuration and diagnostic contracts cover unset, warning and enforcement modes and precisely define counts and refused changes.

**Verification and completion evidence:** Exercise retained completed history, newly oversized scopes, lowered limits, gate members and malformed configuration; preserve default behavior.

**Dependencies and boundaries:** Use project configuration, not silently different personal limits. No inferred ordering from labels or policy expression engine.

Planning decision: [product evolution, 2026-10-17](docs/PRODUCT-EVOLUTION-PLAN.md). This definition records planned work, not delivered behavior.

<a id="todo-30-02"></a>

- [x] **30.02 — Apply sequence size policy through ordinary and bulk operations**

<!-- task: {"requires": ["28.04"], "after": [], "priority": 140, "unit": null, "labels": ["sequence-size-policy"]} -->

**Outcome:** Use one policy check for appends, sequence authoring, moves, explicit planning placement and bulk changes.

**Implementation scope:**
1. Evaluate final memberships with configuration bound to ordinary revision checks; expose warnings in human and structured reports.
2. In enforcement mode refuse authoring changes that increase a sequence above its threshold, while allowing no-growth or reducing edits to oversized sequences.
3. Keep reads, completion, explicit lifecycle correction and receipt recovery available under existing integrity/conflict rules; report resulting oversize conditions without falsifying history.

**Acceptance criteria:** Equivalent CLI/Python proposals receive the same diagnostics and admission decision; transfers and batches cannot bypass enforcement via intermediate states.

**Verification and completion evidence:** Exercise append/edit/move/disposition/bulk entrypoints, lowered limits, atomic rejection, stale configuration, completed prefixes and recovery.

**Dependencies and boundaries:** A size policy must not prevent truthful reopening or recovery solely because unfinished count increases. Existing receipt conflicts still require reconciliation.

Planning decision: [product evolution, 2026-10-17](docs/PRODUCT-EVOLUTION-PLAN.md). This definition records planned work, not delivered behavior.

<a id="todo-30-03"></a>

- [x] **30.03 — Document and qualify sequence size guidance and enforcement**

<!-- task: {"requires": [], "after": [], "priority": 140, "unit": null, "labels": ["sequence-size-policy"]} -->

**Outcome:** Make sequence-size policy understandable without redefining sequence ordering.

**Implementation scope:**
1. Document disabled defaults, both count bases, warning/enforcement modes and exceptions for existing or corrected work.
2. Demonstrate labels for independent grouping and releases for delivery scope; a sequence still asserts real order regardless of size.
3. Qualify source/installed CLI and Python workflows while preserving unrelated scheduling and recovery behavior.

**Acceptance criteria:** Users can predict lowering a threshold or growing a sequence and can still inspect and repair existing work under documented integrity rules.

**Verification and completion evidence:** Run focused configuration, sequence, move, planning, bulk and recovery checks with reproducible examples and actual results.

**Dependencies and boundaries:** No automatic splitting, reordered work, changed historical claims or dependency removal.

Planning decision: [product evolution, 2026-10-17](docs/PRODUCT-EVOLUTION-PLAN.md). This definition records planned work, not delivered behavior.

<a id="todo-g30-1"></a>

- [x] **G30.1 — Accept optional project sequence size guidance and enforcement**

<!-- task: {"requires": [], "after": [], "priority": 140, "unit": null, "labels": ["sequence-size-policy"]} -->

**Outcome:** Accept only the implemented and verified scope of this sequence.

**Implementation scope:**
1. Review concrete member outcomes and evidence for 30.01, 30.02, 30.03.
2. Check public examples, affected regression ownership and preservation of task definitions, scheduling and completion evidence.
3. Record actual acceptance commentary only after every required member is complete and limitations are stated.

**Acceptance criteria:** All sequence requirements are implemented with passing applicable checks and no unacknowledged regression; gate completion is explicit.

**Verification and completion evidence:** Reuse current member evidence and run missing integration checks. Configured jobs do not prove execution; never fabricate a full-suite/platform claim.

**Dependencies and boundaries:** This gate does not close other release gates or commit unplanned visualizations, browser portal or terminal UI.

Planning decision: [product evolution, 2026-10-17](docs/PRODUCT-EVOLUTION-PLAN.md). This definition records planned work, not delivered behavior.

## 31 — Tasks

<a id="todo-31-01"></a>

- [x] **31.01 — Define milestone membership scoped gates and release acceptance**

<!-- task: {"requires": ["25.05", "26.02"], "after": [], "priority": 110, "unit": null, "labels": ["milestones", "release-scopes"], "aliases": ["release-scope-contract", "milestone-scope-contract"], "model_override": {"provider": "codex", "spec": "{\"model\":\"gpt-6-astra\",\"model_reasoning_effort\":\"xhigh\"}"}} -->

**Outcome:** Define delivery membership independently of task IDs, execution order and classification.

**Implementation scope:**

1. Specify a milestone's stable identity, unordered explicit task membership and acceptance-gate relationship as one authoritative definition; derive member-to-gate prerequisites and keep external requirements explicit.
2. Keep a gate as one explicit acceptance identity with zero to N additional verification-task prerequisites; those tasks can use sequences or milestones. Define one primary delivery owner for each pending commitment in an explicitly adopted project scope, complete joint-unit membership, historical exemptions and ownership changes on reopening. Dependencies do not transfer ownership.
3. Specify typed entity prerequisite references with explicit task-completion or gate-acceptance boundaries, opt-in migration from numeric-group gates, explicit replacement of implicit final-group-gate edges, acceptance-time scope/evidence, and releases expressed through the same prerequisite and gate machinery.

**Acceptance criteria:** Contract examples preserve every legacy format supported today and distinguish classification, sequence order, primary ownership, external prerequisites, readiness and acceptance without renumbering or relocating tasks.

**Verification and completion evidence:** Review examples with independent tasks, complete joint units, cross-milestone prerequisites, historical completions, unplanned/rejected proposals and a later release requiring earlier acceptance.

**Dependencies and boundaries:** Build on delivered transfer/planning operations. This contract starts before the general Python API; no second scheduler, automatic version ordering, label-derived scope or retrospective acceptance.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-31-02"></a>

- [x] **31.02 — Author milestones scoped gates and basic ownership validation**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["milestones", "release-scopes"]} -->

**Outcome:** Deliver milestone membership and explicitly scoped gate edges together, with basic coverage checks from the first implementation.

**Implementation scope:**

1. Persist milestone members and their gate association once; provide native CLI and shared callable creation/editing with previews and coherent reads. Task IDs, locations, descriptions and history stay intact.
2. Derive only declared milestone member dependencies for opted-in gates; retain legacy numeric-group scope until deliberate conversion. Validate final graph cycles, actual sequence edges and external gate prerequisites.
3. Define adoption of prospective ownership coverage and report or refuse unowned commitments according to that explicit policy. Reject duplicate pending ownership and split joint units; preserve historical completed exemptions and off-plan capture.

**Acceptance criteria:** Member listing order adds no execution dependency. Complete joint units can belong to a milestone. Ownership and membership are inspectable and validated through ordinary authoring; every currently supported legacy catalogue/state format remains readable with its legacy interpretation and without byte changes on read. Adoption of new scope is explicit.

**Verification and completion evidence:** Exercise native round trips, mixed numeric groups, independent ready tasks, whole units, duplicates, missing owners, configured adoption scope, active-work conflicts and CLI/callable parity.

**Dependencies and boundaries:** Use existing validators and publication safeguards. The foundation must not wait for Group 28 or label conveniences; it creates no parallel editable gate-member list and cannot promote unplanned work.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-31-03"></a>

- [x] **31.03 — Retain milestone acceptance scope evidence and explicit corrections**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["milestones", "release-scopes"], "model_override": {"provider": "codex", "spec": "{\"model\":\"gpt-6-astra\",\"model_reasoning_effort\":\"xhigh\"}"}} -->

**Outcome:** Record explicit milestone acceptance against the exact scope and completion evidence actually reviewed.

**Implementation scope:**

1. Compute implementation readiness independently of acceptance and require the gate's own nonempty evidence, whether it has zero or multiple additional verification-task prerequisites. Keep that gate's identity separate from any sequence/milestone organizing its prerequisite work. Bind each acceptance to member identities, relevant completion cycles, prerequisites and scope revision using the native journal and recovery protocol.
2. Handle membership edits, withdrawal, retirement, changed joint units and reopened requirements with explicit impact and affected-claim reconciliation. Preserve all earlier accepted scopes and commentary.
3. Keep label changes and association of completed tasks free of implementation reopening or historical evidence rewriting. Completed members can make a new gate ready, but never historically accepted; new future work cannot silently enlarge earlier release obligations.

**Acceptance criteria:** Readiness never auto-accepts. Stale scope invalidates an acceptance request. Corrections retain previous claims, while current readiness and acceptance refer to the appropriate scope and evidence.

**Verification and completion evidence:** Exercise ready-but-unaccepted gates, completed historical members, changed scopes, shared prerequisites, reopening, exact retries, concurrent writers and interrupted publication through the existing native paths.

**Dependencies and boundaries:** Reuse the current journal, claim-impact traversal and receipts. Preserve unknown historical provenance rather than inventing snapshots. No artifact publication, model/test execution, separate acceptance status store or dependency on G28.1.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-31-04"></a>

- [x] **31.04 — Report milestone coverage blockers and release acceptance**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["milestones", "release-scopes"]} -->

**Outcome:** Explain delivery coverage and progress through CLI, callable and generated reading views using the existing dependency graph.

**Implementation scope:**

1. Report implementation remaining, runnable work, external blockers, implementation finished with acceptance pending, accepted scope, and separate unplanned/rejected inventory. Keep planning, implementation and acceptance dimensions distinct.
2. Explain blockers outside every filter, distinguish implementation/gate/unit counts, and audit commitments missing from the declared release acceptance closure without pulling unrelated future work into an earlier release.
3. Express releases as explicit acceptance gates requiring milestone gates and, when requested, earlier release gates. Add summaries and semantic scope comparison using existing dependencies, evidence and safe view rendering.

**Acceptance criteria:** Filtered reports remain truthful about external blockers and acceptance. Release numbering alone creates no order; references to shared work do not duplicate ownership, and historical accepted scope remains inspectable.

**Verification and completion evidence:** Exercise omitted required gates, external dependencies, multiple ready/blocked members, overlapping references, archived evidence, pagination, hostile text, detached results and read-only/generated-view consistency.

**Dependencies and boundaries:** Basic ownership validation already belongs to 31.02. Expose shared operations before the general API facade; no new scheduling engine, dynamic label-based membership, browser/TUI or historical progress charts.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-31-05"></a>

- [x] **31.05 — Qualify and document milestone migration and release workflows**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["milestones", "release-scopes"]} -->

**Outcome:** Demonstrate independent delivery, safe legacy-gate migration and explicit release acceptance with preserved history.

**Implementation scope:**

1. Run a representative reorganization of existing tasks across milestones, including a complete joint unit, external prerequisites, a legacy group/final gate and historical completed work.
2. Verify typed entity prerequisites in both directions, implementation readiness, acceptance pending, explicit evidence, scope transfer/withdrawal, release closure coverage, correction and exact recovery through native CLI and shared callable operations.
3. Document ownership adoption, preview decisions, source/installed workflows and regression ownership. Qualify every currently supported legacy file/state format using retained fixtures: preserve bytes on read, prior graph semantics and evidence; require explicit feature adoption. Supporting older binaries reading newly introduced formats is outside scope. Coordinate the supported Python facade with Group 28 without making its whole acceptance gate a prerequisite.

**Acceptance criteria:** Backward reading compatibility and the delivered workflow preserve identities, descriptions, real ordering and prior completion evidence while exposing every changed obligation and acceptance claim.

**Verification and completion evidence:** Run applicable milestone, graph, lifecycle, planning, transfer, view, legacy-format compatibility and recovery regressions plus source/installed examples; reuse valid member evidence and report actual platform limitations.

**Dependencies and boundaries:** No migration of this project's existing completed gates is implied by implementation acceptance. Labels and optional sequence-size policy are independent follow-ups; no UI, progress charts or broad platform claim is required.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-31-06"></a>

- [x] **31.06 — Reorganize milestones and gate obligations in one validated proposal**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["milestones", "release-scopes"], "aliases": ["milestone-reorganization"], "model_override": {"provider": "codex", "spec": "{\"model\":\"gpt-6-astra\",\"model_reasoning_effort\":\"xhigh\"}"}} -->

**Outcome:** Assign existing work to several milestones and revise gate relationships through one reviewable, recoverable final proposal.

**Implementation scope:**

1. Extend the existing preview, transfer, planning and claim-impact machinery for multiple milestone memberships, ownership transfers, scoped-gate conversion and explicit gate-prerequisite changes. Validate the complete final graph rather than intermediate edits.
2. Preview membership and dependency deltas, preserved or deliberately changed sequence ordering, active work/holds, release prerequisites and affected accepted claims. Every removed obligation must name its destination owner or an explicit withdrawal with rationale.
3. Compose only explicitly named reconciliation actions such as clearing affected selection, acknowledging gate-scope changes, reopening affected claims or withdrawing commitments through existing lifecycle/planning operations. Publish with native freshness checks, receipts, exact retries and recovery.

**Acceptance criteria:** A stale, invalid or incomplete decision publishes nothing. Valid combined reorganization preserves task identity, location, description and evidence; completed-task classification never fabricates milestone acceptance or reopens implementation.

**Verification and completion evidence:** Exercise multi-milestone transfers, whole joint units, implicit-to-explicit gate edges, obligation accounting, release closure, active work, completed claims, competing writers and every affected interruption boundary.

**Dependencies and boundaries:** The domain operation builds on delivered machinery without waiting for generic bulk API completion. Group 28 reuses it; no second migration engine, hidden lifecycle decisions, completion-in-a-batch or silent unplanning.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-31-07"></a>

- [x] **31.07 — Support typed task sequence milestone and release prerequisites**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["milestones", "release-scopes"], "aliases": ["entity-prerequisites"], "model_override": {"provider": "codex", "spec": "{\"model\":\"gpt-6-astra\",\"model_reasoning_effort\":\"xhigh\"}"}} -->

**Outcome:** Let callers name tasks, sequences, milestones and releases directly when expressing prerequisites, with explicit completion or acceptance boundaries.

**Implementation scope:**

1. Define unambiguous typed references and resolve them through the existing graph: tasks name task completion; milestone/release acceptance names the associated gate; sequence acceptance requires a declared closing gate. Reject ambiguous, missing or ungated acceptance targets rather than inventing a gate.
2. Support dependencies between declared entity acceptance boundaries, from tasks to those boundaries, and from entity acceptance to tasks. Support explicit sequence implementation-complete references by expanding exact members in the preview, binding the referenced scope and preserving the distinction from acceptance.
3. Expose native CLI/shared callable authoring, inspection and bulk-proposal composition with preserved edge provenance, whole-unit handling, cycle detection, captured-input freshness and explicit impact on accepted scopes.

**Acceptance criteria:** All combinations of task and declared sequence/milestone/release acceptance endpoints use the same dependency and evidence rules. Callers need not look up gate IDs. Renaming, membership changes and altered boundary bindings cannot silently change a previously accepted claim.

**Verification and completion evidence:** Exercise the endpoint combinations in both directions, gated/ungated sequences, completion versus acceptance, aliases/ambiguity, cross-entity cycles, completed claims, final-graph bulk edits, stale references, external blockers and CLI/callable parity.

**Dependencies and boundaries:** Entity-dependent references constrain its acceptance gate; they do not automatically block every implementation member from starting. Container-wide start barriers are outside this change and remain expressible through explicit task prerequisites. No second scheduler, implicit version order, wildcard membership or synthetic acceptance.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

<a id="todo-g31-1"></a>

- [x] **G31.1 — Accept milestone delivery scoped gates and release acceptance**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["milestones", "release-scopes"], "model_override": {"provider": "codex", "spec": "{\"model\":\"gpt-6-astra\",\"model_reasoning_effort\":\"xhigh\"}"}} -->

**Outcome:** Accept the verified milestone, scoped-gate, bulk-reorganization and release workflow.

**Implementation scope:**

1. Review concrete outcomes and evidence for 31.01, 31.02, 31.03, 31.06, 31.04, 31.07 and 31.05 in their declared sequence.
2. Verify backward reading compatibility, single-record gates with zero to N verification prerequisites, graph independence, one authoritative scope, prospective ownership coverage, explicit legacy migration, frozen acceptance evidence, typed entity prerequisites and release closure diagnostics.
3. Record this gate's own acceptance only after every required member and applicable integration check passes.

**Acceptance criteria:** Native CLI/shared callable workflows demonstrate safe delivery membership and history-preserving acceptance; no unacknowledged regression or invented historical acceptance remains.

**Verification and completion evidence:** Reuse current member evidence and run only missing integration checks. Record exact outcomes and limitations; configured jobs or passing local checks do not establish unexecuted platform acceptance.

**Dependencies and boundaries:** This pending gate includes the new 31.06 and 31.07 work. It does not close other release gates, require G28.1, or commit the unplanned interfaces and visualizations.

Planning decision: [product evolution](docs/PRODUCT-EVOLUTION-PLAN.md) and [milestones and scoped gates](docs/MILESTONES-PLAN.md), refined on 2026-10-17. This definition records planned work, not delivered behavior.

## 32 — Tasks

<a id="todo-32-01"></a>

- [ ] **32.01 — Visualize progress against explicit review baselines**

<!-- task: {"requires": [], "after": [], "priority": 200, "unit": null, "disposition": "rejected", "labels": ["future-review", "visualization"], "aliases": ["progress-visualizations"]} -->

**Retained intent:** Show completed and committed work over time and changes since an explicit review baseline, separately for sequences, releases and labels.

**Considerations for future review:**
1. Expose both completed work and scope changes: additions, withdrawals, reopening and repeated completion cycles.
2. Use snapshots or actual retained events for historical membership. Current labels cannot establish past scope; do not invent history before observation.
3. Distinguish task and gate counts and overlapping scopes. Revisit named/shared baselines versus personal last-review positions before commitment.

**Review status:** The owner explicitly deferred this idea on 2026-10-17. It remains unplanned, incomplete, outside delivery sequences and acceptance gates, with no active selection or deferral timer. Scope implementation and verification only after a fresh commitment. See [the decision record](docs/PRODUCT-EVOLUTION-PLAN.md#unplanned-human-interfaces-and-visualizations).

<a id="todo-32-02"></a>

- [ ] **32.02 — Provide a local browser frontend for queuetie**

<!-- task: {"requires": [], "after": [], "priority": 200, "unit": null, "disposition": "rejected", "labels": ["future-review", "human-interface"], "aliases": ["web-portal"]} -->

**Retained intent:** Offer humans a browser interface for inspecting and eventually editing the same file-backed tracker used by agents and the CLI.

**Considerations for future review:**
1. Consider one local project with read-only task, sequence, release, label and history views as the first useful slice.
2. Use the supported application API for later editing, previews and stale-view conflicts; do not write tracker files independently.
3. Keep browser dependencies optional. Remote hosting, accounts and synchronization need separate product decisions.

**Review status:** The owner explicitly deferred this idea on 2026-10-17. It remains unplanned, incomplete, outside delivery sequences and acceptance gates, with no active selection or deferral timer. Scope implementation and verification only after a fresh commitment. See [the decision record](docs/PRODUCT-EVOLUTION-PLAN.md#unplanned-human-interfaces-and-visualizations).

<a id="todo-32-03"></a>

- [ ] **32.03 — Provide an interactive terminal interface for queuetie**

<!-- task: {"requires": [], "after": [], "priority": 200, "unit": null, "disposition": "rejected", "labels": ["future-review", "human-interface"], "aliases": ["terminal-ui"]} -->

**Retained intent:** Make frequent terminal capture, filtering, inspection, selection, notes and reviewed edits convenient for humans.

**Considerations for future review:**
1. Build a client of the supported query/mutation API, preserving explicit evidence, previews and concurrent-edit behavior.
2. Choose a bounded initial navigation/authoring workflow on reconsideration; preserve CLI scripting and optional terminal dependencies.
3. Evaluate daily terminal need independently of the browser portal; neither interface is a prerequisite of the other.

**Review status:** The owner explicitly deferred this idea on 2026-10-17. It remains unplanned, incomplete, outside delivery sequences and acceptance gates, with no active selection or deferral timer. Scope implementation and verification only after a fresh commitment. See [the decision record](docs/PRODUCT-EVOLUTION-PLAN.md#unplanned-human-interfaces-and-visualizations).

## 33 — Tasks

<a id="todo-33-01"></a>

- [x] **33.01 — Expose native per-task test requirements to automation clients**

<!-- task: {"requires": [], "after": [], "priority": 140, "unit": null, "labels": ["automation", "testing-policy"], "aliases": ["task-test-guidance"]} -->

**Outcome:** Let automation clients read an explicit per-task testing decision from queuetie, including when tests are not needed.

**Implementation scope:**
1. Define a small native guidance contract with an inherited default and an explicit no-tests decision with rationale. Distinguish running tests from requiring new tests; leave ordinary task acceptance and non-test validation explicit.
2. Support native authoring and structured status/context inspection without relying on generated TODO lines, title matching or a new prose parser. Preserve guidance through edits and lifecycle operations using the existing validation/publication rules.
3. Document how a runner such as Codette consumes this guidance. Its current no-tests classifier reads legacy TODO identifiers rather than queuetie's dotted native IDs; coordinate the consumer change in the Codette project instead of claiming that metadata alone enables the branch.

**Acceptance criteria:** An unset decision preserves the runner's default testing behavior. An explicit no-tests decision and rationale are distinguishable through native CLI/JSON and callable interfaces. Guidance neither fabricates test evidence nor automatically completes a task, changes scheduling, or executes tests. Conflicting task acceptance remains visible.

**Verification and completion evidence:** Exercise native create/edit/inspect and lifecycle preservation, inherited and explicit guidance, dotted task/gate IDs, and a representative automation consumer. Record exact checks and any separately pending Codette integration.

**Dependencies and boundaries:** Owner follow-up on 2026-10-17 while adding codette.toml. Native metadata is intentionally left for later. The current Codette prompts follow docs/TESTING.md: focused checks, reuse of valid results, and a reasoned no-tests decision for changes without executable behavior. Broad qualification belongs to explicit integration/release checkpoints. This prompt-level policy does not claim that native guidance is implemented. No arbitrary command execution, workflow engine, inferred blanket exemption or requirement to add tests for every task.

## 34 — Tasks

<a id="todo-34-01"></a>

- [x] **34.01 — Validate Codex reasoning efforts against Codex capabilities**

<!-- task: {"requires": ["17.03"], "after": [], "priority": 90, "unit": null, "labels": ["bug", "model-validation", "provider-codex"], "aliases": ["codex-ultra-effort"]} -->

**Outcome:** Accept supported Codex reasoning settings, including gpt-6-astra with ultra, without mistaking the API model's effort list for the complete Codex client contract.

**Observed failure (2026-10-17):** The bundled codex-capabilities-2026-09-26.1 table derives Astra's effort values from the API model page and stops at max. Native model describe reports invalid_model_spec/codex.unsupported_effort for {"model":"gpt-6-astra","model_reasoning_effort":"ultra"}. Installed Codex 0.163.0 advertises ultra for both gpt-6-astra and gpt-6.1-sol in its model catalogue, and current official Codex documentation describes ultra. This is capability evidence, not a claim that a model invocation was executed.

**Implementation scope:**

1. Review current Codex-specific model/effort evidence and refresh the versioned capability table, dated source record, production resources and matching fixtures. Cover the exact gpt-6-astra and gpt-6.1-sol identities and distinguish Codex client settings from API reasoning.effort values.
2. Separate established Codex support, documented incompatibility and unverified capability. An API-only list must not be treated as exhaustive for Codex. Preserve malformed-input rejection, explicit unknown-model policy, exact requested specifications and honest capability scope; do not clamp ultra to max, change the requested model or claim universal client/account availability.
3. Update the provider contract and user guidance, including the client-level meaning of ultra where established. Keep ordinary validation deterministic and offline using reviewed bundled data; inspecting a local Codex catalogue during review must not create a runtime dependency on installed clients, user caches, credentials or network access.

**Acceptance criteria:** Strict model describe accepts the supported Astra/ultra request and retains the exact requested effort. Required-policy authoring, explicit-set edits, resolved inspection and strict model checks agree. Reviewed Sol 6.1 requests receive accurate capability descriptions. Existing supported xhigh/max requests and legacy raw specifications remain valid and unchanged; malformed and demonstrably unsupported combinations retain appropriate errors. Validation never claims model execution or account access.

**Verification and completion evidence:** Add focused regressions for the reproduced false rejection and the distinction between Codex and API capability evidence. Run applicable Codex grammar, provider, authoring, CLI/integration and installed-package checks, including exact-request preservation and offline behavior. Record the reviewed source dates and actual test results; live paid model calls are not required.

**Dependencies and boundaries:** Build on delivered Codex provider qualification (17.03). This is a new pending correctness follow-up; it does not reopen or rewrite completed Group 17 claims, change current task model overrides, introduce execution/orchestration, or alter another provider's effort mapping.

References: [Codex specification contract](docs/PROVIDER-CODEX-GRAMMAR.md), [bundled provider](docs/PROVIDER-CODEX.md), [official Codex reasoning guidance](https://learn.chatgpt.com/docs/agent-configuration/subagents#choosing-models-and-reasoning), [official Astra Ultra example](https://developers.openai.com/blog/maintaining-software-with-the-gpt-6-family), and [API model effort specification](https://developers.openai.com/api/docs/models/gpt-6-astra).

## 35 — Tasks

<a id="todo-35-01"></a>

- [x] **35.01 — Prevent recursive qualification in path-admission tests**

<!-- task: {"requires": [], "after": [], "priority": 70, "unit": null, "labels": ["bug", "qualification", "testing"], "aliases": ["recursive-qualification"]} -->

**Outcome:** Make qualification admission fail promptly and correctly for source-contained or aliased output paths, and prevent a failed negative test from recursively executing the qualification suite.

**Observed failure:** During the 2026-10-17 Codette run, tests/test_model_integration_gate.py patched ROOT with an unresolved macOS /var/... path while scripts/check_model_integration.py resolved the output to /private/var/.... Containment admission missed the same directory. The negative test launched 47 modules including itself; the retained baseline and modified inventories contained 1,043 and 1,050 tests, with six nested qualification launches before interruption. Both full-suite reports remained incomplete.

**Implementation scope:** Compare canonical source/output identities consistently, including source descendants and symlink aliases. Make admission tests fail immediately if startup, discovery or execution is reached unexpectedly; a guard assertion must not depend on the broken condition eventually terminating. Review similar qualification entrypoints for this same failure mode, and ensure intentional nesting cannot silently reenter the same qualification scope.

**Acceptance criteria:** Existing output, source root, source descendant and symlink-alias cases are refused before suite discovery or execution and preserve inputs. The regression exercises aliased paths on supported POSIX systems, including the actual macOS default temporary path. A deliberately bypassed admission check produces a bounded test failure with no real nested qualification. Valid outside-source qualification retains its existing scope and evidence semantics.

**Verification and completion evidence:** First reproduce with an execution sentinel, never by launching the known recursive full suite. Run focused admission/runner regressions and record actual platform and path spellings. Keep interruptions and incomplete reports distinguishable from success. Broad post-fix qualification belongs to the stable checkpoint described in the testing plan; it is not needed after every edit.

**Dependencies and boundaries:** Independent planned harness repair, priority 70. Do not reopen G22.1, rewrite previous completion evidence, weaken source preservation, remove the failing test or implement unrelated product changes. References: [testing findings and checkpoint plan](docs/TESTING-PLAN.md), [verification policy](docs/TESTING.md), [runner](scripts/check_model_integration.py), [admission tests](tests/test_model_integration_gate.py).

<a id="todo-35-02"></a>

- [x] **35.02 — Make temporary-path qualification portable on macOS**

<!-- task: {"requires": [], "after": [], "priority": 75, "unit": null, "labels": ["bug", "portability", "testing"], "aliases": ["portable-test-paths"]} -->

**Outcome:** Make supported macOS/POSIX test and qualification fixtures work predictably with default, canonical and explicitly chosen temporary directories while retaining intentional provider trust restrictions.

**Observed failure:** The 2026-10-17 run encountered configuration_unreadable_or_unsafe and provider failures under macOS /var/... temporary paths. A private canonical TMPDIR allowed 16 of 17 Codex integration cases to pass; the remaining failure was an outdated corpus count. The final full run omitted that environment workaround. The release-matrix sdist test also compared resolved and unresolved extraction paths. These failures predate the current Codex effort fix; passing a workaround does not qualify all default paths.

**Implementation scope:** Audit affected fixture roots, configuration/trust paths, copied sources, sdist extraction and qualification subprocess environments for inconsistent canonicalization. Normalize legitimate fixture paths at a shared boundary and propagate the selected environment through nested commands. Establish which refusals are intentional product trust policy versus fixture defects; preserve negative cases for disallowed symlinks, changed ancestors and escapes. If genuine product support needs changing, document the boundary explicitly rather than relaxing trust checks to make tests green.

**Acceptance criteria:** Focused affected scenarios pass under the real macOS default temporary root and an explicit canonical root, and retain portable Linux behavior. Path identity comparisons handle aliases consistently; supported paths with spaces remain covered. Deliberately unsafe locations still fail before provider execution, input trees stay unchanged, and reports identify the actual temporary-root/environment policy. The release-matrix extraction-path assertion is independently verified.

**Verification and completion evidence:** Use representative configuration, provider integration, installation/extraction and entrypoint cases to cover each distinct boundary, avoiding repeated whole-provider corpora unless the boundary requires them. Record actual local environment/results and unexecuted platform rows. Coordinate the stable full-regression checkpoint with 35.01 and 35.03 rather than rerunning it per fixture edit.

**Dependencies and boundaries:** Independent planned portability repair, priority 75. 35.01 separately owns recursive admission. Do not close 07.01/G07.1 from focused fixture evidence or silently suppress platform failures. References: [testing findings](docs/TESTING-PLAN.md), [platform obligations](docs/PLATFORMS.md), [verification policy](docs/TESTING.md).

<a id="todo-35-03"></a>

- [x] **35.03 — Separate routine test scopes from expensive qualification**

<!-- task: {"requires": ["35.01", "35.02", "35.04"], "after": [], "priority": 80, "unit": null, "labels": ["performance", "qualification", "testing"], "aliases": ["test-scopes-and-timing"]} -->

**Outcome:** Give contributors and automation a predictable routine regression path, explicit integration/release scopes, and enough timing/progress information to diagnose slow or stalled work.

**Observed cost:** The 2026-10-17 run mixed subsecond direct provider tests and ten-second CLI regressions with hundreds of fresh worker executions, repeated package installations, overlapping full suites and a qualification invalidated by concurrent edits. The current unfiltered scripts/test.py discovers all of these scopes together. It reports total elapsed time only after completion, which made the recursive qualification failure harder to diagnose.

**Implementation scope:** Define maintained routine, integration and release selections over existing tests, preserving unfiltered discovery as the complete scope and recording the actual selection in reports. Keep scope selection explicit and auditable; a filename wildcard alone is not a speed classification. Add monotonic module/case/setup timings and useful progress for expensive phases, with bounded hang detection and process cleanup where needed. Measure representative scopes, then consolidate repeated build/install/corpus setup or qualification report generation where isolation and behavioral assertions remain intact. Run expensive checks against stable snapshots and avoid overlapping duplicate work.

**Acceptance criteria:** Routine selection excludes exhaustive packaging/platform qualification and identifies its coverage limits. The union of maintained scopes accounts for every existing test with no silent skips or lost assertions. Complete release discovery still detects new tests and rejects partial evidence. Slow setup and interrupted work remain visible without waiting for a final success report; report consumers remain compatible or have an explicit tested migration. Improvements are supported by actual before/after timings on the same environment, not wall-clock thresholds in ordinary behavioral tests.

**Verification and completion evidence:** Validate selection/accounting and report behavior with small fixtures first. After harness/path fixes are available, execute one bounded full-regression checkpoint against stable inputs, retaining timings and actual failures. Reuse that result only for matching scope/inputs; final archive and platform verification remain separate obligations. Routine subsequent turns follow docs/TESTING.md.

**Dependencies and boundaries:** Planned test-infrastructure work, priority 80. Its final qualification depends on 35.01, 35.02 and 35.04 so that known harness, path and checker failures are repaired before the broad checkpoint. Those three repairs remain independent; no ordered sequence is introduced. Do not delete assertions, reduce necessary isolation coverage, fabricate speedups, hide failed tests or introduce task execution into Queuetie's runtime. Native task guidance belongs to 33.01. References: [testing findings](docs/TESTING-PLAN.md), [verification policy](docs/TESTING.md), [current runner](scripts/test.py), [qualification runner](scripts/run_qualification.py).

<a id="todo-35-04"></a>

- [x] **35.04 — Separate release-matrix freshness from checker regression tests**

<!-- task: {"requires": [], "after": [], "priority": 85, "unit": null, "labels": ["qualification", "release", "testing"], "aliases": ["release-matrix-test-isolation"]} -->

**Outcome:** Test release-matrix audit correctness independently of whether the checkout currently matches a frozen release artifact, while retaining strict freshness at actual release acceptance.

**Observed failure:** In the 2026-10-17 run, test_model_release_matrix.py produced the same six failures and three errors at unchanged HEAD and on the working tree. Several cases failed early on stale source_identity instead of reaching the checker behavior under test. The extraction-path failure is a separate portability issue owned by 35.02; identical failure names alone are not proof of identical causes.

**Implementation scope:** Give checker unit/regression cases controlled fresh fixtures so each mutation tests its intended invariant. Keep the current-candidate-versus-frozen-matrix audit as an explicit release check with a clear stale/missing-input diagnostic, rather than making ordinary documentation or task edits cause cascades of unrelated regression failures. Maintain ownership coverage for every required release obligation. Document when and how 23.04 refreshes the candidate matrix after final inputs settle.

**Acceptance criteria:** Checker regressions exercise valid inputs and intentional source, acceptance-text, indirect-helper, configuration and corpus drift even when the checkout's retained matrix is stale. The explicit release audit still rejects stale identities, missing obligations and focused reports presented as full acceptance. Refreshing an expected matrix never fabricates execution or changes historical reports. A deliberately stale baseline has a useful isolated release diagnostic.

**Verification and completion evidence:** Run the focused checker logic and command-contract cases with fresh and deliberately stale data; demonstrate the real release audit's expected refusal before a deliberate refresh. Coordinate complete regression evidence with 35.03. Do not rerun unrelated provider corpora solely to test matrix bookkeeping.

**Dependencies and boundaries:** Independent planned verification repair, priority 85. Preserve the historical matrix and completion claims, and retain 23.04/23.05/G23.1 release responsibilities. Do not silently auto-refresh evidence to bless current code or weaken release completeness. References: [testing findings](docs/TESTING-PLAN.md), [release matrix contract](docs/MODEL-RELEASE-MATRIX.md), [checker tests](tests/test_model_release_matrix.py), [release workflow](docs/RELEASING.md).

<a id="todo-35-05"></a>

- [x] **35.05 — Preserve full-suite cancellation through nested qualification helpers**

<!-- task: {"requires": ["35.03"], "after": [], "priority": 150, "unit": null, "labels": ["cancellation", "qualification", "testing"]} -->

**Outcome:** A requested full-suite cancellation stops after owned child cleanup and retains a truthful interrupted partial report even when nested qualification helpers catch KeyboardInterrupt.

**Observed failure:** During G07.1 exact-archive qualification on macOS 26.6.2 arm64 / CPython 3.11.17, an intentional SIGINT to the owned scripts/test.py process group was consumed by verify_kimi_provider.verify and release_support.run_process. Nested helpers returned status=interrupted, their launcher assertions became failures, and the outer suite continued into subsequent expensive cases instead of promptly publishing its partial report. Repeated parent interrupts were needed. The original unrelated case was a fresh-wrapper init timeout at 30 seconds; the resulting Kimi failures/setup error were induced by cancellation, not independent product defects. build/task-G07.1/interrupt-02*.json and verification/task-G07.1/development/attempt-02 retain the actual evidence. A small fresh-process diagnostic using run_suite(capture_interrupt=True), a case catching signal.raise_signal(SIGINT), and a following sentinel case reproduces a passed two-case report with no interrupted marker and the sentinel still executed; see nested-cancellation-reproducer.json.

**Implementation scope:**
1. Give the outer full-suite owner an interruption request that nested helper exception handling cannot erase, with correct restoration of prior signal handlers and isolation of nested runner contexts.
2. Stop discovering/executing further cases after the interrupted case/fixture cleanup, cancel/reap owned process groups, and publish the real partial case/error records with interrupted=true and exit 130. Preserve standalone qualification helpers' truthful interrupted reports and ordinary test failures.
3. Add focused real-signal subprocess regressions covering a nested helper that consumes KeyboardInterrupt, fixture/class cancellation, cleanup and handler restoration; keep expensive provider corpora out of these negative controls.

**Acceptance criteria:** One cancellation ends the full-suite owner promptly after cleanup without executing the sentinel next case, losing completed case records or reporting success. No child process is left running. A caught intentional KeyboardInterrupt in an ordinary synthetic test must not automatically imply an OS cancellation; define and test the distinction.

**Verification and completion evidence:** Reuse the tiny recorded reproducer, run the affected test-runner/entrypoint module and a bounded real child-process cleanup test. No full baseline, platform matrix or provider corpus is needed solely for this cancellation repair unless actual shared behavior changes justify it. Keep the original G07.1 interrupted archive reports unchanged.

**Dependencies and boundaries:** Test infrastructure maintenance after 35.03, priority 150. This does not block G07.1's uninterrupted functional/archive acceptance and is not a core-product feature or a new task execution/certification engine. Do not reopen historical product gates or turn interrupted qualification into passing evidence.

<a id="todo-35-06"></a>

- [x] **35.06 — Avoid trailing blank lines in native completion journals**

<!-- task: {"requires": [], "after": [], "priority": 180, "unit": null, "labels": ["bug", "journal", "whitespace"]} -->

**Outcome:** Native completion journals do not introduce trailing blank lines flagged by Git's whitespace check.

**Observed failure:** On macOS with the clean Queuetie checkout at 6b5d0edaada80f1ebb49f56fa9d9aca37d17cfab, completing queuetie-tui 01.03 through done --message-file produced `DONE.md:19: new blank line at EOF.` from `git diff --check` (exit 2). Native sync preserves the warning, while check --generated --strict-evidence succeeds. Reproduced in a fresh Git directory under /tmp using only the supported CLI: init --done-file DONE.md; add --title 'Reproduce completion journal whitespace'; git add -A; done ID --message 'Direct validation passed.'; git diff --check; sync; git diff --check. Both diff checks exit 2. This also occurs with a one-line message without a trailing newline, ruling out the original multiline message as the cause. The suspected boundary is generated journal separator/EOF normalization; no tracker files were hand-edited. Transcript: /tmp/queuetie-tui/verification/01.03-ix68trvm/whitespace-repro.log.

**Implementation scope:** Inspect the native journal writer and define EOF spacing for new records without changing preserved handwritten history or managed payload hashes. Apply any normalization through supported publication paths and keep retry/recovery behavior intact.

**Acceptance criteria:** The disposable reproduction and normal completion retries preserve strict evidence and generated-view validity while git diff --check reports no newly added trailing blank line. Existing completion messages and unrelated historical bytes remain intact.

**Verification and completion evidence:** Add a focused CLI/journal regression for first and subsequent completions, one-line and multiline messages, retries and sync; retain the failing/passing outputs. Avoid broad unrelated qualification.

**Dependencies and boundaries:** A cosmetic core-tool issue, not a blocker for queuetie-tui's configuration or feature planning. Do not hand-edit client trackers or weaken whitespace checks to conceal it.

## 36 — Tasks

<a id="todo-36-01"></a>

- [x] **36.01 — Close items with typed non-success resolutions**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "labels": ["future-review", "lifecycle"], "aliases": ["typed-resolutions"]} -->

**Outcome:** An item can be closed without claiming success, and the record says *why*: won't fix, infeasible, failed after an attempt, duplicate of another item, or superseded by another item. `done` stays success-only.

**Starting point:** Rejection (27.01–27.05) already records "won't fix" for work not yet done: explicit, reasoned, reversible, never completion. Retirement (`remove`) drops obsolete definitions. Neither records a *kind* of closure or links to the item that replaces it.

**Implementation scope:**
1. Add an optional typed resolution to rejection decisions, not a new task state. Kinds: `wont-fix`, `infeasible`, `failed-attempt`, `duplicate-of ID` and `superseded-by ID`. Disposition, completion, deferral and retirement stay separate axes.
2. Accept the kind in `disposition --to rejected`, rejected creation (`add --disposition rejected`) and the Python API, with previews, request-ID retries, `--expected-revision` and the existing recovery model. A different kind for an already rejected item is an explicit amendment, like `--amend-reason`.
3. `duplicate-of` and `superseded-by` name a live task, resolved through aliases. Refuse self-references, unknown or retired targets, and gates. Store the resolved ID in the decision and keep it through renames.
4. A failed attempt can cite evidence (note IDs or a message) without that evidence counting as completion. Trying again uses ordinary reconsideration.
5. Show the kind and link in `status ID`, `status ID --history`, the rejected register (with a `--resolution KIND` filter) and JSON. Report closures whose replacement was later rejected or retired.

**Acceptance criteria:**
- Existing rejections without a kind stay valid and render unchanged.
- Every kind round-trips through CLI, API, history and register.
- Links are validated at decision time.
- No resolution creates a DONE entry, gate membership or recommendation.
- Reconsideration keeps the earlier resolution in history.

**Verification and completion evidence:**
- Focused CLI/API tests for each kind, link validation and refusals.
- Amendment and retry idempotence.
- Interrupted-publication recovery at each boundary.
- Legacy rejections.
- The register filter.
- Updated docs (REJECTED-AUTHORING.md), CLI contract and changelog.

**Dependencies and boundaries:** Builds on rejection (27.x). No automatic closure of duplicates, no transitive merging of histories, and no change to what `done` means.

<a id="todo-36-02"></a>

- [x] **36.02 — Claim and lease tasks for multi-agent work**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "labels": ["future-review", "multi-agent"], "aliases": ["task-claims"]} -->

**Outcome:** Several agents can work one backlog safely. A task can be claimed by a named claimant under an expiring lease, so two agents never take the same task, a crashed agent's claim lapses, and the record shows who worked on what.

**Starting point:** One project-wide `current` selection (`select`) and deferral holds. These serialize a single agent but cannot coordinate several, and nothing records who is working on a task.

**Implementation scope:**
1. Add claims as a separate axis from disposition, completion, deferral and retirement. A claim never plans, completes or holds work. Use "claimant", not "owner": "owner" already means milestone delivery ownership (31.x).
2. Commands, with Python API equivalents:
   - `claim ID --claimant NAME [--lease DURATION]` takes a claim;
   - `renew` extends it;
   - `release` gives it up;
   - `takeover` replaces an expired claim, or a live one with an explicit `--force` and reason.
   A claimant name is a validated token. Its authenticity is not verified, and the docs must say so.
3. Leases expire against the injectable UTC clock. An expired claim is visibly reclaimable and is never silently deleted.
4. Claiming is atomic. It reuses the native writer lock, `--expected-revision` freshness and request-ID retries, so concurrent claimants cannot both win. Only planned, pending, selectable work can be claimed. Joint units are claimed as a whole. Gates follow the same rules as `select`.
5. `next`, `plan` and `status` show claims. `next --claimant NAME` skips work claimed by others and explains why. The default `next` behaviour stays unchanged for single-agent use. Define how `select`/`current` relates to claims.
6. Keep claim, renewal, release, expiry and takeover events in history through completion, reopening, removal and restore. Completing or rejecting a claimed task ends the claim, recorded explicitly.

**Acceptance criteria:**
- Two real concurrent claimants on one task produce exactly one winner and one typed refusal, with no writes from the loser.
- An expired lease becomes reclaimable at the right instant under a controlled clock.
- Projects that never use claims behave exactly as before, so an all-unclaimed differential matches today's `next`/`plan`.
- History survives every lifecycle operation.

**Verification and completion evidence:**
- Real competing processes with lock barriers.
- A SIGKILLed claimant whose lease then expires.
- Clock-controlled expiry before, at and after the deadline.
- Interrupted-publication recovery for each command.
- Joint units.
- Source, launcher and wheel runs of a connected multi-agent scenario.
- Docs, CLI contract and changelog.

**Dependencies and boundaries:** No authentication, remote coordination, scheduling engine or automatic assignment. Claims are cooperative coordination on one local project, not access control.

<a id="todo-g36-1"></a>

- [x] **G36.1 — Accept typed resolutions and multi-agent task claims**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "labels": ["lifecycle", "multi-agent"]} -->

**Outcome:** Accept only the implemented and verified scope of group 36: typed non-success resolutions (36.01) and task claims with leases (36.02).

**Implementation scope:**
1. Review the concrete outcomes and evidence for 36.01 and 36.02 against their acceptance criteria.
2. Check public examples, regression ownership, and preservation of existing task definitions, rejection history, scheduling and completion evidence.
3. Record actual acceptance commentary only after both members are complete, with limitations stated.

**Acceptance criteria:** Both members are implemented with passing applicable checks and no unacknowledged regression. Projects that use neither feature behave as before. Gate completion is explicit.

**Verification and completion evidence:** Reuse current member evidence and run missing integration checks, including the connected multi-agent scenario from source, launcher and wheel. Never fabricate a full-suite or platform claim.

**Dependencies and boundaries:** This gate does not close other gates or plan the deferred visualization, browser or terminal ideas (32.01–32.03).

## 37 — Tasks

<a id="todo-37-01"></a>

- [x] **37.01 — Declare container start barriers inherited by every member**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["delivery-scope"], "aliases": ["start-barriers"]} -->

**Outcome:** A sequence, milestone or release can declare that none of its members may *start* until a prerequisite is met, for example "release r2 work waits for release r1 acceptance". The barrier is stored once on the container and applies to every current and future member.

**Problem today:** A container used as a dependent means its acceptance gate (31.07), which is right and stays unchanged. Blocking member starts currently means copying a prerequisite onto every member. The copies drift: a member added later silently lacks the barrier. They also hide one decision behind many identical edges.

**Implementation scope:**
1. Add an explicit `start` boundary for containers: `sequence:NAME:start`, `milestone:NAME:start` and `release:NAME:start`. It is valid only as a dependent, through `prerequisites` and container `add`/`edit` fields, with `requires`/`after` semantics. The meanings of `implementation` and `acceptance` do not change.
2. Store barriers once on the container. Derive a prerequisite for every implementation member at resolution time, the way sequence order edges are derived from the item list rather than stored per task. Joint units inherit as a whole. Decide and document whether the container's own closing gate is a member for this purpose.
3. A task in several containers gets the union of their barriers. Adding a member to a container (add, edit, move, bulk, milestone reorganization) shows the barriers it inherits in the preview. Removing a member drops them. Previews and revisions capture the barriers so stale applies are refused.
4. Refuse barriers that require the container's own acceptance, implementation or members, and any other cycle, using the existing cycle detection after expansion.
5. Give derived edges provenance, for example `start barrier of milestone r2`, in `status --dependencies`, `next`, `plan`, delivery reports and the Python API. Filtered views still explain barriers outside the filter.

**Acceptance criteria:**
- A member added after the barrier was declared is blocked without any per-task edit.
- Moving or completing a sequence's first item does not lift a sequence barrier.
- Removing the barrier unblocks every member at once.
- Projects without barriers behave identically to today, verified by an all-planned differential.
- Typed prerequisites keep their 31.07 meaning.

**Verification and completion evidence:**
- Focused CLI/API tests for each container kind.
- Membership changes through every authoring path.
- Overlapping containers and joint units.
- Cycle and self-reference refusals.
- Stale-revision refusal.
- Interrupted-publication recovery.
- Reports with filtered views.
- Updated ENTITY-PREREQUISITES.md, MILESTONES.md, CLI contract and changelog.

**Dependencies and boundaries:** Builds on typed entity prerequisites (31.07) and milestone membership (31.02–31.06). There is no implicit barrier: dependent containers still mean their acceptance gate unless `start` is named. No second scheduler, and no barrier inferred from names, labels or version order.

<a id="todo-g37-1"></a>

- [x] **G37.1 — Accept container start barriers**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["delivery-scope"]} -->

**Outcome:** Accept only the implemented and verified scope of group 37: container start barriers (37.01).

**Implementation scope:**
1. Review the concrete outcome and evidence for 37.01 against its acceptance criteria.
2. Check public examples, regression ownership, and preservation of existing typed-prerequisite meanings, membership, scheduling and completion evidence.
3. Record actual acceptance commentary only after the member is complete, with limitations stated.

**Acceptance criteria:** 37.01 is implemented with passing applicable checks and no unacknowledged regression. Projects without barriers behave as before. Gate completion is explicit.

**Verification and completion evidence:** Reuse current member evidence and run missing integration checks. Never fabricate a full-suite or platform claim.

**Dependencies and boundaries:** This gate does not close other gates or plan the deferred ideas (32.01–32.03).

## 38 — Tasks

<a id="todo-38-01"></a>

- [x] **38.01 — Specify scope history, observation start and review baselines**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["scope-history"]} -->

**Outcome:** One contract for what scope history queuetie records, from when, and how review baselines are defined and compared.

**Implementation scope:**
1. Define the recorded scope events: task creation, disposition changes, completion and reopening (already retained), plus label, sequence, milestone and release membership changes (not retained today).
2. Define the observation start: history before recording began is reported as unknown, never reconstructed from current membership.
3. Decide named shared baselines versus personal last-review positions, how a baseline is identified, and what it captures.
4. Define report semantics: task versus gate counts, overlapping scopes, additions, withdrawals, reopening and repeated completion cycles.

**Acceptance criteria:** Contract examples cover each event kind, a project adopted mid-history, overlapping label/release scopes and a baseline compared across scope changes, without changing existing file meanings.

**Verification and completion evidence:** Review the examples against the current storage and API contracts.

**Dependencies and boundaries:** Carries forward the retained intent of 32.01. Clients such as queuetie-tui and queuetie-web render these reports; this sequence provides the recorded data and reports, not charts.

<a id="todo-38-02"></a>

- [x] **38.02 — Retain label, sequence, milestone and release membership history**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["scope-history"]} -->

**Outcome:** Every change to label, sequence, milestone and release membership is recorded as a durable, append-only event.

**Implementation scope:**
1. Record membership events through every authoring path: add, edit (including incremental labels), move, bulk proposals, milestone reorganization, removal and restore.
2. Record the observation start for existing projects at first adoption; never backfill earlier events.
3. Validate the event history against current membership in `check`, with the existing recovery model for interrupted publication.

**Acceptance criteria:** Replaying recorded events from the observation start reproduces current membership exactly; projects that never change membership see no behavior change.

**Verification and completion evidence:** Tests through each authoring path, interrupted publication at each boundary, legacy adoption and corruption detection.

**Dependencies and boundaries:** Builds on the planning-event and lifecycle storage. No retroactive history and no multi-file transaction claims.

<a id="todo-38-03"></a>

- [x] **38.03 — Record and manage explicit review baselines**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["scope-history"]} -->

**Outcome:** Users and clients can record a review baseline and later compare against it.

**Implementation scope:**
1. Add commands and API calls to record, list, inspect and retire baselines as specified in 38.01.
2. Bind each baseline to the recorded history position, not to wall-clock time alone.
3. Use the existing preview, request-ID retry and revision conventions.

**Acceptance criteria:** A baseline recorded before scope changes still compares correctly afterwards; retiring one never alters history.

**Verification and completion evidence:** Tests for each command, retries, stale revisions and recovery.

**Dependencies and boundaries:** Depends on 38.02.

<a id="todo-38-04"></a>

- [x] **38.04 — Report progress and scope changes since a baseline**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["scope-history"]} -->

**Outcome:** Users and clients can see completed and committed work over time, and what changed since a baseline, per sequence, milestone, release and label.

**Implementation scope:**
1. Add CLI reports and API queries that list additions, withdrawals, reopenings, repeated completion cycles and completions since a baseline or between two history positions.
2. Report time series of completed versus committed scope from the observation start, marking where history begins.
3. Keep task and gate counts separate and show overlapping scopes honestly; provide stable JSON for clients.

**Acceptance criteria:** Reports match a replay of recorded events exactly and never invent history before observation began.

**Verification and completion evidence:** Tests over fixture projects with recorded history, including overlapping scopes and reopened work.

**Dependencies and boundaries:** Depends on 38.02 and 38.03. Clients such as queuetie-tui and queuetie-web render these reports; this sequence provides the recorded data and reports, not charts.

<a id="todo-38-05"></a>

- [x] **38.05 — Document and qualify scope history and baseline reports**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["scope-history"]} -->

**Outcome:** Scope history, baselines and reports are documented and qualified end to end.

**Implementation scope:**
1. Document the feature, its limits and how clients consume the reports.
2. Run a connected scenario through source, launcher and installed wheel, including legacy adoption and interrupted publication.

**Acceptance criteria:** The connected scenario and all affected regressions pass; documentation states the observation-start limit plainly.

**Verification and completion evidence:** Focused modules plus the connected scenario in every installation mode.

**Dependencies and boundaries:** Completes the core part of 32.01.

<a id="todo-g38-1"></a>

- [x] **G38.1 — Accept scope history and review baseline reports**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["scope-history"]} -->

**Outcome:** Accept only the implemented and verified scope of 38.01-38.05.

**Implementation scope:**
1. Review each member outcome and its evidence against its acceptance criteria.
2. Check documentation, client-facing JSON stability and preservation of existing history.
3. Record actual acceptance commentary only after every member is complete, with limitations stated.

**Acceptance criteria:** Every member is implemented with passing applicable checks and no unacknowledged regression. Gate completion is explicit.

**Verification and completion evidence:** Reuse current member evidence and run missing integration checks. Never fabricate a full-suite or platform claim.

**Dependencies and boundaries:** Does not plan or implement the client visualizations, which belong to queuetie-tui and queuetie-web.

## Sequence scope-history — Scope history and review baselines

<!-- sequence: {"items": ["38.01", "38.02", "38.03", "38.04", "38.05", "G38.1"]} -->

## 39 — Tasks

<a id="todo-39-01"></a>

- [x] **39.01 — Bound label and delivery report output on large catalogues**

<!-- task: {"requires": [], "after": [], "priority": 50, "unit": null, "labels": ["bug", "delivery-reports", "labels", "performance"], "aliases": ["report-blowup"]} -->

**Outcome:** Label, milestone, release and delivery reports stay small enough for routine navigation and agent use on large catalogues. Ordinary queries return concise counts and paginated results; member details and dependency explanations are explicitly requested or separately paginated. Global counts stay accurate, and complete blocker explanations stay available on request.

**Observed failure:** Reported on 2026-10-20 by the Plymux architect. At queuetie `45d176c`, `status --labels --label-scope live --disposition planned --state pending --limit 5 --json` on Plymux's catalogue (1,287 live tasks, 106 labels, 77 matching labels, 675 matching tasks) produced 99,903,354 bytes of JSON while displaying 5 groups.

Reproduced on synthetic catalogues of 6 long sequences with the same query shape, so 5 groups are displayed each time:

| Tasks | JSON | `blockers` entries | Time |
| ---: | ---: | ---: | ---: |
| 150 | 3.5 MB | 1,800 | 0.7 s |
| 300 | 26 MB | 7,350 | 1.6 s |
| 600 | 202 MB | 29,700 | 5.5 s |

The displayed groups stay around 15 KB; essentially all bytes are in `blockers`.

**Cause:**
- `label_reports.label_status` passes every matching live task, not just the displayed groups' members, to `delivery_reports._blockers`.
- For each of those tasks, `_blockers` emits one row per unfinished transitive prerequisite, each with the full prerequisite path and a fresh `tracker.status()` call.
- In long sequences that gives roughly (matching tasks) × (closure size) rows, about n²/2 per chain, and about n³ bytes once paths are included.
- `--limit` bounds only the list of groups. Each displayed group's `items` is also unbounded, though that is minor here.
- Milestone and release reports share `_blockers`, computed over their whole scope before pagination, so a large scope inside a long chain grows the same way.

**Contract constraint:** this size is currently documented behavior. `docs/LABELS.md` says label reports "retain prerequisite paths for matching live tasks before group pagination". `docs/DELIVERY-REPORTS.md` promises "all unfinished prerequisite paths" computed before pagination, so a hidden member's external blocker stays visible. Any fix changes a published JSON contract and must follow the API version-1 compatibility rules (`docs/PYTHON-API-CONTRACT.md`).

**Follow-up request (2026-10-20):** before a wholesale cutover, the Plymux architect asked that ordinary queries return concise counts and paginated results, with member details and dependency explanations explicitly requested or separately paginated, for both human review and agents.

**Implementation scope:**
1. Offer three blocker detail levels through one `blocker_detail` option, named in every report:
   - `summary` (the default): blocker counts, plus the distinct blocking tasks outside the filter or scope, deduplicated, each listed once with the number of members it blocks and without paths. This keeps the guarantee that a hidden blocker stays visible.
   - `frontier` (opt-in): each member's nearest unfinished prerequisites with shortest paths.
   - `paths` (opt-in, CLI `--blocker-paths`): every unfinished transitive prerequisite of every member, the content reported before this change.
2. Keep row fields stable within each level, and document the default change as an explicit, versioned migration.
3. Bound member listings: label groups list at most 50 members by default (`member_limit`, `--member-limit N`, `--all-members`) with complete totals, and the delivery report's `members` page defaults to 50 rows like `--review` and `--rejected`.
4. Remove the repeated per-row `tracker.status()` cost and avoid recomputing shared path prefixes.
5. Apply the same representation to milestone, release and delivery reports and to the configured generated views that embed these reports.

**Acceptance criteria:**
- On a 1,300-task catalogue with long sequences, the Plymux query returns a response bounded by the page (well under 1 MB, and much smaller at the default `summary` level) in about a second.
- Ordinary label and delivery queries return counts and bounded pages; member details and dependency explanations appear only when requested.
- Distinct global counts and outside-filter or outside-scope blocker visibility are unchanged.
- Complete explanations are still reachable through the documented opt-in.
- Existing JSON consumers either keep working or get a documented, versioned migration.

**Verification and completion evidence:**
- A scaling regression that builds large synthetic catalogues (long chains, many overlapping labels, a large milestone) and asserts output size and time bounds, never shipping a 100 MB fixture.
- Existing label, delivery-report and generated-view tests updated only where the documented contract deliberately changes.
- The Plymux query rerun, if access is available, with the size and time recorded.

**Dependencies and boundaries:** A defect affecting an active user's routine navigation and agent consumption, and a prerequisite for Plymux's cutover, priority 50. Do not drop blocker information silently, weaken outside-filter diagnostics, or change completed history.

## 40 — Tasks

<a id="todo-40-01"></a>

- [x] **40.01 — Specify release and milestone roadmap views**

<!-- task: {"requires": [], "after": [], "priority": 60, "unit": null, "labels": ["plymux-adoption", "roadmap-views"]} -->

**Outcome:** One contract for readable roadmap views organized as release, then milestone, then member tasks and acceptance gate.

**Implementation scope:**
1. Requested on 2026-10-20 by the Plymux architect as a prerequisite for adopting milestones: generated work views group tasks only by sequence, then put everything else under "Unsequenced work", and the delivery view is a summary table followed by the complete JSON report.
2. Define the structure: releases with their milestone commitments; each milestone with its members, acceptance gate, implementation progress and acceptance state as separate columns; planned work owned by no milestone in its own section; unplanned and rejected work in separate inventories.
3. Define display ordering as presentation only (catalogue or ID order) and state that it implies no dependency. Show real ordering only where a sequence or explicit prerequisite exists, labelled with its provenance.
4. Define links to canonical task definitions, filters (release, milestone, label, state, disposition) as view configuration, and size bounds (one file per release, or pages) so large catalogues stay readable.
5. Define how tasks in several milestones, archived members and accepted-then-changed scopes appear without double counting.

**Acceptance criteria:** Contract examples cover a release with several milestones, overlapping and unowned work, a sequence crossing milestones, an accepted milestone whose scope later changed, and a large catalogue, without changing stored formats.

**Verification and completion evidence:** Review the examples against the delivery-report and milestone contracts.

**Dependencies and boundaries:** Builds on milestones, releases and delivery reports (31.x) and the bounded reports of 39.01. No physical rearrangement of TASKS.md and no automatic classification or scheduling.

<a id="todo-40-02"></a>

- [x] **40.02 — Render navigable roadmap views by release and milestone**

<!-- task: {"requires": [], "after": [], "priority": 60, "unit": null, "labels": ["plymux-adoption", "roadmap-views"]} -->

**Outcome:** Generated roadmap views show the release, milestone, task and gate structure with links, filters and clearly separated implementation and acceptance.

**Implementation scope:**
1. Add a `roadmap` view kind to `[views]` configuration with the 40.01 filters and bounds.
2. Render releases, milestones, members and gates with links to TASKS.md anchors, separate unowned, unplanned and rejected sections, and per-scope counts.
3. Expose the same structure as bounded JSON through `status` and the Python API so agents and the client projects can consume it.
4. Escape all authored text as the existing views do; reads change no files and load no providers.

**Acceptance criteria:** Views match the delivery and milestone reports for the same project; display order never adds or implies dependencies; output stays bounded on large catalogues.

**Verification and completion evidence:** Focused tests over fixture projects, including hostile text, overlapping scopes, unowned work and a large synthetic catalogue with size bounds.

**Dependencies and boundaries:** Depends on 40.01 and 39.01.

<a id="todo-40-03"></a>

- [x] **40.03 — Document and qualify roadmap views**

<!-- task: {"requires": [], "after": [], "priority": 60, "unit": null, "labels": ["plymux-adoption", "roadmap-views"]} -->

**Outcome:** Roadmap views are documented and qualified end to end.

**Implementation scope:**
1. Document configuration, structure, ordering semantics and limits, with an example project.
2. Qualify through source, launcher and installed wheel, including generated-view checks.

**Acceptance criteria:** The connected example and all affected view and report regressions pass.

**Verification and completion evidence:** Focused modules plus the connected example in every installation mode.

**Dependencies and boundaries:** Completes the roadmap-views sequence.

<a id="todo-g40-1"></a>

- [x] **G40.1 — Accept release and milestone roadmap views**

<!-- task: {"requires": [], "after": [], "priority": 60, "unit": null, "labels": ["plymux-adoption", "roadmap-views"]} -->

**Outcome:** Accept only the implemented and verified scope of 40.01-40.03.

**Implementation scope:**
1. Review each member outcome and its evidence against its acceptance criteria.
2. Check documentation, bounded output and preservation of existing views and history.
3. Record actual acceptance commentary only after every member is complete, with limitations stated.

**Acceptance criteria:** Every member is implemented with passing applicable checks and no unacknowledged regression. Gate completion is explicit.

**Verification and completion evidence:** Reuse current member evidence and run missing integration checks. Never fabricate a full-suite or platform claim.

**Dependencies and boundaries:** Does not accept other gates or the impact summary (41.01).

## Sequence roadmap-views — Release and milestone roadmap views

<!-- sequence: {"items": ["40.01", "40.02", "40.03", "G40.1"]} -->

## 41 — Tasks

<a id="todo-41-01"></a>

- [x] **41.01 — Summarize migration impact in reorganization previews**

<!-- task: {"requires": [], "after": [], "priority": 70, "unit": null, "labels": ["milestones", "plymux-adoption"]} -->

**Outcome:** Reorganization previews include a compact impact summary that makes a large migration easy to review.

**Implementation scope:**
1. Requested on 2026-10-20 by the Plymux architect. The existing preview (docs/MILESTONE-REORGANIZATION.md) already contains the safety information; this adds a readable summary, not another validation mechanism.
2. Add a `summary` section to the preview: ownership changes, gate obligations added or removed, newly blocked and newly unblocked work, impact on the active task, and the before and after `plan` forecast for the next 25 tasks as a diff.
3. Compute the after forecast from the proposed generation without publishing anything.
4. Add a human `--summary` rendering for the CLI and expose the same data through the Python API.

**Acceptance criteria:** The summary agrees with the full preview for every field it reports; previews remain read-only; applying with the same revision is unchanged.

**Verification and completion evidence:** Focused tests over reorganizations that move ownership, convert gates, block and unblock work and change the active task, plus a large catalogue size check.

**Dependencies and boundaries:** Builds on milestone reorganization (31.06). No change to what a preview permits or refuses.

## 42 — Tasks

<a id="todo-42-01"></a>

- [x] **42.01 — Split roadmap views into one file per release**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["generated-views", "roadmap-views"], "aliases": ["roadmap-split"]} -->

**Outcome:** A configured roadmap view can be written as an index file plus one file per release (and per remaining section), so a large project's roadmap is navigable in smaller documents.

**Found during 40.02 (2026-10-20):** the 40.01 contract included `split = "release"`, but generated view paths are fixed configuration. `Config.managed_paths()` lists them, and the durability model binds those paths everywhere:
- publication receipts and their recorded unchanged inputs;
- recovery;
- `check --generated` stale detection, which compares `render_views` output against the managed snapshot;
- overwrite protection (`validate_ownership` refuses to replace a file without the generated marker).

Per-release files have names derived from catalogue content, so they would sit outside all of that: not snapshotted, not protected from overwriting an unrelated file, always reported stale, and orphaned when a release is renamed or removed. 40.02 therefore ships the bounded single-file roadmap: at most `member_limit` rows and outside blockers per milestone, with release, milestone, label and state filters. Measured on a 1,290-task catalogue with 40 milestones and 3 releases, the file is about 265 KB.

**Implementation scope:**
1. Define how a view kind declares a bounded, content-derived set of output files: a directory or name pattern owned by queuetie, with deterministic names from release identities.
2. Extend managed-path snapshots, receipts, recovery, stale checks and overwrite protection to cover that set, including files that must be removed when a release disappears.
3. Add `split = "release"` to `roadmap_filters`: an index file listing every release and section with counts, and one file per release plus the in-no-release and unowned sections, with relative links between them.

**Acceptance criteria:**
- Renaming, adding or removing a release updates exactly the right files, through ordinary writes and `sync`.
- `check --generated` detects stale and orphaned files.
- An unrelated file at a would-be output path is never overwritten.
- Interrupted publication recovers under the existing model.

**Verification and completion evidence:** Focused tests for each file lifecycle case, the publication boundaries and recovery, plus a large-catalogue size check per file.

**Dependencies and boundaries:** Builds on 40.02. Changes no stored task, state or journal format.

## 43 — Tasks

<a id="todo-43-01"></a>

- [x] **43.01 — Compress retained milestone reorganization evidence in task state**

<!-- task: {"requires": [], "after": [], "priority": 40, "unit": null, "labels": ["bug", "milestones", "plymux-adoption", "state-storage"], "aliases": ["reorg-state-size"]} -->

**Outcome:** Task state stays compact after milestone reorganizations, including records already written. A Plymux-scale test bounds how much each reorganization adds to stored state.

**Observed failure (2026-10-20, Plymux on codex-jail2-cnt):** after updating to queuetie 73745ef, 12 approved release-reflow reorganizations (`sequence_transfer`, 05:41–05:58 UTC) grew Plymux's `task-state.json` from 34,674 lines (1.4 MB) to 1,842,242 lines (53 MB). The breakdown:
- `sequence_transfers`: 1,772,104 lines. Ten records of 114k–232k lines each; two records of about 1k.
- Per large record, from `composition.delivery`:
  - `acceptance_closure`: 82k–144k lines. It holds the before and after closure of every affected gate (124), but only 2–51 gates differ in any one transfer, and the same closures repeat across transfers.
  - `cycle_context`: 3–7k lines.
  - `postconditions`: 5–11k lines.
- `scope_history`: 34,213 lines. Expected and not part of this problem.

Cause: `state_storage` compresses repeated lists losslessly, but its explicit allowlist (`_slots`) covers only planning-event evidence, never the reorganization composition lists (`milestone_reorganization.py:252-265`, added in 484635e). Pretty-printed JSON then puts every task ID on its own line. Ruled out: scope history adoption (about 3.5k lines on Plymux's committed state), and repeated history events (three `sync`s add none).

**Implementation scope:**
1. Extend the `_slots` allowlist to the member and task lists in retained sequence-transfer compositions, pending ones included: `delivery.acceptance_closure` (before, after, gates_before, gates_after), `ownership`, `sequence_order`, and the `milestones` declarations. Use the existing table and delta encoding; the semantic records stay expanded.
2. Make sure a native `sync` compacts existing expanded records losslessly, as it does for planning evidence.
3. Add a deterministic Plymux-scale fixture: about 1,300 tasks and 124 gates with layered closures, and a run of reorganizations shaped like the reflow. A test asserts:
   - a stored-bytes budget per reorganization, and for a re-encoded copy of an existing expanded state;
   - lossless round-tripping (decode(encode(state)) == state).
   The test reports the measured sizes.

**Acceptance criteria:**
- Decoding is lossless for every new slot, and malformed or unexpected shapes stay ordinary JSON.
- The fixture's stored growth per reflow is within the budget: at least 10x below the expanded size.
- `sync` on an expanded state like Plymux's shrinks it without changing the expanded state.
- Readers of older states are unaffected.

**Verification and completion evidence:** Codec unit tests for each slot (including corrupted references), the scale test (routine scope if fast enough, otherwise integration), the affected milestone-reorganization and recovery tests, and the measured before and after sizes for the fixture. Optionally, with permission, the measured result on a copy of Plymux's state.

**Dependencies and boundaries:** A storage encoding only. Record meaning, the API and the CLI output are unchanged. 43.02 shrinks the records themselves.

<a id="todo-43-02"></a>

- [x] **43.02 — Retain only changed entries in milestone reorganization records**

<!-- task: {"requires": [], "after": ["43.01"], "priority": 45, "unit": null, "labels": ["milestones", "plymux-adoption", "state-storage"], "aliases": ["reorg-changed-only"]} -->

**Outcome:** Milestone reorganization records keep only what changed, so retained evidence and inspection output scale with the size of the change rather than the size of the project.

**Found during the 43.01 investigation (2026-10-20):**
- `composition.delivery.acceptance_closure` stores before and after closures for every affected gate, even unchanged ones: 124 gates per Plymux reflow, of which only 2–51 changed.
- `cycle_context`, `postconditions`, `sequence_order` and `holds` store entries for about 1,000 tasks or every sequence and hold, whether or not they changed.

43.01 shrinks the stored text, but the in-memory records, `inspect` output and receipts stay large.

**Implementation scope:**
1. Define delivery record version 2:
   - `acceptance_closure`, `sequence_order` and `holds` keep only entries whose before and after differ, plus the count of unchanged entries;
   - `cycle_context` and `postconditions` are restricted to the tasks the operation can affect.
   Decide which unchanged facts recovery and validation actually need, and recompute rather than store them where possible.
2. Write version 2 for new reorganizations. Keep reading and validating version 1 records exactly as written; nothing already retained is rewritten.
3. Update recovery, validation, inspection and the preview summary (41.01) to version 2, and document the record in FORMAT.md and MILESTONE-REORGANIZATION.md.
4. Tighten the 43.01 scale-test budget to the new size.

**Acceptance criteria:**
- A version 2 record carries enough to validate and recover every reorganization the existing tests cover, including interruption at each receipt boundary.
- Version 1 records still validate and inspect unchanged.
- Fixture growth per reflow scales with the number of changed gates and tasks, as asserted by the scale test.

**Verification and completion evidence:** The milestone-reorganization, recovery and inspection test modules, version 1 compatibility fixtures, and the scale test with its tightened budget.

**Dependencies and boundaries:** After 43.01. Changes the retained record format (versioned), not the reorganization request or what a preview permits.

<a id="todo-43-03"></a>

- [x] **43.03 — Avoid per-gate recomputation of project bindings in write validation**

<!-- task: {"requires": [], "after": [], "priority": 41, "unit": null, "labels": ["bug", "milestones", "performance", "plymux-adoption"], "aliases": ["write-validation-speed"]} -->

**Outcome:** Native writes and `sync` on a Plymux-sized project finish in seconds, not minutes.

**Observed failure (found during 43.01, 2026-10-20):** `queuetie sync` on a copy of Plymux's tracker from codex-jail2-cnt did not finish within 10 minutes, either at HEAD 0eff25c or with the 43.01 changes. The copy has 105 acceptance gates and a 53 MB task state; the run was macOS arm64 with CPython 3.14.5. Periodic stack dumps (`faulthandler`, every 45 s) all showed the same path:

`change_state` → `operations._updated` → `milestone_ops.validate_completed_scopes` → `acceptance.scope_changes` → `acceptance.scope` → `references.bindings`

Measured on that copy:
- loading the tracker takes 5.7 s;
- one `references.bindings(tracker)` takes 0.42 s;
- one `acceptance.scope(tracker, gate)` takes 0.64 s.

Suspected cause: `scope_changes` calls `scope()` for every acceptance gate on both sides, about 210 calls here, and each call recomputes the project-wide `bindings(tracker)` with dependency closures. That alone is over 2 minutes per call. `references.changes` then recomputes the bindings again. Ruled out: the state codec. Encoding the whole 53 MB state takes 2.3 s at HEAD and 3.9 s with 43.01.

**Implementation scope:**
1. Compute project-wide bindings, and the closures each scope needs, once per tracker generation (cached on the immutable tracker or passed in), not once per gate.
2. Check the other write-time validations that loop over gates (for example `validate_active_scope` and the reorganization delivery checks) for the same per-gate recomputation.
3. Add a scale check at Plymux size (about 1,300 tasks, 100+ acceptance gates and references) that bounds `sync` and an ordinary write.

**Acceptance criteria:** `sync` and an ordinary edit on the scale fixture complete within a stated bound (seconds). Scope fingerprints and validation results are unchanged.

**Verification and completion evidence:** The acceptance, references, milestone and reorganization test modules; the new scale check with measured times; and, with permission, a timed `sync` on a copy of Plymux's tracker.

**Dependencies and boundaries:** Independent of 43.01 and 43.02. It is needed before `sync` can compact Plymux's existing state in reasonable time. No change to what validation permits.

<a id="todo-43-04"></a>

- [x] **43.04 — Decode and validate task state once per command on large histories**

<!-- task: {"requires": [], "after": ["43.03"], "priority": 48, "unit": null, "labels": ["performance", "plymux-adoption", "state-storage"], "aliases": ["state-load-speed"]} -->

**Outcome:** A native command decodes and validates task state once, so commands on a large retained history (Plymux) take a few seconds.

**Observed (found during 43.03, 2026-10-21):** with 43.01 and 43.03, `sync` on a copy of Plymux's tracker takes 24 s on the compacted 16.5 MB state, and 28 s for the first, compacting run. It took over 10 minutes before 43.03. The per-gate costs are gone; a profile of a repeat `sync` (65 s under cProfile) shows the rest scaling with stored history:
- `state_storage.decode_state`: 10 calls in one command, 24 s profiled. The same bytes are parsed and expanded repeatedly: by tracker loads, receipts, scope history and state-text comparison.
- `Tracker.__init__`: twice, 15 s. `validate_state` → `sequence_transfer_state.validate_state` → `validate_event` takes 12 s over 26 retained transfer events, including bulk request admission (5 s) and composition and delivery record validation (5 s).
- `scope_history.record_publication`: 7.7 s.
- The roadmap view: 10 s, of which acceptance status is 5.8 s for 105 gates, each fingerprinting a large scope.
Environment: macOS arm64, CPython 3.14.5.

**Implementation scope:**
1. Decode each captured state generation once per command and share the expanded value safely: read-only use, or copy-on-write where callers mutate it.
2. Validate retained (settled) transfer events once per tracker load, not once per construction of a derived tracker. Keep strict validation of anything new or pending.
3. Measure again and address the next largest costs (scope history replay, per-gate acceptance fingerprints in views).
4. Add a timed check, on a fixture with a long retained reorganization history, to the 43.03 scale tests.

**Acceptance criteria:** `sync` and an ordinary edit on a fixture with Plymux-sized history finish within a stated bound. Validation strength is unchanged; corrupt retained records are still refused.

**Verification and completion evidence:** The state storage, sequence transfer, scope history and reorganization test modules; the timed fixture; and, with permission, a timed `sync` on a copy of Plymux's tracker.

**Dependencies and boundaries:** After 43.03. 43.02 reduces the same retained records and may change the measurements. No format change.

<a id="todo-43-05"></a>

- [x] **43.05 — Repair new-executable timeouts in shell and launcher tests on macOS 26.6**

<!-- task: {"requires": [], "after": [], "priority": 60, "unit": null, "labels": ["bug", "macos", "release", "testing"], "aliases": ["selected-shell-macos"]} -->

**Outcome:** `test_release_tools` passes on the current macOS, or the selected-shell check is adapted to how this macOS resolves interpreters.

**Observed failure (found during 43.03, 2026-10-21):** `test_release_tools.PlatformRunnerTests.test_selected_bash_covers_child_shebangs_and_preserves_parent_environment` errors with `subprocess.TimeoutExpired` after 15 s:
- the command is `['/var/folders/…/selected shell with spaces …/wrapper']`;
- the proxy's marker file is never written.
It fails identically on unchanged HEAD 9e38ece. Environment: macOS 26.6.2 (build 25G83; `/bin/sh` dated 2026-08-12), arm64, CPython 3.14.5 `.venv`. The test is in the routine scope, which last passed fully on 2026-10-20 (G38.1).

Manual reproduction outside the test (`env -i`):
- a `#!/bin/sh` script reached through a symlink named `bash` hangs even with `PATH=/usr/bin:/bin`;
- the same script run directly works, and so does `/bin/sh -c` with the selection directory first on `PATH`;
- changing the proxy's shebang to `#!/bin/bash` still hangs when it is reached through `#!/usr/bin/env bash` and the `bash` symlink.

Suspected cause: interpreter or shell-shim resolution on this macOS update (the `/bin/sh` and `/bin/bash` stubs) when a script is executed through a symlink named `bash`. Not yet confirmed. The sandboxed shell used by agents may also contribute, so reproduce in an ordinary terminal first.

**More evidence (found during 43.04, 2026-10-21):** in the full routine scope at 32c860d plus the 43.04 changes (2,708 tests, 949 s), three more tests timed out running a freshly copied `queuetie` launcher (`#!/usr/bin/env bash`) with `--version`, after 60 s each:
- `test_provider_results_integration…test_fresh_wrapper_interpreter_uses_same_boundary_and_reuses_bootstrap`;
- `test_provider_sdk_integration…test_fresh_wrapper_interpreter_exposes_sdk_without_dependencies`;
- `test_provider_worker_integration…test_fresh_wrapper_interpreter_isolated_workers_and_bootstrap_reuse`.
They fail identically on unchanged HEAD 70194b6. They are intermittent: one passed when run alone earlier the same night, then all three failed together alone. The repository's own `./queuetie` runs normally throughout.

Common factor: the first execution of a newly written executable script under the temporary directory hangs. Suspected: macOS's security assessment of new executables (`syspolicyd`/XProtect) stalling under load (load average 5-9), or the agent sandbox. Not confirmed.

**Implementation scope:**
1. Reproduce in an ordinary terminal; find which exec step blocks (for example with `sample` or `dtruss`) and whether it is macOS's or the agent sandbox's.
2. If it is macOS: make `selected_bash` and the test robust (for example a compiled or Python proxy, or a selection that does not route through the shell stub), keeping the guarantee that child `env bash` shebangs use the selected shell.
3. If it is the sandbox: document it in TESTING.md as an environment limitation with a clear skip reason, not a silent pass.

**Acceptance criteria:** The test passes in an ordinary macOS terminal on this OS version, and its guarantee (child shebangs use the selected bash; the parent environment is unchanged) is still asserted.

**Verification and completion evidence:** `test_release_tools` on macOS 26.6.2, plus Linux if available.

**Dependencies and boundaries:** Unrelated to 43.x behavior. Release qualification tasks that use the selected shell depend on it.

<a id="todo-43-06"></a>

- [x] **43.06 — Write task state with one line per history record**

<!-- task: {"requires": [], "after": [], "priority": 50, "unit": null, "labels": ["performance", "plymux-adoption", "state-storage"], "aliases": ["state-layout"]} -->

**Outcome:** The state file's layout makes its line count track the number of records, not the number of list items, with no change to any value.

**Measured (2026-10-21, a copy of Plymux's state after `sync` with 9a76736):** 18.8 MB, 571,575 lines.
- `json.dumps(indent=2)` puts every list item on its own line. Printing scalar-only lists inline alone gives 442,213 lines.
- Most of the remaining lines are fields of history records (scope-history events average 15 lines each, transfer events thousands), which append and are never edited.

**Implementation scope:**
1. Choose a canonical layout for task state:
   - top-level keys and ordinary mappings stay indented;
   - lists of scalars are written inline;
   - append-only history records (scope-history events, transfer, planning, lifecycle and claim events, selections, completions, the storage table's sequences) are written as one compact record per line inside their list.
   Byte output must be deterministic; the file stays one valid JSON document.
2. Readers accept both layouts, since parsing is layout-independent. Writers emit the new layout; `sync` rewrites an existing file into it without changing its decoded value.
3. Keep `state_digest`, receipts, recovery hashes, `_state_text` unchanged-input detection and every byte-identity check meaningful under the new layout. Digests over decoded values are unaffected; any digest over raw bytes is reviewed.
4. Measure the Plymux copy before and after; record line count, bytes and `git diff` size for one ordinary write.

**Acceptance criteria:**
- Decoding is identical before and after.
- The Plymux copy drops below 50,000 lines.
- An appended record changes O(1) lines in `git diff`.
- All storage, recovery and publication tests pass, and read-only commands still never rewrite the file.

**Verification and completion evidence:** state storage, its integration and scale tests, recovery and publication modules, test_state_load_scale, and the before/after measurements.

**Dependencies and boundaries:** No logical schema change and no record content change. 43.07 and 43.08 then remove content-free data.

<a id="todo-43-07"></a>

- [x] **43.07 — Omit default and unchanged entries from retained records**

<!-- task: {"requires": [], "after": ["43.06"], "priority": 52, "unit": null, "labels": ["performance", "plymux-adoption", "state-storage"], "aliases": ["state-defaults"]} -->

**Outcome:** Retained records stop repeating defaults and unchanged entries; omitted values are implied and every validation computes exactly as before.

**Measured (2026-10-21, a copy of Plymux's state after `sync` with 9a76736):**
- Transfer compositions' `cycle_context` and `postconditions`: 14,534 entries, 126,412 lines (indent=2). 9,258 entries (74,044 lines) are the default for a task with no history, for example `{"complete": false, "selection": null, "deferral": null, "membership": null, "selection_count": 0, "deferral_count": 0, "lifecycle_count": 0, "completion_cycles": []}`.
- Version-1 delivery records (written before 43.02): 40,225 lines of gate prerequisites and milestone declarations, of which 37,712 are entries whose before and after are identical.

**Implementation scope:**
1. A new state format version where per-task context and postconditions omit default-valued entries (absence means "no history"). Validation and recovery expand them before use, so every comparison is unchanged.
2. Rewrite retained version-1 delivery records and version-2 compositions into the changed-only forms of 43.02, with `unchanged` counts, when the state is upgraded by `sync` or a write. Version-1 pending receipts are still recovered exactly as written first.

   *Done instead in storage (43.07):* storage schema 3 stores unchanged pairs, closures and milestone declarations once, so retained version-1 records and version-2 compositions shrink without being rewritten. Their decoded records, receipts and recovery stay byte-identical.
3. Apply the same default omission to other retained per-task snapshots with the same pattern found while doing this (for example planning events' cycle context), and list what was and was not changed.
4. Document the format version and the implied defaults in FORMAT.md.

**Acceptance criteria:**
- Expanding a rewritten state gives values equal to the original for every field the validators and reports read, and validation outcomes are unchanged, including refusal of corrupt records.
- A Plymux copy's byte count drops by the measured default and unchanged values. The task and gate identifiers those entries are keyed by stay, because the records need them.

  *Amended during 43.07 (2026-10-21).* The criterion originally read "line and byte counts drop by at least the measured default and unchanged shares". Those shares counted whole entries, identifiers included, measured in indent=2 lines.
  - Measured result: 10,525,934 B became 8,907,230 B, a drop of 1.62 MB of the 1.91 MB those entries occupy (73,255 of 111,756 indent=2 lines).
  - The remaining 0.29 MB is the identifiers (about 0.09 MB of task IDs for default context; gate and milestone names) and the closure references.
  - Even dropping every identifier would save about 0.26 MB, and needs the codec to recompute each record's subjects from its request. That would couple storage to composition semantics for a fraction of a megabyte.
  - Since 43.06, line counts no longer track content (one record per line).
- Older queuetie versions refuse the new format with a clear unknown-version error, not misreading it.

**Verification and completion evidence:** composition, disposition, reorganization, recovery and storage modules; compatibility fixtures for every older record version; Plymux copy measurements.

**Dependencies and boundaries:** After 43.06. Information-preserving: only values implied by defaults or by "unchanged" are omitted. Bulk requests are 43.08.

<a id="todo-43-08"></a>

- [x] **43.08 — Retain digests instead of full settled bulk requests**

<!-- task: {"requires": [], "after": ["43.07"], "priority": 54, "unit": null, "labels": ["performance", "plymux-adoption", "state-storage"], "aliases": ["bulk-digest"]} -->

**Outcome:** A settled bulk proposal retains only what retry, validation and reports need, not its full submitted request.

**Measured (2026-10-21, a copy of Plymux's state after `sync` with 9a76736):** 17 transfer events carry a `bulk` attachment whose `request` totals 150,421 lines (indent=2), 5.3 MB, out of 18.8 MB:
- 1,702 edit operations: label additions, prerequisite lists, 90 full descriptions and 58 titles;
- 69 create operations with complete task definitions;
- 11 delivery operations, whose native projection is also retained as the transfer event's own `request`.

**Decision (user, 2026-10-21):** dropping the full text of settled requests is accepted. Their effect is in TASKS.md, and the submitted text is in git history.

**Implementation scope:**
1. Bulk attachment version 2 for settled events. It keeps:
   - `intent` (the normalized digest used by keyed retry), `request_id` and `schema_version`;
   - `request_sha256`, a digest of the exact submitted request (its canonical JSON);
   - `created_ids` and `aliases`;
   - the operation count by kind, the edited and created task IDs, and the delivery operations' positions;
   - `root`, `include_optional`, `today`, `snapshot_revision` and `validation`.
   It drops the operations' full `changes` and create definitions.
2. Pending receipts (`pending_transfer` schema 3) keep the full request until recovery settles them; settlement writes version 2.
3. Retry keeps comparing a resubmitted request's normalized digest with `intent`. When a resubmitted request no longer resolves, the fallback that tells a stale retry from a conflicting one compares its digest with `request_sha256`, instead of comparing it with `bulk['request']`. `stale_retry` and `request_id_conflict` are therefore reported exactly as before.
4. Rewrite retained version-1 attachments to version 2 on `sync` or a write. Document what is no longer retained in FORMAT.md and BULK-PUBLICATION.md.

**Acceptance criteria:**
- Keyed retries of settled bulk proposals are still recognized as already applied, and differing requests under the same key are still refused.
- An exact retry that no longer resolves still reports `stale_retry`, and a different one still reports `request_id_conflict`, for version-1 and version-2 attachments alike.
- Recovery of an interrupted bulk proposal (every publication boundary) is unchanged.
- Validation still refuses malformed attachments.
- The Plymux copy drops by about 5 MB.

**Verification and completion evidence:** bulk preview and publication, Python bulk workflow, sequence-transfer recovery modules, compatibility with retained version-1 attachments, Plymux copy measurements.

**Dependencies and boundaries:** After 43.07. Intentionally lossy for settled requests' submitted text, by the recorded decision. Native transfer events, planning children and delivery records are not changed here.

## 44 — Tasks

<a id="todo-44-01"></a>

- [x] **44.01 — Optionally rank eligible work by release before priority**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "labels": ["planning", "plymux-adoption"], "aliases": ["release-order"]} -->

**Outcome:** A project can opt in to ranking eligible work by release before numeric priority. Advisory recommendations then work through the earliest open release first, without that order being encoded in priorities or mandatory `after` edges. With the option off, behavior is unchanged.

**Motivation (2026-10-22, measured on a copy of Plymux's tracker):** Plymux has 618 pending implementation tasks over 32 distinct priority values, and 255 ready units at once (53 tied at priority 110). Priority is doing three jobs:
- Release placement: v1.1–v2.0 sit around 150, and v1.3 is entirely 150.
- Step order inside milestones: 50 of 103 milestones span more than 10 points (`terminal-storage-progress` runs 99–160).
- Almost nothing across near-term releases: median priority for v0.3 through v1.0 is 100–110. Work across those six releases is effectively ordered by catalogue position.

The planner knows the declared release order but uses it only through hard start barriers and acceptance prerequisites.

**Implementation scope:**
1. Configuration: an optional `[planning]` table in `queuetie.toml` with `order = "priority"` (the default, current behavior) or `"release"`. Validate it like the other tables. Older queuetie refuses the unknown table; document this in the changelog.
2. A unit's release rank is the position, in declared release order, of the earliest release whose acceptance coverage includes any member: implementation members and gates, including prerequisites reached through closure. Units in no release rank after every release. Compute it once per forecast from the existing acceptance/coverage facilities (`acceptance.shared`), not per comparison.
3. With `order = "release"`, `planning.forecast` sorts by (active unit, "reconsider now", release rank, priority, catalogue position). Eligibility, deferral fallback alternatives and hypothetical completion are unchanged. The key is static per snapshot, so forecasts stay prefix-consistent.
4. Explanations: each forecast entry reports its `release` (or null) and `decided_by`, one of `continuity`, `reconsider`, `release`, `priority` or `catalogue`. That is the first key component that separated it from the next eligible alternative. Human output shows the release next to each row. CLI, Python API and generated views (roadmap, forecast) use the same forecast.
5. Strict selection (`selection.next_task`, sequence and catalogue order) is unchanged. Document how it relates to the advisory order in the planning docs.

**Acceptance criteria:**
- Unconfigured and `order = "priority"` forecasts are identical to today's, in JSON and human output, on the existing fixtures.
- With `release`:
  - ready work of an earlier release precedes ready work of a later one regardless of priority;
  - priority, then catalogue position, orders work within a release;
  - unreleased work comes last;
  - a joint unit spanning releases takes the earliest one;
  - prerequisites of an earlier release's work rank with that earlier release.
- Dependencies, sequence order, start barriers and deferrals remain binding. The active unit is never displaced.
- `plan --next N` and repeated `plan --next 1` with hypothetical completions agree. Plan inspection does not change state.

**Verification and completion evidence:** Planner unit tests for each criterion; CLI, Python API and generated-view agreement tests; `test_docs`. Measure on a copy of Plymux's tracker: the first 25 recommendations before and after, how many fall in the earliest open release, and forecast time.

**Dependencies and boundaries:** No new state, history or labels. Priority keeps its meaning within a release. Cleaning up Plymux's priorities (folding release placement and step order back into the roadmap, sequences and `after`) is a separate Plymux-side review. Category rotation is 44.02.

<a id="todo-44-02"></a>

- [x] **44.02 — Optionally balance kinds of work within priority bands by label policy**

<!-- task: {"requires": [], "after": ["44.01"], "priority": 105, "unit": null, "labels": ["planning", "plymux-adoption"], "aliases": ["work-balance"]} -->

**Outcome:** A project can opt in to a label-selected scheduling policy that balances kinds of work (for example performance and feature delivery) within coarse priority bands, with strict precedence for an urgent band. Balance is measured against actual completions, so repeated `plan --next 1` follows the pattern instead of restarting it. Hard constraints still express required order; the policy expresses preferred order among eligible work. With no policy, behavior is unchanged.

**Origin:** Plymux architect proposal (2026-10-22). Urgent correctness repairs should precede ordinary development, while performance improvements and feature delivery should be interleaved. Today that needs repeated manual reprioritization or `after` edges that only mean "usually later". Priority comparison alone can't express it: performance work at priority 98 always precedes features at 100. Rotation is therefore across categories within a band of priorities, not a tie-breaker among equal priorities.

**Design decisions (record any change in the task):**
- **Bands.** The policy declares ordered priority bands, for example urgent ≤ 50, normal 51–139, later ≥ 140. A band has strict precedence over later bands. Urgency is a band, not a special label, so a severe performance failure can be urgent and an ordinary correctness item need not be.
- **Rank order.** Active unit, "reconsider now", band, release rank (when 44.01's `order = "release"` is on), category choice, priority, catalogue position. Band precedes release so urgent repairs in a later release still come first.
- **Categories.** Categories have weights. Ordered first-match rules over labels (all-of, any-of, none-of) assign each unit to a category, with a required fallback category. First match is the documented precedence for overlaps; `check` warns about rules that can never match. A joint unit is classified by the union of its members' labels. Labels have no scheduling effect unless a rule names them, and never add dependencies or acceptance obligations.
- **Balancing.** Smooth weighted selection over a bounded window of the last N completed units (N configurable, default a small multiple of the total weight):
  - within a band and release slice, choose the category furthest below its weighted share of the window, among categories with eligible work;
  - break ties by declaration order;
  - within the category, use priority then catalogue position.
  An empty or blocked category is skipped. Its catch-up is bounded by the window, so unlimited debt can't accumulate.
- **History.** `done` appends [unit, category] once per completed unit, joint units included, to a compact retained window of at most N entries, with the policy digest. The category is fixed at completion, so later label edits don't reclassify history. An implementor's reasoned override is counted as what was actually completed. Reopening removes the unit's entry. After a policy change, entries whose category no longer exists are ignored, and window-size changes truncate. A missing or invalid window restarts balancing from empty, with a warning. No catalogue data is copied and no second task history is kept.
  *Amended during 44.02 (2026-10-22):* a missing window is also the normal state when a project first adopts a policy, so it restarts balancing from empty and is reported as `status: "missing"` without a warning. Only an invalid window warns, in `plan` and `check` (`invalid-scheduling-window`).
- **Forecast.** The forecast appends virtual completions to a copy of the window, so `plan --next 25` agrees with repeated `plan --next 1`. Selection, plan inspection, previews and view regeneration never change the window.

**Implementation scope:**
1. Policy configuration in `[planning]`: bands, categories, weights, rules, window. Validation errors and `check` warnings.
2. Classification, including joint units, plus a read-only `plan --policy FILE` preview of the forecast under a candidate policy.
3. The retained completion window: written by `done`, edited by `reopen`, with storage encoding, validation and recovery semantics in FORMAT.md.
4. Category choice in `planning.forecast` with virtual window advance. Eligibility, deferral alternatives and the active unit are unchanged.
5. Explanations in human and JSON output, the Python API and generated views:
   - band, category and matched rule;
   - `decided_by` extended with `band` and `balance`;
   - categories skipped and why (no eligible work, blocked, deferred);
   - existing blockers and deferrals unchanged.
6. Documentation of the policy, including guidance on reviewing `after` edges that only mean "usually later" (not rewritten automatically). Strict selection is unchanged.

**Acceptance criteria:**
- Unconfigured behavior is identical to today's.
- With sustained eligible performance and feature queues, recommendations follow the weights over completions, including across repeated `plan --next 1` with real `done` between calls.
- Urgent-band work precedes other bands without displacing the active unit.
- Dependencies, sequence order, start and release barriers, and deferrals stay binding.
- Empty categories, overlapping rules, unmatched work (fallback) and mixed-label joint units behave as documented.
- `plan --next N` matches repeated single-step forecasts.
- Completion, overrides, reopening, label edits and policy changes have the documented effects on the window.
- Plan inspection, previews and view regeneration neither change state nor grow the window.

**Verification and completion evidence:** Unit tests for classification, balancing and window maintenance; CLI, API and view agreement tests; recovery tests for a missing or corrupt window; `test_docs`. On a copy of Plymux's tracker with a sample policy: the first 25 recommendations, the category mix, and the retained window size.

**Dependencies and boundaries:** After 44.01, which restructures the rank key and adds `decided_by`. Weights are a preference over completed units, not engineering time. No effort estimates, benefit scoring or optimization model. Plymux's priority and `after` cleanup stays with Plymux.

<a id="todo-44-03"></a>

- [x] **44.03 — Bound each first execution in fresh-launcher tests on loaded macOS**

<!-- task: {"requires": [], "after": [], "priority": 60, "unit": null, "labels": ["bug", "macos", "testing"], "aliases": ["fresh-launcher-timeouts"]} -->

**Outcome:** The fresh-launcher integration tests pass on a loaded macOS development machine, without weakening what they check.

**Observed failure (2026-10-22, during 44.02; macOS 26.6.2 arm64, CPython 3.14.5, project .venv; load average 3.3–4.6 with other Codette sessions running):**
- Routine scope: `test_provider_results_integration`, `test_provider_sdk_integration` and `test_provider_worker_integration` (`test_fresh_wrapper_interpreter_*`) failed. In each, `queuetie --version` from freshly copied sources failed with "virtual environment setup failed: … timed out after 30 seconds".
- Unchanged HEAD (d807bf4), the SDK test alone: the same failure in 162 s.
  - `ensurepip` in the new venv took about 2 minutes;
  - `scripts/bootstrap.py`'s 30-second probe of the new interpreter then timed out;
  - `amfid` logged an assessment of the venv's `python3.14` under `$TMPDIR` at the time.
- 44.02 gave that probe `FIRST_EXECUTION_TIMEOUT` (300 s) when the venv was just created. Rerun with that change:
  - the results test passed;
  - the SDK and worker tests raised `TimeoutExpired` at the tests' own 300-second bound for the whole first `queuetie --version`, which covers venv creation, `ensurepip` and the probe.
- Same period: `test_docs.DocumentationTests.test_documented_examples_run_through_fresh_source_wrapper` raised `TimeoutExpired` at its 120-second bound for an example run through a freshly copied launcher. It passed twice earlier the same day in about 13 s with the same documentation. 44.02 then gave that first example run `FIRST_EXECUTION_TIMEOUT` more, and it passed (92 s).
- A venv created under `build/` or `$TMPDIR` by hand at the same time ran its interpreter in 0.02 s. The delay is intermittent and load-dependent, as in 43.05.

**Suspected cause:** several first executions of new executables in one launcher run (the copied launcher, the venv interpreter under `ensurepip`, then the probe), each of which macOS may assess and queue under load. The tests bound the whole run by one `FIRST_EXECUTION_TIMEOUT`. Ruled out: requirements.txt has no dependencies, so no pip download is involved.

**Implementation scope:**
1. Confirm, with `log show` for `syspolicyd`, `amfid` and XProtect, which executions are assessed and for how long.
2. Bound each first execution rather than the whole first run, for example by giving the launcher's first run an allowance per new executable, or by priming the venv interpreter separately. Keep the second-run bounds and all assertions.
3. Update TESTING.md's macOS section.

**Acceptance criteria:** The three provider fresh-launcher tests pass under comparable load, or the remaining dependency on the Developer Tools exemption is documented with evidence. No assertion is weakened.

**Verification:** The three modules with timings and system log evidence, plus test_docs.

**Dependencies and boundaries:** Follows 43.05 and the 44.02 bootstrap change. Testing and launcher timing only.

<a id="todo-44-04"></a>

- [x] **44.04 — Report a slow worker barrier instead of a lost interrupt in the limits scenario**

<!-- task: {"requires": [], "after": [], "priority": 70, "unit": null, "labels": ["bug", "testing"], "aliases": ["limits-interrupt-barrier"]} -->

**Outcome:** The worker-limits interrupt scenario reports a slow fixture as slow, rather than as a lost interrupt, and passes under load.

**Observed failure (2026-10-22, during 44.03; macOS 26.6.2 arm64, CPython 3.14.5, project .venv; load average about 7 with other Codette sessions running):** both `test_provider_worker_limits_integration` tests failed in one run of six modules. Each failed in `provider_worker_limits_scenario.py` line 112 with "AssertionError: host interrupt did not propagate". The source-only variant uses no fresh launcher. Alone afterwards (load average about 4-5), the source test passed twice and the module passed (2 tests, 90.6 s). Code-only changes in 44.01-44.03 (planning, scheduling and test timeouts) don't touch this path.

**Suspected cause (from reading the fixture, not confirmed):** the `interrupt` action's helper thread calls `wait_record(worker_marker)`, which gives up after 20 seconds by raising AssertionError inside the thread. The SIGINT is then never sent. `execute_provider` returns at its 30-second worker timeout instead of raising KeyboardInterrupt, so the slow barrier is misreported as a lost interrupt.

**Cause found during 44.04 (2026-10-22), amending the suspicion above:**
- The observed failure was a dropped SIGINT, not a slow barrier. The failing run was launched in the background from a non-interactive shell (`( … &)`), which starts background commands with SIGINT ignored, and Python keeps an inherited SIG_IGN. The driver's `os.kill(os.getpid(), SIGINT)` was therefore ignored.
- Evidence:
  - the original stderr has no "fixture barrier not reached" from the helper thread;
  - `bash -c 'trap "" INT; … unittest …source_limits…'` fails identically, including the chained `killpg` EPERM, while the same command without the trap passes.
- A worker delayed past the 20-second barrier does produce the same main-thread message, misreported as a lost interrupt, so that defect is fixed as well.

**Implementation scope:**
1. Confirm by reproducing with an artificially delayed worker start.
2. Propagate a helper-thread barrier failure to the main thread, so the scenario reports "fixture barrier not reached" instead of a lost interrupt. Consider a longer barrier where a new worker interpreter starts under load (compare FIRST_EXECUTION_TIMEOUT).
3. Keep the assertion that a real host interrupt propagates.

**Acceptance criteria:**
- A delayed worker reports the barrier, not a lost interrupt.
- The module passes, and the interrupt assertion is unchanged.

**Verification:** test_provider_worker_limits_integration, plus a reproduction with a delayed worker.

**Dependencies and boundaries:** Test fixture only. Found during 44.03.

<a id="todo-44-05"></a>

- [x] **44.05 — Prevent starvation and inconsistent classification in scheduling balance**

<!-- task: {"requires": [], "after": ["44.02"], "priority": 40, "unit": null, "labels": ["bug", "planning", "plymux-adoption"], "aliases": ["balance-fixes"]} -->

**Outcome:** The scheduling policy's balancing cannot starve an eligible category, classifies a joint unit the same way throughout its execution, and never writes a window that a later read rejects.

**Reported by the Plymux architect (2026-10-22), confirmed against 44.02's code:**
1. **Starvation with a short window.** Three equally weighted categories with `window = 1` produce A, B, A, B… and exclude C indefinitely while A and B stay eligible. The cause is that ties in count ÷ weight are broken by declaration order, and a window shorter than the total weight cannot represent the target shares.
2. **Joint units change category midway.** The forecast classifies a unit by the labels of its pending members (`pending_units()`), while `done` classifies it by all members. After one member completes, the unit can move category in the forecast and then credit a different category on completion.
3. **The default window can exceed the storage limit.** The default is 4 × total weight, and weights go up to 1000, so it can reach thousands. Stored windows longer than 1000 entries are read as invalid, so balancing silently resets, with a warning.

**Implementation scope:**
1. Break ties between categories by least recent completion within the window (never completed counts as oldest), then declaration order.
2. Require `window ≥ total weight` when a window is given. Refuse a total weight above the storage limit. Cap the default window at that limit. The configuration and stored-window checks use one constant.
3. Classify a unit by all of its members' labels, through one helper shared by the forecast and `done`. A unit's priority keeps its existing pending-members rule.
4. Update SCHEDULING-POLICY.md and the CHANGELOG.

**Acceptance criteria:**
- Three equal categories with the smallest allowed window give every eligible category a turn, over repeated real completions and in the forecast.
- A joint unit whose members carry different labels keeps one category before, during and after member-by-member completion, and that category is the one credited.
- A large total weight with the default window never stores more than the limit, and a later read stays `retained`.
- Configurations with `window` below the total weight, or with a total weight above the limit, are refused with clear messages.
- Existing 44.01/44.02 tests still pass. Stored windows from 44.02 remain valid.

**Verification:** test_scheduling_policy (new regression tests for each case), test_release_order, test_docs and `check --generated --strict-evidence`.

**Dependencies and boundaries:** After 44.02. No storage format change.

<a id="todo-44-06"></a>

- [x] **44.06 — Rank expired deferrals within their band and release, not above them**

<!-- task: {"requires": [], "after": ["44.05"], "priority": 40, "unit": null, "labels": ["planning", "plymux-adoption"], "aliases": ["reconsider-in-slice"]} -->

**Outcome:** An expired deferral regains its normal place in the forecast instead of outranking more important or earlier-release work. Expiry restores consideration; it does not confer urgency.

**Reported by the Plymux architect (2026-10-22):** with a scheduling policy, an expired deferral outranks urgent repairs, because the forecast ranks "reconsider now" right after the active unit and before bands (44.02) and release order (44.01). An expired deferral in the "later" band therefore goes ahead of urgent work. With release order on, an expired v1.3 task goes ahead of all v0.2 work. This is documented behavior, but the policy design is wrong once bands and releases exist.

**Implementation scope:**
1. Rank by: active unit, band, release, expired deferrals, category balance, priority, catalogue position. An expired deferral is still preferred within its own band and release, so it stays prominent enough to be decided soon.
2. Projects without bands or release order keep exactly today's order: active unit, expired deferrals, priority, catalogue position.
3. `decided_by` follows the new order. Update SCHEDULING-POLICY.md, RELEASE-ORDER.md, FORMAT.md and the CHANGELOG.

**Acceptance criteria:**
- With bands, an expired deferral in a lower band follows urgent-band work, and precedes same-band work of better priority.
- With release order, an expired deferral in a later release follows earlier-release work.
- Unconfigured forecasts are unchanged, including an expired deferral ahead of better priority.
- The active unit still comes first.

**Verification:** test_scheduling_policy, test_release_order, test_deferrals, test_date_deferrals, the test_docs link test and `check --generated --strict-evidence`.

**Dependencies and boundaries:** After 44.05. Only the rank order changes; eligibility and deferral state do not.

<a id="todo-44-07"></a>

- [x] **44.07 — Allow first-run scan time in the fresh-launcher notes, rejection and lifecycle scenarios**

<!-- task: {"requires": [], "after": [], "priority": 150, "unit": null, "labels": ["macos", "testing"]} -->

**Outcome:** The fresh-launcher scenarios for notes, rejection and the planning lifecycle allow a new executable's first-run scan, so they pass on macOS without load-dependent timeouts.

**Observed failure:** These tests error with `subprocess.TimeoutExpired` on the first command of a freshly copied source wrapper or new venv: `init` timed out after 90 s, and `--version` or `--help` after 120 s.
- `test_notes_integration.NotesIntegrationTests.test_fresh_wrapper_note_workflow_and_venv_reuse`
- `test_rejected_integration.RejectedInstallationTests.test_connected_rejection_from_fresh_and_reused_launcher`
- `test_planning_lifecycle_integration.PlanningLifecycleInstallationTests.test_connected_lifecycle_from_fresh_and_reused_launcher`

They also fail at d61e1f6 without any 45.03 change, and when run in isolation. A fresh wrapper's first `./queuetie --version` took 218 s of wall time but only 0.19 s of CPU; the second took 0.17 s. That points to macOS first-execution assessment, as diagnosed in 44.02 and 44.03.

**Implementation scope:** Use `scripts/release_support.first_executions_timeout` or `FIRST_LAUNCH_TIMEOUT` for each newly created executable's first run in `notes_scenario.py`, `rejected_authoring_scenario.py` and `planning_lifecycle_scenario.py`, and wherever else these tests launch a fresh wrapper or installed entry point. Keep the ordinary timeouts for warm commands.

**Acceptance criteria:** The three tests pass in isolation on macOS when the first-run scan is slow. Real hangs are still bounded and reported.

**Verification:** Run the three modules. A real stall must still fail within the stated allowance.

**Dependencies and boundaries:** Test infrastructure only. Product behaviour does not change. Found while verifying 45.03.

<a id="todo-44-08"></a>

- [x] **44.08 — Allow first-run scan time in the remaining fresh-launcher installation tests**

<!-- task: {"requires": [], "after": [], "priority": 150, "unit": null, "labels": ["macos", "testing"]} -->

**Outcome:** The remaining fresh-launcher installation tests allow for a new executable's first-run scan, so they pass on macOS without timeouts that depend on host load.

**Observed failure:** 44.07 gave three modules the first-run allowance. Tests in other modules still error with `subprocess.TimeoutExpired` on a fresh wrapper's first command (`--version` after 90–120 s, or `init` after 60 s):
- `test_model_publication_integration.ModelPublicationIntegrationTests.test_fresh_wrapper_model_publication`
- `test_model_stale_publication_integration.ModelStalePublicationIntegrationTests.test_fresh_reused_wrapper_stale_publication`
- `test_sequence_transfer_composition_integration.TransferCompositionInstallationTests.test_fresh_and_reused_launcher_composition_scenario`
- `test_sequence_transfer_graph_integration.TransferGraphInstallationTests.test_fresh_and_reused_launcher_graph_scenario`
- `test_sequence_move_integration.MoveInstallationTests.test_fresh_and_reused_launcher_move_scenario`
- `test_unplanned_lifecycle_integration.UnplannedLifecycleInstallationTests.test_connected_lifecycle_from_fresh_and_reused_launcher`
- `test_unplanned_commitment_integration`, `test_unplanned_capture_integration`, `test_sequence_transfer_integration` and `test_disposition_publication` (fresh-wrapper tests); these passed on a rerun.

The first six still timed out when run alone. Two were rerun on unmodified HEAD c4fe679 and timed out the same way there. This is the macOS first-execution assessment diagnosed in 44.02, 44.03 and 44.07.

**Implementation scope:** Use `FIRST_LAUNCH_TIMEOUT` or `first_executions_timeout` for each newly created executable's first run in these modules' scenarios and support code, including the graph launcher helper they share. Keep the ordinary timeouts for warm commands.

**Acceptance criteria:** Each listed test passes in isolation on macOS when the first-run scan is slow. A real stall still fails within the stated allowance.

**Verification:** Run the listed modules alone and under load.

**Dependencies and boundaries:** Test infrastructure only; product behaviour does not change. Found while verifying 46.05.

<a id="todo-44-09"></a>

- [x] **44.09 — Allow first-run scan time in every installation test**

<!-- task: {"requires": [], "after": ["44.08"], "priority": 160, "unit": null, "labels": ["macos", "testing"]} -->

**Outcome:** Every remaining installation test that runs a fresh launcher, a new venv or an installed entry point allows for macOS's first-run scan, so none of them times out because of host load.

**Observed problem:** 44.07 and 44.08 added the first-execution allowance (`FIRST_LAUNCH_TIMEOUT`, `first_executions_timeout`) module by module, as each module timed out. About 45 other modules that copy sources or create a venv still bound those first runs with fixed 60–120 s timeouts. Examples: the claims, labels, milestone, roadmap, scope-history, Python API, Python bulk and sequence-size installation modules; the provider admin, conformance, discovery, entry-point, file-location, invocation, registry, resolution and trust integration modules; the model checks, CLI contract, documentation, presentation, resolved-inspection and validation modules; and the disposition inspection, scheduling and storage modules. To list them, search `tests/` for `copy_sources` without `FIRST_LAUNCH_TIMEOUT`. They will time out the same way under load.

**Implementation scope:** Prefer a shared mechanism to more per-module edits. For example, a `release_support` helper that runs a command and grants the allowance on the first execution of each new executable it has not run before. Otherwise apply the 44.08 pattern to each remaining module and its scenario runner. Warm runs keep their short bounds.

**Acceptance criteria:** No installation module bounds a first execution of a new executable by less than its allowance; a search finds no such call. Real stalls still fail within the allowance.

**Verification:** Run the affected integration modules. Release-scope modules can run at the next release checkpoint.

**Dependencies and boundaries:** After 44.08. Test infrastructure only.

<a id="todo-44-10"></a>

- [x] **44.10 — Exclude unavailable model requests from plans**

<!-- task: {"requires": [], "after": [], "priority": 105, "unit": null, "labels": ["planning"]} -->

`plan` ranks work without knowing whether an executor can run a task's model request. When a model is out of capacity, a runner has no way to ask for the best work it can actually run, so it either stalls on the top recommendation or filters results itself and loses the ranking.

Add a repeatable `plan --exclude-model PROVIDER SPEC` to `plan`, `plan --next`, `plan --id` and `plan --ready`, plus the matching Python API argument. The caller supplies exact stored provider and specification pairs; queuetie never decides availability, interprets specifications or stores the filter.

Acceptance:
- A unit with an unfinished member whose request matches exactly is left out of the forecast and ready list. Units without a matching request, including those that delegate the choice, are unaffected.
- Excluded units stay pending and keep their dependants blocked, including in later forecast rows.
- The current selection is still reported even when its unit is excluded, and `select` is unaffected.
- JSON reports the exclusions, so an empty result cannot be mistaken for finished work. `plan --id` exits 3 when only excluded or otherwise unavailable work remains.
- Without the option, output is unchanged. `next` is unchanged, because it refuses to skip ahead by design.

<a id="todo-44-11"></a>

- [x] **44.11 — Repair routine failures on CPython 3.14 in release tools and provider checks**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["testing"]} -->

Twelve tests fail on macOS CPython 3.14.5 when run from a Claude Code session, on clean 4311ed3 and whether or not PYTHONPATH is set: nine in test_release_tools (seven KeyError on `suite_report_sha256`, two "fixture module never entered its test"), and one each in test_provider_resolution (`add --model-provider example` refused with model_validation_failed), test_model_integration_gate (startup probe not passing) and test_unplanned_capture_cli. 07.01 passed all cases on 2026-10-30 with CPython 3.11 and 3.12, so the cause may be the Python version or this environment; that has not been established.

Acceptance: establish the cause and either repair the tests or code, or document the environment they require, with the routine scope passing.

<a id="todo-44-12"></a>

- [x] **44.12 — Discover providers when installed metadata is symlinked within the interpreter**

<!-- task: {"requires": [], "after": [], "priority": 90, "unit": null, "labels": ["bug", "providers"]} -->

**Outcome:** Provider discovery and model validation work under a Homebrew Python, whose installed `dist-info` metadata files are symlinks into the interpreter's Cellar keg, without following symlinks that leave the interpreter's installation.

**Observed failure:** On 2026-11-28 at HEAD e5af59d (macOS 26.6.2, Homebrew CPython 3.14.5), found during the G48.1 integration run. Also failing at 24c3e03, before that session's work, so not a regression from Group 48.
- **Symptom:** `queuetie model describe --provider claude --spec claude-opus-4-6`, run from a temporary directory with `/opt/homebrew/opt/python@3.14/bin/python3.14`, reports `status: plugin_error`, `reason: provider_discovery_failed`, diagnostic `discovery_incomplete`. Every bundled provider is affected (`providers list` shows `discovery_incomplete` for claude, codex, deepseek, grok and kimi).
- **Report detail:** `providers list --json` reports `installed_complete: false`, with `installed_issues` of `metadata_unavailable` for `/opt/homebrew/lib/python3.14/site-packages/pip-26.1.1.dist-info` and `wheel-0.47.0.dist-info`.
- **Why:** Homebrew stores those directories' `METADATA`, `entry_points.txt`, `WHEEL`, `INSTALLER` and `REQUESTED` as relative symlinks to `../../../../Cellar/python@3.14/3.14.5/lib/python3.14/site-packages/...`. `provider_entry_points._read_metadata` opens metadata with `O_NOFOLLOW` (line ~188), so each symlink fails with `OSError`. That becomes `metadata_unavailable`, installed discovery is marked incomplete, and the registry fails closed with `discovery_incomplete`, even for bundled providers.
- **Failing tests:** in the G48.1 integration-scope run under Homebrew `python3.14` (4,597 tests, 36 problems), 33 failures have this cause, all with `provider_discovery_failed`:
  - test_model_authoring (24);
  - test_codex_provider_integration and test_codex_effort_cli (3);
  - test_claude_provider_integration (2);
  - test_model_authoring_integration, test_model_inspection, test_provider_resolution (`add --model-provider example` refused) and test_unplanned_capture_cli (1 each).
  These modules pass in full under `/Users/nate/project/codette/.venv/bin/python3`, whose site-packages hold no symlinked metadata. Rerun there with the startup-probe module of 44.13, all nine modules passed (199 tests). This is also the cause of two of the failures 44.11 could not reproduce.

**Implementation scope:**
- Follow a symlinked installed-metadata file only when it resolves to a regular file inside the realpath of the interpreter's own installation (`sys.prefix`/`sys.base_prefix` and the site directory's real location), checked race-safely like today's reads. Keep refusing symlinks that leave it, other non-regular files and oversized metadata.
- Decide whether an incomplete installed scan should still block selecting a bundled provider that no installed registration could replace. Record that decision in [provider discovery](docs/DISCOVERY.md) or the provider administration docs.
- Report the symlink handling in `installed_issues` and provenance so the behavior is visible.

**Acceptance:**
- Under a Homebrew-shaped `site-packages` (a fixture with relative symlinks into a sibling "Cellar" directory under the same prefix), installed discovery is complete and `model describe --provider claude` is `valid`.
- A symlink pointing outside the installation is still refused with a clear issue.
- The four tests above pass on Homebrew Python 3.14.

**Verification:** New tests in the provider entry-point and discovery modules, plus `test_claude_provider_integration`, `test_codex_effort_cli`, `test_codex_provider_integration`, the other provider integration modules and `test_contract`.

**Boundaries:** No change to the trust model for project or user provider directories, and no following of symlinks outside the interpreter installation.

<a id="todo-44-13"></a>

- [x] **44.13 — Accept Homebrew's canonical interpreter path in the model integration startup probe**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["bug", "testing"]} -->

**Outcome:** The model integration startup probe accepts a child interpreter that reports the same executable through a different path, so Homebrew's Python passes it.

**Observed failure:** On 2026-11-28 at HEAD e5af59d, under `/opt/homebrew/opt/python@3.14/bin/python3.14` (macOS 26.6.2), `test_model_integration_gate.ModelIntegrationAdmissionTests.test_startup_probe_executes_normal_child_and_cleans_up` fails with `passed: False`. The child loaded the expected `sitecustomize` hook and set the probe, but reported `executable: /opt/homebrew/Cellar/python@3.14/3.14.5/bin/python3.14`. `scripts/check_model_integration.py` `startup_check` requires `data['executable'] == sys.executable` as an exact string (around line 203), and the test asserts the same. Homebrew's `sitecustomize` canonicalizes the child's `sys.executable` to its Cellar path. The module passes under a venv (19 tests OK). This is the third failure 44.11 could not reproduce.

**Implementation scope:** Compare interpreter identity by `os.path.realpath` (or same file by `os.stat` device and inode) in `startup_check` and the test, keeping the hook and probe checks exact.

**Acceptance:** The startup probe passes under Homebrew Python 3.14 and a venv, and still fails when the hook is shadowed.

**Verification:** `test_model_integration_gate` under both interpreters.

**Boundaries:** No change to the shadowing guard itself.

<a id="todo-44-14"></a>

- [x] **44.14 — Run the source-mode model CLI integration without the build backend**

<!-- task: {"requires": [], "after": [], "priority": 125, "unit": null, "labels": ["testing"]} -->

**Outcome:** The integration-tier `test_model_cli_workflow_integration` either runs its source-mode workflow without the build backend, or its build-dependency requirement is documented with the integration scope.

**Observed failure:** On 2026-11-28 at HEAD e5af59d, in the G48.1 integration-scope run (Homebrew CPython 3.14.5, `wheel` present, no `setuptools`), `ModelCLIWorkflowSourceEvidenceTests.setUpClass` errors and `ModelCLIWorkflowWrapperTests.test_fresh_wrapper_reuses_environment_and_runs_identical_workflow` fails. Both report `status: setup_error` with "Missing prerequisite module: setuptools" from the platform preflight. This happens even for source mode, which builds no package. 44.11 made the routine-tier release-tool fixtures independent of the build backend and documented which tiers need requirements-dev.txt; this integration-tier harness was not covered.

**Implementation scope:** Make the source-mode run skip the build-dependency probe, as 44.11 did for fixture rows, while the wrapper mode keeps requiring it or is documented as needing requirements-dev.txt. Alternatively, document that the integration scope needs requirements-dev.txt in docs/TESTING.md.

**Acceptance:** The integration scope's outcome without setuptools is either passing or documented and explained, with the real platform preflight unchanged.

**Verification:** `test_model_cli_workflow_integration` with and without setuptools; `test_test_scopes`.

<a id="todo-44-15"></a>

- [ ] **44.15 — Restore archived references through container renames**

<!-- task: {"requires": [], "after": [], "priority": 200, "unit": null, "labels": ["container-renames", "lifecycle"]} -->

**Outcome:** Restoring an archived task whose definition names a release (later also a milestone or sequence) that was renamed natively after the removal brings the task back with its typed references naming the current container.

**Found in 47.04 (2026-11-28):** A native rename rewrites live references only. Archived definitions in `removed` are retained records: validation requires each live removal archive to equal its lifecycle history ("live removal archive differs from its history", `lifecycle_state.py`). Restoring such a task re-inserts the archived block unchanged (`removal.py`), and its `release:OLD:...` reference then fails with `unknown_identity`, so the restore is refused. There is no way to edit the archive first. Read from the code, not executed end to end.

**Implementation scope:**
- At restore, map typed references in the restored block through the `renamed` scope-history events recorded after the removal (`scope_history.lineage`). Only names that no longer exist are mapped, and a name reused by another container is not remapped silently.
- Show the mapping in the restore preview.
- Leave archives and ledgers unchanged.

**Acceptance:**
- Remove a task that references `release:v1:acceptance`, rename v1 to v2, then restore the task: it references `release:v2:acceptance`, and the preview shows the mapping.
- A reference whose name was reused is refused with a clear reason.
- `check --generated --strict-evidence` passes.

**Verification:** New tests in `test_container_renames` and the lifecycle and restore tests.

**Boundaries:** No change to archive or ledger records.

## 45 — Tasks

<a id="todo-45-01"></a>

- [x] **45.01 — Expose cheap project revision checks and causal change reports**

<!-- task: {"requires": [], "after": [], "priority": 90, "unit": null, "labels": ["api", "refresh", "tui"]} -->

**Outcome:** Clients can cheaply detect project changes and consume bounded change information without parsing tracker files or rebuilding/diffing full snapshots.

**Observed gap:** Project exposes capture/refresh but no cheap conditional capture or changes-since operation. A native note changes the captured revision while Snapshot.compare returns no changes; the latter compares definitions rather than complete lifecycle/history changes. Scope-history reports cover delivery membership rather than all fields, notes and selection.

**Implementation scope:** Add a read-only opaque revision probe/conditional refresh and bounded change reports to supported Python and CLI JSON. Retain known changed task/field identities and invalidated query scopes; distinguish precise changes from unknown/reset/coalesced invalidation. Cover native writes, external edits, Git/day/lease changes, root/policy changes and interrupted publication without inventing history.

**Acceptance criteria:** Unchanged projects do not require full catalogue reconstruction. Known field changes reach the corresponding dependent view/cells; notes, selection, scheduling and acceptance changes cannot disappear. Unknown changes explicitly request scoped recapture. No raw client-side file watching or snapshot-diff substitute is required.

**Verification:** Focused read-only API/CLI parity, unchanged-cost, bounded-result and concurrent-writer tests. Required for queuetie-tui 02.03 and 06.02; its 01.04 rendering contract forbids discarding known changes and rediscovering them via frame/model diffs.

**Evidence and boundaries:** Audited Queuetie commit 48da5856513bf531e956288ae545c5178fc05fbd through its supported API-v1 and CLI JSON. Reproduce with queuetie-tui/prototypes/api_boundary_probe.py; current output is /tmp/queuetie-tui/verification/01.01-ezylle9c/api-boundary.json. Keep the client out of tracker internals. This new work belongs to its own group so completed G28.1 acceptance remains historical and unchanged.

<a id="todo-45-02"></a>

- [x] **45.02 — Provide native previews for selection and deferral changes**

<!-- task: {"requires": [], "after": [], "priority": 110, "unit": null, "labels": ["api", "authoring", "tui"]} -->

**Outcome:** Clients can review select, defer and undefer consequences natively before applying a revision-bound action.

**Observed gap:** Project.command for select, defer and undefer with dry_run=True returns invalid_arguments: "this native command has no preview mode", publication not-started and recovery none. The captured project revision remains unchanged. The Python facade already supports generic expected_revision, but these native previews are missing.

**Implementation scope:** Expose side-effect-free previews through API and CLI JSON, including selection changes, deferral lifetime/expiry and recommendation effects, with the token needed for reviewed application. Preserve native refusals; do not implement preview by writing and rolling back.

**Acceptance criteria:** Preview creates no state or missing lock. Applying the reviewed generation rechecks stale state and relevant time assumptions. Selection clearing, date/commit waits, blocked work and claims retain native semantics.

**Verification:** Focused preview/apply/cancel/stale parity scenarios. Requested for queuetie-tui 03.02 and its uniformly reviewed authoring actions; existing add/edit/note/done workflows can proceed independently. The client must not fabricate native preview consequences.

**Evidence and boundaries:** Audited Queuetie commit 48da5856513bf531e956288ae545c5178fc05fbd through its supported API-v1 and CLI JSON. Reproduce with queuetie-tui/prototypes/api_boundary_probe.py; current output is /tmp/queuetie-tui/verification/01.01-ezylle9c/api-boundary.json. Keep the client out of tracker internals. This new work belongs to its own group so completed G28.1 acceptance remains historical and unchanged.

<a id="todo-45-03"></a>

- [x] **45.03 — Expose uniform reviewed revision tokens for ordinary CLI mutations**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["api", "ssh", "tui"]} -->

**Outcome:** CLI-JSON clients, including SSH clients, can apply ordinary task mutations against the exact generation they reviewed.

**Observed gap:** Project.command supports generic expected_revision and correctly refuses stale edits. CLI edit 01.01 --priority 8 --expected-revision TOKEN --json exits 2 with "--gate, --convert-gate, --ownership and --expected-revision require --milestone". The public probe uses a real facade preview token and verifies that the refused command leaves priority unchanged.

**Implementation scope:** Expose a documented generic CLI preview/review/apply revision contract for ordinary task changes, notes, completion and advisory-state actions where supported. Distinguish whole-generation tokens from specialized acceptance/transfer tokens. Reuse native writer admission and publication/recovery reporting.

**Acceptance criteria:** Valid reviews apply to that generation only; a concurrent writer produces an explicit stale refusal before publication. Keep multiline content, cancellation, exact retries and uncertain transport outcomes under native semantics. Clients need neither private remote shims nor raw-file locks.

**Verification:** Connected CLI preview/apply/stale scenarios with a concurrent writer and facade parity; preserve existing specialized token behavior. Required by the direct CLI-over-SSH path in queuetie-tui 06.03. Local API authoring can already use generic expected_revision.

**Evidence and boundaries:** Audited Queuetie commit 48da5856513bf531e956288ae545c5178fc05fbd through its supported API-v1 and CLI JSON. Reproduce with queuetie-tui/prototypes/api_boundary_probe.py; current output is /tmp/queuetie-tui/verification/01.01-ezylle9c/api-boundary.json. Keep the client out of tracker internals. This new work belongs to its own group so completed G28.1 acceptance remains historical and unchanged.

<a id="todo-45-04"></a>

- [x] **45.04 — Expose opt-in claim-aware lifecycle admission for API and CLI clients**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "labels": ["api", "authoring", "claims", "web"]} -->

**Outcome:** Browser and terminal clients can opt into native claim-aware lifecycle actions, with identical supported API and CLI refusal semantics, without imposing client-side scheduling rules.

**Observed gap:** At core HEAD 48da5856513bf531e956288ae545c5178fc05fbd and the API-v1 core wheel from 6b5d0edaada80f1ebb49f56fa9d9aca37d17cfab, create a planned task, claim it as agent.alpha for 1h, then select/defer/done it without a claimant. All succeed; completion ends the other claimant's lease. Current CLAIMS.md documents these legacy semantics. There is no supported opt-in lifecycle guard exposed by select/defer/done help. queuetie-web 03.02 requires native refusals for claimed work while matching CLI behavior, so the client cannot meet that acceptance with the present contract. This is a missing capability, not a request to silently change legacy defaults.

**Implementation scope:** Define and implement explicit claim-aware admission for task selection, deferral/undefer and completion (and document note policy), exposed through API v1 and CLI JSON. Preserve existing unguarded callers. Under the native writer lock, reject another live claimant and revalidate the exact joint unit, scope, lease/expiry, disposition and expected revision. Provide typed reason/publication/recovery and lease context. Keep claiming/handoff explicit; never acquire/take over as a hidden side effect. Specify any same-claimant and expired-lease policy publicly.

**Acceptance:** The opt-in path refuses incompatible live claims before publication with no file changes; API and CLI match. Compatible actions retain gate, joint-unit, disposition and evidence rules. A claim established or renewed between review and apply cannot be overwritten. Claim names remain cooperative tokens, not authentication.

**Verification:** API/CLI parity with active, expired, same/other claimant and joint-unit fixtures, independent claim writer races, native expected-revision guards, and compatibility of default behavior. Observed on macOS arm64/Python 3.14.5. Reproduction receipts are /tmp/queuetie-web-03.02/claim-boundary-current.json and claim-boundary-probe.json, retained with the web task's ledgislate evidence. This is a prerequisite to full queuetie-web 03.02 acceptance; the browser may deliver unclaimed-work actions and disclose the unavailable claimed-work capability meanwhile.

**Boundaries:** Native core contract and validators own this behavior. Do not implement it by inspecting tracker internals in a UI, simulating mutations, or taking/releasing hidden temporary claims. Do not rewrite historical Group 36 acceptance.

## 46 — Tasks

<a id="todo-46-01"></a>

- [x] **46.01 — Keep previews compact by default, with detail on request**

<!-- task: {"requires": [], "after": [], "priority": 80, "unit": null, "labels": ["api", "bulk", "performance", "plymux-adoption"]} -->

**Outcome:** A preview of a small change produces a compact report that is complete for review, at a cost proportional to the change rather than to the project.

**Observed problem:** The Plymux architect (Queuetie 6b5d0ed; about 1,500 records, 105 milestones, 13 releases) previewed a bulk proposal changing one task's description:
- a 4,492-byte request took 68 s to preview and 5.5 s for `to_dict()`;
- the result was 36.19 MB, against an 865-byte catalogue diff;
- 26.72 MB was the expanded `references` field, 5.34 MB the full resulting catalogue, and 2.05 MB of `effects` appeared twice.

Source check:
- `preview.describe` sets `references` by running `inspect()` on every typed reference in the project whenever any exist, even when `reference_changes` is empty;
- bulk previews carry the whole catalogue;
- `BulkPreview.to_dict()` copies `effects` beside `data`.

Measurement record: /tmp/queuetie-research02-preview-diagnostic.json.

**Implementation scope:** By default, report every change without the bulk:
- the catalogue diff;
- changed fields, eligibility, dependency, milestone and release changes;
- `reference_changes` and the references of changed owners only;
- required, missing and unexpected actions;
- the token.

Detailed expansion (unchanged references, the full resulting catalogue, detailed effects) is available on explicit request through the API and CLI. Never compute the expansion and discard it. Remove the `effects` duplication. Applying a reviewed proposal checks its token and required decisions without rebuilding the human-facing explanation. Document the compact and detailed forms and the compatibility of existing fields.

**Acceptance criteria:**
- On a Plymux-scale fixture, a one-description preview is bounded in size (kilobytes, not megabytes) and in time relative to a capture.
- Every change that the full report would show is still identifiable from the compact one.
- Requested expansion reproduces the current detail.
- Apply semantics, revision checks and recovery are unchanged.

**Verification:** Size and time measurements before and after on the scale fixture. Tests that compact and detailed previews agree on every change, that expansion runs only when requested, and that bulk and individual preview and apply still work.

**Dependencies and boundaries:** Separate from the earlier task-state.json size work. Do not weaken validation.

<a id="todo-46-02"></a>

- [x] **46.02 — Create planned, unplanned and rejected items in one bulk proposal**

<!-- task: {"requires": [], "after": [], "priority": 85, "unit": null, "labels": ["bulk", "planning", "plymux-adoption"]} -->

**Outcome:** One atomic bulk proposal can create planned, unplanned and rejected items together, each with its own reason and resolution, without ever publishing off-plan items as planned.

**Observed problem:** Single-item `add` supports `--disposition unplanned|rejected`, reasons and rejection resolutions. Bulk create does not accept those fields (`bulk_requests.py:94`, `bulk.py:348`). The delivery/planning companion only withdraws existing planned tasks, so the workaround needs separate publications and temporarily introduces executable work. The Plymux architect therefore added 19 unplanned and 4 rejected items one at a time (14 minutes).

Their batch: /tmp/plymux-research-02-update/new-items.json, with its sequential runner add-items.py. Reproduce on a disposable checkout where those IDs don't exist.

**Implementation scope:**
- Accept disposition, reason and resolution fields (resolution targets and evidence notes or messages) per created item in bulk requests.
- Reuse the single-item off-plan creation validation and limits.
- Support allocated identities, the revision-bound preview, request-key exact retry and interrupted-publication recovery through the existing bulk machinery.
- Record planning events as native single-item creation does.
- Document the request shape and Python and CLI examples.

**Acceptance criteria:**
- The architect's mixed batch applies as one publication.
- No intermediate generation exposes an off-plan item as planned.
- Results, history and planning events match the equivalent single-item creations.
- Invalid off-plan fields are refused before publication.
- Retries and recovery keep one identity per item.

**Verification:** Bulk preview, apply, retry and recovery tests for mixed dispositions, compared with single-item creation, plus the architect's batch on a scale fixture.

**Dependencies and boundaries:** Does not change gate rules: gates must remain planned.

<a id="todo-46-03"></a>

- [x] **46.03 — Profile and remove redundant work from small mutations at Plymux scale**

<!-- task: {"requires": [], "after": ["46.01"], "priority": 95, "unit": null, "labels": ["performance", "plymux-adoption"]} -->

**Outcome:** Small native mutations on a Plymux-scale tracker take seconds, not tens of seconds, with redundant work removed rather than validation weakened.

**Observed problem:** Adding 19 unplanned and 4 rejected items sequentially through the CLI took 34–49 s each (median 37.5 s) under host load on Plymux (Queuetie 6b5d0ed, about 1,500 records). The architect found work worth profiling:
- off-plan creation prepares its candidate repeatedly, including through its immediate recovery path;
- the creation builder renders TODO and discards it, and publication renders it again;
- bulk apply prepares the proposal and builds full preview reports repeatedly, including during publication and recovery;
- the bulk result renders generated views again to decide staleness.

The 45.02/45.03 `--dry-run` path also captures one extra generation to report `generation_revision`. Paths: unplanned_creation.py, bulk_publication.py, operations.py.

**Implementation scope:**
- Build a Plymux-scale benchmark fixture, extending journal_scale_fixture.
- Time parsing, validation, planning, report building, rendering and filesystem publication separately for add, edit, note, done, off-plan add and bulk apply.
- Within one unchanged generation, reuse validated preparation, rendered views and generated bytes.
- Keep revision checks, journal validation, scope history and interrupted-publication recovery intact.
- Record the measurements in the docs.

**Acceptance criteria:**
- Measured per-phase costs before and after.
- A small mutation on the fixture meets a documented time budget, enforced by a scale test with headroom.
- Every native mutation and recovery test still passes.

**Verification:** The benchmark before and after, the scale budget test, and the existing completion, creation, bulk and recovery suites.

**Dependencies and boundaries:** Do 46.01 first: compact previews remove the largest bulk cost. No caching across generations, and no relaxed validation.

<a id="todo-46-04"></a>

- [x] **46.04 — Report progress phases of long operations on request**

<!-- task: {"requires": [], "after": ["46.03"], "priority": 120, "unit": null, "labels": ["api", "cli", "plymux-adoption"]} -->

**Outcome:** Long operations report their progress in a machine-readable form, so a slow command can be told apart from a stalled one.

**Observed problem:** The Plymux architect found that commands print nothing until they finish, so a 40-second mutation looked like a hang.

**Implementation scope:**
- An opt-in progress stream, such as `--progress`, writing one JSON object per phase to stderr. The phases are validation, report building, authoritative publication and generated-view publication, using the boundaries found in 46.03.
- An equivalent callback or event option in the Python API.
- The final JSON response stays unchanged.
- Without the option, output is unchanged.

**Acceptance criteria:**
- Mutations and bulk apply emit ordered phase events with timings when asked.
- stdout JSON is byte-identical with and without the option.
- Errors still produce the normal failure envelope.

**Verification:** CLI and API tests for event order and content, unchanged stdout, and behaviour on error and interruption.

**Dependencies and boundaries:** After 46.03, whose profiling defines the phases. Lower priority once mutations are fast.

<a id="todo-46-05"></a>

- [x] **46.05 — Encode and render task state once per publication**

<!-- task: {"requires": [], "after": ["46.03"], "priority": 110, "unit": null, "labels": ["performance", "plymux-adoption", "state-storage"]} -->

**Outcome:** A small mutation encodes and renders task state once per publication, so its cost approaches a capture's.

**Observed cost:** After 46.03 (docs/PERFORMANCE.md), on a copy of Plymux's tracker, done takes about 7.8 captures and an off-plan add about 8.8. Profiles show the remaining time in work done more than once per publication:
- The whole compact task state is encoded for the intent receipt, again for the final state, and again when scope history records its event (up to 11 profiled seconds for done).
- Scope history decodes the proposed state text that its caller has just encoded.
- The roadmap view is rendered on every publication (about 4 profiled seconds).
- Off-plan creation validates its pending state as a separate tracker.

**Implementation scope:** Encode the final state once per publication, for example by letting scope history record into the caller's state object before encoding. Avoid decoding text the caller already holds as an object. Measure whether the roadmap view can be rendered once and reused across the intent and final publication. Keep receipt-first ordering, recovery and byte-identical outputs.

**Acceptance criteria:** Measured per-phase reductions on the Plymux copy. Tighter budgets in tests/test_mutation_budgets.py. Every publication, recovery and state-storage test still passes, with identical published bytes.

**Verification:** build/46.03 benchmark and phase scripts before and after; the mutation budget test; the state-storage, completion, creation, bulk and transfer suites.

**Dependencies and boundaries:** Follows 46.03. Storage format and recovery semantics must not change.

## 47 — Tasks

<a id="todo-47-01"></a>

- [x] **47.01 — Report declaration order changes that alter selection in compare**

<!-- task: {"requires": [], "after": [], "priority": 40, "unit": null, "labels": ["bug", "comparison"]} -->

**Outcome:** `compare` reports every catalogue difference that changes strict `next` or the advisory forecast, so it never calls two catalogues equivalent when they would select different work.

**Observed failure:** On 2026-11-27 (HEAD 24c3e03, macOS 26.6.2, CPython 3.14.5), a scratch project declared sequence `release-v2` (member 01.01) before `release-v1` (member 02.01), and `next` returned 01.01. A copy of TASKS.md with only the two sequence declaration blocks swapped gave `queuetie compare moved.md --json` exit 0 with no `*_changes` or `only_*` entries. After installing that copy and running `sync`, `next` returned 02.01. `compare_catalogues` documents "Sequence declaration order and JSON object-key order are not" meaningful, yet `selection.ordered_ids` walks `tracker.sequences` in declaration order. Releases are compared per name in sorted order (`comparison.py`), so release declaration order is likewise unreported, although it ranks the forecast under `[planning] order = "release"` ([release order](docs/RELEASE-ORDER.md)); this part was read from the code, not executed. Context: a Plymux user reordered release and sequence blocks in TASKS.md by hand; neither a line-level check nor `compare` would show that the reorder changes selection.

**Implementation scope:** Report sequence declaration order changes, and release declaration order changes, as explicit `compare` differences with the local and incoming order, and exit 1 as for other differences. Check whether any other catalogue declaration order feeds selection or ranking and treat it the same way. JSON object-key order and dependency list order stay non-meaningful. Correct the docstring and the compare documentation (docs/USAGE.md, docs/FORMAT.md where it applies). The CLI and Python API report the same result.

**Acceptance:** The reproduction above reports the sequence order change and exits 1. A release reorder is reported. Identical catalogues and changes only in JSON key or dependency order remain equivalent. Existing comparison tests pass.

**Verification:** Focused `test_comparison` and the other compare owners (`test_catalogue_snapshot`, `test_delivery_reports`, `test_contract`), plus the metadata-comparison step of the G01.1 integration gate. Record exact commands and results.

**Boundaries:** No change to `next` or forecast semantics, and no new reorder command (see 47.06). Compare is owned by Group 01; this repair is scheduled in post-release Group 47 so the accepted 0.21.0 gates (G01.1, G07.1) stay closed.

<a id="todo-47-02"></a>

- [x] **47.02 — Lead dependency cycle errors with the explicit edges**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "labels": ["diagnostics", "prerequisites"]} -->

**Outcome:** When a change would create a dependency cycle, the error names the explicit `requires` and `after` edges in the loop first and condenses each run of implicit sequence edges, so the edge to change is obvious.

**Observed failure:** On 2026-11-27, at HEAD 24c3e03 (macOS 26.6.2, CPython 3.14.5), a scratch tracker had a sequence `long` of 01.04 through 01.10. `edit 01.04 --after 01.10` exits 2 with:

`dependency cycle: 01.04 --after--> 01.10 ; 01.10 --sequence long--> 01.09 ; 01.09 --sequence long--> 01.08 ; 01.08 --sequence long--> 01.07 ; 01.07 --sequence long--> 01.06 ; 01.06 --sequence long--> 01.05 ; 01.05 --sequence long--> 01.04`

There is one explicit edge, and the message prints it no differently from the six implicit ones. JSON `details.cycle` lists each edge with its `kinds`, so a script can filter it, but the message cannot be filtered. An implementor on another project reports cycles of 30 or more edges, mostly sequence edges, usually with exactly one explicit edge, and hit three of them in one session. The message is built in `src/queuetie/tracker.py` (`raise TaskError('dependency cycle: ' ...)`), so every path that validates the graph shares it.

**Implementation scope:**
- Put the explicit edges first in the message: `requires`, `after`, and declared barrier or gate edges.
- Condense consecutive implicit edges of the same kind into one clause, such as `01.10 → 01.04 by sequence long order (6 edges)`.
- Keep `details.cycle` complete and in loop order. Add a field listing only the explicit edges if that helps scripts.
- Update the documentation of the error if any exists.

**Acceptance:**
- In the reproduction, the message names `01.04 --after--> 01.10` first and reports the sequence run as one clause.
- A cycle made only of implicit edges still reads correctly.
- `details.cycle` is unchanged.
- Exit codes and error codes are unchanged.

**Verification:**
- The tests and fixtures that match the cycle text or details: `test_sequences`, `test_workflow`, `test_hierarchy`, `test_disposition_graph`, `test_bulk_preview`, `test_sequence_transfer_graph`, `test_graph_scale`, and the Python API and sequence-transfer contract fixtures.
- `test_contract`.

**Boundaries:** Cycle detection, which edges count, and the edges stored are unchanged. Release-chain rewiring is 47.07.

<a id="todo-47-03"></a>

- [x] **47.03 — Decide rename and reorder semantics for releases, sequences and milestones**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["container-renames", "design"]} -->

**Outcome:** The decisions that native rename, reorder and release insertion (47.04–47.07) depend on are recorded with reasons before implementation, and those tasks' descriptions are updated to match.

**User report (2026-11-27):** A Plymux user renamed releases by editing their `## Release` headings in TASKS.md and running `sync`, because queuetie has no rename command. To satisfy a project rule that sequences be declared in release order, they also moved release and sequence blocks by hand and checked that no lines were lost or changed.

**Findings:** Editing TASKS.md is the documented route: [roadmap views](docs/ROADMAP-VIEWS.md) say releases are renamed or removed "by editing `TASKS.md`", [delivery reports](docs/DELIVERY-REPORTS.md) state there is no release remove or rename operation, and `tests/test_roadmap_split.py` uses that edit. It bypasses the writer lock, reviewed revisions and impact previews. Scope history records a rename at the next write as an `unattributed` removal of the old release's commitments plus an addition under the new name, so baselines and progress reports lose continuity. An accepted release's scope snapshot includes the release ID, so renaming a release whose gate is done should make its acceptance stale (read from `acceptance.py`, not executed). Typed `release:` references must be rewritten by hand. Sequences (`change_sequence` add/edit/remove) and milestones (the single-milestone editor has no rename) have the same gap. No command reorders declarations, although sequence declaration order drives strict `next` and release declaration order ranks the forecast under `order = "release"`. Related defect: 47.01 (`compare` does not report declaration order).

**Second report (2026-11-27):** An implementor on another project, working a release chain, asked for the same operations:
- `edit --release OLD --rename NEW`. Swapping two release names today takes two passes through temporary names to avoid collisions.
- `move --sequence X --before Y`, because declaration order is the scheduling tie-break and their project checks it against release order. Today they move Milestone, Sequence and Release blocks in TASKS.md by hand, then run `sync`.
- `move --release X --after G15.1`, to insert a release into a chain by rewiring the barrier edges (the first member's `after`, the release gate's `requires`) of the moved release and its new neighbours. Done as separate edits in the wrong order, this formed a dependency cycle three times.

**Already available for the chain case:** `prerequisites --request-file` stages up to 1,000 edge edits against one generation and validates the final graph once, so reversing edges publishes no intermediate cycle ([entity prerequisites](docs/ENTITY-PREREQUISITES.md#different-assignments-in-one-final-graph)). A container start barrier such as `release:v2:start --requires release:v1:acceptance` (37.01) stores the chain link once on the release instead of on each first member.

**Decisions to record:**
1. **Identity continuity.** How scope history and baselines represent a rename (for example a rename event linking the old and new names) instead of a removal plus an addition.
2. **Accepted scopes.** Whether renaming a container whose gate is accepted is refused, requires an explicit reopen, or is allowed. The release acceptance contract includes the release `id`.
3. **References.** Which references are rewritten: typed `release:`, `milestone:` and `sequence:` references, start barriers, release commitments, roadmap configuration.
4. **Set renames.** One operation renaming several containers, so names can be swapped without temporary names.
5. **Reorder.** Which declarations can be reordered, the command shape (for example `--before`/`--after` another container), and what the preview shows, including changes to strict `next` and the release-ordered forecast.
6. **Insertion.** What "insert release X after Y" rewires (declaration order, start barriers, gate prerequisites), and how it relates to `prerequisites --request-file`.
7. **Hand edits.** Whether `sync` keeps accepting hand-edited renames and reorders, and how they are reported.

**Acceptance:**
- A design document (for example `docs/CONTAINER-RENAMES.md`) answers 1–7 with reasons, and links to [roadmap views](docs/ROADMAP-VIEWS.md) and [delivery reports](docs/DELIVERY-REPORTS.md).
- 47.04–47.07 are updated with `./queuetie edit` wherever a decision changes their scope.

**Boundaries:** No implementation. 47.01 (compare) and 47.02 (cycle messages) are independent.

<a id="todo-47-04"></a>

- [x] **47.04 — Rename releases natively, including swaps**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["container-renames", "releases"]} -->

**Outcome:** One previewed, revision-checked operation renames one or several releases. It rewrites live references and views and keeps scope-history continuity, so a release no longer has to be renamed by editing its `## Release` heading and running `sync`.

**Design:** [container renames](docs/CONTAINER-RENAMES.md), sections 1–4 and 7 (47.03).

**Implementation scope:**
- **Interfaces:**
  - a new `rename` verb: `queuetie rename --release OLD=NEW [--release OLD=NEW ...] [--dry-run] [--expected-revision TOKEN]`, accepting the proposal revision or a whole-generation token;
  - a `rename` bulk request kind for `apply`/`Project.apply`, staged in order, so later operations use the new names;
  - a shared `rename_containers` callable reachable through `Project.command`.
- **Set semantics.** All pairs apply simultaneously, so swaps and rotations need no temporary names. Refuse:
  - a missing `from`;
  - an invalid or duplicate `to`;
  - a duplicate `from`;
  - a collision with a release not renamed away;
  - `from == to`.

  An exact retry reports `already_applied`.
- **Continuity.** Add a `renamed` scope-history event: one per operation, holding every pair, applied simultaneously on replay, and recorded even for empty releases. This needs a schema bump; older readers refuse it. Baseline comparisons, scope reports and change reports follow the lineage and show `renamed_from` instead of an `unattributed` removal and addition. Retained receipts and DONE.md snapshots are never rewritten.
- **References.** Rewrite in the same publication:
  - typed `release:OLD:*` references in every task's `requires`/`after`, gates and dormant unplanned, rejected and archived definitions included;
  - container start barriers;
  - `views.roadmap_filters.releases` in `queuetie.toml`, rewritten in place like the milestone editor's `ownership` line, and refused when that is not safe;
  - the generated `release-NAME.md` page, through the existing page lifecycle.

  Titles and descriptions are not rewritten.
- **Accepted scopes.** Refuse with `completed_claims`, listing `reopen_required` in the preview, when:
  - the release's gate is complete, including an unscoped historical checkbox;
  - or the rename would change another current acceptance contract.

  The rename never reopens anything. Refuse `recycled_identity` when a name recorded in an acceptance snapshot would pass to a release with a different gate.
- **Preview.** It lists the renames, `reference_changes`, the configuration change, view path changes, the history event and `reopen_required`.
- **Docs.** Update:
  - [roadmap views](docs/ROADMAP-VIEWS.md) and [delivery reports](docs/DELIVERY-REPORTS.md), which today say releases have no native rename;
  - the immutability sentence of [the milestone contract](docs/MILESTONE-CONTRACT.md), to "stable, changed only by native rename";
  - [scope history](docs/SCOPE-HISTORY.md), USAGE, FORMAT and the CLI contract;
  - the hand-edit guidance of section 7.

  Keep Python API parity.

**Acceptance:**
- Renaming a pending release previews and applies.
- Two release names can be swapped in one call.
- A release with a complete gate, or inside another accepted contract, is refused until reopened. Recycling an accepted name is refused.
- References and the roadmap filter are rewritten.
- Baselines, scope reports and change reports follow the renamed release without an `unattributed` removal and addition.
- `check --generated --strict-evidence` passes afterwards.

**Verification:** New tests, plus:
- `test_roadmap_split`, whose hand-edit route stays covered;
- `test_delivery_reports`;
- the scope-history and baseline tests;
- the bulk request tests;
- `test_contract`.

**Boundaries:** Releases only; milestones and sequences are 47.05. No reordering (47.06).

<a id="todo-47-05"></a>

- [x] **47.05 — Rename sequences and milestones natively**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["container-renames", "milestones", "sequences"]} -->

**Outcome:** Sequences and milestones can be renamed through the same previewed, revision-checked operation as releases (47.04), including swaps and mixed-kind renames in one publication.

**Design:** [container renames](docs/CONTAINER-RENAMES.md), sections 1–4 (47.03).

**Implementation scope:**
- **Interfaces.** Extend `rename`, the `rename` bulk kind and `rename_containers` with repeatable `--milestone OLD=NEW` and `--sequence OLD=NEW`. They can be mixed with `--release` in one call, so a release, its milestone and its sequence are renamed together. Name namespaces stay separate per kind.
- **References.** Rewrite:
  - typed `milestone:` and `sequence:` references wherever 47.04 rewrites release references;
  - release `commitments` naming a renamed milestone (`{"milestone"}` and `{"task", "milestone"}`);
  - `views.roadmap_filters.milestones` in `queuetie.toml`.
- **Continuity.** Record renamed milestones and sequences in the same `renamed` scope-history event. A renamed sequence's epoch counter moves to the new name and advances. The old name's epoch record is retained, so a later reuse is a distinct incarnation.
- **Accepted scopes.** Apply 47.04's rule:
  - a milestone or a sequence whose closing gate is complete cannot be renamed until reopened;
  - nor can a milestone committed to an accepted release, a sequence recorded in an accepted closure, or a container named by a typed reference in an accepted scope, until those gates are reopened.

  `recycled_identity` applies to milestone names recorded in acceptance snapshots.
- **Docs.** Update MILESTONES (which says there is no milestone rename), SEQUENCES, USAGE, FORMAT and the CLI contract. Keep Python API parity.

**Acceptance:**
- Renaming and swapping sequences and milestones previews and applies, as does renaming a release, its milestone and its sequence in one call.
- Commitments and typed references are rewritten.
- History stays continuous, with sequence epochs as decided.
- Accepted scopes are refused until reopened.
- `check --generated --strict-evidence` passes.

**Verification:** New tests, plus:
- the sequence and milestone authoring tests;
- the scope-history and transfer-state tests;
- `test_contract`;
- the bulk request tests.

**Boundaries:** No reordering (47.06).

<a id="todo-47-06"></a>

- [x] **47.06 — Reorder sequence, milestone and release declarations**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["container-renames", "releases", "sequences"]} -->

**Outcome:** A native operation moves a sequence, milestone or release declaration before or after another. Its preview shows the resulting strict `next` and forecast changes, so projects no longer move blocks in TASKS.md by hand.

**Design:** [container renames](docs/CONTAINER-RENAMES.md), sections 5 and 7 (47.03).

**Implementation scope:**
- **Interfaces:**
  - a new `reorder` verb: `queuetie reorder NAME (--sequence|--milestone|--release) (--before OTHER | --after OTHER | --first | --last)`;
  - `queuetie reorder (--sequence|--milestone|--release) --order N1,N2,...`, listing every container of the kind;
  - `--dry-run` and `--expected-revision`;
  - a `reorder` bulk request kind and a shared callable reachable through `Project.command`.

  `move` stays the task-transfer command.
- **Block moves.**
  - Move whole declaration blocks, from the heading to the next anchor, within their kind. `--order` permutes the blocks among the positions their kind already occupies.
  - Blocks of other kinds, group headings and task definitions never move.
  - Each block is byte-identical after the move. Only the blank-line separator at the old and new boundaries may be normalized.
- **Preview.** It shows the declaration order before and after.
  - Sequences: the strict `next` task before and after, and the first changed positions of the strict order.
  - Releases: each release's forecast rank and the head of the forecast before and after under `[planning] order = "release"`, or a note that ranking is unaffected.
  - Milestones: `presentation_only: true`.
- **Records.** `compare` (47.01) reports the sequence and release changes. Milestone order stays unreported. Change reports (45.01) name the reordered kind so clients refresh. There is no scope-history event, because history records membership, not order.
- **Docs.** Update FORMAT, USAGE, [release order](docs/RELEASE-ORDER.md) and the CLI contract, plus the hand-reorder guidance of section 7: `compare` against a copy before `sync`.

**Acceptance:**
- In the 47.01 reproduction, `reorder release-v1 --sequence --before release-v2` changes `next` from 01.01 to 02.01, and the preview shows that.
- A release reorder previews its forecast change under `order = "release"`.
- A milestone reorder is reported as presentation-only.
- Every block is byte-identical apart from its position, and other lines are unchanged.
- `compare` against the previous catalogue reports the sequence and release changes.
- A stale review publishes nothing.

**Verification:** New tests, plus `test_comparison`, the release-order and selection tests, the change-report tests and `test_contract`.

**Boundaries:** No rename (47.04, 47.05). No barrier rewiring (47.07): without `--chain`, `reorder` never changes edges.

<a id="todo-47-07"></a>

- [x] **47.07 — Insert a release into a release chain**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["container-renames", "prerequisites", "releases"]} -->

**Outcome:** One operation inserts a release into a chain. It updates declaration order and rewires the chain links of the inserted release and its new and old neighbours in one final graph, so no intermediate cycle is published.

**User report (2026-11-27):** The implementor asked for something like `move --release X --after G15.1`. Today they rewire the moved release's and its neighbours' barrier edges by hand: the first member's `after` and the release gate's `requires`. Done in the wrong order, the separate edits formed a dependency cycle three times in one session.

**Design:** [container renames](docs/CONTAINER-RENAMES.md), section 6 (47.03).

**Implementation scope:**
- **Interface.** Add `--chain` to 47.06's `reorder` for releases, with `--after A` or `--before B`, plus the same option on the `reorder` bulk kind. A gate ID that is exactly one release's gate resolves to that release, so `--after G15.1` works.
- **Chain links.** Release B waits for release A when either of these names `release:A:acceptance` or A's gate ID:
  - a start-barrier entry on `release:B:start`;
  - a `requires`/`after` entry on one of B's implementation members or on B's gate.
- **Rewiring `X --after A`:**
  - A's successors' links naming A are retargeted to X.
  - X's links naming its old predecessor P are retargeted to A. If X had no link, it gains `release:X:start --requires release:A:acceptance`.
  - X's old successor's links naming X are retargeted to P, or removed when X had no predecessor.
  - X's block moves after A's.

  `--before B` inserts before B, and makes X the head when B is the head. Each link keeps its form (barrier or per-member), spelling (gate ID or typed reference) and relation. Unrelated edges are untouched.
- **Refusals.**
  - `ambiguous_chain` for branching chains, listing the links found.
  - A neighbour without a gate.
  - Every existing final-graph check: cycles, completed scopes (`completed_claims` when a rewired edge touches an accepted scope), the active unit and barrier self-reference.
- **Staging.** Stage the edits through the final-graph validation of `prerequisites --request-file` together with the declaration move, in one publication.
- **Preview.** It lists every removed and added edge per dependent, and the same edits as a request-file body under `prerequisite_edits`.
- **Docs.** Document:
  - inserting into a chain, and the two-step route for chains that do not fit (`prerequisites --request-file`, then `reorder` without `--chain`);
  - converting per-member chain links to start barriers with one request file, with an example.

**Acceptance:**
- Given a chain r1 → r2 → r3, inserting r1b after r1 leaves r1b waiting for r1 and r2 waiting for r1b, with no cycle.
- This works for chains linked by start barriers and for chains linked by member and gate edges, keeping each form.
- Moving r3 to sit after r1 closes its old gap.
- A branching chain is refused with the links listed.
- The preview lists every added and removed edge.
- A stale review publishes nothing.

**Verification:** New tests, plus the entity-prerequisite and start-barrier tests, `test_contract` and 47.06's tests.

**Boundaries:**
- Releases only.
- No automatic renumbering of release names or versions (see 47.08).
- No conversion between link forms.

<a id="todo-47-08"></a>

- [x] **47.08 — Give releases a version field instead of version text**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["authoring", "releases"]} -->

**Outcome:** A release declares its version as data. Inserting or renumbering a release then changes one field on each later release, not version text in task, gate and container titles.

**User report (2026-11-27):** An implementor on another project inserts releases into a chain. Each insertion shifts every later version, so they substitute the version text through the members, gates, milestone, sequence and release text of every later release. That was about 300 edits per round, plus fixes where the substitution wrongly shifted references to other releases' versions. They asked for a release version field that titles and descriptions can reference, such as `{release.version}`, or a version derived from sequence order.

**Findings:**
- A release declaration is `## Release NAME — TITLE` with metadata limited to `commitments`, `gate` and `start` (`src/queuetie/releases.py`). There is no version field.
- Task, gate and container titles and descriptions are literal text, so a version appears wherever an author typed it.
- When the version is embedded in release names, renaming them is 47.04.

**Decision (2026-11-27):** The user confirmed this scope: an optional version field, with no references expanded in text and no versions derived from declaration order. Release names stay stable and version-free.

**Implementation scope:**
- Accept an optional nonblank, single-line `version` string in release metadata, beside `commitments`, `gate` and `start`.
- Show it in roadmap and delivery views, release reports and member task status.
- Edit it with the release editor, with preview and `--expected-revision`.
- Add it to the release acceptance contract only when declared, so existing acceptance snapshots stay valid, and changing an accepted release's version needs its gate reopened.
- Document it in FORMAT, [delivery reports](docs/DELIVERY-REPORTS.md) and [roadmap views](docs/ROADMAP-VIEWS.md), with a migration note:
  - keep release names stable;
  - rename existing version-named releases with 47.04;
  - stop putting versions in task titles;
  - older queuetie versions refuse the key, as they refuse the `[planning]` table (44.01).

**Acceptance:**
- A release with a `version` round-trips through `sync` and `check --generated --strict-evidence`.
- `compare` reports a version change.
- Views and member status show the version.
- Editing it previews and applies. On an accepted release, the edit requires reopening.
- A release without a `version` behaves exactly as today, including existing acceptance snapshots.

**Verification:** New tests, plus `test_delivery_reports`, the roadmap view and acceptance tests, `test_comparison`, `test_catalogue_snapshot` and `test_contract`.

**Boundaries:** No templates in titles or descriptions, no derived versions, and no automatic renumbering.

<a id="todo-47-09"></a>

- [x] **47.09 — Accept renames in bulk proposals**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["bulk", "container-renames"]} -->

**Outcome:** A bulk proposal can rename releases, milestones and sequences together with other changes, so `queuetie apply` and `Project.apply` publish renames and the edits that use the new names in one generation.

**Origin:** 47.03 planned a `rename` bulk kind as part of 47.04 ([container renames](docs/CONTAINER-RENAMES.md), section 4). 47.04 shipped the native `rename` verb and `rename_containers` for releases. It moved the bulk kind here, after 47.05, so the bulk staging (`bulk.prepare`, which keys staged tasks, sequences, milestones and releases by name, plus transfer receipts and publication) changes once for every kind.

**Implementation scope:**
- Accept `{"kind": "rename", "renames": [{"kind", "from", "to"}, ...]}` in the bulk request schema (`bulk_requests.py`). Validate it as `renames.normalize` does, and apply the pairs simultaneously.
- Stage operations in order: later operations in the same request address the new names. Earlier ones address the old names.
- Reuse the reference rewriting, configuration rewrite, accepted-scope refusals (`completed_claims` with `reopen_required`, `recycled_identity`) and verification of `renames.py`.
- Pass the renames to publication, so the bulk publication records one `renamed` scope-history event per rename operation. A delivery receipt in the same request records the names it saw.
- Report the renames, rewritten references and history event in the bulk preview. Exact retry by `request_id` reports `already_applied`.
- Update CLI-SCRIPTING, BULK-PUBLICATION and the Python API docs.

**Acceptance:**
- One `apply` renames a release, its milestone and its sequence and edits a task that references them, with one publication and one `renamed` event.
- A swap works inside a bulk request.
- An operation after the rename in the same request uses the new name.
- Accepted scopes are refused as for `rename`.
- An exact retry is `already_applied`.
- `check --generated --strict-evidence` passes.

**Verification:** New tests, plus `test_container_renames`, the bulk request, publication and CLI tests, and `test_contract`.

**Boundaries:** No new rename semantics beyond 47.04 and 47.05.

<a id="todo-g47-1"></a>

- [ ] **G47.1 — Accept declaration order, renames and reordering**

<!-- task: {"requires": [], "after": [], "priority": 130, "unit": null, "labels": ["container-renames"]} -->

**Outcome:** Accept only the implemented and verified scope of 47.01–47.09.

**Implementation scope:**
1. Review each member's outcome and evidence against its acceptance criteria.
2. Replay the user-reported scenarios end to end through the CLI:
   - rename and swap releases;
   - rename a release, its milestone and its sequence in one bulk proposal;
   - rename a sequence and a milestone;
   - reorder declarations, with `compare` reporting the change;
   - insert a release into a chain without a cycle;
   - change a release version with no task text edits;
   - a cycle error that names the explicit edge first.
3. Check the documentation, CLI and Python parity, and that existing behaviour and retained history are preserved.
4. Record acceptance commentary only after every member is complete, stating limitations.

**Acceptance criteria:** Every member is implemented, with passing applicable checks and no unacknowledged regression. Gate completion is explicit.

**Verification and completion evidence:** Reuse current member evidence and run any missing integration checks. Never fabricate a full-suite or platform claim.

**Dependencies and boundaries:** Does not accept other gates.

## Sequence container-renames — Declaration order, renames and reordering

<!-- sequence: {"items": ["47.01", "47.03", "47.04", "47.08", "47.05", "47.09", "47.06", "47.07", "G47.1"]} -->

## 48 — Tasks

<a id="todo-48-01"></a>

- [x] **48.01 — Decide the CLI interface for bulk proposals and repeated reads**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["cli-scripting", "design"]} -->

**Outcome:** The CLI interface for bulk proposals and repeated reads (48.02–48.05) is decided and recorded with reasons before implementation, and those tasks' descriptions are updated to match.

**Batch report (2026-11-27):** An implementor on another project asked for batch transactions: many edits, dispositions and moves applied as one validated change, for example `queuetie batch --file ops.json` or begin/commit. Today every call reloads, validates, rewrites and regenerates everything, so adding one paragraph to 210 task descriptions took 210 full cycles. They also asked that `disposition` and `move` stop needing a dry run before every apply.

**Batch findings:**
- The Python API already does this. `Project.preview(request)` and `Project.apply(request, expected_revision=...)` (28.04, [bulk publication](docs/BULK-PUBLICATION.md)) accept `create`, `edit`, `sequence` and `delivery` operations, validate the final graph once and publish one generation. No CLI command reaches them: in `src/queuetie/cli.py`, "bulk" appears only in a help string.
- `edit ID --also ...` batches only identical field values, so 210 different descriptions need the bulk API.
- Scale, from [performance](docs/PERFORMANCE.md), on a 1,435-task Plymux copy: one edit costs 8.5 CPU s, and a bulk preview plus apply 33.2 s. 210 separate edits therefore take about 30 minutes, against one bulk call.
- The dry-run complaint does not reproduce as reported. It was tested in a scratch tracker at HEAD 24c3e03 (macOS 26.6.2, CPython 3.14.5):
  - `disposition 01.02 --to unplanned --reason ... --detach-from-sequence 01.02` and `move 01.03 --source 01.03=s2:0 --to s1 --position 0` both applied without `--expected-revision`.
  - The applied disposition's JSON includes the new `revision`.
  - The extra call comes from exact consent. Without `--detach-from-sequence`, the refusal is `reconciliation_required`, and `details.missing_actions` names the actions. A script can name them on retry without a dry run.
  - The `disposition --help` epilogue ("then capture that complete request again and apply with --expected-revision") reads as if the token were required.

**Admission report (2026-11-27):** An implementor on another project gave two cases.
- **Admitting an unplanned group as a release.** This means restoring or creating the release gate, adding the milestone gate, milestone, sequence and release, planning the members in order, setting their parents and updating their delivery contract. It takes about 15 calls per release. Along the way they switch milestone ownership to `--ownership report` and back to `required` to get past the "milestone ownership required" check.
- **Joining unplanned tasks to an existing release.** They switch ownership the same way, run a disposition with `--before-item`, replace the whole `--items` list, then edit each task's parent and priority.

**Admission findings:**
- Joining an existing milestone and sequence already takes one call (01.19). `move --request-file` with a `planning` companion promotes unplanned or rejected tasks to planned while placing them in a sequence and a milestone. It is the documented route under required ownership ([milestone reorganization](docs/MILESTONE-REORGANIZATION.md#explicit-companion-actions)), so the ownership switch is not needed. Parent and priority edits are still separate calls; `edit --also` handles them only when the values are shared.
- Creating the containers is not one call. Release declarations, milestones (`change_milestone add`), gates and sequences are each separate operations, and bulk proposals refuse promotion. Reproduced at HEAD 24c3e03: `Project.preview` on a request combining an `edit` operation with a `delivery` operation whose `planning.disposition` is `planned` raises `ApiError invalid_arguments "bulk proposal: unsupported combination"` (`operation: 1`). `src/queuetie/bulk_requests.py` accepts only `unplanned` or `rejected` companions.

**Read report (2026-11-27):** An implementor on another project says a single `status ID --json` takes about 3 s on their tracker, and nearly every script they write reads a task before editing it. They asked for a persistent mode (for example `--serve` over stdin) or cached state.

**Read findings:**
- [Performance](docs/PERFORMANCE.md) records a 2.1 s capture on a 1,435-task Plymux copy.
- Here, on 253 tasks at HEAD 24c3e03 (macOS 26.6.2, CPython 3.14.5), `status 47.01 --json` took 0.26–0.32 s and `revision --json` 0.22 s. A one-task read pays for a whole capture.
- In-process, calling `Project.capture()` once and querying many tasks avoids that cost, and an unchanged `Project.probe()` costs 11–13 ms (01.12). Each CLI process captures again.
- 01.10 (unplanned) covers the larger remote UI cache and bootstrap contract for the TUI.

**Decisions to record:**
1. **Batch entry point.** A new verb, or an existing verb accepting bulk request files. The [CLI contract](docs/CLI-CONTRACT.md) lists exactly 30 public verbs and no aliases.
2. **Request schema.** Keep the Python bulk schema (`schema_version` 1) or version it for the new operation kinds.
3. **Operation kinds.** Promotion in `delivery` operations (48.03), milestone and release declarations and gate restoration (48.04), and whether plain dispositions or `remove` are needed.
4. **Begin/commit sessions.** In or out of scope. They would need state held across processes.
5. **Read loop.** The protocol (for example JSON lines over stdin and stdout, each response carrying its captured revision as `read` does), the refresh rule (reuse the capture until the probe reports a change), bounds, and termination on EOF. Also why a caller-owned loop is not the daemon or notification service that [PRODUCT](docs/PRODUCT.md) excludes.
6. **Relation to 01.10.** What the read loop covers of the remote UI cache proposal, and what it leaves.

**Acceptance:**
- A design document (for example `docs/CLI-SCRIPTING.md`) answers 1–6 with reasons.
- 48.02–48.05 are updated with `./queuetie edit` wherever a decision changes their scope.

**Boundaries:** No implementation.

<a id="todo-48-02"></a>

- [x] **48.02 — Apply bulk proposals from the CLI**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["bulk", "cli-scripting", "performance"]} -->

**Outcome:** A CLI script previews and applies a bulk request file with the same semantics as `Project.preview` and `Project.apply`. The catalogue and state are written once and the views regenerated once.

**Decided interface ([CLI scripting](docs/CLI-SCRIPTING.md), 48.01):** a new verb, `queuetie apply --request-file FILE|- [--dry-run [--detail]] [--expected-revision TOKEN]`, which takes the unchanged bulk schema (`schema_version` 1).

**Implementation scope:**
- `apply --dry-run --json` runs `Project.preview`, reporting `can_apply`, `required_actions`, `missing_actions`, `unexpected_actions`, the compact changes and the proposal `revision`; `--detail` adds the full catalogue.
- `apply` without `--dry-run` runs `Project.apply`, with the same `request_id` retry, writer lock, recovery and `--progress` phases. Exit codes are those of other mutations.
- `--expected-revision` is required and accepts either the proposal `revision` or a whole-generation token from `queuetie revision`. Extend `Project.apply` to accept the same two kinds, keeping parity. With a generation token, required actions must already be named in the request's `actions`; otherwise apply refuses with `missing_actions` and publishes nothing.
- Raise the public vocabulary to 31 verbs: USAGE (verb table and count), CLI-CONTRACT, [reviewed revisions](docs/REVIEWED-REVISIONS.md) (token table), [bulk publication](docs/BULK-PUBLICATION.md), shell completion and the fixed-vocabulary tests.
- Correct the `disposition --help` epilogue, which reads as if `--expected-revision` were required. Disposition and move both apply without it.

**Acceptance:**
- The reporter's case, appending one paragraph to 210 task descriptions, takes one `queuetie revision` and one `apply`, or one preview and one apply.
- The CLI and Python API give the same result for the same request and token.
- A stale proposal or generation token, an invalid member, or a missing consent publishes nothing.
- Exact retry reports `already_applied`.
- On a large fixture, the cost is recorded against 210 separate edits.

**Verification:** `test_bulk_preview`, `test_bulk_publication`, `test_contract`, `test_commands`, `test_batch_edits`, `test_shell_completion` and `test_mutation_budgets`.

**Boundaries:** No new operation kinds (48.03, 48.04). No begin/commit sessions.

<a id="todo-48-03"></a>

- [x] **48.03 — Allow promotion companions in bulk delivery operations**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["bulk", "cli-scripting", "milestones"]} -->

**Outcome:** A bulk `delivery` operation can promote unplanned or rejected tasks to planned while placing them, under the same rules as `move --request-file` (01.19). One proposal can then join tasks to an existing release and set their parents and priorities.

**Observed failure:**
- Reproduced at HEAD 24c3e03: `Project.preview` on a request combining an `edit` operation with a `delivery` operation whose `planning.disposition` is `planned` raises `ApiError invalid_arguments "bulk proposal: unsupported combination"` (`operation: 1`).
- `src/queuetie/bulk_requests.py` accepts only `unplanned` or `rejected` companions.

**Implementation scope:**
- Accept `planned` companions in bulk `delivery` operations, with 01.19's rules: every newly planned task appears in `targets` with its actual `source`, has an owner in `delivery.milestones` and a nonblank reason, and its gate acknowledgements are named exactly.
- Allow them alongside `edit` operations.
- Update [bulk previews](docs/BULK-PREVIEWS.md) and [milestone reorganization](docs/MILESTONE-REORGANIZATION.md).

- Keep `schema_version` 1 (48.01). State in the changelog that a delivery receipt with a planned companion cannot be read by versions before 01.19, and that an interrupted request can be recovered only by a version that knows its contents.

**Acceptance:**
- The reporter's join case is one request: promote unplanned tasks, place them at a position in an existing sequence, add them to the milestone under required ownership, and set their parents and priorities. No ownership switching.
- The retained 01.19 receipts still read and retry (`test_retained_promotion`).

**Verification:** `test_bulk_preview`, `test_bulk_publication`, `test_milestone_promotion`, `test_retained_promotion` and `test_contract`.

<a id="todo-48-04"></a>

- [x] **48.04 — Admit an unplanned group as a release in one bulk proposal**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["bulk", "cli-scripting", "releases"]} -->

**Outcome:** One bulk proposal admits an unplanned group as a new release. It creates the release gate and milestone gate (a retired gate is first restored with `restore`); adds the milestone, sequence and release; promotes the members in order; and sets their parents. This replaces about 15 calls per release.

**Decided scope ([CLI scripting](docs/CLI-SCRIPTING.md), 48.01):** gate restoration stays a separate `queuetie restore ID` before the request, used only when a gate was retired. The request still covers everything else.

**Implementation scope:**
- Add `milestone` and `release` operation kinds with `add` and `edit`, carrying the fields of `change_milestone` and `change_release`: title, description, items or commitments, gate, `convert_gate`, `requires`, `after`, ownership and start barriers. Keep `schema_version` 1.
- Let them name tasks created earlier in the request as `$ref`. Gates come from the existing `create` with an explicit `id` and `in_milestone`.
- Satisfy required ownership in the final graph, so no ownership switching is needed.
- Preview all required actions at once.
- Record the new kinds in settled receipt counts; an interrupted request can be recovered only by a version that knows them.
- Update [bulk previews](docs/BULK-PREVIEWS.md), [bulk publication](docs/BULK-PUBLICATION.md) and [CLI scripting](docs/CLI-SCRIPTING.md).

**Acceptance:**
- The reporter's admission case is one preview and one apply. It creates the gates, milestone, sequence and release, promotes the members in order, and sets their parents.
- The result matches what the separate commands produce.
- A stale review publishes nothing.
- `check --generated --strict-evidence` passes.

**Verification:** `test_bulk_preview`, `test_bulk_publication`, the milestone and release authoring tests and `test_contract`.

**Boundaries:** Admission into an existing release is 48.03. No `restore`, `remove` or plain disposition kinds.

<a id="todo-48-05"></a>

- [x] **48.05 — Serve repeated reads from one capture over stdin**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["cli-scripting", "performance"]} -->

**Outcome:** A script can read many tasks from one CLI process. A read loop answers status, inventory and next-task requests from one capture, and refreshes only when the revision probe reports a change.

**Read report (2026-11-27):** An implementor on another project says a single `status ID --json` takes about 3 s on their tracker, and nearly every script they write reads a task before editing it. They asked for a persistent mode (for example `--serve` over stdin) or cached state.

**Read findings:**
- [Performance](docs/PERFORMANCE.md) records a 2.1 s capture on a 1,435-task Plymux copy.
- Here, on 253 tasks at HEAD 24c3e03 (macOS 26.6.2, CPython 3.14.5), `status 47.01 --json` took 0.26–0.32 s and `revision --json` 0.22 s. A one-task read pays for a whole capture.
- In-process, calling `Project.capture()` once and querying many tasks avoids that cost, and an unchanged `Project.probe()` costs 11–13 ms (01.12). Each CLI process captures again.
- 01.10 (unplanned) covers the larger remote UI cache and bootstrap contract for the TUI.

**Decided protocol ([CLI scripting](docs/CLI-SCRIPTING.md), 48.01):** `queuetie read --json --stdin` extends `read`. It takes one JSON request per line (`method`, `args`, `options`, optional `id`) and writes one response per line in the `read` envelope, with the echoed `id`.

**Implementation scope:**
- Reuse `read`'s methods, argument validation, report shapes and bounds: request lines of at most 16,384 bytes, responses of at most 1 MiB, and error responses of at most 64 KiB, with an oversized response becoming an error line.
- Answer requests one at a time and in order, flushing each line.
- Before each request, probe the revision: reuse the held capture when it is unchanged, otherwise capture again. Each response's `snapshot` names its capture.
- A malformed or refused request produces an error line and the loop continues. End of input exits 0 and an interrupt exits 130. Never write tracker files, and hold no lock between requests.
- Add `stdin: true` to the `read` capability, keeping report version 1.
- Document it in USAGE, the CLI contract, [change reports](docs/CHANGE-REPORTS.md) and [CLI scripting](docs/CLI-SCRIPTING.md).

**Acceptance:**
- Responses match separate `read --method` calls at the same revision.
- After a concurrent write, the next response reflects the new revision and names it.
- Malformed and oversized lines are reported, and the loop continues.
- On a 1,435-task copy, per-request latency for unchanged reads is recorded in [performance](docs/PERFORMANCE.md) against a fresh process.
- No tracker writes.

**Verification:** New tests, plus the `read` CLI tests (`test_captured_reads`), the change-report tests and `test_contract`.

**Boundaries:** Not 01.10's remote bootstrap and cache contract. Not a background service: it has no socket and no detach, and it exits when the caller closes stdin.

<a id="todo-g48-1"></a>

- [x] **G48.1 — Accept CLI scripting at scale**

<!-- task: {"requires": [], "after": [], "priority": 120, "unit": null, "labels": ["cli-scripting"]} -->

**Outcome:** Accept only the implemented and verified scope of 48.01–48.05.

**Implementation scope:**
1. Review each member's outcome and evidence against its acceptance criteria.
2. Replay the user-reported scenarios end to end through the CLI:
   - one paragraph appended to 210 task descriptions in one batch;
   - unplanned tasks joined to an existing release at a position;
   - an unplanned group admitted as a new release in one proposal;
   - many task reads through one read loop.
3. Check the documentation, CLI and Python parity, and that existing behaviour and retained history are preserved.
4. Record acceptance commentary only after every member is complete, stating limitations.

**Acceptance criteria:** Every member is implemented, with passing applicable checks and no unacknowledged regression. Gate completion is explicit.

**Verification and completion evidence:** Reuse current member evidence and run any missing integration checks. Never fabricate a full-suite or platform claim.

**Dependencies and boundaries:** Does not accept 01.10 or other gates.

## Sequence cli-scripting — CLI scripting at scale

<!-- sequence: {"items": ["48.01", "48.02", "48.03", "48.04", "48.05", "G48.1"]} -->

## 49 — Tasks

<a id="todo-49-01"></a>

- [x] **49.01 — Show milestone and release obligations with their member tasks**

<!-- task: {"requires": [], "after": [], "priority": 115, "unit": null, "labels": ["authoring", "milestones", "releases"]} -->

**Outcome:** Wherever a task's description is returned, the descriptions of its containing milestones, releases and sequences appear with it as inherited context. A policy written once in a milestone or release description then reaches every member without being copied, and changes in one place.

**User report (2026-11-27):** An implementor on another project copies obligation sections, such as web delivery, application integration, IR parity and client coverage, into each member task's description. One policy change means editing hundreds of descriptions, and the copies can drift.

**Findings:**
- Container start barriers (37.01) solved the same problem for prerequisites. A barrier is stored once on a sequence, milestone or release, and every current and future member inherits it, because per-member copies drifted ([entity prerequisites](docs/ENTITY-PREREQUISITES.md#container-start-barriers-3701)).
- Text has no equivalent. Milestones carry their own description ([milestones](docs/MILESTONES.md)), but members do not inherit it and member views do not show it. Labels have no text. Acceptance contracts already include milestone, release and sequence descriptions (`src/queuetie/acceptance.py`), so changing an accepted container's description already makes its acceptance stale.

**Decision (2026-11-27):** The user confirmed the narrow scope: show the existing container descriptions. There is no new storage, no label obligations and no change to completion evidence or acceptance rules. Completed member tasks are unaffected, as with start barriers. A policy shared by unrelated containers belongs in a document that tasks link to.

**Implementation scope:**
- Add an additive inherited-context field to `status ID` (human and JSON), the `read` status report and every other report that returns a task's description, such as `next --json` if it does.
  - List each containing sequence, milestone and release, with its source and description, in a stable order.
  - Derive release membership as start barriers do: task commitments plus the items of committed milestones ([derivation](docs/ENTITY-PREREQUISITES.md#container-start-barriers-3701)).
  - Omit containers with empty descriptions.
- Show container descriptions in generated views once per container, not once per task, and only where those views already show containers.
- Document, in USAGE, MILESTONES and FORMAT, how to write obligation sections in container descriptions, that acceptance already covers them, and that completed tasks are unaffected.

**Acceptance:**
- A task in a milestone and a release shows both descriptions, with their sources, in `status ID`, `read --method status`, and each other affected report.
- Editing the milestone description changes what members show without writing to any member.
- Changing the description of an accepted milestone still makes its acceptance stale.
- Tasks in no container are unchanged.
- Existing JSON fields are unchanged.

**Verification:** New tests, plus the status and `read` tests, the Python API contract fixtures, the milestone and delivery report tests and `test_contract`.

**Boundaries:** No text on labels, no new metadata keys and no change to evidence or acceptance rules.

