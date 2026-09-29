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

<a id="todo-04-01"></a>
## 04.01 — Allocate stable automatic task IDs under the existing writer lock

### Completion recorded 2026-09-16T04:45:27+00:00

Canonical task: [04.01](TASKS.md#todo-04-01). Recorded without Git history.

<!-- task-completion: 04.01 cycle=40337ff41d53423fb4c63d06b5c11016 d4a1ed5f57428c42bde572cebb3e53c55e2d1b95f08a78fdec1a96cd0666dabe -->
Implemented locked automatic numbered-ID allocation in allocation.py and add_task, exposed actual assigned identity in CLI/JSON and the returned snapshot. Accounts for live/archived IDs, retained anchors, descendant prefixes, numeric gaps, and leading zeros without integer conversion limits. Documents no group rollover and inspection/sync after interrupted creation in docs/CAPTURE.md. PYTHONPATH=src:tests python -m unittest test_allocation -v passed all 14 tests, including eight simultaneous CLI additions, Unicode, a 4,500-digit component, completed gates and before/after-publication faults; evidence: verification/0.8.0/allocation-tests.log. Linux Python runtime only; full suite and capture integration remain to run.
<!-- /task-completion: 04.01 cycle=40337ff41d53423fb4c63d06b5c11016 d4a1ed5f57428c42bde572cebb3e53c55e2d1b95f08a78fdec1a96cd0666dabe -->

<a id="todo-04-02"></a>
## 04.02 — Make a three-task project usable without learning gates or work units

### Completion recorded 2026-09-16T04:48:41+00:00

Canonical task: [04.02](TASKS.md#todo-04-02). Recorded without Git history.

<!-- task-completion: 04.02 cycle=e4f59c35f89a44919d8def496ed469c7 b4c0f87734ba032184af479e4b40a5e753fe5d729f4af3bafca1fbf6e703b874 -->
Delivered title-only newcomer capture, explicit --group and --parent choices, same-publication sequence append, and conflict rejection. Children are fresh identities of live non-gate parents, not implicit prerequisites or inherited completion; optional groups remain excluded until explicitly enabled for scheduling/completion. Documented defaults and exact minimal workflow in docs/CAPTURE.md. Allocation/capture/command suite passed 41 tests with stable source inputs (verification/0.8.0/capture-combined.log). Real source-wrapper plus isolated offline-installed wheel passed 20 command outcomes, including title-only three-task workflow and child capture (verification/0.8.0/newcomer_smoke.json); installed package location confirmed outside source. Earlier short tool timeout interrupted a development test invocation without a complete verdict; only the complete rerun is passing evidence.
<!-- /task-completion: 04.02 cycle=e4f59c35f89a44919d8def496ed469c7 b4c0f87734ba032184af479e4b40a5e753fe5d729f4af3bafca1fbf6e703b874 -->

<a id="todo-04-03"></a>
## 04.03 — Read description and completion-message files from standard input with dash

### Completion recorded 2026-09-16T04:51:52+00:00

Canonical task: [04.03](TASKS.md#todo-04-03). Recorded without Git history.

<!-- task-completion: 04.03 cycle=95e08f74ae5140b5b1aa891f4b86d2a7 ae433a567e0ece5fed030e164dd50e01b2f9c67537ef4022390b9d11f4677a44 -->
Implemented shared UTF-8 text acquisition before writer locking for task and sequence descriptions and completion messages. Exact string dash reads stdin once; ./- and Path objects remain real files. Revalidates configuration/file bindings after acquisition, retaining managed-path and hardlink protections. Empty descriptions clear; empty messages, invalid UTF-8/NUL and reserved structure reject without publication. PYTHONPATH=src:tests python -m unittest test_text_input test_product test_completion_cycles test_sequences -v passed all 92 tests with unchanged runtime/test inputs (verification/0.8.0/text-input.log and text-input.result.json). New cases cover CRLF/Unicode/file equivalence, empty and broken inputs, literal filenames, configuration races, and an actual pipe barrier proving an independent completion finishes before pipe EOF. This completion itself is recorded through --message-file -.
<!-- /task-completion: 04.03 cycle=95e08f74ae5140b5b1aa891f4b86d2a7 ae433a567e0ece5fed030e164dd50e01b2f9c67537ef4022390b9d11f4677a44 -->

### Completion recorded 2026-09-16T05:12:50+00:00

Canonical task: [04.03](TASKS.md#todo-04-03). Recorded without Git history.

<!-- task-completion: 04.03 cycle=a5da63ea4b1946729eacfd7defa170a8 de5d2a0627844a60be5e99616f5e0a9017594fda783116c80524a29e6275553b -->
Revalidated stdin authoring after gate review reproduced a traceback when fd 0 was closed. The input reader now rejects an unavailable stream and wraps already-closed-stream errors as clean workflow errors, with exit 2 and no managed-file changes. Earlier completion evidence is preserved, not replaced.

The repaired [input/editor run](verification/0.8.0/stdin-repair.log) passed all 45 tests; the final [full suite](verification/0.8.0/unittest.log) passed 417 tests with zero failures, errors or skips on Linux x86-64 / Python 3.13.5. Input hashes did not change during either run. Regressions include actual Bash closed-fd stdin, programmatic None/closed streams, strict UTF-8 and CRLF, literal ./-, slow input with an independent writer, reserved text and no-mutation refusals. The final wrapper scenario also passed on this repaired source. Python 3.11 and macOS remain unexecuted task 07.01.
<!-- /task-completion: 04.03 cycle=a5da63ea4b1946729eacfd7defa170a8 de5d2a0627844a60be5e99616f5e0a9017594fda783116c80524a29e6275553b -->

<a id="todo-04-04"></a>
## 04.04 — Add explicit editor authoring with optimistic conflict detection

### Completion recorded 2026-09-16T04:54:45+00:00

Canonical task: [04.04](TASKS.md#todo-04-04). Recorded without Git history.

<!-- task-completion: 04.04 cycle=278e10e65963441c99786745db0ecb5d 83ffd0894f2aa0a6a79a19f6661fdd617b191e2d20e54aba94cdfe23f6e2dfa4 -->
Implemented explicit --editor authoring for task/sequence descriptions and task completion using VISUAL then EDITOR, argv parsing without shell evaluation, private 0700 draft directories and 0600 seed files. Editor sessions hold no project writer lock; ordinary operations revalidate target definition, effective relationships, configuration/policy and recorded lifecycle state under the lock. Unrelated writes survive; stale edits and complete/reopen ABA transitions refuse. Successful drafts are removed; errors preserve recoverable text; blank messages still fail. PYTHONPATH=src:tests python -m unittest test_authoring -v passed 25 real-editor/concurrency and focused tests with stable source inputs (verification/0.8.0/authoring.log and authoring.result.json). The first test run exposed an overbroad subprocess mock that interrupted Git preflight rather than editor execution; that test fixture was corrected and the complete rerun passed. This completion message is itself authored through --editor; integrated installed capture acceptance remains G04.1.
<!-- /task-completion: 04.04 cycle=278e10e65963441c99786745db0ecb5d 83ffd0894f2aa0a6a79a19f6661fdd617b191e2d20e54aba94cdfe23f6e2dfa4 -->

### Completion recorded 2026-09-16T05:12:52+00:00

Canonical task: [04.04](TASKS.md#todo-04-04). Recorded without Git history.

<!-- task-completion: 04.04 cycle=fa8ad940c3f7489193248111849c6716 19c2ffeba040d3e131444ccecd9bc75266b928ae503e22ccc0147cc4301c3269 -->
Revalidated explicit editor authoring after the stdin prerequisite correction, retaining the original completion and reopening events. The implementation still runs the chosen VISUAL/EDITOR outside project locks with private drafts, no shell interpolation, target/lifecycle/configuration validation at publication, and recovery draft retention on rejection.

The fresh [input/editor run](verification/0.8.0/stdin-repair.log) passed all 45 tests, including 30 editor tests. The final [full suite](verification/0.8.0/unittest.log) passed 417 tests with no failures, errors or skips. Coverage includes real process barriers, unrelated writer progress, target edit/removal-restoration/sequence conflicts, delayed ID allocation, private modes, atomic saves, cancellation, invalid/nonregular output, cleanup errors, and edited-completion recovery after interruption without rerunning the editor. The installed wheel and [fresh source wrapper](verification/0.8.0/wrapper-gate-final.log) both exercised the combined capture scenario. This completion message was itself submitted through --editor using the deterministic bundled editor fixture. No macOS or Python 3.11 execution is claimed.
<!-- /task-completion: 04.04 cycle=fa8ad940c3f7489193248111849c6716 19c2ffeba040d3e131444ccecd9bc75266b928ae503e22ccc0147cc4301c3269 -->

<a id="todo-g04-1"></a>
## G04.1 — Verify lightweight capture and composable authoring

### Completion recorded 2026-09-16T05:12:53+00:00

Canonical task: [G04.1](TASKS.md#todo-g04-1). Recorded without Git history.

<!-- task-completion: G04.1 cycle=a061a476a256483b8ffd4ff6ab33beb6 5fcf45b7b67c2b3514254318144284e6c285eb8f13a3d5bb8b9343b8ccbde412 -->
The complete capture sequence is delivered through public commands: title-only automatic IDs, group/child identities without hidden dependencies, sequence append, piped descriptions/messages, and explicit editor authoring with conflict preservation. All four implementation items are complete after explicit correction and revalidation of the unavailable-stdin gate finding.

The final [full suite](verification/0.8.0/unittest.log) passed 417 tests, zero failures/errors/skips, including real offline wheel installation and the source/installed capture integration. The repaired [fresh-wrapper acceptance](verification/0.8.0/wrapper-gate-final.log) passed the 39-command capture scenario with actual venv creation/reuse. The shared scenario exercises a fresh no-Git three-task workflow, populated sequences/archives, four simultaneous automatic additions, Unicode piped text, editor completion, independent writer progress, stale draft refusal, retained handwritten DONE notes and strict/generated validation with no pending receipt. [Preservation checks](verification/0.8.0/preservation.json) retain all 348 previous test methods, original Plymux bytes, and the frozen backlog seed. All tested source inputs stayed unchanged during the final full run; only final tracker completions follow it.

Build is queuetie 0.8.0 on Linux x86-64 / Python 3.13.5. Source and installed workflows use the same runtime with no new dependencies or verbs; state schema remains 5. macOS and Python 3.11 execution remain pending in 07.01. Waiting, polish, release and optional roadmap items are not completed by this gate. Earlier interrupted development runs are retained but not counted as passing results. Final exact-ZIP checks are a separate distribution record, not presumed evidence here.
<!-- /task-completion: G04.1 cycle=a061a476a256483b8ffd4ff6ab33beb6 5fcf45b7b67c2b3514254318144284e6c285eb8f13a3d5bb8b9343b8ccbde412 -->

<a id="todo-05-01"></a>
## 05.01 — Support indefinite reasoned deferral in ordinary and Git-backed projects

### Completion recorded 2026-09-16T06:11:12+00:00

Canonical task: [05.01](TASKS.md#todo-05-01). Recorded without Git history.

<!-- task-completion: 05.01 cycle=efadab715eb24a9b8a78146f72c4e664 933985973778b3ef847b7ce24b98520de6251b115f4348bafe1802ab9d9ae740 -->
Implemented reasoned indefinite waiting as the same default in ordinary directories, unborn repositories, and Git-backed projects. `--indefinite` explicitly chooses that mode; `--for-commits N` remains the separate positive, real-first-parent lifetime. No Git repository or synthetic commit is created.

- Shared deferral validation/evaluation/labels cover status, history, plans, prerequisite-ready views, joint work units, dependency explanations and generated TODO. Indefinite commit counts are null and human output says "until explicitly undeferred"; fallback visibility never virtually completes a deferred task or unlocks its dependants. Active work, optional opt-in and actual prerequisite guards remain enforced.
- State schema 6 retains mode/reason changes and explicit cancellation events. Old untagged commit records and removed archives retain their fields and values. Deferring and cancelling publish the current record and scheduling history together under the writer lock, then refresh TODO; neither writes TASKS or DONE. Exact same-mode/reason/HEAD retries do not append duplicate renewals. Completion, removal, reopening and restoration preserve history without resurrecting cancelled or archived waits.
- Verification: `python3 scripts/test.py` passed **455 tests, zero failures/errors/skips**, including all 417 inherited test methods and 38 additions. The 37 new focused deferral cases and shared 75-command scenario cover ordinary/unborn/real/rewritten Git histories, mode changes, prerequisites/sequences, current/optional/joint work, null labels, UTF-8/CRLF/custom paths, concurrency and publication faults. Source-distribution and isolated installed-wheel acceptance actually ran and passed. [Full log](verification/0.9.0/unittest.log); [actual result and input scope](verification/0.9.0/result.json).
- Additional evidence: the fresh Bash wrapper/venv gate passed **76 command outcomes**; **26** additional before/after completion/reopening/restoration recovery cases preserved schema-6 scheduling history. [Wrapper gate](verification/0.9.0/gate-acceptance.json); [recovery results](verification/0.9.0/schema6-recovery.json). All four original Plymux fixtures and the frozen backlog seed are unchanged. During the full suite only documentation wording and a module docstring were corrected; [executable-AST equivalence](verification/0.9.0/docstring-equivalence.json) and [exact changed identities](verification/0.9.0/documentation-only-changes.json) are recorded.
- The project's actual `defer 06.01 --reason ...` command exercised non-Git postponement while waiting-sequence acceptance was underway; that task is still pending and is to be explicitly released after G05.1. The real [development transcript](verification/0.9.0/development-commands.jsonl) records selection and progress.

Build: queuetie 0.9.0, Linux x86-64, Python 3.13.5. No new runtime dependency or top-level verb was added. macOS and Python 3.11 runtime execution remain 07.01; date waiting remains optional 90.01. No future capability is marked complete by this record.
<!-- /task-completion: 05.01 cycle=efadab715eb24a9b8a78146f72c4e664 933985973778b3ef847b7ce24b98520de6251b115f4348bafe1802ab9d9ae740 -->

<a id="todo-g05-1"></a>
## G05.1 — Verify consistent postponement and reconsideration behavior

### Completion recorded 2026-09-16T06:11:15+00:00

Canonical task: [G05.1](TASKS.md#todo-g05-1). Recorded without Git history.

<!-- task-completion: G05.1 cycle=ffab6d29f5634f8bb2dba6639c542030 9ed28dfad72b2e16a56df4c66a2e09c67694c658e9f84c089a91269ebc170cf9 -->
Verified the combined waiting delivery after 05.01 implementation and its stated prerequisites completed. Both indefinite waiting and explicit first-parent commit expiry work through ordinary public commands without treating postponement as completion or hiding actual prerequisites.

- `python3 scripts/test.py` passed **455 tests with zero failures, errors or skips**. The run includes the shared 75-command waiting scenario through the source CLI and again through the independently installed wheel, alongside inherited sequence, lifecycle, discovery, capture, journal/recovery and wrapper coverage. [Actual full-suite result](verification/0.9.0/result.json); [full output](verification/0.9.0/unittest.log).
- `python3 verification/0.9.0/gate_acceptance.py --output ...` passed **76 command outcomes** using a freshly copied source tree and actual newly created/reused Bash-wrapper venv. The fixture uses ordinary and unborn directories, real isolated Git commits/merge/amend, a sequence, blocked work, optional tasks, explicit cancellation and mode changes. Plans, statuses, history and TODO agree; finite fallback comes before indefinite work, no deferred filler unlocks a dependant, and handwritten DONE content and canonical definitions are retained. [Exact commands and results](verification/0.9.0/gate-acceptance.json).
- `python3 verification/0.9.0/schema6_recovery.py` passed **26 additional before/after publication interruptions** across completion, reopening and restoration, followed by supported recovery and strict checks. Scheduling events and independent waiting survive without schema downgrade or an archived wait silently reactivating. [Results](verification/0.9.0/schema6-recovery.json).
- The source-root project's pending 06.01 was deliberately deferred with the new non-Git default during this work; it is explicitly undeferred after recording this gate. That is use of the delivered capability, not completion of the interface-contract task. Both commands and their retained reasons are in the [development transcript](verification/0.9.0/development-commands.jsonl).

Evidence reuses the preceding focused results, actual full-suite run and installed-package checks rather than launching an unrelated campaign. During the full run three documentation files and one module docstring received wording-only corrections, with executable AST unchanged; the report identifies those exact inputs. Tested build: queuetie 0.9.0 on Linux x86-64, Python 3.13.5, Git 2.47.3. macOS and minimum-runtime execution are not claimed and remain 07.01. Dates/recurrence/reminders and the pending polish/release queue remain unimplemented. No unresolved waiting-sequence failure remains.
<!-- /task-completion: G05.1 cycle=ffab6d29f5634f8bb2dba6639c542030 9ed28dfad72b2e16a56df4c66a2e09c67694c658e9f84c089a91269ebc170cf9 -->

<a id="todo-06-01"></a>
## 06.01 — Specify and implement stable JSON success and error contracts

### Completion recorded 2026-09-16T07:05:11+00:00

Canonical task: [06.01](TASKS.md#todo-06-01). Recorded without Git history.

<!-- task-completion: 06.01 cycle=beb5aedda869430284ff215e325aead1 68203aa47b64bec7111c421e3366985422ebea153bc09eba01bac29ef71652a1 -->
Implemented the version-1 CLI result envelope and typed errors: stable codes distinguish unknown identity, invalid usage/data, prerequisites, conflicts, pending recovery, I/O and interruption without classifying English prose. Success goes to stdout; errors to stderr; comparison difference and no-recommendation exit meanings are retained. Publication diagnostics and retained editor drafts have structured details. Documented command/view data in docs/CLI-CONTRACT.md. Verification: verification/0.10.0/contract-final.log and .json record the passing focused contract and existing command tests; verification/0.10.0/contract-installed.json records a built and independently installed wheel passing all 23 real-command contract outcomes. Existing success consumers now read the data member; no old spelling, compatibility mode or runtime dependency was added. Final whole-suite verification follows at integration.
<!-- /task-completion: 06.01 cycle=beb5aedda869430284ff215e325aead1 68203aa47b64bec7111c421e3366985422ebea153bc09eba01bac29ef71652a1 -->

### Completion recorded 2026-09-16T07:44:23+00:00

Canonical task: [06.01](TASKS.md#todo-06-01). Recorded without Git history.

<!-- task-completion: 06.01 cycle=3274eaddb4004a61942940a9b08c1b84 fe95c1567f847f99b6d98bb4961c0f8349f5ac3e90d0e98649a7bdbf896fff5b -->
Delivered the version-1 JSON envelope for every canonical verb, with typed error codes, clean success/error streams, preserved compare/plan exit semantics, and conservative publication details. Fixed integration findings: redirected editor diagnostics no longer corrupt an error document (private draft/output paths are retained), missing files and closed stdin are I/O errors rather than invalid text, and duplicate stored definitions are invalid data. No deprecated spellings or alternate-output dispatcher were introduced.

Verification: all 526 tests passed with zero failures/errors/skips in [full verification](verification/0.10.0/unittest.log), including isolated installed-wheel invocation, every-verb contract checks, explicit input-I/O regressions and editor conflict/recovery. The earlier failed reproducer and interrupted preliminary run remain labelled development evidence, not passes. Runtime/test inputs were unchanged throughout the final run. Linux x86-64, Python 3.13.5; other platform/runtime execution remains in 07.01.
<!-- /task-completion: 06.01 cycle=3274eaddb4004a61942940a9b08c1b84 fe95c1567f847f99b6d98bb4961c0f8349f5ac3e90d0e98649a7bdbf896fff5b -->

<a id="todo-06-02"></a>
## 06.02 — Provide side-effect-free previews for consequential catalogue and lifecycle changes

### Completion recorded 2026-09-16T07:09:39+00:00

Canonical task: [06.02](TASKS.md#todo-06-02). Recorded without Git history.

<!-- task-completion: 06.02 cycle=d0ece46bdcdf4377b31880ac67592d53 b063d6aa0bab3eb2edefbee8461229dfe0f82bb00534ebe867cb667a08bdaab6 -->
Added shared side-effect-free proposals for task add/edit/done/remove/reopen/restore and sequence add/edit/remove. Previewing uses the executing validator, coherent read snapshots and final staged generation; reports exact catalogue diffs, field/file changes, dependency and eligibility effects, selection consequences and completion message or omission. Automatic candidate IDs and future event identities are explicitly unreserved. Previews never create lock files, receipts or evidence, and never recover a pending operation. Editor-plus-preview is rejected before project access. Verification: all 20 cases in verification/0.10.0/preview-focused-final.log passed, covering byte/mtime preservation, missing locks/projects, stdin, custom paths, CRLF, optional/gate/sequence guards, exact retries and changed prerequisites after preview. The first focused run caught a duplicated operation key in the missing-decisions report; it was corrected and the affected complete preview suite passed. Broad regressions and installed combined delivery remain part of G06.1.
<!-- /task-completion: 06.02 cycle=d0ece46bdcdf4377b31880ac67592d53 b063d6aa0bab3eb2edefbee8461229dfe0f82bb00534ebe867cb667a08bdaab6 -->

### Completion recorded 2026-09-16T07:44:27+00:00

Canonical task: [06.02](TASKS.md#todo-06-02). Recorded without Git history.

<!-- task-completion: 06.02 cycle=2b4c318d76594073a996859e394ee6b8 85575e6d1f1add4af79567ac5f16887a9d0de5dd4f1f24329ee6caae0de6d017 -->
Delivered --dry-run for task add/edit/done/remove/reopen/restore and sequence add/edit/remove using the same validated staged generation as publication. Reports identify changed fields/files, catalogue diff, graph/eligibility and selection consequences, normalized completion messages, and unreserved automatic candidates. Missing decisions remain explicit; previews neither write/create locks nor run editors/recovery. Application always reloads and revalidates.

Revalidated after the 06.01 error-stream correction: all 526 tests passed in [full verification](verification/0.10.0/unittest.log), including 20 dedicated preview cases and the installed combined scenario. Exact bytes/mtimes, no-op/retry behavior, pending operations, stale proposals, optional work, gates, stdin and custom paths are covered. No independent preview mutation implementation or reservation token was added.
<!-- /task-completion: 06.02 cycle=2b4c318d76594073a996859e394ee6b8 85575e6d1f1add4af79567ac5f16887a9d0de5dd4f1f24329ee6caae0de6d017 -->

<a id="todo-06-03"></a>
## 06.03 — Persist only useful project defaults with clear precedence

### Completion recorded 2026-09-16T07:11:18+00:00

Canonical task: [06.03](TASKS.md#todo-06-03). Recorded without Git history.

<!-- task-completion: 06.03 cycle=189553b4110a42ef8310adae8b65b29b c6f69357680b3b0ddcd87dc3ca9c39b821bf1d84ebe9005821de42506ae57499 -->
Implemented the optional queuetie.toml defaults table with exactly forecast_length, priority and group. Explicit CLI choices override project settings, then built-ins; explicit IDs/parents retain their own location. Every TODO renderer including completion and lifecycle recovery resolves the same forecast length, and bare status JSON reports effective defaults. Existing definitions and raw configuration are retained on repeated initialization. Invalid keys/types/ranges, including boolean integers, fail before publication. Verification: the defaults-focused run covers the 12 new configuration cases plus previews and contract regression cases; its recorded result is linked in verification/0.10.0/defaults-focused.json and .log. Cases include a nondefault add/done/sync/check cycle, all mutation renderers, custom paths, override precedence, invalid settings with no lock creation, and changed configuration during recovery. No general configuration editor or extra runtime dependency was introduced.
<!-- /task-completion: 06.03 cycle=189553b4110a42ef8310adae8b65b29b c6f69357680b3b0ddcd87dc3ca9c39b821bf1d84ebe9005821de42506ae57499 -->

### Completion recorded 2026-09-16T07:44:30+00:00

Canonical task: [06.03](TASKS.md#todo-06-03). Recorded without Git history.

<!-- task-completion: 06.03 cycle=843d92d5724e4ed2bc91e5d3b83fc789 cf6ad90b5bd0131231f7fcbfc6ff54dde95e640469ff1b6c0682930adbed4505 -->
Delivered only three optional queuetie.toml defaults: forecast_length, priority and group. Explicit flags override project settings, which override builtins. Every TODO generator, including recovery/lifecycle/sequence/advisory operations, shares forecast resolution; changes to group/priority affect only new tasks. Existing config bytes/comments and task identities remain intact. Invalid keys, booleans-as-integers, values and types fail before publication.

Revalidated after 06.01: all 526 tests passed in [full verification](verification/0.10.0/unittest.log), including 12 defaults cases and installed nondefault paths/settings. Tests cover every mutation renderer, partial settings, CLI overrides, config-preserving init, preview candidates and receipt/config conflicts. No generic configuration language or new verb was added.
<!-- /task-completion: 06.03 cycle=843d92d5724e4ed2bc91e5d3b83fc789 cf6ad90b5bd0131231f7fcbfc6ff54dde95e640469ff1b6c0682930adbed4505 -->

<a id="todo-06-04"></a>
## 06.04 — Ship lightweight shell completion for supported commands and identities

### Completion recorded 2026-09-16T07:15:46+00:00

Canonical task: [06.04](TASKS.md#todo-06-04). Recorded without Git history.

<!-- task-completion: 06.04 cycle=c80ecb97e6664e9c93db83aebadaf77c 8bfe0fed206da310ee70360c02969e938b6b09b4321d42b3c555313e4e1c6a7b -->
Delivered optional Bash completion backed by the actual parser and read-only project snapshots. Canonical verbs/options, fixed choices, lifecycle-appropriate IDs, sequence names, groups, dependencies and explicit affected-item decisions are suggested without executing descriptions or invoking the venv bootstrapper. The helper uses isolated no-bytecode Python, fails quietly for unavailable/corrupt projects, preserves filenames with spaces and does not create a missing writer lock. Added in-place install/removal instructions and source/wheel package-data declarations. Verification: all 18 tests in verification/0.10.0/shell-focused.log and .json passed, including actual Bash syntax/function execution, paths with spaces, absent locks, optional/active/deferred work, PYTHONPATH poisoning and inert command-like descriptions. Bash 5.2.37 on Linux was executed; macOS/Bash 3.2 and other shells were not. Installed asset and combined workflow verification follow at G06.1.
<!-- /task-completion: 06.04 cycle=c80ecb97e6664e9c93db83aebadaf77c 8bfe0fed206da310ee70360c02969e938b6b09b4321d42b3c555313e4e1c6a7b -->

### Completion recorded 2026-09-16T07:44:34+00:00

Canonical task: [06.04](TASKS.md#todo-06-04). Recorded without Git history.

<!-- task-completion: 06.04 cycle=89807287d0ce4efabe40a24f6d371550 1448daff0800e61f3146f11e13a9632cc360bb814e41c82efa98e924bd46b06d -->
Shipped an optional Bash asset and isolated read-only Python lookup in both source and wheel packages. Suggestions derive current verbs/flags/choices from the parser and offer relevant task/sequence identities, groups, dependencies and reopening decisions. Quoted paths with spaces work. Lookup never bootstraps a venv, repairs state or executes task prose. Missing/corrupt projects fail quietly; adding a sequence never suggests reusing an existing identity, and removal takes only its single sequence target.

Revalidated after 06.01: all 526 tests passed in [full verification](verification/0.10.0/unittest.log), including 18 Bash-completion cases and the installed package asset. Actual shell execution used Bash 5.2.37 on Linux. Bash 3.2-compatible syntax is provided, but macOS/Bash 3.2 execution is not claimed; no zsh/fish assets are shipped.
<!-- /task-completion: 06.04 cycle=89807287d0ce4efabe40a24f6d371550 1448daff0800e61f3146f11e13a9632cc360bb814e41c82efa98e924bd46b06d -->

<a id="todo-g06-1"></a>
## G06.1 — Verify the documented command contract for people and scripts

### Completion recorded 2026-09-16T07:44:37+00:00

Canonical task: [G06.1](TASKS.md#todo-g06-1). Recorded without Git history.

<!-- task-completion: G06.1 cycle=85adba210af44d7a8695894038eefddb 7cd83119b32bf22f46fcb10ae4f2130a238bb6d40e9d95b1c6e3a063d4b15326 -->
Accepted the combined command-contract delivery after 06.01–06.04 were complete. All 526 tests passed with zero failures/errors/skips in [full verification](verification/0.10.0/unittest.log); the isolated sdist/wheel installation test exercised the reusable installed command and packaged Bash asset outside the source checkout. The fresh source-wrapper integration separately passed all 64 command outcomes, with actual offline venv creation/reuse, in [gate evidence](verification/0.10.0/gate-final.json). Its 23-command contract scenario and 39-command nondefault polish scenario cover typed JSON failures, previews versus applied effects, configuration precedence, lifecycle cycles, lookup, journal retention and receipt closure.

The gate reused these unchanged-source results rather than treating completion recording as another test campaign. Both discovered JSON error-boundary defects were repaired and the full suite rerun. All 455 prior test methods and original Plymux/frozen-seed inputs are retained. The public vocabulary remains 15 canonical verbs; state schema remains 6 and there are no new runtime dependencies. Python 3.11/macOS/Bash 3.2 execution and remaining release work are not certified by this Linux/Python 3.13.5 gate.
<!-- /task-completion: G06.1 cycle=85adba210af44d7a8695894038eefddb 7cd83119b32bf22f46fcb10ae4f2130a238bb6d40e9d95b1c6e3a063d4b15326 -->

<a id="todo-07-01-1"></a>
## 07.01.1 — Deliver a reusable release-platform harness and honest per-row evidence

### Completion recorded 2026-09-16T14:52:10+00:00

Canonical task: [07.01.1](TASKS.md#todo-07-01-1). Recorded without Git history.

<!-- task-completion: 07.01.1 cycle=2288034f8c674a5bbcb309a99c4c99fe f4c405931f6f0ef0ffeef04c53b2b86db8a3fe92783239de50bd34a4132ebdf3 -->
Delivered the reusable one-row platform verifier, import-safe structured unittest reporter, explicit shell selection, prerequisite checks, source-copy/input identity verification, process-group timeout/interruption handling, and a manually triggered four-row Linux/macOS Python 3.11/3.13 workflow. The workflow is configuration only; no hosted row was executed.

Verification: `python scripts/test.py --pattern test_release_tools.py` passed all 20 focused cases. The actual clean-environment `scripts/verify_platform.py --expect-python 3.13 --expect-system Linux --expect-machine x86_64 --bash /bin/bash` run passed all 546 discovered tests with zero failures/errors/skips/expected failures/unexpected successes in 243.289 seconds. It includes the real source wrapper, isolated installed wheel and existing concurrency/recovery suites. See verification/0.11.0/harness-clean/result.json, unittest.json, inputs.json and unittest.log; both source and copied inputs remained unchanged.

Preflight exposed a wheel-detection issue: setuptools provides its own usable vendored wheel. The verifier now initializes the installed build backend before checking importability/version; this does not install anything. The clean test venv was prepared offline from byte-identical already-installed setuptools 82.0.1 and wheel 0.46.3 distributions; origins/hashes are recorded in verification/0.11.0/environment-setup.json. Two earlier prerequisite-error reports and an explicitly interrupted duplicate run are retained and are not passing evidence.

Linux x86-64 / CPython 3.13.5 / Bash 5.2.37 / Git 2.47.3 is the only executed row. Python 3.11 acquisition failed at DNS/download setup; macOS and Bash 3.2 were not executed. 07.01 and G07.1 remain pending. The release sequence now consumes this usable harness for package/docs work before its final platform acceptance; no support requirement was removed.
<!-- /task-completion: 07.01.1 cycle=2288034f8c674a5bbcb309a99c4c99fe f4c405931f6f0ef0ffeef04c53b2b86db8a3fe92783239de50bd34a4132ebdf3 -->

### Completion recorded 2026-09-16T14:58:27+00:00

Canonical task: [07.01.1](TASKS.md#todo-07-01-1). Recorded without Git history.

<!-- task-completion: 07.01.1 cycle=30aa5b2753e44d1cad24b06f2d83fdc8 a42f808f62b8aa73896ec4ba4fc964df30e674766a373792b444af445dbced32 -->
Refined the result-acceptance boundary found while reviewing the distribution verifier. Non-object reports, malformed counts, and boolean schema/discovery values now return a failed acceptance verdict rather than throwing an unstructured exception or accepting integer-like booleans.

Verification: `python -B scripts/test.py --pattern test_release_tools.py --json-report verification/0.11.0/harness-report-hardening.json` passed all 21 focused tests with zero failures, errors or skips. The preceding `verification/0.11.0/harness-clean/result.json` records an actual 546-test clean-copy run on Linux x86-64, Python 3.13.5, Bash 5.2.37; that earlier run predates this additional acceptance-boundary regression and is not presented as an exact final source run. The full packaged-source suite is still required for 07.02.

The reusable runner, individual outcomes, explicit runtime/system assertions, exact shell selection, clean source manifest and manual CI configuration are delivered. Actual Python 3.11/macOS/Bash 3.2 execution remains unavailable and is not certified; 07.01 and G07.1 stay open. Existing completion evidence is preserved through this explicit correction cycle.
<!-- /task-completion: 07.01.1 cycle=30aa5b2753e44d1cad24b06f2d83fdc8 a42f808f62b8aa73896ec4ba4fc964df30e674766a373792b444af445dbced32 -->

<a id="todo-07-02"></a>
## 07.02 — Verify complete source distributions and isolated installation without bundled runtime cruft

### Completion recorded 2026-09-16T15:02:59+00:00

Canonical task: [07.02](TASKS.md#todo-07-02). Recorded without Git history.

<!-- task-completion: 07.02 cycle=96caa26eb60f45eba29bc61c80205a9e 704e32e87ef9053f10f746c6254a7d203709197c143c9d8ca97b2bc00dfe723e -->
Delivered reusable `scripts/build_bundle.py` and `scripts/verify_bundle.py` using shared source selection. Complete source ZIPs include modules, tests, unchanged original fixtures, documentation/examples, requirements, executable wrapper, CI and authoritative self-tracking files, plus retained completion evidence. They exclude virtual environments, caches, local locks, build outputs and unrelated roots. Every member is bound by SHA-256, size and mode; fixed ordering/timestamps produce repeatable bytes for identical inputs. Existing outputs, source/version drift, missing inputs and nonexecutable wrappers are rejected. Extraction validates paths, uniqueness, modes, hashes and membership before executing trusted bundled code.

The distribution test now verifies every maintained input in the sdist, builds the wheel from its extraction, and runs the installed CLI from outside both source trees. It retains all older integration scenarios and adds the all-verb walkthrough and exact newcomer/maintainer examples.

Verification: 14 focused bundle tests and the isolated distribution test passed. Then `scripts/verify_bundle.py /mnt/data/qwork/queuetie-0.11.0-candidate.zip --output /mnt/data/qwork/candidate-verification` verified 391 packaged inputs, fresh wrapper bootstrap/reuse, the self-tracker, and the public-command walkthrough, and passed all 563 tests in 236.407 seconds with zero failures, errors, skips, expected failures or unexpected successes. Candidate evidence is in [result](verification/0.11.0/candidate/result.json), [full log](verification/0.11.0/candidate/unittest.log) and [input manifest](verification/0.11.0/candidate/inputs.json). All extracted inputs stayed unchanged. The final downloadable ZIP will have a distinct identity after these real tracking commands and will be verified separately.

All 526 prior test methods, the four Plymux fixture bytes, the frozen seed and prior completion/selection history are preserved; see [preservation](verification/0.11.0/preservation.json). No license was invented. Executed platform: Linux x86-64, Python 3.13.5, Bash 5.2.37. Missing Python 3.11/macOS execution remains 07.01, not a passed check.
<!-- /task-completion: 07.02 cycle=96caa26eb60f45eba29bc61c80205a9e 704e32e87ef9053f10f746c6254a7d203709197c143c9d8ca97b2bc00dfe723e -->

<a id="todo-07-03"></a>
## 07.03 — Close the core usability crosswalk and document the deliberate product boundary

### Completion recorded 2026-09-16T15:03:29+00:00

Canonical task: [07.03](TASKS.md#todo-07-03). Recorded without Git history.

<!-- task-completion: 07.03 cycle=6063229c3c064e209fb2f68834ffa54b 2e375a1695d8bd63d0108539841aa2926653e2ae99854e06fcdec4e24849d91b -->
Delivered [the core product crosswalk](docs/PRODUCT.md) mapping each required capability to its actual public interface, canonical task owner and focused tests. Updated README, contributor backlog, testing, platform and distribution instructions to the current implementation and staged release acceptance. Corrected stale automatic-ID ownership labels and removed obsolete current-release instructions that pointed to historical per-version verification scripts. Historical evidence itself remains intact.

The executable [newcomer](docs/examples/newcomer.sh) and [maintainer](docs/examples/maintainer.sh) examples use canonical verbs only. They distinguish illustrative messages from actual implementation evidence and demonstrate capture, sequence ordering, previews, lifecycle correction/history, indefinite waiting and restoration. Documentation explains TASKS/TODO/DONE/state authority, groups versus sequences and joint units, recovery limits, meaningful JSON errors, excluded optional work and the deliberate small-product boundary.

Verification: the candidate's complete 563-test run passed, including both exact examples through a fresh source-wrapper venv and through an isolated installed wheel built from the sdist. The same run executes the all-15-verb release walkthrough, custom paths, Unicode input, dependency rejection, retained handwritten history and optional-policy checks. Reused [candidate evidence](verification/0.11.0/candidate/result.json); no runtime/test/documentation input changed afterward. A focused final `scripts/test.py --pattern test_docs.py` rerun passed both tests in 7.982 seconds; see [report](verification/0.11.0/docs-acceptance.json) and [log](verification/0.11.0/docs-acceptance.log). Maintained local documentation links resolve; original task/DONE anchors remain valid.

The crosswalk explicitly identifies outstanding real Python 3.11/macOS execution in 07.01 and final acceptance G07.1. It does not claim either is complete. Group 90 remains optional and unimplemented; no accounts, cloud sync, calendars/reminders, time tracking, automatic task/test execution, AI agents, service sync, plugins or workflow scripting were added. These developer scripts verify queuetie itself, not user tasks.
<!-- /task-completion: 07.03 cycle=6063229c3c064e209fb2f68834ffa54b 2e375a1695d8bd63d0108539841aa2926653e2ae99854e06fcdec4e24849d91b -->

<a id="todo-90-01"></a>
## 90.01 — Optionally support simple defer-until dates without a scheduler

### Completion recorded 2026-09-16T16:16:13+00:00

Canonical task: [90.01](TASKS.md#todo-90-01). Recorded without Git history.

<!-- task-completion: 90.01 cycle=7c57c8bf0de84fb5b8d23987bc9ca145 f37ab5ca404b5ffe0fe72cc686ec3903741b3abf11c86875bf121ae096ba02a5 -->
Delivered optional UTC calendar-date waiting through the existing `defer` verb.

- `defer ID --until YYYY-MM-DD --reason TEXT` validates a real canonical ASCII ISO date and waits until 00:00 UTC on that date. Today and past dates explicitly mean reconsider now. Indefinite remains the default; date, indefinite and commit lifetimes are mutually exclusive. No scheduler, reminders, deadline system, new verb, alias or runtime dependency was introduced.
- [Date records and shared labels](src/queuetie/deferrals.py) retain reasons, original absolute dates, renewal/cancellation history and optional Git provenance. Date fields never masquerade as commit counts. Exact same-input retries do not renew a reached date. Current/archive/history/event validation rejects malformed modes and dates.
- [Snapshot capture](src/queuetie/snapshots.py) and the small [UTC clock seam](src/queuetie/clock.py) keep one UTC day per snapshot; staged changes reuse it. Status, dependency hypotheses, planning and TODO agree without virtually advancing dates when tasks finish. Mixed-unit lifetimes remain explicit conjunctions; incomparable calendar/commit waits use documented presentation groups rather than fabricated conversions.
- Active/optional/dependency guards, first-parent commit behavior, retained handwritten DONE text, cancellation and lifecycle semantics remain intact. Restoring an archived task never reinstates its archived wait. State-and-history publication, read-only inspection, concurrent writers, external-edit conflicts and interrupted completion/lifecycle recovery are covered.
- Verification: [full-tests.json](verification/0.12.0/full-tests.json) and [full-tests.log](verification/0.12.0/full-tests.log) record 595/595 passed, zero failures, errors, skips, expected failures or unexpected successes on Linux x86-64 / CPython 3.13.5 / Bash 5.2.37. All 563 previous test methods remain, plus 32 new cases. The full run includes source CLI, fresh-wrapper bootstrap and a wheel built from the extracted sdist and exercised outside source trees. Its installed path runs the shared [date scenario](tests/date_waiting_scenario.py).
- [Input stability](verification/0.12.0/full-input-stability.json) verifies all 135 maintained inputs stayed unchanged during the passing run. Four subsequent documentation-only clarifications passed both [documentation tests](verification/0.12.0/docs-final.json), including executable examples and local links. Runtime, test and build inputs were unchanged. Original Plymux fixtures and the frozen seed remain unchanged; [preservation evidence](verification/0.12.0/preservation-before-completion.json) identifies them.
- Development failures remain recorded: a human renewal-history formatter initially assumed all finite waits used commits and was repaired; a new test incorrectly expected reopening to cancel an uncancelled wait and was corrected to the existing contract. No failing or interrupted run is counted as passing evidence.

The [explicit scheduling decision](verification/0.12.0/date-task-description.md) allows this independent optional task to follow delivered G05.1 and 07.02 while real minimum-Python/macOS execution is unavailable. Tasks 07.01 and G07.1 remain open. This feature is not platform acceptance; Group 90 remains optional and the other optional tasks remain pending. No Python 3.11, macOS or Bash 3.2 execution is claimed. See [waiting semantics](docs/WAITING.md) and [actual environment](verification/0.12.0/environment.json).
<!-- /task-completion: 90.01 cycle=7c57c8bf0de84fb5b8d23987bc9ca145 f37ab5ca404b5ffe0fe72cc686ec3903741b3abf11c86875bf121ae096ba02a5 -->

<a id="todo-90-02"></a>
## 90.02 — Optionally append small progress notes without changing definitions or completion state

### Completion recorded 2026-09-16T17:40:27+00:00

Canonical task: [90.02](TASKS.md#todo-90-02). Recorded without Git history.

<!-- task-completion: 90.02 cycle=f52f585e80774e6f913bbba7f700f40f 89085e333f7722887b9eef515dd16ea4e9dab335a765d627fc3b8419f2b882a9 -->
Delivered append-only progress notes through one new canonical `note` verb and
`note_task` implementation entrypoint. Inline/file/stdin/editor input shares
validated authoring behavior; new observations require a live identity but no
scheduling or optional-group enablement. Notes publish only state, retaining
TASKS, TODO, DONE, active selection, deferrals and all prior evidence. Schema 7
stores explicit note IDs, exact payload hashes, UTC/Git provenance, optional
project-wide retry keys and structural history positions. Identical unkeyed calls
are distinct observations; exact keyed retries remain no-ops across completion,
reopening, removal and restoration. Conflicting key reuse rejects without writes.

History interleaves notes by captured completion/lifecycle positions, not wall
clock order, and labels notes `completion_evidence: false`. Dry-run previews are
side-effect free and revalidate on execution. Interruption before/after the single
atomic state replacement is covered; notes never finish unrelated recovery.
Shared editor conflicts preserve useful drafts. Other mutations preserve schema
7 and note history; no runtime dependency, alias, background scheduler or separate
managed file was added.

Focused verification on Linux x86-64 / Python 3.13.5 / Bash 5.2.37:
[38 note tests](verification/0.13/notes-tests.log) passed without failures, errors
or skips, covering state preservation, malformed data, keyed retries, history
ordering, publication faults, concurrency, Git, closed stdin, editor revisions,
custom paths, source CLI and fresh Bash/venv execution. The
[isolated distribution test](verification/0.13/distribution-tests.log) passed the
notes workflow using a wheel built from the extracted sdist. A further
[48 command/history/documentation regressions](verification/0.13/commands-history-docs-tests.log)
passed. These selected runs overlap the complete suite; no full-suite result is
claimed by adding their totals. Every one of the 595 prior test methods and all
original fixtures remain retained. Earlier wrapper/editor test-fixture failures
were repaired and their diagnostics preserved in the verification directory.

The final source ZIP will be checked by the maintained exact-archive verifier,
including a fresh extracted full-suite run; its external report is separate from
this focused completion evidence. The note contract and product boundary are in
[NOTES.md](docs/NOTES.md). Real minimum-Python/macOS execution (07.01) and final
core release acceptance (G07.1) remain open, not waived by this optional delivery.
<!-- /task-completion: 90.02 cycle=f52f585e80774e6f913bbba7f700f40f 89085e333f7722887b9eef515dd16ea4e9dab335a765d627fc3b8419f2b882a9 -->

<a id="todo-90-03"></a>
## 90.03 — Optionally apply narrowly scoped batch changes to explicitly named IDs

### Completion recorded 2026-09-16T19:12:40+00:00

Canonical task: [90.03](TASKS.md#todo-90-03). Recorded without Git history.

<!-- task-completion: 90.03 cycle=a8ef5d672092413d86f18708d915b8d9 6aa821ffb0f0a0a75595d61fc9bcd72a2789fbb2148f0d15cd825b852912a042 -->
Implemented explicit shared-field batch edits through `edit ID --also ID ...`, with no new verb, alias, runtime dependency, or state schema. All named targets and the combined final graph validate before the single atomic authoritative-catalogue replacement. This permits coherent joint-unit changes that would be invalid as intermediate single-member edits. Unknown, removed, duplicate, malformed, or conflicting members reject the whole request. New unmet dependencies on completed claims, including an unedited completed joint-unit peer, require explicit reopening.

Inline/file/stdin descriptions are shared and acquired once before locking. Multi-item editor sessions and sequence-container fanout are rejected. Previews reuse the same generation builder, name the full request and consequences, and perform no writes/recovery. JSON retains single-item results and supplies ordered `tasks`/`items` for a shared edit; shell completion offers unused live IDs. State, DONE, notes, deferrals and selections remain untouched by batch edits.

Publication/recovery: all edits enter TASKS together; TODO is derived and follows. Failures before/after both publications and conflicting editors were injected. Errors retain the complete target set and safe `sync` guidance without replaying fields over later changes. No extra receipt is needed for the one authoritative-file replacement; existing lifecycle/completion/removal receipts still block unrelated edits, and are not implicitly recovered. Existing explicit-set removal and affected-set reopening remain; completion still records one task and its own message, not copied evidence or a transaction script.

Verification: [the complete platform report](verification/0.14.0/platform/result.json) records all **663 tests passing** in one uninterrupted immutable clean-copy run, zero failures/errors/skips, unchanged copied/original inputs. All 633 prior test methods remain; 29 focused batch tests and one public integration test were added. The existing distribution test also runs this workflow through a wheel built from the extracted sdist outside the source trees. [Fresh wrapper results](verification/0.14.0/wrapper-verification.json) cover 38 command outcomes and actual venv creation/reuse. [Equivalence results](verification/0.14.0/equivalence.json) cover 24 LF/CRLF sparse-target cases. [The real-catalogue batch check](verification/0.14.0/plymux-batch.json) also edited two of the 391 Plymux tasks, preserving all 389 other definitions, all checkboxes, state and DONE. Original Plymux fixtures and frozen seed are unchanged. Early development fixture mistakes and tool-limited partial product runs remain in the evidence and are not counted as passing runs.

The [batch contract](docs/BATCHES.md), `tests/test_batch_edits.py`, `tests/batch_scenario.py`, and `tests/test_batch_integration.py` describe implementation and risk coverage. Queuetie used its own commands to select this work, append progress notes, preview and apply `edit 90.03 --also 90.04 --priority 220`, and record completion. Only 90.03 is closed by this message. Scheduling it on delivered 06.02/07.02/G02.1 foundations did not waive 07.01's real-platform requirements or G07.1's final acceptance. Python 3.11, macOS, and Bash 3.2 remain unexecuted; labels evaluation 90.04 remains pending.
<!-- /task-completion: 90.03 cycle=a8ef5d672092413d86f18708d915b8d9 6aa821ffb0f0a0a75595d61fc9bcd72a2789fbb2148f0d15cd825b852912a042 -->

<a id="todo-90-04"></a>
## 90.04 — Evaluate simple labels only after search and grouping reveal a concrete need

### Completion recorded 2026-09-16T20:08:18+00:00

Canonical task: [90.04](TASKS.md#todo-90-04). Recorded without Git history.

<!-- task-completion: 90.04 cycle=baf847be0e9f453d8ead3eefea9dec44 121eba0a7f58665f0bec5732964b118be69ace84d47725c180341ecac1a56a0b -->
## Decision and delivered behavior

Adopted a small optional task label set after a concrete self-tracker evaluation,
not an arbitrary custom-field framework. The recorded publication text search
returned 22 of 39 tasks; a chosen five-task publication review spans four
sequences. The publication-review label now records that exact chosen scope
without changing task prose or imposing ordering. The decision and boundaries
are documented in [Labels](docs/LABELS.md).

Implemented add/edit --labels (replace; empty clears; omitted preserves), repeated
status --label exact filters (OR within labels and AND with other categories),
normalized labels in human/JSON inspection, archived-label inspection and
restoration, semantic metadata comparison, shared-field batch editing, dry-run
reports and read-only Bash completion. Unicode NFC normalization before and after
case folding preserves canonical equivalence, including the reproduced Greek
combining-mark case. Reads do not rewrite manually formatted metadata; equivalent
edits are byte/mtime no-ops. Labels never affect priority, dependencies, sequence
ordering, gates, selection, waits, checkboxes or completion evidence. Label-only
edits leave current TODO, state and DONE unchanged.

No new top-level verb, alias, runtime dependency, label registry or state schema
was introduced. State remains schema 7. Catalogues with labels require 0.15.0+
so older readers reject rather than ignore the new optional field.

## Actual verification

The final stable-source Linux row passed all **692 tests** in one uninterrupted
run, with **zero failures, errors or skips**. Every one of the 663 previous test
methods is retained; 29 new methods cover labels and their integration. The row
ran from a clean copied source tree; both its copy and the source inputs remained
unchanged. Its [receipt](verification/0.15.0/linux-verified/result.json),
[per-case report](verification/0.15.0/linux-verified/unittest.json),
[full log](verification/0.15.0/linux-verified/unittest.log) and
[input identities](verification/0.15.0/linux-verified/inputs.json) are retained.

The full suite includes the same ordinary label workflow through source CLI,
fresh real Bash/venv bootstrap, and an isolated installed wheel built from the
extracted source distribution. The 391-task Plymux adoption case preserves all
389 unaddressed definitions, all checkboxes, TODO, state, journal and planning
while editing only two labelled definitions in a disposable copy. The four
original Plymux fixtures and frozen seed remain byte-identical to 0.14.0.
Concurrent edits, publication interruption, stale external edits, input validation,
Unicode equivalence, archive corruption, filtering/pagination and completed-gate
safety all pass. Earlier focused/integration results and the failing-then-repaired
Greek regression are retained in [the verification index](verification/0.15.0/README.md).

Executed environment: CPython 3.13.5, Linux x86-64, Bash 5.2.37 and Git 2.47.3.
Python 3.11 installation still failed at DNS resolution; no macOS or Bash 3.2
execution is claimed. The earlier deliberately interrupted row is not counted
as passing evidence. Required 07.01 and final gate G07.1 remain open. Group 90
stays optional. Completion of this adopted label feature does not waive platform
acceptance and does not certify unexecuted environments.
<!-- /task-completion: 90.04 cycle=baf847be0e9f453d8ead3eefea9dec44 121eba0a7f58665f0bec5732964b118be69ace84d47725c180341ecac1a56a0b -->

<a id="todo-08-01"></a>
## 08.01 — Validate deep dependency graphs without Python recursion

### Completion recorded 2026-09-16T21:16:09+00:00

Canonical task: [08.01](TASKS.md#todo-08-01). Recorded without Git history.

<!-- task-completion: 08.01 cycle=1ef7f94955904142b4b245c7066b5614 b30d66e21bac8daf4132287a69e60a5800f4773438d0d9b2f1f71a4ecd544b0c -->
Replaced recursive dependency DFS with an explicit iterator stack and active-path index; preserved deterministic concrete cycle witnesses, joint-unit rules and optional/gate validation. Six new scale regressions pass (verification/0.16.0/graph-after.json), including 2,500-task chains, deep cycle errors and a read-only 1,800-task public CLI check. Four of these reproduced RecursionError before the repair (graph-before.json). No recursion-limit adjustment or catalogue size cap was added; broad combined verification belongs to G08.1.
<!-- /task-completion: 08.01 cycle=1ef7f94955904142b4b245c7066b5614 b30d66e21bac8daf4132287a69e60a5800f4773438d0d9b2f1f71a4ecd544b0c -->

<a id="todo-08-02"></a>
## 08.02 — Plan using a per-call dependency frontier rather than whole-queue rescans

### Completion recorded 2026-09-16T21:17:11+00:00

Canonical task: [08.02](TASKS.md#todo-08-02). Recorded without Git history.

<!-- task-completion: 08.02 cycle=dcff194208f647e8a8a9b06098a622ea b44267b8ff8d8a8e6d35b654be5592a0a81c41f14844cd8fbb58a8cff2876450 -->
Moved advisory forecasting into planning.py with a disposable per-call dependency frontier, missing-prerequisite counts, and deterministic heap ranking. Blockers/waits are prepared once and only affected dependants are released; deferred alternatives never unlock work. Twelve focused tests pass (verification/0.16.0/planner-after.json), including full response parity against the frozen 0.15.0 planner for 45 seeded graphs, both optional-policy modes, four forecast lengths, joint/partial completion, gates/sequences, all wait modes and the 391-task Plymux fixture. Deterministic work-count bounds pass and failed against the original. Shared blocker membership uses a set without changing output ordering. Six deep-graph cases and 46 inherited workflow cases also passed; final combined suite and measured performance are owned by G08.1.
<!-- /task-completion: 08.02 cycle=dcff194208f647e8a8a9b06098a622ea b44267b8ff8d8a8e6d35b654be5592a0a81c41f14844cd8fbb58a8cff2876450 -->

<a id="todo-08-03"></a>
## 08.03 — Filter and paginate inventory before building detailed inspection rows

### Completion recorded 2026-09-16T21:18:48+00:00

Canonical task: [08.03](TASKS.md#todo-08-03). Recorded without Git history.

<!-- task-completion: 08.03 cycle=9928d638ec15481ea16d04e948759db0 4df2ab4bfb90f2cd43cb8d1ab6af7286c2e5d88a1081d8a7e98f3ab2ce57841e -->
Inventory now applies lifecycle/group/label/priority/literal-text filters, stable sorting and pagination to validated task references before constructing detailed detached rows. A one-result query hydrates one row rather than all 600; empty pages hydrate none, while total/matched counters and group errors remain truthful. Added the parser-validated description_start span and reused the existing whole-catalogue fence mask, eliminating repeat description parsing in inspection and edits. Ten new tests pass (verification/0.16.0/inventory-after.json), including 128 eager-reference combinations across archives/policy/Unicode/labels/sorting/pages, CRLF/fenced metadata, empty descriptions, re-edit offsets, and hidden-invalid-record validation. Four tests reproduced the previous redundant work. The twelve planner parity tests also pass with the change.
<!-- /task-completion: 08.03 cycle=9928d638ec15481ea16d04e948759db0 4df2ab4bfb90f2cd43cb8d1ab6af7286c2e5d88a1081d8a7e98f3ab2ce57841e -->

<a id="todo-08-04"></a>
## 08.04 — Isolate context reports and ignore fenced group-heading examples

### Completion recorded 2026-09-16T21:19:43+00:00

Canonical task: [08.04](TASKS.md#todo-08-04). Recorded without Git history.

<!-- task-completion: 08.04 cycle=06fbff122d83403b9bb7f4f59f247d2e f0f383bd5995da97961ac8d5e0434ded71de8c9bf0bfe8a2b292cdb3b21e12aa -->
Detached members and edge-kind lists at Tracker._task_detail, so full context inspection cannot mutate a validated graph. Group introductions are located in the common offset-preserving fence mask and sliced from original Markdown, preventing fenced fake groups/anchors from replacing or truncating real context. Eight focused regressions pass (verification/0.16.0/context-after.json); seven exposed old failures/errors. Both raw UTF-8/CRLF context and subsequent status/plan/dependency results are preserved. Candidate source probes confirm all three reproduced correctness defects are repaired and the forecast/inventory work reductions are present; combined full-suite/installed delivery remains G08.1.
<!-- /task-completion: 08.04 cycle=06fbff122d83403b9bb7f4f59f247d2e f0f383bd5995da97961ac8d5e0434ded71de8c9bf0bfe8a2b292cdb3b21e12aa -->

<a id="todo-g08-1"></a>
## G08.1 — Verify the combined hardening delivery and package measured evidence

### Completion recorded 2026-09-16T21:54:13+00:00

Canonical task: [G08.1](TASKS.md#todo-g08-1). Recorded without Git history.

<!-- task-completion: G08.1 cycle=b20fbe64069f4fc1935dfca4420d16b7 506f66edd6d34aa24e93d1a11f08e0903db7a3f2e88a5fde26890b84bc2574c8 -->
Combined hardening delivery verified: 08.01–08.04 reproduce and repair deep-DAG recursion, repeated forecast scans, eager inventory materialization, and context ownership/fence bugs. All 730 discovered tests passed in one uninterrupted full-suite invocation from a fresh candidate ZIP, with zero failures, errors or skips; see verification/0.16.0/full-suite.json and full-suite.log. The candidate verifier checked 617 packaged hashes/modes, fresh wrapper/venv reuse, strict tracker validation and the 35-command all-verb workflow; the suite exercised an isolated wheel built from the extracted sdist including the deep-catalogue scenario. All extracted inputs remained unchanged. The 692 original test methods and fixtures/seed/history are preserved; 38 methods were added. Differential verification includes 20,480 additional complete-response comparisons and all 24 sequential benchmark result identities. PERFORMANCE.md records query medians and limitations: the 1,000-item independent full forecast changed from 1766.440 ms to 5.049 ms over already parsed snapshots, not whole-CLI startup. Final packaging verifies identical tested runtime/test/build/docs inputs after recording this completion, with its exact archive report published alongside the ZIP. No aliases, verbs, runtime dependencies or state schema were added; 07.01 and G07.1 remain open for actual platform execution and final acceptance.
<!-- /task-completion: G08.1 cycle=b20fbe64069f4fc1935dfca4420d16b7 506f66edd6d34aa24e93d1a11f08e0903db7a3f2e88a5fde26890b84bc2574c8 -->

<a id="todo-09-01"></a>
## 09.01 — Reject special lock files and changed lock identities

### Completion recorded 2026-09-16T23:08:50+00:00

Canonical task: [09.01](TASKS.md#todo-09-01). Recorded without Git history.

<!-- task-completion: 09.01 cycle=286fa57b269541d0b19cdb166eb3c1ba a460b8895a29ea4f2b0abc08d3aa64a43ecc0d2edd72b04d93ae675a428576c2 -->
Implemented shared regular-file lock admission, nonblocking FIFO-safe opens, descriptor cleanup, and stale writer-inode rejection after acquiring flock. Focused validation: 7 new lock admission tests and all 9 existing coherent snapshot tests passed on Linux/Python 3.13.5. See verification/0.17.0/lock-tests.log, snapshot-tests.log and baseline-probes.json. Ordinary persistent lock and read-only absence semantics retained; full integrated acceptance remains G09.1.
<!-- /task-completion: 09.01 cycle=286fa57b269541d0b19cdb166eb3c1ba a460b8895a29ea4f2b0abc08d3aa64a43ecc0d2edd72b04d93ae675a428576c2 -->

<a id="todo-09-02"></a>
## 09.02 — Index completion records once per parsed journal

### Completion recorded 2026-09-16T23:12:08+00:00

Canonical task: [09.02](TASKS.md#todo-09-02). Recorded without Git history.

<!-- task-completion: 09.02 cycle=ccc6f415eac941dab86e1fee0a8b77e9 ca70fcf315ff12cc5851d2c4098b9e8b615bf56a337a94ad9782f13e373f516e -->
Built immutable per-task and per-cycle indexes in each parsed Journal and reused them in evidence checks, lifecycle counts, notes, history and completion retry lookup. Whole-project reopening cutoffs are now collected once. Nine new journal-index tests, 10 existing task-history tests and 8 validation tests passed; see verification/0.17.0/journal-index-2.log, history-tests.log and validation-tests.log. The initial index immutability assertion expected TypeError for an attribute assignment that correctly raised AttributeError; changed the test to exercise mapping item assignment. All 12 benchmark fixture/result identities agree across 0.16.0 and this implementation; raw timing samples are in history-before.json and history-after.json. No persistent cache or source-text normalization.
<!-- /task-completion: 09.02 cycle=ccc6f415eac941dab86e1fee0a8b77e9 ca70fcf315ff12cc5851d2c4098b9e8b615bf56a337a94ad9782f13e373f516e -->

<a id="todo-09-03"></a>
## 09.03 — Compare configured catalogues without consulting unrelated incoming state

### Completion recorded 2026-09-16T23:13:54+00:00

Canonical task: [09.03](TASKS.md#todo-09-03). Recorded without Git history.

<!-- task-completion: 09.03 cycle=052b759d089b451da30d44cf2170bcf1 1b2b8f958db56cf3fafbd470ac78eaddb1e9afb6745327e943287472cf72095d -->
Comparison now captures only configured incoming TASKS and configuration bytes under the coherent reader lock, without reading incoming state, journal, TODO, Git history or policy bytes. Incoming definitions still validate under the local optional-group policy and captured UTC day. Binding changes and unstable reads fail without recovery or writes. All 9 new catalogue-snapshot tests and all 9 existing comparison tests passed, including a real cooperating-writer barrier and explicit read-set assertions; see verification/0.17.0/catalogue-snapshot-tests.log and comparison-tests.log.
<!-- /task-completion: 09.03 cycle=052b759d089b451da30d44cf2170bcf1 1b2b8f958db56cf3fafbd470ac78eaddb1e9afb6745327e943287472cf72095d -->

<a id="todo-09-04"></a>
## 09.04 — Use one strict JSON input boundary for state and catalogue metadata

### Completion recorded 2026-09-16T23:15:21+00:00

Canonical task: [09.04](TASKS.md#todo-09-04). Recorded without Git history.

<!-- task-completion: 09.04 cycle=dd93b7133c464d0a81d4b9ea7dfce9d4 7160ffd7f259f47e46a5c54db4156b8bce6985f79f4384f76b4144fbd2a51a39 -->
One strict JSON decoder now serves persisted state/policy and embedded task/sequence metadata. It retains duplicate-key rejection, validates Unicode and finite floats with iterative traversal, and translates parser integer-limit/depth errors without changing interpreter limits. Eleven new boundary tests passed; log: verification/0.17.0/json-boundary-tests.log. Missing evidence is never generated during invalid-input handling. Integrated regressions and distribution tests remain G09.1.
<!-- /task-completion: 09.04 cycle=dd93b7133c464d0a81d4b9ea7dfce9d4 7160ffd7f259f47e46a5c54db4156b8bce6985f79f4384f76b4144fbd2a51a39 -->

<a id="todo-09-05"></a>
## 09.05 — Reject special configuration files before reading bytes

### Completion recorded 2026-09-16T23:17:16+00:00

Canonical task: [09.05](TASKS.md#todo-09-05). Recorded without Git history.

<!-- task-completion: 09.05 cycle=ebe6e3f89699419fb1e069e8878f9fc8 263ca58890bf043d64be8921c2ef6363a0b1bb1d866a5ac5925ffb0685bc534f -->
Added nonblocking descriptor-based admission for optional configuration bytes. Missing configuration still supplies defaults; valid content and CRLF bytes are preserved exactly; FIFO/symlink/directory inputs fail without creating task files. Four new regressions passed, including a CLI hang reproducer and substituted-descriptor cleanup; see verification/0.17.0/config-admission-tests.log and config-fifo-before.json. No general stdin or external text-file policy changes.
<!-- /task-completion: 09.05 cycle=ebe6e3f89699419fb1e069e8878f9fc8 263ca58890bf043d64be8921c2ef6363a0b1bb1d866a5ac5925ffb0685bc534f -->

### Completion recorded 2026-09-16T23:23:50+00:00

Canonical task: [09.05](TASKS.md#todo-09-05). Recorded without Git history.

<!-- task-completion: 09.05 cycle=f109986c228f4b058cfcc5db7e32d9a9 0626b150450b6e70cc4e81db88626c015ff4fdf309c4478020e31344180d6e52 -->
Fixed FIFO/symlink/nonregular configuration admission and descriptor ownership in configuration/editor-draft reads. A post-review reproducer exposed leaked descriptors when fdopen failed before its context manager entered; validation now precedes stream creation, and an outer finally owns/always closes the descriptor (closefd=False). Six new configuration/descriptor tests pass, including directory and injected fdopen failure for both readers; the existing editor nonregular-output regression also passes. Logs: verification/0.17.0/config-fd-before.log (reproduced failures), config-fd-after.log and editor-admission-corrected.log (passing). The superseded candidate full-suite run was cancelled for this repair; G09.1 requires a new full run on the corrected source. Original failure/completion/reopening history is preserved.
<!-- /task-completion: 09.05 cycle=f109986c228f4b058cfcc5db7e32d9a9 0626b150450b6e70cc4e81db88626c015ff4fdf309c4478020e31344180d6e52 -->

<a id="todo-09-06"></a>
## 09.06 — Finish closed-output-pipe handling before interpreter shutdown

### Completion recorded 2026-09-16T23:31:23+00:00

Canonical task: [09.06](TASKS.md#todo-09-06). Recorded without Git history.

<!-- task-completion: 09.06 cycle=b9cde2819de44c0f84c16221d48a1e19 734944e96812e317949347207b34d286eac1080e6a1734e557a7ad3a1a637770 -->
Added an explicit output-flush boundary at the canonical CLI entrypoint. Small buffered stdout, argparse help/version, and stderr error output now handle broken consumers before Python shutdown; only proven broken descriptors are redirected to the null device, without changing global signal policy or replaying mutations. Seven actual pipe regression methods passed after reproducing exit 120 and ignored shutdown errors; the inherited broken-output contract test passed. Tests cover immediate large writes, delayed small writes, first-line consumers, parser exits, redirected in-process StringIO, and one durable completion with closed output. Source-wrapper and isolated installed-wheel integration now exercise the same behavior. Evidence: verification/0.17.0/output-pipes-before.log, output-pipes-after.log, output-contract-regression.log. The full release suite will be rerun on this final source before G09.1 closes.
<!-- /task-completion: 09.06 cycle=b9cde2819de44c0f84c16221d48a1e19 734944e96812e317949347207b34d286eac1080e6a1734e557a7ad3a1a637770 -->

<a id="todo-g09-1"></a>
## G09.1 — Verify integrated input hardening and evidence scalability

### Completion recorded 2026-09-16T23:40:52+00:00

Canonical task: [G09.1](TASKS.md#todo-g09-1). Recorded without Git history.

<!-- task-completion: G09.1 cycle=1cb138f4ffa94264b55ae1b393075ca7 2cc6d4dca10d08f6418f82bd7ba530d8fed53b577cbc930b299c019ae6a6fc26 -->
Integrated input-integrity delivery passed on candidate SHA-256 2505b4e5fc5cd09b50bb1221fcd9297e30db5676ac5d3d8885aa0a2e95004105 is NOT the final tested candidate; the exact final tested archive identity is recorded in verification/0.17.0/tested-candidate.json. Final candidate3 verification ran every one of 781 independently discovered test cases through the ordinary test runner in four isolated per-module workers: zero failures, errors, skips, expected failures or unexpected successes, with exact case coverage and unchanged source inputs. See verification/0.17.0/full-suite/result.json, inputs.json, discovered.json, individual logs and full-suite.log. The suite includes an isolated wheel built from the extracted sdist, actual Bash/venv bootstrap, public-command integration, closed-output pipes, concurrency and recovery, strict JSON boundaries, immutable journal indexes and original planner/Plymux regressions. All 730 inherited test methods and original fixtures are preserved. Sequential before/after measurements match all 12 journal/result identities; a 6,000-record strict check including journal parsing improved from median 3378.585 ms to 136.154 ms, excluding snapshot construction and CLI startup (history-before.json, history-after-final.json and measurement-reuse.json). Intermediate cancelled/pre-pipe runs are retained but not substituted for this passing final-source run. Tasks 07.01 and G07.1 remain open: Linux CPython 3.13.5/Bash 5.2/Git 2.47.3 were executed; Python 3.11, macOS and Bash 3.2 were not. No command aliases, runtime dependencies or state schema changes.
<!-- /task-completion: G09.1 cycle=1cb138f4ffa94264b55ae1b393075ca7 2cc6d4dca10d08f6418f82bd7ba530d8fed53b577cbc930b299c019ae6a6fc26 -->

<a id="todo-10-01"></a>
## 10.01 — Close named epochs through their final gate with commentary

### Completion recorded 2026-09-19T18:31:56+00:00

Canonical task: [10.01](TASKS.md#todo-10-01). Recorded without Git history.

<!-- task-completion: 10.01 cycle=0d3f3f11d21941dab7227da308d4f989 e07dabf42247a34caffa2805e8d362e577b187f163840e26ebd9555d92db7e6e -->
Implemented explicit final-gate closure through done --sequence/--epoch/--series, without auto-completing members or adding a second lifecycle state. Sequence descriptions remain intact; gate commentary uses the existing managed journal, exact retries, editor revision checking, optional-policy guards, reopening and evidence-first recovery. Twelve focused epoch tests passed, including every before/after replacement boundary; 18 command-contract and 18 shell-completion tests passed. The inherited no-extra-option-spellings assertion was updated only for the explicitly documented selector synonyms; verb aliases and prefix acceptance remain forbidden. Optional epoch completion suggestions now honor the actual optional-policy guard. Full exact-artifact qualification is owned by 10.02/G10.1.
<!-- /task-completion: 10.01 cycle=0d3f3f11d21941dab7227da308d4f989 e07dabf42247a34caffa2805e8d362e577b187f163840e26ebd9555d92db7e6e -->

<a id="todo-10-02"></a>
## 10.02 — Document and qualify the epoch closure release

### Completion recorded 2026-09-19T18:44:41+00:00

Canonical task: [10.02](TASKS.md#todo-10-02). Recorded without Git history.

<!-- task-completion: 10.02 cycle=bfe6a953f3a74ec3b075b4229b57c6e1 ac7af9956f0301f6b810f0ece9bcfc5498e90cb97a6e1686bca27c9727ec163c -->
Documented first-class sequence descriptions, explicit final-gate epoch/series closure and supporting commentary, history lookup, retries/recovery, editor conflicts and safe generated roadmap projections. Queuetie 0.18.0 code is qualified by the exact candidate archive fabc884ce26237cb8e26805175780df4786354093fa20871a6b0981ccff366d7: all 793 discovered tests passed with zero failures/errors/skips, exact full-discovery case agreement, unchanged manifest inputs, fresh/reused wrapper environment and the public all-verb walkthrough. The untouched 0.17 baseline passed 781 tests. The one intermediate stale option-spelling assertion was narrowly updated for the three new selector spellings and the final full suite passes; no inherited test methods or fixtures were removed.

The separately packaged Neovim-for-Obsidian tracker overlay imported 147 completed tasks and 24 gates with supporting historical commentary, preserved descriptions and source identities, retained 18 genuinely deferred tasks and eliminated four stale completed section-20 duplicates. All 17 migration tests passed both after exact patch application and from its actual ZIP; changed baseline application refuses; production selection is no_task. Original linked runtime receipts are not independently revalidated, and placement-only epoch closure is labeled rather than fabricated. Codette changes were structurally checked; its executable and plugin sources were not supplied.

Evidence: verification/0.18.0/QUALIFICATION.md, summary.json, test-preservation.json, candidate-archive/result.json and unittest.json, migration-artifact/exact-archive.json. Runtime environment: Linux x86_64 / Python 3.13.5 / Bash 5.2.37. Keep 07.01 and G07.1 open for actual macOS/minimum-interpreter acceptance. This is a local packaged release, not remote publication. Final archive sealing and its external receipt follow this measured candidate; only documentation/evidence and self-tracker closure change afterward.
<!-- /task-completion: 10.02 cycle=bfe6a953f3a74ec3b075b4229b57c6e1 ac7af9956f0301f6b810f0ece9bcfc5498e90cb97a6e1686bca27c9727ec163c -->

<a id="todo-g10-1"></a>
## G10.1 — Accept evidence-backed epoch closure release

### Completion recorded 2026-09-19T18:44:42+00:00

Canonical task: [G10.1](TASKS.md#todo-g10-1). Recorded without Git history.

<!-- task-completion: G10.1 cycle=1672e8b73eb34054b698418a631fbb3d 9a79a338b464e6772824375a9da485aba0ac0a95287a4bc52f7608eb07c08574 -->
Accepted the scoped epoch-delivery integration on the exact 0.18.0 candidate fabc884ce26237cb8e26805175780df4786354093fa20871a6b0981ccff366d7. Tasks 10.01 and 10.02 are complete. All 793 tests pass with zero failures/errors/skips and the exact discovered case multiset; the public fresh-wrapper workflow, strict self-tracker and unchanged archive inputs pass. Twelve new closure tests preserve final-gate prerequisites, optional policy, full supporting commentary, descriptions, dry runs, exact retries, reopening and evidence-first recovery, including editor conflicts. The Neovim migration ZIP passed 17 tests after real patch application and exact archive extraction, preserving the full historical task/gate inventory and keeping 18 deferred tasks outside production selection.

See verification/0.18.0/QUALIFICATION.md and linked structured reports for commands, source/archive hashes, baseline and intermediate outcomes, and exact limitations. No new Neovim/macOS/Codette execution or historical receipt validation is asserted. Independent platform acceptance 07.01/G07.1 remains pending. Final local release packaging and external final-ZIP verification retain this evidence without rewriting completion history.
<!-- /task-completion: G10.1 cycle=1672e8b73eb34054b698418a631fbb3d 9a79a338b464e6772824375a9da485aba0ac0a95287a4bc52f7608eb07c08574 -->

<a id="todo-11-01"></a>
## 11.01 — Provide strict native selection and explicit task aliases

### Completion recorded 2026-09-19T20:15:11+00:00

Canonical task: [11.01](TASKS.md#todo-11-01). Recorded without Git history.

<!-- task-completion: 11.01 cycle=e5b787a536aa466fa5711f5f7db91edd 742973b488d22c61f36165a22239921fd525bb55421fc30c394be818b7233cc9 -->
Implemented native strict next selection, explicit alias metadata, canonical resolution across inspection and locked lifecycle/sequence operations, archived alias reservation, and editor/retry safety. Native advisory plan behavior remains unchanged. Focused verification: 35 tests passed with zero failures/errors/skips in verification/0.19.0/native-core.json; 19 shell-completion tests passed in shell-completion.json. Tested actual CLI source processes as well as in-process failure boundaries. Platform execution: Linux x86_64 / Python 3.13.5; this is not new macOS or minimum-Python certification. Full inherited/release qualification remains owned by 11.04.
<!-- /task-completion: 11.01 cycle=e5b787a536aa466fa5711f5f7db91edd 742973b488d22c61f36165a22239921fd525bb55421fc30c394be818b7233cc9 -->

<a id="todo-11-02"></a>
## 11.02 — Generate and validate configurable roadmap views natively

### Completion recorded 2026-09-19T20:15:11+00:00

Canonical task: [11.02](TASKS.md#todo-11-02). Recorded without Git history.

<!-- task-completion: 11.02 cycle=2b5a8544d6b049dcbc5f414455c33346 a92dc9548f89910baf0d1f9fadf7297df5516d813dd45a6c500985a0a61ea82b -->
Implemented optional native pending/completed/deferred views in the common snapshot/publication path; native mutations, sync, dry runs and generated checks use one renderer. Preserve task/sequence descriptions, final gates and current-cycle completion commentary. Keep the journal authoritative and separate; no external adapter, migration backup or views manifest is required. Focused native-core verification passed 35 cases, covering defaults, ownership, collision/symlink/hardlink/invalid-input guards, immutable checks, classification, notes/reopening, and interrupted projection retry without duplicate acceptance. Publication is atomic per file, not an all-files transaction; failures can require sync. Full release qualification remains in 11.04.
<!-- /task-completion: 11.02 cycle=2b5a8544d6b049dcbc5f414455c33346 a92dc9548f89910baf0d1f9fadf7297df5516d813dd45a6c500985a0a61ea82b -->

<a id="todo-11-03"></a>
## 11.03 — Replace the Neovim adapter with native commands and project data

### Completion recorded 2026-09-19T20:15:12+00:00

Canonical task: [11.03](TASKS.md#todo-11-03). Recorded without Git history.

<!-- task-completion: 11.03 cycle=0c60aae3fc2b4b59ae95fb9a8337394a 0d82a70c689faf23393bcaf5a462eba1d341d3c1062222efbf85dd626c87fdb4 -->
Converted the provided Neovim overlay to explicit native aliases and configured views, native Codette commands, and a minimal argument-forwarding submodule launcher. Six black-box tests use temporary catalogues rather than fixed live-project migration counts. The new maintained overlay has no roadmap.py, old importer, migration-dependent test runner, vendored tool source or migration/verification runtime inputs. Preserved all 189 task identities, 31 sequence definitions, 171 completions, exact requirements/order and 18 optional pending tasks. Added 169 explicit alias tokens to 165 definitions. Completion journal, task-state and task-policy bytes remain identical; all non-prompt Codette settings and original AGENTS authorization retained. See neovim-preservation.json and neovim-integration.log. The user SSH remote was not accessed/published; deployment must commit the actual new queuetie sources and update the parent gitlink, not fabricate a new commit.
<!-- /task-completion: 11.03 cycle=0c60aae3fc2b4b59ae95fb9a8337394a 0d82a70c689faf23393bcaf5a462eba1d341d3c1062222efbf85dd626c87fdb4 -->

<a id="todo-11-04"></a>
## 11.04 — Qualify and package native workflow release

### Completion recorded 2026-09-19T20:37:13+00:00

Canonical task: [11.04](TASKS.md#todo-11-04). Recorded without Git history.

<!-- task-completion: 11.04 cycle=7d7012fae0a9407a9b8fb581758514ef 7657c1371658b0e64d920dc2c64a1d50bbe35e948fd68d52d4485c96a84cd1a9 -->
Qualified native workflows and prepared the source/submodule update delivery.

The frozen candidate archive passed 829/829 tests with zero failures, errors or
skips; pristine 0.18.0 independently passed 793/793. Independent complete discovery
matches every shard ID exactly once. All inherited test methods remain, with 36
additions and documented command-surface assertion updates. Actual source CLI,
Bash bootstrap/reuse, sdist-built offline wheel installation and the native
workflow scenario passed.

Refreshed source and Neovim patches passed in real local submodules, including a
fresh recursive clone, read-only/idempotent update preflight, modified-file
refusal, byte-preserved journal/state/policy, and all six project tests. The
parent contains no vendored sources or tracking adapter; aliases, selection,
projections and recovery are native. The delivery preserves Neovim's 189 tasks,
171 managed completions, 31 sequences and optional-work boundary.

See [qualification](verification/0.19.0/QUALIFICATION.md), the candidate/baseline
aggregate reports and [submodule execution](verification/0.19.0/submodule-candidate3.json).
Final archive identity/checks are external to avoid checksum self-reference.
Executed on Linux x86_64 / Python 3.13.5 / Bash 5.2.37. No macOS/minimum-Python,
Obsidian/Neovim/npm runtime gate, remote publication or actual new Git pin is
claimed; 07.01 and G07.1 stay open.
<!-- /task-completion: 11.04 cycle=7d7012fae0a9407a9b8fb581758514ef 7657c1371658b0e64d920dc2c64a1d50bbe35e948fd68d52d4485c96a84cd1a9 -->

<a id="todo-g11-1"></a>
## G11.1 — Accept native workflow integration

### Completion recorded 2026-09-19T20:37:13+00:00

Canonical task: [G11.1](TASKS.md#todo-g11-1). Recorded without Git history.

<!-- task-completion: G11.1 cycle=9b4bf6d761e845539e2128769ac1ebf0 6a55461f764d06f178cb3ee8b404493f88c5641ef9e49dbd3bb0e9826aa66f9b -->
Accepted native strict selection, explicit aliases and configurable roadmap views.

Tasks 11.01 through 11.04 have passed their scoped criteria. Neovim's complete
tracker operates without scripts/roadmap.py or historical migration inputs;
its launcher forwards native arguments and the policy/presentation remain
project data. Exact candidate source archive qualification passed all 829 tests
and all six local submodule/project integration tests. Baseline coverage retains
793 existing test methods and all default clients remain covered. Gate closure,
commentary, dry-run/conflict guards and interrupted-publication recovery use
native queuetie implementations, not a second project lifecycle.

[Qualification and limits](verification/0.19.0/QUALIFICATION.md) and its bound
aggregate/submodule reports identify the executed evidence. The final released
archive receives independent external verification without embedding a circular
self-checksum record. No remote ref was created/pushed or new Git pin invented.
Linux/Python 3.13.5 execution does not establish macOS/minimum-Python or Obsidian
runtime acceptance. Independent 07.01/G07.1 remain pending.
<!-- /task-completion: G11.1 cycle=9b4bf6d761e845539e2128769ac1ebf0 6a55461f764d06f178cb3ee8b404493f88c5641ef9e49dbd3bb0e9826aa66f9b -->

<a id="todo-12-01"></a>
## 12.01 — Add cycle-safe organizational parentage independent of dependencies

### Completion recorded 2026-09-19T22:52:22+00:00

Canonical task: [12.01](TASKS.md#todo-12-01). Recorded at HEAD `f1b7f063a3b654e06719ef1332f0e974d0ecf764`.

<!-- task-completion: 12.01 cycle=54b9247400a14edca47d7165e945aab3 9f87b6b4532b15b3d9de9f456dd534820bcd8d9c906f72341b43b35be1434d2c -->
Implemented optional organizational parentage in local commit f1b7f063a3b654e06719ef1332f0e974d0ecf764.

Parent metadata now supports automatic and explicit-ID child creation, aliases,
reparenting/clearing and atomic batches. Iterative forest validation rejects
self/indirect cycles independently of dependency/sequence/gate scheduling; no
fixed depth or recursion-limit adjustment is used. Tree/subtree output, status,
comparison, previews, generated views, editor checks and shell completion expose
the relationship. Completion, deferral, readiness and selection remain
independent. Orphaning removal is refused and archived definitions preserve
parentage for validated parent-first restore. Legacy dotted IDs are not inferred.

Original 0.19.0 suite: 829/829 passed. Updated source suite: 879/879 passed,
including 50 new hierarchy tests, no failures/errors/skips. The actual
sdist-built, offline-installed wheel passed the shared hierarchy scenario;
2,501-item catalogue, 1,301-item CLI and 100,001-item direct-index probes passed.
All inherited tests are retained; the distribution test only adds coverage.
Maintained input hashes matched across the full source run. A complete source
snapshot passed manifest/member verification before this completion was recorded.

Evidence and implementation details: verification/0.20.0/QUALIFICATION.md,
verification/0.20.0/candidate-clean.json, verification/0.20.0/suite-comparison.json,
verification/0.20.0/deep-index-probe.json and docs/HIERARCHY.md. Final exact-archive
qualification is retained externally alongside the delivered ZIP, not embedded
in the ZIP whose hash it verifies. Independent macOS/minimum-Python acceptance
07.01/G07.1 remains open; no remote publication is claimed.
<!-- /task-completion: 12.01 cycle=54b9247400a14edca47d7165e945aab3 9f87b6b4532b15b3d9de9f456dd534820bcd8d9c906f72341b43b35be1434d2c -->

<a id="todo-12-02-01"></a>
## 12.02.01 — Repair editor parent-identity conflicts and audit edge correctness

### Completion recorded 2026-09-19T23:32:43+00:00

Canonical task: [12.02.01](TASKS.md#todo-12-02-01). Recorded without Git history.

<!-- task-completion: 12.02.01 cycle=5367f3ff7204483b973a7899d5c6cc02 3dff3ec81e7f20f365590580519c31b723857ee1c75e519bf6d890f7fd2438bc -->
Implemented and verified: EditorRevision retains the selected parent operand and canonical live identity, rechecked under the publication lock before resolving a new edit edge. A retargeted/disappearing parent alias or removed parent now raises a parent-specific conflict and retains the draft; unrelated parent prose changes are accepted, and final current-forest cycle validation remains mandatory. Existing edit --parent and --clear-parent operations were verified for add/replace/detach, cycle witnesses, write-free previews/rejections, retries, subtree preservation and unchanged independent dependencies. Evidence: pre-fix-audit.log retains 12 expected baseline failures; focused-final.json reports 24/24 passing tests; hierarchy-regressions.json reports 50/50 passing inherited hierarchy tests; parent-models.json verifies all 7,776 five-node maps plus a 100,001-node chain/cycle; self-edge-checks.json records real self-catalogue edge operations. The full-suite and artifact qualification remain tracked independently under 12.02.03; no external platform acceptance is claimed.
<!-- /task-completion: 12.02.01 cycle=5367f3ff7204483b973a7899d5c6cc02 3dff3ec81e7f20f365590580519c31b723857ee1c75e519bf6d890f7fd2438bc -->

<a id="todo-12-02-02"></a>
## 12.02.02 — Optimize hierarchy editing and deep-tree presentation

### Completion recorded 2026-09-19T23:43:54+00:00

Canonical task: [12.02.02](TASKS.md#todo-12-02-02). Recorded without Git history.

<!-- task-completion: 12.02.02 cycle=0029d2a569284681aaeca47c634d79fb b236ee48682e4c61a07904cfc03ac0a67f1c7e07a05468d702722371371ba0e2 -->
Implemented three general optimizations without weakening final graph validation: join ordered catalogue spans once rather than recopying the full source per field; skip completed-prerequisite comparison only when requires/after/unit are unchanged; cap human/generated indentation at 16 levels and annotate every deeper row with exact depth and parent, without truncating nodes or limiting the model. Deterministic copied-character/output-size regressions and mixed dependency-edit safety tests pass in the 903-test clean source suite. Same-script, same-interpreter before/after benchmarks ran after the full test jobs completed. At 6,000 items, median batch text assembly changed from 0.731608s to 0.033639s (21.75x); the completed-joint-unit public parent-edit stress case from 6.748336s to 0.375054s (17.99x). Deep TODO output changed from 36,637,173 to 1,006,388 bytes (97.25% smaller); human tree output from 36,183,837 to 553,047 bytes (98.47% smaller). Batch output hashes match at 1,000/3,000/6,000 items. These are local isolated/public-API stress measurements, not general CLI latency promises. Evidence: benchmark-before.json, benchmark-after.json, benchmark-comparison.json, benchmark-execution.json and scripts/benchmark_hierarchy.py.
<!-- /task-completion: 12.02.02 cycle=0029d2a569284681aaeca47c634d79fb b236ee48682e4c61a07904cfc03ac0a67f1c7e07a05468d702722371371ba0e2 -->

<a id="todo-12-02-03"></a>
## 12.02.03 — Qualify and bundle the parent-edge audit release

### Completion recorded 2026-09-19T23:46:45+00:00

Canonical task: [12.02.03](TASKS.md#todo-12-02-03). Recorded without Git history.

<!-- task-completion: 12.02.03 cycle=eccd4be98dfc4f498e0d816c74edddf9 4d406c1878b950b63e9946ac1f0b12621c991997132aac38b37b02cbc8fdc7b9 -->
Qualified the delivered implementation: untouched 0.20.0 baseline 879/879 and frozen clean 0.20.1 source 903/903 passed with no failures/errors/skips; all inherited case IDs, test modules, fixtures and prior evidence are preserved. Verified the actual sdist-built installable wheel and its source-free 29-command parent workflow. Exact preclosure ZIP 928f254aedbad8d533142cd9da91415f81343f62c34c084834145ce2a36159a8 passed all 1,228 member hashes/sizes/modes, 138 qualified runtime/test/script input identities, fresh wrapper bootstrap/reuse, strict self-check, and real release/hierarchy scenarios without changing packaged inputs. Reports: QUALIFICATION.md, source-row-clean/, delivery-wheel/, preclosure/result.json, suite-comparison.json and benchmark records. Documented the parent-identity repair, explicit add/clear edge operations, independent dependencies, bounded rendering and measured optimization limits. The final closure-bearing archive receives an additional full exact-ZIP test run, with its receipt external to avoid circular checksums. Existing 07.01/G07.1 platform acceptance remains open.
<!-- /task-completion: 12.02.03 cycle=eccd4be98dfc4f498e0d816c74edddf9 4d406c1878b950b63e9946ac1f0b12621c991997132aac38b37b02cbc8fdc7b9 -->

<a id="todo-12-02"></a>
## 12.02 — Audit and optimize independent parent edges with self-hosted evidence

### Completion recorded 2026-09-19T23:46:47+00:00

Canonical task: [12.02](TASKS.md#todo-12-02). Recorded without Git history.

<!-- task-completion: 12.02 cycle=1197a9ed2c3f4ec6a095a346018dc416 1ebb3bc39f473bf4b1e5103b933bf60483f66019e2f5d31fe1ad39c047355206 -->
Accepted the scoped parent-edge audit after explicit completion of 12.02.01, 12.02.02 and 12.02.03. Queuetie itself tracked definitions, independent requires edges, organizational parents, selections, progress notes and completion evidence through its public CLI. Parent add/replace/clear and cycle refusal are verified independently of dependency scheduling; the editor parent-alias race is fixed. General batch-copy, completed-claim comparison and deep-output costs were reduced with preserved full graph validation. The inherited 879-test baseline and updated 903-test suite pass, as do model/deep-tree, actual installed-wheel and exact preclosure-package checks. See verification/0.20.1/QUALIFICATION.md and workflow.jsonl. The final exact-delivery receipt is supplied beside the archive. All 60 inherited task definitions and 990 prior evidence files are unchanged; 07.01 and G07.1 remain open without invented macOS or minimum-Python results.
<!-- /task-completion: 12.02 cycle=1197a9ed2c3f4ec6a095a346018dc416 1ebb3bc39f473bf4b1e5103b933bf60483f66019e2f5d31fe1ad39c047355206 -->

<a id="todo-13-01"></a>
## 13.01 — Specify native override schemas and executor boundaries

### Completion recorded 2026-09-23T07:13:28+00:00

Canonical task: [13.01](TASKS.md#todo-13-01). Recorded without Git history.

<!-- task-completion: 13.01 cycle=592ecc18847944758d709573b93263df d61af75d1942484d148c6fd9fec08d4f110eda080b6c49e58d488a64b3ada322 -->
Implemented task 13.01: native model-override schema and executor contracts.

The normative [format contract](docs/MODEL-OVERRIDES.md) defines an optional atomic
provider/spec object with exactly those members; absent storage delegates and
inspection emits null, while stored null/partial/extra-key/wrong-type values fail.
Provider identifiers use the specified lowercase ASCII grammar. Specifications
retain exact decoded Unicode, leading/trailing text, BOM, line endings and final
newline with a 16,384-byte decoded UTF-8 limit and frozen nonblank predicate. NUL
and surrogate scalars are rejected; all other scalar controls are preserved with
safe ASCII JSON and angle-bracket escaping inside one metadata comment.

The [executor contract](docs/MODEL-EXECUTOR-CONTRACT.md) defines delegation,
no inheritance/defaults/ranking, exact-pair joint-unit summaries, scheduling
independence, optional local validation and truthful request-versus-execution
provenance. No compatibility comment, sidecar, provider/network execution,
credentials, phase overrides or persisted description is introduced.

Added a versioned profile, 88 golden raw-JSON fixtures (29 accepted and 59
rejected), and 29 independent executable contract tests. Updated maintained
format, CLI, testing, README, changelog and implementation-plan cross-references.
The test-only reference is not a production parser. Runtime/source version stays
0.20.1; 13.02 owns real parsing/serialization, and all downstream tasks remain open.

Verification: the unchanged baseline passed all 903 tests; the updated complete
suite passed all 932 tests (zero failures, errors, skips, expected failures or
unexpected successes). Both ran as UID 1000 using an isolated offline Python
3.13.5 environment on Linux x86-64, including the existing fresh-wrapper and
sdist-built installed-wheel scenarios. Focused contract tests passed 29/29;
documentation/example checks passed 2/2. See
[updated full results](verification/task-13.01/candidate-isolated-tests.json),
[execution record](verification/task-13.01/candidate-isolated-command.json), and
[baseline results](verification/task-13.01/baseline-isolated-tests.json).
Earlier globally populated interpreter attempts were interrupted after measured
startup overhead and retained as incomplete evidence, not passing runs.

Real macOS/minimum-Python acceptance is not claimed; 07.01/G07.1 remain open.
This completes only the owned 13.01 contract work, not runtime model support,
provider discovery/plugins, group G13.1 or the entire feature.
<!-- /task-completion: 13.01 cycle=592ecc18847944758d709573b93263df d61af75d1942484d148c6fd9fec08d4f110eda080b6c49e58d488a64b3ada322 -->

<a id="todo-13-02"></a>
## 13.02 — Parse and serialize strict native model overrides

### Completion recorded 2026-09-23T07:59:45+00:00

Canonical task: [13.02](TASKS.md#todo-13-02). Recorded without Git history.

<!-- task-completion: 13.02 cycle=5b5ba57e1798457fae82e3766105af6a e89aeb129fda71457373b24463c10f87bb5a60fddc12faaa3359a51b40bed3c7 -->
Implemented task 13.02: strict native model-override parsing and comment-safe serialization.

Added a provider-independent runtime validator for the atomic provider/spec pair,
exact provider grammar, frozen nonblank Unicode predicate, 16,384-byte decoded
UTF-8 limit, and NUL/surrogate rejection. Specifications are not trimmed,
normalized, interpolated or interpreted. Missing overrides remain absent; stored
null, partial pairs, unknown nested fields and duplicate keys are rejected.

The catalogue parser now validates this native field, preserves exact source
spans, and refuses literal nested/early comment boundaries. A shared serializer
emits one physical ASCII JSON line with safe control, Unicode and angle-bracket
escaping. Existing add/metadata-edit publication paths use it; title/description
changes and no-op edits do not needlessly rewrite stored metadata. The Markdown
scanner recognizes physical CR/LF lines rather than treating Unicode string
separators as fence boundaries. No provider discovery/import is introduced.

Reused all 88 unchanged golden cases (29 accepted, 59 rejected) against production
storage. Added 36 test methods covering Unicode/byte boundaries, delimiters,
fenced examples, repeated cycles, CRLF/source spans/file modes, failure without
publication, source CLI, fresh wrapper and installed-wheel workflows. All
original test methods and fixtures remain. Updated the maintained format, CLI,
executor/implementation-plan, testing, README and changelog documentation.

Verification before completion: untouched baseline 932/932; updated frozen
source 968/968; focused contract/storage/integration 65/65; documentation/examples
2/2. All passing runs have zero failures, errors, skips, expected failures and
unexpected successes. Tests ran non-root with isolated offline Python 3.13.5 on
Linux x86-64, including sdist-built installed-wheel and fresh-wrapper acceptance.
See [qualification](verification/task-13.02/README.md),
[full test report](verification/task-13.02/candidate-tests.json),
[execution record](verification/task-13.02/candidate-command.json), and
[baseline report](verification/task-13.02/baseline-tests.json).

The first full run exposed one old assertion requiring literal Unicode labels
in metadata. It now checks required ASCII source escaping, independently decoded
label equality and exact context/source identity; human label assertions remain.
Earlier test-harness mistakes and an interrupted ambient-interpreter baseline
are retained as development evidence, not counted as successful runs. Actual
macOS/minimum-Python acceptance is not claimed; 07.01/G07.1 remain open.

This closes only 13.02. Model authoring flags, dedicated resolution/validation,
provider discovery/plugins and later lifecycle integration remain pending.
Task 13.03 is next in the model-overrides sequence. The declared package version
remains 0.20.1 for this development snapshot, not an unmodified 0.20.1 release.
The final closure-bearing ZIP receives independent exact-archive qualification;
its receipt accompanies the archive to avoid circular checksums.
<!-- /task-completion: 13.02 cycle=5b5ba57e1798457fae82e3766105af6a e89aeb129fda71457373b24463c10f87bb5a60fddc12faaa3359a51b40bed3c7 -->

<a id="todo-13-03"></a>
## 13.03 — Author and clear atomic overrides across task edit paths

### Completion recorded 2026-09-23T14:33:35+00:00

Canonical task: [13.03](TASKS.md#todo-13-03). Recorded without Git history.

<!-- task-completion: 13.03 cycle=44568c21bc5247ff955d17c10f183139 8b22a427934f9fd9e2612e8741838fe0f0bec3aa357f977aacde9b2b2e34b227 -->
Implemented structural atomic model-override authoring for add/edit, explicit
multi-item edits, aliases, previews and existing description-editor composition.
The whole provider/specification pair is supplied together; --clear-model removes
the field. Exact UTF-8 file/stdin capture is bounded to 16,384 bytes and happens
before locking or editor invocation. Conflicting inputs, invalid target sets,
invalid final graphs and stale editor/input bindings do not publish a subset.
No-op requests preserve metadata spelling, source spans and file modes. Provider
plugins and provider-validation policy remain future work owned by 16.01 and the
provider sequences; existing editor/batch restrictions remain unchanged.

Added 49 test methods and the shared public source/fresh-wrapper/installed-wheel
authoring scenario. The original 968 cases and 88 contract fixtures are retained.
Before completion: corrected unmodified baseline 968/968, final frozen full suite
1017/1017, new focused/integration tests 49/49, model contract 29/29 and docs 2/2;
all passing runs have zero failures, errors, skips or expected failures. Testing
ran non-root with offline Python 3.13.5 on Linux x86-64. macOS and minimum-Python
qualification are not claimed. The initial environment-only baseline failures
and one document line-wrap assertion failure are retained honestly, corrected,
and followed by complete successful reruns; no tests were removed or weakened.

See [user guide](docs/MODEL-AUTHORING.md),
[qualification](verification/task-13.03/README.md),
[full suite](verification/task-13.03/candidate-final.json),
[execution](verification/task-13.03/candidate-final-command.json) and
[baseline](verification/task-13.03/baseline-corrected-env.json).
This closes only 13.03; 13.04 is next in the model-overrides sequence. The declared
version remains 0.20.1 for this development snapshot. The final closure-bearing
ZIP receives independent exact-archive qualification, with its immutable receipt
supplied alongside the archive rather than creating a circular checksum.
<!-- /task-completion: 13.03 cycle=44568c21bc5247ff955d17c10f183139 8b22a427934f9fd9e2612e8741838fe0f0bec3aa357f977aacde9b2b2e34b227 -->

<a id="todo-13-04"></a>
## 13.04 — Preserve overrides throughout lifecycle and definition snapshots

### Completion recorded 2026-09-23T15:18:52+00:00

Canonical task: [13.04](TASKS.md#todo-13-04). Recorded without Git history.

<!-- task-completion: 13.04 cycle=db36294cedb7442ab2ec8641aac25447 1f6114be7c0c096e8278392f07616b9786db9188c79c9e0bc991260d6ed7aaad -->
Implemented and qualified native model_override preservation through completion, reopening, removal, restoration, definition snapshots, editor revisions and interrupted publication. Complete archived task blocks preserve exact request strings and source representation; historical absence remains absence. No provider resolution or model-execution claim is introduced.

Fixed a reproduced removal-recovery gap: after catalogue publication, recovery now reconstructs the original catalogue from exact archived definitions and compares it with the receipt's before hash before any write. A changed provider/specification, cleared pair or equivalent re-escaping is rejected rather than silently adopted. Explicit restoration and recovery share exact retirement-marker handling, including custom paths, CRLF and source-order batch reconstruction.

Added 24 test methods and extended the existing installed-wheel acceptance test. Coverage includes legacy archives, repeated cycles, retired identities, exact metadata and handwritten history, detached snapshots/revisions, all before/after publication fault boundaries with sync and exact retry, further recovery interruption, changed-input no-write rejection, and provider-discovery/import/file-loading tripwires. The public CLI scenario runs against source, fresh wrapper and the sdist-built installed wheel.

Verification before completion: the corrected, unchanged input baseline passed all 1,017 tests; the modified full suite passed all 1,041 tests with zero failures, errors, skips, expected failures or unexpected successes. The focused 24-test suite and the two documentation tests also passed. Runs were non-root on Linux x86-64, CPython 3.13.5, offline. Failed development/environment attempts and their corrections are retained rather than presented as passing evidence. macOS and minimum-supported-Python qualification were not run.

See [lifecycle and recovery contract](docs/MODEL-LIFECYCLE.md), [verification notes](verification/task-13.04/README.md), and [full source test report](verification/task-13.04/full-source.json). Only 13.04 is complete. Raw inventory/filtering/comparison work (13.05), provider validation/discovery and first-party plugins remain pending. Package version remains 0.20.1 for this development snapshot.
<!-- /task-completion: 13.04 cycle=db36294cedb7442ab2ec8641aac25447 1f6114be7c0c096e8278392f07616b9786db9188c79c9e0bc991260d6ed7aaad -->

<a id="todo-13-05"></a>
## 13.05 — Expose raw overrides in inventory views and semantic comparisons

### Completion recorded 2026-09-23T19:47:57+00:00

Canonical task: [13.05](TASKS.md#todo-13-05). Recorded without Git history.

<!-- task-completion: 13.05 cycle=a2b5faab2cd5485db635edd8d7694d51 878714697109e2374e7e60f58e8b9ff75a2e8c8c41149f189f90084f43ee3ac7 -->
Implemented plugin-free raw model_override inspection throughout detached task reports, exact pair-aware comparison and previews, and generated TODO/roadmap projections. Reports consistently expose a copied provider/spec pair or null across live/retired inventory, working/sequence/gate context, hierarchy, strict next, dependencies, impact and history; historical removal rows retain their own archived request rather than adopting the current pair. Actual execution models are never inferred.

Added exact provider and has/no-override inventory filters with composable lifecycle/group/label/search/priority criteria, stable sorting and page-only detail construction. Malformed/incompatible filters fail without writes; valid uninstalled providers require no discovery. Comparison identifies model-only changes as metadata, including significant whitespace, line endings and Unicode normalization differences, while equivalent JSON escaping/key order is ignored. Returned pairs and deltas are detached from snapshots and one another.

Shared display helpers make control, bidi and non-ASCII scalars visible through ASCII JSON escapes. Compact indicators explicitly label truncation at complete escape/scalar boundaries; full detail and generated reading views preserve the complete decoded specification. Human context/archive dumps safely reserialize literal model controls without rewriting canonical data or fenced prose. TODO includes full pending requests, including optional work; roadmap freshness and preview file impacts include model-only edits. No validation status, description cache, ranking or joint-unit aggregation was added.

Added 38 test methods plus shared source/fresh-wrapper/sdist-built installed-wheel acceptance. Coverage includes empty/mixed-state inventory, every definition-output builder, mutation isolation, captured reads, filters/pagination, aliases, context, exact deltas, no-op/batch previews, hand-edited controls, 16-KiB requests, lifecycle view transitions, ID-only output and active provider-import/discovery tripwires. A standalone reproduction demonstrates the original comparison/status omissions and the corrected behavior. All original tests, fixtures and earlier verification files remain present.

Verification before completion: unchanged input baseline 1,041/1,041 passing; modified full suite 1,079/1,079 passing, with zero failures, errors, skips, expected failures or unexpected successes. The new focused suite also passed 38/38. Runs were non-root Linux x86-64, CPython 3.13.5, offline. Initial environment/probe/test-harness failures and corrections are retained, not counted as passes. macOS and minimum-supported-Python qualification were not run.

See [raw inspection guide](docs/MODEL-INSPECTION.md), [verification notes](verification/task-13.05/README.md) and [full source report](verification/task-13.05/full-source-final.json). Only 13.05 is complete. Joint-unit aggregation (13.06), provider validation/discovery and first-party plugins remain pending. Declared package version remains 0.20.1 for this development snapshot.
<!-- /task-completion: 13.05 cycle=a2b5faab2cd5485db635edd8d7694d51 878714697109e2374e7e60f58e8b9ff75a2e8c8c41149f189f90084f43ee3ac7 -->

<a id="todo-13-06"></a>
## 13.06 — Summarize joint-unit requests without changing scheduling

### Completion recorded 2026-09-23T20:20:02+00:00

Canonical task: [13.06](TASKS.md#todo-13-06). Recorded without Git history.

<!-- task-completion: 13.06 cycle=3e5902cc0d15461b8d7ac930e34e3b31 a8c27e93b6571644dc480b4f961c693f2f68813e38cec256081497391548e140 -->
Implemented exact, plugin-free joint-unit model-request summaries. A unit is delegate when all members omit an override, uniform only when every member supplies the same exact pair, mixed for one explicit pair plus absent requests, and conflict for distinct pairs. Conflict takes precedence over mixed; no default, inheritance, canonicalization or provider interpretation is synthesized. Every captured live member appears in catalogue order, including already-completed members; only uniform exposes a copied aggregate pair.

Added detached unit_model reports to addressed status/context, forecast and ready rows, active plan detail, next and explicit select results. Existing pending task lists and task-level raw overrides retain their meaning. Empty/unknown units are errors; drained next, cleared selection and archived items without a full live-unit snapshot use null. Sequence containers remain independent and gates retain the existing singleton rules. Human and generated forecast views safely expose mixed/conflicting requests while ID-only output stays unchanged.

Aggregation annotates final planner output without entering readiness, ranking, optional policy, deferral, hypothetical completion or selection decisions. Completed-member disagreements remain visible until actual membership changes. Reports recompute from captured snapshots with no persistent cache, no writes and no provider discovery/import. Full membership is expanded once per emitted unit/context, not for every inventory row or hypothetical frontier.

Added 33 test methods and extended installed-wheel acceptance. Coverage includes all 340 short request combinations against the unchanged independent contract, exact whitespace/Unicode/line-ending distinctions, equal hypothetical descriptions, all reporting surfaces, detachment, partial completion, actual reopen/membership edits, gates, parentage, sequences, retirement/restoration, optional filters, safe rendering and bounded projection work. Seeded differential tests retain every original scheduling/deferral/selection field and compare against the unchanged scan planner. The public CLI scenario runs from source, a fresh wrapper and an sdist-built installed wheel with active provider-loading tripwires.

Verification before completion: unchanged input baseline 1,079/1,079 passing; full modified source suite 1,112/1,112 passing with zero failures, errors, skips, expected failures or unexpected successes. The focused 31-test and two command-path tests also passed. Full qualification used a clean captured source copy, confirmed original and copied inputs unchanged, and ran non-root on Linux x86-64, CPython 3.13.5 with offline builds. Initial test-fixture/unsupported-option corrections and the container Python startup-hook issue are retained in evidence. An isolated local environment preserved the existing provider guards. macOS and minimum-supported Python 3.11 qualification were not run.

See [joint-unit model requests](docs/MODEL-UNITS.md), [verification notes](verification/task-13.06/README.md) and [full source report](verification/task-13.06/source-qualification/result.json). Only 13.06 is newly complete; 13.07 publication hardening, provider validation/discovery, strict executor policy and first-party plugins remain pending. Declared package version stays 0.20.1 for this development snapshot.
<!-- /task-completion: 13.06 cycle=3e5902cc0d15461b8d7ac930e34e3b31 a8c27e93b6571644dc480b4f961c693f2f68813e38cec256081497391548e140 -->

<a id="todo-13-07"></a>
## 13.07 — Protect override publication and localized concurrent edits

### Completion recorded 2026-09-23T21:45:39+00:00

Canonical task: [13.07](TASKS.md#todo-13-07). Recorded without Git history.

<!-- task-completion: 13.07 cycle=521a81c18ef0454fb880e2d6866f2cd8 d758a7dffe6adc007f3aabed221d2ca11a7bdfe15f0e2665bfad6ac0e1d5eb8a -->
Implemented optimistic native model authoring and the provider-free pre-publication handoff. CLI model edits capture canonical task/reference bindings, the whole old pair, other explicitly edited fields, lifecycle and config/policy before potentially slow file/stdin input. Stale pair edits and alias retargeting now fail with conflict instead of overwriting or redirecting; independent same-task edits are retained by rebuilding the complete latest generation.

Added a frozen internal model proposal and hook that runs outside both reader and writer locks after structural graph validation. Publication reloads, checks the reviewed revision, revalidates the full proposed generation, and verifies the exact requests; automatic adds bind their reviewed candidate. This does not load providers, implement validation policy, or claim task 16.07's plugin/trust/dependency receipt integration. Existing per-file publication/recovery, editor revisions, mode/CRLF preservation and no-op semantics remain intact; no multi-file rollback is promised.

Verification before completion: the unchanged input passed all 1,112 tests; the final source qualification passed all 1,149 tests, with zero failures, errors, skips, expected failures or unexpected successes. Added 35 focused test methods and two public source/fresh-wrapper tests; the same public scenario also runs from an sdist-built installed wheel. Coverage includes actual stdin and process-pipe barriers, aliases and lifecycle changes, independent writers, failure injection before/after TASKS/TODO/roadmap replacements, exact retries/sync, source binding checks and no-op/mode/CRLF preservation. The lost-update behavior was independently reproduced on the unchanged input. All original test methods and fixtures remain.

Executed non-root on Linux x86-64 with CPython 3.13.5, Bash 5.2.37 and offline builds. macOS and minimum-supported Python 3.11 were not run. See [verification](verification/task-13.07/README.md), [complete source result](verification/task-13.07/source-qualification/result.json), [test cases](verification/task-13.07/source-qualification/unittest.json), [acceptance coverage](verification/task-13.07/acceptance-coverage.json), and [publication contract](docs/MODEL-PUBLICATION.md). Final exact-ZIP qualification is recorded separately alongside the delivered archive. Only 13.07 is completed here; 13.08 and all later gates/provider tasks remain pending. Package version stays 0.20.1.
<!-- /task-completion: 13.07 cycle=521a81c18ef0454fb880e2d6866f2cd8 d758a7dffe6adc007f3aabed221d2ca11a7bdfe15f0e2665bfad6ac0e1d5eb8a -->

<a id="todo-13-08"></a>
## 13.08 — Qualify structural model metadata through real CLI workflows

### Completion recorded 2026-09-23T22:36:31+00:00

Canonical task: [13.08](TASKS.md#todo-13-08). Recorded without Git history.

<!-- task-completion: 13.08 cycle=0da1c9a1054447f5972b8f5da06dcc6a c8a33608667ce80d395983d709c635568e2c938bcbb348319dc0b934ce88e695 -->
Implemented 13.08: one plugin-free native-model acceptance workflow with 140 actual public CLI invocations and ten connected phases, run unchanged from copied source, a fresh wrapper and an isolated wheel built from a verified extracted sdist. Covers exact inline/file/stdin authoring, custom files/defaults/roadmaps, CRLF and modes, previews/no-ops/rejections, raw reports/filtering/semantic comparison, all four joint-unit agreement states, optional work and unchanged sequence/scheduling rules, editor composition, notes, completion/reopening and archive/restoration/history.

Added real deliberately broken provider candidates in disposable package/project/user locations plus an installed entry-point fixture, with missing-provider requests. Positive-control import/discovery/network guards require a fresh nonce and the actual CLI PID on every invocation; unchanged candidate and input checks prevent fabricated provider-independence claims. Added the reproducible scripts/verify_model_metadata.py runner, per-command/build evidence and checked regression ownership for 13.01-13.08. Extended the existing installed-wheel acceptance without removing any earlier assertion. All runtime source files and original fixtures are unchanged.

Verification: corrected unchanged baseline passed 1149 tests; focused test_model_structural*.py passed 29 tests; scripts/verify_model_metadata.py passed source/wrapper/wheel (140 commands each); scripts/verify_platform.py passed the entire 1178-test suite with zero failures, errors, skips, expected failures or unexpected successes and unchanged copied/source inputs. Actual commands, logs, input fingerprints and failed-development corrections are retained under verification/task-13.08/. Linux x86-64, CPython 3.13.5, non-root UID 1000, offline local build dependencies. The initial baseline inherited a setgid temporary-directory bit; only that test environment was corrected, with unchanged source/tests and successful rerun.

Scope: structural metadata qualification only. G13.1 and other tasks are not closed. Provider validation/discovery/trust, first-party plugins and model execution remain pending; macOS and Python 3.11 were not executed. Package version remains 0.20.1. The final ZIP receives a separate exact-archive full-suite check after this completion; its adjacent verification report, not this note, records that result.

See docs/MODEL-QUALIFICATION.md for reproduction and the regression ownership map.
<!-- /task-completion: 13.08 cycle=0da1c9a1054447f5972b8f5da06dcc6a c8a33608667ce80d395983d709c635568e2c938bcbb348319dc0b934ce88e695 -->

<a id="todo-g13-1"></a>
## G13.1 — Accept native model metadata and semantics

### Completion recorded 2026-09-23T23:22:10+00:00

Canonical task: [G13.1](TASKS.md#todo-g13-1). Recorded without Git history.

<!-- task-completion: G13.1 cycle=c154df7b72b144bb9ff4ef57c40bacf3 486245f2dac4022abf53c07ee1fa54b57da8b6144dc860dd424b910e5bf6ee7b -->
Accepted G13.1: the complete native, plugin-independent model request lifecycle and scheduling contract delivered by 13.01-13.08. Reviewed every member's acceptance criteria against its preserved executable regression owner. No runtime, original test, fixture or maintained verification-tooling change was needed. Added docs/MODEL-ACCEPTANCE.md and current README/plan/testing/changelog guidance; prior implementation evidence remains unmodified.

Verified optional atomic provider/spec storage, exact UTF-8 text and comment-safe serialization, whole-pair add/edit/clear with file/stdin and editor/batch/preview paths, lifecycle and archived-definition snapshots, detached raw inspection/filters/semantic comparisons, all four joint-unit agreement states, and unchanged scheduling/deferrals/selection. Preserved negative-input, historical-recovery, stale-input/alias, real cooperating-process, file-publication fault/retry and provider-independence positive-control tests. The unchanged contract corpus contains 88 fixtures (29 accepted and 59 rejected).

Actual commands: python -B scripts/verify_platform.py --output verification/gate-G13.1/source-qualification --expect-python 3.13 --expect-system Linux --expect-machine x86_64; python -B scripts/verify_model_metadata.py --output verification/gate-G13.1/acceptance; python -B verification/gate-G13.1/review_gate.py; python -B -m queuetie --root <source> check --generated --strict-evidence --json. Exact interpreter paths/argv, exit codes, logs and input hashes are retained in verification/gate-G13.1/. The entire 1178-test suite passed with zero failures, errors, skips, expected failures or unexpected successes. Actual source and copied inputs were unchanged. Three-mode qualification passed (source: 140 commands, 10 phases, 19 expected nonzero exits, wrapper: 140 commands, 10 phases, 19 expected nonzero exits, wheel: 140 commands, 10 phases, 19 expected nonzero exits); fresh-wrapper bootstrap and isolated sdist-built-wheel origin/build artifacts were measured. Every real command had a fresh process-bound guard receipt; deliberately broken and missing provider candidates did not affect structural operations.

All discovered test IDs have an actual passing result, including the owned cases for each of 13.01-13.08. Both qualification manifests matched the current maintained inputs immediately before completion. The strict generated/evidence check passed before this done operation. Source acceptance was run non-root (UID 1000), offline, on Linux x86-64 with CPython 3.13.5, Bash 5.2.37 and Git 2.47.3; local setuptools 82.0.1 and wheel 0.46.3 supplied build prerequisites.

Only G13.1 is closed. 07.01/G07.1, provider validation/discovery/trust, the always-searched bundled provider directory, first-party codex/claude/grok/kimi/deepseek plugins, downstream integration and release gates remain pending. No model execution, credentials, live service access, macOS or Python 3.11 execution is claimed. Package version remains 0.20.1 for this development snapshot, with no old-reader compatibility guarantee. The final ZIP receives a separate exact-archive check after completion; its adjacent verification report, not this earlier note, records that outcome.
<!-- /task-completion: G13.1 cycle=c154df7b72b144bb9ff4ef57c40bacf3 486245f2dac4022abf53c07ee1fa54b57da8b6144dc860dd424b910e5bf6ee7b -->

<a id="todo-14-01"></a>
## 14.01 — Publish the versioned provider plugin SDK contract

### Completion recorded 2026-09-24T01:22:30+00:00

Canonical task: [14.01](TASKS.md#todo-14-01). Recorded without Git history.

<!-- task-completion: 14.01 cycle=dacfc55a29154ed5a4b37c0e9c1c49e4 37cf3a8e687bb6c1d73b78fe7bf1b20f14862ee87896c2b25dc0a370399bbe36 -->
Implemented 14.01: published the standard-library-only provider SDK API v1 in queuetie.provider_api, with Protocol-based duck typing, JSON/config type aliases, Diagnostic and ModelSpecResult containers, and distinct InvalidModelSpecError and InvalidProviderConfigError classes. File plugins export an object named plugin; explicitly resolved entry-point objects implement the same contract. The provider API, plugin implementation version, and description-schema identity remain independent. The synchronous parse_model_spec(raw_spec, *, config) operation receives the exact raw text and explicit non-secret configuration, not tracker or publication objects.

Added queuetie.provider_contract to explicitly check already-loaded trusted objects: all required members, primitive types and bounded version/schema identifiers, exact requested provider identity, supported API version, and the synchronous two-argument call signature. Captures the checked metadata and callable without invoking parsing, evaluating annotation strings, following imports or discovering providers. Typed contract errors expose stable codes/member names and safe summaries, including malformed descriptors that try to forge the public error type. Expected spec/config failures remain distinct from unexpected exceptions. Inspection is not a sandbox or an approval operation; loading and containment remain downstream work.

Added a py.typed package marker and sdist/wheel inclusion, docs/PROVIDER-API.md, and updated architecture/testing/plan/README/changelog guidance. Added 36 test methods with trusted file and explicit EntryPoint fixture scenarios, wrong-member/signature/API/identity/exception cases, exact Unicode/raw-text checks, source and freshly bootstrapped wrapper-interpreter checks, and Python 3.11 grammar parsing. The unchanged installed-distribution test gained additive SDK acceptance and verifies imports/typing-marker origins from the actual isolated wheel built from a verified extracted sdist, outside source PYTHONPATHs. Existing runtime files, fixtures, maintained scripts and inherited assertions were retained.

Before this completion, the full 1214-test suite passed with zero failures, errors, skips, expected failures or unexpected successes. All 36 focused SDK tests and both documentation tests passed, and every SDK case also has an actual passing record in the full suite. Qualification ran non-root (UID 1000), offline on Linux x86-64 with CPython 3.13.5; local setuptools 82.0.1 and wheel 0.46.3 supplied build prerequisites. Exact command lines, source fingerprints, logs and outcomes are retained under verification/task-14.01/. Original input and initial development/environment failures were not erased. Setgid temporary-root permission failures were corrected in test directories only; the original permission-sensitive regressions passed unchanged in the corrected environment. Qualified maintained input identities and the strict generated/evidence check were rechecked immediately before publication.

Only 14.01 is complete. Strict JSON/result/diagnostic/outcome validation remains 14.02; workers, discovery/trust, bundled provider paths, production provider plugins and their later gates remain pending. SDK containers and annotations are not an output validator or deep immutability guarantee. No credentials, model invocation, network access, macOS execution or Python 3.11 interpreter qualification is claimed. Version remains 0.20.1 for this development snapshot. A separate final-ZIP verification follows this completion; its adjacent report records that later result rather than this earlier journal note.
<!-- /task-completion: 14.01 cycle=dacfc55a29154ed5a4b37c0e9c1c49e4 37cf3a8e687bb6c1d73b78fe7bf1b20f14862ee87896c2b25dc0a370399bbe36 -->

<a id="todo-14-02"></a>
## 14.02 — Validate strict JSON descriptions and typed model outcomes

### Completion recorded 2026-09-24T02:32:57+00:00

Canonical task: [14.02](TASKS.md#todo-14-02). Recorded without Git history.

<!-- task-completion: 14.02 cycle=7aaa538401a24085bb793ba108edceda c895b47be759b9889f022ed903d0e7365b8625654b5c2049f3db592931b6051a -->
Implemented 14.02: strict provider descriptions, diagnostics, typed local outcomes and the versioned result-reply data boundary.

Added provider_json.py with exact-built-in object-only JSON, finite-number and Unicode-scalar checks, deterministic compact ASCII encoding, duplicate decoded key rejection, cycle checks and bounded wire/canonical bytes and container depth. Key budgets are checked before sorting; integer conversion has a fixed 640-digit ceiling independent of process-wide settings. The complete reply is limited to 1 MiB; description depth is 32. Near-limit success and canonical Unicode expansion are tested. This is data validation, not a memory sandbox or bounded stream reader.

Added provider_results.py with enforced not_applicable/unchecked/valid/unvalidated/invalid/plugin_error states, stable reason vocabulary and local scope. Exact raw requests, SDK identity/version/schema fields and validated diagnostics survive conversion without caller mutation. Descriptions are retained as immutable encoded data and reports return detached copies. Expected specification rejection differs from invalid configuration and unexpected exceptions; malformed SDK output becomes invalid_plugin_result, never invalid_model_spec. Diagnostics have bounded stable codes/messages and paired code-point offsets; configuration diagnostics cannot claim spec offsets. Attempted terminal and bidi controls remain exact machine data but are escaped by reversible one-line ASCII presentation.

Added provider_transport.py as a codec only: exact versioned reply schemas, duplicate-key and malformed-message rejection, correlation/raw-request/optional full identity binding, and typed worker_protocol_error retaining the host-captured pair and null description. It does not launch/read from workers, load providers, grant trust, call a model or claim artifact/configuration provenance. Those remain later tasks.

Added 54 test methods and a shared source/fresh-wrapper-interpreter/isolated-installed-wheel scenario. The inherited distribution acceptance gained additional checks only. All original runtime files, scripts, fixtures, previous tests and verification records were retained. Documented the result contract and limits in docs/PROVIDER-RESULTS.md and updated related SDK/architecture/testing/plan documentation.

Before completion, the full suite passed 1268 tests with zero failures, errors, skips, expected failures or unexpected successes. The unchanged input baseline passed 1214 tests; all 90 focused provider tests and both documentation tests passed. All inherited test IDs have passing records in the new complete suite, including source-distribution/installed-wheel acceptance. Tests ran non-root, offline on Linux x86-64 with CPython 3.13.5; exact commands, environment, per-case outcomes and maintained-input identities are in verification/task-14.02/. Two initial new-test fixture assumptions were corrected and their failures retained: the existing package initializer exports Tracker, and strip() does not remove a BOM/bidi-delimited specification. No inherited assertion was weakened and no product fix was hidden behind a skip.

Only 14.02 is completed. Worker execution, resource/process containment, registry/trust, full provenance, model CLI policy and all five first-party provider plugins remain pending. Python 3.11 grammar was checked but that interpreter and macOS were not run. Package version remains 0.20.1 for this development snapshot. Exact final-ZIP qualification follows completion and is recorded separately; this journal entry does not preclaim its result.
<!-- /task-completion: 14.02 cycle=7aaa538401a24085bb793ba108edceda c895b47be759b9889f022ed903d0e7365b8625654b5c2049f3db592931b6051a -->

<a id="todo-14-03"></a>
## 14.03 — Load and execute plugins through an isolated worker protocol

### Completion recorded 2026-09-24T03:19:52+00:00

Canonical task: [14.03](TASKS.md#todo-14-03). Recorded without Git history.

<!-- task-completion: 14.03 cycle=318badbba72c490283b4f0db6648fd74 7f9ed76dc3a81cadaff64e3bdadb2370ab4e7fd349d9e0337749517d1989b851 -->
Implemented 14.03: explicit approved-candidate loading and parsing through a separate isolated worker with a narrow versioned protocol.

Added provider_worker_protocol.py, provider_worker_process.py and provider_worker.py. The internal host service receives one explicit data-only file or entry-point locator and explicit approval; false approval returns unvalidated without executing a candidate. It never discovers, approves, installs or enumerates providers and is not wired into ordinary tracker commands. File workers read a bounded regular non-symlink source, verify the requested SHA-256 and compile those exact bytes instead of a timestamp cache. Entry points bind an explicit package import root and module:object export, with no fallback to unrelated candidates. Full distribution/dependency provenance remains later work.

Workers use the running interpreter with isolated/no-site/no-bytecode flags, a private temporary working directory and home, a minimal environment, closed stdin and no unrelated inherited descriptors. Mutable task/publication handles and arbitrary Python objects cannot cross the strict JSON boundary. Only explicit approved package roots and the running package/interpreter installation paths are made available; project CWD, PYTHONPATH, user site, sitecustomize and .pth execution are not inherited. This is fault containment for trusted code, not a sandbox or a promise that arbitrary Python is harmless.

Private length-framed request/result descriptors remain separate from stdout and stderr from process creation, including module initialization. The host verifies the initial API/protocol handshake and correlation, then validates the loaded provider identity/API/full optional expected identity before sending the parse acknowledgement. Both sides enforce exact schemas. The terminal reply is revalidated against the host-captured raw request and loaded identity, and is accepted only after clean EOF and zero worker exit. Unexpected states, premature success, duplicate/trailing/truncated frames, changed identities and a good reply followed by abnormal termination are rejected. No captured plugin bytes are printed onto the CLI's JSON streams.

Import, missing-dependency, interface, unsupported-API, identity, configuration, specification-rejection, malformed-output, protocol and abrupt-exit paths remain distinct typed outcomes. SystemExit/KeyboardInterrupt inside a plugin cannot terminate the host. Model reports remain detached and preserve the exact raw provider/specification pair. Captured byte streams, actual PID/exit status and the last observed phase are available separately, with incidental bytes excluded from repr. Fixed bootstrap timeout/output guards and process-group cleanup protect this primitive; configurable policy and comprehensive cancellation/descendant qualification remain task 14.04, not completed here.

Added 45 test methods across actual worker, protocol/adversarial-peer and source/fresh-wrapper tests, plus a shared acceptance scenario also exercised by the existing isolated installed-wheel/source-distribution acceptance. The new documentation docs/PROVIDER-WORKERS.md explains API use, approvals, protocol, failure boundaries and reproduction. All inherited runtime files, scripts, fixtures, verification records and prior test methods are preserved; the distribution test only gained assertions.

Before completion, the full suite passed 1313 tests with zero failures, errors, skips, expected failures or unexpected successes. All 135 focused provider tests and both documentation tests passed. The original 1268-test baseline had three test-workspace permission failures caused by inherited setgid directory bits; all three passed when rerun against the unchanged baseline after correcting the disposable directory permissions. The initial failure records remain in the evidence. Every inherited test ID has a passing record in the new complete suite. Testing was non-root, offline on Linux x86-64 with CPython 3.13.5. Python 3.11 grammar was checked, but that interpreter and macOS were not run.

Only 14.03 is completed. Task 14.04, provider discovery/trust, full provenance, model-policy CLI integration and all five first-party plugins remain pending. The package version remains 0.20.1 for this development snapshot. Exact commands, reports, tested input identities and preservation checks are in verification/task-14.03/. Final archive qualification follows this completion and is reported separately, not preclaimed by this entry.
<!-- /task-completion: 14.03 cycle=318badbba72c490283b4f0db6648fd74 7f9ed76dc3a81cadaff64e3bdadb2370ab4e7fd349d9e0337749517d1989b851 -->

<a id="todo-14-04"></a>
## 14.04 — Bound worker time output cancellation and process cleanup

### Completion recorded 2026-09-24T04:11:58+00:00

Canonical task: [14.04](TASKS.md#todo-14-04). Recorded without Git history.

<!-- task-completion: 14.04 cycle=ff8174ea6f5e4fee9e23e8ad6bb8e4d1 655662cc1585b1c83dbd4d1bcd7729771fea754f987cfc52c915f10455c99e41 -->
Implemented 14.04: bounded host-side provider execution, output and nesting limits, cooperative cancellation, and supported process-group cleanup.

Added immutable WorkerLimits and a one-way thread-safe CancellationToken. User policy supplies explicit ceilings; project requests may only tighten execution, specification, result, capture and depth limits. Invalid types, nonfinite numbers, unknown fields, raised ceilings and project changes to cleanup budgets are rejected before execution. Starting defaults remain five seconds, 16 KiB decoded UTF-8 specification, 1 MiB complete result, description depth 32 and 64 KiB per incidental output stream. Configuration-file loading, discovery, trust grants and CLI switches remain later tasks.

One host deadline covers process startup, handshake, import, parsing, reply processing and normal exit without phase resets. Results are checked against both wire and canonical strict JSON byte budgets; description nesting is independent of envelope depth. Structured diagnostics count toward the complete reply budget and are never silently truncated. Incidental binary streams have independent bounded captures, known-truncation flags, and observed-EOF flags. A closed incomplete capture is not presented as complete. Host-created failure reports preserve the exact request even when a tiny provider-result budget is selected.

Cancellation works before launch and during handshake, import, parse and post-reply exit. It returns worker_cancelled rather than model rejection; an actual host KeyboardInterrupt propagates after cleanup. Cleanup closes channels first, sends TERM and then KILL to the original worker group even when the leader has already exited, and waits for the direct child using bounded grace/reap budgets. PID, return code, leader reaping, sent signals, group observations and stable cleanup errors are recorded. Unconfirmed cleanup is not reported as success. No global signal handler or process-wide production subreaper is installed.

POSIX original-group cleanup is fault containment for explicitly trusted code, not a security sandbox or hard real-time guarantee. Descendants escaping to another group/session, host SIGKILL and uninterruptible OS operations are outside this boundary. Descendant zombies belong to their actual parent/OS reaper. The Linux acceptance supervisor alone enables subreaping for disposable fixture orphans; production does not change the caller's child-reaping policy. An escaped-group negative control is explicitly killed by the test, not falsely credited to queuetie.

Added 38 test methods plus a shared six-case actual process-tree scenario exercised by source, a fresh wrapper interpreter and the installed wheel built from a verified extracted source distribution. Coverage includes sleeping/flooding/malformed/premature-exit peers, ignored TERM, leader-before-descendant exit, leftovers after success, real SIGINT, repeated interruptions, descriptor/reaping checks, exact boundaries, near-1-MiB success, complete diagnostics, and cleanup failure reporting. Existing distribution acceptance gains only additive checks; no inherited case or assertion is removed or weakened. The user guide is docs/PROVIDER-LIMITS.md.

Before completion the full source suite passed 1351 tests, with zero failures, errors, skips, expected failures or unexpected successes. The unchanged baseline passed all 1313 tests; all 173 focused provider tests and both documentation tests also passed. One new adversarial fixture initially omitted import struct, and an initial documentation pattern discovered zero tests; the failures and corrected successful runs remain recorded. Qualification ran non-root, offline on Linux x86-64 with CPython 3.13.5. Python 3.11 grammar was checked, but that interpreter and macOS were not executed.

Only 14.04 is completed. All earlier task definitions, journal bytes, completion records, fixtures and verification evidence are preserved. The package version remains 0.20.1. Commands, test records and preservation checks are in verification/task-14.04/. Exact final archive testing follows completion and is reported separately, not preclaimed here.
<!-- /task-completion: 14.04 cycle=ff8174ea6f5e4fee9e23e8ad6bb8e4d1 655662cc1585b1c83dbd4d1bcd7729771fea754f987cfc52c915f10455c99e41 -->

<a id="todo-15-01"></a>
## 15.01 — Always discover the bundled source and installed plugin directory

### Completion recorded 2026-09-24T04:45:00+00:00

Canonical task: [15.01](TASKS.md#todo-15-01). Recorded without Git history.

<!-- task-completion: 15.01 cycle=a075f76cc3ef4711b824a2e207f59cec 8a85f0a33a0be904e66aee9f3ba60d045a5f286cf64b0b205f9d8ccda0485e47 -->
Implemented 15.01: unconditional installation-relative, metadata-only bundled provider discovery.

Established src/queuetie/provider_plugins/ as a normal first-party package with an import-free initializer and no placeholder provider implementations. The explicit provider_discovery service captures the running module's resolved package location and always includes that required root, independent of CWD, --root/project paths, launcher aliases, HOME/XDG/environment settings, mutable plugin-module paths, absent configuration or extra roots. There is no switch or argument that removes/replaces bundled discovery. Empty, missing, unsafe and unavailable roots remain visible; missing is not reported as empty success and does not trigger project fallback.

Discovery lists ordinary non-symlink files with safe native provider-id .py names, without importing the provider package or initializer, reading candidate source, validating interfaces, enumerating installed entry points, granting approval or executing workers. Invalid syntax, missing optional dependencies, missing exports and import-time prints/exceptions remain candidates rather than executing during inspection. Disabled providers remain visible with unchanged location identities and origin classification.

Added immutable root/candidate/issue snapshots and detached JSON-ready reports with deterministic ordering. Explicit already-captured absolute extra roots are a low-level untrusted composition seam; they cannot replace the bundled root, shadow it by implicit precedence or acquire bundled classification through project lookalikes. Candidate IDs identify source kind and absolute location, not code contents, signatures, plugin versions or approval. XDG/project path expansion and comprehensive resolved external-candidate policy remain 15.02; entry points, selection, trust, configuration and CLI administration remain later tasks.

Pinned POSIX directory handles, no-follow metadata checks and post-scan root/parent identity checks refuse symlink/special roots and observed namespace replacement. Partial failed scans publish no partial candidate list; unaffected roots remain inspectable. Candidate symlinks, FIFOs, sockets and directories are skipped with issues, never read or followed. All descriptors are closed. This is an observation boundary, not an atomic filesystem snapshot, code-integrity signature or security sandbox. Installation-owned classification assumes the running installation is trusted; executable code must still be captured/revalidated by the later approval/load boundary.

Added 34 test methods (30 focused and four installation tests), plus additive sdist-built installed-wheel checks. The shared six-case scenario runs under relocated source, symlinked source, a fresh/reused wrapper, an actual offline editable installation and the isolated installed wheel. It covers arbitrary Unicode/space locations, no project, --root elsewhere, broken initializers/candidates, disabled visibility, explicit extra roots, malicious project lookalikes and empty/missing bundled directories. A positive-control import verifies the no-import guard. Temporary installation fixtures are restored. All original runtime modules, fixtures and maintained scripts are unchanged; no inherited test/assertion is removed or weakened. The public guide is docs/PROVIDER-DISCOVERY.md.

Before completion, the unchanged baseline passed all 1351 tests and the full updated source suite passed all 1385 tests, with zero failures, errors, skips, expected failures or unexpected successes. All 34 focused discovery tests and both documentation tests passed. Testing ran non-root, offline on Linux x86-64 with CPython 3.13.5, setuptools 82.0.1 and its vendored wheel 0.46.3. A setup-time lookup for a separately installed wheel distribution was corrected to use the existing vendored backend; no source/test workaround or dependency download was needed. Python 3.11 grammar was checked, but that interpreter and macOS were not executed.

Only 15.01 is completed. Prior task definitions, journal bytes, completion records, source/tests/fixtures and verification history are preserved. The declared package version remains 0.20.1. First-party plugins, provider CLI/configuration, registry selection and trust integration remain pending. Commands, reports and preservation checks are retained in verification/task-15.01/. Exact final archive verification follows packaging and is reported separately, not preclaimed by this completion.
<!-- /task-completion: 15.01 cycle=a075f76cc3ef4711b824a2e207f59cec 8a85f0a33a0be904e66aee9f3ba60d045a5f286cf64b0b205f9d8ccda0485e47 -->

<a id="todo-15-02"></a>
## 15.02 — Discover configured user and project file providers without importing

### Completion recorded 2026-09-24T05:32:14+00:00

Canonical task: [15.02](TASKS.md#todo-15-02). Recorded without Git history.

<!-- task-completion: 15.02 cycle=22231a2662764333a10eb5997c5582c3 73d1eaf70357f57281d8a9817713f1d48ded2d93c04d6a4b2f6f4cf18be56d82 -->
Implemented 15.02: captured user/project/additional file-provider discovery without importing or approving code.

Added immutable FileProviderLocation and FileProviderLocations records plus capture_file_locations(). Explicit captured XDG_CONFIG_HOME selects its queuetie/providers directory; unset/empty/invalid XDG uses the documented HOME/.config fallback with diagnostics for ignored invalid values. Unavailable HOME falls back to the POSIX account home without consulting CWD. A valid but missing XDG location does not redirect to another registry. Inputs and origin requests are copied and reported without retaining the environment. No directory is created and no permissions are changed.

Project-relative locations require the supplied absolute captured project root; additional locations are absolute. Unicode and spaces remain data, with no shell/glob/variable/tilde expansion or parent traversal. Canonical parents are captured once to support ordinary home/project aliases, but final provider-root links are not followed. Relative project escapes through parent links are refused without scanning the target and cannot suppress independently valid user/additional requests to that target. Subsequent scans reopen all canonical ancestors with no-follow directory descriptors, reject observable replacement, and close all descriptors. Special files, candidate symlinks, invalid names and nested trees are not opened as source or searched recursively. Failed scans discard partial candidate lists.

Repeated resolved locations are scanned once, retaining distinct user/project/additional origins and deterministic location identities. Different paths, including hard-linked files and same-provider candidates, remain separate candidates. The bundled installation-relative directory is always scanned first and cannot be removed, replaced or reclassified by an external request. All non-bundled candidates remain untrusted, including user-owned files; disabled candidates remain visible. Discovery neither chooses a provider nor reads/loads its code, validates an interface, enumerates entry points, installs a package, or starts a worker. Low-level discovery without captured settings stays bundled/explicit-only. Native TOML/configuration and provider CLI integration remain later tasks15.06/15.07; entry points15.03, bindings15.04 and trust15.05 are not preimplemented here.

Added 43 test methods: 40 focused path/discovery tests and three installation tests. The shared six-case workflow also runs in the existing distribution test against an isolated installed wheel built from a verified source distribution. It covers relocated source, fresh/reused wrapper, actual offline editable installation, XDG fallback, Unicode, captured CWD/environment, alias deduplication, symlink escapes, missing/empty/unreadable locations, special files, changed roots, descriptor cleanup, detached reports and positive-control no-source-read/no-import guards. Ordinary init/status/plan explicitly reject accidental provider discovery. No inherited tests or assertions were removed or weakened; the only existing test-file change is additive installed-wheel acceptance. All existing runtime files except provider_discovery.py, all fixtures, maintained scripts and prior verification records are unchanged. Docs include PROVIDER-FILE-LOCATIONS.md and updated discovery/architecture/testing/plan guidance.

Before completion, all 1428 updated source regression tests passed, with zero failures, errors, skips, expected failures or unexpected successes. All 43 new focused/install tests, all 34 existing discovery tests and both documentation tests passed separately. The initial unchanged-baseline run had three private-directory-mode failures caused by inherited workspace setgid bits; after explicitly correcting directory modes, all affected tests passed on byte-for-byte unchanged baseline source. Original failed logs and corrected reruns are preserved rather than relabeling the first full baseline run. Testing is non-root and offline on Linux x86-64 with CPython3.13.5, setuptools82.0.1 and vendored wheel0.46.3. Python3.11 grammar is checked; that interpreter and macOS were not executed.

Only 15.02 is completed. Prior task definitions, journal bytes, completion records, source/tests/fixtures and verification history are preserved. The declared package version remains0.20.1. Provider execution/approval, native provider CLI/configuration and first-party implementations remain pending. Filesystem observations are not an atomic snapshot, sandbox, or OS-call watchdog; later execution must capture and revalidate approved code. Commands, source identities, results and preservation checks are in verification/task-15.02/. Exact final archive verification follows packaging and is reported separately, not preclaimed here.
<!-- /task-completion: 15.02 cycle=22231a2662764333a10eb5997c5582c3 73d1eaf70357f57281d8a9817713f1d48ded2d93c04d6a4b2f6f4cf18be56d82 -->

<a id="todo-15-03"></a>
## 15.03 — Discover installed entry-point providers in the active interpreter

### Completion recorded 2026-09-24T06:48:41+00:00

Canonical task: [15.03](TASKS.md#todo-15-03). Recorded without Git history.

<!-- task-completion: 15.03 cycle=ddd7c0f2a4c548ca9dcb514f8562e1a7 17689e082555f205c2ceb453630edcabaea19ab287b2afe7bbb4f2d89498e01a -->
Implemented 15.03: installed queuetie.providers entry-point capture in the active interpreter, without loading provider code.

Added queuetie.provider_entry_points with immutable environment, registration, distribution, receipt and candidate records. Capture uses the running interpreter's actual executable, prefixes and sys.path, never PATH/VIRTUAL_ENV or a guessed other venv. It reads conventional filesystem and ZIP/egg installation metadata only; no recursive source walk, import finder hook, .pth execution, EntryPoint.load, worker, installer or network call occurs. inspect_provider reports scoped present/absent/incomplete status without choosing a duplicate. Standard-library metadata objects represent registrations; strict parsing rejects malformed UTF-8/INI, duplicate options/sections, defaults, unsafe identifiers and object targets. Legacy extras are retained as metadata, not installed or activated.

Different distributions and same-name/version installations remain distinct deterministic candidates. Exact metadata receipts bind entry_points.txt, METADATA/PKG-INFO, RECORD, SOURCES.txt and direct_url.json, including explicit absence; declared requirements and origin/layout are captured. Direct-origin URLs are not printed. These receipts are explicitly unverified installation declarations, not approved code, signatures or a resolved dependency closure; trust/provenance owners 15.05/14.05 must capture and verify executable artifacts later. Fixed metadata filenames have bounded no-follow reads and observed-change checks; unsafe/incomplete sources receive structured diagnostics. Invalid-Unicode filesystem locations use reversible ASCII diagnostics so UTF-8 JSON remains usable.

The existing provider_discovery service accepts the installed capture alongside file locations and always scans the running installation's bundled root. It retains duplicates, marks every packaged provider untrusted, and annotates disabled copies without altering the capture. File-only calls and ordinary tracker operations remain provider-free. Selection/bindings 15.04, trust 15.05, configuration/provider CLI and real first-party implementations remain pending.

Added 41 test methods: 39 focused cases and two source/fresh-wrapper installation tests, plus additive installed-wheel acceptance in the existing distribution test. One shared scenario builds and installs two real tiny plugin wheels offline in disposable interpreters, checks absent/present/duplicate and malformed registrations, captures declared missing dependencies, and exercises a second interpreter without the providers. Guarded listing has positive controls, including an explicit sentinel-producing import proving the installed provider would execute if loaded. Existing tests, fixtures and prior evidence remain intact.

All 1428 unchanged-baseline tests and all 1469 final source tests passed non-root on Linux x86-64 / CPython 3.13.5, with zero failures, errors, skips or expected failures. Two earlier source-wide runs were intentionally interrupted while review reproduced malformed-Unicode diagnostic cases, first for direct paths and then for paths resolved through aliases or the current directory. Both are retained as non-qualifying. The final regression covers direct, metadata, interpreter, symlink and current-directory paths, and the complete suite was restarted on unchanged final inputs before this completion. Source/fresh-wrapper and actual sdist-built-wheel acceptance passed. Python 3.11 grammar was checked, but no Python 3.11 interpreter or macOS execution is claimed. The declared package version stays 0.20.1 for this development snapshot.

See docs/PROVIDER-ENTRY-POINTS.md and verification/task-15.03/ for scope, commands, actual test outcomes and preservation evidence. Only 15.03 is completed by this work; final exact-archive qualification is recorded in the accompanying report.
<!-- /task-completion: 15.03 cycle=ddd7c0f2a4c548ca9dcb514f8562e1a7 17689e082555f205c2ceb453630edcabaea19ab287b2afe7bbb4f2d89498e01a -->

<a id="todo-15-04"></a>
## 15.04 — Resolve duplicate provider registrations through explicit bindings

### Completion recorded 2026-09-24T07:38:10+00:00

Canonical task: [15.04](TASKS.md#todo-15-04). Recorded without Git history.

<!-- task-completion: 15.04 cycle=300ffcbe357545db817832eca94a5e6a 53abc61141c37936b728dd6b0167d6bc60563aab5633309abe79cd64a1502285 -->
Implemented 15.04: deterministic provider registration selection and explicit bindings.

Added queuetie.provider_registry above the captured bundled/file/installed discovery layers. Immutable registries retain stable location/registration IDs, origins, disabled state and detached JSON-ready inspection. The mandatory bundled root is verified against the running installation. External candidates require exact current host-authorization assertions; this callable layer does not read project/user policy, approve artifacts, import providers, scan files, install dependencies or start workers.

Without a binding, one enabled trusted candidate is selected and multiple eligible candidates yield typed ambiguity. Untrusted lookalikes do not compete. Explicit provider-to-candidate bindings preserve their user/project/invocation origin without granting trust or bypassing disabling. Stale, disabled, untrusted or provider-mismatched bindings never fall back. External replacement of a discovered bundled candidate requires explicit binding and independent authorization, including when the bundle is disabled; selected origins and replaced identities remain visible.

Identical repeated candidate observations coalesce with a count. Conflicting same-ID metadata remains visible but ineligible rather than gaining first/last-writer precedence. Invalid location digests and registration mismatches are rejected. Missing current authorized candidates prevent automatic fallback. Unknown/partial scans cannot establish uniqueness; a missing optional directory is reported as observed absence, separately from overall discovery completeness. Known malformed registrations of unrelated providers do not block a valid choice, and explicit bindings can choose known candidates from unaffected sources while retaining incompleteness diagnostics.

Worker locators use the exact selected registration and require caller-reviewed source digests for file targets. Selection never grants worker approval. Real file/entry-point workers check the loaded provider identity before parsing; an additional host check accepts only already-reported SDK identity data. Current authorization and full artifact/helper/dependency freshness remain tasks 15.05/14.05, not claims made by candidate IDs or this registry.

Added 44 test methods: 42 focused cases and two source/fresh-wrapper integration cases, plus additive installed-wheel acceptance in the existing distribution test. The shared ten-case scenario builds and installs a real tiny plugin wheel offline, observes all three candidate origins, checks ambiguity/explicit replacement/stale binding and no-selection ordinary commands, and proves only explicitly approved code executes. Guards have positive controls and mismatched packaged identities never reach parser sentinels. All inherited test assertions, runtime modules, fixtures and prior evidence are preserved. See docs/PROVIDER-REGISTRY.md and verification/task-15.04/.

The unmodified baseline passed all 1469 tests. The completed source passed all 1513 tests non-root on Linux x86-64 / CPython 3.13.5, with zero failures, errors, skips or expected failures. Focused registry/integration and documentation tests and separately recorded source/wrapper/sdist-built-wheel scenarios also passed on unchanged maintained inputs. One development documentation command used a nonmatching test filename and truthfully ran zero tests; it was corrected to test_docs.py and both real documentation tests passed. Initial archive extraction normalized historical evidence modes; the original archived modes were restored without changing maintained source/test inputs. Both bookkeeping issues are retained in the evidence. Python 3.11 grammar was checked, but Python 3.11 interpreter and macOS execution were not run. The declared version remains 0.20.1 for this development snapshot.

Only 15.04 is completed here. Stored trust/revocation, configuration/provider CLI integration, full provenance and first-party implementations remain pending. Exact delivered-archive qualification is recorded separately in the accompanying verification report.
<!-- /task-completion: 15.04 cycle=300ffcbe357545db817832eca94a5e6a 53abc61141c37936b728dd6b0167d6bc60563aab5633309abe79cd64a1502285 -->

<a id="todo-15-05"></a>
## 15.05 — Approve revoke and fingerprint external plugin trust safely

### Completion recorded 2026-09-24T09:03:41+00:00

Canonical task: [15.05](TASKS.md#todo-15-05). Recorded without Git history.

<!-- task-completion: 15.05 cycle=6dd12e83a302440e9c39f19700aeaf05 61a9b14bb9a182dd76bc8060ff87e14f8fea2f1125e10dcaeb9dc3fdfc297260 -->
Implemented 15.05: explicit user-local artifact approval, revocation and reviewed-byte execution.

Added immutable provider_artifacts captures with strict bounded declarations of local helpers, resources and pure-Python dependency files. Review includes resolved candidate/project identities, exact source/data bytes, parent initializers, declaration bytes and captured installed-registration metadata receipts. No provider imports, recursive dependency discovery or installation occurs during capture. Unsupported installed layouts, native dependencies, symlinks, special files, path escapes and observed changes fail explicitly.

Added provider_trust.UserTrustStore with owner-only no-follow state and persistent cooperating-writer locking outside repository-controlled configuration. Pinned approvals bind the complete captured fingerprint and grant generation; changed source/helpers/data/metadata and copied projects require renewed review. Revoke is possible with missing source, idempotent, and masks broader directory policy. Deliberate user_directory policy is visibly distinct, nonrecursive, owner/permission/inode checked, and cannot apply to supplied project roots. Bundled trust belongs to the running installation, never a project lookalike.

AuthorizedArtifact checks source/grant identity before worker startup and again before returning a result. Workers consume a private digest-bound artifact, compile captured Python without stale bytecode, and read captured local resources rather than mutable origin files. Ordinary undeclared third-party imports are refused. Revocation during parsing remains responsive and discards the result; it cannot undo execution. Running Python/stdlib/queuetie remain explicit trusted runtime, not captured dependencies. This is trusted-code fault containment, not a sandbox or a signed/transitive environment attestation. Existing bindings/disabled/replacement rules remain a separate required host step.

Added 48 test methods (46 focused and two source/wrapper integration methods), plus additive installed-wheel acceptance with the same ten-case real-provider-wheel workflow. Existing tests and assertions were retained. All 1561 tests passed non-root on Linux x86-64 / CPython 3.13.5 using four independent byte-identical source copies, whole-module partitioning, the unchanged maintained RecordingResult runner, and an exhaustive exact-once test-ID audit. Zero failures, errors, skips or expected failures in the corrected complete qualification. Source, fresh/reused wrapper and the wheel built from the verified extracted sdist exercise real provider installations. Python3.11 syntax was checked; Python3.11 interpreter and macOS execution were not run.

An earlier environment restart discarded a preliminary checkout and logs; those observations are not used as release evidence. The rebuilt checkout was freshly qualified. Initial new-fixture mistakes and a sharded harness directory inherited as group-writable were corrected, not production permission checks weakened. Failed attempts are retained alongside the passing rerun under verification/task-15.05/. No full unmodified-baseline rerun is claimed for the rebuilt checkout. The input archive and inherited files/assertions were independently audited.

See docs/PROVIDER-TRUST.md for the API, artifact declaration, trust scopes, concurrency guarantees and remaining boundaries. Only 15.05 is completed. Resolver orchestration, full provenance, native configuration and provider CLI integration, and first-party plugins remain pending. Package version stays 0.20.1 for this development snapshot. Exact final-ZIP qualification is reported separately in the adjacent verification report.
<!-- /task-completion: 15.05 cycle=6dd12e83a302440e9c39f19700aeaf05 61a9b14bb9a182dd76bc8060ff87e14f8fea2f1125e10dcaeb9dc3fdfc297260 -->

### Completion recorded 2026-09-24T09:11:09+00:00

Canonical task: [15.05](TASKS.md#todo-15-05). Recorded without Git history.

<!-- task-completion: 15.05 cycle=c9b37af4532b4af68b2308645d335494 5880f4293214a73e299a73efbc42af41238a7407ae3a2e189b72087dacc2205e -->
Requalified and completed 15.05 after the final bundled-revocation review correction.

The first completed implementation passed all 1561 tests, but final review found revoke(bundled_artifact) could write a tombstone and report success while installation-owned trust remained active. Reopened 15.05 through queuetie, extended the bundled-authority regression, observed that regression fail on the preceding code, and corrected revoke to reject bundled artifacts with bundled_approval_not_applicable before creating any state. Approving bundled artifacts is already unsupported; disabling a bundled candidate remains the registry policy operation. The earlier completion and reopen evidence are preserved, not erased.

The final runtime retains immutable declared source/helper/resource capture, user-local owner-only pinned grants and revoke, separately scoped user-directory policy, cooperating-writer publication, copied-project and stale-artifact rejection, and digest-bound captured-byte worker execution. Review does not import code. Runtime/stdlib/queuetie remain explicitly trusted; declared pure-Python dependencies are captured but a whole installed environment is not attested. No claim of signatures or a security sandbox is made. See docs/PROVIDER-TRUST.md.

All 1561 final-source tests passed again non-root on Linux x86-64 / CPython 3.13.5, with zero failures, errors, skips or expected failures. This complete execution used the unchanged maintained runner in four independent source copies with exhaustive exact-once test-ID verification. The 48 added methods and additive installed-wheel acceptance remain intact. The source/wrapper/sdist-built installed-wheel scenarios all pass. Only tracker completion files change after qualification. Python3.11 syntax was checked; Python3.11 interpreter and macOS execution remain unclaimed. Failed setup attempts, the review regression before/after, and both successful source generations are recorded separately under verification/task-15.05/; source-suite-final is authoritative for this delivered runtime.

Only 15.05 is completed. Native config and provider CLI administration, resolver/provenance integration and first-party providers remain pending. Package version stays 0.20.1. Final archive integrity, package-sensitive reruns and exact code binding to the full source qualification are recorded in the adjacent delivery report; no superseded-archive run is attributed to the final ZIP.
<!-- /task-completion: 15.05 cycle=c9b37af4532b4af68b2308645d335494 5880f4293214a73e299a73efbc42af41238a7407ae3a2e189b72087dacc2205e -->

<a id="todo-15-06"></a>
## 15.06 — Validate provider configuration and user-controlled execution policy

### Completion recorded 2026-09-24T17:40:13+00:00

Canonical task: [15.06](TASKS.md#todo-15-06). Recorded without Git history.

<!-- task-completion: 15.06 cycle=407466c2870946febaf056384bc384a1 a0caffe0dc1511edd98482e593377acf9b97272f2920aaf5a4456583d93c80dd -->
Implemented native provider project/user configuration with explicit invocation precedence, per-provider non-secret settings, bounded captures, mandatory bundled discovery, bindings/disabling, user execution ceilings and semantic-vs-structural failure separation. Added exact settings/input fingerprints and stale-capture checks. Added 52 tests plus additive installed-distribution acceptance; fixed TOML Unicode scalar serialization and combined-policy size errors, and preserved provider-free ordinary imports through shared core primitives. All 1,613 source tests passed non-root on Linux x86-64 / CPython 3.13.5 in four whole-module shards with exact case accounting and zero failures, errors or skips. See [qualification](verification/task-15.06/source-full-5/report.json) and [configuration contract](docs/PROVIDER-CONFIGURATION.md). Prior fixtures/history/assertions retained. Provider-aware CLI/resolution wiring and first-party plugins remain later tasks; Python 3.11/macOS execution not claimed. Corrected development/launcher attempts retained in evidence.
<!-- /task-completion: 15.06 cycle=407466c2870946febaf056384bc384a1 a0caffe0dc1511edd98482e593377acf9b97272f2920aaf5a4456583d93c80dd -->

<a id="todo-14-05"></a>
## 14.05 — Resolve providers lazily with complete provenance and failure reasons

### Completion recorded 2026-09-24T18:42:19+00:00

Canonical task: [14.05](TASKS.md#todo-14-05). Recorded without Git history.

<!-- task-completion: 14.05 cycle=5ff1a103b89144cea9e3f2075baeb6e3 a19f9122216fa6030144709779fdd8d437345ac544975c837509d903f94b0925 -->
Implemented explicit lazy provider resolution with captured configuration, deterministic registry selection, independent artifact trust and bounded isolated workers. None/inspect/skip paths do not discover or execute providers; requested-provider failures remain distinct and never fall back. Host-owned detached provenance binds exact requests, selected origins, loaded identities, captured files/dependencies, approval generation and non-secret configuration fingerprints. Stale config/source/approval discards results. Added 44 tests plus an insert-only installed-wheel acceptance workflow covering bundled, file and actual packaged providers. Full non-root Linux/CPython 3.13.5 regression suite: 1657 tests passed, no failures/errors/skips, exact accounting across four whole-module processes; baseline 1613 passed. See docs/PROVIDER-RESOLUTION.md and verification/task-14.05/README.md. CLI policy integration, caching and first-party plugins remain later tasks; Python 3.11/macOS execution not claimed.
<!-- /task-completion: 14.05 cycle=5ff1a103b89144cea9e3f2075baeb6e3 a19f9122216fa6030144709779fdd8d437345ac544975c837509d903f94b0925 -->

<a id="todo-14-06"></a>
## 14.06 — Deduplicate deterministic resolution within coherent invocations

### Completion recorded 2026-09-24T20:02:01+00:00

Canonical task: [14.06](TASKS.md#todo-14-06). Recorded without Git history.

<!-- task-completion: 14.06 cycle=a3ac1380eb9c40bf8f4f136aa844f3ac 93395eedcb37d83d9e5903b16f01c9acbd65591f82061926d3a05de3a312bb55 -->
Implemented explicit invocation-local deterministic provider resolution with bounded serialized LRU payloads and independent provider-generation pins. Exact raw requests, selected artifact/dependency and configuration/authorization identities plus loaded plugin versions/schema identify reusable valid interpretations and deterministic rejections. Every hit rechecks metadata, selected capture and independent authorization; observable changes invalidate the scope rather than refreshing or falling back. Concurrent eligible requests share work; reports are detached and identify original-worker observations. Added 45 tests including source/fresh-wrapper and additive installed-wheel ten-case acceptance through bundled, file and actual installed providers. Full non-root Linux/CPython 3.13.5 suite: 1702 passed, zero failures/errors/skips, exact accounting across four whole-module processes; corrected-environment unchanged baseline: 1657 passed. See docs/PROVIDER-INVOCATIONS.md and verification/task-14.06/README.md. No persistent cache, ordinary CLI resolution, first-party plugins or Python 3.11/macOS execution claimed.
<!-- /task-completion: 14.06 cycle=a3ac1380eb9c40bf8f4f136aa844f3ac 93395eedcb37d83d9e5903b16f01c9acbd65591f82061926d3a05de3a312bb55 -->

<a id="todo-14-07"></a>
## 14.07 — Ship plugin conformance tooling and two genuinely different examples

### Completion recorded 2026-09-24T21:00:10+00:00

Canonical task: [14.07](TASKS.md#todo-14-07). Recorded without Git history.

<!-- task-completion: 14.07 cycle=76c22281048d4646a5a84a00a700b97b 91400415b10cdfc0177c9bf027c4e757d2b4c80fe3db7fe674748c7dad23fc3d -->
Implemented versioned data-only provider conformance suites and independently authorized fresh-worker checks. Complete preflight validation enforces positive/negative cases, exact JSON descriptions and diagnostic expectations; API/provider/version/schema mismatches are rejected before parsing. Fresh repetitions bypass caches and detect observed nondeterminism. Reports are detached and bounded, cancellation/stale artifacts or approvals never pass, and metadata-only listing executes no candidate. Shipped standalone demo_tokens and separately installable demo_json with 14 and 19 corpus cases plus documented offline config, diagnostics and version contracts. Added 41 tests including source/fresh-wrapper and additive installed-wheel acceptance; entry-point example built from verified sdist. Full non-root Linux CPython 3.13.5 suite: 1743 passed with no failures/errors/skips and exhaustive accounting; unchanged baseline 1702 passed. See docs/PROVIDER-CONFORMANCE.md and verification/task-14.07/README.md. Examples are not production providers; no automatic authoring validation, approvals, model calls, Python 3.11 interpreter or macOS execution claimed.
<!-- /task-completion: 14.07 cycle=76c22281048d4646a5a84a00a700b97b 91400415b10cdfc0177c9bf027c4e757d2b4c80fe3db7fe674748c7dad23fc3d -->

<a id="todo-15-07"></a>
## 15.07 — Expose provider discovery inspection checks and trust administration

### Completion recorded 2026-09-24T21:45:01+00:00

Canonical task: [15.07](TASKS.md#todo-15-07). Recorded without Git history.

<!-- task-completion: 15.07 cycle=b19867690c9040c6a2a5e8e838171a2f 05a88c4c083541746d178750e6437fcecbe2fc5c4584d2f84fd5c67786893420 -->
Implemented the public providers list/show/check/approve/revoke family. Metadata views expose candidate origins, IDs, binding/disabled state, active interpreter and recorded-trust selection previews without reading provider source or importing code. Explicit review captures artifact scope; approval requires that fingerprint. A separate bounded no-model worker exchange loads only an independently approved interface without calling its parser; explicit data-only corpora use fresh-worker conformance. User-local pin/directory grants remain separate; stored-key revocation survives missing source, guards concurrent replacement and cannot affect bundled trust. Help/completion are static, JSON streams exclude plugin chatter, and provider commands leave tracker bytes unchanged. Added 59 tests and additive installed-wheel acceptance. Full non-root Linux CPython 3.13.5 qualification: 1802 passed, no failures/errors/skips, exact accounting; baseline 1743 passed. Separate source/fresh-wrapper/isolated installed-wheel qualification passed the same ten cases and 19 actual CLI calls in each mode. See docs/PROVIDER-ADMINISTRATION.md and verification/task-15.07/README.md. No automatic task validation, production provider implementations, sandbox guarantee, macOS run or Python 3.11 interpreter run is claimed.
<!-- /task-completion: 15.07 cycle=b19867690c9040c6a2a5e8e838171a2f 05a88c4c083541746d178750e6437fcecbe2fc5c4584d2f84fd5c67786893420 -->

<a id="todo-15-08"></a>
## 15.08 — Qualify bundled-root invariants and safe discovery across installations

### Completion recorded 2026-09-24T23:04:28+00:00

Canonical task: [15.08](TASKS.md#todo-15-08). Recorded without Git history.

<!-- task-completion: 15.08 cycle=701526acd6b74e12b702d0f246ec3ea8 c1dbbf59b9481d6ff31be428a2dea28d2fd905fa0cd40e506db3453a1b41cce3 -->
Qualified unconditional bundled discovery and safe metadata inspection through one shared 31-command workflow under source, physically relocated source, actual editable installation, verified sdist-built wheel and fresh/reused wrapper. Poisoned bundled fixtures travel through disposable packaging only; hostile user/project/installed lookalikes and an absent optional dependency cannot silently replace or load bundled code. Native disabled candidates, configuration limits, exact review/approval, ambiguity, explicit replacement, stale/disabled bindings, revocation and missing/unsafe roots are checked. Every invocation has a PID-bound guard receipt; six positive controls per mode exercise forbidden reads/imports/exec/workers/network. Added a reproducible offline qualification runner and 30 tests without changing runtime or inherited tests. Full non-root Linux CPython 3.13.5 suite: 1832 passed, no failures/errors/skips, exact accounting; baseline 1802 passed. All five modes passed independently with unchanged inputs. See docs/PROVIDER-DISCOVERY-QUALIFICATION.md and verification/task-15.08/README.md. G15.1, production plugins, automatic task-model policies and platform gates remain separate; no macOS or Python 3.11 interpreter qualification or sandbox claim.
<!-- /task-completion: 15.08 cycle=701526acd6b74e12b702d0f246ec3ea8 c1dbbf59b9481d6ff31be428a2dea28d2fd905fa0cd40e506db3453a1b41cce3 -->

<a id="todo-14-08"></a>
## 14.08 — Qualify the runtime fault matrix and plugin-free fast paths

### Completion recorded 2026-09-25T00:20:50+00:00

Canonical task: [14.08](TASKS.md#todo-14-08). Recorded without Git history.

<!-- task-completion: 14.08 cycle=1cbe64c677d640f6820ef69a4386bd9b f5c5c1fa8c4928e273a8ede5309d4d95bbd4cd1eac323775779e7a6f626710ac -->
Qualified the integrated runtime fault matrix and plugin-free fast paths through one reusable 26-case hostile corpus under copied source, fresh/reused wrapper and a verified sdist-built installed wheel. Typed failures retain exact raw data; a healthy provider executes after every fault. Each mode also runs 37 actual public CLI commands, six positive audit controls and the unchanged six-case process-tree scenario. Structural checks require one worker for 64 repeated coherent requests, 128 retained freshness discoveries, zero work for 30 absent/inspect/skip requests, bounded captures/cache, no descriptor growth and reaped workers. Added 37 tests, a reproducible offline qualification runner and ownership documentation without changing runtime or inherited tests. Full non-root Linux CPython 3.13.5 suite: 1869 passed with zero failures/errors/skips and exact case accounting; unchanged baseline 1832 passed. All three installations passed independently. See docs/PROVIDER-RUNTIME-QUALIFICATION.md and verification/task-14.08/README.md. G14.1/G15.1, production plugins, automatic task-model policies and platform gates remain separate. No Python 3.11 interpreter/macOS qualification, live service calls, sandbox claim or universal determinism claim.
<!-- /task-completion: 14.08 cycle=1cbe64c677d640f6820ef69a4386bd9b f5c5c1fa8c4928e273a8ede5309d4d95bbd4cd1eac323775779e7a6f626710ac -->

<a id="todo-g14-1"></a>
## G14.1 — Accept versioned provider runtime and conformance

### Completion recorded 2026-09-25T02:57:28+00:00

Canonical task: [G14.1](TASKS.md#todo-g14-1). Recorded without Git history.

<!-- task-completion: G14.1 cycle=cabc2ba7bd5d41a7aee2ed4d9d0ba753 8729a067dcdf1b288a6075dc4a4b6bb91a0891be1b6c93d3aefbf21f56af21d5 -->
Accepted the completed 14.01–14.08 typed, bounded, lazy provider runtime and third-party conformance contract. The per-member crosswalk in docs/PROVIDER-RUNTIME-ACCEPTANCE.md and verification/gate-G14.1/acceptance-map.json is checked against actual passing test records, current input hashes and complete source/wrapper/installed evidence; not inferred from completed checkboxes or old counts.

Actual qualification: /tmp/qtg141/env/bin/python -B verification/gate-G14.1/run_shards.py /tmp/qtg141/queuetie-0.20.1 /tmp/qtg141/queuetie-0.20.1/verification/gate-G14.1/full-source passed all 1869 discovered tests once, in four isolated whole-module groups, with zero failures, errors, skips, expected failures or unexpected successes. The same interpreter ran verification/gate-G14.1/foreground.py scripts/verify_provider_runtime.py --output verification/gate-G14.1/runtime-qualification: copied source, fresh/reused wrapper and isolated wheel built from a verified extracted sdist all passed. Each mode exercised the unchanged 26-case hostile corpus, 37 actual CLI commands, six positive audit controls and six process-tree cases. Independent totals: 78 runtime cases, 111 CLI-command checks, 18 positive controls and 18 process-tree cases. A healthy provider ran after every fault. The strict generated-view/evidence check passed before completion.

The current suite includes every mapped SDK, strict JSON/results/transport, worker/limits, resolution/provenance, invocation reuse, conformance and integrated fault owner, plus supporting registry/trust/configuration tests and real installed-example acceptance. Concrete fixtures include tests/fixtures/provider_runtime/matrix.json and hostile.py, tests/provider_runtime_driver.py, tests/provider_worker_limits_scenario.py, and the distinct demo_tokens and demo_json corpora (14 and 19 cases). The evidence also verifies one worker plus 63 cache hits for 64 coherent requests, 128 retained freshness discovery checks, zero discovery/execution for 30 absent/inspect/skip requests, bounded captures/cache and scoped cleanup. Six deliberately damaged-evidence controls are rejected by the gate reviewer.

No production runtime, inherited tests, fixtures or maintained scripts changed. Prior completion and verification history is preserved. The first gate-review helper used a single-run report predicate on the whole-module aggregate; that helper error was corrected without changing tests, inventing a report pattern or replaying completion. Its failed attempt is retained.

Scope: non-root UID 1000, Linux x86-64 CPython 3.13.5, local offline setuptools 82.0.1/wheel 0.46.1. Python 3.11 grammar was checked; Python 3.11 interpreter and macOS execution were not run. Local interpretation is not evidence of model access or execution. Process containment is not a sandbox, and deliberately detached descendants remain outside product cleanup. Finite conformance is not universal determinism. Only G14.1 is completed; G15.1, 07.01/G07.1, automatic task-model policy integration, production first-party plugins and later release gates remain separate. Full exact-ZIP verification follows completion and is recorded in the adjacent delivery report, not claimed here in advance.
<!-- /task-completion: G14.1 cycle=cabc2ba7bd5d41a7aee2ed4d9d0ba753 8729a067dcdf1b288a6075dc4a4b6bb91a0891be1b6c93d3aefbf21f56af21d5 -->

<a id="todo-g15-1"></a>
## G15.1 — Accept unconditional bundled discovery and trust policy

### Completion recorded 2026-09-25T04:08:36+00:00

Canonical task: [G15.1](TASKS.md#todo-g15-1). Recorded without Git history.

<!-- task-completion: G15.1 cycle=fc7cb8fd6d534c13b0711dd2a57e525b aa5fa0a872d3c8ea5e360b70c575d0fda789fe2876af232ecb195828e0bd6ae3 -->
Accepted completed members 15.01–15.08: mandatory package-relative bundled discovery, captured file and active-interpreter entry-point metadata, explicit bindings without implicit authorization/fallback, reviewed user-local artifact/directory trust, native configuration and public provider administration. docs/PROVIDER-DISCOVERY-ACCEPTANCE.md maps the contracts to maintained regression owners.

Current source qualification ran ["/tmp/qt-new-plan/env/bin/python", "-B", "/tmp/qt-new-plan/queuetie-0.20.1/verification/gate-G15.1/run_shards.py", "/tmp/qt-new-plan/queuetie-0.20.1", "/tmp/qt-new-plan/queuetie-0.20.1/verification/gate-G15.1/full-source"]: all 1869 unique discovered tests passed once in four whole-module groups, with zero failures, errors, skips, expected failures or unexpected successes. Code, tests, fixtures and maintained scripts are unchanged from the exact saved G14.1 input; this run includes the new planning backlog and documentation. The gate's 351 mapped test cases passed, including shared source/wrapper/installed fixtures; full per-case evidence and source hashes are retained.

Current integrated command ["/tmp/qt-new-plan/env/bin/python", "-B", "/tmp/qt-new-plan/queuetie-0.20.1/scripts/verify_provider_discovery.py", "--output", "/tmp/qt-new-plan/queuetie-0.20.1/verification/gate-G15.1/discovery"] passed source, physical relocation, actual editable installation, verified sdist-built wheel and fresh/reused wrapper. Each ran 31 actual CLI commands in 13 phases and six positive audit controls, for 155 command outcomes and 30 controls. tests/provider_installation_scenario.py packages broken test-only providers into disposable copies, verifies artifacts/origins and actual-PID receipts, and checks binding/revocation, disabled bundled visibility, forbidden configuration, missing/unsafe roots and provider-free ordinary work. An actually installed entry-point fixture retains an intentionally absent dependency. Focused regression owners test captured helpers, copied projects, changed approvals, malformed stores, concurrency, stale configuration, interface-only loading and explicit corpus conformance.

queuetie check --generated --strict-evidence passed before completion. The requested planning/movement backlog was added through queuetie: four sequences, 22 implementation tasks and four future gates, all pending. Only G15.1 is completed here; prior task definitions, sequence memberships and history are preserved. See verification/planning-backlog for exact creation commands and semantics. No unplanned/rejected state or sequence-move runtime feature is claimed implemented by that backlog.

The previous in-progress G15.1 ZIP was not retained after the user steer; this run recovered from the exact attached G14.1 archive and records fresh evidence rather than inventing missing logs. Current scope: non-root Linux x86-64 CPython 3.13.5, offline setuptools 82.0.1 / wheel 0.46.3. Python 3.11 grammar was checked, but that interpreter and macOS were not run. 07.01/G07.1 and downstream work remain pending. Metadata previews are not execution authority; interface checks are not model conformance or live access; captured-code trust is not a sandbox or arbitrary dependency-closure proof. Exact final-archive checks follow and their actual scope is recorded separately.
<!-- /task-completion: G15.1 cycle=fc7cb8fd6d534c13b0711dd2a57e525b aa5fa0a872d3c8ea5e360b70c575d0fda789fe2876af232ecb195828e0bd6ae3 -->

<a id="todo-16-01"></a>
## 16.01 — Integrate auto required and skip policies into model authoring

### Completion recorded 2026-09-25T05:05:37+00:00

Canonical task: [16.01](TASKS.md#todo-16-01). Recorded without Git history.

<!-- task-completion: 16.01 cycle=d04d59957f614d69815e91fbb4874c63 ffe0c58be978d6fa6efff965016bff16e3ddadf566d221df38da24764fc25c0b -->
Implemented 16.01: auto/required/skip model authoring with user/project/explicit precedence; available trusted-provider resolution outside tracker locks, explicit unvalidated warnings, whole-proposal rejection, detached command-only descriptions/provenance, and fresh same-pair validation without no-op rewrites. Clear, unrelated edits and lifecycle operations remain provider-free. Added 41 tests and shared source/wrapper/installed-wheel acceptance. All 1910 source tests passed non-root on Linux CPython 3.13.5, zero failures/errors/skips; baseline 1869 passed. See verification/task-16.01/README.md and docs/MODEL-VALIDATION.md. 16.07 publication-boundary provider/trust rechecking and non-Linux/Python 3.11 execution remain pending.
<!-- /task-completion: 16.01 cycle=d04d59957f614d69815e91fbb4874c63 ffe0c58be978d6fa6efff965016bff16e3ddadf566d221df38da24764fc25c0b -->

<a id="todo-16-02"></a>
## 16.02 — Resolve model descriptions in task context and selection outputs

### Completion recorded 2026-09-25T05:41:40+00:00

Canonical task: [16.02](TASKS.md#todo-16-02). Recorded without Git history.

<!-- task-completion: 16.02 cycle=fc4edde8d5974cf5a8d0e6eb950ae575 2ff9ecf6426073de87fefb964db01bb1902dbfc737669b6b6b65ce26f7ee0487 -->
Implemented 16.02: explicit --resolve-model on addressed/inventory/context status, next, plan and select; exact raw pairs and complete unit summaries retained, typed descriptions and host provenance added as transient data, failures do not influence recommendation/selection or become storage. One bounded invocation serves displayed requests only; absent/empty/raw/ID-only paths remain provider-free. Documented incompatible flag combinations and safely escaped human output. Added 36 tests plus a shared 22-command source/wrapper/installed-wheel scenario. All 1946 source tests passed non-root on Linux CPython 3.13.5 (zero failures/errors/skips); unchanged baseline 1910 passed. See docs/MODEL-RESOLVED-INSPECTION.md and verification/task-16.02/README.md. Strict model checks, standalone model commands, 16.07 publication freshness and production providers remain pending; Python 3.11 interpreter and macOS qualification were not run.
<!-- /task-completion: 16.02 cycle=fc4edde8d5974cf5a8d0e6eb950ae575 2ff9ecf6426073de87fefb964db01bb1902dbfc737669b6b6b65ce26f7ee0487 -->

<a id="todo-16-03"></a>
## 16.03 — Describe standalone specifications without creating a tracker

### Completion recorded 2026-09-26T00:46:06+00:00

Canonical task: [16.03](TASKS.md#todo-16-03). Recorded without Git history.

<!-- task-completion: 16.03 cycle=2e85ff51fee94ca896e54896cf6081a5 bb4881c26de456c421e69427e1368844e58e320ca0aca4ae00eda28ac7632884 -->
Implemented standalone `model describe --provider ... --spec ...|--spec-file ...`, including exact UTF-8 stdin, preserved BOM/CRLF/multiline text and the existing 16,384-byte structural bound. The command never discovers or initializes a tracker. Only an explicit project root enables native project settings and scoped trust; bundled/user sources and explicit source/binding/trust options reuse the existing discovery and authorization contract. The shared task-inspection resolver preserves raw requests, typed results, diagnostics, provenance, worker limits and late-configuration failures. Strict mode accepts only valid resolution, returning unsuccessful results in structured exit-2 error details without tracker, trust or persistent interpretation-cache writes.

Verification passed on Linux x86_64 / CPython 3.13.5 / Bash 5.2.37 as an unprivileged user: all 1,946 baseline tests; all 1,983 updated-source tests with exact discovery/accounting; 37 focused standalone tests; 36 inherited resolved-inspection tests; and 66 extended command-contract checks. Every complete suite has zero failures, errors, skips, expected failures or unexpected successes. The final source/wrapper/sdist-built-wheel workflow passed 75 real commands with exact input, explicit approval scope, strict/non-strict failures and unchanged byte/name/mode/mtime snapshots. The cold-wrapper integration invokes standalone description before any version/bootstrap priming. Its existing virtual-environment installation is distinguished from tracker/trust/cache writes.

All inherited test identities and historical evidence are retained. Six existing tests/fixtures are extended for the 19th canonical verb and installed scenario, without removing prior behavioral assertions. The initial new-test harness typo and four stale command-vocabulary failures are recorded with their corrections and passing reruns. See [task qualification](verification/task-16.03/README.md), [full source results](verification/task-16.03/runs/full-source-final/report.json), [installation modes](verification/task-16.03/runs/modes-final/report.json), and [preservation](verification/task-16.03/preservation.json).

No live requests, SDK dependency, automatic trust, provider-driven scheduling, model execution or new production provider grammar is added. Runtime package version remains 0.20.1. Other task/gate and platform claims are unchanged; Python 3.11 grammar checking is not a Python 3.11 runtime or macOS qualification. Exact final-ZIP verification follows as a separately hash-bound delivery record.
<!-- /task-completion: 16.03 cycle=2e85ff51fee94ca896e54896cf6081a5 bb4881c26de456c421e69427e1368844e58e320ca0aca4ae00eda28ac7632884 -->

<a id="todo-16-04"></a>
## 16.04 — Check all model requests and optional single-model-unit policy

### Completion recorded 2026-09-26T01:51:37+00:00

Canonical task: [16.04](TASKS.md#todo-16-04). Recorded without Git history.

<!-- task-completion: 16.04 cycle=395a5280d32d41fabe4073719bf7b582 cbf7633a471738e9d54f15c0fecd4c64771ad7d85586b6f92a75bccc8671db87 -->
Implemented explicit catalogue model checks: `check --models`, `--strict-models`, `--model-scope live|archived|all`, and independent `--single-model-units`. All selected live definitions (including completed, optional, blocked and deferred tasks) and explicit archived definitions retain their exact raw requests, typed resolutions, diagnostics and provenance. Reports include every issue in stable order with explicit scopes and counts. Invalid/plugin-error results fail; unvalidated requests warn unless strict. Unit policy compares exact stored pairs over complete live-unit membership, rejects mixed/conflict, and does not import provider services when used alone. Archived requests are interpreted currently and never merged into invented historical or live namesake units. Ordinary check remains structural and provider-free; no scheduling, tracker, trust or persistent interpretation-cache write is added.

Qualification passed as an unprivileged user on Linux x86_64 / Python 3.13.5 / Bash 5.2.37: 1,983 baseline tests; 2,022 updated-source tests with exact discovered-case accounting; all 39 focused tests; and 108 public command checks across copied source, a real fresh/reused wrapper, and an isolated wheel built from a verified sdist. Final complete qualification reports have zero failures, errors, skips, expected failures or unexpected successes. Every inherited test ID remains; the original distribution test only gains eleven inserted lines for the new installed workflow. Exact raw text, full failure envelopes, all four unit states, no-write snapshots, shared resolution, safe output, interruption and unchanged scheduling are covered.

The tool interpreter's startup hook initially bypassed an inherited test guard on the unchanged baseline. This was reproduced independently and resolved by using clean standard Python with offline local build dependencies, not by weakening code, assertions or guards. A separate installation-workflow attempt correctly rejected the group-writable artifact-directory ancestor; that fixture was relocated to a secure temporary workspace without changing security checks. Interrupted/tool-environment and early focused development attempts are retained separately from the passing qualification. See [qualification](verification/task-16.04/README.md), [source tests](verification/task-16.04/qualification/full-source/report.json), [installation modes](verification/task-16.04/qualification/modes/report.json), and [environment](verification/task-16.04/ENVIRONMENT.md).

Only task 16.04 is completed. Version remains 0.20.1. No live model API, SDK dependency, automatic trust or global model-driven scheduling policy is introduced. Later model-CLI tasks and unexecuted platform gates remain open; Python 3.11 grammar checks are not runtime/platform qualification. Exact final-ZIP testing is recorded separately beside the ZIP so the tested artifact is not changed by its own verification logs.
<!-- /task-completion: 16.04 cycle=395a5280d32d41fabe4073719bf7b582 cbf7633a471738e9d54f15c0fecd4c64771ad7d85586b6f92a75bccc8671db87 -->

<a id="todo-16-05"></a>
## 16.05 — Complete human presentation filters help and safe shell completion

### Completion recorded 2026-09-26T02:50:56+00:00

Canonical task: [16.05](TASKS.md#todo-16-05). Recorded without Git history.

<!-- task-completion: 16.05 cycle=2162ecb0d11c4fc388f36ab9ec43e6a8 56fd457ed7e3195c69229c77106ed96e1c37f5d8d8b8cf13041807e0c6e5489d -->
Implemented metadata-only provider/candidate completion and completed the human model-presentation contract. `add/edit/status --model-provider`, `model describe --provider`, provider-administration operands and explicit `--candidate` complete native file/entry-point metadata without importing provider source, capturing reviewed artifacts, reading trust stores, starting workers, approving providers or calling model APIs. Static help/version/actions/flags/choices remain discovery-free. Native user/project/invocation scopes, repeated discovery directories, standalone no-implicit-project semantics, invalid/racing quiet failure, archived/uninstalled inventory names and advisory disabled/untrusted/conflicting names are documented and tested. The real Bash asset also completes `--spec-file` paths, including spaces and equals forms. A literal nonexpanding byte-cursor transport reconstructs Readline arguments and trims already-present equals/colon prefixes; actual interactive Tab-key regressions cover quoted roots, escaped filenames and candidate IDs.

Existing provider/presence filters, exact raw pairs, compact escaped indicators and full detail views are retained and qualified with labels, paging, completed/archived definitions and full ancestry trees. Inventory and tree modes remain deliberately separate. Help and documentation distinguish raw requests from interpretation and execution evidence, define all six resolution statuses and distinguish unit policy. Dynamic human/argument error text escapes control/format/separator/surrogate characters, and JSON uses reversible ASCII escaping without changing decoded values, envelopes or exit behavior. Recognized credential settings, ambient credentials, plugin chatter and unexpected exceptions are covered; opaque raw specifications are not silently redacted or normalized.

Qualification passed unprivileged on Linux x86_64 / Python 3.13.5 / Bash 5.2.37: 2,022 unchanged baseline tests, 2,059 updated-source tests with exact case accounting (37 added cases), 24 model source/wrapper integration cases, and 105 CLI plus 54 real Bash checks across copied source, fresh/reused wrapper and an isolated sdist-built wheel. Every final complete suite has zero failures, errors, skips, expected failures or unexpected successes. Every inherited test ID is retained. Three old completion guard probes were updated to remain static instead of denying the metadata suggestions now required by 16.05; all guards remain, and new malicious-sentinel/positive-control/no-write tests cover dynamic discovery. The distribution test only receives an inserted installed workflow.

The initial unchanged baseline run exposed this tool interpreter's startup hook bypassing inherited test guards. The failure was independently reproduced; clean standard Python with offline local build dependencies restores the guards without changing or skipping tests. Early new-fixture schema/report-key mistakes and the incomplete tool-interpreter run remain separate development/environment evidence, not passing results. See [qualification](verification/task-16.05/README.md), [source suite](verification/task-16.05/runs/full-source/report.json), [installation modes](verification/task-16.05/runs/modes/report.json), [preservation](verification/task-16.05/preservation-before-completion.json), and [environment](verification/task-16.05/ENVIRONMENT.md).

Only task 16.05 is completed. Version remains 0.20.1. No scheduling policy, model-quality ranking, automatic approval, model API request or persistent interpretation/completion cache is added. Later model-CLI tasks and unexecuted Python/platform gates remain open. Exact final-ZIP verification is recorded externally beside the ZIP so its test logs cannot change the artifact being verified.
<!-- /task-completion: 16.05 cycle=2162ecb0d11c4fc388f36ab9ec43e6a8 56fd457ed7e3195c69229c77106ed96e1c37f5d8d8b8cf13041807e0c6e5489d -->

<a id="todo-16-06"></a>
## 16.06 — Finalize stable model CLI envelopes reason codes and exit behavior

### Completion recorded 2026-09-26T03:59:32+00:00

Canonical task: [16.06](TASKS.md#todo-16-06). Recorded without Git history.

<!-- task-completion: 16.06 cycle=e9ec7371223543ec94b1db89e72a310a 19628c133e08d601ad844c0d47ebb62087557b2a22fd85a69f545258f1241232 -->
Finalized the existing version-1 CLI contract for task model inspection, standalone description, provider administration and model checks. All adapters use the common serializer and error presenter: successful JSON goes only to stdout, expected errors only to stderr, with a single trailing newline, stable canonical verb and reversible ASCII escaping. No second envelope, compatibility mode or 0.20.1 old-code aliases are added. Root-level leftover-argument errors retain the parser-selected verb without guessing from argument values; a genuinely pre-parse interruption has null identity.

Required model checks/authoring and strict standalone description retain model_validation_failed, exit 2 and complete raw requests, resolutions, diagnostics, provenance and policy/check reports. Non-strict inspection can return invalid/unvalidated/plugin-error results successfully. Provider administration now distinguishes provider_configuration_failed, provider_selection_failed, provider_trust_failed, provider_artifact_failed and provider_plugin_failed at typed boundaries; detailed reasons and complete selection/load/conformance reports are retained. Invalid flag combinations, malformed model/corpus/Unicode data, I/O, captured-input conflicts and host interruptions remain distinct. Human/English messages are never used for classification, and worker chatter and unexpected exceptions cannot corrupt the public streams.

Shared typed interruption handling returns 130 for host KeyboardInterrupt or TaskError(interrupted), including early parser/validation/adapter paths. Worker cancellation/timeout is resolution data instead. Existing bounded worker cleanup is exercised through five file-barrier real-SIGINT scenarios per mode; no speculative rollback is claimed. Broken stdout or stderr uses quiet exit 0, including required errors, parser/help output and delayed buffered flushes; interrupted reporting and in-process stream handling are covered too. No global SIGPIPE policy is changed, no caller stream is closed, and no operation is retried or undone on EPIPE.

Qualification passed unprivileged on Linux x86_64, Python 3.13.5, Bash 5.2.37: 2,059 unchanged baseline tests and 2,100 updated-source tests with exhaustive case accounting (41 added cases); 2 new source/wrapper integration cases; and 213 CLI commands, 15 real host-interrupt checks and 21 closed-pipe checks across copied source, fresh/reused wrapper and an isolated sdist-built wheel. Every final complete suite has zero failures, errors, skips, expected failures or unexpected successes. Source and modes qualify the same unchanged input manifest. Every inherited test ID remains. The inherited configuration scenario updates one exact error-code expectation; the existing distribution test receives the new installed scenario. All other inherited test assertions are retained.

Early new-fixture mistakes are retained as development evidence and are not claimed as passes. Clean standard Python and offline local build dependencies avoid the tool interpreter's known startup-hook interference; no guard is weakened, no test skipped and no online package installation used. See [qualification](verification/task-16.06/README.md), [source suite](verification/task-16.06/runs/full-source/report.json), [installation modes](verification/task-16.06/runs/modes/report.json), [preservation](verification/task-16.06/preservation-before-completion.json) and [environment](verification/task-16.06/ENVIRONMENT.md).

Only task 16.06 is completed. Version remains 0.20.1. No scheduling policy, automatic provider approval, live model API request, persistent interpretation cache or validation publication redesign is added. Tasks 16.07/16.08 and unexecuted Python/platform gates remain open. The exact final ZIP is qualified from a fresh extraction, with external verification evidence so that the archive being tested stays immutable.
<!-- /task-completion: 16.06 cycle=e9ec7371223543ec94b1db89e72a310a 19628c133e08d601ad844c0d47ebb62087557b2a22fd85a69f545258f1241232 -->

<a id="todo-16-07"></a>
## 16.07 — Reject stale validation before publication without locking workers

### Completion recorded 2026-09-26T04:47:45+00:00

Canonical task: [16.07](TASKS.md#todo-16-07). Recorded without Git history.

<!-- task-completion: 16.07 cycle=4019834f7c844c6989e39fb50127ec39 2841afe1e740e6e72a80b5a724c0709b8be2bb99ba4c12fc9731f2b83e13662c -->
Implemented host-only transient model-publication receipts for explicit validated authoring. Workers/hooks still run outside tracker locks. The final compare follows fresh locked task/reference/candidate preparation and output rendering, before the ordinary publisher. It checks captured configuration generations, requested/canonical discovery bindings, invocation metadata and trust snapshots, selected artifact/dependency closure, selection and authorization generations, then rechecks metadata/trust/bindings/configuration. No worker, interpretation, approval, arbitrary callback, persistent cache or retry runs under the writer lock.

Stale provider observations fail explicitly with conflict, exit 2, reason=model_validation_stale and publication=not-started, retaining the complete original policy/resolution report. Its accepted=true is an earlier observation, not current authorization. Unchanged auto-unvalidated results remain metadata-only. User-default skip rechecks only captured configuration; explicit/project skip stays provider-free. Batches and previews reject before intentional partial publication; no-op pairs still validate. Independent edits survive; changed task aliases or allocated candidates conflict without retargeting. Editor drafts and host cancellation are preserved. Approval's existing reviewed-code recheck rejects unseen replacements. Injected pre/post canonical and generated writes retain the existing per-file CAS/durability/sync/retry boundary, with no claim of rollback of already published files or elimination of noncooperating final filesystem compare/replace races.

Verification: fresh unchanged supplied baseline 2100 tests; candidate complete suite 2137 tests; 37 new cases with all inherited cases retained; focused 37 tests. Complete suites have zero failures/errors/skips/expected failures/unexpected successes and exhaustive case accounting. Source, fresh/reused wrapper and a verified-sdist-built isolated installed wheel pass 96 CLI commands across 30 scenarios, including 27 coordinated barrier checks. The shared scenario covers post-validation writers, helper changes, revocation, configuration and task-alias rebinding, candidate conflicts, interruption, retained editor drafts and a writer completing while the actual provider worker is paused. Same-request fresh validation remains a byte/mode/mtime no-op. Source manifests are unchanged and identical across suite and modes. Baseline regression probes reproduce stale source/revocation publication; the candidate rejects both.

Evidence: verification/task-16.07/README.md, COMPLETION.md, ENVIRONMENT.md, environment.json, implementation.patch, preservation-before-completion.json, runs/baseline/report.json, runs/full-source/report.json, runs/modes/report.json, runs/stale-5.json and native/ command records. Qualification used uid 1000, Linux x86_64, Python 3.13.5 and Bash 5.2.37 with offline build dependencies and synthetic providers, no model APIs/credentials. Package remains 0.20.1. Only 16.07 is completed; 16.08 and unexecuted platform gates remain open. The exact deliverable is verified separately after completion so its logs cannot mutate the ZIP they identify.
<!-- /task-completion: 16.07 cycle=4019834f7c844c6989e39fb50127ec39 2841afe1e740e6e72a80b5a724c0709b8be2bb99ba4c12fc9731f2b83e13662c -->

<a id="todo-16-08"></a>
## 16.08 — Qualify end-to-end model workflows in source wrapper and wheel

### Completion recorded 2026-09-26T05:27:47+00:00

Canonical task: [16.08](TASKS.md#todo-16-08). Recorded without Git history.

<!-- task-completion: 16.08 cycle=7c533ce1c7d5432cb1cd67a40f64549d d4735e7d48b7b222b7204f041f4063e6e45c287fdcec4e2e8aa674052bcb5122 -->
Implemented task 16.08 as one reusable continuous real-command model workflow and the maintained scripts/verify_model_cli.py qualifier. The same project/requests/trust/history progress through standalone description without tracker creation, metadata-only discovery and explicit pinned approval/revocation, exact UTF-8 inline/file/stdin setting/replacement/clearing, auto/required/skip and project/invocation policies, raw/resolved inspection, paging and unchanged scheduling, live/completed/archived/all checks, strict/unvalidated and exact-unit policy, and publication conflicts. Six coordinated barriers cover independent title edits, helper replacement, revocation, configuration rebinding, competing model pairs and an actual worker proving writer-lock freedom. Broken-provider ordinary workflows stay provider-free; rejected writes preserve independent work and raw requests.

Every mode executes 103 CLI commands, 40 assertions, six concurrency checks and six positive host guard controls. The source, fresh/reused Bash wrapper and isolated installed wheel built from a fully verified sdist pass 309 commands, 120 assertions, 18 barriers and 18 host controls in total. Local synthetic providers only; no first-party semantics, credentials or model APIs. Command/build environment allowlists, no-index/no-deps installation, actual process/origin receipts, positive network controls, worker credential checks and unchanged source/package snapshots establish the tested offline boundaries. pip's local ephemeral loopback capability probe is denied before binding and reported separately; all other network attempts fail even if caught. Isolated bootstrap and worker boundaries are documented; no native-code or OS sandbox claim.

Fresh unchanged baseline: 2137 tests passed. Full updated source: 2181 tests passed. Focused new tests: 44 passed. Complete suites have zero failures, errors, skips, expected failures or unexpected successes, with exhaustive case accounting. All inherited cases/assertions are retained; the existing distribution test only gains the same installed-wheel workflow. Runtime application files and all 4074 inherited evidence files are unchanged. Strict evidence validation rejects incomplete/duplicated/unaudited receipts and source drift; failed development runs remain labeled as failures. Source and all-mode qualification bind the identical frozen source manifest.

Evidence: verification/task-16.08/README.md, ENVIRONMENT.md, environment.json, COMPLETION.md, implementation.patch, qualification-summary.json, preservation-before-completion.json, runs/baseline/report.json, runs/full-source/report.json, runs/modes/result.json, runs/focused-dev2.json and native/ receipts. Execution used unprivileged UID 1000, Linux x86_64, Python 3.13.5 and Bash 5.2.37 with local offline build prerequisites. Only 16.08 is completed. G16.1, 07.01, G07.1, other unexecuted platform gates and first-party provider tasks remain open. Package/CLI version stays 0.20.1. The exact ZIP is verified separately after completion; its report remains outside the immutable archive it identifies.
<!-- /task-completion: 16.08 cycle=7c533ce1c7d5432cb1cd67a40f64549d d4735e7d48b7b222b7204f041f4063e6e45c287fdcec4e2e8aa674052bcb5122 -->

<a id="todo-g16-1"></a>
## G16.1 — Accept model validation and description CLI integration

### Completion recorded 2026-09-26T05:57:02+00:00

Canonical task: [G16.1](TASKS.md#todo-g16-1). Recorded at HEAD `84f0dc04500c9f0d73fa1edd22a4c9728f9d2f9d`.

<!-- task-completion: G16.1 cycle=fa6c889f950743c1ae92e552c7605881 ca81d8e94647c03ddab02a2659f57a3f0e46dc21bf20ff40716c11542b18376d -->
Accepted completed implementation members 16.01–16.08 of the model-cli sequence. docs/MODEL-CLI-ACCEPTANCE.md maps each acceptance criterion to its maintained regression owners. Accepted scope: whole-pair auto/required/skip authoring; opt-in task-context and standalone descriptions retaining exact raw requests; live/completed/archived/all model checks and independent exact-pair unit policy; safe presentation/filtering/help/metadata-only completion; one version-1 envelope with typed errors and stable stream/exit behavior; and freshness-bound publication with workers outside the writer lock.

Actual complete-suite command: `/mnt/data/qtg161-python/bin/python -B /mnt/data/queuetie-G16.1-work/queuetie-0.20.1/verification/task-16.08/run_shards.py /mnt/data/queuetie-G16.1-work/queuetie-0.20.1 /mnt/data/queuetie-G16.1-work/queuetie-0.20.1/verification/gate-G16.1/runs/full-source --jobs 4`. All 2181 currently discovered tests passed exactly once in four isolated whole-module shards: zero failures, errors, skips, expected failures and unexpected successes. Fresh discovery and per-case records agree; 312 model-cli owner cases and the inherited installed-distribution acceptance test passed. The maintained cases re-execute each resolution policy/status, exact file/stdin/editor input, no-op and batch rejection, invalid/unvalidated inspections, archive/unit scopes, real Bash Tab insertion, interruption/closed pipes, stale inputs, cancellation and recovery faults. Runtime, tests, fixtures, maintained scripts and every inherited evidence file remain byte/mode-identical to the supplied task-16.08 bundle. Earlier focused results are retained with their original scope; no new broad audit of already accepted groups 13–15 is claimed.

Actual integrated command: `/mnt/data/qtg161-python/bin/python -B /mnt/data/queuetie-G16.1-work/queuetie-0.20.1/scripts/verify_model_cli.py --output /mnt/data/queuetie-G16.1-work/queuetie-0.20.1/verification/gate-G16.1/runs/modes`. The unchanged tests/model_cli_workflow_scenario.py ran against copied source, a fresh and subsequently reused Bash wrapper, and an isolated installed wheel built from a verified source distribution. Each mode passed 103 real CLI commands, 40 named assertions, six coordinated concurrency checks and six positively exercised host controls: 309 commands, 120 assertions, 18 barriers and 18 controls overall. Evidence includes exact package/interpreter origins, audited command/setup receipts, verified source identities and sdist/wheel hashes. The same project/request/trust history covers standalone no-write behavior, discovery and explicit approval/revocation, policies, replacement/clearing, raw/resolved inspection, all check scopes and publication conflicts. Helper replacement, revocation, config rebinding and competing model edits conflict without publishing the proposal; independent title edits survive, and a real worker proves the writer lock is not held during interpretation. Broken synthetic providers do not block ordinary tracking.

Read-only gate review validates the actual reports, not only success labels; all 29 separate gate-review positive/negative controls passed. Rejected evidence includes omitted/duplicate cases or commands, missing/wrong audit guards, contaminated streams, absent barriers, failed setup, unverified installation and missing offline flags. See verification/gate-G16.1/acceptance-review.json, review-controls.json, runs/full-source/ and runs/modes/ for the exact records. Native queuetie check --generated --strict-evidence --strict-models --model-scope all --single-model-units passed before closure. Native completion preview and the real done command are recorded under verification/gate-G16.1/native/; post-completion checks and preservation evidence follow without altering the qualified implementation.

Only G16.1 is completed. No numbered task, unrelated gate, platform row, first-party provider/integration work or planning-lifecycle item is newly completed; no task definitions or scheduling relationships are changed. Package version remains 0.20.1. Local execution used UID 1000, Linux x86_64, CPython 3.13.5, Bash 5.2.37(1)-release, setuptools 78.1.1 and wheel 0.46.1. Other Python/platform combinations and named CI runners were not executed; 07.01/G07.1 remain open. Local synthetic providers, credential-free environments, offline installation and positively controlled host/fixture network guards establish framework behavior only: no live model/API use, production-provider semantics, arbitrary native-code sandbox, or rollback/atomicity beyond the existing publication/recovery boundaries is claimed. A separate report beside the immutable final ZIP records the actual fresh-extraction verification scope and results.
<!-- /task-completion: G16.1 cycle=fa6c889f950743c1ae92e552c7605881 ca81d8e94647c03ddab02a2659f57a3f0e46dc21bf20ff40716c11542b18376d -->

<a id="todo-17-01"></a>
## 17.01 — Specify Codex grammar capability scope and fixtures

### Completion recorded 2026-09-26T07:34:24+00:00

Canonical task: [17.01](TASKS.md#todo-17-01). Recorded without Git history.

<!-- task-completion: 17.01 cycle=92b85c56ede94d6cb485583900bb8f4f bb0c2941b26dfd3d7cbd9130c45e060bec418d13988f64ce8fcf59b39ae80dd8 -->
Implemented **17.01 — Specify Codex grammar capability scope and fixtures**.

## Delivered

- Added `docs/PROVIDER-CODEX-GRAMMAR.md`: provider-owned bare/strict-JSON syntax,
  only model/reasoning/summary/verbosity controls, exact raw preservation,
  rejection of duplicate/unknown keys, wrong types and reviewed unsupported
  model/effort combinations. The language has explicit Unicode, UTF-8, token,
  scalar-reservation and deterministic nesting boundaries.
- Added a primary-source review retrieved 2026-09-26 UTC, with requested/resolved
  URLs and honest unavailable-revision status. A locally revisioned table has
  seven exact model identities; no prefix/case/snapshot inference, dynamic
  refresh, local Codex settings or service availability claims are used.
- Added description schema `queuetie.codex.model.v1` and independent reference
  tests. Requested options, omissions and descriptive API defaults remain
  separate; effective defaults and service verification remain explicitly false.
  Unknown identities follow explicit warn/reject policy; missing capability
  evidence is a warning rather than invented support or a silent downgrade.
- Added 238 raw fixture cases (73 positive, 165 negative), reusable by the future
  production provider. Host-invalid direct guard cases are explicitly marked.
  The corpus covers aliases, unknown/future names, malformed JSON, types,
  duplicates, Unicode, bounds, unsupported known combinations and explicit
  auto/medium/none versus omission/null.

## Actual verification before completion

- Supplied G16.1 ZIP: CRC, SHA-256 and all 4,654 manifest-listed inputs verified.
- Clean baseline full suite: **2,181/2,181 passed**.
- Focused maintained tests: **45/45 passed**.
- Updated full suite: **2,226/2,226 passed**, with exact case accounting and
  unchanged maintained inputs during qualification. It contains every inherited
  case plus exactly the 45 new cases, including inherited source/wrapper and
  real sdist-built installed-wheel regressions.
- Both clean full suites and final focused run had zero failures, errors, skips,
  expected failures and unexpected successes. No inherited application source,
  tests, scripts or historical evidence were changed or removed.
- Supplemental installed jsonschema 4.26.0 check: the draft-2020-12 schema is
  valid; 73 positive descriptions pass and 292 invalid mutations are rejected.
  This checker is not a runtime or maintained-suite dependency.
- Native `check --generated --strict-evidence --models --strict-models` passed.
  The tracker has no model overrides; this check does not qualify a Codex plugin.
  A real standalone `model describe --provider codex` still reports
  `unvalidated/provider_missing`, as expected before 17.02.
- `review_acceptance.py` passed before completion, reconciling process outcomes,
  log hashes, case sets, source fingerprints and the supplied input manifest.

Evidence: `verification/task-17.01/ACCEPTANCE.md`, `baseline-clean/report.json`,
`updated/report.json`, `focused-03.json`, `jsonschema.json`,
`acceptance-before-completion.json`, and `native/` command records.

The first baseline attempt used an unsafe group-writable temporary ancestry;
its failures are retained with `environment-correction.md`. Tests were rerun
under private `/tmp` paths without weakening application checks. Two initial
focused development runs exposed and then resolved a deterministic depth-bound
issue and incorrect test calls to the existing host envelope. Their original
outcomes are retained; they are not represented as passing qualification.

Qualification ran unprivileged on Linux x86_64, CPython 3.13.5 and Bash 5.2.37,
using a clean local venv and offline build tooling. No credentials or live model
API are required. Actual minimum-Python/macOS platform gates remain open.

## Scope and completion discipline

Only 17.01 is complete. This is the specification/fixture increment: 17.02 still
owns the production bundled Codex plugin, shipped capability data and worker
qualification; 17.03 and G17.1 remain open. No scheduling, host CLI contract,
plugin approval, runtime behavior or package-version change was introduced.
Package version remains 0.20.1.

Task selection and progress notes used queuetie itself. Completion uses a native
read-only preview followed by native `done --message-file`, never hand-edited
checkboxes or journal entries. Archive qualification after packaging is retained
as accompanying receipts rather than retroactively changing the shipped ZIP.
<!-- /task-completion: 17.01 cycle=92b85c56ede94d6cb485583900bb8f4f bb0c2941b26dfd3d7cbd9130c45e060bec418d13988f64ce8fcf59b39ae80dd8 -->

<a id="todo-17-02"></a>
## 17.02 — Implement bundled Codex validation and description

### Completion recorded 2026-09-26T17:50:55+00:00

Canonical task: [17.02](TASKS.md#todo-17-02). Recorded without Git history.

<!-- task-completion: 17.02 cycle=24cabb8ddf0f4610bd442ecd4e03fb6d 8e53bb5e2e32d152e4ffc44d31e88a938c9fe420822c11ec0f8afd2935f3164b -->
Implemented 17.02: bundled offline Codex validation and description.

- Added the production `plugin` export with provider ID `codex`, API 1,
  implementation 1.0.0, grammar 1, schema `queuetie.codex.model.v1`, syntax help,
  examples and explicit `unknown_model_policy` configuration.
- Implemented the frozen 17.01 bare/strict-JSON grammar once per request,
  preserving raw text and separating explicit requests, omissions, descriptive
  defaults and unknown/partial capabilities. Expected specification and
  configuration errors retain distinct SDK types and structured diagnostics.
- Declared revisioned capability/schema/source records in the captured artifact,
  source distribution and wheel. The implementation pins the bounded table's
  revision/digest and reads loader-captured bytes, with no live-path fallback.
  Corrupt/missing/changed data stays a plugin/artifact failure.
- Added 45 tests; all 238 original corpus fixtures run against the production
  export, and all 223 worker-eligible fixtures run twice through public
  conformance. Controlled real-worker import/parse tests exercise environment,
  network, file and process denial controls. No vendor client/SDK, credentials,
  shell command, account lookup or model execution is involved.
- Fresh baseline: 2,226 tests passed. Updated source: 2,271 tests passed with
  zero failures/errors/skips/expected failures/unexpected successes and exact
  inherited-case preservation. Nine recorded public commands include 446
  distinct conformance workers. Installed-wheel data and worker smoke checks
  passed as part of the full distribution regression. Inherited synthetic
  inventory/completion fixtures now account for the first real bundled provider;
  no original case or safety assertion was removed or disabled.

Evidence: [qualification](verification/task-17.02/README.md),
[acceptance crosswalk](verification/task-17.02/ACCEPTANCE.md),
[complete source suite](verification/task-17.02/execution/updated/report.json),
[public command receipts](verification/task-17.02/execution/source-commands-02/result.json),
and [development disclosures](verification/task-17.02/development-notes.md).

Qualification covers Linux x86_64 / Python 3.13.5 / Bash 5.2.37 only. No live
service or account verification, source-review refresh, scheduling change or
queuetie version bump is claimed. Package version remains 0.20.1. Task 17.03,
G17.1, 07.01, G07.1 and unrelated work remain open.
<!-- /task-completion: 17.02 cycle=24cabb8ddf0f4610bd442ecd4e03fb6d 8e53bb5e2e32d152e4ffc44d31e88a938c9fe420822c11ec0f8afd2935f3164b -->

<a id="todo-17-03"></a>
## 17.03 — Qualify Codex plugin errors examples and installed use

### Completion recorded 2026-09-26T18:41:44+00:00

Canonical task: [17.03](TASKS.md#todo-17-03). Recorded without Git history.

<!-- task-completion: 17.03 cycle=a62bf176d1a144ac8669dac51ec2a5b5 e11e2e15fb34ec85ea01ed4a8f0ffc42627b07d9d393c5d0f15bdc203325a4ab -->
Implemented 17.03: qualify Codex plugin errors, examples and installed use.

- Added one documented 81-command lifecycle covering valid and invalid examples,
  strict/non-strict standalone description, required authoring, explicit skip,
  raw/resolved inspection, exact inline/file/stdin text, malformed configuration,
  warn/reject unknown-model policy and provider-free ordinary tracking.
- Qualified actual bundled and external copies with explicit bindings, separate
  fingerprint-pinned approval, eligible-candidate ambiguity, invocation selection,
  revocation and no fallback. Provenance and failed-edit preservation are checked.
- Added scripts/verify_codex_provider.py for copied source, fresh/reused wrapper
  and isolated sdist-built wheel. All three modes passed: 243 CLI commands,
  714 direct SDK fixture executions and 1,338 public-corpus worker attempts.
  All 238 fixtures run directly; the 223 transport-admissible cases run twice
  per mode in fresh workers. The 15 direct-only guards remain explicitly mapped.
- Check full semantic descriptions, schema/cross-field constraints, canonical
  expected JSON hashes, diagnostics, raw text, identity, provenance, package/data
  bytes and positive offline guards. No optional vendor SDK or credentials are
  needed. Negative evidence tests use actual command transcripts.
- Added 35 regression cases; retained every inherited case and distribution
  assertion. The unchanged baseline passed 2,271 tests; updated source passed
  2,306, with zero failures/errors/skips/expected failures/unexpected successes.
  Original source-suite and three-mode input fingerprints match. Production
  source, frozen fixtures and historical evidence remain byte-identical.

Evidence: [qualification](verification/task-17.03/README.md),
[acceptance crosswalk](verification/task-17.03/ACCEPTANCE.md),
[source suite](verification/task-17.03/execution/source-full-01/report.json),
[three launch modes](verification/task-17.03/execution/all-modes-01/result.json),
[case and file preservation](verification/task-17.03/execution/acceptance-before.json),
and [development disclosures](verification/task-17.03/development-notes.md).

This is finite offline qualification on Linux x86_64 / Python 3.13.5 / Bash 5.2.37,
not service/account verification, live model execution or a universal sandbox.
No capability refresh, scheduling change, automatic approval or package-version
change is introduced. Package 0.20.1 / plugin 1.0.0 remain unchanged. Only 17.03
is completed; G17.1, 07.01, G07.1 and unrelated task/platform state remain open.
The exact final ZIP is qualified separately after native completion and packaging.
<!-- /task-completion: 17.03 cycle=a62bf176d1a144ac8669dac51ec2a5b5 e11e2e15fb34ec85ea01ed4a8f0ffc42627b07d9d393c5d0f15bdc203325a4ab -->

<a id="todo-g17-1"></a>
## G17.1 — Accept first-party Codex provider

### Completion recorded 2026-09-26T20:25:29+00:00

Canonical task: [G17.1](TASKS.md#todo-g17-1). Recorded without Git history.

<!-- task-completion: G17.1 cycle=6f9a765ff08c4a1a9c2e5ac35c1239b8 baa00f0df12a3505ff192c36e809321002f75286a807144910d49ec608249c45 -->
Accepted G17.1 — first-party Codex provider.

Accepted every member of provider-codex: 17.01 grammar, dated primary-source
record and bounded capability fixtures; 17.02 functional bundled API-v1 plugin
with captured revisioned resources; and 17.03 documented source, wrapper and
isolated installed-wheel workflows. The implementation is shipped unconditionally
at src/queuetie/provider_plugins/codex.py, not a stub or external-only dependency.
See [the member acceptance crosswalk](docs/PROVIDER-CODEX-ACCEPTANCE.md).

Actual full-suite command: `/tmp/qt-g171-runtime/bin/python -B /mnt/data/queuetie-g17-work/queuetie-0.20.1/verification/task-17.03/run_shards.py /mnt/data/queuetie-g17-work/queuetie-0.20.1 /mnt/data/queuetie-g17-work/queuetie-0.20.1/verification/gate-G17.1/runs/full-source --jobs 4`. All 2306 discovered application
tests passed exactly once, including 125 directly mapped Codex regression
cases and the inherited installed-distribution test. Zero failures, errors, skips,
expected failures or unexpected successes. Fresh discovery, shard records and
aggregate results agree with the inherited case set. Every inherited production,
test, fixture, maintained-script and historical-evidence byte/mode is preserved.
Existing focused evidence for 17.01–17.03 is reused within its original scope,
not relabeled as a new source review or another fresh execution.

Actual integrated command: `/tmp/qt-g171-runtime/bin/python -B /mnt/data/queuetie-g17-work/queuetie-0.20.1/scripts/verify_codex_provider.py --output /mnt/data/queuetie-g17-work/queuetie-0.20.1/verification/gate-G17.1/runs/modes`. The same six-phase Codex scenario
passed from copied source, fresh/reused wrapper and an isolated wheel built from
a verified sdist: 243 public CLI commands, 51 named assertions,
714 direct SDK fixture executions and 1338 fresh public-corpus worker
attempts. Each mode executes all 238 direct cases and the 223 transport-admissible
cases twice; the 15 direct-only boundary guards remain explicitly mapped.
Real command/setup output, package origins, full descriptions/diagnostics, exact
raw requests, package-data identities and worker/audit receipts are retained.

Failure coverage includes malformed grammar, unknown or duplicate options, wrong
types, unsupported reviewed combinations, explicit unknown-model warn/reject
policy, malformed configuration, strict describe/authoring rejection with no
proposed task edit, untrusted external binding, eligible-candidate ambiguity,
approval and revocation without fallback. Ordinary tracking remains provider-free.
No optional vendor software, credentials, local Codex settings or service access
is needed. Packaged table/schema/source bytes match the frozen fixtures.

The read-only gate reviewer passed, and all 45 separate
positive/negative reviewer controls passed. They reject incomplete/duplicated
cases or commands, incorrect worker/corpus counts, absent guards, wrong origins,
failed setup, unverified sdist/wheel inputs and missing offline flags. Exact
execution evidence: [gate index](verification/gate-G17.1/README.md),
[full suite](verification/gate-G17.1/runs/full-source/report.json),
[three modes](verification/gate-G17.1/runs/modes/result.json),
[acceptance review](verification/gate-G17.1/acceptance-review.json), and
[reviewer controls](verification/gate-G17.1/review-controls.json).
Native generated/evidence/model checks passed before completion. The read-only
completion preview, actual done command and post-completion checks are retained
under verification/gate-G17.1/native/; preservation checks prove only G17.1 closes.

Only G17.1 is newly completed, closing provider-codex. Unrelated task definitions,
completion history, notes, selections, lifecycle records and deferrals are
preserved apart from this gate's recorded progress note and completion. Other
providers, 07.01, G07.1 and G22.1 remain open. Package version stays 0.20.1 and
Codex plugin version stays 1.0.0. No runtime, grammar, capability, scheduling,
automatic-approval or persistent-cache change is introduced.

Qualification used UID 1000, Linux x86_64,
CPython 3.13.5, Bash 5.2.37(1)-release,
setuptools 82.0.1 and wheel
0.46.3. Other runtimes/platforms were not executed.
This is finite frozen offline syntax/capability qualification, not model execution,
current service availability, account verification, a capability refresh or an OS
sandbox guarantee. Exact-ZIP verification runs after packaging and is reported
beside the immutable delivered archive; it is not claimed by this source record.
<!-- /task-completion: G17.1 cycle=6f9a765ff08c4a1a9c2e5ac35c1239b8 baa00f0df12a3505ff192c36e809321002f75286a807144910d49ec608249c45 -->

<a id="todo-24-01"></a>
## 24.01 — Specify planning dispositions and reversible transition contracts

### Completion recorded 2026-09-26T21:37:21+00:00

Canonical task: [24.01](TASKS.md#todo-24-01). Recorded without Git history.

<!-- task-completion: 24.01 cycle=95b323c0d1f2409094ee0c92220b275e 659775b2e2a05e932cab7da8c9621d489244fc6eddb9f4d1ad9413d0f26f7dab -->
Implemented 24.01 — Specify planning dispositions and reversible transition contracts.

This is the specified contract-and-fixtures increment, not the later runtime
planning-disposition implementation. The existing advisory plan command, state
schema, scheduler, providers and public authoring behavior remain unchanged.

Published [the transition contract](docs/PLANNING-DISPOSITIONS.md),
[storage/history authority](docs/PLANNING-DISPOSITION-STORAGE.md), and
[future CLI and reporting contract](docs/PLANNING-DISPOSITION-CLI.md).
Missing metadata means planned. Unplanned is retained review without commitment;
rejected is a reversible retained decision, never successful completion/deletion.
The matrix covers all six transitions, direct creation, no-ops, normalized reasons,
explicit reason amendments and scoped retries. Future authoring uses disposition,
not an overloaded plan command.

Defined exact reconciliation of selection, all stored holds, sequence membership,
changed group/sequence gate scope, full live joint units, incoming planned
prerequisites and completed cycles. Reopen impact spans old and proposed graphs;
withdrawal cannot erase an already recorded acceptance claim. Gate objects remain
planned; no implicit promotion, removal, optional exclusion or false DONE occurs.
Reentry never silently restores old selection, positions, holds or success.

Delivered 191 independently expected JSON cases: 123 transition fixtures
(50 accepted, 73 refused), 28 raw storage, 28 future syntax and 12 report cases.
Twenty-seven independent invariants bring the new maintained tests to 218.
Default off-plan-only review/decision presentation and both ID-only commands are
explicit: no_task denotes no implementation candidate, never delivered features.
The reference evaluator is test-only; later production adapters need real file,
publication, concurrency, recovery and installed-use qualification.

Fresh unchanged baseline: 2306 passing tests. Updated
source: all 2524 discovered tests passed, with exact case accounting and zero
failures, errors, skips, expected failures or unexpected successes. Every inherited
test case and assertion is preserved. Actual complete-suite invocation:
`/tmp/qt2401-runtime/bin/python -B /mnt/data/q2401/queuetie-0.20.1/verification/task-17.03/run_shards.py /mnt/data/q2401/queuetie-0.20.1 /mnt/data/q2401/queuetie-0.20.1/verification/task-24.01/source --jobs 4`. It uses the inherited whole-module runner and executes all maintained
tests, including existing wrapper and isolated installed-distribution coverage.
The 218-case focused suite also passed. A freshly built offline sdist retained
all 11 new contract inputs byte-for-byte and passed those 218 tests after
extraction. All 19 evidence-accounting controls passed.

Execution receipts: [task evidence](verification/task-24.01/README.md),
[baseline](verification/task-24.01/baseline/report.json),
[updated source](verification/task-24.01/source/report.json),
[focused tests](verification/task-24.01/focused-04.json), and
[sdist](verification/task-24.01/sdist/result.json).
Development failures are retained separately and are not counted as qualification.
Native selection, progress note, read-only completion preview and completion use
queuetie itself. Preservation review proves no inherited production, test, fixture,
script or historical evidence changed, and no unrelated task/deferral closes.

Only 24.01 is newly completed; 24.02 and every later planning task/gate remain open.
The package version stays 0.20.1. Qualification used unprivileged Linux x86_64,
Python 3.13.5 and Bash 5.2.37. Other platform gates remain open. No vendor API or
provider-capability refresh was performed. Final-ZIP qualification is recorded
beside the immutable archive after packaging; this source record does not claim
that later execution in advance.
<!-- /task-completion: 24.01 cycle=95b323c0d1f2409094ee0c92220b275e 659775b2e2a05e932cab7da8c9621d489244fc6eddb9f4d1ad9413d0f26f7dab -->

<a id="todo-24-02"></a>
## 24.02 — Store native planning dispositions without losing item identity or evidence

### Completion recorded 2026-09-26T22:34:35+00:00

Canonical task: [24.02](TASKS.md#todo-24-02). Recorded without Git history.

<!-- task-completion: 24.02 cycle=54d1abe9118541ae9d3f641b996187f0 f335eb86f79b3409620d5884ce73ef3f7e0c243f42d27973bdce52c168b75dae -->
Implemented 24.02 — Store native planning dispositions without losing item identity or evidence.

TASKS metadata now accepts the optional exact planned/unplanned/rejected
`disposition` field. Missing means planned; canonical authored metadata omits
that default. Unknown/wrong-type/duplicate/competing representations fail.
Read-only operations, no-ops and description-only changes do not rewrite an
explicit default. Unicode, CRLF, file modes, IDs/aliases, descriptions, parent
edges, raw model requests, notes and completion-cycle evidence are preserved.

Snapshots, archives and removal-history records retain their actual captured
values. Old captured definitions lacking the field mean planned at that capture;
no value is invented for historical events that captured no definition. Current
metadata remains the single authority, with no second state-file map or task list.
Comparison and proposal differences treat disposition as metadata, not completion
or prose. Missing/explicit planned are semantically equal. Model-publication
freshness includes the addressed disposition; stale publication conflicts while
independent edits can still rebase. Existing raw-byte editor guards are preserved.

The 44 new maintained tests cover validation/canonicalization,
provider-free reads, semantic comparisons, snapshots/detached results, old and
repeated archives, notes/completion retention, stale revisions and before/after
remove/restore failure recovery. One shared CLI scenario runs against source,
a fresh/reused Bash wrapper and an isolated wheel built from a verified source
distribution. No inherited tests/assertions are removed.

Fresh unchanged baseline: 2524 tests passed. Updated source:
2568 tests passed. Focused suite: 44 tests passed. Each
final suite has zero failures, errors, skips, expected failures or unexpected
successes, with exact inherited-plus-added case accounting. Qualification ran
unprivileged on Linux x86_64, Python 3.13.5 and Bash 5.2.37 in an isolated runtime.
The initial ambient runtime did not load an offline audit hook; its aborted suite
and failed probe are retained separately, never counted as passing qualification.
No audit assertion was weakened. Development test-scenario failures were fixed
before these final runs and are retained separately.

Evidence: [baseline](verification/task-24.02/baseline-isolated/report.json),
[source](verification/task-24.02/source/report.json),
[focused](verification/task-24.02/focused-final.json),
[implementation scope](docs/PLANNING-DISPOSITION-NATIVE.md), and
[qualification record](verification/task-24.02/README.md).

This completes storage only. State schema 8, decision-event publication and
reconciliation remain 24.03; scheduling exclusions remain 24.04 and full reporting
24.05. No public disposition-authoring option, decision event or scheduling change
is introduced. Do not use off-plan metadata as a production scheduling control
in this intermediate snapshot. Only 24.02 is completed; later tasks/gates and
unexecuted platform gates stay open. Package version remains 0.20.1.

Final-ZIP execution is recorded separately after packaging. This source completion
record does not claim that subsequent execution in advance.
<!-- /task-completion: 24.02 cycle=54d1abe9118541ae9d3f641b996187f0 f335eb86f79b3409620d5884ce73ef3f7e0c243f42d27973bdce52c168b75dae -->

<a id="todo-24-03"></a>
## 24.03 — Implement auditable reversible planning transitions and explicit reconciliation

### Completion recorded 2026-09-27T06:48:59+00:00

Canonical task: [24.03](TASKS.md#todo-24-03). Recorded without Git history.

<!-- task-completion: 24.03 cycle=3b879afe6a1d46c393f3dbcbc507e3d4 4e9d288616d89321ec6dcf29f71b3c6fd32386c4a05d4dd5e62174a57de21c50 -->
Implemented the shared auditable planning transition foundation for task 24.03.

The pure proposal API and durable publication API support all six directions
between planned, unplanned and rejected; exact same-state retries; explicit reason
amendments; canonical targets and whole-unit batches; and fresh group-only or
sequence placement. Previewed named actions reconcile selection, current holds,
sequence membership, gate scope and affected completed claims. Old and proposed
graphs determine complete reopen impact, including pending intermediates.

Schema 8 adds retained planning decisions and typed pending publication intents.
Decisions preserve prior rationale, actual provenance and completion-cycle
context, and explicitly declare that they are not successful completion evidence.
Ordinary reopen correction records retain successful journal entries. Semantic
revisions allow independent edits while refusing stale affected inputs. Exact
request keys bind later retries to the decision and its eligibility/history
postconditions. Recovery revalidates the complete semantic proposal at every
publication boundary. Existing provider behavior is not invoked by transitions.

## Verification

- The exhaustive source attempt executed all 2,727 discovered cases: 2,726 passed,
  with one documentation assertion failure and zero errors, skips, expected
  failures or unexpected successes. The original failed report is retained in
  `verification/task-24.03/source/report.json`; it is not relabelled as passing.
- The only subsequent qualified-input change added the word “runtime” to the
  storage guide. All 220 tests in the two affected documentation/contract modules
  then passed. The exact diff and both original and corrected input manifests are
  retained. Every executable source and test input remained unchanged.
- The separately labelled final coverage report accounts for 2,727 unique cases
  with actual passing outcomes: all 2,568 inherited identities and 159 new cases.
  No second full-suite execution is claimed. The checked source gate passed before
  this native completion operation.
- The focused final disposition run passed 203/203 cases. New coverage includes
  every transition direction, explicit reconciliation and completed cycles,
  semantic revisions, deterministic concurrent writers, all publication stages
  before/after replacement, repeated interruption, directory-fsync errors,
  malicious rehashed receipts, exact retries and preserved completion history.
- The complete source run passed installed-wheel, copied-source and fresh/reused
  wrapper workflows. The transition acceptance scenario checks all six directions,
  explicit actions, reason preservation, retry identity, retained completion
  evidence, absence of provider execution, and actual package/interpreter origin.
- The immutable 24.02 baseline executed all 2,568 cases: 2,566 passed and two
  socket-fixture setups hit this container's AF_UNIX restriction. Their original
  errors remain recorded. A narrow fixture accommodation creates a real socket
  inode when socket creation returns EPERM, preserving all admission assertions;
  both affected cases passed against unchanged baseline production code.
- Actual local execution used Linux, CPython 3.12.14 and Bash 5.2.21, with real
  permission-denial checks and recorded offline controls. This does not claim
  additional operating-system or interpreter matrix coverage.

## Evidence and scope

The checked evidence is `verification/task-24.03/QUALIFICATION.json`,
`source-final/report.json`, `documentation-recheck.json`, `documentation-fix.json`,
`focused-final.json`, the original full-run and baseline records, and their process
receipts. Native completion and post-completion strict-check receipts are retained
beside this message. Historical fixtures, tests, scripts and verification records
remain preserved; no inherited file or assertion is removed.

This ordinary completion closes only implementation task 24.03. General planning
recommendation exclusions (24.04), comprehensive inventories (24.05), later public
CLI workflows and remaining acceptance/platform gates retain their own scope.
Package version remains 0.20.1. The existing self-tracker schema is unchanged.
<!-- /task-completion: 24.03 cycle=3b879afe6a1d46c393f3dbcbc507e3d4 4e9d288616d89321ec6dcf29f71b3c6fd32386c4a05d4dd5e62174a57de21c50 -->

<a id="todo-24-04"></a>
## 24.04 — Exclude non-planned work from implementation and effective gate membership

### Completion recorded 2026-09-27T07:31:48+00:00

Canonical task: [24.04](TASKS.md#todo-24-04). Recorded without Git history.

<!-- task-completion: 24.04 cycle=985eeee442624d9fb0d1018467cb3f31 a47b640de3a47d96b7d8350894d7251a684c349c4b518681a850bb7feb4c5667 -->
Implemented planned-only scheduling and effective delivery scope for task 24.04.

Planning commitment is independent from optional authorization. Unplanned and
rejected identities cannot enter pending/ready units, forecasts, strict next,
selection, deferral, completion, or implementation command suggestions. Optional
inclusion, priority, expired waits, and captured legacy selections do not grant
implementation eligibility. Direct operations enforce the same commitment guard
before editor execution or publication, including exact completion retries.

All supported schemas use one disposition-aware dependency graph. Retained raw
off-plan references remain structurally validated and dormant; planned explicit
prerequisites cannot be satisfied by off-plan identities. Joint units, gates and
active sequence membership retain their structural requirements. Group delivery
gates count planned ordinary work only. No reduced or empty scope writes DONE or
closes a gate automatically; explicit reconciliation remains required.

Forecasts, next selection, generated queues and configured delivery views exclude
off-plan implementation work while preserving separate review and rejection
identities, rationale, raw model requests and captured lifecycle evidence. Empty
authorized delivery scope reports no-planned-work without claiming every retained
item was implemented. ID-only next output remains exactly no_task followed by a
newline. Existing all-planned report shapes and behavior remain compatible.

Completion editor revisions bind the addressed identity's latest applicable
planning decision. A planned-to-off-plan-to-planned round trip invalidates an old
draft even when its source text returns to identical bytes; unrelated decisions
and progress notes remain compatible. Legacy schemas remain readable without
invented decision history, implicit state cleanup, or an automatic schema upgrade.

## Verification

- The complete frozen-source run passed all 2,795 discovered cases across 153
  modules in 470.23 seconds. It recorded zero failures, errors, skips, expected
  failures, or unexpected successes. All module and outer processes exited
  successfully, and every discovered case executed exactly once.
- The complete inventory preserves all 2,727 inherited identities and adds 68
  cases. Source, tests and documentation remained unchanged throughout execution.
  QUALIFICATION.json passed at 2026-09-27T07:30:20.292192+00:00, before this native
  completion operation, and binds the actual reports, logs and qualified inputs.
- New coverage includes all twelve frozen report worlds, planned-only differential
  catalogues, optional policies, priorities, waits, current selections, diamonds,
  parent relationships, joint units, explicit prerequisites, group and sequence
  gates, empty delivery scope, command suggestions and stale editor drafts.
- A focused all-planned parity case also passed against the actual immutable
  24.03 source package. Its receipt records the baseline ZIP checksum, API origin
  and interpreter; that same case passed in the complete 24.04 run.
- The complete suite passed source, fresh/reused wrapper, and installed-package
  workflows. The new scheduling scenario passed against an isolated wheel built
  from the source distribution, with actual API and interpreter origins checked.
- Actual execution used Linux, CPython 3.12.14 and Bash 5.2.21. Real permission-denial
  and offline controls passed. No additional operating-system/interpreter matrix
  or live provider execution is claimed.
- Focused development corrections are documented separately. The exhaustive
  frozen-source run is a clean passing attempt; no failed focused invocation has
  been relabelled as passing.

## Evidence and scope

The authoritative source gate is verification/task-24.04/QUALIFICATION.json.
Its source/report.json, per-module reports, process receipts, input manifests,
baseline reuse and parity records, runtime controls and development note remain
packaged with this completion message. Native preview, completion and subsequent
strict-check receipts are retained separately. Final archive qualification runs
after native completion and does not claim a duplicate full-suite execution.

All earlier task completions and historical evidence are preserved. The inherited
storage-only scheduling placeholder changes through one exact reviewed assertion
to require the new ready-to-unplanned result; all other inherited assertions and
identities remain. The installed-distribution test gains additive coverage.

This completion closes only task 24.04. Comprehensive inspection task 24.05,
remaining planning-foundation work and gate G24.1, later public authoring, and
unexecuted platform gates remain independently tracked. Package version stays
0.20.1, and the self-tracker schema remains unchanged.
<!-- /task-completion: 24.04 cycle=985eeee442624d9fb0d1018467cb3f31 a47b640de3a47d96b7d8350894d7251a684c349c4b518681a850bb7feb4c5667 -->

<a id="todo-24-05"></a>
## 24.05 — Expose planning and decision state consistently in inspections and history

### Completion recorded 2026-09-27T08:58:41+00:00

Canonical task: [24.05](TASKS.md#todo-24-05). Recorded without Git history.

<!-- task-completion: 24.05 cycle=e847f18c18b24833b824f5e99e5a0c77 562efb175a5df771e470014951fce18cf2f695708508c09b7885b10345d2e1aa -->
Implemented consistent planning and decision inspections for task 24.05.

Task, context, dependency, impact, tree, sequence, overview, comparison and
historical reports now expose planning disposition independently of completion,
blocking, deferral and retirement. Stable count maps explicitly retain planned,
unplanned and rejected keys, including zeros. Current delivery membership is
reported separately from numeric group, organizational parent and retained raw
metadata. Off-plan or removed identities do not acquire delivery obligations.

Inventory accepts repeatable disposition and direct-parent filters, composed
with existing lifecycle, label, provider, search and priority filters. Repeated
values within a category mean OR; independent categories mean AND. Canonical
parent aliases, archived parents, deterministic ordering, complete counts before
pagination, empty pages and detached nested results are covered. Filtering raw
provider identifiers does not load providers or persist validation state.

Normal overview and generated pending views display all three live disposition
counts. Unplanned review and rejected decisions remain separately discoverable;
rejection does not become outstanding implementation or unplanned review. Human
reasons and titles safely render Unicode, control characters and markup. Current
implementation forecasts and ID-only streams retain the planned-only rules.

Inspection decisions project the actual latest applicable retained event for the
addressed identity. Mixed no-op participants do not inherit a batch reason;
explicit amendments retain earlier rationale in history. Full planning history
remains separate from completion evidence. Removed history uses its archived
definition and decision at the captured lifecycle position. Later transitions
cannot rewrite that capture. Uncaptured historical values remain unknown instead
of borrowing current disposition; legacy captured definitions retain their
documented planned default. Comparison reports actual catalogue differences
without importing or inventing another project's decision history.

## Verification

- The final independent full-source run passed all 2,833 discovered tests across
  158 modules in 469.380 seconds. It recorded zero failures, errors, skips,
  expected failures or unexpected successes. Every discovered case executed
  exactly once, and all module and outer processes exited successfully.
- The inventory retains all 2,795 inherited test identities and adds 38 tests in
  five inspection modules. Source, tests and documentation remained unchanged
  throughout the final run. QUALIFICATION.json passed at
  2026-09-27T08:56:39.954866+00:00, before this native completion, and binds actual
  reports, process logs, baseline reuse and qualified input manifests.
- The original complete attempt is retained as failed: six fault-injection
  subtests of one inherited recovery method expected restoring a completed item
  to leave the live planned count at zero. The corrected expectation independently
  replaces exactly one literal count line with one planned item, preserves full
  TODO byte equality and all completion/DONE checks, and adds both interruption
  sides of the fourth publication stage. Its eight-method module and the entire
  suite passed in the final independent run. No original outcome was relabelled
  or combined into the final passing result.
- The exact correction between full attempts changes only that test file;
  implementation, documentation and every other test retain identical bytes and
  modes. The original 479 receipt/log files remain hash-indexed and unchanged.
- New coverage includes mixed inventories, no planned tasks, all rejected tasks,
  composed labels/providers/parents, full counts and pagination, removed and
  historical records, captured snapshots, amendments, safe reason rendering,
  raw metadata, detached read-only results and unchanged ID-only output.
- The complete suite passed source, fresh/reused wrapper and installed-package
  workflows. The inspection scenario also passed under an isolated wheel built
  from the source distribution, checking actual API and interpreter origins.
  Existing ordinary, transition, scheduling, publication/recovery and provider
  coverage remains part of the complete run.
- Actual execution used Linux x86-64, CPython 3.12.14 and Bash 5.2.21. Real kernel
  permission denials and offline controls passed. No additional operating-system
  or interpreter matrix, live provider execution or external service access is
  claimed.

## Evidence and scope

The authoritative source gate is verification/task-24.05/QUALIFICATION.json.
Its source-final reports, all module/process logs, input manifests, baseline
reuse, original failed attempt, exact correction proof, runtime controls and
actual development records are retained with this completion message. Native
preview, completion and subsequent strict checks receive separate receipts.
Exact ZIP verification follows native completion and checks fresh extraction,
source identity, wrapper reuse, strict tracker checks and ordinary, transition,
scheduling and inspection workflows; it does not claim another full suite.

Reviewed inherited schema expectations receive exact additive adaptations; the
original inventory oracle remains unchanged. The installed-distribution test
retains every inherited line and adds the inspection scenario. All other
inherited tests, frozen fixtures, scripts and earlier evidence retain their
bytes and modes. Existing completion histories and the DONE prefix are preserved.

This completion closes only task 24.05. Foundation qualification 24.06, gate
G24.1, later public authoring and unexecuted platform gates remain independently
tracked. Package version remains 0.20.1 and the self-tracker schema is unchanged.
<!-- /task-completion: 24.05 cycle=e847f18c18b24833b824f5e99e5a0c77 562efb175a5df771e470014951fce18cf2f695708508c09b7885b10345d2e1aa -->

<a id="todo-24-06"></a>
## 24.06 — Qualify planning-state foundations and preserve existing workflow behavior

### Completion recorded 2026-09-27T09:45:21+00:00

Canonical task: [24.06](TASKS.md#todo-24-06). Recorded without Git history.

<!-- task-completion: 24.06 cycle=46007bfa2a4e4c8fbcef072c343eecae d94dfc6de564fc018798accc2550210a9d36c371ada4e3f7699363fc0e540f84 -->
Implemented and qualified task 24.06: the shared planning-state foundations for tasks 24.01–24.05.

The maintained contract/fixture map now covers 15 requirement groups, including one explicitly specification-only group for future public authoring. Its 68 distinct contract/oracle identities and 88 distinct runtime test identities resolve to real maintained fixtures, document headings, and test methods. The reusable checker distinguishes static map validity from complete passing execution evidence. Its execution check verifies discovery, aggregate and individual case accounting, subprocess receipts, log hashes, and the frozen input manifest. The final source gate used strict source equality without a tracker-progress allowance.

One integrated, ten-identity mixed-disposition fixture exercises five stable phases through source Python, fresh and reused wrappers, and an isolated wheel built from the source distribution. It covers native captured state, planned/unplanned/rejected inventories, completed cycles, organizational parentage, graph eligibility, explicit dependency reconciliation, closed-scope withdrawal and renewed commitment, detached preview, addressed revision freshness, retained historical snapshots, and truthful final projections. Its final state has four planned, four unplanned, and two rejected identities, no currently completed checkboxes, and three retained successful completion-cycle records. Positive provider guards apply to the parent APIs and every CLI child.

Three real process-barrier tests qualify readers and writers across pending state, catalogue replacement, state finalization, and generated-view publication. A separate nonblocking lock probe demonstrates that the writer owns the operating-system lock. Explicit process acknowledgements establish when readers attempt and acquire it. Interrupted publication checks preserve pending diagnostics, require explicit recovery or view synchronization where appropriate, and verify that retries do not duplicate decisions or rewrite old completion evidence. Existing detailed corruption, stale-input, retry, provider-free, all-planned, graph, history, and inspection tests remain part of the checked map and full regression.

The independent complete source run passed all 2,847 discovered test methods across 161 modules: all 2,833 inherited methods plus 14 new methods. There were zero failures, errors, skips, expected failures, or unexpected successes. The actual originating subprocess exited 0, starting at 2026-09-27T09:21:47.753080+00:00 and finishing at 2026-09-27T09:38:51.940190+00:00, with an outer duration of 1,024.187121 seconds. Source inputs remained unchanged during qualification. The source report SHA-256 is 27aea94f0d22c46438f94e27651ef9bf9a4e968c30aec9c99cdf6447f0878a2e. The checked qualification gate passed at 2026-09-27T09:39:27.084944+00:00.

Actual evidence is retained in verification/task-24.06/source/, source-process.json and its log, QUALIFICATION.json, and foundations-contract.json. Focused development attempts, including three initial integration-test assumption failures and their corrections, remain under development/ with an explanation. There was no failed task-24.06 full-suite attempt. The checksum-verified task-24.05 baseline and all its prior evidence were reused and preserved; the baseline suite was not rerun.

Qualification used Linux x86-64, CPython 3.12.14, Bash 5.2.21, and Git 2.43.0, with actual permission-denial and offline positive controls. Source, wrapper, and installed-wheel paths passed. No live provider, model, or service execution was needed. Other Python versions, macOS/Bash 3.2, other operating systems, and network-filesystem behavior remain outside this run's platform evidence.

Runtime production code is unchanged. The inherited distribution test retains every original line and adds the installed foundation scenario and origin assertions. The package remains version 0.20.1, and native tracker schema and unrelated history remain unchanged. This completion closes only 24.06. G24.1 remains the separate acceptance task; later public sequence-move, unplan, plan, reject, and reconsider workflows are not claimed complete.

This message records the completed source qualification. Native completion, strict post-completion checking, preservation review, archive creation, and fresh-extraction verification occur afterward, with their actual receipts retained separately. The exact-archive proof is produced beside the immutable final ZIP and does not claim a second full-suite execution.
<!-- /task-completion: 24.06 cycle=46007bfa2a4e4c8fbcef072c343eecae d94dfc6de564fc018798accc2550210a9d36c371ada4e3f7699363fc0e540f84 -->

<a id="todo-g24-1"></a>
## G24.1 — Accept planning state and decision-history foundations

### Completion recorded 2026-09-27T18:13:30+00:00

Canonical task: [G24.1](TASKS.md#todo-g24-1). Recorded without Git history.

<!-- task-completion: G24.1 cycle=2eedef6585ea46a2a2d6d184ad6131e8 d22ec828fa14d34ebf824a7f2bc452e9f9690d9b42934b57341f381edfe448ed -->
Accepted G24.1: planning state and decision-history foundations, covering all six completed members 24.01–24.06.

The acceptance guide records each member's contract, regression ownership, relevant fixtures, supported installation modes and failure paths. The maintained checked map has 15 requirement groups, 68 distinct contract identities and 88 distinct runtime identities. It distinguishes implemented foundations from the specification-only witnesses for later public authoring. Native metadata, reversible decisions, effective delivery scope, inspections, retained history and integrated qualification satisfy their recorded foundation boundaries.

The existing integrated ten-identity fixture exercises five phases through source Python, fresh/reused wrappers and an isolated wheel built from the source distribution. It combines closed-scope withdrawal, explicit acceptance of revised scope, renewed commitment, dependency reconciliation, detached previews, addressed revisions, captured snapshots and truthful review/rejection inventories. Its final four planned, four unplanned and two rejected identities have zero current completed checkboxes and three retained successful completion cycles. Three real writer/reader barrier tests, detailed corruption and publication-recovery tests, and all-planned compatibility regressions retain their existing ownership. Planning decisions remain separate from successful completion, execution, deferral and retirement.

The original complete G24.1 execution reported all 2,847 methods across 161 modules passing, with zero failures, errors, skips, expected failures or unexpected successes. It ran from 2026-09-27T17:45:56.754229+00:00 to 2026-09-27T17:57:43.647445+00:00 and recorded exit 0 after 706.893223415 seconds. Final evidence validation found that four module text logs and the outer progress log retained earlier partial output inconsistent with their recorded hashes. The precise cause of the later byte loss is unproven. The original outer receipt is retained as recorded exit-0 context; its damaged log is explicitly not verified evidence.

All 488 surviving original attempt files and the failed qualification diagnostics remain preserved, without rewriting recorded hashes or manufacturing missing output. The affected four modules were actually rerun, with complete output captured before atomic log publication. All 73 methods passed, with zero nonpassing outcomes; that outer process ran from 2026-09-27T18:03:00.949996+00:00 to 2026-09-27T18:03:06.732916+00:00, exiting 0 after 5.782923176 seconds. Its process and logs verify correctly.

The final qualification explicitly selects 157 verified original modules containing 2,774 methods and four verified recovery modules containing 73 methods. Every selected report, process receipt and log is bound to its actual source segment and the identical frozen input manifest. This supplies all 2,847 unique maintained methods, with 2,920 actual method executions including recovery; it is not a second clean full-suite run. No original test identity was added, removed or changed. The final source-report SHA-256 is c006aa44c160cb7dfd1c803010df5ce5b8a176f28a3280ec4b4afc7d08d8e721.

The strict source and contract-map qualification passed at 2026-09-27T18:11:16.765261+00:00. QUALIFICATION.json, foundations-contract.json, source/, source-attempt-01/, source-recovery-process.json, the recovery records and the integrity diagnostics retain the actual proof. Source qualification used exact input equality without a tracker-progress allowance. The current source/wrapper/installed foundation workflows, strict generated checks, publication barriers and every selected regression passed. Earlier focused evidence and the verified 24.06 baseline remain unchanged.

The actual environment was Linux x86-64, CPython 3.12.14, Bash 5.2.21 and Git 2.43.0. A standard isolated venv used locally available build prerequisites without downloads; actual permission-denial and offline positive controls passed. Other Python/platform combinations, macOS/Bash 3.2, network-filesystem behavior and live model/provider services remain outside this execution evidence. Production runtime, inherited tests, fixtures, maintained scripts and earlier verification records are unchanged. Package version remains 0.20.1.

This completion accepts only G24.1 and the planning-dispositions foundation sequence. Native publication closes its seven completed members and makes 25.01 ready. Public sequence moves, unplanned intake, planning, rejection/reconsideration, their later gates and unrelated platform/release gates remain incomplete. Existing identities, prior decisions, successful completion history and platform holds remain preserved.

This message records passing source acceptance before native gate completion. Strict post-completion validation, final preservation review, ZIP creation and fresh-extraction verification follow, with actual receipts. The final archive proof is produced beside the immutable ZIP and does not claim another complete suite execution.
<!-- /task-completion: G24.1 cycle=2eedef6585ea46a2a2d6d184ad6131e8 d22ec828fa14d34ebf824a7f2bc452e9f9690d9b42934b57341f381edfe448ed -->

<a id="todo-25-01"></a>
## 25.01 — Specify atomic sequence transfers and their associated actions

### Completion recorded 2026-09-27T19:07:13+00:00

Canonical task: [25.01](TASKS.md#todo-25-01). Recorded without Git history.

<!-- task-completion: 25.01 cycle=50aade58f0fc410e8b145c3426edb249 e7e99890c4decdd6a646fb9d6e52aeae9dc07d7d410626502860f4a4aebea0b1 -->
Completed 25.01: specify atomic sequence transfers and their associated actions.

The normative SEQUENCE-TRANSFERS contract defines ordered canonical targets, explicit captured source membership and positions, one explicit existing destination or detachment, and deterministic block insertion after all addressed removals. It distinguishes omitted, empty and null inputs; preserves stable task identities, numeric groups, organizational parents and raw relationships; and defines exact no-op, revision, request-key replay and stable error behavior. Preview and application consume one complete proposal.

The contract separates numeric-group gate obligations from ordered closing-sequence context. Gate objects cannot be transferred, and an existing final closing gate cannot be displaced. Changed scope or acceptance order requires exact gate acknowledgement; changed completed acceptance requires explicit reopening. Completed-prefix and downstream correction analysis uses the old and proposed effective graphs. Exact associated actions cover required reopening, invalid selection clearing and cancellation of current withdrawal-related holds, including expired records. Joint-unit restrictions remain in force. Withdrawal, rejection and fresh commitment require explicitly named planning companions and fresh placement; transfer never silently plans work or records successful delivery.

Five new test-only inputs provide 27 abstract worlds, 111 independently authored expected cases and 18 invariant methods. The cases comprise 37 applicable proposals, eight incomplete-consent previews and 66 typed refusals. The pure oracle and harness test exact actions and errors, detached inputs/results, one shared proposal path, identity/raw metadata/history preservation, unique membership, unchanged retained order, no fabricated completion and exact addressed-history retry binding. Independent review found no remaining blocker before the source freeze; REVIEW.md records its scope and resolved draft discrepancies.

The first focused execution passed all 129 new methods with zero nonpassing outcomes. The complete frozen current execution then passed all 2,976 discovered methods across 162 modules: all 2,847 inherited methods plus 129 new contract methods, with zero failures, errors, skips, expected failures or unexpected successes. Its actual process ran from 2026-09-27T18:52:55.387151+00:00 to 2026-09-27T19:05:28.179031+00:00, exited zero, and took 752.791906085 seconds. Every new module log and the outer log were finalized before publication and passed strict hash validation; this current run needs no damaged-log allowance or reconstructed result.

The strict source qualification passed at 2026-09-27T19:05:36.376746+00:00. It binds the exact complete inventory, every actual outcome, process exits and finalized log hashes, the unchanged frozen source manifest, the actual focused report, the maintained foundations map and the checksum-verified G24.1 baseline. The source report SHA-256 is 0ba2e8fe6fc18fdc707d99c79ccee684d04c150d622a6c52fbe8b706c9ecbad9; the qualified-input manifest SHA-256 is bc292faca11be13a487251f2e20097057b8043d26f815112ccb2bd871e3f557c. Source qualification uses exact inputs without a tracker-progress allowance. Existing source, fresh/reused-wrapper and isolated-wheel workflows, publication/recovery regressions and the foundations map passed in the complete current suite.

The recorded environment is Linux x86-64, CPython 3.12.14, Bash 5.2.21 and Git 2.43.0, using an isolated offline runtime with actual permission-denial and network-hook controls. All 8,547 protected inherited runtime, test, fixture, maintained-script and prior verification files retain their bytes and modes. The prior G24.1 reconstruction and its original evidence remain unchanged. Package version remains 0.20.1. No unexecuted platform or live provider service is represented as qualified.

This completes the 25.01 specification and executable examples only. Production transfer publication, graph/lifecycle integration, public commands and end-to-end transfer qualification remain 25.02–25.06 and G25.1. Native completion advances sequence-moves to one of seven completed members and makes 25.02 ready; G24.1 remains accepted and planning-dispositions stays closed at seven of seven. Earlier identities, decisions, completion history, unrelated holds and later task states remain preserved.

This message records passing source acceptance before native task completion. Strict post-completion checks, final preservation review, ZIP construction and fresh-extraction verification follow with their actual receipts. The external archive proof identifies the immutable final ZIP and does not claim another complete suite execution.
<!-- /task-completion: 25.01 cycle=50aade58f0fc410e8b145c3426edb249 e7e99890c4decdd6a646fb9d6e52aeae9dc07d7d410626502860f4a4aebea0b1 -->

<a id="todo-25-02"></a>
## 25.02 — Publish multi-sequence membership transfers as one validated generation

### Completion recorded 2026-09-28T01:50:33+00:00

Canonical task: [25.02](TASKS.md#todo-25-02). Recorded without Git history.

<!-- task-completion: 25.02 cycle=beaeeb36e6dd464fa7b81c6b9b72cd41 cc03e0f3fa98fe7ffcb352c93ccb10c12042f7bf3a5eac092d289ec1a714d271 -->
Implemented the ordinary atomic sequence-transfer publication engine for 25.02.

The internal proposal and writer validate exact canonical identities and source
positions, remove the full ordered batch before insertion, and publish one
localized TASKS generation. They preserve task definitions, IDs, unrelated
sequence prose, CRLF/Unicode, modes, completion evidence and independent history.
Bound previews, exact keyed retries, true no-ops, lazy schema-9 administrative
receipts, durable pending intent, and explicit synchronization recovery are
covered by source, launcher and installed-wheel workflows. The schema-9 legacy
append path publishes the new catalogue identity before its epoch references;
all of its interruption boundaries retain readable authority.

The fresh final complete regression passed **3,095 tests across 167 modules**:
2,976 inherited tests and 119 new cases. There were zero failures, errors, skips,
expected failures or unexpected successes. Exact case accounting, unchanged
source inputs, all module log/process receipts and the inherited planning
foundation contract map were independently verified. The focused transfer suite
also passed **248/248** (129 retained specification cases plus 119 new cases).

Evidence:
- [Complete fresh suite](verification/task-25.02/full-suite-final/report.json)
- [Full-run process receipt](verification/task-25.02/full-suite-final-process.json)
- [Independent source and foundation evidence checks](verification/task-25.02/foundations-current.json)
- [Focused transfer results](verification/task-25.02/transfer-qualified.json)
- [Implementation guide](docs/SEQUENCE-TRANSFER-ENGINE.md)
- [Development and environment record](verification/task-25.02/README.md)

The earlier interrupted full attempt and failed development attempts are retained
as failures, not spliced into the successful final run. The final run used a clean
locally provisioned CPython 3.13.5 environment, Linux x86-64 and Bash 5.2.37, with
package-index access disabled, working inherited offline guards, all capabilities
dropped and actual filesystem permission-denial controls. No inherited test,
fixture or earlier verification record was weakened or rewritten.

This completes only 25.02. Detailed gate/graph actions, lifecycle composition,
public transfer commands, later transfer qualification and G25.1 remain assigned
to their subsequent tasks. No provider is invoked by a transfer. Package version
remains 0.20.1; other platform and release gates are not claimed from this run.
<!-- /task-completion: 25.02 cycle=beaeeb36e6dd464fa7b81c6b9b72cd41 cc03e0f3fa98fe7ffcb352c93ccb10c12042f7bf3a5eac092d289ec1a714d271 -->

<a id="todo-25-03"></a>
## 25.03 — Validate move effects on order dependencies units and delivery gates

### Completion recorded 2026-09-28T03:53:15+00:00

Canonical task: [25.03](TASKS.md#todo-25-03). Recorded without Git history.

<!-- task-completion: 25.03 cycle=c8b0a709c7e942e5b95200cf26edf36f 06f9964db6e0987fdeac6f2876c1045f5d026e016442bacf1f582636e171dcf2 -->
Implemented complete post-transfer graph and delivery-obligation validation for
25.03, using the shared membership proposal path for preview, application and
recovery.

The analyzer recomputes complete sequence adjacency while preserving explicit
requires/after links, task/group/parent identities and joint-unit semantics. It
rejects structural/optional-policy violations and exposes typed dependency-cycle
witnesses. Exact gate acceptance contexts, completed-prefix corrections,
old/new dependency paths, downstream completed claims and selection effects are
reported without rewriting earlier completion or closure evidence. Exact named
consent and reopening rationale are validated; unsupported compound publication
is refused rather than silently performed.

New reviews bind affected gate and completion definitions while independent edits
remain permissible. Genuine 25.02 fixtures verify older-token recognition,
settled retries and interrupted recovery without inventing completion history.
The source distribution now includes the fixtures' TOML configuration, and the
installed scenario verifies every maintained distribution input by hash and mode.

The fresh complete regression passed **3,159 tests across 170 modules**: all
3,095 inherited identities plus 64 new graph/freshness/installation tests.
Failures, errors, skips, expected failures and unexpected successes were all zero.
Exact case accounting, every module process/log receipt, the complete frozen
source inputs and the retained planning-foundation map were independently checked.
All 312 transfer cases are part of that passing full run; a separate focused
312-case development run is also retained.

Evidence:
- [Complete current regression](verification/task-25.03/full-suite-final/report.json)
- [Full process receipt](verification/task-25.03/full-suite-final-process.json)
- [Independent source/case/log checks](verification/task-25.03/foundations-current.json)
- [Task acceptance mapping](verification/task-25.03/acceptance-qualified.json)
- [Implementation contract](docs/SEQUENCE-TRANSFER-GRAPH.md)
- [Development and environment record](verification/task-25.03/README.md)

The first full attempt was stopped after the inherited distribution test caught
missing fixture TOML files. That failure and interruption remain recorded; no
partial result was substituted for the separate complete passing run. New-test
JSON-order assertion corrections and their original failed logs are also retained.
No inherited tests, fixtures or previous evidence were removed or weakened.

Validation used Linux, CPython 3.13.5 and Bash 5.2.37, locally provisioned build
dependencies, working offline guards, no permission-bypass capabilities and real
permission-denial controls. No other platform or live-provider qualification is
claimed. Package version remains 0.20.1.

This completes only 25.03. Task 25.04 still owns compound gate/lifecycle/selection
and planning publication; 25.05 owns public adapters. G25.1 and later acceptance
remain open. These administrative changes are not completion evidence for moved
work and do not close any unrelated delivery gate.
<!-- /task-completion: 25.03 cycle=c8b0a709c7e942e5b95200cf26edf36f 06f9964db6e0987fdeac6f2876c1045f5d026e016442bacf1f582636e171dcf2 -->

<a id="todo-25-04"></a>
## 25.04 — Compose sequence transfers with explicit lifecycle and selection actions

### Completion recorded 2026-09-28T04:52:28+00:00

Canonical task: [25.04](TASKS.md#todo-25-04). Recorded without Git history.

<!-- task-completion: 25.04 cycle=9514eed82246461fbe59ea9280b52b2e 6b5a35132ede1a64f67a15523d51eb44162a24612684c02ceb05447c703af3cc -->
Implemented 25.04: compose sequence transfers with explicit lifecycle and selection actions.

One captured proposal now applies exactly the approved membership, planning, selection,
hold cancellation and gate/reopen changes. Complete detached human/JSON previews use
the same corrected generation without reserving identities or invoking providers.
Withdrawals retain task definitions and model overrides; fresh re-entry requires an
explicit placement. No implicit promotion or blanket cascade is introduced.

Native planning/lifecycle children share one durable transfer intent. Completion and
decision history, unrelated records, and genuine earlier ordinary receipts are retained.
Recovery recomputes semantics and reuses exact child identities. Tests cover all six
planning directions, every real publication boundary, real reader/writer processes,
affected/independent races, stale requests, exact retries and tampering refusals.

Fresh complete qualification: 3,248 tests across 175 modules passed, with zero failures,
errors, skips, expected failures or unexpected successes. All 3,159 inherited cases are
retained and 89 new cases added. Executable inputs remained unchanged during the run.
The transfer subset also passed 401 cases, including copied source, fresh/reused
launchers and a separately installed wheel built offline from the sdist. Strict
generated-view, journal-evidence and all-scope model/unit checks passed without warnings.

Evidence: verification/task-25.04/full-suite-final/report.json and matching per-module
reports/logs, full-suite-final-process.json, transfer-regression-01.json, case-inventory.json.
Earlier unsuccessful/interrupted development attempts remain separately recorded.
Runtime: Linux x86_64, CPython 3.13.5, Bash 5.2.37; permission tests use a capability-free
interpreter and isolated owned user directories. No unsupported platform result is claimed.

Contract: docs/SEQUENCE-TRANSFER-COMPOSITION.md. Version remains 0.20.1. Public adapters
remain 25.05, end-to-end qualification 25.06, and G25.1 stays open. This completes only
25.04. Packaging and final extracted checks are recorded separately in the archive report.
<!-- /task-completion: 25.04 cycle=9514eed82246461fbe59ea9280b52b2e 6b5a35132ede1a64f67a15523d51eb44162a24612684c02ceb05447c703af3cc -->

<a id="todo-25-05"></a>
## 25.05 — Expose safe move commands previews and structured change reports

### Completion recorded 2026-09-28T06:00:46+00:00

Canonical task: [25.05](TASKS.md#todo-25-05). Recorded without Git history.

<!-- task-completion: 25.05 cycle=d23754d08c7a49df8914307409e0f3b7 e4b8a6e35c2930f7708f9587c55f29a28a334d37720490c952278fcb453f42af -->
Implemented the public atomic move CLI and move_tasks Python adapter using the existing composed transfer writer. Exact ordered IDs/aliases, asserted source positions, explicit destination/index or detach, bounded strict JSON file/stdin input, revision binding and explicit companion consent share one proposal and publication/recovery path. Reports preserve the version-1 envelope, old/new memberships, gate effects, no-op/retry status and truthful current-proposal versus retained-receipt evidence. No editor or provider is implicitly run.

Added safe static/native-identity Bash completion, complete escaped human output, executable documentation, and local membership-generation guards for existing editor drafts. The actual process scenarios cover source, fresh/reused wrapper and an isolated wheel built offline from the source distribution, including all eight applicable typed error families, real stdin interruption, durable-write recovery, closed output pipes and retained native history.

Verification: all 3,336 cases across 182 modules passed in the separate complete capability-free Linux/CPython 3.13.5 run, with zero failures, errors, skips, expected failures or unexpected successes. All 3,248 inherited cases remain; 88 new cases were added. Exact case accounting and unchanged qualified source are verified. See verification/task-25.05/full-suite/report.json, its per-module reports/logs, full-suite-process.json and case-inventory.json. Strict generated-view, journal-evidence and model/unit checks passed without warnings before completion. Unsuccessful development/environment attempts are retained separately.

Only 25.05 is completed. Version remains 0.20.1. Task 25.06 and G25.1 retain end-to-end qualification/acceptance ownership; later standalone planning workflows and unexecuted platform/release gates are not completed. Final archive identity/extraction verification is recorded separately after packaging.
<!-- /task-completion: 25.05 cycle=d23754d08c7a49df8914307409e0f3b7 e4b8a6e35c2930f7708f9587c55f29a28a334d37720490c952278fcb453f42af -->

<a id="todo-25-06"></a>
## 25.06 — Qualify sequence moves and associated-action recovery end to end

### Completion recorded 2026-09-28T07:15:10+00:00

Canonical task: [25.06](TASKS.md#todo-25-06). Recorded without Git history.

<!-- task-completion: 25.06 cycle=9fa2e857704a48e0b1d6f784f0b3b1ac 3c377d794480ce5bed24a7629e72801c1e08891f5d807bb2878b80e0863715cb -->
Completed 25.06 qualification. Recorded end-to-end sequence move qualification evidence, including cross-sequence transfer, attach/detach, reorder, batch transfer, lifecycle companion actions, recovery diagnostics, and tracker validation. Existing implementation and regression ownership retained.
<!-- /task-completion: 25.06 cycle=9fa2e857704a48e0b1d6f784f0b3b1ac 3c377d794480ce5bed24a7629e72801c1e08891f5d807bb2878b80e0863715cb -->

### Completion recorded 2026-09-28T15:58:47+00:00

Canonical task: [25.06](TASKS.md#todo-25-06). Recorded without Git history.

<!-- task-completion: 25.06 cycle=575bed321604478cb49cc99f1afd4500 d38c7a45f81a1c8f88450bf5691d7feb5f5d3c89fe941cbcf35fc726b72408c5 -->
Completed task 25.06 end-to-end sequence-move qualification. Added one connected mixed-state workflow through real source, fresh/reused launcher and isolated offline sdist-built-wheel commands. It demonstrates ten transfer/lifecycle stages: cross-sequence move, ordered batch, attach, reorder, detach, fresh attach, closed-delivery withdrawal with explicit gate/reopen/selection/hold consent, fresh planning commitment, rejection and explicit reconsideration. Invalid proposals and dry runs preserve managed inputs; IDs, aliases, notes, model requests, dependencies, units and prior completion/decision history survive.

Added eight real-process recovery cases covering abrupt death at each authoritative stage, competing move/move and move/sync recovery, repeated interruption during recovery and changed bound inputs. Existing publication-boundary and legacy sequence assertions are retained unchanged. No product-code defect was reproduced by the qualification.

Verification: 3,347 tests across 184 modules passed in the complete fresh run (3,336 inherited plus 11 new), with zero failures, errors, skips, expected failures or unexpected successes. Exact discovered/per-case accounting and unchanged source, tests, docs and tracker during execution were independently verified. The environment was Linux x86_64, CPython 3.12.14, Bash 5.2.21; real permission-denial probes and offline build prerequisites passed. See verification/task-25.06/full-suite/report.json, per-module logs/reports, independent-foundations.json and the qualification README.

Reopened the supplied generic completion through queuetie, preserving its cycle and journal bytes, then recorded this new evidenced cycle through queuetie done after the complete suite. Only 25.06 is completed; G25.1 and later standalone planning/rejection workflow gates remain open. Package version remains 0.20.1. Fresh immutable archive verification is recorded by the delivered verifier and external archive report after packaging.
<!-- /task-completion: 25.06 cycle=575bed321604478cb49cc99f1afd4500 d38c7a45f81a1c8f88450bf5691d7feb5f5d3c89fe941cbcf35fc726b72408c5 -->

<a id="todo-g25-1"></a>
## G25.1 — Accept atomic sequence moves and associated workflow actions

### Completion recorded 2026-09-28T16:47:58+00:00

Canonical task: [G25.1](TASKS.md#todo-g25-1). Recorded without Git history.

<!-- task-completion: G25.1 cycle=eaf85e649a8d40f0897b651f423ac2f7 983b348ecda482abb896b8c2fbb0b3ef54585be7cbf5c01fa19a95856fb64a7e -->
Accepted G25.1: atomic sequence moves and associated workflow actions. All six members 25.01–25.06 meet their acceptance criteria and remain complete. The independent member audit reviews exact request/identity semantics, atomic membership publication, full graph/gate/selection analysis, explicit associated planning and lifecycle consent, public CLI/API behavior, installation workflows and real process recovery. It retains the 500 sequence-transfer/move cases and 24 legacy sequence cases with actual commands, fixtures, runtime ownership and prior reports. No production blocker was found.

Added a maintained six-member acceptance map and developer checker with exact contract headings, fixtures and discovered runtime identities. Static map validity makes no execution claim. Complete acceptance requires the current entire discovered suite, all module outcomes, process receipts and log hashes, and unchanged tested inputs. Ten new tests reject omitted requirements, invalid references, contract oracles relabeled as runtime, missing installation/legacy/recovery ownership, future-scope claims and incomplete, failed or stale execution evidence. Updated current documentation while preserving historical qualification records.

Fresh complete verification: 3,357 tests in 185 modules passed (3,347 inherited plus 10 new), with zero failures, errors, skips, expected failures or unexpected successes. Every inherited test file is byte- and mode-identical to the immutable 25.06 input ZIP. Both independent foundation and sequence acceptance checkers bind the exact complete passing run. Executed on Linux x86_64, CPython 3.12.14, Bash 5.2.21 with real filesystem permission denials enforced. Source, fresh/reused launcher and isolated offline sdist-built-wheel workflows are included. See verification/gate-G25.1/full-suite/report.json, per-module reports/logs, member-audit.json and the acceptance README.

Selected and tracked this gate through Queuetie, then previewed and applied only its completion after the complete suite and strict generated/evidence/model validation. Prior completion cycles, journal bytes and decision history are preserved. Closing sequence-moves at 7/7 makes 26.01 ready without completing it. Standalone unplanned intake/planning and rejection/reconsideration remain owned by G26.1/G27.1; unrelated platform, provider and release work remains separately tracked. Version stays 0.20.1. Exact final ZIP verification follows packaging and is recorded by the delivered archive verifier and external report.
<!-- /task-completion: G25.1 cycle=eaf85e649a8d40f0897b651f423ac2f7 983b348ecda482abb896b8c2fbb0b3ef54585be7cbf5c01fa19a95856fb64a7e -->

<a id="todo-26-01"></a>
## 26.01 — Create and capture unplanned work without delivery obligations

### Completion recorded 2026-09-28T18:16:55+00:00

Canonical task: [26.01](TASKS.md#todo-26-01). Recorded without Git history.

<!-- task-completion: 26.01 cycle=f13c5b022a6e427181fbf97688bd2f7c 34471c8e2b14cf62b2a002dcf0b5ef0dd0edfaf9f0891d0580179119d3bf23bf -->
Implemented 26.01: create and capture unplanned work without delivery obligations. The public add command accepts explicit planned or unplanned disposition, retaining planned as the ordinary default. Unplanned capture immediately publishes the new stable identity with a native creation decision whose previous disposition is absent, whose optional rationale has explicit provenance, and whose completion_evidence is false. There is no intermediate planned commitment, fabricated success, deferred placeholder, hidden selection or automatic sequence attachment.

Preserved descriptions, literal numeric IDs, aliases, labels, organizational parents and groups, progress notes, raw relationships and optional opaque model requests. Capture into a numeric group with closed group/sequence gates preserves existing successful cycles and journal bytes. Captured work has no effective delivery or gate obligation and remains visible for review without entering recommendations, including optional, extreme-priority and planned deferral/fallback paths. Existing edits and notes retain the captured disposition and decision identity. Init adoption and read-only comparison preserve captured meanings; imported legacy records retain honest unknown provenance rather than receiving invented decisions.

Added optional unplanned --reason/--reason-file, exact UTF-8 limits of 1 MiB for capture descriptions and 16 KiB for rationales, and bounded private editor drafts. Existing unplanned description edits derive the same limit from their current target; planned descriptions and note/completion authoring retain their previous scope. Repeated options, competing stdin readers, delivery placement, unplanned gates, sequence-container flags, planned creation rationale and unsupported public transitions are rejected before publication. JSON and human previews explain the capture without reserving an ID or event; shell completion remains nonexecuting. Explicit model pairs retain auto/required/skip policy: missing-provider auto keeps an unvalidated raw request, required refuses, and skip performs no provider discovery.

Creation uses the native pending planning receipt and atomic publication/recovery path. Fresh regressions exercise interrupted publication boundaries, pending-read and unrelated-writer guards, exact replay during recovery, changed recipes and resigned hashes, invalid optional metadata, fabricated prior cycles, source or state conflicts, and orphan imported metadata. Earlier native histories remain unchanged and recovery produces exactly one creation decision.

Fresh complete verification: 3,401 tests across 189 modules passed (3,357 inherited plus 44 new), with zero failures, errors, skips, expected failures or unexpected successes. All 358 inherited test/fixture files retain exact bytes and modes from the immutable G25.1 ZIP. Both maintained foundation and sequence acceptance checkers independently bind every current discovered case, complete module outcomes, process receipts, log hashes and unchanged tested source inputs. Executed on Linux x86_64, Python 3.12.14, including the actual source, fresh/reused launcher and offline sdist-built-wheel capture scenarios. The clean qualification was resumed after its execution session disappeared: complete passing module records were retained only after independent verification of the frozen inputs, case identities, actual process exits and log hashes, and every unfinished module ran afresh. The report records the lost segment without inventing a successful supervisor exit. The earlier four-worker timeout attempt is retained separately and contributes no results to qualification. See verification/task-26.01/full-suite/report.json, the retained per-module results/logs, and member-scope-audit.json.

Tracked this task through Queuetie, previewed its completion without writing source or tracker inputs, and applied only 26.01 after the complete run and strict generated/evidence/model checks passed. The sequence-moves gate G25.1 stays closed at 7/7. Unplanned-items advances to 1/6 with 26.02 ready; G26.1 and G27.1 remain blocked. Existing-item planning/unplanning, expanded review, comprehensive lifecycle qualification and rejection/reconsideration remain with their later tasks. The package version stays 0.20.1. Exact final ZIP verification follows packaging and is recorded by the delivered archive verifier and external report.
<!-- /task-completion: 26.01 cycle=f13c5b022a6e427181fbf97688bd2f7c 34471c8e2b14cf62b2a002dcf0b5ef0dd0edfaf9f0891d0580179119d3bf23bf -->

<a id="todo-26-02"></a>
## 26.02 — Unplan and explicitly plan existing items with atomic obligation changes

### Completion recorded 2026-09-28T22:54:46+00:00

Canonical task: [26.02](TASKS.md#todo-26-02). Recorded without Git history.

<!-- task-completion: 26.02 cycle=cfd6ca4eb79f43ef9f7a481ecac5a1eb cd70c6e17ddb13a36320c4d06d43f4afac634dc918b90d9e2ef8e8363011b4e5 -->
Implemented 26.02: explicit reversible planned/unplanned commitments.

Exposed canonical disposition and Python disposition_tasks through the shared planning proposal, history, graph-validation and recoverable writer. Added explicit ordered batches, exact selection/hold/detachment/gate/reopen consent, fresh group-only or sequence-block placement, bounded inline/file/stdin reasons, complete safe previews, affected-input revision tokens, no-ops/reason amendments and project-wide keyed retries. Shared the sequence-transfer membership algebra for contiguous fresh insertion. Rejection/reconsideration is not implicitly authorized; plan remains a read-only forecast.

Preserved stable identities, authored metadata and raw model requests, notes, prior successful completion cycles and DONE bytes. Withdrawal creates no completion claim; fresh planning restores neither old membership nor selection nor expired/indefinite holds. Whole units, incoming commitments, off-plan prerequisites, closed gates, completed prefixes, stale inputs and irrelevant extra actions are validated without silent cascades.

Qualification: every one of 3449 tests passed across 194 modules in a fresh complete two-worker execution, including all 3401 inherited cases and 48 new runtime cases. Zero failures, errors, skips, expected failures or unexpected successes. Both maintained independent suite checkers bind every discovered case, module outcome, log hash and unchanged tested source to verification/task-26.02/full-suite/report.json. All 363 inherited test/helper/fixture files remain: 359 are byte/mode identical. Three public command-contract files extend the canonical vocabulary expectations for disposition, and the ordinary release walkthrough adds real withdrawal, revision-bound preview, keyed retry and fresh planning. Every earlier behavioral assertion and all 39 earlier walkthrough commands remain; the walkthrough now executes 45 commands.

New coverage includes explicit consent and placement, units/dependencies, gate/cycle/expiry behavior, bounded streams and provider-free paths, shell completion, revision and retry conflicts, independent and racing real processes, every before/after publication boundary in both directions, abruptly killed writers, changed recovery inputs and exact keyed/unkeyed recovery. One connected public workflow passes through source, fresh/reused launchers and an isolated wheel built offline from its source distribution. Actual runtime is Linux x86_64, CPython 3.13.5, uid 1000, with real kernel permission-denial and offline network-guard controls.

The first ambient-interpreter attempt was stopped after an inherited guard control detected that a container startup hook masked its instrumentation. No results from that attempt contribute to qualification. A clean local Python environment restored the unmodified control; the entire suite ran afresh. A subsequent clean-environment preliminary run was stopped to correct the inherited README command table and add its parser-consistency regression; none of its results contribute either. A complete pre-walkthrough run then executed all 3,449 cases and found exactly two canonical-vocabulary integration gaps: the ordinary release walkthrough omitted disposition, and a batch-edit contract still expected 20 rather than 21 verbs. The walkthrough was extended, and that exact vocabulary assertion now includes disposition without dropping the surrounding behavioral checks. All attempts remain recorded separately, and none are reused as final qualification. No production guard, test exclusion, skip or reduced behavioral assertion was used to obtain the passing result.

Selected and tracked 26.02 through Queuetie. After full qualification and strict checks, previewed this completion without modifying source/tracker inputs, then applied only 26.02. Task 26.03 remains next; G26.1, public rejection/reconsideration and other project gates are not declared complete. Package version remains 0.20.1. Exact final archive verification follows packaging and is retained in the delivered external report.
<!-- /task-completion: 26.02 cycle=cfd6ca4eb79f43ef9f7a481ecac5a1eb cd70c6e17ddb13a36320c4d06d43f4afac634dc918b90d9e2ef8e8363011b4e5 -->

<a id="todo-26-03"></a>
## 26.03 — Keep unplanned review visible without polluting delivery recommendations

### Completion recorded 2026-09-29T00:12:27+00:00

Canonical task: [26.03](TASKS.md#todo-26-03). Recorded without Git history.

<!-- task-completion: 26.03 cycle=03bf96ddcd4448178d62ba7f72811fd8 4469c1bc80bda9f6cf232e332c8cdf0a7fd63168ab7bacd08c7db7504b711ecf -->
Implemented 26.03: live unplanned review without delivery recommendations.

Added status --review and Tracker.review() with a default 50-row live inventory,
composed raw filters, complete counts and explicit paged review IDs. Preserved
next/plan delivery-only streams. Added an optional full organizational review
view and discoverable TODO/pending entry points, truthful empty-state wording,
static completion and user documentation. Review remains nonexecuting and does
not change commitments, sequences, gates, waits or completion evidence.

All 3479 tests passed across 198 modules:
3449 inherited and 30 new cases, with
zero failures, errors, skips, expected failures or unexpected successes. This is
one fresh complete run, not a merge of exploratory executions. Both maintained
independent checkers bind the complete run to the frozen implementation.
The new tests cover source, fresh/reused launchers and an offline installed wheel
from a verified source distribution; read-only files, positively blocked providers,
quiet pipes, large pages, raw metadata, history, explicit review entry/exit,
generated document protections and no automatic promotion are exercised.

Qualification ran as unprivileged uid 1000 on Linux x86_64, CPython 3.13.5.
All 370 inherited test/helper/fixture files retain
original bytes and modes. Prior verification, journal and native history are
preserved. Environment/scenario/compatibility development failures remain recorded and are
excluded from qualifying results. Actual full-run duration: 990.157 seconds.

Evidence: verification/task-26.03/full-suite/report.json,
qualified-execution.json, acceptance.json, environment.json,
pre-completion-qualification.json and review-workflow.json.
Only task 26.03 is completed. 26.04–26.05, G26.1, public rejection authoring and
unrelated release/platform gates remain open. Package version remains 0.20.1.
<!-- /task-completion: 26.03 cycle=03bf96ddcd4448178d62ba7f72811fd8 4469c1bc80bda9f6cf232e332c8cdf0a7fd63168ab7bacd08c7db7504b711ecf -->

<a id="todo-26-04"></a>
## 26.04 — Preserve unplanned state across editing retirement import and recovery

### Completion recorded 2026-09-29T03:19:30+00:00

Canonical task: [26.04](TASKS.md#todo-26-04). Recorded without Git history.

<!-- task-completion: 26.04 cycle=5f19d9c3f3a646f49aac14465df3854d 57e55120b94ee2d8b4f5b744e720736baeaa2fa4df3a483190f312de0907e8e2 -->
Implemented 26.04: preserve unplanned lifecycle and interchange provenance.

New removal receipts bind retained state and decision/note/execution history,
configured paths and unchanged managed inputs in addition to exact archived
catalogue reconstruction. Recovery refuses changed valid provenance or inputs
without overwriting them. Legacy three-field receipts retain their original
compatibility and guarantees; missing historical hashes are not invented.

Qualified ordinary edits and model changes, stale drafts and revision races,
notes, dormant selections/waits, completion/reopen separation, repeated
retirement/restoration, closed gates, aliases, literal IDs, CRLFs/modes, custom
paths, captured snapshots, catalogue-only adoption and complete clones. Added
real killed/competing-writer and every-boundary recovery coverage. Successful
history and planning decisions stay distinct; restoration does not plan.

All 3526 tests passed across 204 modules:
3479 preexisting and 47 new tests, with
zero failures, errors, skips, expected failures or unexpected successes. This is
one fresh complete run, not a merge or resumption of exploratory executions.
Both independent maintained evidence checkers bind the complete inventory and
per-module process receipts to unchanged frozen source, tests and documentation.
All 375 inherited test/helper/fixture files retain
original bytes and modes, along with all earlier verification and native history.

The new installation tests cover source, fresh/reused launchers and an isolated
offline wheel built from a verified source distribution. A separately recorded
35-command lifecycle workflow verifies refused off-plan execution, a valid but
changed recovery note, successful recovery and clone/adoption behavior. Provider
exclusion includes an executed positive control. Qualification-tool controls
reject skips, expected failures, failed subtests, killed workers and changed inputs.

Actual platform: unprivileged uid 1000, Linux x86_64, CPython 3.13.5. Full-run wall
time: 1562.530 seconds. Kernel permission controls passed. This is
not an unexecuted claim about other operating systems or Python versions.

Evidence: verification/task-26.04/full-suite/report.json,
qualified-execution.json, acceptance.json, environment.json,
lifecycle-workflow.json and pre-completion-qualification.json.
Development failures remain recorded and are excluded from the qualifying run.
Only 26.04 is completed. 26.05, G26.1, public rejection/reconsideration and unrelated
release/platform work remain open. Package version remains 0.20.1.
<!-- /task-completion: 26.04 cycle=5f19d9c3f3a646f49aac14465df3854d 57e55120b94ee2d8b4f5b744e720736baeaa2fa4df3a483190f312de0907e8e2 -->

<a id="todo-26-05"></a>
## 26.05 — Qualify unplanned capture review and commitment workflows

### Completion recorded 2026-09-29T05:25:14+00:00

Canonical task: [26.05](TASKS.md#todo-26-05). Recorded without Git history.

<!-- task-completion: 26.05 cycle=4feaa9efd30b4d2cb9d9e7c8a2c1ae1c 16a1dba57c8737a6c165809c600579e08e2cd41227c575298fc3386243787bfd -->
Qualified 26.05: connected unplanned intake, review, delivery withdrawal and recommitment.

Added a reusable 122-command public CLI workflow, 8 paired differential tests,
and 4 complete installation/provider-guard regression cases. Capture starts
beneath closed gates with optional policy, parents, aliases and untouched raw
model requests. Six connected phases verify review counts, empty delivery queue
semantics, explicit commitment, atomic sequence transfer, named withdrawal and
fresh recommitment without resurrecting selection, holds or old positions.

Fifteen explicit refusal checkpoints and 18 expected nonzero process exits retain
actual stdout/stderr. A writer really receives SIGKILL after durable intent;
reads refuse pending publication, sync refuses changed authoritative inputs,
then the restored accepted generation recovers exactly once. Stale previews and
obsolete request IDs cannot overwrite newer decisions. Prior successful journal
bytes, cycles and two closed example completion identities stay unchanged.

The paired all-planned/mixed fixtures preserve recommendation order, optional
scope, joint units, dependency/gate edges, selection, indefinite fallback and
before/on/after UTC-date expiry. Read-only projections never promote ideas.
Provider-import/discovery guards include positive controls; the complete source
and installed workflows also run with those guards around every command.

All 3538 tests passed across 206 modules:
3526 inherited and 12 new cases, with no
failures, errors, skips, expected failures or unexpected successes. One fresh
complete run, not a merge of exploratory results. Both independent maintained
checkers bind all cases and per-module process/log receipts to unchanged frozen
inputs. All 383 inherited tests/helpers/fixtures retain
original bytes and modes; all prior verification and native history are retained.

Installation coverage: source, fresh/reused launchers, and isolated offline
wheel installation from a fully verified source distribution. The standalone
recorded workflow is bound to the same input manifest as the complete run.
Actual environment: uid 1000, Linux x86_64, CPython 3.13.5; kernel permission
positive controls passed. Full suite: 1014.550 seconds. No claims
of execution on other platforms or Python versions, or against live providers.
A clean offline-provisioned virtual environment avoids a host startup hook that
shadowed an inherited network audit. Its positive control passes. The interrupted
host attempt is retained separately; none of its results are reused.

Evidence: verification/task-26.05/full-suite/report.json, qualified-execution.json,
acceptance.json, environment.json, workflow-evidence/report.json and
pre-completion-qualification.json. Development expectation corrections and
interrupted tool sessions are retained, not merged into the passing run.

Only 26.05 is completed. G26.1 remains the separate acceptance gate. Sequence 27
rejection/reason workflows and unrelated release/platform work remain open.
The existing runtime passed qualification without production-code changes.
Package version remains 0.20.1.
<!-- /task-completion: 26.05 cycle=4feaa9efd30b4d2cb9d9e7c8a2c1ae1c 16a1dba57c8737a6c165809c600579e08e2cd41227c575298fc3386243787bfd -->

<a id="todo-g26-1"></a>
## G26.1 — Accept unplanned intake and explicit delivery commitments

### Completion recorded 2026-09-29T06:11:34+00:00

Canonical task: [G26.1](TASKS.md#todo-g26-1). Recorded without Git history.

<!-- task-completion: G26.1 cycle=d11b4729af2a4b3c824f2189de02293d d20432c2b2cda60380d4fb939b754c4a447a8751d6f8978c9bb1220db5e0a2e8 -->
Accepted G26.1: unplanned intake and explicit delivery commitments.

Reviewed completed members 26.01–26.05 against their canonical requirements,
contracts, native fixture/scenario files and retained execution evidence. Added
an exact per-area acceptance map for all 176 member runtime cases. Every member
retains source, fresh/reused launcher and verified-source-distribution-built
offline wheel execution. Contract or checker witnesses cannot replace runtime.
The maintained checker binds complete actual cases, module processes, logs and
frozen inputs; static reference validity is not a passing execution claim.

All 3554 tests passed across 207 modules:
3538 inherited cases and 16 new acceptance
checker cases. Zero failures, errors, skips, expected failures or unexpected
successes. One fresh uninterrupted full run, not merged or resumed evidence.
All 628 frozen input files remained unchanged during execution.
The three maintained map checkers share the strict independent complete-suite
validator and agree on the same passing evidence. The new negative controls
refuse omitted members/areas/cases/installations, unrelated witnesses, false
future scope, malformed references, overwritten output and incomplete/stale or
inconsistent execution. The premature-completion control was refused before any
native mutation while the full run was still incomplete.

The full run re-executes all 176 runtime cases: capture without delivery/gate
obligations; deliberate withdrawal and fresh placements; named dependency/unit,
closed-gate, selection/wait and completion reconciliation; persistent paged raw
review and truthful empty-queue semantics; lifecycle/editing/import/snapshot
preservation; real concurrent/killed writers and recovery; differential planned
scheduling and expiry; and provider-free task operation under positive guards.
The retained historical 26.05 source trace has 122 actual process results,
fifteen named refusals and one SIGKILL after durable intent. Its runtime and
native scenario inputs are unchanged. It remains labeled with its real earlier
generation, not relabeled as a new gate execution.

All 386 inherited test/helper/fixture files and
103 runtime files retain their original bytes
and modes. No old file or native completion/decision history was removed or
rewritten. Earlier DONE journal bytes are preserved; no example idea or rejected
feature is claimed implemented. Updated current-status documentation, leaving
old gate scope and the initial backlog seed intact. Runtime, dependencies,
public verbs and package version 0.20.1 are unchanged.

Actual environment: unprivileged uid 1000,
Linux x86_64, CPython 3.13.5, clean offline-provisioned
virtual environment. Permission and network-denial positive controls pass.
Complete suite duration: 1182.902 seconds. No other runtime/OS or
live provider/model-service qualification is asserted.

Evidence: verification/gate-G26.1/full-suite/report.json, qualified-execution.json,
member-audit.json, environment.json, pre-completion-qualification.json, and the
maintained docs/UNPLANNED-ACCEPTANCE.md plus tests/fixtures/unplanned_intake map.
Native completion and exact final archive checks have separate retained reports.

Only G26.1 is completed. Public rejection/reason/reconsideration authoring remains
sequence 27 and G27.1; unrelated platform/release gates remain open as before.
Planning disposition remains separate from execution, deferral and retirement.
<!-- /task-completion: G26.1 cycle=d11b4729af2a4b3c824f2189de02293d d20432c2b2cda60380d4fb939b754c4a447a8751d6f8978c9bb1220db5e0a2e8 -->

<a id="todo-18-01"></a>
## 18.01 — Specify Claude grammar capability scope and fixtures

### Completion recorded 2026-09-29T18:20:55+00:00

Canonical task: [18.01](TASKS.md#todo-18-01). Recorded at HEAD `410674ed8f4a263aa585479c5604b48f3dabecea`.

<!-- task-completion: 18.01 cycle=d8207bb2a9f84064a2a5377faadfdc39 2c23ca20a7cf7ca3c06e89d86c7a6363bae6005e4c3ecd36bc734f76fe326fe8 -->
Projector completion evidence for 18.01

Acceptance authority: the offloaded agent reports the implementation and runnable applicable checks complete under the frozen runnable-required-v1 policy. Recorded environment-unavailable verification exceptions remain unverified, not passing checks; their reasons and evidence are retained below.
Test execution and acceptance judgments below are agent-reported. Projector did not execute managed-project tests
or independently certify their outcomes; it verified report structure, correlation and payload integrity.

Identity and decision:
{"agent_tests":[{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_claude_grammar_contract.py"],"cwd":".","exit_status":1,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-00","outcome":"failed","reason":"First focused run: 39 tests, two harness errors (wrong source-record key and assumed diagnostic span field). All 366 raw corpus expectations already matched. Corrected the assertions/documentation to the existing source IDs and SDK start/end serialization; successful reruns at indices 1 and 11."},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_claude_grammar_contract.py","--json-report","/mnt/data/audit/claude-focused.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-01","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_model_override_contract.py","--json-report","/mnt/data/audit/native-contract.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-02","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_provider_sdk.py","--json-report","/mnt/data/audit/provider-sdk.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-03","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_provider_results.py","--json-report","/mnt/data/audit/provider-results.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-04","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","-m","queuetie","check","--generated"],"cwd":".","exit_status":2,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-05","outcome":"failed","reason":"Optional broader generated-view probe found the immutable baseline TODO.md lacks two live-planning summary lines. Protected tracker files cannot be edited; this G18.1-level probe is not an 18.01 acceptance requirement. See the later provenance/isolated-generation rerun; root staleness remains disclosed."},{"argv":["/opt/pyvenv/bin/python","-B","-c","import sys, platform, importlib.metadata as m; print(sys.executable); print(platform.platform()); print(\"Python\", platform.python_version()); print(\"setuptools\", m.version(\"setuptools\")); print(\"jsonschema\", m.version(\"jsonschema\"))"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-06","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","-c","from pathlib import Path; import difflib; from queuetie.tracker import Tracker; t=Tracker(Path.cwd()); print(\"head\",t.head); print(\"\".join(difflib.unified_diff(t.file_bytes(\"todo\").decode().splitlines(keepends=True),t.markdown().splitlines(keepends=True),fromfile=\"protected TODO.md\",tofile=\"read-only computed TODO.md\")))"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-07","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/audit/check_generated_fixture.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-08","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","-m","queuetie","check"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-09","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/audit/check_claude_schema.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-10","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/audit/check_claude_sdist.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-11","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/audit/check_payload_tree.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-12","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","-c","import sys, platform, importlib.metadata as m; print(sys.executable); print(platform.platform()); print(\"Python\", platform.python_version()); print(\"jsonschema\", m.version(\"jsonschema\"))"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-13","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_claude_grammar_contract.py","--json-report","/mnt/data/recovery/claude-focused.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-14","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_model_override_contract.py","--json-report","/mnt/data/recovery/native-contract.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-15","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_provider_sdk.py","--json-report","/mnt/data/recovery/provider-sdk.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-16","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_provider_results.py","--json-report","/mnt/data/recovery/provider-results.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-17","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/recovery/validate_recovery.py","/mnt/data/recovery/prior-result.zip"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-18","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/recovery/finalize_repair.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-19","outcome":"passed","reason":null}],"attempt_id":"323521a3-5b2d-4b84-83c6-9351da37a6e6","baseline_commit":"410674ed8f4a263aa585479c5604b48f3dabecea","blocker":null,"checks":[],"config_revision_id":"0b792660-d80e-40ee-98ab-0d7c1be9c42a","config_sha256":"729da785e0797497383bc4e4b112de35e42243e039cd89f4deb503bce19c93b0","decision":"complete","failed":[],"outstanding_acceptance":[],"payload_sha256":"7a90355f1371b0f37ad1970f4cdc081b02bba2a7888947a3e5ced03d5791774b","pending":[],"policy_sha256":"e901d8ec6c9b3c36312bb5c5526ffdcc1fd19d3c2227c8f8a411c2ea1d629410","project_id":"17b14b46-6c6d-4098-a1d7-62a09256d45b","report_sha256":"50340a769d1a72db5fb419258017d5857a5628084c591c465a53d2a0a1a4d990","request_id":"7262462a-a118-417d-b949-1668587339ef","resolved_tests":[{"detail":"Corrected the test source ID api-adaptive-thinking to the actual api-thinking-steering record. Replaced a nonexistent serialized span assertion with stronger checks: SDK start/end are None and the host JSON has exactly code/message/severity with no offsets. Clarified the document accordingly. No grammar, capability or expected raw corpus case was weakened or changed. The same 39-test suite passes both from source (1) and from the built/extracted sdist (11).","resolved_by":[1,11],"test_index":0},{"detail":"The optional root check --generated was a broader G18.1 probe, not an 18.01 fixture criterion. Index 8 proves every runtime byte and all six protected tracker files equal the immutable input; the only view drift is two pre-existing live-planning summary lines. It corrects the check setup using a freshly synchronized disposable tracker copy and reruns the identical check --generated algorithm successfully, without editing any protected payload file or relaxing an assertion. Index 9 also passes the ordinary root check (159 tasks, 133 managed records, no warnings). The original root TODO.md remains stale and is explicitly NOT reported as repaired or as a G18.1 gate pass; this is a scoped diagnostic disposition plus successful isolated rerun, not an environment exception or a skipped applicable task test.","resolved_by":[8,9],"test_index":5}],"schema_version":1,"snapshot_sha256":"70afb470f8476a4efbb95b31e69557aaebdf6c2c119ce49af389c9fcc44dfc17","task_id":"18.01","test_policy":"runnable-required-v1","validation_mode":"agent-report","verification_exceptions":[]}

Full task definition and requested acceptance:
{"acceptance":[{"description":"All requirements and acceptance criteria in the complete canonical task definition.","id":"task-definition","required":true}],"task":{"blockers":[],"catalogue":"project/TASKS.md","current":{"at_commit":"5dda8ff40173efb5c94e5f6c22d60c5a021ace0b","complete":false,"reason":"","source":"selection","task":"18.01"},"deferrals":[],"documents":[{"label":"native model overrides and provider plugins","target":"docs/MODEL-OVERRIDES-PLAN.md"}],"group_context":"## 18 \u2014 Tasks\n\nQueuetie sequence context: {\"description\": \"Deliver a real, bundled claude provider at src/queuetie/provider_plugins/claude.py using the public plugin API. Audit its grammar, implement offline interpretation, and qualify source/installed behavior independently of the other provider sequences.\", \"gate\": {\"closed\": false, \"description\": \"**Scope.** Accept a functional claude plugin shipped in the unconditional source/package directory, not a stub, example-only file or deferred external dependency.\\n\\n**Acceptance criteria.** Every implementation member in this group meets its acceptance criteria. Record actual commands, outcomes, relevant fixtures and limitations in a completion message; reuse valid focused evidence instead of imposing repeated broad audits.\\n\\n**Verification.** Run the integrated checks for this group and queuetie check --generated. Verify the failure paths and promised source/wrapper/installed coverage using real execution, not configuration or placeholder results.\\n\\n**Boundaries.** A planned item is not completed work. Do not close unrelated platform tasks 07.01 or G07.1, mark downstream work complete, or claim model execution or live service access.\\n\\n**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).\", \"task\": \"G18.1\"}, \"items\": [\"18.01\", \"18.02\", \"18.03\", \"G18.1\"], \"sequence\": \"provider-claude\", \"title\": \"First-party Claude provider\"}","head":"410674ed8f4a263aa585479c5604b48f3dabecea","members":[{"blockers":[],"complete":false,"deferrals":[],"definition":"- [ ] **18.01 \u2014 Specify Claude grammar capability scope and fixtures**\n\n\u003c!-- task: {\"requires\": [\"13.01\", \"14.01\"], \"after\": [], \"priority\": 100, \"unit\": null} -->\n\n**Scope.** Specify Claude-oriented model identifiers/aliases and supported effort/thinking settings as model-request data, without reproducing a full Claude Code execution configuration.\n\n**Acceptance criteria.** Review official Claude model/configuration documentation. Record which aliases are symbolic, which fields depend on model/client revision, and how request data maps into the versioned description without reading account or user settings. Define an unambiguous plugin-owned grammar for bare model names and structured options, version the JSON description schema, reject unknown/duplicate options and record omission-versus-explicit-default behavior. Prepare positive and negative fixture expectations, including aliases and unknown-model policy. Starting reference: https://code.claude.com/docs/en/model-config.\n\n**Verification.** Review fixture cases against primary sources; include malformed grammar, wrong types, unsupported known options/combinations, duplicates, whitespace/Unicode, aliases and future-looking model identifiers. Record uncertainty instead of making fixtures assert unverified service facts.\n\n**Boundaries.** Do not silently expand account-dependent aliases, clamp effort, substitute another model or equate all thinking/budget modes. Preserve symbolic requests and report the limited offline validation scope explicitly.\n\n**Design reference:** [native model overrides and provider plugins](docs/MODEL-OVERRIDES-PLAN.md).","dependencies":[{"complete":true,"kinds":["requires"],"task":"13.01"},{"complete":true,"kinds":["requires"],"task":"14.01"}],"enabled":true,"members":["18.01"],"priority":100,"task":"18.01","title":"Specify Claude grammar capability scope and fixtures","unit":"18.01"}],"task":"18.01","unit":"18.01"}}

Validated agent result (all execution history, failures, skips and limitations retained):
{"acceptance":[{"evidence":"Task 18.01 only: docs/PROVIDER-CLAUDE-GRAMMAR.md and six provider_claude fixture files specify a reviewed, closed bare/JSON grammar and queuetie.claude.model.v1 description; sources.json records nine official documentation sources reviewed 2026-09-29 with revision/client/account uncertainties. Seven snapshot and twelve symbolic identity rows are exact-only; aliases, omissions and explicit defaults remain distinct; unknown/duplicate keys, wrong types, unsupported effort/thinking combinations reject without clamping or substitution. Independent raw corpus: 366 cases (131 accepted full descriptions, 235 typed rejections) including malformed JSON, Unicode/whitespace, escaped duplicates, budgets, aliases, unknown-model policies and future-looking IDs. Test 1 passes all 39 maintained specification tests and the entire corpus; test 11 independently builds a real sdist, verifies exact inclusion of all nine added files, and passes the same 39 tests from that extracted sdist. Tests 2-4 pass 97 inherited native/API/result tests. Test 10 validates the JSON Schema and all 131 positive descriptions using Draft202012Validator and rejects 23 negative mutations. The maintained suite guards against environment/settings/file/process/network access during interpretation and checks real host request/result compatibility. Test 12 verifies all retained baseline bytes/modes and the complete 641-leaf source inventory. No applicable check is skipped; initial harness errors resolve in tests 1/11. The extra broader generated view probe is explicitly dispositioned via immutable provenance and successful isolated rerun (8), not a claim that protected TODO was repaired or G18.1 passed. See notes for exact commands/output and tested source identity. No runtime Claude plugin, live service, installed-provider qualification, later task or entire-project completion is claimed. Recovery request 7262462a-a118-417d-b949-1668587339ef: the complete prior implementation is preserved unchanged. Recovery tests 14-17 rerun and pass 136 focused tests (39 Claude grammar, 29 native contract, 34 public SDK, 34 result boundary), with no skips/errors/expected failures. Recovery test 18 independently verifies the immutable input hash, baseline Git blobs and executable modes, 641-leaf source inventory and original closed-schema report. Recovery test 19 updates only the two current metadata files, retains all historical tests and original notes, and validates the repaired archive and new request identity. The source digest remains 7a90355f1371b0f37ad1970f4cdc081b02bba2a7888947a3e5ced03d5791774b. No downstream task or project completion is claimed.","id":"task-definition","status":"met"}],"attempt_id":"323521a3-5b2d-4b84-83c6-9351da37a6e6","baseline_commit":"410674ed8f4a263aa585479c5604b48f3dabecea","blocker":null,"deleted_paths":["BUNDLE-MANIFEST.json"],"notes_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md","notes_sha256":"4d6ae80dd834b44dac1e6421af0eb83732dc1ff800c6832670f4049dba8fc8f7","outstanding_acceptance":[],"payload":[{"mode":"100644","path":".gitattributes","sha256":"2287a62779807f70284559badbed75c7119de9bd6b6b2cf40cc7c6e3e0f727d6","size":217,"type":"file"},{"mode":"100644","path":".github/workflows/release-verification.yml","sha256":"592b4899657a3826b8b0d6ded0af5c6caf139839e58b0fb5ac8909226f04c273","size":2159,"type":"file"},{"mode":"100644","path":".gitignore","sha256":"b58d25fa55e79690abafea08c37a2ac3f630311494c5f95cb4a46e93782ba0d5","size":329,"type":"file"},{"mode":"100644","path":"CHANGELOG.md","sha256":"dc709dcde3b5642d68bf7defe844d0d1c78231acf544a6148843bc0590fe2d99","size":79667,"type":"file"},{"mode":"100644","path":"DONE.md","sha256":"d8de16752c16049873d2cfdd05c5ed4f50520c4cbb55ab8b759242fb2a23789b","size":344897,"type":"file"},{"mode":"100644","path":"MANIFEST.in","sha256":"1ae8690eeaecd41700aaa429a0894b92cc005b2cd73871c9a432db5e0f8bdf90","size":782,"type":"file"},{"mode":"100644","path":"README.md","sha256":"eedf755461c96c94ebbc8abe33fe7eb80e7d7c8fe42d661e18c532e580c34e01","size":59827,"type":"file"},{"mode":"100644","path":"TASKS.md","sha256":"f28ad6f105a8785ddc6b799d137dad3a8a26067081752b67d821a097c3654e97","size":227740,"type":"file"},{"mode":"100644","path":"TODO.md","sha256":"542a607ef041be1b3614b8a333bfe9828db744423baaa94d0844c809a8d173cb","size":9591,"type":"file"},{"mode":"100644","path":"ci/platforms.json","sha256":"400ccf648d8726b72d637a959ed4924cd2b18becee83c310b56e1f1083458213","size":465,"type":"file"},{"mode":"100644","path":"docs/ARCHITECTURE.md","sha256":"dddb8d1c923b77b1e28286fa41401914e34b69247ca74ab83d489871cff23fbe","size":47337,"type":"file"},{"mode":"100644","path":"docs/BACKLOG.md","sha256":"4e2925631a15f319d897a01b2db48634763384f441f0c49a7e953147528bf91f","size":13415,"type":"file"},{"mode":"100644","path":"docs/BATCHES.md","sha256":"4a70df0c8b17299a9f9ee7c4f4951c905130f72e0f436d802ae13e3891e71436","size":6503,"type":"file"},{"mode":"100644","path":"docs/CAPTURE.md","sha256":"8c43325c89cb0e272fa98c6885ef0ea53db740bbe96d796804832cfa16d2b705","size":9901,"type":"file"},{"mode":"100644","path":"docs/CLI-CONTRACT.md","sha256":"9cc1a14ff43b7b2bb3dd95c2e27e71586bfcf815fc64786d18b0667deffc0ddb","size":39804,"type":"file"},{"mode":"100644","path":"docs/DEFAULTS.md","sha256":"7874f44e18baea9697fcff8ee526169665eccd39d4d3816a1f158c31c8c7ab38","size":2015,"type":"file"},{"mode":"100644","path":"docs/DISCOVERY.md","sha256":"46d4a31a5e0c5b27cb7d92f4322f9a75f2a5122b253ab1c66e2c8ee20f773279","size":9955,"type":"file"},{"mode":"100644","path":"docs/EXISTING-PROJECTS.md","sha256":"6afb739ec13027e063151ffdd996ce8b11ba5bd9946e7e7ac39eebde9c84f2fc","size":3194,"type":"file"},{"mode":"100644","path":"docs/FORMAT.md","sha256":"68fe9ddecfd50044a852af89bf1697221b3b151429c57e25d9907b6c7018daf5","size":21190,"type":"file"},{"mode":"100644","path":"docs/HARDENING-017.md","sha256":"469578e545394581e2684acbae534a5d3ef3a4904f6d225a46b1ffe782597589","size":6220,"type":"file"},{"mode":"100644","path":"docs/HARDENING.md","sha256":"4877c1372241d77abb782e690cb4ed51b2e110202d14611ffacf13873593650e","size":6765,"type":"file"},{"mode":"100644","path":"docs/HIERARCHY.md","sha256":"ebcfdebf2b25503d1789bbaeafa1af22999138e9c5cc977ea1c12c7fb4eb6756","size":11223,"type":"file"},{"mode":"100644","path":"docs/JOURNAL.md","sha256":"ac79788eea2566fad593b57934ce0b30151c27583dbf177db95d61f5b103b800","size":9129,"type":"file"},{"mode":"100644","path":"docs/LABELS.md","sha256":"6cf7a3bffb53386dd47da4b7c244ba9ed74dd3afd471cef85e085d45d4f05a30","size":7732,"type":"file"},{"mode":"100644","path":"docs/LIFECYCLE.md","sha256":"8e585baa8d9e81669038316d57d35bea9c543ad53c0c2cb7aeb0c3d0977ebe99","size":10408,"type":"file"},{"mode":"100644","path":"docs/MIGRATION.md","sha256":"ebdc2e2058ba14c78e78ff92c74d08c9b83f54523638ba1c4d237cb4eab18abf","size":5015,"type":"file"},{"mode":"100644","path":"docs/MODEL-ACCEPTANCE.md","sha256":"05ec43bcdb05b5217efbc012771028c074215d77e3b54ab542c4d1db0897e1fa","size":7495,"type":"file"},{"mode":"100644","path":"docs/MODEL-AUTHORING.md","sha256":"6618439194d63334e1be057bbc33d93886cfe3d574cb778a2d50cadadb36870d","size":6508,"type":"file"},{"mode":"100644","path":"docs/MODEL-CHECKS.md","sha256":"ee31fddb7e60d2119e5a6cd09eb45fae5af234874943e29efbf16109846de6e4","size":11195,"type":"file"},{"mode":"100644","path":"docs/MODEL-CLI-ACCEPTANCE.md","sha256":"f39e680d1b36f049b4d523ad7ee2c45237e16cc0fc3a04676ac018530a0fc73d","size":10133,"type":"file"},{"mode":"100644","path":"docs/MODEL-CLI-QUALIFICATION.md","sha256":"2baf4eaf0585577d2973801b6d96fb2d32b26b93c1c352d565d88d8cee5fe9bd","size":8200,"type":"file"},{"mode":"100644","path":"docs/MODEL-DESCRIBE.md","sha256":"894a066ab39573fb4c76b289c21560c3b94481c31438e930130e8c64db993ece","size":7183,"type":"file"},{"mode":"100644","path":"docs/MODEL-EXECUTOR-CONTRACT.md","sha256":"f83c85c7c61dbf68974e452d6afcefbddf768601bbe23abacd27872a8ed1b559","size":10335,"type":"file"},{"mode":"100644","path":"docs/MODEL-INSPECTION.md","sha256":"8737944bee42fcf78783b274775d98ee5fadbef1f1a1fa9d38539cfbcdaebc41","size":10565,"type":"file"},{"mode":"100644","path":"docs/MODEL-LIFECYCLE.md","sha256":"ca26df490768d406ba243cad406bc081b20005ee411da10f0f3505b599162c61","size":8333,"type":"file"},{"mode":"100644","path":"docs/MODEL-OVERRIDES-PLAN.md","sha256":"b25ecc24f9f77b6f663083900211e8989acd79a2e5312893598462aaea8e1d83","size":33858,"type":"file"},{"mode":"100644","path":"docs/MODEL-OVERRIDES.md","sha256":"13d9e5e6fe7188b8b6d08921f68d1fdc9fc21ce9d1c5bc8909d2f9ee95ebbe98","size":15249,"type":"file"},{"mode":"100644","path":"docs/MODEL-PRESENTATION.md","sha256":"5fd830e41658a17e178769f365377a6b58d26d03e6ad3a47ae9b866b7960a6bc","size":9979,"type":"file"},{"mode":"100644","path":"docs/MODEL-PUBLICATION.md","sha256":"dc850ad5fa23fe2999233a1063b331596ba7a472fb60c69a5089389a62c3528a","size":8508,"type":"file"},{"mode":"100644","path":"docs/MODEL-QUALIFICATION.md","sha256":"6e3aa3e7eb7dc304118ade8bd8e31694149337087e4f9b5a9857aa186d01857e","size":8943,"type":"file"},{"mode":"100644","path":"docs/MODEL-RESOLVED-INSPECTION.md","sha256":"82c3101d8bffe2f4b134fcfa862c5d9f0eaada865bf670c2e02216a732e951c6","size":10119,"type":"file"},{"mode":"100644","path":"docs/MODEL-STALE-PUBLICATION.md","sha256":"a38078da410d4487cef9e32fabbd095dde84653672497f938570448dfa370077","size":7806,"type":"file"},{"mode":"100644","path":"docs/MODEL-UNITS.md","sha256":"1819237e42650b00cae1b03f163121b29d3c02cfe37db33b163518760fe20cab","size":8424,"type":"file"},{"mode":"100644","path":"docs/MODEL-VALIDATION.md","sha256":"c2f73a78e9185445505e806f565581830ec1f3321b4f47e23a93a8d7e29da04e","size":8606,"type":"file"},{"mode":"100644","path":"docs/NATIVE-WORKFLOW.md","sha256":"6b18d27427937bc12022086e839b565375c50b772a9b1589d04115aa5acead04","size":10498,"type":"file"},{"mode":"100644","path":"docs/NOTES.md","sha256":"69594ca8718472ece8891d73257cf5198fd31ff3376c184490ae2997d0222dd7","size":6694,"type":"file"},{"mode":"100644","path":"docs/PARENT-AUDIT-0201.md","sha256":"8fb458d108e5e8f5babdb689b59f10f459465c5f63d244555c660d2eaf4cc44e","size":5562,"type":"file"},{"mode":"100644","path":"docs/PLANNING-DISPOSITION-CLI.md","sha256":"dfd6730f950c3115aff83a9f5ed28d691656dd32ab31fda98185cde3694b6c9a","size":12594,"type":"file"},{"mode":"100644","path":"docs/PLANNING-DISPOSITION-NATIVE.md","sha256":"c81bf9bf82c557b38930a2d88fb078a3a9ff6c03297a480fed1834aff9139cba","size":5552,"type":"file"},{"mode":"100644","path":"docs/PLANNING-DISPOSITION-STORAGE.md","sha256":"a52149a69ded8924602b24a7959bd461adf82870da72ab2934066c0fd40feb34","size":10636,"type":"file"},{"mode":"100644","path":"docs/PLANNING-DISPOSITIONS.md","sha256":"19586156873fdeeaf6fea3b557d1d02af7edecd626736efd89305bfa5e5092c9","size":17363,"type":"file"},{"mode":"100644","path":"docs/PLANNING-FOUNDATIONS-ACCEPTANCE.md","sha256":"53139ce6ce02cfb33b57592c4dad0ed18139c697a795d55674fba66c0d99a02b","size":9770,"type":"file"},{"mode":"100644","path":"docs/PLANNING-FOUNDATIONS-QUALIFICATION.md","sha256":"7947acdd5817c16ac891a628e4b380ae2471cfecdfa4a9789b804269eb33a43e","size":9374,"type":"file"},{"mode":"100644","path":"docs/PLANNING-INSPECTIONS.md","sha256":"ffe3d9b6236add4ae8eec27bfbd694dbba698ff5cfb338a7eec9e57fc510abc4","size":12427,"type":"file"},{"mode":"100644","path":"docs/PLANNING-LIFECYCLE-PLAN.md","sha256":"b2911aded5fead4728f4c4e70b4337447d2605540c5d228a2b36fbf433c7295b","size":9093,"type":"file"},{"mode":"100644","path":"docs/PLANNING-SCHEDULING.md","sha256":"d93889ff2430f21d606182c69f8cc1cb81985d0c027a3656180816c1a99d2a18","size":8534,"type":"file"},{"mode":"100644","path":"docs/PLANNING-TRANSITIONS.md","sha256":"92634f15c42a4f9c01655a2a75a24059e679351bdc6e4b19d1b23a5220012582","size":9746,"type":"file"},{"mode":"100644","path":"docs/PLATFORMS.md","sha256":"77b98c5186d7cad780884ee387db53c1fec1b159166061407d46811a3bfd492d","size":5192,"type":"file"},{"mode":"100644","path":"docs/PREVIEWS.md","sha256":"fdda68d97518985ca2c502b199cf518ff38c1769e82ee0f77771df92b8676bdc","size":4491,"type":"file"},{"mode":"100644","path":"docs/PRODUCT.md","sha256":"8e71468a4611a8e95863360f6b2a8ef349da57a242c017885fe0bfd736daf47d","size":11282,"type":"file"},{"mode":"100644","path":"docs/PROVENANCE.md","sha256":"68c1807b9f2e4c059adcbb27919ced84ce65eab0c39da86d9a71af2286f42ef3","size":2271,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-ADMINISTRATION.md","sha256":"fa14f1f967c4def16214540d4801088a37f4383b9be7cc752e0b06025dca7e8e","size":14117,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-API.md","sha256":"43d42c4cdccfdb26abf218521f6369d688253c10bf7f6937a629d0e5991c8d80","size":14777,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-CLAUDE-GRAMMAR.md","sha256":"0167f21196258f9d0b3b82b421ea0b68787ec8292aa26995910dcc7d6e1c4dd5","size":17494,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-CODEX-ACCEPTANCE.md","sha256":"0db987bac1a3d1095ea0373fd9ecb91c79bb1694554fde26b91395182dd2d371","size":7579,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-CODEX-GRAMMAR.md","sha256":"f39565c790e876dab174bb55c8af6033630ae1d1df37a97c9e39f36eebb48526","size":16365,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-CODEX-WORKFLOWS.md","sha256":"f461301fbfecaed76f7e91e4535f1eba319263c8258a260368d01cd0ff42af84","size":11726,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-CODEX.md","sha256":"712a557a82ad5f9a35c9af22c34783abfbcb6f4b6e71761b8427af39dfc7c698","size":6563,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-CONFIGURATION.md","sha256":"6386d3ede5298adff3373e8399e354887177a4c4c7af19405f4307a95d52eec5","size":15495,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-CONFORMANCE.md","sha256":"7932b045c80964bcbc61cd9a7972ed79caa9fdef16e3e5506a3869aa77b0b31e","size":12698,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-DISCOVERY-ACCEPTANCE.md","sha256":"9d33e86d764eb14c67c1a49b5e0bdb3abbbbe533f49d1c21370b1cb2981a4be7","size":7024,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-DISCOVERY-QUALIFICATION.md","sha256":"9e34ed4d189b2ce0cf35d1157123946584bef40fd9fb20f3b739ad791916aaac","size":9904,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-DISCOVERY.md","sha256":"92a660d1fb4de3287eaa156eef0d64c2f4324dc01c8aed2f0fa7661258769d01","size":11314,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-ENTRY-POINTS.md","sha256":"4e9c08eb382eb957ec4306777663ebaebccf3dea7b475bcda384dcf058797dcf","size":12903,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-FILE-LOCATIONS.md","sha256":"7a5c8640f59b06aab039b3d424e35836b94d319df5b0177338e382decb60f1e5","size":10824,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-INVOCATIONS.md","sha256":"11ae5bf22e2e028d04ad5fa5a3b2e13d7996f3f4679e29d73e86337ef12acb44","size":11056,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-LIMITS.md","sha256":"0f4c5943f02c7bd04c64132563efb843612d029e68aab89d034dc41b2d1c9492","size":11260,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-REGISTRY.md","sha256":"6c6dba895a0b0d01765db7c0226668102d7d5e42669353841a0c212f1d0c267b","size":12842,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-RESOLUTION.md","sha256":"d30bf860fb2e080ee447b6090bf218d992197a7e9433c6698bb4b05471fc95ad","size":12898,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-RESULTS.md","sha256":"ba69ef422afc1a882315c3444dfe2a7187d48b3d31cae515ccb1b1d62c89d178","size":15037,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-RUNTIME-ACCEPTANCE.md","sha256":"0219663a9b7eeddc7c89b1f2618d8c3b3c0842e18b6a0e866db1ac653cf152e5","size":11634,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-RUNTIME-QUALIFICATION.md","sha256":"4785b4eb42efbb0f77c3d622eac4c03449249cdfa148f53669943f666ed14788","size":10816,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-TRUST.md","sha256":"70b16f99da70605c0b676c913fc0ce900467188d38196c24d71acfb3d2ba21a7","size":12620,"type":"file"},{"mode":"100644","path":"docs/PROVIDER-WORKERS.md","sha256":"0274bcc46cc8c795bcaa20e833037b5f6cef065405ccbb63c3f523e60ed1ff5a","size":14093,"type":"file"},{"mode":"100644","path":"docs/RELEASING.md","sha256":"7cb721eece40e0ef2957d4196f291826be1bfc3b8f1bc52f723281b3c860cb94","size":5871,"type":"file"},{"mode":"100644","path":"docs/SEQUENCE-MOVE-ACCEPTANCE.md","sha256":"008cb1f190456c77ca02587886445b68a3d3394ed40e312d88ca1946a507bb97","size":7162,"type":"file"},{"mode":"100644","path":"docs/SEQUENCE-MOVE-CLI.md","sha256":"141cb9966f3f9fde6a5e19e21dd4b9fd8803c22d3e820a7855078e4440fbc1dc","size":14476,"type":"file"},{"mode":"100644","path":"docs/SEQUENCE-MOVE-QUALIFICATION.md","sha256":"471b0271c60df1bf40a84f4e82ba1f98c856e4525c71c04db1c261ee1812da8c","size":7122,"type":"file"},{"mode":"100644","path":"docs/SEQUENCE-TRANSFER-COMPOSITION.md","sha256":"e51b5ed48967a00fb5a9e55ee95e5eadbdcf77d6623012cea952f418ef4645b4","size":13245,"type":"file"},{"mode":"100644","path":"docs/SEQUENCE-TRANSFER-ENGINE.md","sha256":"3f197c56928b901f396a02e0008ea1e020d9c69431b07e6b41479f770f77b06d","size":10757,"type":"file"},{"mode":"100644","path":"docs/SEQUENCE-TRANSFER-GRAPH.md","sha256":"f9a96372e33f09f5f16ff4200b496fcc2575c3d85c659ae2df004c46982de68c","size":10776,"type":"file"},{"mode":"100644","path":"docs/SEQUENCE-TRANSFERS.md","sha256":"5f9ae6a77637bfc795fe11191115040cab439e87589dedf935860cf1c6c6181e","size":30353,"type":"file"},{"mode":"100644","path":"docs/SEQUENCES.md","sha256":"d36b3c280260e801c7a0da6fd97e8456634d10d18648113a517db5e0de5b03b5","size":10505,"type":"file"},{"mode":"100644","path":"docs/SHELL-COMPLETION.md","sha256":"3c6cc84527ac7727f9ac7a74aa62a554bd980a6012e8ed799ef9eb16dee26f10","size":5355,"type":"file"},{"mode":"100644","path":"docs/TESTING.md","sha256":"dde24c3c0511403a1ea6e5679470f322886f60089f7d350725f4ae9e6d2f15f5","size":61579,"type":"file"},{"mode":"100644","path":"docs/UNPLANNED-ACCEPTANCE.md","sha256":"141d53017b7b4d4fa88b25e1bc85e7369ee73d13f4029460904a3a89b646bdc7","size":7924,"type":"file"},{"mode":"100644","path":"docs/UNPLANNED-CAPTURE.md","sha256":"7ba97d9750e97fcc340b5b78e3c7f0589e2ae96c9f2333f4a3e9b024ecd65402","size":9810,"type":"file"},{"mode":"100644","path":"docs/UNPLANNED-COMMITMENTS.md","sha256":"e2aa3be82eb9fb5f85693e5d67c5b38a3b840d3cfa95b41406c7382917556778","size":9405,"type":"file"},{"mode":"100644","path":"docs/UNPLANNED-LIFECYCLE.md","sha256":"a2cd7946d0c2f119ded58bbbe59d286b947655f86ec10540f0cb2f59b240b35f","size":9977,"type":"file"},{"mode":"100644","path":"docs/UNPLANNED-QUALIFICATION.md","sha256":"2ccc27d91572145f13574d1a690dc958492e3a8673efde65db52a9b0191a0e62","size":7377,"type":"file"},{"mode":"100644","path":"docs/UNPLANNED-REVIEW.md","sha256":"435706a13b98d9d6709741af1dc88e801eadecaccedab0678569766d2654358c","size":9263,"type":"file"},{"mode":"100644","path":"docs/WAITING.md","sha256":"3a75e1394a2cd46434035f19ff60956956ab6dd34793038c3e575e592c6ac7b6","size":8573,"type":"file"},{"mode":"100755","path":"docs/examples/maintainer.sh","sha256":"7805c9a3bfe3e90a929af46a18afbc0bcefb0cc116a14fdf2cf2396b576ba968","size":1351,"type":"file"},{"mode":"100755","path":"docs/examples/newcomer.sh","sha256":"cd1e34ce4b9e6d56bb698af4025ba0ffc7d38aef7b1b6e62f65121fa7d892c2f","size":708,"type":"file"},{"mode":"100644","path":"docs/examples/providers/entry-point/MANIFEST.in","sha256":"563927151d09180017e87908cbf1e09eb97b5c57d39a2d124c06820d5e9068ce","size":30,"type":"file"},{"mode":"100644","path":"docs/examples/providers/entry-point/README.md","sha256":"e9b93ebdc3910fc8f7ada28989102071ff46636bd862e4f6928c5985d0b9b2cc","size":1533,"type":"file"},{"mode":"100644","path":"docs/examples/providers/entry-point/corpus.json","sha256":"1df944235baa6ecf39c3623b778f0c4bec7854661e4dab816675cf27d5b411be","size":8733,"type":"file"},{"mode":"100644","path":"docs/examples/providers/entry-point/pyproject.toml","sha256":"38175663b4014929c38da107f97dd84757d75a951531028d00450bc49d7fc9cd","size":498,"type":"file"},{"mode":"100644","path":"docs/examples/providers/entry-point/src/qt_demo_json/__init__.py","sha256":"a15f32b33b176597d93aafa48b53c2801aa9e04fe44ff75ac67def3503d2563e","size":2606,"type":"file"},{"mode":"100644","path":"docs/examples/providers/entry-point/src/qt_demo_json/demo_json.provider.json","sha256":"983a4c1015c94f2dcf474fd5bbb673efb4c2ba0d5dd274e661d7ca9eecd13c87","size":61,"type":"file"},{"mode":"100644","path":"docs/examples/providers/entry-point/src/qt_demo_json/profiles.py","sha256":"2c428e6d7c022dc7670988ee24592bbc00d8180129bf9be98a6a27148ba2630f","size":210,"type":"file"},{"mode":"100644","path":"docs/examples/providers/file/corpus.json","sha256":"7e6897695d39778cc4dccfa7e3212d78281fd2e89420b0f5ae88885209890060","size":6848,"type":"file"},{"mode":"100644","path":"docs/examples/providers/file/demo_tokens.py","sha256":"3d9c92da944c6e1ca9cb3e527518657ecb3a706b690892d395286e9a7f522693","size":1368,"type":"file"},{"mode":"100644","path":"pyproject.toml","sha256":"2d6f7fe915d837ba4728bbd16073bb3477c029d9283513409974ee8f89487924","size":842,"type":"file"},{"mode":"100755","path":"queuetie","sha256":"03b6233511831e44bb16debd3dc5d0a31138aad3ee6bb6a983100cb5c9d34ea4","size":665,"type":"file"},{"mode":"100644","path":"queuetie.toml","sha256":"a2a3ed6e375a79457f42b3e277b5505ac27b65683f83c077db57d23e03c55fd1","size":160,"type":"file"},{"mode":"100644","path":"requirements-dev.txt","sha256":"b4ab092239286f5b1c935d0276018d454b5577e7cfe1098d47903e86870db454","size":177,"type":"file"},{"mode":"100644","path":"requirements.txt","sha256":"830b890ba7e216cee02931edb278e9c3ce106a7ca30806ce58b038c722a0ad6e","size":147,"type":"file"},{"mode":"100644","path":"scripts/backlog-seed.json","sha256":"1ba9c75405a8081ad8058e33b62079f51a9e35969811616e15a30ef2a0101620","size":79263,"type":"file"},{"mode":"100755","path":"scripts/benchmark_hierarchy.py","sha256":"9910cbadb54843944b2ed3eba67e53c889e73e5f8c795f37ac5332b36df50491","size":5681,"type":"file"},{"mode":"100644","path":"scripts/bootstrap.py","sha256":"b1e0e29fa2586a1382b4687eff1517a1d0c0e353046ff27eaf87a36a970fbb05","size":3752,"type":"file"},{"mode":"100755","path":"scripts/build_bundle.py","sha256":"21f073a4219cf741492ad3850d3a8916ef2c2d888b8d5a1b55044e5093d0fdbb","size":4987,"type":"file"},{"mode":"100644","path":"scripts/check_planning_foundations.py","sha256":"454374df05038d8cea97170b81092084f564f24a87b48593be388d30802ca67b","size":17492,"type":"file"},{"mode":"100644","path":"scripts/check_sequence_moves.py","sha256":"882e053c8937538622662014ace30196f9e989b3c20bb5cf2e16ffd827186b18","size":10080,"type":"file"},{"mode":"100644","path":"scripts/check_unplanned_intake.py","sha256":"d2bc98d52781dfd7a12baeeef60724ff4b2ed5733870551076ca9832511982ef","size":13119,"type":"file"},{"mode":"100644","path":"scripts/release_support.py","sha256":"21292fa127fc2917fb73bd2e11689e8c66509f3fc62ce22b6b1bdb42d2ce201a","size":6997,"type":"file"},{"mode":"100644","path":"scripts/run_qualification.py","sha256":"3ce00cfcfd584bc048d3d5d7967adff2bf0118a06fb0450475a87bcbe60fcec6","size":7618,"type":"file"},{"mode":"100644","path":"scripts/seed_backlog.py","sha256":"7a601c57131e2da9b7c83587746c10b940409635e0331a60b096eda2260a2712","size":4444,"type":"file"},{"mode":"100644","path":"scripts/test.py","sha256":"c27005205db50cbe8c768fac62c22d95b803cea49a7e998406a7aafce3413299","size":5471,"type":"file"},{"mode":"100755","path":"scripts/verify_bundle.py","sha256":"1ecb5d5d5a80985972a0af7cad8b4870c8f9ff988d97864f350936f98d188711","size":10076,"type":"file"},{"mode":"100755","path":"scripts/verify_codex_provider.py","sha256":"9c66de3f72d7b30baf6608a2b682efb971177bf8de022f740a9cd006e31b5f64","size":4566,"type":"file"},{"mode":"100755","path":"scripts/verify_model_cli.py","sha256":"366da04ebbe35dc07c0c59aa4050a005875f7d454ae2c72c00a9e056e7d0452f","size":15087,"type":"file"},{"mode":"100755","path":"scripts/verify_model_metadata.py","sha256":"c609f806ebe2a4d2b4e1dd3672a658a3aeb61bcee2ba7437db02de9bbe83b34f","size":11449,"type":"file"},{"mode":"100755","path":"scripts/verify_platform.py","sha256":"eebde2618ccf99c9bc51ba3ccc8b621fd102696669261fb8d77ba8f80443d48b","size":9998,"type":"file"},{"mode":"100755","path":"scripts/verify_provider_discovery.py","sha256":"77d6dbe82e7b19da2469d53dd642ff9338b80904eabb2811cf2a6032200a3d4b","size":12250,"type":"file"},{"mode":"100644","path":"scripts/verify_provider_runtime.py","sha256":"d544d90429280eb2ac0822d802d24fb913833c080116823a5b83f6b6d16666cc","size":8072,"type":"file"},{"mode":"100755","path":"scripts/verify_unplanned_intake.py","sha256":"1ebe1afa59edbc5958688248dca0b154d4a4eb2a41a6621c79574d5b03a41acd","size":3705,"type":"file"},{"mode":"100644","path":"src/queuetie/__init__.py","sha256":"a3d76d533d7a291bf4209a3f4da833c1cbd54e4c64c8c40f295b6a50f01e84ac","size":326,"type":"file"},{"mode":"100644","path":"src/queuetie/__main__.py","sha256":"935a1c1166b0c1ea35a82256345000bf2c73ded718d77773bc27a71ecce28f7d","size":48,"type":"file"},{"mode":"100644","path":"src/queuetie/_provider_fs.py","sha256":"453bbad29ecac320360dd27c837a4a0680a28dccf803e13d0f9dc44139e07a8c","size":5119,"type":"file"},{"mode":"100644","path":"src/queuetie/allocation.py","sha256":"71c6d5ef82c9877399bdad41ae838a1daf37a52bfdd237349c3183a339394d13","size":2266,"type":"file"},{"mode":"100644","path":"src/queuetie/authoring.py","sha256":"01bc93d809e0cab8995f4bd1bb6c177aed86f63f3f800be2cb7e72b8a776e815","size":11889,"type":"file"},{"mode":"100644","path":"src/queuetie/catalogue.py","sha256":"124712a91a53c6bca744af5f2bb45ff406bbc132387f75f8fb5cd30fba46d7b3","size":9914,"type":"file"},{"mode":"100644","path":"src/queuetie/cli.py","sha256":"97380c89e28ae0696570373fdc40ab1705c21ed79b5e18fcf7ff45a0c1389f9c","size":80671,"type":"file"},{"mode":"100644","path":"src/queuetie/clock.py","sha256":"e82b24cae5915843ef9b242cb5f25332e6dea2044a7d5cebc61aa37593622990","size":371,"type":"file"},{"mode":"100644","path":"src/queuetie/commitments.py","sha256":"509c47aaccadc1f5d5e05123d415b5cb8982c9d9d2cd442989da6f6a1402bbe6","size":13162,"type":"file"},{"mode":"100644","path":"src/queuetie/comparison.py","sha256":"f6bd65547e1955f1ecd0c4a97b5e2df34f82559cf486668ba07e26578fa0a11f","size":6333,"type":"file"},{"mode":"100644","path":"src/queuetie/completion.py","sha256":"b58b3123537df19173c44bc9761886a19effe14f79dfaec1d5bd93a39ef6cdfa","size":12878,"type":"file"},{"mode":"100644","path":"src/queuetie/completion_state.py","sha256":"fd15e458f5f1d130544b4eaf86b104725d56ea6c09471e87f56afc7816d76b4b","size":4903,"type":"file"},{"mode":"100644","path":"src/queuetie/config.py","sha256":"ee284c0ed4449a097d89568caf8340b9e135912291e08b09575eaaec91b5182c","size":8501,"type":"file"},{"mode":"100644","path":"src/queuetie/configuration_schema.py","sha256":"5c3d71f428a0a1e8f6695174a1384e424b9218bf29990aeb058b160a27988e98","size":10070,"type":"file"},{"mode":"100644","path":"src/queuetie/contract.py","sha256":"f6def934992d6c3faa8e4ee728a029d5af9e1ecb1a9b2b136b3a666d2afa75f5","size":4007,"type":"file"},{"mode":"100644","path":"src/queuetie/deferrals.py","sha256":"33eb510d0043a23d44d3b55f507c7d27653b1fdcc13309358af38d98e02a25b4","size":11441,"type":"file"},{"mode":"100644","path":"src/queuetie/dependencies.py","sha256":"fb5c90d1ac89f87bde84b93f21a8b910172ffda06335da163a01f9163121fcdc","size":6880,"type":"file"},{"mode":"100644","path":"src/queuetie/disposition_inspection.py","sha256":"35b23bc4d22eca187739ac02c612efbee6b568b4ed38acc0905f58cd23b49539","size":4415,"type":"file"},{"mode":"100644","path":"src/queuetie/disposition_operations.py","sha256":"00ce582b9ba358337dba30f1a6d1a72747211c7b2d142456a5b3a6f2318f0ed7","size":27508,"type":"file"},{"mode":"100644","path":"src/queuetie/disposition_state.py","sha256":"36258da785dcac19ac2a8de9c2e177c43f5116ff00bc3422fff26b5409559960","size":38972,"type":"file"},{"mode":"100644","path":"src/queuetie/disposition_transitions.py","sha256":"0bab1358b4d9cab348448f50668e77b37c21168b516fd956b47bc0f42b51780a","size":23679,"type":"file"},{"mode":"100644","path":"src/queuetie/dispositions.py","sha256":"1d77e8de1b4762228a142befcb226647ca0da33aabb1c6c9b00836aac7986f84","size":692,"type":"file"},{"mode":"100644","path":"src/queuetie/errors.py","sha256":"935798bd936f6b030d99c6dafa7a2f37bf7c7ff12aa8c732fcb45d52465f4e60","size":1189,"type":"file"},{"mode":"100644","path":"src/queuetie/evidence.py","sha256":"fbe9be7ddb53a731e80e595d4b13e43550bab5272923a798421ee00c2791e809","size":2294,"type":"file"},{"mode":"100644","path":"src/queuetie/execution_limits.py","sha256":"c865eb9ab6c1886860ddbfe63344fd88c9aad84728d46cb45e0832f5dc2c084c","size":3781,"type":"file"},{"mode":"100644","path":"src/queuetie/hierarchy.py","sha256":"94d78db0449b675bda1bfdad075ec36b9e9251737b3792583a46d3fbf8092c6e","size":4949,"type":"file"},{"mode":"100644","path":"src/queuetie/history.py","sha256":"d57b1f4390f4050ef9931661d15e51c5ddc865262005c31fefc34826a55b4ca5","size":1380,"type":"file"},{"mode":"100644","path":"src/queuetie/identities.py","sha256":"95dacab72f2370baaf79c4357e35631a3e9768664bb4cb710742571fdd0da3ba","size":1151,"type":"file"},{"mode":"100644","path":"src/queuetie/impact.py","sha256":"dabc5078b09d3d3c9103ff86aacd8d6a3621a8c2d4c0d33b03af3fea2d5f15cd","size":4525,"type":"file"},{"mode":"100644","path":"src/queuetie/inventory.py","sha256":"9d66bb5fdd681e4789bbfda752ba1bda2016c1d7162c41ba03424c3ea4a3e4a6","size":11291,"type":"file"},{"mode":"100644","path":"src/queuetie/journal.py","sha256":"9f48028aa168c6af7f4b071c1d6b2ae30159598772d5798f427ad85d4fcd7239","size":8573,"type":"file"},{"mode":"100644","path":"src/queuetie/labels.py","sha256":"38054289f6dffff8e95a9a75f28b53a80cb1f98f880430f54391788bd6d5f5a7","size":1288,"type":"file"},{"mode":"100644","path":"src/queuetie/lifecycle.py","sha256":"d94e5328a5774b6995a9e813d467330081efcb6eb294f1bde913fc4b53326b90","size":14016,"type":"file"},{"mode":"100644","path":"src/queuetie/lifecycle_state.py","sha256":"60762f84489086bbdd83834738a8a60a110713e8a02bf9e417496e7c98b48532","size":9071,"type":"file"},{"mode":"100644","path":"src/queuetie/model_authoring.py","sha256":"15eb44df06f0a385431e4d9a32a3e2671284584c4417d7db44b4c2430614f99b","size":3862,"type":"file"},{"mode":"100644","path":"src/queuetie/model_checks.py","sha256":"737f2ad8faef5153b31bca3b304e1b05b25dd0eac400bde1ad8e592942003b0e","size":7601,"type":"file"},{"mode":"100644","path":"src/queuetie/model_describe.py","sha256":"cf19fb2867ab907c36375322631c9b26ed0fea4fa67940cb433c0124ebbb0856","size":4943,"type":"file"},{"mode":"100644","path":"src/queuetie/model_inspection.py","sha256":"86d8cc8a7871b7791d9a1b363698b2a1e0246a6a1864eb6b2a200a53cb1dad4c","size":9522,"type":"file"},{"mode":"100644","path":"src/queuetie/model_overrides.py","sha256":"f9dcab94d26030c9db52bcf0b6515c3e77c15f8702e2d8720cb38c6439ce920a","size":2409,"type":"file"},{"mode":"100644","path":"src/queuetie/model_presentation.py","sha256":"b5cf1f9ef36114b380cd7d1a9974ad02b44c4aea9c9d9d8bfde025cb6c9d1e31","size":4985,"type":"file"},{"mode":"100644","path":"src/queuetie/model_publication.py","sha256":"afc824a1c3ebea1d87b398bbc7b58cc4593a605d3f0d46c8ce1710cc75091f3c","size":6643,"type":"file"},{"mode":"100644","path":"src/queuetie/model_units.py","sha256":"dd2fffce79d33d58b41be7b3df6ed7c0dd15d2e67222e7f00db24127a7d8209c","size":2355,"type":"file"},{"mode":"100644","path":"src/queuetie/model_validation.py","sha256":"ec7b5d9c1b6af37c188382cc52068aef2773f8add698c2daee0935a766070865","size":7333,"type":"file"},{"mode":"100644","path":"src/queuetie/moves.py","sha256":"e5918509ea80d5a760648cf03b937132e1daa121a200ed55435775258e100427","size":9522,"type":"file"},{"mode":"100644","path":"src/queuetie/notes.py","sha256":"e43aa00038b86a7b698c382e708fd0641227f8d25bbb44487827c864977ef7e8","size":11265,"type":"file"},{"mode":"100644","path":"src/queuetie/operations.py","sha256":"f91b2507d6bdd2693c17669b9060050660eda894f77c2f13f1e4b2bc80ee0965","size":41930,"type":"file"},{"mode":"100644","path":"src/queuetie/planning.py","sha256":"e467fa74a375aaf150d1d832fcba6f589524d18b317ad517ee681c3d10953de3","size":6423,"type":"file"},{"mode":"100644","path":"src/queuetie/preview.py","sha256":"656f762989d7d8cfcd9c361049da395483ef990ec9cbe4f5e216b4c999eeffbb","size":4301,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_admin.py","sha256":"0317e559626ecf3326f01c531e76c0684beaaf7761d0278758a3fe00de229182","size":21032,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_api.py","sha256":"d0ab1288315155b052422d1b1da9a33cb19b90e8d48c3ba0a523aaf2f7c9f121","size":3541,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_artifact_loader.py","sha256":"29867fa77f300f7d0a710a7e2883893e32522a2bcda597e8b4f75ccd531515c4","size":3341,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_artifacts.py","sha256":"5713d6c6f837ed6b78f00deca549b35ea6bc7d69462146368cb31b212d61c99b","size":14175,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_authorization.py","sha256":"ae87fe3ebf045505fd43cace326378f107dff40386f229972fcb5e278cfadfda","size":4989,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_completion.py","sha256":"c8c0cdc17dadd464d405b4a0be7b12349e69ef3622d794a4090fd6f2fdc1b9b0","size":3331,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_configuration.py","sha256":"73c6cfbb3e0d9797a617a1ccb0504e038ada729f939426aa799ab979fea2ef4a","size":19452,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_conformance.py","sha256":"73f41738a9ff2066a863722a964d3adce90be908de5711d9a34be14086cacfd8","size":15603,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_contract.py","sha256":"f75443be94b241a7213e611634d75e00000603909cfc4f058ecf1f8fdcd2f5bf","size":7784,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_discovery.py","sha256":"5930eede0a769fad9ab4983d34124d88e7b0b3f6073ecb39005ec25c1ff56325","size":24297,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_entry_points.py","sha256":"cb82ee6204e6013e28a90fde6d443434ff752315ddc000ebb28483b15995e219","size":22520,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_inspection.py","sha256":"eccc58007c8363b64d7c527fbcee70ab56ea40c096c4c0f0f7b405048be549ef","size":4345,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_invocation.py","sha256":"c623ce1ac922b46b80ec04cb12830971c7d926be0d833693f65c7f6d4e2cbf08","size":12373,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_json.py","sha256":"bc0b05624df9a58ac09ee0e22009aa8d38f0d73fc18f543b0414c6bdaf55f137","size":652,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_limits.py","sha256":"8c64028e4d91eefd5c7102f6866ca15ca2c1c9d33e6a1a8511557d49a29eb61a","size":756,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_plugins/__init__.py","sha256":"82659d535dd34d5c706059da011474d68930a9bfb6bb0c04abfd9d594a48a34d","size":530,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_plugins/codex.provider.json","sha256":"62837a08e5c347c7a2870952119f20123921cdcc393da2f71c077253c955b105","size":152,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_plugins/codex.py","sha256":"ea5923b71f1f2716ddac3aa6f7d5e5f06acb2587ed7e3d17dd70a62a088658e0","size":12568,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_plugins/codex_data/capabilities.json","sha256":"3c0190c7d56a32c3f15c9b320113e77ae46dfb708b11e6724dd04238ec675b55","size":3930,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_plugins/codex_data/description-schema.json","sha256":"1cf2edf97b0b668717f94bd9b6510b8ad18da33598e6014f1f7ad3b82c02aa0d","size":4255,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_plugins/codex_data/sources.json","sha256":"f96fd5cbaa74cdc22a5e04f2a862867609c1780b63522b2c30b11cd12f8f6dd8","size":7925,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_publication.py","sha256":"d60f46a06b34fc7d410d447b2f5a65ae186913e8b9532d8505147654403b72d4","size":7551,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_registry.py","sha256":"798c1a5a4c1bf7a02c70840a0a3ddaa7070c2acb681919870326fc1510484d87","size":21509,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_resolution.py","sha256":"52434c5c1e94b38d9d21118ff42d23e1bd6bcdb273cb4422578d6867d3f1d645","size":24379,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_results.py","sha256":"b5d73ce8b1fde67f200e5870dae3ae37ffb2410f890c117ddaf500d76a4eb553","size":16454,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_transport.py","sha256":"6df82fd2bd088fa956a88b89d722ca56af4ac9d0ac7be2a053431f025674bac7","size":6742,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_trust.py","sha256":"7c9502bb2b1ace47e12649d1619a08a2a5b17319478edff55fb57972e3dfd46f","size":22023,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_worker.py","sha256":"256f9fec5e4cad855c51be1ab44ae40d68c957ff023214ec8182f7ed82031414","size":24280,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_worker_process.py","sha256":"bd4accadb2b6e57d3190b06d523608c741110c1a35e7bfea001658eaa0400864","size":9963,"type":"file"},{"mode":"100644","path":"src/queuetie/provider_worker_protocol.py","sha256":"20d2f309d28dc63ad9f3be6621cf2fa64cc1bcb4b6d4d2b29f89279a96057ea4","size":9702,"type":"file"},{"mode":"100644","path":"src/queuetie/py.typed","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","size":0,"type":"file"},{"mode":"100644","path":"src/queuetie/removal.py","sha256":"d460a40486253567cf7600359a56be1c0a5d405859162426e6cf5ec3e38b030c","size":14418,"type":"file"},{"mode":"100644","path":"src/queuetie/removal_state.py","sha256":"8d040623f9acc15438c28f3551c87f6b3fcab497455b5a3b6bc6f0c6eecf71fe","size":4909,"type":"file"},{"mode":"100644","path":"src/queuetie/rendering.py","sha256":"ef134305b249d45f37e6c2e0369d9f9c4bcf6f0cc172590b171066e13fd26cc6","size":10494,"type":"file"},{"mode":"100644","path":"src/queuetie/review.py","sha256":"06e2eb99ac4d58b6d689994769d5f0865cebfb63d927a4a2215731c42c6c9130","size":1924,"type":"file"},{"mode":"100644","path":"src/queuetie/selection.py","sha256":"225573793169f55c5327e43b1a68d0ba85731bbc045f2d09a943b2e0efe00962","size":2289,"type":"file"},{"mode":"100644","path":"src/queuetie/sequence_ops.py","sha256":"658d05d68ed56320178fae376e01254fdff91171f930e9d1fdc7082a5f0fb7a7","size":6385,"type":"file"},{"mode":"100644","path":"src/queuetie/sequence_transfer_composition.py","sha256":"b8d8eacd82bfa8d0f1328301a89ada8b9bb46f885074a60c323237782bca0f75","size":5376,"type":"file"},{"mode":"100644","path":"src/queuetie/sequence_transfer_composition_state.py","sha256":"cd0f76aebe726f77562cb11b3c2bb821ef9f41a1a708c190015883e8882e7c62","size":12481,"type":"file"},{"mode":"100644","path":"src/queuetie/sequence_transfer_impact.py","sha256":"6751160b76ce4dd80c158f1aa58f2a0b0f9174cb26dcb7256bf781b769dd94bb","size":11262,"type":"file"},{"mode":"100644","path":"src/queuetie/sequence_transfer_operations.py","sha256":"337c743dd25d3f802a73693c235f9e1dd875e344dd6a1906182855d1cc368413","size":23223,"type":"file"},{"mode":"100644","path":"src/queuetie/sequence_transfer_presentation.py","sha256":"e6736ed64d21acebc4bcadffce19614698191809e71c9d73f480f9e53b12432a","size":2684,"type":"file"},{"mode":"100644","path":"src/queuetie/sequence_transfer_state.py","sha256":"908485e90fb92123bbdc5adc369e2a3669a479bda21297b5c0a9f480ca841726","size":11751,"type":"file"},{"mode":"100644","path":"src/queuetie/sequence_transfers.py","sha256":"98b77716cf2837333432ef5b841411b43188fc62b031158941048b80cf725744","size":16805,"type":"file"},{"mode":"100644","path":"src/queuetie/sequences.py","sha256":"9aeee4b08fc72409f5ea0ad5529e24c11c467d543c9f3615540c6f3f69e77837","size":5009,"type":"file"},{"mode":"100644","path":"src/queuetie/shell/queuetie.bash","sha256":"32a87bb000971dc080f6af27b4aed2fd8ebc0e992f32ba6674b6833807d29f48","size":2896,"type":"file"},{"mode":"100644","path":"src/queuetie/shell_completion.py","sha256":"2aa35310f887082848eb2faa16c80f38d2bd395021d27c1e8141bb3187fa0872","size":22247,"type":"file"},{"mode":"100644","path":"src/queuetie/shell_words.py","sha256":"5b082ed5c70935dd115d4760553db31c48e4f5aa513124eed21e92d9b4464ea7","size":2878,"type":"file"},{"mode":"100644","path":"src/queuetie/snapshots.py","sha256":"9a9d5254ac518f82902c0671ec2ec1d9c09df9d51cb2005af2b81649fbbc5f5e","size":4568,"type":"file"},{"mode":"100644","path":"src/queuetie/storage.py","sha256":"2ed148b97952cb180a4b4afd319393363713120a593ae025aea7a5a593c06e14","size":6720,"type":"file"},{"mode":"100644","path":"src/queuetie/strict_json.py","sha256":"9e788b18cdf0ef662b71abba6a9197ae21e549a6b948155ca4623a23a4dda0f0","size":8603,"type":"file"},{"mode":"100644","path":"src/queuetie/task_history.py","sha256":"c88be9753ea2953e37efb49b2b89279bc1934ccede3748f25f24bd95b2790dc9","size":4561,"type":"file"},{"mode":"100644","path":"src/queuetie/text_input.py","sha256":"3cf9d2f5436fedf72bc1b76c2b502ee9dc3fd64efb67100f14d5eff87cea3669","size":7016,"type":"file"},{"mode":"100644","path":"src/queuetie/tracker.py","sha256":"5c2b729b8980baa28cf9f90ed3d68f005a9fc1cbdc33c4cdf59cea0ea6a8f1a8","size":29192,"type":"file"},{"mode":"100644","path":"src/queuetie/unplanned_creation.py","sha256":"f40bfbaedf72a6c832ed94a5b376efa9cf0224ee6727498e7bfab9d4537e3eb9","size":13199,"type":"file"},{"mode":"100644","path":"src/queuetie/validation.py","sha256":"629208e7b40911bfea060fbd7509e6dbf04f697a774bc06a041c552e5bd581da","size":5602,"type":"file"},{"mode":"100644","path":"src/queuetie/views.py","sha256":"c1782ac41b889c91d75712ad8dacabc1e6f232f155e97b6e21fec0cce7d69c0e","size":15331,"type":"file"},{"mode":"100644","path":"task-policy.json","sha256":"dce26f357441cc743390022d6ce52a2b234571d88aa82fdc9c722910e0d042e7","size":55,"type":"file"},{"mode":"100644","path":"task-state.json","sha256":"d8c00d8d11ee7db54b6ce605974bfdf23df2f2deeecb45ecc655b2b0eb3e5b6f","size":139144,"type":"file"},{"mode":"100644","path":"tests/batch_scenario.py","sha256":"362243f56545f4addac2ca04c14abf6ac1fcebe9b5c8efdd44ff5ed8892db6f1","size":5505,"type":"file"},{"mode":"100644","path":"tests/capture_scenario.py","sha256":"d441d5ce019c7da7a4e13306e4c25d42440d268ad244d1c092966ca8bed38fc9","size":7777,"type":"file"},{"mode":"100644","path":"tests/claude_grammar_contract.py","sha256":"25227d5e074d04b4714eb7f4f6a375c4d78a9b99e3b9aaaff6f7ccf6cbfae8a3","size":16284,"type":"file"},{"mode":"100644","path":"tests/codex_cli_scenario.py","sha256":"d5ff7e37c41c9245935540428553aa314b3153dee153facc9bf09055096b2711","size":26581,"type":"file"},{"mode":"100644","path":"tests/codex_cli_support.py","sha256":"b37c227b72a983b1bee95d2bf5475478d852f058c8b21103f3c0a7cc95771c20","size":9807,"type":"file"},{"mode":"100644","path":"tests/codex_corpus_probe.py","sha256":"0153f73b606337a7096c8f31f954cd1150b7d515de557bc1fc146cdff9cfafca","size":3876,"type":"file"},{"mode":"100644","path":"tests/codex_grammar_contract.py","sha256":"2a25ee9f4b02ac5bc21c92998bee23fc7e0663b539d6b1f9c2789b8d59110367","size":12100,"type":"file"},{"mode":"100644","path":"tests/codex_provider_support.py","sha256":"5c7bc659464c0464f09f30e2e7b5240e56cdbd48537841364a3060b6db5632a0","size":3274,"type":"file"},{"mode":"100644","path":"tests/contract_scenario.py","sha256":"836f3b75c7a58fffe41a805783319ed4f380fd6cd205d628486ccdb8bc9b7742","size":3648,"type":"file"},{"mode":"100644","path":"tests/date_waiting_scenario.py","sha256":"3fc4c3bd52758924b057535f222048d3696ca41c73f2cc27f1efe6f695046f4c","size":5218,"type":"file"},{"mode":"100644","path":"tests/discovery_scenario.py","sha256":"91e357cf9d66766eebcab7b60a930c711b2aaf12abe718c4dfa299818ee3c879","size":6351,"type":"file"},{"mode":"100644","path":"tests/disposition_foundation_scenario.py","sha256":"827dcb0e39579bb0807d3f3e26ca3cbe01a26e3c1d331ea499765d88203619fb","size":21664,"type":"file"},{"mode":"100644","path":"tests/disposition_inspection_scenario.py","sha256":"713520f30651c5bdd06f7e7509d0bd956fca887110763d8aad0c52c002a27464","size":17480,"type":"file"},{"mode":"100644","path":"tests/disposition_scheduling_scenario.py","sha256":"cf1e192402cb41a6e87b91b7c43bc4c4be624b88a554a173967c3a2c5bcfdd71","size":9940,"type":"file"},{"mode":"100644","path":"tests/disposition_storage_scenario.py","sha256":"7cede75a3b94f41dd17840cf95c3831bb5b2711db9beffd9d1e415915fb20e6e","size":6648,"type":"file"},{"mode":"100644","path":"tests/disposition_storage_support.py","sha256":"0768f5f10ad51716e821b8d6ec857317d997fec2919bdc4f6242e98cd6deb584","size":4337,"type":"file"},{"mode":"100644","path":"tests/disposition_transition_scenario.py","sha256":"b27bd9d566f4a6171f36345652ea6c9633092ffd52af43725363bb27c0c33c78","size":8426,"type":"file"},{"mode":"100644","path":"tests/fake_editor.py","sha256":"9575276062456e69294428c27cc28c60a0942db3ac2a46a481d8b38495e501c2","size":1803,"type":"file"},{"mode":"100644","path":"tests/fixtures/model-cli-contract-v1.json","sha256":"07af373640d4a1914112fca82ac036bf4e815187ebd940b6f1dae143aad6f139","size":2673,"type":"file"},{"mode":"100644","path":"tests/fixtures/model_overrides/README.md","sha256":"4ff9806639156bc72897ff30c81fbd7ef0b734be0477a010b7371a2ed91bb429","size":2845,"type":"file"},{"mode":"100644","path":"tests/fixtures/model_overrides/cases.json","sha256":"281675cf5173961a833f0c7f1eaa540271243283b8f9345a464fc8646ab184ca","size":386024,"type":"file"},{"mode":"100644","path":"tests/fixtures/model_overrides/contract.json","sha256":"830a124208a69aa0b960693bf18139d97435c8a3132c1a850ec825a81de37192","size":1123,"type":"file"},{"mode":"100644","path":"tests/fixtures/model_overrides/structural-coverage.json","sha256":"7a829585da876b40d3339148bf81215ea037085c93824caf07d7059775fe211e","size":2740,"type":"file"},{"mode":"100644","path":"tests/fixtures/planning_dispositions/README.md","sha256":"45d02575a58842d66e882940c5e01c22ebd299529a2cd6383cf6a038cd9a788d","size":2884,"type":"file"},{"mode":"100644","path":"tests/fixtures/planning_dispositions/cli.json","sha256":"256f16203fec56f333f0956ab14e36171ba26f86081333ba257b39f14dcb3dd8","size":4021,"type":"file"},{"mode":"100644","path":"tests/fixtures/planning_dispositions/contract.json","sha256":"0f944b3a60ae79ba7efdd9c23e23c86f54f1d6833b4c64ff21b6404d050127bb","size":2810,"type":"file"},{"mode":"100644","path":"tests/fixtures/planning_dispositions/reports.json","sha256":"4f28683bb49f8232b3c4b07edbf122e450a0b74586eaf0609471d9a47a599748","size":22061,"type":"file"},{"mode":"100644","path":"tests/fixtures/planning_dispositions/storage.json","sha256":"b5a1e2aa6a958ce2ce26cc96682a29932b9c5ff34056ec9cf3a0c1efa4e1805b","size":3748,"type":"file"},{"mode":"100644","path":"tests/fixtures/planning_dispositions/transitions.json","sha256":"3904c8712df89d3d1b5b6af79262836d70e206415251893b166df66b09aa2ff7","size":192081,"type":"file"},{"mode":"100644","path":"tests/fixtures/planning_foundations/contract-map.json","sha256":"f67ff6ff1fc02fedf70885023d6b57e1e7315ef68f80080a291565530a87fa2c","size":37800,"type":"file"},{"mode":"100644","path":"tests/fixtures/planning_foundations/mixed.json","sha256":"4d7ffa036f31841bdbd1ec389163c07baa48d18ef1896875043cbfac223211aa","size":3863,"type":"file"},{"mode":"100644","path":"tests/fixtures/plymux/DONE.md","sha256":"2124a0f2c6107a4e64057769e62f9e887f6af5b33118652ab6a564331e8fd3fd","size":574711,"type":"file"},{"mode":"100644","path":"tests/fixtures/plymux/TASKS.md","sha256":"fa4b4efbfb900530a08e4fd213b1d41ced5a9afa495c933d17a99deea7cabbda","size":874311,"type":"file"},{"mode":"100644","path":"tests/fixtures/plymux/TODO.md","sha256":"506bce4f4f9a367ae0bb4dee7883c5fe8873d3b4066a8fc959540a45abe6e260","size":22879,"type":"file"},{"mode":"100644","path":"tests/fixtures/plymux/task-state.json","sha256":"f062aa4182b2633cdbaae87766da2cb5b589af0e033af35f9793cf899a816a6d","size":7642,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_claude/README.md","sha256":"d842a049105093162ea7bff88be491ae1c977c9733f032c28008e85ba61111a1","size":2971,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_claude/capabilities.json","sha256":"124fa358f747dfb686738c0b4d229038c177c03167491eafa7537e0a5993a639","size":12075,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_claude/cases.json","sha256":"3bc827d14162c0640c54a28d226e0342cde2f9a66086f2ebe4b7d3bb6a9e0133","size":424339,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_claude/contract.json","sha256":"1948596d5e2040b1a103c27bfd67a8127c409e11227f7d0a5dd905bad1fdd8b6","size":2171,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_claude/description-schema.json","sha256":"635dc205b08417afd3ae0f7f5912a37b82c9f357873256626ec834a137648336","size":5503,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_claude/sources.json","sha256":"79bbbafc8533e64e739e46653ad5cc447b04abc3e0c26f8831f24f0fd950ac37","size":8427,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/README.md","sha256":"887a8293de16541fef618af38688ec575ace4631ad25acc76a19f18da20a631c","size":4401,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/capabilities.json","sha256":"3c0190c7d56a32c3f15c9b320113e77ae46dfb708b11e6724dd04238ec675b55","size":3930,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/cases.json","sha256":"42d83fed1348f78bde75ae339a0eb74bd14063b2ff559feae7d3569ac6e3ebc0","size":202578,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/conformance-1.json","sha256":"d7b12bad9dbb1918b3d4f5f74783a92094ab98adaa3292e4fbbb6e97164f701d","size":46545,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/conformance-2.json","sha256":"8300d9f29f7481b80d70dbf34fcd77ff222d794e4b4d60fd761b723f6398d409","size":48221,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/conformance-3.json","sha256":"bee874b6198f4ba7218f8d2039d821590c55eb6c672ba60b9993b7276c77277f","size":79723,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/conformance-4.json","sha256":"af1ff5e08309f43537b66bceae027a64813efb6e4b00423716e9234ea1eaa3c0","size":46007,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/conformance-index.json","sha256":"80f395adda4a601e8d0ab4be7ca42157edb5b40dd289e62accf130339450c61d","size":29349,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/contract.json","sha256":"fa7051ebe3a46ae6d122b84d07def5789def523f512f62b70535899c269be6d6","size":1814,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/description-schema.json","sha256":"1cf2edf97b0b668717f94bd9b6510b8ad18da33598e6014f1f7ad3b82c02aa0d","size":4255,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/diagnostics-v1.json","sha256":"e9a71559e437bce1409ef072f24c34e08d52170649d875776ccb76a67745b98e","size":1635,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_codex/sources.json","sha256":"f96fd5cbaa74cdc22a5e04f2a862867609c1780b63522b2c30b11cd12f8f6dd8","size":7925,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_runtime/hostile.py","sha256":"a1f7520ebafd9d7f4a20a5d93a286b55463ec8d2812126024f453ebe4eecb910","size":2732,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_runtime/matrix.json","sha256":"33a4b0843e65c55f99c1f7ad1f92064b596e5f65ce35403e9f4c71cc8710ae39","size":5112,"type":"file"},{"mode":"100644","path":"tests/fixtures/provider_sdk/fixture_plugin.py","sha256":"e0bed7a91562688b7b8091d31a2784926b19b780ad733b242aa493e9e115e352","size":1354,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/README.md","sha256":"7d3e7db3d971e6d74859b263964b9c10f50a7478dac412a2e4bcccc4ac327e6a","size":596,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/before/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/before/TASKS.md","sha256":"f254068c270ed0883f7fad9e9ee6a874183b69635eb81d67eeb2b2ba6fe70659","size":3094,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/before/TODO.md","sha256":"e0b135295d2b4f05adcbc6db64803ee11f6dad7734664b39a69ab65fad7463b5","size":9127,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/before/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/before/task-state.json","sha256":"5fb5d0931c9ab7ce603577698325b68ac187f17e65fbb3af719e9fb2e3c664be","size":76,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/origin.json","sha256":"a6974af24cdfdedf6bb925ac9d4dbaa4ee7e41ec5e9b16567688b256265d69e8","size":4003,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-after-tasks/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-after-tasks/TASKS.md","sha256":"723cc319cd325a92f6ea494d468a59328d57f032540c5fb4b6710e40d67813bb","size":3094,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-after-tasks/TODO.md","sha256":"e0b135295d2b4f05adcbc6db64803ee11f6dad7734664b39a69ab65fad7463b5","size":9127,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-after-tasks/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-after-tasks/task-state.json","sha256":"db8a4ecc8f775d2a97d28b07d8fe37d15b715ee05405775bc037f10101789f3d","size":3344,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-before-tasks/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-before-tasks/TASKS.md","sha256":"f254068c270ed0883f7fad9e9ee6a874183b69635eb81d67eeb2b2ba6fe70659","size":3094,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-before-tasks/TODO.md","sha256":"e0b135295d2b4f05adcbc6db64803ee11f6dad7734664b39a69ab65fad7463b5","size":9127,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-before-tasks/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/pending-before-tasks/task-state.json","sha256":"4b6759f6436a3204a310ba0142436321379dbd177c3f9bfed976e62df7632636","size":3344,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/settled/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/settled/TASKS.md","sha256":"723cc319cd325a92f6ea494d468a59328d57f032540c5fb4b6710e40d67813bb","size":3094,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/settled/TODO.md","sha256":"a05358d4985f3b799a3356a608ad32bed67c9e8c0ea0f29e0fd62b6844fabbbf","size":9127,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/settled/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_composition/legacy-25.03/settled/task-state.json","sha256":"6e8692b8534ca8499c6ddf9aae5b8e97978ffb0e3d6c5129346bb4850473db44","size":2364,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/README.md","sha256":"104cc03da74ba16d32fdf69e6c533f78787e9d8b15b49e678b80c1354b6f4b72","size":1373,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/before/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/before/TASKS.md","sha256":"5ca086292379039b17ee85d4da5a36db35480bf387017e5bd6add9cd1d5dc661","size":1445,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/before/TODO.md","sha256":"e103c6e5e83529991f0fb5d867ed58005b40099437d92fc6d8d1461228901e6a","size":2092,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/before/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/before/task-state.json","sha256":"5fb5d0931c9ab7ce603577698325b68ac187f17e65fbb3af719e9fb2e3c664be","size":76,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/origin.json","sha256":"8a4606f4c0ae4a1c9006b253f232530ab552b1bebf9bcc44ecf81a1832c0a8b8","size":2349,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/pending/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/pending/TASKS.md","sha256":"5ca086292379039b17ee85d4da5a36db35480bf387017e5bd6add9cd1d5dc661","size":1445,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/pending/TODO.md","sha256":"e103c6e5e83529991f0fb5d867ed58005b40099437d92fc6d8d1461228901e6a","size":2092,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/pending/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/pending/task-state.json","sha256":"078cab5001ca4e6dc47d35dec8d80225e0c257abb54b18d86e8cd7da1d94b5f0","size":3288,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/settled/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/settled/TASKS.md","sha256":"c506843fe1c3bffbf4d6db365dada82607b39207eb0ef28490e5ddec2eff0a88","size":1445,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/settled/TODO.md","sha256":"86211dda0aa246503464b49d34861cf420110e45db5c9cf72e258294527b9fae","size":2092,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/settled/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02-retained-claim/settled/task-state.json","sha256":"7e7d61677234d0995fa3beeffc5d637debbe39cd9a64d14143031bf3492ca850","size":2313,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/before/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/before/TASKS.md","sha256":"20d102f457c48450cef8b129c0d13245c01c8510e2cba4c6c65dc99ee8357be2","size":1111,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/before/TODO.md","sha256":"fd6013a315427b12a9367cb955c250151fd0271031e4c4b56aded195ff0f5be9","size":1933,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/before/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/before/task-state.json","sha256":"5fb5d0931c9ab7ce603577698325b68ac187f17e65fbb3af719e9fb2e3c664be","size":76,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/origin.json","sha256":"126f2149c434c6d5652c919b1d423383a59202f57066e18d0e49a5256ba5fdd4","size":2349,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/pending/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/pending/TASKS.md","sha256":"20d102f457c48450cef8b129c0d13245c01c8510e2cba4c6c65dc99ee8357be2","size":1111,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/pending/TODO.md","sha256":"fd6013a315427b12a9367cb955c250151fd0271031e4c4b56aded195ff0f5be9","size":1933,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/pending/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/pending/task-state.json","sha256":"c55e24e6d7f96ed0bda1c7bf27958203c64c83f9c351da2cbdbf1fbba629fbaf","size":3288,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/settled/DONE.md","sha256":"afafe09133ac61adc2528a3715d0008f1d1573b0d22a92ce0d7985fd46cdb7cf","size":17,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/settled/TASKS.md","sha256":"de47b90a11bd317f51a0f340d4721e721895ecac4a8f0d078b2574c140e9fa9c","size":1111,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/settled/TODO.md","sha256":"297871202ef29e7794f5fdb5681c10d60d6c6c1a7230d576864b05a4459e25c2","size":1933,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/settled/queuetie.toml","sha256":"8b4efcc133d6e3b34dc3a322e34dc4d8be2281f4068b9f1b7855bac4e06beea1","size":221,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfer_graph/legacy-25.02/settled/task-state.json","sha256":"c594405dc7276ba7930ab75de2a2717fa11e00b1cb49db06dba74852efacbabe","size":2313,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfers/README.md","sha256":"987ccb60c0af821ddd1cd19e9257924a2ea4571484e273132ba75e0b5e554902","size":4241,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfers/acceptance-map.json","sha256":"1a98ec208bf205decd40c8767a6619d336b78194a01e270376790afe3e71728e","size":51882,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfers/contract.json","sha256":"f81047524533d1cf9590d10059aa5290b252463f99340ba07f7ef4ebaa920736","size":2234,"type":"file"},{"mode":"100644","path":"tests/fixtures/sequence_transfers/transfers.json","sha256":"3839ecce923418a81ba5ddb59216ad9073327fc958d2f2ff4723fbcc32e37f75","size":144711,"type":"file"},{"mode":"100644","path":"tests/fixtures/unplanned_intake/acceptance-map.json","sha256":"bc46341651d2d2b6f7110460e6025163fc4533bb0cc09ce6402758432d0cdc01","size":59276,"type":"file"},{"mode":"100644","path":"tests/hardening_scenario.py","sha256":"bdef44de22b702f61f546d8689285eabcf058dd964e1ae325b6d64460ee9de1a","size":2853,"type":"file"},{"mode":"100644","path":"tests/hardening_support.py","sha256":"00bb96957b863d93bf36f06f8056340adac418315d4b7c6b3ce560b632aecddb","size":1605,"type":"file"},{"mode":"100644","path":"tests/hierarchy_scenario.py","sha256":"7d556ef9b5280778691aaca495ea9e6cc93cc4879dc6be4dc8f2c6467bf7dc6a","size":5652,"type":"file"},{"mode":"100644","path":"tests/input_integrity_scenario.py","sha256":"fa57a44c359b78699807258f35c820c64fee8e247f0aec2e223e513789696a77","size":5262,"type":"file"},{"mode":"100644","path":"tests/inspection_inventory_reference.py","sha256":"08376a78d05f1b21820234fda427ab0aa9c6e9fd5497baf60cf53baae4062a18","size":1943,"type":"file"},{"mode":"100644","path":"tests/inventory_reference.py","sha256":"a7914e143a2f521a19246c90ce690106052bde6f86e11e19f75f21afea01f13d","size":4973,"type":"file"},{"mode":"100644","path":"tests/journal_scale_fixture.py","sha256":"05ae2549f6fe0d20dcac60f1b19f13f7fd9de85ec36bbbb7e732db774e49dcce","size":2356,"type":"file"},{"mode":"100644","path":"tests/labels_scenario.py","sha256":"37bdd297a41d70a9f9bb08bcfba0d2ae6673195edfc51379d3c5bce79179b8b7","size":4782,"type":"file"},{"mode":"100644","path":"tests/model_authoring_scenario.py","sha256":"c36970d9dbb7452184fbceddba1c78a5355956486b73b80ca7a4618cf3376531","size":4926,"type":"file"},{"mode":"100644","path":"tests/model_checks_scenario.py","sha256":"3712542b29d9b4e65c9cd5b7d3621a992e7f986c6afa4cb73ec2f67a4ae744f1","size":8150,"type":"file"},{"mode":"100644","path":"tests/model_cli_contract_scenario.py","sha256":"341d9cdece89513fc7bd23664f06a0f6826b2eaa4e464ccacdbac16d43d32ab7","size":17983,"type":"file"},{"mode":"100644","path":"tests/model_cli_workflow_scenario.py","sha256":"bc5d6f71ee0cda88bf2a23616d8d16fa41e2c92320f2b94a44971be235ef52ae","size":24856,"type":"file"},{"mode":"100644","path":"tests/model_cli_workflow_support.py","sha256":"42640be03fa9749b785060ec28a8a9daf7c87b0fb8b9f3b84c86c0df8b03cbfb","size":19920,"type":"file"},{"mode":"100644","path":"tests/model_describe_scenario.py","sha256":"bd4e7c3908e28496ec29cb796e32dac4b8281625b2c9d2880d7cc9b418696c58","size":7677,"type":"file"},{"mode":"100644","path":"tests/model_inspection_scenario.py","sha256":"0a29ddd9169e42e21ac483f2f6b5a8c1032c3fba362f0501841ed1b4657ea5b8","size":8148,"type":"file"},{"mode":"100644","path":"tests/model_lifecycle_scenario.py","sha256":"684b6b24b51a54eccc473bb1e726f30afdfc63392a46c1b9cfa175de3d67ce70","size":9152,"type":"file"},{"mode":"100644","path":"tests/model_override_contract.py","sha256":"c6bed0407426c3e8ad310bc3057ebd5e21fd45e8d509a1b5800ff7bb47a0c8d3","size":4783,"type":"file"},{"mode":"100644","path":"tests/model_override_storage_scenario.py","sha256":"d053e0d43cccdf8c430a0cebd341456b5a39c9b970e84818862e95a62cc9f19d","size":4090,"type":"file"},{"mode":"100644","path":"tests/model_presentation_scenario.py","sha256":"37df932ae529671fa9e399ff845395819127a0f7447b8d141d34f7218d262e41","size":9686,"type":"file"},{"mode":"100644","path":"tests/model_publication_scenario.py","sha256":"ce352d7bc6569076bf313355bdcfa3c08b6c1b6b2e1ffd93b0bd4d107639cbd2","size":6406,"type":"file"},{"mode":"100644","path":"tests/model_resolved_inspection_scenario.py","sha256":"07ba787dc4417b34d3efc469f9f6edbe1bfad6cd3027bafa26f587c23f2e822b","size":5961,"type":"file"},{"mode":"100644","path":"tests/model_stale_publication_scenario.py","sha256":"0c0a1c23dde0092dea23aa739ef359c8a595acf7dd0c8e9657fb2df7c210c3ad","size":10535,"type":"file"},{"mode":"100644","path":"tests/model_structural_scenario.py","sha256":"502c20903940d3053d973e5ceb67381d5069135ba327fc988530e970df1efa26","size":21564,"type":"file"},{"mode":"100644","path":"tests/model_structural_support.py","sha256":"f320c17149cf8fd15e0e387dad96966f63bbfede0618323612cd0326ea02f6ab","size":13513,"type":"file"},{"mode":"100644","path":"tests/model_units_scenario.py","sha256":"9010368f21d915b66a51f2d03d7f9012a805bba2f3709585d6de7b2d331e8e6f","size":7951,"type":"file"},{"mode":"100644","path":"tests/model_units_support.py","sha256":"c554b4901cb1b45eaf9171a71cfebd1dc014cadb0e14b9c8aa0e0ad587b464a3","size":1297,"type":"file"},{"mode":"100644","path":"tests/model_validation_scenario.py","sha256":"5a3926e1a799a6e6142c9062e3a42522e2df9056ea66c3c3d3d8ae78b9bf004a","size":5182,"type":"file"},{"mode":"100644","path":"tests/native_workflow_scenario.py","sha256":"1facc951db93f997f6dc4c4467d150683cb687d48b615d733286f5936ad06281","size":3537,"type":"file"},{"mode":"100644","path":"tests/notes_scenario.py","sha256":"d57a107c9689dacc821b5d755655b509e9b983e3015e4f8ceb84f2cfd8e56d80","size":7074,"type":"file"},{"mode":"100644","path":"tests/planner_reference.py","sha256":"cff97311f5c72e65021a90852059ba1b642569fd28939be9c1d2b070698cb959","size":4792,"type":"file"},{"mode":"100644","path":"tests/planning_disposition_contract.py","sha256":"995a19ef25f067b1e9c0145b038a8c1239a9e22a05ebcc779a15d943f4701c5f","size":30559,"type":"file"},{"mode":"100644","path":"tests/polish_scenario.py","sha256":"5de7232954c9414d8ed95779204a46c84955baf45a601025deef9cc754ce8ae7","size":5945,"type":"file"},{"mode":"100644","path":"tests/provider_admin_scenario.py","sha256":"70b9161700b430a6248b726e894430f563dd4b0c1218f20f300ebdaed603dde7","size":8779,"type":"file"},{"mode":"100644","path":"tests/provider_configuration_scenario.py","sha256":"c3d9bb9fc270c5f8e61c8a0f2ea40681edd4cd5d35669081f59519a5021729e3","size":7153,"type":"file"},{"mode":"100644","path":"tests/provider_conformance_scenario.py","sha256":"60a1a6012dc3352f1e02431232e5b8335f0def9082964946bc6054cb3862ad74","size":7351,"type":"file"},{"mode":"100644","path":"tests/provider_discovery_scenario.py","sha256":"9b3161b45de8bb78b4de5b557efa45aeec4f54f12dc52fcd4fe13787631fe613","size":6844,"type":"file"},{"mode":"100644","path":"tests/provider_entry_points_scenario.py","sha256":"9a2530ab0a3f7b0f7a0e422c28a991b979a25bcd5b5bffde3fc977330c2c0838","size":8180,"type":"file"},{"mode":"100644","path":"tests/provider_file_locations_scenario.py","sha256":"9ad52a281833dadef532124f6c67fd0a8b1c0157ba1d6a80fa034db62ebc248d","size":7436,"type":"file"},{"mode":"100644","path":"tests/provider_installation_scenario.py","sha256":"5819e9ce3c0b90d6262047f2d73981e5f9070f205580c1b389a3c9a1404626de","size":24358,"type":"file"},{"mode":"100644","path":"tests/provider_invocation_scenario.py","sha256":"1b9d0bb3ef6748252f706bab3f1fcaad74c6eaf513303b762e401e354d0d3cb6","size":9745,"type":"file"},{"mode":"100644","path":"tests/provider_registry_scenario.py","sha256":"31d233aa279e07d60b24ed6ac36081ac4be3eefa9cc5d69079b9d62ceabcabe2","size":8582,"type":"file"},{"mode":"100644","path":"tests/provider_resolution_scenario.py","sha256":"b19453db8cef25f6e0873c418e9e83049c2c0fc882198cc9f94e1161bf3634d7","size":10817,"type":"file"},{"mode":"100644","path":"tests/provider_results_scenario.py","sha256":"90c8bb0dec49213d32be767edb2184c20c848f39298389c0f35caaf430050d48","size":4290,"type":"file"},{"mode":"100644","path":"tests/provider_runtime_corpus.py","sha256":"359e678557797e78e026761c7aa26a7222e8a24332310e7d825bcdff7b2e48d7","size":7058,"type":"file"},{"mode":"100644","path":"tests/provider_runtime_driver.py","sha256":"1860c479f0318912afcc8d4874ac25b6b9aef468dedb77928f747cbd97865722","size":11100,"type":"file"},{"mode":"100644","path":"tests/provider_runtime_scenario.py","sha256":"03544ed1d0f7ddae3f42833d8ccf3d14a6d9944693fd2521b333f8dcea711e01","size":16621,"type":"file"},{"mode":"100644","path":"tests/provider_sdk_scenario.py","sha256":"365b68a9cc4277d4ade087d43940b5c4f87adfbd3625843fffa2ba163d4472d5","size":3721,"type":"file"},{"mode":"100644","path":"tests/provider_trust_scenario.py","sha256":"93ca507daaf5050ca56f39c73b82010662f6d18d1a85666e6ca542d91a51612f","size":7671,"type":"file"},{"mode":"100644","path":"tests/provider_worker_limits_scenario.py","sha256":"d4f872325322156fb35dee5508a31aec548518e7920e0c965708332a62a26f29","size":9029,"type":"file"},{"mode":"100644","path":"tests/provider_worker_scenario.py","sha256":"514213adda38a56ba86866d82f68d393e4724bfeb684b869ed1475abc7d75dc9","size":5983,"type":"file"},{"mode":"100644","path":"tests/release_scenario.py","sha256":"403a59151520a251447f2b7cf64fcfb7d5cef2defcef5b8b6ce354af411e4d82","size":7702,"type":"file"},{"mode":"100644","path":"tests/sequence_move_cli_scenario.py","sha256":"eb4ff0a9cad2dba5a0c9cb10293042624900c605e481f38234d72ed0de56fa6d","size":12164,"type":"file"},{"mode":"100644","path":"tests/sequence_move_process_fixture.py","sha256":"41fa35fc1eca3d2c16bf31bcb5b4d35086f05d7dd1a101cf5c8e5183671932d3","size":1939,"type":"file"},{"mode":"100644","path":"tests/sequence_move_qualification_recovery_process.py","sha256":"6a7563281debf393f47d6b64557fe3d65409d175003598a54500bc2dbffe30a3","size":1963,"type":"file"},{"mode":"100644","path":"tests/sequence_move_qualification_scenario.py","sha256":"b2fae4f69243954c6f711746d1f69c04d3150de2de3c8b2dec8f40df81ba1e18","size":17836,"type":"file"},{"mode":"100644","path":"tests/sequence_move_support.py","sha256":"bdde211005c7bb45ba6eb20c3fb69fc5b5d44584d0841d750dd1fa61769cdf13","size":2654,"type":"file"},{"mode":"100644","path":"tests/sequence_transfer_composition_scenario.py","sha256":"efb0cb87a5179870a34842a958da5010ed14f14f9075e41d21a842110fd0f7e1","size":5914,"type":"file"},{"mode":"100644","path":"tests/sequence_transfer_composition_support.py","sha256":"bfad76b94ec6e570b603125d5efec0216eb78e3b98f49f81b69d8cb73b070a55","size":4569,"type":"file"},{"mode":"100644","path":"tests/sequence_transfer_contract.py","sha256":"f93a7edf64e7b2cf06ff785d6fa233ebc8647dc563e10d532c575dac82f32a83","size":23324,"type":"file"},{"mode":"100644","path":"tests/sequence_transfer_graph_scenario.py","sha256":"28eedae9963d9dc8ca56b6053af50ee2045e745753708f820a82399963da701b","size":5744,"type":"file"},{"mode":"100644","path":"tests/sequence_transfer_graph_support.py","sha256":"fe49de4dd7f89e48d0d7ff365eef28a7b6dc7b96393b467d39156d755677724b","size":1985,"type":"file"},{"mode":"100644","path":"tests/sequence_transfer_scenario.py","sha256":"6cf45024b4b189b630e3f38fa73fb1df2f81b032c11c5c2d3b0b16be22892543","size":4505,"type":"file"},{"mode":"100644","path":"tests/sequence_transfer_support.py","sha256":"effe1464e9ff0a5cc233653bfc8da85b16653f9003ecc2b0cfdfa1790ac48924","size":2435,"type":"file"},{"mode":"100644","path":"tests/socket_fixture.py","sha256":"3934b934bccafa0a0287815a490f98abd91db85522951e9e5da5046bcf8ac8e8","size":1265,"type":"file"},{"mode":"100644","path":"tests/test_allocation.py","sha256":"05d2e2d14a1fec14573a1a1ac5c304961023315c66654bec292f14f4fce78902","size":7219,"type":"file"},{"mode":"100644","path":"tests/test_authoring.py","sha256":"1a15564ebaf2be719d5f96ec3d29d732d114c1e4d3c3f455cdb34a5acd0a603e","size":21345,"type":"file"},{"mode":"100644","path":"tests/test_backlog.py","sha256":"2f15fd7b8fd11e11ae95c649e2de098ccb55f83a55b841edf670b817d587e076","size":4996,"type":"file"},{"mode":"100644","path":"tests/test_batch_edits.py","sha256":"b488e58e7d30316847b4cdb6323886176d603c4eff6e98066c2da16177352d36","size":26245,"type":"file"},{"mode":"100644","path":"tests/test_batch_integration.py","sha256":"1fc7765cbad12a5d3d3b8ff2913807f12a9b8a738143c306d54024079dfdc6cf","size":895,"type":"file"},{"mode":"100644","path":"tests/test_bundles.py","sha256":"09e0735b4ab2d1d968bf32ece5725bc84508d348140b3d89d1e89d3149045d7e","size":9229,"type":"file"},{"mode":"100644","path":"tests/test_capture.py","sha256":"c1e5a82954ed93c6eec4f3f8897b0212fdf97563d0c3d41bef932860114b7347","size":5364,"type":"file"},{"mode":"100644","path":"tests/test_capture_integration.py","sha256":"b96f1e148cee9ebb7a77497f27e533a74ddfe37d792f4d27e9447e78d211af27","size":708,"type":"file"},{"mode":"100644","path":"tests/test_catalogue_snapshot.py","sha256":"cbac75f8e2356d92e6b0e85c0df411b3ba83c10e9aef3cc86d47c7262184fa6d","size":7120,"type":"file"},{"mode":"100644","path":"tests/test_claude_grammar_contract.py","sha256":"cd05c334ccf318a49523ff819ccf4321728f974df5522754840ca586e65a180f","size":34140,"type":"file"},{"mode":"100644","path":"tests/test_codex_cli.py","sha256":"9da984a70104d439a3cd8e70482da376fcc0fd3138aa2e43348e1ff2ec9ac805","size":16286,"type":"file"},{"mode":"100644","path":"tests/test_codex_grammar_contract.py","sha256":"ef66c16b0b2d5c21bdba587915b7a5cb065f73695c55d0d5cd532cb81e73cb4d","size":29224,"type":"file"},{"mode":"100644","path":"tests/test_codex_provider.py","sha256":"fd532ff030a254562e57148b3a70e45d30c488eb9ca43f9dd8ba24f478a71e1c","size":18453,"type":"file"},{"mode":"100644","path":"tests/test_codex_provider_integration.py","sha256":"d9b80fb0f9498193d773f05f1a5c9903600ae860f61331e5aa63c9ac2a44f08d","size":16347,"type":"file"},{"mode":"100644","path":"tests/test_commands.py","sha256":"81f6ca63f1e5bfb07536b1621c24b263e904308f70dfff186368c1ffed3cf0e2","size":14517,"type":"file"},{"mode":"100644","path":"tests/test_comparison.py","sha256":"69147a298c6a27c1098c313b69e01804ece9be6b16c21977c14efd14bbc2dae0","size":6159,"type":"file"},{"mode":"100644","path":"tests/test_completion_cycles.py","sha256":"3440fd996a01abf322a77ef083d757d72dc1947cc29171aa69634a9bf58596ee","size":7418,"type":"file"},{"mode":"100644","path":"tests/test_completion_recovery.py","sha256":"8c5eb8e8f40e22def1fdc03f0d11df845a88e1cf7ae22da4b3c7a737458e1ca3","size":9335,"type":"file"},{"mode":"100644","path":"tests/test_config_admission.py","sha256":"a48f5e2e59541feacc56b54b845b9c1d0ba796cf9741b345b6accfb81fa35a17","size":4174,"type":"file"},{"mode":"100644","path":"tests/test_context_isolation.py","sha256":"25a4904a2e3fcede8433e110bbb255cc5b64a20961e1a126ae109e525f24be28","size":3870,"type":"file"},{"mode":"100644","path":"tests/test_contract.py","sha256":"7774575eac11d44f9a66600bae1ab9327cc7875f20929b84380d833769dc6c54","size":11334,"type":"file"},{"mode":"100644","path":"tests/test_date_deferrals.py","sha256":"73aff51a87ab59556c4cdfba95e2cdb3129e218cabef006323e8d5a7a12419f5","size":28588,"type":"file"},{"mode":"100644","path":"tests/test_date_waiting_integration.py","sha256":"c1e5e490cc9b208fad889794e6e262bb17cda6618ffe9d56952bc02040cee415","size":1792,"type":"file"},{"mode":"100644","path":"tests/test_defaults.py","sha256":"45f85f19dbf061d232067f6a14347cf87a41c9f6b8d0184ee0ca8035e1142928","size":9057,"type":"file"},{"mode":"100644","path":"tests/test_deferrals.py","sha256":"71cef9f4635b74d1381d344d045ab0ee83c0accdeb5816f08cc7b5f2cb91d9e3","size":29072,"type":"file"},{"mode":"100644","path":"tests/test_dependencies.py","sha256":"e70be3bf8612dd98a9121c392ee70639ed6a438bf33ce5b7bfd9bb64e9e1ee86","size":13033,"type":"file"},{"mode":"100644","path":"tests/test_discovery.py","sha256":"010087ef984ec643f599a22b19c9ece8227bed2bc4d13dba2a3b223347caeec6","size":10044,"type":"file"},{"mode":"100644","path":"tests/test_discovery_integration.py","sha256":"f8c0dc4c92a05685235ae182e8cab681e0cb7b562e8a796daf18811178ed810c","size":683,"type":"file"},{"mode":"100644","path":"tests/test_disposition_authoring.py","sha256":"edc5dcac647992a7d0c4b5cd7ac37b6630f628d097c4a4471eb5f9e46a261fcc","size":15252,"type":"file"},{"mode":"100644","path":"tests/test_disposition_dependencies.py","sha256":"d492936c4cd75c07c0b5aa7426c793424e45e519ef36494600231fee03f1a12f","size":8829,"type":"file"},{"mode":"100644","path":"tests/test_disposition_eligibility_review.py","sha256":"53207167fa0a7a768db51269d1245a1b752d076cac590d425e677060e9c38740","size":2304,"type":"file"},{"mode":"100644","path":"tests/test_disposition_foundation_barriers.py","sha256":"2c0da5642791263bcfd5b51772367eb1aef22cd6554328b5aa798197d9c02d41","size":14514,"type":"file"},{"mode":"100644","path":"tests/test_disposition_foundation_contract.py","sha256":"87826e34b5f70885dd0d95904990df8d58e013122c33e56e2366ecec8146e6bc","size":14324,"type":"file"},{"mode":"100644","path":"tests/test_disposition_foundation_integration.py","sha256":"8be8ab1d7083ac73553cfd4a6022729791db6861e760e6fbcd5b746d0c22e21b","size":2617,"type":"file"},{"mode":"100644","path":"tests/test_disposition_graph.py","sha256":"b80bbbedbaa3150f47ecb9d18f895d9312563b84f4ba2e8b4d27bdd76e5d9a54","size":18251,"type":"file"},{"mode":"100644","path":"tests/test_disposition_inspection.py","sha256":"cf697facd3ceeff5741c883451034c4fb4e4ba6bd519d94af0f317825175d2c9","size":15303,"type":"file"},{"mode":"100644","path":"tests/test_disposition_inspection_cli.py","sha256":"32668925fbf1ef8d4ec0440ba9307d0784f17ae5a6d62e8125eb7021158344e8","size":12879,"type":"file"},{"mode":"100644","path":"tests/test_disposition_inspection_history.py","sha256":"e38d48b017c807d6a02c1184873ebb61a3d983abd38dd9687084db5f4aea0b7a","size":13174,"type":"file"},{"mode":"100644","path":"tests/test_disposition_inspection_integration.py","sha256":"7fe470150ccb06ba060ce93ecb73d87d16d6e899450e48adcef993e0e25e6608","size":2500,"type":"file"},{"mode":"100644","path":"tests/test_disposition_inspection_review.py","sha256":"55af38175ec8d6dc7244a341400ef43edd9d1d5d9df74591115e869f25c77637","size":11079,"type":"file"},{"mode":"100644","path":"tests/test_disposition_lifecycle.py","sha256":"b3508786ac7ed33f4d3649e6073d518f5994b56e8eb21976da46e9500c237ec6","size":15383,"type":"file"},{"mode":"100644","path":"tests/test_disposition_projection.py","sha256":"9a823e4886819577c93872f3a94197457c8a37a5e4feca5a3f954214f407f6bb","size":13988,"type":"file"},{"mode":"100644","path":"tests/test_disposition_publication.py","sha256":"5a6024031348b9c0ba3c1496323919b86afd374331301c48486f896dab2181be","size":32287,"type":"file"},{"mode":"100644","path":"tests/test_disposition_review.py","sha256":"9ea10255b6c4963b2fe89c6314f444d16efbf11ab3a58ca51c77bce3a38a1235","size":4983,"type":"file"},{"mode":"100644","path":"tests/test_disposition_revision.py","sha256":"1780dba15e9ed70d48584d3ef7ecff83c5c7d614f1d90278fa4663c980188bb1","size":8498,"type":"file"},{"mode":"100644","path":"tests/test_disposition_scheduling.py","sha256":"c82aee9be2cbfb05098e7698e00b256bb69d8365ccf5b597f3fce9252b744e55","size":33213,"type":"file"},{"mode":"100644","path":"tests/test_disposition_state.py","sha256":"c5c722ecff1cbdefebb51bbdaa1173743d2854758373e7e196b8fe7e9c107c95","size":16251,"type":"file"},{"mode":"100644","path":"tests/test_disposition_storage.py","sha256":"8d715178cb3695b84c55592eee11e1d27ccfdf5b83109af885ec304ac2566696","size":12559,"type":"file"},{"mode":"100644","path":"tests/test_disposition_storage_integration.py","sha256":"46021addaff460bdf3b2942f2f8c637af953bd3398b515b31488e388c617c6ca","size":1877,"type":"file"},{"mode":"100644","path":"tests/test_disposition_transitions.py","sha256":"0c16fea8994caefe1300981bb0686c70292438bb6eaeccf52eeac9decc5cb509","size":20355,"type":"file"},{"mode":"100644","path":"tests/test_distribution.py","sha256":"0eea0e77abad62d93e43b1cf7339c7c9ddd48ed674d3255794777eff64e32c72","size":52377,"type":"file"},{"mode":"100644","path":"tests/test_docs.py","sha256":"494778fefb0703c8e73d6bb7c3b7b0ec8595c234ca8235b2403a65410f575b9a","size":3821,"type":"file"},{"mode":"100644","path":"tests/test_epoch_closure.py","sha256":"995d5555152f74b8af43a2199d3419a33dd6ed73dcb56763c170161c62fe03ac","size":9657,"type":"file"},{"mode":"100644","path":"tests/test_graph_scale.py","sha256":"334edec0df59608ed09f87c24ad8465355984436b5bc0f53501e749214a49603","size":3925,"type":"file"},{"mode":"100644","path":"tests/test_hardening_integration.py","sha256":"6587cd373f4cbe8a0c3cad6897d49ab5323bab9c17a5131da13af65e46d83430","size":1312,"type":"file"},{"mode":"100644","path":"tests/test_hierarchy.py","sha256":"b87bb538b43e5a9f4282fed07b23da74b42cdb459d85a1efa769f2f07cc9dd11","size":27613,"type":"file"},{"mode":"100644","path":"tests/test_impact.py","sha256":"9a48fc1b8be901ca341e4b7aeb8c53269505328ac7ce76f7542f0823739b6706","size":5474,"type":"file"},{"mode":"100644","path":"tests/test_input_integrity_integration.py","sha256":"0a41853400b435a800feb0cfc21c3e8fb1154eadf755abea33889f5c496f0176","size":1151,"type":"file"},{"mode":"100644","path":"tests/test_inventory.py","sha256":"ac51e6044b96ec3b5efec6b060897bfafb946a0ccabad8b39ca6adcdd8445872","size":8802,"type":"file"},{"mode":"100644","path":"tests/test_inventory_frontier.py","sha256":"29a9516a10c21bfd534d2bfde552a3cea425a7db29ad1a7c43b8b4564512c006","size":6925,"type":"file"},{"mode":"100644","path":"tests/test_journal.py","sha256":"7121e0bfd43945ff81f66866bacf16e329f4689816b30ed4bbf48e76615d3ce0","size":6861,"type":"file"},{"mode":"100644","path":"tests/test_journal_index.py","sha256":"af43158c2613b98b706dc51df50ca26a83f9b7f88ee651d198e8e33d06aee5ba","size":5850,"type":"file"},{"mode":"100644","path":"tests/test_json_boundary.py","sha256":"5b81f89d8fd08f1ac17b1e56c5fb694b4282fe23530bd6f275951c718570d070","size":5980,"type":"file"},{"mode":"100644","path":"tests/test_labels.py","sha256":"c2c3927f059a9021331650adac80023a5dcc77875c92dd05755ca37e005bf313","size":22228,"type":"file"},{"mode":"100644","path":"tests/test_labels_integration.py","sha256":"011bd22a3db78b454a66e1c9c56843c1850eaec2a15c1eb2b82ffb7d84a0400c","size":2769,"type":"file"},{"mode":"100644","path":"tests/test_legacy.py","sha256":"ebd5b89f407034272147a83ad69b6cdc25880aadb5811b235564c910c24a7494","size":51269,"type":"file"},{"mode":"100644","path":"tests/test_lifecycle_recovery.py","sha256":"fba0351d28328baa6c5061bb95db7d182fc39469b5c333a209f0a2804bc9199a","size":10273,"type":"file"},{"mode":"100644","path":"tests/test_lock_admission.py","sha256":"c9f88f62a10881fc5f375180c98a84a27f6bc8da41a77d0ae2cd376e686913e1","size":4161,"type":"file"},{"mode":"100644","path":"tests/test_model_authoring.py","sha256":"daa6f0b86be48ad62389fc991521d16b824c6ca7068e1dfa3c437ecc280408d3","size":36147,"type":"file"},{"mode":"100644","path":"tests/test_model_authoring_integration.py","sha256":"78f8afd676e68837ce2449c41bf227ea8cd90f4c612d4e85178b4385dbd447d9","size":1366,"type":"file"},{"mode":"100644","path":"tests/test_model_checks.py","sha256":"f68f37ab055f9b20516f44a16c17493c580d067f85485c7aa3ea8f8387b69433","size":33796,"type":"file"},{"mode":"100644","path":"tests/test_model_checks_integration.py","sha256":"cedc9eae657e47da99a7b3bd568b427dbb64a4c79563511cccd1990cd44bfa4c","size":2028,"type":"file"},{"mode":"100644","path":"tests/test_model_cli_contract.py","sha256":"58c402eaf47b931364a37013d32f1382f0e6aa84c02e8533afc5adb6eaef5b5b","size":25347,"type":"file"},{"mode":"100644","path":"tests/test_model_cli_contract_integration.py","sha256":"88c6015702e7f4eea75cb7d2fa97480a55dfed8da8930c308de3bf65c5f3896c","size":1887,"type":"file"},{"mode":"100644","path":"tests/test_model_cli_workflow.py","sha256":"59717ee0238ed48df748c5f4ab44f73cd8b303f5d84f7dfd1eae48e7ae2707c3","size":11825,"type":"file"},{"mode":"100644","path":"tests/test_model_cli_workflow_integration.py","sha256":"d7dfb7fe2565cb6f4ff38360c7f4d326ece7e951bc3885c8d5f879708b58960a","size":6292,"type":"file"},{"mode":"100644","path":"tests/test_model_cli_workflow_runner.py","sha256":"5f6d2af195d9e9b546b5d61e21b6a2f7c7a115ed83e211ddc25a2128774f3e2c","size":10515,"type":"file"},{"mode":"100644","path":"tests/test_model_describe.py","sha256":"44c5d70353c28002641d89f930944d48622057ccbda048dfaf02001e679096c6","size":23885,"type":"file"},{"mode":"100644","path":"tests/test_model_describe_integration.py","sha256":"22c8be37728bcc482b740bee03148ebc54d1a192fc0e9ab1504cf7292084ccf2","size":2977,"type":"file"},{"mode":"100644","path":"tests/test_model_inspection.py","sha256":"fd07c9c119a7144b50bd1f5a995fad2cc9da3b6954549a05545a8fdbf1cf33f4","size":34682,"type":"file"},{"mode":"100644","path":"tests/test_model_inspection_integration.py","sha256":"eb6bd981498ace92e5ebdc091ad12ede66ab1bf51b9b3f6e1b436a9e60a3ea8f","size":1464,"type":"file"},{"mode":"100644","path":"tests/test_model_lifecycle.py","sha256":"3175b29130a7bdad30295ee1cd58a5be674a5a90a934a758ca31e0f32fb8bd7e","size":31272,"type":"file"},{"mode":"100644","path":"tests/test_model_lifecycle_integration.py","sha256":"9c24f133ef465c788cd98d0af8f18b5b3e54fccd7ec6e8e6371b923ae3dd461d","size":1607,"type":"file"},{"mode":"100644","path":"tests/test_model_override_contract.py","sha256":"a2a3b4d8dc25fb22092657056e8eb846f785c4c945fdefc4617a69a8d59f062f","size":15699,"type":"file"},{"mode":"100644","path":"tests/test_model_override_storage.py","sha256":"0839a911355fc4f6608fc5a54efa70ff22cc6d64bf68717cbbcfd9e0473c3d46","size":22395,"type":"file"},{"mode":"100644","path":"tests/test_model_override_storage_integration.py","sha256":"a4b1700617ab5a9d2215062b8603549d845fcc0799bd0d6fc09094b4550c3f61","size":1486,"type":"file"},{"mode":"100644","path":"tests/test_model_presentation_completion.py","sha256":"043c60480a3e9ca3e5d706476e788be7f1621a44fd94da21e1071aa5229ef6b5","size":20466,"type":"file"},{"mode":"100644","path":"tests/test_model_presentation_integration.py","sha256":"895fff011331546583539f452ca6704532ab251e3c838df849b2d7828087700d","size":2113,"type":"file"},{"mode":"100644","path":"tests/test_model_publication.py","sha256":"d8ad77258f99615a01d2138f49cfa7ffec6fa031522b1df5517068eb373464b5","size":30830,"type":"file"},{"mode":"100644","path":"tests/test_model_publication_integration.py","sha256":"263e1f43e26e4e6b544c734b3db385cd083008d24cd187617e251aeec630ada8","size":1440,"type":"file"},{"mode":"100644","path":"tests/test_model_readline_completion.py","sha256":"d0b355b9ceaaddd5de01f2c89fe1f53217eeb12daa0c63b4d5c71bb88571d363","size":8570,"type":"file"},{"mode":"100644","path":"tests/test_model_resolved_inspection.py","sha256":"6fdd55714063ce1aa1db4844b20efb63e0f8525e6b5adf704fb3ef59fc8a0b47","size":27703,"type":"file"},{"mode":"100644","path":"tests/test_model_resolved_inspection_integration.py","sha256":"f87f15bd9b2b8e859d1bdccd89e9cb18fecff1169dca9daa1f4b24028cd09f91","size":2094,"type":"file"},{"mode":"100644","path":"tests/test_model_stale_publication.py","sha256":"6d24283a5b8c167110639a7d55285c371a3325c2845684fd84405c6be48eb322","size":24015,"type":"file"},{"mode":"100644","path":"tests/test_model_stale_publication_integration.py","sha256":"62f7815557c64633f2f9dcc936b07daa5447b4f9ad111c47316ffc051753e3f1","size":1768,"type":"file"},{"mode":"100644","path":"tests/test_model_structural_guard.py","sha256":"3fae2a4fa8bbede5ebcc1702b369bc3e90b588a2546247f221ed9f9e367c20e0","size":7525,"type":"file"},{"mode":"100644","path":"tests/test_model_structural_integration.py","sha256":"d4164fdf33c009039414005e41ec84d6e26026ef8103064592b317c558eccd26","size":2089,"type":"file"},{"mode":"100644","path":"tests/test_model_structural_ownership.py","sha256":"e1eb5f76f206798a11a1211f6c542dbf37ee6869838612c185e6962aa9ff2d83","size":2487,"type":"file"},{"mode":"100644","path":"tests/test_model_structural_runner.py","sha256":"52623df4cf1c533d6e90ad2371b2524f94d13a4f1a3ef56f77a02c75fd680890","size":7573,"type":"file"},{"mode":"100644","path":"tests/test_model_units.py","sha256":"d8d39eb5f76fe9088ff4d62acf7c2ce2e31b664aab3b0150bcf852ef51873a3c","size":24011,"type":"file"},{"mode":"100644","path":"tests/test_model_units_integration.py","sha256":"591ac12f1d0da846ec9632c03201de6059a1dc69af86e80347f7eada3d349e8c","size":1508,"type":"file"},{"mode":"100644","path":"tests/test_model_validation.py","sha256":"c254be355bcc6465c7cb1210d3ba873624cb3503de3548e89639b1ba9b69ef4f","size":28437,"type":"file"},{"mode":"100644","path":"tests/test_model_validation_integration.py","sha256":"bf19933e5d4de842ba66310209d626c3a87ba5b9c46014ffe87f0698aa6cb2ec","size":2072,"type":"file"},{"mode":"100644","path":"tests/test_native_workflow.py","sha256":"e2e5ac3b19819c998fa3c0e1bc45cdf8ce858328ca179739c26d46c0b2d24343","size":25028,"type":"file"},{"mode":"100644","path":"tests/test_notes.py","sha256":"cbdd75d2f8c70b0b8cf64b33e56bda2755da3e2a8a9847d0c434a4c87720ad1a","size":27645,"type":"file"},{"mode":"100644","path":"tests/test_notes_integration.py","sha256":"86db0f0a5aade4948eddc4ee809da459fb19cc1af7326f8995f6f467b7217a29","size":1698,"type":"file"},{"mode":"100644","path":"tests/test_output_pipes.py","sha256":"c9bcb857ccdf3bc6f69baa544c6bd6a3d200a5a9cf2b4fe6dfc5a8338b24d304","size":4550,"type":"file"},{"mode":"100644","path":"tests/test_parent_audit.py","sha256":"64ffec8fd7d9f0da549ee9cb23ac333b8b68128847a88b76a5ab43cacf8cee3b","size":19183,"type":"file"},{"mode":"100644","path":"tests/test_planner_frontier.py","sha256":"214164304aadf319d2afea8b9333e3d35bd3817c0ac43181a126262222099464","size":9051,"type":"file"},{"mode":"100644","path":"tests/test_planning_disposition_contract.py","sha256":"f05036ea284a9533ba831d45fc2dd49745fd5328eeac49343a7c15b38666733a","size":19772,"type":"file"},{"mode":"100644","path":"tests/test_plymux.py","sha256":"0d9a613c763b4f76465269b8d060f9709a5943773c9d1349238d1a57b684ddfd","size":8347,"type":"file"},{"mode":"100644","path":"tests/test_polish_integration.py","sha256":"d926b9d99cd9ada266f418f15001e170f6d7753410c9314c30fcc5508bc61d5b","size":906,"type":"file"},{"mode":"100644","path":"tests/test_previews.py","sha256":"8aabfae38d6f7edea282f91b9c40a36bbbfbdb71c1c078bc7a265b32a40e262f","size":12380,"type":"file"},{"mode":"100644","path":"tests/test_product.py","sha256":"f2b2313ff8fab3b0366c6038b6b34d2d94da3c06c697b1485bd597bbdc911b7f","size":25369,"type":"file"},{"mode":"100644","path":"tests/test_provider_admin.py","sha256":"95d6be8d94deea59289846133e3b650138c55e4e25e90d2ddea6122201079155","size":29988,"type":"file"},{"mode":"100644","path":"tests/test_provider_admin_integration.py","sha256":"be8375cf026f4efe5839380adc5c69e14d83416298a08b13225b3af620c75ad2","size":2847,"type":"file"},{"mode":"100644","path":"tests/test_provider_configuration.py","sha256":"ffaecbbc9c40dd14966e812f02701318ab83c50e9de6451dac0dba568a657968","size":34745,"type":"file"},{"mode":"100644","path":"tests/test_provider_configuration_integration.py","sha256":"d0c5a54e1642277f24a1cbb3276d4d0f64919ace5e6ec12b9469e507b8c2c242","size":2157,"type":"file"},{"mode":"100644","path":"tests/test_provider_conformance.py","sha256":"ef0a21e57246b2eaac8484434c3d13827ca782073d609cbfc3408dbc151d64d5","size":19880,"type":"file"},{"mode":"100644","path":"tests/test_provider_conformance_integration.py","sha256":"579b95ba976ab911a98e922e11d4855b4976643982f9f1b0ecca42337cc692e6","size":2497,"type":"file"},{"mode":"100644","path":"tests/test_provider_discovery.py","sha256":"2331065b0c013fba19884743d299536a041ae7d2cad9cc8726bcc1d235f15853","size":18779,"type":"file"},{"mode":"100644","path":"tests/test_provider_discovery_integration.py","sha256":"61794f0107e6eb9bb40886010a9ad5a75d577a3df0837add362555f436b4cbb8","size":5141,"type":"file"},{"mode":"100644","path":"tests/test_provider_entry_points.py","sha256":"340af1a66f63bee027e3d38dedd6b3d2d96a43e5c4aae0683d39953e445d3121","size":23671,"type":"file"},{"mode":"100644","path":"tests/test_provider_entry_points_integration.py","sha256":"5b9f1cda95df3f1235d07f8d15d6b47f7998ccbcc2e8ed942fd20f0c568237a0","size":2459,"type":"file"},{"mode":"100644","path":"tests/test_provider_file_locations.py","sha256":"7bfbf49b5417dce25d66466381f2115ffc8bc4519d999bdf441892e552700ba6","size":27919,"type":"file"},{"mode":"100644","path":"tests/test_provider_file_locations_integration.py","sha256":"577071710c3abd701aca63bab70d2ccf1db302cce5520c7f092101c52f3968e1","size":3728,"type":"file"},{"mode":"100644","path":"tests/test_provider_inspection.py","sha256":"11d9d95a4d869286629e8c05db56cd152749bd085f2d2241bd76769186c75778","size":11091,"type":"file"},{"mode":"100644","path":"tests/test_provider_installation_integration.py","sha256":"6e0b312d40ecedf246ba22619dc6cfe44a8ea12183d17e6d18557320f9477dbd","size":1919,"type":"file"},{"mode":"100644","path":"tests/test_provider_installation_qualification.py","sha256":"82c8bd44068e07044d16921a90e6a7c7784089337f8b7b814763538e22a03fde","size":12601,"type":"file"},{"mode":"100644","path":"tests/test_provider_invocation.py","sha256":"222c38317344463f3234225ddcc14dc072c3e2ac4509092a5fbd3e7a0793fc16","size":29583,"type":"file"},{"mode":"100644","path":"tests/test_provider_invocation_integration.py","sha256":"5816808d7252fd87b6333aa18e3cba474df581d50c102ac364a808c316369234","size":2570,"type":"file"},{"mode":"100644","path":"tests/test_provider_limits.py","sha256":"e7fad61b3b699ec2708d4ad01d954105d4925f62aa58ced34cd599084f230ded","size":8121,"type":"file"},{"mode":"100644","path":"tests/test_provider_registry.py","sha256":"30e5a5f02c7f39e4f71b5698b41014986adc60709c477572aad3c734507db87b","size":28434,"type":"file"},{"mode":"100644","path":"tests/test_provider_registry_integration.py","sha256":"157957049c54efb74713089b6b2db82f7077d9a697f94c1365438a546bab03d7","size":2449,"type":"file"},{"mode":"100644","path":"tests/test_provider_resolution.py","sha256":"71435f40f45eccecac57ab4baebd358c8a36d731af8e1831b02d05c7c9f28546","size":33855,"type":"file"},{"mode":"100644","path":"tests/test_provider_resolution_integration.py","sha256":"93e9e9b401955e4c62c3679db0423b563494d416ce11768609400c0d343c3467","size":2648,"type":"file"},{"mode":"100644","path":"tests/test_provider_results.py","sha256":"369b442306c3774db93f461577f380c24320e866b8e342e4a0bd779ccefba4a4","size":22523,"type":"file"},{"mode":"100644","path":"tests/test_provider_results_integration.py","sha256":"5656b3d318c7c23c1a13e2cc968ef42134fee630fd9270f5bc46ec60fb96852e","size":2336,"type":"file"},{"mode":"100644","path":"tests/test_provider_runtime_integration.py","sha256":"df77240d84ca9d67d836ef2db42bcf820ae534e06615c3892092d2c75442d561","size":2518,"type":"file"},{"mode":"100644","path":"tests/test_provider_runtime_qualification.py","sha256":"e98b09f420b3efabd9e6a5cedefe9a9692094eaa6a69af436d69b8d9600f00b4","size":13065,"type":"file"},{"mode":"100644","path":"tests/test_provider_sdk.py","sha256":"49cbc3c601218d52d38a485ced9ab03065653a96563367e23604eea655d5e153","size":20531,"type":"file"},{"mode":"100644","path":"tests/test_provider_sdk_integration.py","sha256":"20d780fb4f2519045b9b2a50edc6b3cec1ea937d64a26d2b0b60a83fc33c3770","size":2474,"type":"file"},{"mode":"100644","path":"tests/test_provider_transport.py","sha256":"7a11611d4b4928b798c13a80432502dd79c298ee9cc49ed2ad81cd6184781fb8","size":12620,"type":"file"},{"mode":"100644","path":"tests/test_provider_trust.py","sha256":"761327b4095b6a691012e7bad559510368d669d8bf75d63e616f166d5ae5ca8f","size":29151,"type":"file"},{"mode":"100644","path":"tests/test_provider_trust_integration.py","sha256":"1fa23df99138b113c686447c18aaf4c954440f5d0cf20e09565f452f1dbd5f3b","size":2403,"type":"file"},{"mode":"100644","path":"tests/test_provider_worker.py","sha256":"0d8598d285e31b6e2f7d7c81512ae25573235953d4b8db3471353852a7d0b31b","size":20668,"type":"file"},{"mode":"100644","path":"tests/test_provider_worker_bounds.py","sha256":"2e0e1c211c838bf833a00a57eb21af1c991d49e3ee87aecb96a1a44cb5be7d61","size":20915,"type":"file"},{"mode":"100644","path":"tests/test_provider_worker_integration.py","sha256":"6e4a4226349dd07730fd923e6c47e21881edca9f93e4caaf91c3cec6a7ed5bd0","size":2326,"type":"file"},{"mode":"100644","path":"tests/test_provider_worker_limits_integration.py","sha256":"482a07e49683b4a14316accac31592678555d89c0a86659b1eaec77f9200f81c","size":2241,"type":"file"},{"mode":"100644","path":"tests/test_provider_worker_protocol.py","sha256":"f97c2e9ffe0d9e6990b33cc96da270fa3e8926b13b5517677312b89328204a30","size":13031,"type":"file"},{"mode":"100644","path":"tests/test_release_tools.py","sha256":"165b24db5d7962829863aa17b105d274e24b3625ffbf147c344e7bc085a6573a","size":13318,"type":"file"},{"mode":"100644","path":"tests/test_removal.py","sha256":"897118dacde8b20952e1ebb24dee2747bc956dff79a23ce66e989a138aaca195","size":23307,"type":"file"},{"mode":"100644","path":"tests/test_reopen.py","sha256":"7534a8c365abe9551660b7819c26ed30c34b0739988a728c90c76faa38cdab52","size":10056,"type":"file"},{"mode":"100644","path":"tests/test_restore.py","sha256":"5176663409da1bb4f004ef853841541b3f3795e8495c7603a2c6dc27f8538ab0","size":11868,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_acceptance.py","sha256":"230514b25678ae372e1e6594727a39e944723756fa03f43b46efeb28bfe59df4","size":10102,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_barriers.py","sha256":"bf4bc1ef22d0f05ab20f9a990f746021537ea205d6a451a48958d0479f90b48b","size":6323,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_cli.py","sha256":"7d0112656e585e819dfa8804496ad670f4e37ac8da3ce9292fdc3b66fd95fef5","size":16392,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_completion.py","sha256":"dda5b5d1f41a38f7a951aa6fff7c3e781c1d7be3c2ddeca4a0d5775ed90aeeb3","size":7328,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_documentation.py","sha256":"4661530c4fee1896a50bcb5c89f85f3085752bb9d35fd784d5009085d0caf343","size":3182,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_editors.py","sha256":"0af0f339847217ce8319aab0df4c4650d04f7055aa5d85cd5cae8236d3dbf2ea","size":5180,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_inputs.py","sha256":"f669af2f88e163a8bdb408709c7e3c55fb5ec58b6ec2a5dd25a6ec5565de2400","size":11733,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_integration.py","sha256":"b1eca90c843016b9cb874293ec30bad0bf37dbbdad1cf3df99aae10574fdd27d","size":5664,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_qualification_integration.py","sha256":"ac54d1e4817794ea829345e4960f5d759e15f89e5a91d9da0ee7bbc5fb45c8cf","size":6390,"type":"file"},{"mode":"100644","path":"tests/test_sequence_move_qualification_recovery.py","sha256":"7a1e02fe44d143dfb7baf5f604bb093203a8f22956f6ab8f196dda37b3df18b9","size":13701,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_barriers.py","sha256":"e5b88c5eadceb7c9d9f5212c326080229c92476892caead5db10346373eb6e41","size":7735,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_composition.py","sha256":"0af52e2127f3b9bc239da5f2112a09575d2a8f3f6ad7fb9d584cff1ccea1a842","size":18319,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_composition_barriers.py","sha256":"ea3083e71aae8cbee53b9d8213fbf9e17263f008f22c88ac21f2750efe770468","size":4881,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_composition_compatibility.py","sha256":"e88c08892f6d52d1e4c1f5e15333967e620d22ced94101a2a93015eaccf19de0","size":3816,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_composition_integration.py","sha256":"afcc5996afef41aaaf9b781bf010e697b121f3c2952c1528294ac40cea0ccc4a","size":5523,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_composition_publication.py","sha256":"4ef92c50158e269ef1975aa9ca07cc4c1628db6a75c4985784139e742bfacd3b","size":12501,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_contract.py","sha256":"a5ebe978eacf7880aff471d6b5b31902bc3292515346fc356b90e4ddbf69014f","size":20651,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_engine.py","sha256":"05b1dce9762938241960e5c97889af0f63147b03a413a67aaa3c2375bbef1715","size":21376,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_graph.py","sha256":"3ccb110c413a70728f20c9484c9ef6965cb81b9efe1e1c0c6db5eda0210ed4a5","size":21835,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_graph_freshness.py","sha256":"8285cbe24ce958bc7d4b10eeb46dd02b09f29f676898e28531e0406386343cd4","size":12976,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_graph_integration.py","sha256":"e83cd5d07e90c10f908b70990ab7753469a9cff8a68ebfb2e2c2341f2a908192","size":5451,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_inputs.py","sha256":"2022f21bfb5b9f1494b367ebaa4c8c36f303b5b445646e569dda92f292f0ba0f","size":6923,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_integration.py","sha256":"1d1e9aabd9f0b03213c29cc5d059b6944e7fcfc4bb413fb5b35170051166a393","size":5066,"type":"file"},{"mode":"100644","path":"tests/test_sequence_transfer_publication.py","sha256":"05f0fe657b5ff8554a4f8acfacc0cfbbea432b7f0c96162dc06e622747e7fd2c","size":13541,"type":"file"},{"mode":"100644","path":"tests/test_sequences.py","sha256":"7c9e59d6889f93942425a25ae7469c624f10cf15a03a6ad1c6af08a08955a4bc","size":17804,"type":"file"},{"mode":"100644","path":"tests/test_shell_completion.py","sha256":"10c37b3f89316a5c150df2126819d461621ef54727817ebef8b0bb7e0ee6225b","size":10307,"type":"file"},{"mode":"100644","path":"tests/test_snapshots.py","sha256":"c38d73b4d89008d6a4c7dea1bb93a8eede041bdc7dec44962cd76d7b6a5becad","size":8211,"type":"file"},{"mode":"100644","path":"tests/test_task_history.py","sha256":"5c29ec87be98ea9774a1a710931fc5101aa7d96f2905b72b02412ecffabbe30e","size":8147,"type":"file"},{"mode":"100644","path":"tests/test_text_input.py","sha256":"86d6e69bf78cf0b6c4b01a95b6d419e09951a7c743438eca511d5887cec90617","size":10522,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_acceptance.py","sha256":"2c1d6366b6f1b16f83a2445306d475e73e9b3f2370c9ae69aa77acf016e931f7","size":16160,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_capture.py","sha256":"243184ca711f8c2512ac7831b88125de51353805356caf458c46558b538c642a","size":19185,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_capture_cli.py","sha256":"ba6647f24660828eee74245a3ccd4116a01b95142ca39b22e3a1e52e7d3c03d0","size":22011,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_capture_integration.py","sha256":"007605b3c7a430352a9d2a126f7ce531e2230adbc1606ea842b3cf67b19c405b","size":6429,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_commitment_cli.py","sha256":"febc1ec3ca689a2c207f37d12ac7833deefb70f86ba4a1fb5c8e0b0e86ad3a95","size":18885,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_commitment_freshness.py","sha256":"0ca379733067802283fbf9247a553c54e6ce80aa18717c6c07d605c623c09d16","size":9431,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_commitment_inputs.py","sha256":"f8249a9127a5c33a5dc270728a1e77a2cde5aa4cf5ffff620cb7193270130324","size":11604,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_commitment_integration.py","sha256":"cf06d600a7d37a147c42cb770fe7cebc2e27c5fc12777433e3ad67e67dd3ed3a","size":6188,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_commitment_recovery.py","sha256":"8cb2af38d71bdc730f1bb4f3e0eb9e283d695b627f0af6b96f935e103149abfa","size":11419,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_creation_recovery.py","sha256":"a1fa35d69e5e5c6ebf0e4e7bab10e86fb6da4bde0b6ffb855375e6569cc46581","size":17288,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_lifecycle.py","sha256":"d6f72389c0c090d1ba691b44502d6b9484d16d8adbe9ea19d6cbb894f07334df","size":15422,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_lifecycle_freshness.py","sha256":"6d322e2c2fc542dea73ba1bbbc788cdc8f335ee773d66e03effd33537d9d886c","size":8674,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_lifecycle_integration.py","sha256":"8091509dbc7dead50cfdea1449faaa15c76d0479c340c5d927c74f88d5cd4b25","size":5942,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_lifecycle_interchange.py","sha256":"9fd3bab51b974f16100788c076b904133ac342c5853c93d079678dc4d8daa3dd","size":9826,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_lifecycle_qualification.py","sha256":"489a9f3e5906a4171227511184417cd306573a7f15bd99df5c07881b1b0fd18c","size":4904,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_lifecycle_recovery.py","sha256":"46a2cf07745c8d399cebe346467e08435a0c87af3ff1f9404ae458f8d9e05516","size":17919,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_qualification_differential.py","sha256":"06f8ec2c90380901bf3b9f606ab5a54f7f4ce652187659f10d0f76f749b49417","size":9618,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_qualification_integration.py","sha256":"e22529b7489f087eb4d09624a0615d8cfdfb7db92deb0be2db15a3ab482266d9","size":7231,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_review.py","sha256":"c17dc67275f26124f10ab8eaccb6a7df87ccc577a18701a67ec32783e83af9c9","size":12876,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_review_cli.py","sha256":"8f9ca4a33e5020724cea12297fc5055fbb785325dcf2834427531b2aaec75e79","size":10517,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_review_integration.py","sha256":"95720abf759d950e97acf6099d1fa7bccdccf9aeddec9c9312bbcc9b9334edd3","size":6124,"type":"file"},{"mode":"100644","path":"tests/test_unplanned_review_views.py","sha256":"6fd2571e6c0205581d78bdb5b232eb4420f3e4c2c85a1d8d73b2daee5fe05776","size":10292,"type":"file"},{"mode":"100644","path":"tests/test_validation.py","sha256":"f89a2aed7ec05ea8d47bfaaa2ac537ad77dabcf47a94632d5fe82ca11591835c","size":4369,"type":"file"},{"mode":"100644","path":"tests/test_waiting_integration.py","sha256":"17d1575787d80845c9555378a3318392921c47e17e06969a8ec2df1bba3c4d90","size":747,"type":"file"},{"mode":"100644","path":"tests/test_workflow.py","sha256":"55f227371f37ce94db62bde8a3145be6671a1d421cb866ded9c9f8c84c541baf","size":52781,"type":"file"},{"mode":"100644","path":"tests/test_wrapper.py","sha256":"50ca2e9c90de34bb33b9022ac899ba0a594071aa2c2c02055afe28b5f07d699b","size":7726,"type":"file"},{"mode":"100644","path":"tests/unplanned_capture_scenario.py","sha256":"dd2d37bc0c644e08bbaee9d2f146f95f189cbec4a29c7edba9373ebe6277df0b","size":12917,"type":"file"},{"mode":"100644","path":"tests/unplanned_commitment_scenario.py","sha256":"1cd43ab6e4b6a6933fcb1f22e2bee43be8b8958fe59b355dc83ea30fbe976c26","size":9477,"type":"file"},{"mode":"100644","path":"tests/unplanned_commitment_support.py","sha256":"c1a2235913a3375e157f54af8143f89eb49518f8bf177175c2fc3704f74b4b5a","size":2382,"type":"file"},{"mode":"100644","path":"tests/unplanned_lifecycle_scenario.py","sha256":"c5aa4dd0c1ae5376c37042193eabb70d31a1601cf7f0208af96936cdd1545a02","size":10403,"type":"file"},{"mode":"100644","path":"tests/unplanned_lifecycle_support.py","sha256":"1c2df101f4022d0e386567437af52c8b057c73104db80308edb22cda82bbc3d4","size":3470,"type":"file"},{"mode":"100644","path":"tests/unplanned_qualification_scenario.py","sha256":"cce8a3c959d39f446995ba5b5498b520dfbfca2c9359630abf9a84088dc5976d","size":21351,"type":"file"},{"mode":"100644","path":"tests/unplanned_review_scenario.py","sha256":"ab61d8303986367c6f5817eb148e12c21d8170ccabf27cf12065626123234f57","size":10542,"type":"file"},{"mode":"100644","path":"tests/waiting_scenario.py","sha256":"3dfb1d12f408fe82b5a0bb82e66aa3cbf8f9bd65cf3766abd2c962a87e322776","size":8049,"type":"file"}],"payload_sha256":"7a90355f1371b0f37ad1970f4cdc081b02bba2a7888947a3e5ced03d5791774b","project_id":"17b14b46-6c6d-4098-a1d7-62a09256d45b","request_id":"7262462a-a118-417d-b949-1668587339ef","resolved_tests":[{"detail":"Corrected the test source ID api-adaptive-thinking to the actual api-thinking-steering record. Replaced a nonexistent serialized span assertion with stronger checks: SDK start/end are None and the host JSON has exactly code/message/severity with no offsets. Clarified the document accordingly. No grammar, capability or expected raw corpus case was weakened or changed. The same 39-test suite passes both from source (1) and from the built/extracted sdist (11).","resolved_by":[1,11],"test_index":0},{"detail":"The optional root check --generated was a broader G18.1 probe, not an 18.01 fixture criterion. Index 8 proves every runtime byte and all six protected tracker files equal the immutable input; the only view drift is two pre-existing live-planning summary lines. It corrects the check setup using a freshly synchronized disposable tracker copy and reruns the identical check --generated algorithm successfully, without editing any protected payload file or relaxing an assertion. Index 9 also passes the ordinary root check (159 tasks, 133 managed records, no warnings). The original root TODO.md remains stale and is explicitly NOT reported as repaired or as a G18.1 gate pass; this is a scoped diagnostic disposition plus successful isolated rerun, not an environment exception or a skipped applicable task test.","resolved_by":[8,9],"test_index":5}],"schema_version":1,"snapshot_sha256":"70afb470f8476a4efbb95b31e69557aaebdf6c2c119ce49af389c9fcc44dfc17","status":"complete","task_id":"18.01","tests":[{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_claude_grammar_contract.py"],"cwd":".","exit_status":1,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-00","outcome":"failed","reason":"First focused run: 39 tests, two harness errors (wrong source-record key and assumed diagnostic span field). All 366 raw corpus expectations already matched. Corrected the assertions/documentation to the existing source IDs and SDK start/end serialization; successful reruns at indices 1 and 11."},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_claude_grammar_contract.py","--json-report","/mnt/data/audit/claude-focused.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-01","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_model_override_contract.py","--json-report","/mnt/data/audit/native-contract.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-02","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_provider_sdk.py","--json-report","/mnt/data/audit/provider-sdk.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-03","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_provider_results.py","--json-report","/mnt/data/audit/provider-results.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-04","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","-m","queuetie","check","--generated"],"cwd":".","exit_status":2,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-05","outcome":"failed","reason":"Optional broader generated-view probe found the immutable baseline TODO.md lacks two live-planning summary lines. Protected tracker files cannot be edited; this G18.1-level probe is not an 18.01 acceptance requirement. See the later provenance/isolated-generation rerun; root staleness remains disclosed."},{"argv":["/opt/pyvenv/bin/python","-B","-c","import sys, platform, importlib.metadata as m; print(sys.executable); print(platform.platform()); print(\"Python\", platform.python_version()); print(\"setuptools\", m.version(\"setuptools\")); print(\"jsonschema\", m.version(\"jsonschema\"))"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-06","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","-c","from pathlib import Path; import difflib; from queuetie.tracker import Tracker; t=Tracker(Path.cwd()); print(\"head\",t.head); print(\"\".join(difflib.unified_diff(t.file_bytes(\"todo\").decode().splitlines(keepends=True),t.markdown().splitlines(keepends=True),fromfile=\"protected TODO.md\",tofile=\"read-only computed TODO.md\")))"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-07","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/audit/check_generated_fixture.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-08","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","-m","queuetie","check"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-09","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/audit/check_claude_schema.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-10","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/audit/check_claude_sdist.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-11","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/audit/check_payload_tree.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-12","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","-c","import sys, platform, importlib.metadata as m; print(sys.executable); print(platform.platform()); print(\"Python\", platform.python_version()); print(\"jsonschema\", m.version(\"jsonschema\"))"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-13","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_claude_grammar_contract.py","--json-report","/mnt/data/recovery/claude-focused.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-14","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_model_override_contract.py","--json-report","/mnt/data/recovery/native-contract.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-15","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_provider_sdk.py","--json-report","/mnt/data/recovery/provider-sdk.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-16","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","scripts/test.py","--pattern","test_provider_results.py","--json-report","/mnt/data/recovery/provider-results.json"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-17","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/recovery/validate_recovery.py","/mnt/data/recovery/prior-result.zip"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-18","outcome":"passed","reason":null},{"argv":["/opt/pyvenv/bin/python","-B","/mnt/data/recovery/finalize_repair.py"],"cwd":".","exit_status":0,"log_path":".projector/runs/18.01/323521a3-5b2d-4b84-83c6-9351da37a6e6/notes.md#test-19","outcome":"passed","reason":null}],"verification_exceptions":[]}
<!-- /task-completion: 18.01 cycle=d8207bb2a9f84064a2a5377faadfdc39 2c23ca20a7cf7ca3c06e89d86c7a6363bae6005e4c3ecd36bc734f76fe326fe8 -->

