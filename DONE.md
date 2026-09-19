# Completed work

<a id="todo-00-01"></a>
## 00.01 — Add explicit named sequences to the existing command vocabulary

### Completion recorded 2026-09-16

Canonical task: [00.01](TASKS.md#todo-00-01). Recorded without Git history.

<!-- task-completion: 00.01 472d8c58d37e28f7f8ea120802f0a98602f12b0e59285c776de2336fe4e18641 -->
Implemented named sequences in src/queuetie/sequences.py and sequence_ops.py, using the existing add/edit/remove/status verbs and writer/publication protocol. Added atomic task append, graph-enforced ordering, membership/completed-prefix validation, guarded removal, read-only sequence status and generated sequence views. No command aliases or new runtime dependencies were introduced.

Verification: the pre-backlog full run passed all 183 tests, including 24 sequence cases, inherited workflow/removal regressions, real Bash/venv bootstrap and isolated sdist/wheel installation. There were no failures, errors or skips. See [the executed suite log](verification/pre-backlog-suite.log) and [the sequence contract](docs/SEQUENCES.md). Runtime: Python 3.13.5 on Linux x86-64; macOS/minimum-Python execution is not claimed.

This completes only the sequence prerequisite. Journal/cycle/recovery, lifecycle and usability recommendations remain pending in their own groups.
<!-- /task-completion: 00.01 472d8c58d37e28f7f8ea120802f0a98602f12b0e59285c776de2336fe4e18641 -->

<a id="todo-00-02"></a>
## 00.02 — Initialize and verify queuetie’s own detailed backlog through its CLI

### Completion recorded 2026-09-16

Canonical task: [00.02](TASKS.md#todo-00-02). Recorded without Git history.

<!-- task-completion: 00.02 05d6bb4e04a2db9cfa6382c4079d8110f6fd94a2a8004c90d972869d09078f10 -->
Initialized this source folder and created nine sequences and all 38 detailed items with 51 public CLI invocations. TASKS, TODO, DONE, configuration, state and optional-group policy were created or modified only by queuetie commands. The frozen seed records full descriptions, actual prerequisites, sequence membership and a feature-coverage map; subsequent edits belong in the live catalogue.

Verification: all three backlog regressions passed, including a fresh subprocess/CLI reconstruction, exact description/dependency/membership checks, default exclusion of four optional Group 90 items, and refusal to overwrite initialized or orphaned data. See [backlog test results](verification/backlog-tests.log), [actual creation commands](verification/backlog-commands.jsonl), and [contributor workflow](docs/BACKLOG.md). The live source catalogue also passed check --generated with no active selection.

No future feature was marked complete. Completion here records only delivered sequence support and self-tracking; required Groups 01-07 and optional Group 90 remain pending. The complete distribution receives a separate full-suite and fresh-extraction verification.
<!-- /task-completion: 00.02 05d6bb4e04a2db9cfa6382c4079d8110f6fd94a2a8004c90d972869d09078f10 -->

<a id="todo-01-01"></a>
## 01.01 — Parse and validate managed completion records without altering handwritten history

### Completion recorded 2026-09-16

Canonical task: [01.01](TASKS.md#todo-01-01). Recorded without Git history.

<!-- task-completion: 01.01 ef02c18b6b467cc0107cc163c3e6215746663c3990760182f06a0ef7d8ce572e -->
Implemented the read-only queuetie.journal parser with structured task sections, exact payload spans, recorded dates and Git/unknown provenance. SHA-256 validation is over exact UTF-8 payload bytes with no CRLF or Unicode normalization. Duplicate sections/identities, malformed or partial markers, mismatched task ownership, invalid dates/commits and altered payloads report locations. Fenced examples and handwritten notes are retained unchanged. Verification: PYTHONPATH=src:tests python -m unittest -v test_journal passed all 12 tests; root and unchanged Plymux journals parse with byte preservation. Project-level checking remains 01.02; cycle identities and recovery remain 01.03/01.04.
<!-- /task-completion: 01.01 ef02c18b6b467cc0107cc163c3e6215746663c3990760182f06a0ef7d8ce572e -->

<a id="todo-01-02"></a>
## 01.02 — Make check validate journal presence, managed evidence, and unresolved operations

### Completion recorded 2026-09-16

Canonical task: [01.02](TASKS.md#todo-01-02). Recorded without Git history.

<!-- task-completion: 01.02 dabc5290bf5ac696bd1a4a64476345594ecfb674dd6498867d932222afdfb5ec -->
Integrated the lossless journal parser into normal check and check --generated, using configured paths and live plus archived task identities. Missing journals, invalid UTF-8, corrupt payloads and unknown managed references fail read-only validation. Manual/imported completed checkboxes produce explicit unmanaged-completion warnings; --strict-evidence rejects those unknown-evidence cases without rewriting them. Old evidence on a pending task is not inferred to be current completion. Existing pending-removal validation is retained and an explicit pending-completion validation seam is present for 01.04. Verification: all 20 journal/validation tests passed; root check --generated --strict-evidence passed. Completion-cycle state and recovery are not claimed yet.
<!-- /task-completion: 01.02 dabc5290bf5ac696bd1a4a64476345594ecfb674dd6498867d932222afdfb5ec -->

<a id="todo-01-03"></a>
## 01.03 — Give each completion cycle an identity distinct from message content

### Completion recorded 2026-09-16T01:13:03+00:00

Canonical task: [01.03](TASKS.md#todo-01-03). Recorded without Git history.

<!-- task-completion: 01.03 cycle=91c23bccff914de7be71ab667527a53f da85dde186702cd90a891e6ba48bd795c39e3409aae6bd938271854a2addcf22 -->
Implemented explicit UUID completion cycles in schema-4 state and current journal markers, with payload digests retained solely for integrity. Exact retries reuse one event; a deliberately reopened checkbox starts a distinct later cycle even for an identical message or --no-message. The completion ledger detects deleted records, changed provenance, duplicate identities and untracked cycles. Earlier handwritten and digest-only records remain untouched and honestly identified. A durable intent primitive now preserves the cycle during interrupted retries; public sync recovery and its full boundary/conflict verification remain 01.04. Verification: 31 journal, validation and completion-cycle tests passed, including concurrent duplicate invocations and an explicit manual-reopen fixture until 02.02 lands.
<!-- /task-completion: 01.03 cycle=91c23bccff914de7be71ab667527a53f da85dde186702cd90a891e6ba48bd795c39e3409aae6bd938271854a2addcf22 -->

<a id="todo-01-04"></a>
## 01.04 — Recover interrupted completion publication from an explicit durable receipt

### Completion recorded 2026-09-16T01:13:31+00:00

Canonical task: [01.04](TASKS.md#todo-01-04). Recorded without Git history.

<!-- task-completion: 01.04 cycle=b68e49189cd64de9862619db336a5ba9 7f43e1508be1ed30eaaf014e19e301077bdaeedf6190f1cfe39a209426ed2bbb -->
Completed explicit durable completion-intent recovery through sync and exact done retries. State records event identity, the new payload, exact before/after TASKS and DONE hashes, configuration/policy/TODO identities, path bindings and a pre-operation state identity; historical files are not copied wholesale into the receipt. Publication remains intent, DONE, checkbox, finalized event state, then derived TODO. Reads and unrelated writes diagnose pending work; editor conflicts, changed payloads, invalid state and impossible evidence ordering are rejected without overwriting. Verification: all 8 recovery tests passed, including 80 before/after-write combinations across five boundaries, message/no-message and sync/retry, plus interruption-during-recovery and input conflict cases. Root strict/generated check passed. Coherent concurrent read snapshots remain 01.05.
<!-- /task-completion: 01.04 cycle=b68e49189cd64de9862619db336a5ba9 7f43e1508be1ed30eaaf014e19e301077bdaeedf6190f1cfe39a209426ed2bbb -->

<a id="todo-01-05"></a>
## 01.05 — Give cooperating readers a coherent validated project snapshot

### Completion recorded 2026-09-16T01:15:51+00:00

Canonical task: [01.05](TASKS.md#todo-01-05). Recorded without Git history.

<!-- task-completion: 01.05 cycle=5016c29731124ec8804cf86afc64349f a0b6579df42e06546b1ee3b06bab323fdd638d2ef574113b959f0a3a2a1370a6 -->
Implemented coherent read-only project capture using a shared lock on an existing writer inode, with lock-appearance detection and bounded snapshot retries when no lock exists. Reads create no lock files, capture all configured inputs and Git HEAD once, detect observable noncooperating changes, and reuse captured DONE/TODO bytes during check. Writers retain exclusive locks and use explicit staged snapshots without nested lock acquisition; removal/sequence previews use the same coherent reader path. Verification: all 8 snapshot tests passed, including process barriers at each of five publication writes, interrupted-writer diagnostics, first-lock races, readonly lock opens, repeated editor conflicts and zero journal/view rereads during a captured check. The earlier 39 integrity tests also passed after integration. Local POSIX/cooperating-process scope remains explicit.
<!-- /task-completion: 01.05 cycle=5016c29731124ec8804cf86afc64349f a0b6579df42e06546b1ee3b06bab323fdd638d2ef574113b959f0a3a2a1370a6 -->

<a id="todo-01-06"></a>
## 01.06 — Compare authoritative scheduling metadata and sequence order as well as task prose

### Completion recorded 2026-09-16T01:17:05+00:00

Canonical task: [01.06](TASKS.md#todo-01-06). Recorded without Git history.

<!-- task-completion: 01.06 cycle=ecef07841c1a47a48ce1445e3ca4affd 44e52f48fe24bcb69a0111d1e36e317060398f2bad1ab66703f422fbfb93206b -->
Replaced lossy comparison with validated semantic catalogue comparison. Priority, requires/after sets, joint units, task presence/completion, titles/descriptions, common-task document order and named sequence definitions/member order produce deterministic differences. JSON key/dependency-list ordering and CRLF versus LF are cosmetic; meaningful prose whitespace and TODO/TASKS filenames are not rewritten. Incoming metadata and graphs are validated rather than defaulted; initialized foreign projects use coherent snapshots, standalone inputs are stability-checked. Exit codes remain 0 identical, 1 different and 2 invalid. Verification: all 9 comparison tests passed, covering the metadata-only audit failures, ordering, malformed input, empty catalogues, custom prose and read-only preservation.
<!-- /task-completion: 01.06 cycle=ecef07841c1a47a48ce1445e3ca4affd 44e52f48fe24bcb69a0111d1e36e317060398f2bad1ab66703f422fbfb93206b -->

<a id="todo-g01-1"></a>
## G01.1 — Verify the integrated evidence and recovery contract

### Completion recorded 2026-09-16T01:36:26+00:00

Canonical task: [G01.1](TASKS.md#todo-g01-1). Recorded without Git history.

<!-- task-completion: G01.1 cycle=2d29db70ffa64b1baa85d07f6b521ad7 94fa173fc54bf186c97534bcb2070cd77d348898467eeec6c67d4ba308fad3e9 -->
Delivered the complete integrity sequence (01.01-01.06) through the public CLI and an isolated installed wheel. Journal parsing and ledger validation, distinct completion cycles, evidence-first interrupted-publication recovery, coherent read snapshots, and semantic metadata/sequence comparison work together without changing handwritten history or inventing evidence.

Verification: `/opt/pyvenv/bin/python scripts/test.py` passed all 246 tests with zero failures, errors, or skips. The suite includes an installed, mixed handwritten/managed catalogue workflow: normal completion, exact duplicate retry, deliberately reopened checkbox and identical-message later cycle, injected interruption after real journal publication, `sync` recovery, strict/generated validation, deliberate payload corruption, and priority-only comparison. Packaging and Bash/venv tests actually ran with offline index access disabled. See [the complete log](verification/0.5.0/unittest.log), [machine-readable result](verification/0.5.0/result.json), [preservation evidence](verification/0.5.0/preservation.json), and [the journal/recovery contract](docs/JOURNAL.md).

The integrated run exposed an import-unsafe test runner: spawned read-snapshot workers re-entered suite discovery. Added the main-entry guard and a dedicated regression; the complete rerun passed without removing concurrency cases. One inherited removal test also needed an explicit absent-journal setup after the shared fixture began creating DONE; its original no-journal-created assertion is retained and passes. All original test functions and all four original Plymux fixture files are retained. Catalogue definitions, dependencies, sequence membership, and the frozen seeding input are unchanged.

Correction to the 01.04 completion note: its before/after-write matrix contains **40 combinations, not 80** (two message modes, two failure placements, five publication steps, and two recovery entrypoints). The final suite also covers directory-fsync failure after intent replacement, a second interruption during recovery, and conflicts on captured files/state. This correction preserves the original journal record rather than silently editing its payload.

Build/runtime: queuetie 0.5.0, Python 3.13.5, Linux-6.18.44-x86_64-with-glibc2.41. Python 3.11 grammar syntax checks are not execution on Python 3.11. Neither that runtime nor macOS was executed; 07.01 remains pending. Lifecycle and usability features remain with their existing owners. The root tracker passed strict evidence and generated-view validation before this completion; completion itself updates the checkbox, journal, state and TODO and clears the active gate.
<!-- /task-completion: G01.1 cycle=2d29db70ffa64b1baa85d07f6b521ad7 94fa173fc54bf186c97534bcb2070cd77d348898467eeec6c67d4ba308fad3e9 -->

<a id="todo-02-01"></a>
## 02.01 — Compute lifecycle impact and require explicit choices for affected completed claims

### Completion recorded 2026-09-16T02:44:53+00:00

Canonical task: [02.01](TASKS.md#todo-02-01). Recorded without Git history.

<!-- task-completion: 02.01 cycle=cfd5c5fda8af4ab7aee6cb8ae1c12860 e534d9581e665b0678e37186254b20cf51d3926d0e5b311e78a31ff9642276a7 -->
Implemented deterministic reopen impact over effective planner edges, including joint-unit external prerequisites, sequence suffixes, automatic/final gates, optional completed branches, and shortest explanatory paths. Added status ID --impact and exact affected-set validation; no state-changing cascade is performed. PYTHONPATH=src:tests python -m unittest test_impact -v passed all 9 tests (verification/0.6.0/impact-tests.log). A broader regression invocation exceeded the execution host timeout before finishing and is not counted as passing; the final suite will validate the combined release.
<!-- /task-completion: 02.01 cycle=cfd5c5fda8af4ab7aee6cb8ae1c12860 e534d9581e665b0678e37186254b20cf51d3926d0e5b311e78a31ff9642276a7 -->

<a id="todo-02-02"></a>
## 02.02 — Implement reopen with a reason, preserved evidence, and a new completion cycle

### Completion recorded 2026-09-16T02:51:54+00:00

Canonical task: [02.02](TASKS.md#todo-02-02). Recorded without Git history.

<!-- task-completion: 02.02 cycle=652276a1cf534fe49644c35a873faac6 57c578b249f22e98fd19d96a60e125d2232202a513f10c397dc2b3edbd969e82 -->
Delivered reopen ID --reason TEXT with exact --also decisions, read-only previews, immutable completion journals, preserved unrelated selections/deferrals, and new completion cycles on subsequent done. State schema 5 retains correction events and localized recovery receipts. Same-request retries and sync recover every changed-file boundary without overwriting edited inputs. 18 focused reopening/recovery tests passed (verification/0.6.0/reopen-tests.log), including 64 before/after/retry/sync subcases plus completed-restoration boundaries. Initial recovery assertions incorrectly expected an unchanged TODO to be written for completed restoration; split pending/completed fixtures and reran successfully. Ordinary done still requires a message or --no-message; old evidence cannot certify a manually rechecked explicit reopen.
<!-- /task-completion: 02.02 cycle=652276a1cf534fe49644c35a873faac6 57c578b249f22e98fd19d96a60e125d2232202a513f10c397dc2b3edbd969e82 -->

### Completion recorded 2026-09-16T02:57:27+00:00

Canonical task: [02.02](TASKS.md#todo-02-02). Recorded without Git history.

<!-- task-completion: 02.02 cycle=386dac0af82a476984cc00f8f2a61061 29fc8c5e81f456fc794f23ff01497b7584540b79e38ffce9c3ddfb9def81e39a -->
Completed the reopened receipt-integrity repair. The retained reproduction in verification/0.6.0/receipt-review-regression.json showed that changing only a pending rationale had been accepted. Added intent_sha256 over all receipt fields, explicit malformed/well-formed metadata mutation regressions, and semantic re-derivation that refuses arbitrary edits even after recomputing hashes. PYTHONPATH=src:tests python -m unittest test_reopen test_lifecycle_recovery -v passed all 20 tests (verification/0.6.0/correction-final.log), including every changed-file boundary, exact retries, sync recovery, and repeated interruption. Used queuetie reopen/select/done on this actual task; its earlier completion evidence remains intact and this completion has a new cycle.
<!-- /task-completion: 02.02 cycle=386dac0af82a476984cc00f8f2a61061 29fc8c5e81f456fc794f23ff01497b7584540b79e38ffce9c3ddfb9def81e39a -->

<a id="todo-02-03"></a>
## 02.03 — Restore a removed task as the same archived identity

### Completion recorded 2026-09-16T02:57:30+00:00

Canonical task: [02.03](TASKS.md#todo-02-03). Recorded without Git history.

<!-- task-completion: 02.03 cycle=2a5387106eb042b8bd9673da4ad16024 1f5a6d4c59f6bcdef9859b49b307e84a3db5d6b0ade47093a50c73e14de81927 -->
Delivered restore for the same archived identity with exact retained-marker placement, original UTF-8/CRLF definition and historical completion state, graph/gate/unit checks, explicit conflict refusal, exact retry semantics, and recoverable publication. No old selection, deferral, or sequence membership is automatically reinstated; DONE remains byte-identical. Current removals retain real operation identities and each archived definition in schema-5 history; older archives retain unknown IDs honestly. Seventeen restoration/removal tests passed in verification/0.6.0/restoration-final.log; the added completed-joint-peer prerequisite case passed in verification/0.6.0/history-final.log. Correction recovery tests cover both pending and completed restoration. Fixed a regression that unnecessarily required creating/restoring DONE before removing pending work with no retained evidence; the original no-journal-creation test is preserved and passing.
<!-- /task-completion: 02.03 cycle=2a5387106eb042b8bd9673da4ad16024 1f5a6d4c59f6bcdef9859b49b307e84a3db5d6b0ade47093a50c73e14de81927 -->

<a id="todo-02-04"></a>
## 02.04 — Expose completion and lifecycle history through status

### Completion recorded 2026-09-16T02:57:35+00:00

Canonical task: [02.04](TASKS.md#todo-02-04). Recorded without Git history.

<!-- task-completion: 02.04 cycle=96865d19a6c34361a7d054e17d6b162c f584f30d2c75a810b1b96ee81f529b71041df6b725d8e9572f91a0675fc0b9c3 -->
Delivered status ID --history for live, reopened, completed, and removed tasks. Human/JSON views expose exact completion payloads and omission markers, correction reasons, real operation/cycle identities, captured provenance, archived definitions and retained journal context. Unknown historical fields remain unknown; completion positions preserve event order even with identical timestamps. Current live completion is separated from archived completion. The latest focused run passed all 10 history cases plus the restoration joint-prerequisite regression (verification/0.6.0/history-final.log). Cases verify multi-cycle messages, removal/restoration, legacy digest-only and archive records, malformed data, mode conflicts, no file/mtime changes, and no missing-lock creation. Used the history view to inspect the real reopened 02.02 development task.
<!-- /task-completion: 02.04 cycle=96865d19a6c34361a7d054e17d6b162c f584f30d2c75a810b1b96ee81f529b71041df6b725d8e9572f91a0675fc0b9c3 -->

<a id="todo-g02-1"></a>
## G02.1 — Verify correction and history through ordinary commands

### Completion recorded 2026-09-16T03:04:18+00:00

Canonical task: [G02.1](TASKS.md#todo-g02-1). Recorded without Git history.

<!-- task-completion: G02.1 cycle=5d8faca1f34f433298d94654b0a811f1 8865f87e50eb8b1d0023d8a370881d0ddf5304af6297b0420520a4453f7e4b7e -->
Delivered the lifecycle sequence in queuetie 0.6.0 after 02.01–02.04 completed. Actual public commands now combine exact affected-item decisions, reasoned reopening, distinct later completion cycles with identical messages, same-identity archival restoration, and read-only history. TASKS remains authoritative, TODO reflects pending work, DONE retains all earlier evidence, and no pending receipt remains.

Verification: `python scripts/test.py` passed all 303 tests, zero failures/errors/skips, on Linux x86-64 with Python 3.13.5 and Git 2.47.3. All 246 prior test methods remain, with 57 new methods; original Plymux fixtures are byte-for-byte unchanged. The suite includes actual isolated wheel build/install and installed-command lifecycle, explicit affected sequence/gate decisions, receipt fault injection/recovery, and independent state/note preservation. Final results: [verdict](verification/0.6.0/result.json), [full log](verification/0.6.0/unittest.log), and [preservation checks](verification/0.6.0/preservation.json).

A separate fresh-directory source-wrapper scenario passed 31 command outcomes with configured nested paths, completed sequence and gate, exact consent, dry-run/no-write rejection, unchanged independent active work, identical-message cycles, removal/restoration without implicit sequence membership, and interruption after TASKS publication followed by sync and exact retry. [Command transcript and assertions](verification/0.6.0/gate-acceptance.json). The real project also used reopen/select/done to repair 02.02 after receipt review found an unbound rationale; both completion identities and the correction reason remain in history.

Product/test sources were unchanged during the final full run; intentional self-tracking and contributor-example changes are recorded separately. macOS and Python 3.11 runtime were not executed and remain in 07.01; discovery, capture, waiting, polish, release, and optional follow-up sequences are not completed by this gate. No test was run by the completion command itself.
<!-- /task-completion: G02.1 cycle=5d8faca1f34f433298d94654b0a811f1 8865f87e50eb8b1d0023d8a370881d0ddf5304af6297b0420520a4453f7e4b7e -->

<a id="todo-03-01"></a>
## 03.01 — Build a deterministic inventory of live and archived task records

### Completion recorded 2026-09-16T04:03:04+00:00

Canonical task: [03.01](TASKS.md#todo-03-01). Recorded without Git history.

<!-- task-completion: 03.01 cycle=b051f60d6c3a4c1791ccd563d563807d 0f239569442dc249cfd93e462be82a52ceb3318053a93b80c58b3a0942424736 -->
Implemented a shared, detached inventory/status row with explicit lifecycle state, eligibility, group/sequence, metadata and archive provenance. status --all inventories all live/done/removed/optional identities without changing scheduling. Validated archived Task objects are reused instead of reparsing archives per row. Corrected completed joint-unit members being labelled active. All 11 focused tests passed (verification/0.7.0/inventory-tests.log): mixed eligibility, archive/CRLF/Unicode, ordering, no duplicate joint members, coherent snapshots, no mutable aliases, no-reparse reads, CLI JSON/human parity and byte/mtime preservation. A test fixture initially changed an archive timestamp without updating its preserved history; repaired the fixture to use real removal operations at controlled times, not weakened archive validation. docs/DISCOVERY.md specifies the row contract. Full regression and installed integration verification belongs to G03.1.
<!-- /task-completion: 03.01 cycle=b051f60d6c3a4c1791ccd563d563807d 0f239569442dc249cfd93e462be82a52ceb3318053a93b80c58b3a0942424736 -->

<a id="todo-03-02"></a>
## 03.02 — Add title and description search, practical filters, and predictable result limits to status

### Completion recorded 2026-09-16T04:05:28+00:00

Canonical task: [03.02](TASKS.md#todo-03-02). Recorded without Git history.

<!-- task-completion: 03.02 cycle=0d993428704f46bca4283c919413d0b4 e6c3ab067e3fa7b9af27a7ac12fc45974a9067d1cec4253c962fc29b646e54d5 -->
Implemented literal title/description search plus repeated lifecycle-state/group filters (OR within a category, AND across categories), inclusive priority bounds, stable catalogue/ID/priority/title ordering, and limit/offset pagination. Unicode NFC plus case folding matches composed/decomposed café and Straße/STRASSE without accent stripping or regex interpretation. JSON reports complete inventory totals, matched/displayed counts, normalized filters, and next_offset; unknown groups and incompatible item/sequence/filter modes fail without writes. All 26 inventory/discovery tests passed, including 15 new query cases (verification/0.7.0/search-tests.log). All 37 command, lifecycle-impact and history regressions also passed (discovery-prerequisite-regressions.log). Used public status filters on queueties own catalogue; docs/DISCOVERY.md documents semantics, sorting, pagination and limitations.
<!-- /task-completion: 03.02 cycle=0d993428704f46bca4283c919413d0b4 e6c3ab067e3fa7b9af27a7ac12fc45974a9067d1cec4253c962fc29b646e54d5 -->

<a id="todo-03-03"></a>
## 03.03 — Explain reverse dependencies, sequence position, and what a task would unblock

### Completion recorded 2026-09-16T04:08:07+00:00

Canonical task: [03.03](TASKS.md#todo-03-03). Recorded without Git history.

<!-- task-completion: 03.03 cycle=92fd007a71904579ad7acb23a055f89d d8aace4778d5ee1558fcb4e7bd5be66918c3506b55b97045831e8e4d161461bf -->
Implemented status ID --dependencies with structural direct/transitive dependants, deterministic shortest paths, all relationship kinds, inherited joint-unit prerequisites, nonblocking internal references, and actual named sequence position/next pending member. The conditional completion simulation changes only the addressed checkbox and uses the planners own blockers/deferrals: second prerequisites, unfinished partners, gates, optional exclusions and unexpired deferrals cannot silently disappear. Newly prerequisite-ready and newly selectable work units are distinct; archived and already-completed records do not unlock work. Shared reverse/path helpers are reused by reopening impact without changing its behavior. All 37 dependency/impact/inventory tests passed (verification/0.7.0/dependencies-tests.log), including 17 new cases covering diamonds, gates, sequences, joint units, optional/deferred work, archives, staged-plan agreement and read-only human/JSON views. Used the new view on 03.03 itself; its only newly selectable unit is G03.1. Documented semantics in docs/DISCOVERY.md.
<!-- /task-completion: 03.03 cycle=92fd007a71904579ad7acb23a055f89d d8aace4778d5ee1558fcb4e7bd5be66918c3506b55b97045831e8e4d161461bf -->

<a id="todo-g03-1"></a>
## G03.1 — Verify catalogue discovery without changing scheduling semantics

### Completion recorded 2026-09-16T04:19:47+00:00

Canonical task: [G03.1](TASKS.md#todo-g03-1). Recorded without Git history.

<!-- task-completion: G03.1 cycle=3d649e745d0a4effbdd6aebeb7e20d29 36b7893223f9ee24c1ec3419c06b5e30ee82752501e20ba137db0759733cd15f -->
Delivered queuetie 0.7.0 catalogue discovery through the public status command, without adding aliases or changing the planner's scheduling rules or state schema 5.

- 03.01 supplies a detached, deterministic inventory of live and archived identities, with lifecycle state separate from current eligibility, accurate totals, saved archive provenance, and shared single-item status fields.
- 03.02 adds literal NFC/case-folded title and description search, including removed items, repeated lifecycle/group filters, inclusive priority bounds, stable sorting, and explicit limit/offset pagination. Invalid view combinations and malformed values fail without mutation.
- 03.03 explains effective prerequisites and reverse-dependency paths, original edge ownership, sequence position and outstanding members. Its conditional one-item completion reports prerequisite-ready work separately from selectable work; other prerequisites, joint partners, optional policy, and deferrals are not implicitly satisfied.

Verification: `python scripts/test.py` passed all **348 tests**, with zero failures, errors, or skips on Linux x86-64 / Python 3.13.5. This retains all 303 previous test methods and adds 45; the four original Plymux fixtures and frozen seed are unchanged. The isolated installed-wheel test actually ran, including the same discovery acceptance scenario as the source CLI. [Full result](verification/0.7.0/result.json), [full log](verification/0.7.0/unittest.log), and [preservation check](verification/0.7.0/preservation.json).

`python verification/0.7.0/gate_acceptance.py` passed **43 command outcomes** through the actual Bash/venv wrapper in a fresh custom-path project. It combines pending, completed, removed and optional items; searches a forgotten Unicode phrase; checks filters, pagination and reverse dependencies; verifies byte/mtime preservation for reads and refused commands; preserves handwritten DONE notes; and compares a conditional newly-ready prediction with the actual result of one completion. [Command transcript and assertions](verification/0.7.0/gate-acceptance.json). The populated-source integration also passed with the full 391-task Plymux fixture, and hash-seed probes produced identical results without file changes. [Focused integration](verification/0.7.0/discovery-integration.result.json), [determinism](verification/0.7.0/determinism.json).

All runtime/test inputs were unchanged during the passing full run. The full suite includes prior lifecycle, interruption recovery, concurrent readers/writers, sequence, journal, comparison, offline wrapper/bootstrap and package regressions. Current project work was selected and completed using queuetie's own commands; completing this gate clears its active selection and regenerates TODO. Historical completion messages remain intact.

Limits: macOS and the minimum Python 3.11 runtime were not executed here (tracked in 07.01); a Python 3.11 grammar check is not runtime evidence. Offset pages are separate snapshots, not persistent cursors across intervening edits. Remaining capture, waiting, polish, release and optional tasks remain pending. The exact final archive receives a separate fresh-extraction check after this completion and packaging; that later report is not claimed by this message.
<!-- /task-completion: G03.1 cycle=3d649e745d0a4effbdd6aebeb7e20d29 36b7893223f9ee24c1ec3419c06b5e30ee82752501e20ba137db0759733cd15f -->

