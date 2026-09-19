# Plymux completed work

<a id="todo-01-01"></a>
## 01.01 — Establish the actual tmux source baseline

Completed 2026-09-05. Canonical task: [TODO 01.01](TASKS.md#todo-01-01).

- Obtained the full upstream Git history with pristine tmux 3.7c at commit `e476c1230b958df0cb12977517d24b3dc931375b`; pinned annotated tag and source identities in [upstream/tmux.toml](upstream/tmux.toml).
- Added [fetch-tmux.py](scripts/fetch-tmux.py); initial clone, repeat reuse, and post-build verification passed without changing tracked upstream source.
- Recorded [history preservation, fork/update procedure, notices, and patch ledger](upstream/README.md). Retained the upstream fixtures and notices with the full checkout; product extraction will preserve applicable per-file notices in tracked source.
- [Build baseline](doc/BUILD-BASELINE.md) records the additional installed Rust/C tools, successful Rust/C smoke, upstream build, and isolated-server check.

The owner subsequently requested [D-20](doc/DECISIONS.md#d-20): merge the selected release into the main repository while preserving both ancestries. All 43 existing paths remain; all 326 tmux paths are imported, with only `.gitignore` combined. Source files and their modes remain unchanged from tmux 3.7c; the combined graph preserves our root and both pre-existing tmux roots. The separate pristine reference remains optional.

E-01 and task 01.02 remain open for their wider inventories/build/platform work. No Group 01 testing gate or application feature is marked complete.

<a id="todo-01-02"></a>
## 01.02 — Record the initial build and platform contract

Completed 2026-09-05. Canonical task: [TODO 01.02](TASKS.md#todo-01-02).

- Delivered the edition-2024 Cargo workspace/lock, safe wrapper over unchanged retained C `strtonum`, developer/CI entrypoints, and debug/release/C-UBSan configurations. Recorded the owner-approved Debian 12 x86-64 host target; macOS is deferred.
- Passed `cargo generate-lockfile --offline`, `python3 scripts/build.py check`, `python3 scripts/build.py build --profile release`, and `python3 scripts/build.py check --profile c-sanitize`. These cover formatting, Clippy, the focused bounded-number FFI case, and linked examples; C UBSan does not instrument Rust.
- Passed `python3 scripts/build.py upstream --profile release` (reports `tmux 3.7c`) and `python3 scripts/build.py doctor`. A clean source copy in a path with spaces passed `scripts/build.py check` using Debian Python 3.11.2. An isolated missing-compiler invocation failed as expected; retained source/build files remained unchanged.
- Build identity: `8ad87dba` plus 01.02 additions, Rust 1.98.1/GCC 12.2.0. Root tmux binary SHA-256: `7bb422931b0d4a3805448ea812cfac941abf9846e935de0cd9102eb5947ce9a3`. [Build evidence](doc/BUILD-BASELINE.md#0102--product-build-and-accepted-initial-target) records input hashes, commands, logs, and limits; [core documentation](crates/plymux-core/README.md) identifies later model/native/installation owners.

This completion supersedes the earlier 01.01 entry's pending-01.02 note. E-01 remains in progress; all G01 testing and delivery gates remain pending. Hosted CI and full group campaigns were not run. No additional tests ran during completion recording.

<a id="todo-01-03"></a>
## 01.03 — Inventory upstream test evidence

Completed 2026-09-05. Canonical task: [TODO 01.03](TASKS.md#todo-01-03).

- Delivered the [pinned inventory and integration ownership](doc/UPSTREAM-TEST-INVENTORY.md), covering 35 regression scripts, four fuzz targets, fixtures and historical tooling with 91 original Git blob/SHA-256 identities. Preserved upstream bytes and added an isolated unchanged-script runner with private sockets, timeout/interruption cleanup and incremental results.
- `python3 scripts/upstream-tests.py --case has-session-return.sh --case new-session-environment.sh`: both passed; evidence `build/upstream-tests/run-5v5u8z78/results.json`.
- `python3 scripts/upstream-tests.py --case new-session-environment.sh --timeout 0.05`: expected timeout, exit 1; evidence `build/upstream-tests/run-toh0bxb5/results.json`. Sending SIGTERM 0.15 seconds after the same case's evidence announcement produced exit 130 and `interrupted` in `build/upstream-tests/run-inohe6de/results.json`. `python3 scripts/upstream-tests.py --all` correctly refused with exit 2 while Group 01 implementation remains open.
- Verified on `af9b2eaa` plus 01.03 changes, using the unchanged tmux 3.7c release binary at `build/tmux-root-release/tmux`, SHA-256 `7bb422931b0d4a3805448ea812cfac941abf9846e935de0cd9102eb5947ce9a3`. All 91 inventoried files matched the pinned upstream commit; Python syntax, documentation links/structure, epic consistency, whitespace and documentation checksums passed.

G01.1 owns the pending full upstream baseline and resolving the Clang/libFuzzer prerequisite before fuzz execution. All Group 01 testing/delivery gates and E-01 remain open. No additional tests ran during completion recording.

<a id="todo-01-04"></a>
## 01.04 — Build a repeatable workload and measurement harness

Completed 2026-09-06. Canonical task: [TODO 01.04](TASKS.md#todo-01-04).

- Delivered the [real-PTY workload harness](bench/README.md), separate producer/client traces, deterministic fixture hashes, server CPU/RSS measurements, latency distributions, resize/shutdown observations, and release comparison with warmup/incomplete/instrumented evidence rejection. [Focused evidence](doc/BASELINE-MEASUREMENTS.md) records commands, artifacts, metric limits, repaired resize/cleanup defects and later integration owners.
- Passed `python3 bench/measure.py --case controls --case output --case history --profile release --lines 64 --samples 5` (`run-k5js5eln`) and `python3 bench/measure.py --case hidden --case latency --case resize --case shutdown --case unicode --profile release --lines 64 --samples 5` (`run-ektzns13`). Reports are under `build/measurements/<run>/report.json`.
- Passed `python3 bench/measure.py --case latency --profile release --lines 16 --samples 3 --warmups 1` (`run-ehvk1hl5`) and `python3 bench/measure.py --case resize --profile release --lines 16 --samples 3` (`run-yh6eenzt`). SIGTERM during a latency run correctly produced exit 130 and `interrupted` (`run-l9q63rb0`); `python3 bench/measure.py --case resize --profile release --lines 16 --timeout 0.000001` correctly failed with a recorded timeout (`run-7a2jlc_y`).
- `python3 bench/measure.py --gate --profile release` correctly refused while Group 01 implementation remained open. `python3 bench/compare.py build/measurements/run-ehvk1hl5/report.json build/measurements/run-ehvk1hl5/report.json` correctly rejected insufficient repetitions. `python3 bench/test_compare.py` passed two focused tests; `python3 bench/test_cleanup.py` passed one real-PTY trace-overflow cleanup regression. Python syntax, documentation links/structure, epic consistency, whitespace and checksums passed; completion review verified recorded artifact hashes against actual files.
- Build/result identity: `d554c20ea490573f4604affa303fa788345eb9dc` plus 01.04 additions, unchanged tmux 3.7c release binary at `build/tmux-root-release/tmux`, GCC 12.2.0 with `-O2 -g`, SHA-256 `7bb422931b0d4a3805448ea812cfac941abf9846e935de0cd9102eb5947ce9a3`.

G01.1 reproduction, G01.3 repeated measurements/threshold acceptance, and all other Group 01 gates remain pending; E-01 remains in progress. Reduced smoke measurements are not a stable performance baseline. No full campaign or additional test ran during completion recording.

<a id="todo-01-05"></a>
## 01.05 — Refine all 18 upstream retention records

Completed 2026-09-06. Canonical task: [TODO 01.05](TASKS.md#todo-01-05).

- Refined all 18 [retention records](doc/UPSTREAM-RETENTION.md#audit-identity-and-limits) with pinned functions/callers, globals/types, native lifetimes, I/O/scheduling dependencies, proposed splits, interim/final owners, required evidence and replacement triggers. Four bridge entries identify authority, structural bounds, required configured limits and last consumers for grids, history/readers, scheduling/terminal contexts and test-only old-engine use.
- Verified every file in the [59-file source manifest](upstream/retention-sources.json) using SHA-256/current bytes, `git rev-parse <pin>:<path>` and `git show <pin>:<path>`. The exact repeatable Python check is documented in [upstream instructions](upstream/README.md#retention-audit-identities); all identities matched tmux 3.7c commit `e476c1230b958df0cb12977517d24b3dc931375b`.
- Focused static checks passed: all 18 canonical U-records contain their audits; 40 Markdown files/3,880 local links resolve; epic mirrors and 114 dependency edges agree and remain acyclic; JSON parses; `git diff --check` and `sha256sum -c SHA256SUMS` from `doc/` pass (35 entries). Source review distinguishes disabled SIXEL/utf8proc in the recorded release from inspected, unexecuted codec code.
- Audit identity: Plymux `29a7bd14` plus 01.05 documentation/manifest changes. No upstream C changed, no new executable was built, and no application suite ran. Existing build and focused behavioral results remain separately recorded under 01.02–01.04.

G01.1/G01.3 baseline and foundation review, all other Group 01 gates, and E-01 remain pending. Group 04 and later named consumers must implement/enforce numeric bridge budgets and prove actual extraction/retention fit; this source audit does not close those obligations. No additional checks ran during completion recording.

<a id="todo-01-06"></a>
## 01.06 — Define durable identities and state placement

Completed 2026-09-06. Canonical task: [TODO 01.06](TASKS.md#todo-01-06).

- Delivered the safe Rust [state model](crates/plymux-core/src/model.rs): distinct namespace/serial IDs, actual ownership and slots, shared resources, explicit reference bindings, logical clients versus connections, independent presentation occurrences, and saved preference copies. Geometry, focus, wrapping, selection and scroll remain per-view. [Model contract](crates/plymux-core/README.md#state-placement-model-0106) records integration owners and limits.
- Passed `cargo test --offline --locked -p plymux-core --test state_placement` (2 tests) and `cargo test --offline --locked -p plymux-core --lib model::tests::identity_round_trip_and_exhaustion_never_reuse_an_id` (1 test). These verify shared-source edits with independent repeated views, reference homes, rename/profile isolation, invalid IDs/placement, and identity decoding/exhaustion without reuse.
- Passed `cargo clippy --offline --locked -p plymux-core --lib --test state_placement -- -D warnings` and `cargo fmt --all -- --check`. Focused documentation review checked 40 Markdown files/3,892 local links, epic mirrors and 114 acyclic dependency edges; `git diff --check` and `sha256sum -c SHA256SUMS` from `doc/` passed (35 entries).
- Build/result: `1a4f5b2e` plus 01.06 additions, Rust 1.98.1 dev profile on x86_64 Linux. Completion review inspected actual code, task and evidence and found the item complete. No terminal producer, persistence service or native-loader result is claimed.

01.07–01.10 retain lifecycle, borrowing, anchors/profile compatibility and replay-fixture work. G01.2 model stress, G01.4 combined delivery and all other Group 01 gates remain pending; E-02 remains in progress. No additional tests ran during completion recording.

<a id="todo-01-07"></a>
## 01.07 — Encode ownership and lifetime operations

Completed 2026-09-06. Canonical task: [TODO 01.07](TASKS.md#todo-01-07).

- Delivered explicit [lifecycle operations](crates/plymux-core/src/model/lifecycle.rs): create/embed and new content, identity-preserving reparent, independent view split/close, disconnect, subtree deletion and resource-aware cloning with internal reference remapping. Content survives zero clients; deleted targets stay ID-bound/unresolved. Reference expansion detects cycles and preserves binding identity. [Contract and integration owners](crates/plymux-core/README.md#ownership-and-lifetime-operations-0107) distinguish model behavior from later runtime delivery.
- `cargo test --offline --locked -p plymux-core --test lifecycle --test state_placement` passed the initial five lifecycle and two affected state-placement cases. `cargo test --offline --locked -p plymux-core --lib model::lifecycle::tests::batch_allocation_failure_leaves_content_and_clone_unpublished` passed one allocation-failure case. `cargo clippy --offline --locked -p plymux-core --lib --test lifecycle --test state_placement -- -D warnings` passed after repairing its initial warning.
- Completion inspection reproduced stale descendant liveness after binding deletion. The focused `cargo test --offline --locked -p plymux-core --test lifecycle deleted_binding_invalidates_descendants_and_rejects_new_occurrences` failed before repair, then passed, including added native-retarget/parent-cycle assertions. After repair, `cargo test --offline --locked -p plymux-core --test lifecycle` passed all six cases; `cargo test --offline --locked -p plymux-core --test state_placement` passed both cases. `cargo clippy --offline --locked -p plymux-core --lib --test lifecycle -- -D warnings` and `cargo fmt --all -- --check` passed. [Repair evidence](crates/plymux-core/README.md#0107-repair-unresolved-occurrence-ancestry) records ancestry validation for status/open/split/expand while independent roots remain live.
- Build/result: `0f6f4781` plus 01.07 additions and repairs, Rust 1.98.1 dev profile on the accepted x86_64 Linux host. Documentation review checked 40 Markdown files/3,903 local links and epic consistency; `git diff --check` and `sha256sum -c SHA256SUMS` from `doc/` passed (35 entries). Completion review inspected the repaired code and evidence and found the item complete.

01.08–01.10 retain borrow contexts, anchors/profile compatibility and canonical replay work. Group 02 owns publication; Group 03 owns layout reconciliation; Groups 04–06/09–10 own live providers, clients and restoration. G01.2/G01.4 and all other Group 01 gates remain pending; E-02 remains in progress. No additional tests ran during completion recording.

<a id="todo-01-08"></a>
## 01.08 — Prove borrowable storage before fixing public layouts

Completed 2026-09-06. Canonical task: [TODO 01.08](TASKS.md#todo-01-08).

- Delivered safe [borrowing contexts](crates/plymux-core/src/model/borrowing.rs) over actual model storage: shared content with a mutable selected view, dynamically selected disjoint object pairs, and scoped exclusive world access with separate typed plugin state and declared dispatch effects. No unsafe storage/borrow-splitting seam was introduced. [Contract and integration owners](crates/plymux-core/README.md#borrowable-storage-0108) record acquisition costs, lifetime limits and later audit obligations.
- `cargo test --offline --locked -p plymux-core --test borrowing` passed two runtime cases covering actual field access, delegated borrows, independent views, plugin/effect edits, retained owned snapshots, identity-preserving moves, dynamic pair order/alias checks and stale-target rejection.
- `python3 crates/plymux-core/tests/check-borrows.py` compiled the valid owned-copy control and verified compiler rejection of overlapping mutation (`E0499`), callback-borrow escape (`E0521`) and reparenting during a live shared borrow (`E0502`). `cargo clippy --offline --locked -p plymux-core --lib --test borrowing -- -D warnings` and `cargo fmt --all -- --check` passed.
- Build/result: `8a89e92a` plus 01.08 additions, Rust 1.98.1 dev profile on the accepted x86_64 Linux host. Source review found no concrete borrowing defect. Documentation checks covered 40 Markdown files/3,915 local links, epic mirrors and 114 acyclic dependency edges; `git diff --check` and `sha256sum -c SHA256SUMS` from `doc/` passed (35 entries). Completion review inspected the code and evidence and found the item complete.

01.09/01.10 retain anchors, selector compatibility and canonical replay work. Group 02 owns loaded-native ABI, publication and panic/reentrancy policy; Group 04 owns retained-C resource safety. G01.2/G01.4 and all other Group 01 gates remain pending; E-02 remains in progress. No additional tests ran during completion recording.

<a id="todo-01-09"></a>
## 01.09 — Model source, annotation, and selector identities early

Completed 2026-09-06. Canonical task: [TODO 01.09](TASKS.md#todo-01-09).

- Delivered [source and entry identity services](crates/plymux-core/src/model/identities.rs): revision-aware source anchors/affinity, namespace and scoped annotation identities, tagged projection mappings, exact workspace name/ID/full-ownership-path resolution, atomic model entry binding and profile compatibility. Source coordinates remain distinct from display cells and server endpoint configuration. [Contract and integration owners](crates/plymux-core/README.md#source-and-entry-identities-0109) record explicit stale-anchor invalidation and remaining rendering/durability work.
- `cargo test --offline --locked -p plymux-core --test identities` passed two focused cases covering empty/EOL/UTF-8 boundaries, invalid edits, stale annotations/projections, shared versus view-local annotations, source fidelity, namespace cleanup, ambiguous/full-path entry, independent profile copies and identity through rename/move/deletion/name reuse.
- `cargo clippy --offline --locked -p plymux-core --lib --test identities -- -D warnings`, `cargo fmt --all -- --check` and `cargo check --offline --locked -p plymux-core --tests` passed. The last command compiled test targets without running a suite.
- Build/result: `0b5734ef` plus 01.09 additions, Rust 1.98.1 dev profile on the accepted x86_64 Linux host. Documentation checks covered 40 Markdown files/3,926 local links, epic mirrors and 114 acyclic dependency edges; `git diff --check` and `sha256sum -c SHA256SUMS` from `doc/` passed (35 entries). Completion review inspected the actual task, code, diff and evidence and found the item complete.

01.10 owns canonical replay fixtures. Groups 03/05/06 retain actual annotation rendering, source-provider/selection integration and ordinary entry clients; Groups 09/10 own durable restore and remapping. G01.2/G01.4 and all other Group 01 gates remain pending; E-02 remains in progress. No additional tests ran during completion recording.

<a id="todo-01-10"></a>
## 01.10 — Create executable model fixtures and traceability

Completed 2026-09-06. Canonical task: [TODO 01.10](TASKS.md#todo-01-10).

- Delivered the shared [canonical fixture and workload](crates/plymux-core/tests/support/model_fixture.rs): three nested workspaces/three sessions, two roots, a reference occurrence and repeated content in one client. Deterministic and seeded operations check ownership, independent views, resource lifetimes and stale identities; the [replay executable](crates/plymux-core/examples/model-replay.rs) supports bounded trace replay and failure-preserving deletion reduction. [Scenario evidence and integration owners](crates/plymux-core/README.md#canonical-fixture-and-replay-0110) cover S-01/S-02/S-03/S-14/S-16/S-20/S-22 without claiming terminal or durable acceptance.
- `cargo test --offline --locked -p plymux-core --test model_fixture` passed two tests, including all ten deterministic operations plus 64 generated operations (seed 42), and reducer/trace validation. `cargo run --offline --locked -p plymux-core --example model-replay -- generate 42 64 > /tmp/plymux-01-10.trace` and `cargo run --offline --locked -p plymux-core --example model-replay -- replay /tmp/plymux-01-10.trace` both passed 64 operations.
- `cargo clippy --offline --locked -p plymux-core --test model_fixture --example model-replay -- -D warnings` and `cargo fmt --all -- --check` passed. Documentation checks passed for 40 Markdown files/3,946 local links, epic mirrors and 114 acyclic dependency edges; `git diff --check` and `sha256sum -c SHA256SUMS` from `doc/` passed (35 entries).
- Build/result: `2932100f` plus 01.10 additions, Rust 1.98.1 dev profile on the accepted x86_64 Linux host. An initial test compile error was repaired before the passing checks. Completion review inspected the canonical task, actual code, diff and evidence and found the item complete.

The prepared `python3 crates/plymux-core/tests/run-model-gate.py --seconds 1` correctly refused with exit 2 while Group 01 implementation remained open; no campaign ran. G01.2 model stress, G01.4 combined delivery and all other Group 01 gates remain pending; E-02 remains in progress. No additional tests ran during completion recording.

<a id="todo-01-11"></a>
## 01.11 — Inventory the persistence and templating inspirations

Completed 2026-09-06. Canonical task: [TODO 01.11](TASKS.md#todo-01-11).

- Delivered the [source inventory](doc/DOTFILES-INVENTORY.md), [234-file manifest](upstream/dotfiles-sources.json), and [read-only verifier](scripts/verify-dotfiles-sources.py). The audit covers persistence/restore and template runtime contracts, notices, fixtures/prerequisites, source-prose drift, publication/collision limitations and concrete Group 09/10/11 owners. Q-08/Q-09/Q-11 retain explicit native adaptation and optional compatibility decisions.
- `python3 scripts/verify-dotfiles-sources.py /root/dotfiles` passed all 234 pinned Git blobs, sizes, SHA-256 hashes and current checkout bytes at dotfiles commit `d63bad9d8ff4b2059854503744139b6a88f5f73d`; inventoried scopes were clean. No imported code or legacy runtime test was executed.
- Focused static review with `/tmp/validate_plymux_01_11.py` and `/tmp/validate_plymux_epics_01_11.py` passed 41 Markdown files/3,988 local links, canonical task integrity, epic mirrors and 114 acyclic dependency edges. `git diff --check` and `sha256sum -c SHA256SUMS` from `doc/` passed (36 entries).
- Result identity: Plymux `1fa9cd72` plus 01.11 inventory/verifier/documentation additions on the accepted x86_64 Linux host. Completion review inspected the canonical task, actual tree, source audit, verifier and evidence and found the inventory complete. No product binary was changed; inferred source failure paths remain explicitly unexecuted findings.

G01.3/G01.4 foundation review and all other group gates remain pending. Native persistence, participant recovery and templates remain with their named implementation owners; source evidence does not close those epics or establish a supported legacy import. No additional tests ran during completion recording.

<a id="todo-01-12"></a>
## 01.12 — Establish the executable product capability and command ledger

Completed 2026-09-06. Canonical task: [TODO 01.12](TASKS.md#todo-01-12).

- Delivered the [capability ledger](doc/CAPABILITY-LEDGER.md), [616 canonical operation/target rows](doc/capabilities.json), and [read-only inspector](scripts/capability-ledger.py). Rows specify production delivery owners, conceptual invocations, handler plans, focused cases/errors and integration gates. Six crosswalks cover terminal/Vim matrices, first-party registrations, persistence schemas, template roots and packaged assets; model, production and installed evidence remain distinct.
- `python3 scripts/capability-ledger.py` passed all 616 rows and six crosswalks. `python3 scripts/capability-ledger.py --require-installed` returned exit 1 as expected for absent production/installed evidence and unfinished implementation owners, without executing acceptance tests. Review corrected the default-binding asset owner to include 06.31.
- `python3 /tmp/validate_plymux_01_12.py` and `python3 /tmp/validate_plymux_epics_01_12.py` passed 42 Markdown files/4,584 local links, canonical task integrity, epic mirrors and 114 acyclic dependency edges. `git diff --check` and `sha256sum -c SHA256SUMS` from `doc/` passed (38 entries).
- Result identity: Plymux `c6302cf4` plus 01.12 ledger/inspector/documentation additions on the accepted Linux host. Completion review inspected the task, working tree, diff and evidence and found the ledger establishment complete. All capability rows remain honestly planned; no public runtime handler or installed feature is claimed by this inventory.

G01.3/G01.4 foundation review and all other group gates remain pending. Feature owners populate actual implementation evidence as delivery proceeds; 12.08/12.10 and G12.5 retain final capability closure and installed acceptance. No additional tests ran during completion recording.

<a id="todo-02-01"></a>
## 02.01 — Specify and prove the native build/linkage contract

Completed 2026-09-06. Canonical task: [TODO 02.01](TASKS.md#todo-02-01).

- Delivered the [shared native SDK and linkage contract](crates/plymux-native/README.md): separately compiled/loaded Rust module, shared SDK/std artifacts, explicit bootstrap and allocator ownership, resident code, scoped callbacks and contained Rust errors/panics. Native compatibility remains separate from wire/disk schemas.
- `python3 scripts/native-build.py check` passed both focused processes: actual host-view edits with an unchanged second view and matching SDK identity; transferred allocation, callback reborrowing, exactly-once resource destruction and retained vtable lifetime; ordinary errors and module/callback/destructor/factory panic containment.
- `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, and `rustfmt --check --edition 2024 examples/native-linkage/host.rs examples/native-linkage/module.rs` passed. Python syntax, local documentation/epic inspection, `python3 scripts/capability-ledger.py`, `git diff --check` and the documentation checksum verification passed.
- Build/result: `8708864d` plus 02.01 additions and existing policy edits; Rust 1.98.1, accepted x86-64 GNU/Linux host, dev profile with explicit cc/BFD linkage. `build/native/contract.json` records commands, outputs and input/artifact hashes; completion inspection confirmed they match the actual tree and binaries. [Focused evidence](crates/plymux-native/README.md#focused-evidence--2026-09-06) retains SDK/host/module identities.

G02.1–G02.4 remain pending. 02.02 owns byte-bound preflight/registration; 02.03–02.11 own production host, scheduling and publication; 02.12 owns installed SDK delivery. No production multiplexer or installed capability is claimed. No additional tests ran during completion recording.

<a id="todo-02-02"></a>
## 02.02 — Implement artifact preflight and registration

Completed 2026-09-06. Canonical task: [TODO 02.02](TASKS.md#todo-02-02).

- Delivered [artifact admission and registration](crates/plymux-native/README.md#artifact-admission-0202): strict byte-bound metadata, shared-runtime identity checks, sealed Linux snapshots, dependency identity/order/cycle checks, and atomic registration publication before factory access. Post-load failures block retries and factories pending restart without claiming constructor rollback or sandboxing.
- `python3 scripts/native-build.py admission-check` passed 14 focused cases, including missing/corrupt metadata, incompatible target/runtime/contract, changed module bytes, dependency failures, duplicate modules/services, registration mismatch/panic, and a valid dependency batch. Constructor sentinels established preflight versus post-load rejection; rejected batches exposed no factories.
- `python3 scripts/native-build.py check --output build/native-linkage-0202` passed affected allocation, actual view/callback, retained-resource and panic checks through the registry. `cargo test --offline --locked -p plymux-native --lib artifact::tests` passed two digest/sealed-snapshot cases. `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, and `rustfmt --check --edition 2024 examples/native-linkage/host.rs examples/native-linkage/module.rs` passed. Python syntax, documentation/epic inspection, capability-ledger inspection, whitespace and documentation checksums passed.
- Build/result: `34f624e8` plus 02.02 additions and existing policy edits; Rust 1.98.1, accepted x86-64 GNU/Linux host, dev profile with cc/BFD and recorded libcrypto3 dependency. `build/native/contract.json` records all 14 passing cases and matching source/artifact hashes. The separate linkage report's Rust sources/binaries still match; later script-only admission/reporting additions do not invalidate its results. [Evidence and SDK/host/module identities](crates/plymux-native/README.md#0202-focused-evidence-and-remaining-owners) record the inspection limits.

G02.1–G02.4 remain pending. 02.03/02.11 own production startup, scheduling and failure shutdown; 02.04–02.10 own expanded SDK/publication integration; 02.12 owns installed runtime/SDK discovery. No installed multiplexer capability or epic is closed. No additional tests ran during completion recording.

<a id="todo-02-03"></a>
## 02.03 — Implement host bootstrap and module lifetime

Completed 2026-09-06. Canonical task: [TODO 02.03](TASKS.md#todo-02-03).

- Delivered the [native host lifecycle and runnable driver](crates/plymux-native/README.md#host-bootstrap-and-lifetime-0203): dependency-ordered initialization, declared service dispatch over actual model state, one mutation thread, bounded cancellable callbacks/workers, owned resources, and ordered failure/shutdown cleanup. Admission freezes at startup; code remains resident through process exit.
- `python3 scripts/native-build.py host-check --output build/native-host-0203` passed ten loaded-module lifecycle cases, including actual model mutation, cancellation, worker completion, partial initialization cleanup, callback/shutdown/destructor/factory panics, preserved error diagnostics, and empty-host startup. `cargo test --offline --locked -p plymux-native --lib host::tests` passed three ownership/cancellation cases. `python3 scripts/native-build.py check --output build/native-linkage-0203` passed both affected linkage processes.
- `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, and `rustfmt --check --edition 2024 crates/plymux-native/bin/plymux-host.rs examples/native-host/module.rs` passed. Documentation/epic inspection, capability-ledger inspection, whitespace and the 38-entry documentation checksum verification passed.
- Build/result: `e0b59b4f` plus 02.03 changes and existing policy edits; Rust 1.98.1, accepted x86-64 GNU/Linux host. Completion inspection confirmed source/artifact hashes in both reports match the actual files. [Focused evidence](crates/plymux-native/README.md#0203-focused-evidence--2026-09-06) records the host contract and SDK/driver identities.

G02.1–G02.4 remain pending. 02.04–02.10 own expanded contexts, snapshots, publication and first-party modules; 02.11 owns production descriptor scheduling; 02.12 and Group 06 own installed discovery and socket/terminal serving. Managed worker cancellation is cooperative; no forced thread termination or completed multiplexer is claimed. No additional tests ran during completion recording.

<a id="todo-02-04"></a>
## 02.04 — Expose actual state through useful borrowed contexts

Completed 2026-09-06. Canonical task: [TODO 02.04](TASKS.md#todo-02-04).

- Delivered [actual-state contexts and native delegation](crates/plymux-native/README.md#borrowed-state-and-module-delegation-0204): shared reads, broad exclusive operations, checked disjoint object/resource/view selection, and shorter cross-module reborrows. Safe splitting excludes active modules; nested panics remain latched until outer dispatch ends. Delegated scheduling preserves next-tick delivery and cancellation.
- `python3 scripts/native-build.py borrow-check --output build/native-borrow-0204` passed three loaded-module cases and two expected compiler rejections. `cargo test --offline --locked -p plymux-core --test borrowing` passed four cases. `python3 scripts/native-build.py host-check --output build/native-host-0204` passed ten affected lifecycle cases; `cargo test --offline --locked -p plymux-native --lib host::tests` passed three ownership/cancellation cases.
- `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, and `rustfmt --check --edition 2024 examples/native-borrow/module.rs examples/native-borrow/host.rs examples/native-borrow/escape.rs examples/native-borrow/overlap.rs` passed. Documentation/epic and capability-ledger inspection, whitespace and the 38-entry documentation checksum verification passed.
- Build/result: `d860c7ff` plus 02.04 changes and existing policy edits; Rust 1.98.1, accepted x86-64 GNU/Linux host. Completion inspection confirmed both native reports' source/artifact hashes match the actual files. [Focused evidence and build identities](crates/plymux-native/README.md#0204-focused-evidence--2026-09-06) record the checks and limits.

G02.1–G02.4 remain pending. 02.05 owns retained snapshots/revision-aware results; 02.06–02.08 own publication and reconciliation; 02.09–02.12 own first-party extraction, expanded SDK verification, production scheduling and installation. No installed multiplexer feature or epic is closed. No additional tests ran during completion recording.

<a id="todo-02-05"></a>
## 02.05 — Implement retained data and asynchronous work rules

Completed 2026-09-06. Canonical task: [TODO 02.05](TASKS.md#todo-02-05).

- Delivered [retained snapshots and asynchronous source work](crates/plymux-native/README.md#retained-snapshots-and-asynchronous-source-work-0205): immutable owned source snapshots with persistent identity/revision, shared retention accounting, snapshot-paired worker results, and checked live reacquisition that rejects changed or deleted sources. Worker closures cannot retain scoped engine borrows; cancellation and completion release snapshot charges after the last owner drops.
- `cargo test --offline --locked -p plymux-core --test snapshots` passed three focused tests. `python3 scripts/native-build.py snapshot-check --output build/native-snapshot-0205` passed five loaded-module cases and one expected E0521 compiler rejection. `python3 scripts/native-build.py host-check --output build/native-host-0205` passed ten affected lifecycle cases; `cargo test --offline --locked -p plymux-native --lib host::tests` passed three ownership cases.
- `cargo clippy --offline --locked -p plymux-core --test snapshots -- -D warnings`, `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, and `rustfmt --check --edition 2024 examples/native-snapshot/module.rs examples/native-snapshot/host.rs examples/native-snapshot/escape.rs examples/native-host/module.rs examples/native-borrow/module.rs` passed after repairing one example formatting issue. Documentation/epic and capability-ledger inspection, whitespace and the 38-entry documentation checksum verification passed.
- Build/result: `dd61f040` plus 02.05 changes and existing policy edits; Rust 1.98.1, accepted x86-64 GNU/Linux host. Completion inspection confirmed both native reports' source/artifact hashes, except the documented formatting-only change to the unexecuted native-borrow fixture. [Focused evidence and build identities](crates/plymux-native/README.md#0205-focused-evidence--2026-09-06) record the results and limits; snapshot contract identity is `a6f9dfa147882d07eb67a2872f18a68d69c10ab32026dceb477c56e0bbd61e29`.

G02.1–G02.4 remain pending. 02.06–02.08 own publication/reconciliation, 02.09 the observer consumer, 02.11 production worker wakeups, Groups 05/08 canonical history/search snapshots, and Group 09 durable writing. No installed multiplexer capability or epic is closed. No additional tests ran during completion recording.

<a id="todo-02-06"></a>
## 02.06 — Define publication and partial-edit semantics

Completed 2026-09-06. Canonical task: [TODO 02.06](TASKS.md#todo-02-06).

- Delivered [explicit publication and partial edits](crates/plymux-native/README.md#explicit-publication-and-partial-edits-0206): shared native touch/commit scopes, validated object/view/source change records, distinct partial outcomes, read-only observation after mutation borrows end, and bounded record queues. Nested failures cannot become successful commits; invalid publication preserves raw edits and stops the host. Backpressure preserves pending callbacks until records are drained.
- `cargo test --offline --locked -p plymux-core --test publication` passed four tests. `python3 scripts/native-build.py publication-check --output build/native-publication-0206` passed ten loaded-module cases and one expected E0596 observer-mutation rejection. `python3 scripts/native-build.py host-check --output build/native-host-0206` passed ten affected lifecycle cases; `cargo test --offline --locked -p plymux-native --lib host::tests` passed three ownership/cancellation tests.
- `cargo clippy --offline --locked -p plymux-core --test publication -- -D warnings`, `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, and `rustfmt --check --edition 2024 examples/native-publication/module.rs examples/native-publication/host.rs examples/native-publication/observer-mutation.rs` passed. Documentation/epic and capability-ledger inspection, whitespace and the 38-file documentation checksum verification passed.
- Build/result: `e8e8f4e3` plus 02.06 changes and existing policy edits; Rust 1.98.1 on the accepted x86-64 GNU/Linux host. Completion inspection confirmed publication report inputs/artifacts match the tree. The earlier lifecycle report remains valid across the documented publication-only fixture/script additions. [Exact evidence and build identities](crates/plymux-native/README.md#0206-focused-evidence--2026-09-06) record the limits; publication contract identity is `6f78c6526dbe893b19269244a1af7c7824bcae87cc6a8abb938a73b192b9ad7a`.

G02.1–G02.4 remain pending. 02.07 owns managed edits/coalescing, 02.08 the broader safety audit, 02.09 the useful observer consumer, 02.11 production queue draining/wakeups, Group 06 client subscriptions, and Group 09 durable writing. No installed capability or epic is closed. No additional tests ran during completion recording.

<a id="todo-02-07"></a>
## 02.07 — Add optional managed edits and batched effects

Completed 2026-09-06. Canonical task: [TODO 02.07](TASKS.md#todo-02-07).

- Delivered [managed edits and batched effects](crates/plymux-native/README.md#managed-edits-and-batched-effects-0207): optional closures over actual model/view/resource fields, grouped identity-preserving moves and per-view style edits, shared failure latching, and validated source-range coalescing. Structural, shared-content, view, inline-layout and overlay-paint effects remain distinct; partial writes are not falsely rolled back.
- `cargo test --offline --locked -p plymux-core --test coalescing --test publication` passed three new and four affected tests. `python3 scripts/native-build.py managed-check --output build/native-managed-0207` passed five loaded-module cases covering same-ID raw/managed equivalence, handled errors, propagated and caught panics, and containment-following view removal with independent views preserved. `python3 scripts/native-build.py publication-check --output build/native-publication-0207` passed ten affected publication cases and one expected observer-mutation compiler rejection.
- `cargo clippy --offline --locked -p plymux-core --test coalescing --test publication -- -D warnings`, `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, and `rustfmt --check --edition 2024 examples/native-managed/module.rs examples/native-managed/host.rs` passed. Documentation/epic and capability-ledger inspection, whitespace and the 38-file documentation checksum verification passed.
- Build/result: `7b0ea591` plus 02.07 changes and existing policy edits; Rust 1.98.1 on the accepted x86-64 GNU/Linux host. Completion inspection confirmed managed report inputs/artifacts match the tree; affected publication evidence remains valid across its documented unexecuted managed-fixture change. [Exact evidence and build identities](crates/plymux-native/README.md#0207-focused-evidence--2026-09-06) record the corrected fixture containment error and passing results; managed contract identity is `9857edf786c1c65ddbed12b0e8bd101d0e77bfa4e416b107fa6d84e2b295d2bc`.

G02.1–G02.4 remain pending. 02.09 owns first-party consumers, 02.11 production scheduling, and Groups 03/05/07 live layout, annotations and theme rendering. No installed capability or epic is closed. No additional tests ran during completion recording.

<a id="todo-02-08"></a>
## 02.08 — Audit memory safety independently of notification discipline

Completed 2026-09-06. Canonical task: [TODO 02.08](TASKS.md#todo-02-08).

- Delivered the [current native safety audit](crates/plymux-native/SAFETY.md), compile-enforced unsafe-code prohibition in model/native state modules, and explicit bootstrap/future-admission lifetime obligations. The audit found no unsafe memory invariant dependent on writable logical fields or notification; focused cases establish checked rejection and repair of malformed state while retained snapshots remain valid.
- `cargo test --offline --locked -p plymux-core --test safe_fields` passed four cases. `python3 scripts/native-build.py safety-check --output build/native-safety-0208` passed two loaded-module unnotified-state/recovery cases. `cargo test --offline --locked -p plymux-core --lib retained_number_boundary` passed the retained C parser boundary case.
- `cargo clippy --offline --locked -p plymux-core --test safe_fields -- -D warnings`, `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, and `rustfmt --check --edition 2024 examples/native-safety/module.rs examples/native-safety/host.rs` passed. Documentation/epic and capability-ledger inspection, whitespace and the 38-file documentation checksum verification passed.
- Build/result: `8238c81f` plus 02.08 changes and existing policy edits; Rust 1.98.1 on the accepted x86-64 GNU/Linux host. Completion inspection confirmed safety report inputs/artifacts match the tree. [Exact evidence and limits](crates/plymux-native/README.md#0208-focused-evidence--2026-09-06) record the corrected fixture recovery assumption and passing results; contract identity is `fdf8b9fb8763b6e2cd54fe9d87d9907aa00b9d805dfae3c99cae5a9ac9fdc4c6`.

G02.1–G02.4 remain pending. Group 04 owns future retained-C wrappers, 02.10/G02 expanded SDK integration, and G12 installed acceptance. The audit does not claim protection from hostile native code or resource exhaustion. No installed capability or epic is closed. No additional tests ran during completion recording.

<a id="todo-02-09"></a>
## 02.09 — Dogfood with separately built useful plugins

Completed 2026-09-06. Canonical task: [TODO 02.09](TASKS.md#todo-02-09).

- Delivered [ordinary workspace/layout modules and an optional public commit/source observer](modules/README.md), separately compiled against the public SDK. The external workflow edits actual shared/view fields, delegates a shorter borrow, moves content while preserving its identity and independent view, and retains an immutable snapshot across worker completion. The bootstrap driver drains publications and owned output workers between commands.
- `python3 scripts/native-build.py modules-check --output build/native-modules-0209` passed four focused cases: workflow with observer, workflow without observer, workspace alone, and 66 sequential commands. State assertions verify the move, delegated geometry, direct style/text edits, retained snapshot data and stale reacquisition rejection; captured observer output includes the published source edit.
- `cargo fmt --all -- --check`, `rustfmt --check --edition 2024 modules/*.rs examples/native-workflow/module.rs`, documentation link/anchor/structured checks, `git diff --check`, and `sha256sum -c SHA256SUMS` from `doc/` passed.
- Build/result: `699e2c22` plus 02.09 changes and existing policy edits; Rust 1.98.1 on the accepted x86-64 GNU/Linux host. Completion inspection confirmed all recorded input/artifact hashes match the working tree. Contract identity: `29913fa345f16df4727baf6907fabb02580dd3c64d78d8319f403f3b73b85399`.

G02.1–G02.4 remain pending. 02.10 owns expanded SDK checks, 02.11 production scheduling, 02.12 installed assets, Group 03 expanded workspace/layout commands, Group 06 socket/terminal clients, and Group 09 durable persistence replacing diagnostic observation. No installed capability or epic is closed. No additional tests ran during completion recording.

<a id="todo-02-10"></a>
## 02.10 — Establish SDK correctness and hot-path evidence

Completed 2026-09-06. Canonical task: [TODO 02.10](TASKS.md#todo-02-10).

- Delivered [public-SDK correctness fixtures and optimized access measurements](examples/native-sdk/README.md): positive actual-state access, four lifetime/compiler rejections, loaded delegation versus rejected reentry, incompatible-contract rejection, and rebuilding an artifact while old callbacks/workers remain live with independent teardown.
- `python3 scripts/native-build.py sdk-check --output build/native-sdk-0210` passed the positive program, four expected compiler rejections, loaded boundary/rebuild cases and six batching samples. `objdump -d --disassemble=plymux_sdk_field_loop build/native-sdk-0210/libhotpath.so` inspection found direct field loads/stores without calls or per-field helper dispatch. For 4,096 updates/sample, batches of 1 measured 218.14–229.31 ns/update; batches of 64 measured 4.88–5.13 ns/update, with identical final geometry and unchanged source. These are bounded SDK measurements, not terminal throughput claims.
- `cargo fmt --all -- --check`, `rustfmt --check --edition 2024 examples/native-sdk/*.rs`, `git diff --check`, focused documentation link/anchor/structured checks, and `sha256sum -c SHA256SUMS` from `doc/` passed.
- Build/result: `00d5f9d5` plus 02.10 changes and existing policy edits; Rust 1.98.1 on the accepted x86-64 GNU/Linux host, with coherent `-Copt-level=3` host/SDK/modules. Completion inspection confirmed all recorded input/artifact hashes match the working tree. Contract identity: `925b58b3a4634c63e042d9559140d920e066fd015511f4c5ac99af325b2cd93d`.

G02.1–G02.4 remain pending. 02.11 owns production scheduling, 02.12 installed host/SDK discovery, and G12 final product acceptance. Prior admission/lifetime evidence remains available for combined integration. No gate or epic is closed, and no additional tests ran during completion recording.

<a id="todo-02-11"></a>
## 02.11 — Implement the production scheduler and bounded work queues

Completed 2026-09-06. Canonical task: [TODO 02.11](TASKS.md#todo-02-11).

- Delivered [scheduler ownership and bounded I/O](crates/plymux-native/SCHEDULER.md): Linux readiness, ordered partial writes, explicit pressure and client-frame replacement, input/background queues, timer/worker/child dispatch, object-bound cancellation and queue/latency metrics. The driver waits through the scheduler outside live model borrows; the safety audit covers the new readiness seam.
- `python3 scripts/native-build.py scheduler-check --output build/native-scheduler-0211` passed the loaded 256-request/256-KiB producer-and-echo workload, timers, child exit, worker completion and deleted-owner cancellation, plus the affected delegated-tick and publication-backpressure cases. Final queues and resource counts were zero; exactly 262,144 bytes were read and written.
- Each of `cargo test --offline --locked -p plymux-native --lib scheduler_tests`, `cargo test --offline --locked -p plymux-native --lib io::tests`, `cargo test --offline --locked -p plymux-native --lib reactor::tests`, and `cargo test --offline --locked -p plymux-native --lib host::tests` passed three focused tests. The initial regular-file fixture path error was repaired before its passing rerun.
- `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`, `cargo fmt --all -- --check`, `rustfmt --check --edition 2024 examples/native-scheduler/*.rs examples/native-borrow/module.rs examples/native-host/module.rs crates/plymux-native/bin/plymux-host.rs`, `git diff --check`, focused documentation checks and `sha256sum -c SHA256SUMS` from `doc/` passed.
- Build/result: `1674cf9e` plus 02.11 changes and existing policy edits; Rust 1.98.1 on the accepted x86-64 GNU/Linux host. Completion inspection confirmed recorded input/artifact hashes match the tree. Contract identity: `aed3ed17352adfa48d2bb384db9a28764e1def9d27b36691a18c95f676e7acda`. Detailed metrics and cooperative-code limits are recorded in the linked evidence.

G02.1–G02.4 remain pending. 02.12 owns installation; Groups 04/06 own terminal/client/Prefix consumers; 09.15/09.16 and G09 own durable-writer integration. No gate or epic is closed, and no additional tests ran during completion recording.

<a id="todo-02-12"></a>
## 02.12 — Implement incremental installation and runtime asset discovery

Completed 2026-09-06. Canonical task: [TODO 02.12](TASKS.md#todo-02-12).

- Delivered [relocatable native installation and SDK](packaging/README.md): installed host, ordinary modules, shared runtime/type artifacts, recursive named dependency discovery, independently compiled external plugins, verified registered assets and package-owned removal preserving user and modified files.
- `python3 scripts/plymux-package.py build --output build/package-0212` built the image. `python3 scripts/install-check.py --image build/package-0212/image --output '/tmp/plymux install 0212 verified' --rustc /root/.rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin/rustc` passed all 19 expected command outcomes: isolated/relocated prefixes with spaces, empty HOME, external SDK workflow and recursive loading, explicit missing/mismatch failures, ownership conflicts and removal preserving user state. Exact outputs are in that output directory's `result.json`.
- `python3 scripts/plymux-package.py install --image build/package-0212/image --prefix '/tmp/plymux 0212 ready'` left a usable installation. `env -i PATH=/usr/bin:/bin HOME='/tmp/plymux install 0212 verified/empty home' LANG=C.UTF-8 '/tmp/plymux 0212 ready/bin/plymux-host' --load observer --load workspace --command workspace.command 'create-session root ready' --command workspace.command list` passed.
- Four Python source syntax checks, `rustfmt --check --edition 2024 crates/plymux-native/bin/plymux-host.rs`, `python3 scripts/capability-ledger.py`, `/tmp/validate_plymux_02_12.py`, `git diff --check`, and `sha256sum -c SHA256SUMS` from `doc/` passed.
- Build/result: `ffd93fb9` plus 02.12 changes and existing policy edits; Rust 1.98.1 on the accepted x86-64 GNU/Linux host. Contract `33291fd3b7edecccf348fbfb473b28346cadeba0aabeb5e5203723cd16b2127d`; package manifest SHA-256 `0067888fe212dc6aa8ac942557d01c1fc678db1bb3603d68e8230fc48f48beb4`. Completion inspection confirmed build-input hashes and all 32 artifact hashes match both the image and remaining installation.

G02.1–G02.4 remain pending. G06.5/G07.4/G10.5/G11.4 own later installed-feature integration; 12.09 and G12 own final distribution and product acceptance. No gate or epic is closed, and no extra tests ran during this recording step.

<a id="todo-g02-1"></a>
## G02.1 — Exercise the actual dynamic boundary

Completed 2026-09-06. Canonical task: [TODO G02.1](TASKS.md#todo-g02-1).

- Passed the native portions of S-08/S-16/S-17 after all twelve Group 02 implementation items completed: separately compiled/loaded modules, actual-field edits, delegated scoped borrowing, raw/managed publication, compiler lifetime rejections, preflight before constructors, registration before factories, and allocation/callback/destruction with live code residency.
- Exact successful commands: `python3 scripts/native-build.py admission-check --output build/g02-1/admission`; `python3 scripts/native-build.py sdk-check --output build/g02-1/sdk`; `python3 scripts/native-build.py managed-check --output build/g02-1/managed`; `python3 scripts/native-build.py modules-check --output build/g02-1/modules`; `python3 scripts/native-build.py check --output build/g02-1/linkage`; `python3 scripts/native-build.py publication-check --output build/g02-1/publication`.
- Results: 14 admission cases, SDK positive program and four intended compiler rejections, loaded delegation/reentry and live rebuild, five managed-edit cases, four ordinary-module workflows, linkage/error/panic checks, ten publication cases and one observer-mutation compiler rejection. Six bounded optimized batching samples and inspected direct-field assembly are available for G02.3 reuse. No runtime, fixture or builder repair was needed.
- Build/result: `f445ee8a` plus existing policy edits; Rust 1.98.1/edition 2024 on the accepted x86-64 GNU/Linux host. [Gate evidence](doc/G02-EVIDENCE.md#exact-commands-and-build-identities) records each coherent build contract and report SHA-256. Completion inspection confirmed all six reports' input/artifact hashes match the actual files. Capability-ledger integrity, local documentation/epic checks, `git diff --check` and the 39-file documentation manifest verification passed.

G02.2–G02.4 remain pending and can reuse these valid results. G04 owns extracted-C integration, G06 real clients/rendering observers, G09 durable persistence, and G12 final acceptance. No other gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-g02-2"></a>
## G02.2 — Verify lifetimes and observer ordering

Completed 2026-09-06. Canonical task: [TODO G02.2](TASKS.md#todo-g02-2).

- Passed lifetime/publication integration after all Group 02 implementation completed: coherent raw/managed observations and disjoint views, partial/nested errors, dispatch, retained snapshots, failed initialization, callback panic and orderly cleanup. Added the bounded native Memcheck runner; no runtime repair was needed.
- Exact successful commands: `python3 scripts/native-build.py host-check --output build/g02-2/host`; `python3 scripts/native-build.py snapshot-check --output build/g02-2/snapshot`; `VALGRIND_LIB=/tmp/plymux-valgrind/usr/libexec/valgrind python3 scripts/native-lifetime-check.py --valgrind /tmp/plymux-valgrind/usr/bin/valgrind`.
- Results: ten lifecycle cases, five snapshot cases, expected E0521 worker-borrow rejection, and nine loaded-native Memcheck cases with zero memory errors or definitely/indirectly/possibly lost bytes. Valid G02.1 compiler/publication/code-lifetime evidence was reused. Initial instrumentation setup failures were resolved; retained loader/runtime allocations and tool coverage limits are documented.
- Build/result: `821f4a7a` plus existing policy edits; Rust 1.98.1, Linux x86-64 GNU, Valgrind 3.19.0. [Gate evidence](doc/G02-EVIDENCE.md#g02-2-lifetimes) records exact contracts and report hashes. Memcheck result SHA-256: `788fbaa60de3a34fcdfbf0287b1097559bf16974020466e832c3c6b2b7fa937d`. Completion inspection confirmed build-input/artifact hashes, report links, log hashes and passing outcomes.

G02.3 and G02.4 remain pending. G04 owns extracted C integration, G06 real client/rendering observers, G09 durable persistence and G12 final acceptance. No other gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-g02-3"></a>
## G02.3 — Review parity and costs

Completed 2026-09-06. Canonical task: [TODO G02.3](TASKS.md#todo-g02-3).

- Verified real safe field access and shorter delegated borrows in the ordinary external workflow, with no unsafe handler blocks or proxy state. Raw and managed paths produced equal declared effects and coherent observations; the diagnostic persistence observer remains a prototype.
- Reused passing `python3 scripts/native-build.py managed-check --output build/g02-1/managed`, `python3 scripts/native-build.py modules-check --output build/g02-1/modules`, and `python3 scripts/native-build.py sdk-check --output build/g02-1/sdk`. Reviewed actual handler/context/publication code and recorded `field-loop.asm`: direct optimized loads/stores with no calls. Five managed cases and four module workflows passed; six 4,096-update samples measured 314.76–377.49 ns/update at batch 1 and 5.68–5.90 at batch 64, with identical final geometry and geometry-only effects. G02.2's instrumented equivalence result was also reused.
- Build/result: review at `03c6823a` plus existing policy edits; Rust 1.98.1, x86-64 GNU/Linux. Optimized SDK contract `78c0d772f57d0108d88d37cd613fe7cefa01c2cb46d337ac05167325ed042e2d`. Completion inspection confirmed all three reused reports' input/artifact hashes match. [Gate evidence and measurement limits](doc/G02-EVIDENCE.md#g02-3-parity) record the combined passing verdict; documentation/capability checks and the 39-file manifest verification passed.

G02.4 remains pending for combined installed delivery. Groups 03/04/06/09 retain expanded workspace, extracted C, real client/rendering and durable-persistence integration; G12 owns final acceptance. No other gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-g02-4"></a>
## G02.4 — Delivery completion: installed native host and usable direct-state SDK

Completed 2026-09-06. Canonical task: [TODO G02.4](TASKS.md#todo-g02-4).

- Established the combined installed native host/module/SDK delivery after 02.01–02.12 and G02.1–G02.3 passed. The external workflow combines preflight, direct edits, delegated borrowing, a managed identity-preserving move, retained snapshots and public observation. The usable prefix remains `/tmp/plymux 0212 ready`.
- With cwd `/tmp/plymux g02-4 delivery` and an empty HOME/minimal environment, the installed `plymux-sdk build` compiled the shipped workflow outside the checkout; installed `plymux-host --load observer --load workspace --load layout --module ... --command workflow.run delivery` exited 0 with two coherent successful commits, source text `external edit` and `root=workflow-working`. [Exact commands and combined evidence](doc/G02-EVIDENCE.md#g02-4-delivery) record the complete invocations and installation/removal procedure. Result SHA-256: `21527f693f22bc2e88abbe06305dc1c41bf9a5eed0a73f12fb8d7d3af8ae5172`.
- Reused 19 verified 02.12 installation/removal outcomes, passing G02.1–G02.3 evidence, and the real descriptor/timer/worker scheduler workload. Scheduler/library/fixture inputs remain unchanged; the later driver discovery change was reviewed separately. No duplicate campaign or runtime repair was required.
- Build/result: review at `36d7f094` plus existing policy edits, Rust 1.98.1 on x86-64 GNU/Linux. Installed contract `33291fd3b7edecccf348fbfb473b28346cadeba0aabeb5e5203723cd16b2127d`; package manifest SHA-256 `0067888fe212dc6aa8ac942557d01c1fc678db1bb3603d68e8230fc48f48beb4`. Completion inspection confirmed package build inputs, all 32 image/installed artifacts and passing command records. Documentation/capability checks and the 39-file manifest verification passed.

No Group 02 gate remains pending. Broader epics remain open: Groups 03/04/06/09 own expanded workspace services, extracted C, real PTY/client/Prefix/rendering consumers and durable persistence; 12.09/G12 own final distribution and acceptance. The current observer is diagnostic, not recoverable persistence. No extra tests ran during this recording step.

<a id="todo-03-20"></a>
## 03.20 — Native provider, service, and command registries

Completed 2026-09-06. Canonical task: [TODO 03.20](TASKS.md#todo-03-20).

- Delivered admitted-owner/dependency metadata, versioned typed schemas, discovery/help, validated native invocation over actual shared-object or view state, ordinary publication, owned asynchronous results, cancellation and owner/dependent revocation with retained content.
- Focused checks: `cargo check --offline --locked -p plymux-native`; `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`; `python3 scripts/native-build.py commands-check --output /tmp/plymux-0320`. Seven loaded-module cases passed, covering validation/scopes, publication, completion/cancellation, duplicate registration, handler error/panic, omitted completion and cancelled-before-pending worker/child admission. The latter regression reproduced a permanently pending job before repair. Focused formatting and whitespace checks also passed.
- Build/result: `759a04ab` plus 03.20 changes, Rust 1.98.1 on Linux x86-64 GNU. Native identity `5f43fa9ef2d56b41eb75dabb2c67a904eb48945854999a73ca4fb95fd8960201`; SDK SHA-256 `e88dddfd6a0b4ece4f3ed526b5acde995ff3db980dfcbd5eedf44ccbe72f8dac`. Completion inspection verified matching source/artifact hashes and seven zero-exit process records in `/tmp/plymux-0320/contract.json`. [API and detailed evidence](crates/plymux-native/COMMANDS.md).

G03.5 remains pending for production handler/provider integration; 05.16 owns real process lifecycle and G06.5/G06.6 own client/configuration integration. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-08"></a>
## 03.08 — Native content/view providers and synthetic text

Completed 2026-09-06. Canonical task: [TODO 03.08](TASKS.md#todo-03-08).

- Delivered ordinary provider capability registration/discovery, actual shared-read/view-write layout callbacks and source-mapped native leaf surfaces. The separately compiled pure Rust synthetic text module registers creation/replacement commands without a legacy C grid or private bootstrap dependencies. Missing/revoked providers fail explicitly while content survives; package construction now includes the module and manifest.
- Focused checks: `python3 scripts/native-build.py provider-check --output /tmp/plymux-0308`; `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings`; `rustfmt --check --edition 2024 crates/plymux-native/src/providers.rs crates/plymux-native/src/host.rs crates/plymux-native/src/lib.rs modules/synthetic-text.rs examples/native-provider/host.rs`. All passed. The loaded case verified independent widths/wrapping, zero geometry, shared replacement/revisions, UTF-8 provenance, view-local review repair/publication, registered creation and revocation without content loss.
- Build/result: `f93a4213` plus 03.08 changes, Rust 1.98.1 on Linux x86-64 GNU. Native identity `bb15f4c828528f4ec0586948333d5a32bf9f57c6af19ab12d1b3ddaaecb8d0f7`; SDK SHA-256 `b3fe5500f82bc867af7fe7640836ea3991e162db0519139a60beb01721d78f5b`. Completion inspection confirmed source/artifact hashes and the zero-exit provider case in `/tmp/plymux-0308/contract.json`. [Provider contract and evidence](crates/plymux-native/PROVIDERS.md).

G03.5/G03.6 remain pending for combined services and installed delivery. Recursive composition remains 03.03, provider launch binding 03.13, real text/terminal semantics Group 05 and physical clients Group 06. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-01"></a>
## 03.01 — Recursive per-occurrence realization

Completed 2026-09-06. Canonical task: [TODO 03.01](TASKS.md#todo-03-01).

- Delivered recursive membership expansion and occurrence-local topology, ratios, selection, focus, zoom/collapse, geometry and preserved review state. Ordinary native layout resize propagates through only the addressed tree, including repeated targets in one client; content homes and resources remain intact. Invalid foreign layout leaves and bounded traversal failures are explicit.
- Focused checks: `cargo test --offline --locked -p plymux-core --test realization` (two passed); `cargo clippy --offline --locked -p plymux-core --lib -- -D warnings` (passed); `python3 scripts/native-build.py realization-check --output /tmp/plymux-0301` (passed). The loaded layout module resized two session trees and zero-sized one without affecting the other or duplicating resources.
- Build/result: `f06af69e` plus 03.01 changes, Rust 1.98.1 on Linux x86-64 GNU. Native identity `0265f4f0c33b297c0d274b3dbec80f64be5ff5396ee177a876c97d208f562bf2`; SDK SHA-256 `16c7df26f4a6806d56af32e8a8d693ee99bad31cf7e82e0fbc867c668d0d7a50`. Completion inspection confirmed matching source/artifact hashes and the zero-exit native result in `/tmp/plymux-0301/contract.json`. [Implementation and evidence](crates/plymux-core/REALIZATION.md).

G03 integration and installed-delivery gates remain pending. 03.02 owns blueprint reconciliation, 03.03 surface composition, 03.16/03.17 public layout/focus commands, and 03.05/03.18 missing-reference presentation. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-02"></a>
## 03.02 — Blueprint and local-layout reconciliation

Completed 2026-09-06. Canonical task: [TODO 03.02](TASKS.md#todo-03-02).

- Delivered shared member-ID blueprints, follow/custom override tracking, available-child state, deterministic insertion/pruning, ordinary blueprint/apply/reset handlers, structural reconciliation and profile layout remapping. Moves preserve direct/reference occurrences and resource identities while destination followers get independent state. Fixed stale deletion panic, insertion depth exhaustion and invalid-profile reset before rejection.
- Focused checks: `cargo test --offline --locked -p plymux-core --test blueprints --test realization` (nine blueprint and two realization tests passed); `cargo test --offline --locked -p plymux-core --test identities entry_binds_identity_through_rename_move_and_name_reuse` (one passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py blueprint-check --output /tmp/plymux-0302` (passed). The loaded layout/workspace case verified publication, snapshot versus reset-follow behavior, insertion, independent custom layouts and retained reference/resource identities.
- Build/result: `252c26a5` plus 03.02 changes, Rust 1.98.1 on Linux x86-64 GNU. Native identity `e78896a4051a04af7bfa149001fb44e45b50f46724d4ba9bc9d263ebf3f9e0ec`; SDK SHA-256 `0bd132c373fd00252bddf286e7d66ce1e07f4531aa3dfb4f9beb6076f7f8c879`. Completion inspection confirmed matching source/artifact hashes and the zero-exit native result in `/tmp/plymux-0302/contract.json`. [Rules and detailed evidence](crates/plymux-core/BLUEPRINTS.md).

G03.2/G03.5/G03.6 integration and installed delivery remain pending. 03.16 owns full public layout/revision controls, 03.19 recursive profile commands, 03.05/03.18 tombstone presentation/rebinding, and Groups 06/09/10 client and durability consumers. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-07"></a>
## 03.07 — Annotation records and layout seams

Completed 2026-09-06. Canonical task: [TODO 03.07](TASKS.md#todo-03-07).

- Delivered shared/view-scoped annotations, styled runs, ordering, namespace visibility, lifetime cleanup and separately published scoped revisions through actual borrowed contexts. Synthetic rendering inserts inline runs before wrapping and overlays after layout, preserving source and source/annotation hit mappings. The ordinary loaded annotations module supports add/update/remove/visibility and namespace cleanup on disable.
- Focused checks: `cargo test --offline --locked -p plymux-core --test annotations` (five passed); `cargo test --offline --locked -p plymux-native annotation_layout --lib` (three passed); `cargo test --offline --locked -p plymux-core --test identities source_boundaries_scopes_and_projection_provenance` (one passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py annotation-check --output /tmp/plymux-0307` (passed). The loaded-module case verified shared inline wrapping, independent local overlays, styled provenance, visibility, update/removal and disable cleanup without changing source or another namespace.
- Build/result: `dbacad1b` plus 03.07 changes, Rust 1.98.1 on Linux x86-64 GNU. Native identity `0bfed026ee7577b4ac0bb3286d0a2e11e93c621c8e729a6a06c43a6f1a2d0d0e`; SDK SHA-256 `19de022116b6e7a96adfae1c1afdf06539ecff78a4130ad474d415cbec98b691`. Completion inspection verified all 137 input and 23 artifact hashes and the zero-exit native result in `/tmp/plymux-0307/contract.json`. [Implementation and evidence](crates/plymux-native/ANNOTATIONS.md).

G03 integration and installed-delivery gates remain pending. 03.03 owns recursive composition, 03.09 the combined scene, Group 05 complete text projection, Group 06 client frames, Group 08 motion/finder/Vim consumers, and Groups 09/10 durability and remapping. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-03"></a>
## 03.03 — Recursive native composition and input mapping

Completed 2026-09-06. Canonical task: [TODO 03.03](TASKS.md#todo-03-03).

- Delivered direct native surface composition with ancestor clipping, separators, independent focus paths and occurrence-local painted/blank-space input targets. Source/annotation identities, covered-source mappings and separate revisions survive nested transforms. Hidden/unavailable presentation preserves resources. Repaired intermediate coordinate overflow and invisible-border scans at large dimensions.
- Focused checks: `cargo test --offline --locked -p plymux-native composition --lib` (four passed); `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py composition-check --output /tmp/plymux-0303` (passed). The loaded-provider case verifies nested independent widths, focus, annotation/source/border hits, tiny/zero scenes, updates while unavailable and recovery without resource loss.
- Build/result: `2f5f66e1` plus 03.03 changes, Rust 1.98.1 on Linux x86-64 GNU. Native identity `38857bcda5461cd624cae93d7c8ca5cf1de11fe4db669af77b0ddd35b3b9279d`. Completion inspection verified all 139 input and 21 artifact hashes and the zero-exit process result in `/tmp/plymux-0303/contract.json`. [Implementation and evidence](crates/plymux-native/COMPOSITION.md).

G03 integration and installed-delivery gates remain pending. 03.09 owns the combined demonstration, 03.13 provider creation bindings, 03.17 input focus commands, 03.18 reference rebinding, Group 05 real terminal/text projection and Group 06 client frames/input transport. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-13"></a>
## 03.13 — Owned creation and provider preparation

Completed 2026-09-06. Canonical task: [TODO 03.13](TASKS.md#todo-03-13).

- Delivered typed workspace creation for every supported owned kind, explicit sibling insertion, name/destination validation, object/resource results and resource/provider bindings. Ordinary provider preparation supports immediate and owned deferred completion, stable request receipts, cancellation and explicit receipt release. Fixed host-cancel/forget/reuse cleanup so old prepared bytes cannot become new content; cleanup errors retain the receipt.
- Focused checks: `cargo test --offline --locked -p plymux-core --test creation` (three passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py creation-check --output /tmp/plymux-0313` (passed on the repaired build). The loaded workspace/provider case verifies creation from an empty model, embedded workspace/direct session, returned identities, insertion, duplicate/conflicting requests, immediate/deferred results, cancellation/forget/reuse with changed text and an occupied-destination race without leaked resources.
- Build/result: `c8c02dba` plus 03.13 changes, Rust 1.98.1 on Linux x86-64 GNU. Native identity `c2ce95383f3b9cf628263e90c023272836aecc093958ae30bdd942ee2432aa07`. Completion inspection verified matching 143 input and 23 artifact hashes and the zero-exit native result in `/tmp/plymux-0313/contract.json`. [Implementation and evidence](crates/plymux-native/CREATION.md).

G03.5/G03.6 combined native and installed-delivery gates remain pending. 03.04/03.14–03.19 own remaining structural/navigation/profile operations; 05.16 and G05/G06 own real process lifecycle; G06.5/G06.6 own public client integration. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-14"></a>
## 03.14 — Live membership commands

Completed 2026-09-06. Canonical task: [TODO 03.14](TASKS.md#todo-03-14).

- Delivered registered rename, move and shared reorder commands with explicit identity, placement and published-revision conflicts. Moves preserve resources, anchors, profiles and direct/reference views; failed reconciliation restores metadata. Fixed implicit default geometry to follow shared membership order without replacing occurrence IDs.
- Focused checks: `cargo test --offline --locked -p plymux-core --test membership` (five passed); `cargo clippy --offline --locked -p plymux-core --lib -- -D warnings` and `cargo clippy --offline --locked -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py moves-check --output /tmp/plymux-0314` (passed). Loaded native checks cover every owned subtree kind, no-effect invalid/stale calls, coherent publications, current paths, retained identities and provider updates after moves. The final fixture conversion error was repaired before the passing run.
- Build/result: `9cb89824` plus 03.14, Rust 1.98.1 on Linux x86-64 GNU. Native identity `b96e3d3282c631cfde70aae144f74d5834747896e8912e4f0c8caebbb3ac6a00`; completion inspection confirmed all 147 input and 23 artifact hashes and zero-exit native result in `/tmp/plymux-0314/contract.json`. [Contract and evidence](crates/plymux-native/STRUCTURE.md).

G03.5/G03.6 combined native and installed-delivery gates remain pending. 05.16 owns real process lifecycle and G06.5/G06.6 ordinary client integration; 03.15–03.19 retain the remaining lifecycle/layout/navigation/reference/profile commands. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-15"></a>
## 03.15 — Presentation closure and owned removal

Completed 2026-09-06. Canonical task: [TODO 03.15](TASKS.md#todo-03-15).

- Delivered distinct registered view-close, connection-detach and revision-checked owned-removal commands. Closure preserves resources; deletion preflights reconciliation and explicit recursive policy before provider cleanup. Bounded receipts retain failed cleanup, mark affected sources unavailable and skip successful callbacks on retry. References/profiles retain unresolved identities and immutable snapshots remain readable. Repaired missing-parent closure panic.
- Focused checks: `cargo test --offline --locked -p plymux-core --test lifecycle` (11 passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py lifecycle-check --output /tmp/plymux-0315` (passed). The loaded fixture checks closure/detach without cleanup, recursive policy, failed/partial cleanup and retry, snapshots, unresolved references, replacement identity safety, delayed creation into a deleted destination and empty final root.
- Build/result: `b01078ee` plus 03.15, Rust 1.98.1 on Linux x86-64 GNU. Native identity `ae669d8ffae2127b25c526b9ab55ee2327eaeb1da0e2af0af46f082aaee785e5`; completion inspection confirmed all 150 input and 25 artifact hashes and zero-exit native result in `/tmp/plymux-0315/contract.json`. [Contract and evidence](crates/plymux-native/LIFECYCLE.md).

G03.5/G03.6 combined native and installed-delivery gates remain pending. 05.16 owns real process teardown; G06.5/G06.6 own physical/semantic client integration. Remaining layout/focus/reference/profile commands retain 03.16–03.19 ownership. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-16"></a>
## 03.16 — Public layout editing

Completed 2026-09-06. Canonical task: [TODO 03.16](TASKS.md#todo-03-16).

- Delivered eleven registered layout commands: split/repeat, rearrange/ratio, resize, collapse/reveal, zoom/unzoom, inspect/set and explicit blueprint application. Atomic edits reject stale revisions and invalid occurrences without partial changes; repeated presentations preserve owned resources and independent geometry.
- Focused checks: `cargo test --offline --locked -p plymux-core --test layout_edit` (3 passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py layout-edit-check --output /tmp/plymux-0316` (passed). Native invocation covers all eleven handlers, divergent nested layouts, tiny geometry, hidden/new membership, invalid targets and explicit multi-view application.
- Build/result: `8cd5a4b7` plus 03.16, Rust 1.98.1 on Linux x86-64 GNU. Native identity `5b4b64d64bc9609568282501be4ec9b1d7364cd5b1f2a9137fc6f0e5d752fc66`; `/tmp/plymux-0316/contract.json` records the passing result and 154 input/23 artifact hashes. [Contract and evidence](crates/plymux-native/LAYOUT-EDITING.md).

G03 integration and installed-delivery gates remain pending. 05.16 owns real process integration; G06.5/G06.6 own shipped client controls. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-17"></a>
## 03.17 — Ordinary selection and focus navigation

Completed 2026-09-06. Canonical task: [TODO 03.17](TASKS.md#todo-03-17).

- Delivered registered selection, focus, navigation and inspection commands with atomic geometry updates, root-bounded active paths and independent workspace levels. Provider notifications cover application transitions and focus repairs after layout/lifecycle changes; explicit committed-error results prevent retries from replaying events.
- Focused checks: `cargo test --offline --locked -p plymux-core --test focus` (3 passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py focus-check --output /tmp/plymux-0317` (passed). Native cases cover three workspace levels, independent roots, hierarchy/directional navigation, stale/foreign rejection, callback failure, collapse/reveal and close retry. Fixture shutdown-type and remembered-child assumptions were corrected before the passing run.
- Build/result: `9533dc4c` plus 03.17, Rust 1.98.1 on Linux x86-64 GNU. Native identity `abd3bce06843873b97b84ad559c0bb422184b2893daa853004419870b6883023`; completion inspection confirmed all 159 input and 23 artifact hashes and the passing result in `/tmp/plymux-0317/contract.json`. [Contract and evidence](crates/plymux-native/FOCUS.md).

G03.5/G03.6 combined native and installed-delivery gates remain pending. 03.10–03.12 own Prefix targeting, 05.16 real process integration, and G06.5/G06.6 shipped client controls. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-18"></a>
## 03.18 — Reference views and explicit retargeting

Completed 2026-09-06. Canonical task: [TODO 03.18](TASKS.md#todo-03-18).

- Delivered registered root-view opening, reference creation, inspection, rebinding and retargeting. Atomic operations preserve actual content homes and independent occurrences; repeated appearances launch no providers. Composition labels references and unresolved targets, and explicit recovery never adopts a same-named replacement automatically.
- Focused checks: `cargo test --offline --locked -p plymux-core --test references` (4 passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py references-check --output /tmp/plymux-0318` (passed). Cases cover follower rebinding, retarget followed by parent resize, repeated views, tombstone display/recovery and atomic cycle/stale rejection. The snapshot size warning was repaired before passing Clippy.
- Build/result: `aed7f695` plus 03.18, Rust 1.98.1 on Linux x86-64 GNU. Native identity `c17630bdfd1ff037cbe4f8fe5af7d4bf6c3539b4ca8056bc0a9e63f3b3aeaa70`; completion inspection confirmed all 163 input and 23 artifact hashes and the passing result in `/tmp/plymux-0318/contract.json`. [Contract and evidence](crates/plymux-native/REFERENCES.md).

G03.5/G03.6 combined native and installed-delivery gates remain pending. 03.19 owns saved profiles, 03.10–03.12 Prefix targeting, 05.16 real process lifecycle, and G06.5/G06.6 shipped client controls. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-04"></a>
## 03.04 — Identity-preserving structural commands

Completed 2026-09-06. Canonical task: [TODO 03.04](TASKS.md#todo-03-04).

- Assembled public create/embed, move, open/split/close-view, delete and membership operations. Typed and compatibility creation now reject reconciliation failures without partial objects/resources. Moves publish coherent membership/view changes while retaining resource identities, direct/reference views and source anchors.
- Focused checks: `cargo test --offline --locked -p plymux-core --test creation` (4 passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py references-check --output /tmp/plymux-0304` (passed). The extended native case verifies create/open/split/move/close/delete, one move publication, retained bytes/anchors and unresolved-reference recovery.
- Build/result: `4e0ddc6f` plus 03.04, Rust 1.98.1, Linux x86-64 GNU. Native identity `46c3e09a2079516395c4d0923413f1b23f8c88a2e5d5461cd87b8783fbe37b83`; completion inspection confirmed all 163 input and 23 artifact hashes and the passing result in `/tmp/plymux-0304/contract.json`. [Contract and evidence](crates/plymux-native/STRUCTURE.md#0304-assembled-structural-service), including existing 03.14 move/profile/cycle evidence.

G03.5/G03.6 integration and installed delivery remain pending. 05.16/G05 own real process lifecycle; G06.5/G06.6 own ordinary clients; 03.19 owns saved-profile operations. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-19"></a>
## 03.19 — Saved-view-profile command lifecycle

Completed 2026-09-06. Canonical task: [TODO 03.19](TASKS.md#todo-03-19).

- Delivered public capture/list/inspect/rename/update/remove/resume/apply commands with stable profile/target IDs, recursive layout/focus/preferences, annotation visibility and review anchors. Independent resumes use new dimensions; apply retains current dimensions. Duplicate names, stale revisions/anchors, incompatible and deleted targets reject explicitly. Indexed layouts preserve distinct repeated occurrences.
- Focused checks: `cargo test --offline --locked -p plymux-core --test profiles` (4 passed); `cargo test --offline --locked -p plymux-core --test blueprints profile` (2 passed); `cargo test --offline --locked -p plymux-core --test identities entry_binds_identity_through_rename_move_and_name_reuse` (1 passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py profiles-check --output /tmp/plymux-0319` (passed). The native case exercises all eight commands, independent interior views, close/resume, coherent publications, move/rename/name reuse and deleted-target inspection.
- Build/result: `5c1af463` plus 03.19, Rust 1.98.1, Linux x86-64 GNU. Native identity `850a42312884e6bd8b1b24ae59dde5fb14ba52f8ef06f5fdb7d9945752743521`; completion inspection confirmed all 167 input and 23 artifact hashes and the passing result in `/tmp/plymux-0319/contract.json`. [Contract and evidence](crates/plymux-native/PROFILES.md).

G03.5/G03.6 integration and installed delivery remain pending. 03.10–03.12 own Prefix routing preferences, 03.21 logical-client ownership/resume, G06.5/G06.6 ordinary clients, and Groups 09/10 durable profiles and restore/clone. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-21"></a>
## 03.21 — Client surfaces, stream identities, and buffer ownership

Completed 2026-09-06. Canonical task: [TODO 03.21](TASKS.md#todo-03-21).

- Delivered server-held logical-client/connection, subscription and auxiliary-surface identities; independent views and bounded per-stream publication; common-default and owner-private buffers with revision-checked individual promotion; explicit resume and lifecycle/provider cleanup through registered native handlers.
- Focused checks: `cargo test --offline --locked -p plymux-core --test client_state` (4 passed); `cargo test --offline --locked -p plymux-core --test state_placement` (2 passed); `cargo clippy --offline --locked -p plymux-core -p plymux-native --lib -- -D warnings` (passed); `python3 scripts/native-build.py client-state-check --output /tmp/plymux-0321` (passed). Initial registration and range-read descriptor failures were repaired before the successful native rerun.
- Build/result: `e9578d79` plus 03.21, Rust 1.98.1, Linux x86-64 GNU. Native identity `7af6c5b8ee153ac79294f13d1cd2dc7136d13d845a22c9fefb12032a42df784c`; completion inspection confirmed all 171 input and 23 artifact hashes and the passing result in `/tmp/plymux-0321/contract.json`. [Contract and evidence](crates/plymux-native/CLIENT-STATE.md).

G03.5/G03.6 integration and installed delivery remain pending. 06.34–06.40 and G06.7/G06.8 own ordinary clients/pickers and transport; 09.23/09.24 and G09.5 own durable retention/recovery; G12 owns final installed acceptance. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-05"></a>
## 03.05 — Reference lifetime and saved-profile semantics

Completed 2026-09-06. Canonical task: [TODO 03.05](TASKS.md#todo-03-05).

- Delivered binding-preserving reference-root profile resume: deleted/rebound placements reject atomically instead of silently becoming direct views. Settled live tombstone cleanup, server-held profile ownership, independent attachment versus exclusive logical resume, and occurrence-local move policy. Closing views/removing profiles preserves live content.
- Focused checks: `cargo test --offline --locked -p plymux-core --test references saved_reference_resume` (1 passed); `cargo test --offline --locked -p plymux-core --test profiles` (4 passed); `git diff --check` (passed). The regression checks retained binding/home, independent profile use, rebound/deleted binding rejection without mutation, unresolved state and explicit cleanup. An initial test argument-order compile error was corrected before the passing runs.
- Build/result: `bc52b5fa` plus 03.05, Rust 1.98.1, Linux x86-64 GNU. [Contract and exact evidence](crates/plymux-native/REFERENCES.md#0305-lifetime-and-profile-contract), with existing 03.14/03.18/03.19/03.21 evidence for movement, native handlers and client ownership. The shared core repair is used by the registered profile-resume command; no new native gate run is claimed.

G03.5/G03.6 combined native and installed delivery remain pending. Group 06 owns ordinary client/authentication behavior; Groups 09/10 own durable retention and export/import closure. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-06"></a>
## 03.06 — Workspace discovery and atomic identity binding

Completed 2026-09-06. Canonical task: [TODO 03.06](TASKS.md#todo-03-06).

- Delivered derived name/full-path/ID indexes and registered `workspace.discover`, `workspace.resolve`, and `workspace.enter` handlers. Discovery is bounded and revision checked; missing/ambiguous results are explicit. Entry atomically validates profiles and realizes independent views, preserving target IDs through rename, move, deletion and name reuse without changing ownership or creating producers.
- Focused checks: `cargo test --offline --locked -p plymux-core --test identities` (3 passed); `cargo clippy --offline --locked -p plymux-core --lib -- -D warnings` (passed); `python3 scripts/native-build.py entry-check --output /tmp/plymux-0306` (passed). Cases cover literal path segments, stale lookup/page/entry rejection, atomic geometry/profile failure, actual nested homes and independent views. Initial test spelling and native fixture setup/expectation errors were corrected before passing runs.
- Build/result: `feb89665` plus 03.06, Rust 1.98.1, Linux x86-64 GNU. Native identity `e223396d591f52c5fd4b223d33d75e29dd6d6288b218dcdd0c6816d561204672`; completion inspection confirmed all 173 input and 23 artifact hashes and the passing result in `/tmp/plymux-0306/contract.json`. [Contract and evidence](crates/plymux-native/ENTRY.md).

G03.5/G03.6 combined native and installed delivery remain pending. Group 06 owns ordinary CLI/protocol entry, endpoint selection and access filtering; Groups 09/10 own restored entry. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-09"></a>
## 03.09 — Synthetic architecture demonstration

Completed 2026-09-06. Canonical task: [TODO 03.09](TASKS.md#todo-03-09).

- Delivered the shared 01.10 hierarchy through the loaded native host and registered workspace/text/annotation handlers: different wide/narrow topologies, selector-entered interior root, repeated occurrences, shared direct editing, inline shifts, view-local overlays and a live owning move. Instrumentation records actual publications, invalidations, source revisions, resources and subscription boundaries; the producer remains explicitly synthetic.
- Focused checks: `cargo test --offline --locked -p plymux-core --test model_fixture canonical_fixture_and_short_replay` (1 passed; ten fixed and 64 generated operations, seed 42); `cargo check --offline --locked -p plymux-core --example model-replay` (passed); `python3 scripts/native-build.py architecture-check --output /tmp/plymux-0309` (passed). Initial fixture setup errors were corrected before passing verification. Wide/narrow/interior scenes showed 3/2/1 source occurrences; edit and move each published exactly one commit while retaining one resource.
- Build/result: `c13ef9ee` plus 03.09, Rust 1.98.1, Linux x86-64 GNU. Native identity `460015367370a97f7c99b48a1b1248b6757e9854d09dfead36ddb9c79ea14f47`; completion inspection confirmed all 174 input and 25 artifact hashes and the passing result in `/tmp/plymux-0309/contract.json`. [Contract and evidence](crates/plymux-native/ARCHITECTURE-DEMO.md).

G03 combined native and installed delivery gates remain pending after 03.10–03.12 Prefix implementation. Groups 05/06 own real terminal producers and ordinary clients; Group 09 owns durability. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-10"></a>
## 03.10 — Focused workspace chain and Prefix target

Completed 2026-09-06. Canonical task: [TODO 03.10](TASKS.md#todo-03-10).

- Delivered ordered root-relative workspace/occurrence chains and transient per-root Prefix targets in actual ViewState. Selection captures the publication revision and active path with binding/home identities; validation rejects stale paths and copied scope without changing application focus, ownership, geometry or resource counts.
- Focused checks: `cargo test --offline --locked -p plymux-core --test focus prefix_` (2 passed); `cargo check --offline --locked -p plymux-native --lib` (passed); `git diff --check` (passed). Cases cover three workspace levels with intervening containers, independent roots, interior entry, stale requests/path changes, copied scope and geometry retention.
- Build/result: `a776b936` plus 03.10, Rust 1.98.1, Linux x86-64 GNU. [Model contract and evidence](crates/plymux-core/PREFIX.md). No group gate ran.

03.11 owns both Prefix strategies; 03.12 owns registered inspection/selection/dispatch and target presentation. G03.4/G03.5 routing integration and G03.6 delivery remain pending; Group 06 owns decoded input and ordinary wire clients. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-11"></a>
## 03.11 — Both Prefix strategies and ancestor entry

Completed 2026-09-06. Canonical task: [TODO 03.11](TASKS.md#todo-03-11).

- Delivered validated per-view level/deepest bindings, one-based root-relative targeting, bounded up/down traversal, absolute deadline expiry and consume-before-dispatch reset. Explicit ancestor entry validates the resolved target's actual owning ancestry and preserves ownership. Profiles retain binding configuration and restore idle scope; Q-16 policies and later input owners are documented.
- Focused checks: `cargo test --offline --locked -p plymux-core --test focus prefix_strategies_and_ancestor_entry` (1 passed, including the final profile case); `cargo check --offline --locked -p plymux-native --lib` (passed); `git diff --check` (passed). Cases cover all three level bindings, deepest traversal both ways, root boundaries, unchanged focus, independent roots, exact timeout expiry, consumed scope reset, ancestor entry, ambiguous binding rejection and idle profile restoration.
- Build/result: `86613ff6` plus 03.11, Rust 1.98.1, Linux x86-64 GNU. [Contract and evidence](crates/plymux-core/PREFIX.md#0311-strategies-and-policy). No group gate ran.

03.12 owns registered semantic services and target feedback; 06.13–06.15 own physical decoding, timers and literal forwarding. G03.4/G03.5 routing integration, G03.6 delivery and G06.4 input integration remain pending. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-03-12"></a>
## 03.12 — Registered Prefix selection and dispatch

Completed 2026-09-06. Canonical task: [TODO 03.12](TASKS.md#todo-03-12).

- Delivered registered workspace.prefix-* inspection, selection, traversal, cancellation, configuration, ancestor-entry and dispatch services. Indicators expose selected level/object/occurrence identity; stale or expired scope cancels explicitly. Dispatch consumes scope, releases callback borrows and publishes before invoking the ordinary registry with captured identity and caller capabilities. Package registrations include the services.
- Focused checks: `python3 scripts/native-build.py prefix-check --output /tmp/plymux-0312` (passed); `git diff --check` (passed). A separately loaded probe verifies captured-occurrence effects and repeated-consumption rejection, independent roots and unchanged application focus. Additional cases verify step/cancel, stale-focus feedback and actual workspace.rename dispatch through the captured object adapter.
- Build/result: `0c41c245` plus 03.12, Rust 1.98.1, Linux x86-64 GNU. Native identity `fd2a2729204bba3e18074196fa91d531e5ed930c1dba4c0ed9d28a7b67ff1336`; all 178 input and 27 artifact hashes matched the passing `/tmp/plymux-0312/contract.json`. [Contract and evidence](crates/plymux-native/PREFIX.md).

G03.4/G03.5 combined routing integration and G03.6 installed delivery remain pending; G06.4 owns physical input, timers and literal forwarding. No group gate or epic is closed. No extra tests ran during this recording step.

<a id="todo-g03-1"></a>
## G03.1 — Independent realization integration

Completed 2026-09-06. Canonical gate: [TODO G03.1](TASKS.md#todo-g03-1).

- Combined verdict: synthetic portions of S-01–S-04, S-16, S-20 and S-22 passed after all 03.01–03.21 implementation items finished. Independent topology, reflow, focus, review state and Prefix identities coexist with shared sources, stable homes and resource-preserving moves/reconnects.
- Gate checks: `python3 scripts/native-build.py ACTION --output /tmp/plymux-g031-ACTION` passed for `architecture-check`, `composition-check`, `annotation-check`, `moves-check`, `entry-check`, `borrow-check`, `snapshot-check`, `layout-edit-check` and `host-check`; `cargo test --offline --locked -p plymux-core --test recursive_gate` (1 passed); `cargo test --offline --locked -p plymux-core --test focus prefix_` (3 passed). [Exact action/build identities, results and scenario mapping](doc/G03-EVIDENCE.md).
- The completion audit found missing combined S-03 scroll/selection/shared-edit evidence. The expanded case passed with `python3 scripts/native-build.py composition-check --output /tmp/plymux-g031-composition-review`, superseding the initial composition result. Identity `71b6487ae082b94e524fda9c0a9e3e7820a649e28659ef4b24b6ac645ae9fbd0`; all 179 input and 21 artifact hashes matched. Other eight native results retain matching artifacts; their only changed omnibus input is the composition fixture they do not execute. Two initial core fixture API compile mistakes were corrected before its passing run.
- Build/result: `852d29fd` plus gate regressions, Rust 1.98.1, Linux x86-64 GNU. No product implementation changed or broad campaign ran. `git diff --check` passed.

G03.2–G03.6 remain pending. Group 05 owns real producers and terminal-width semantics, Group 06 physical clients/input, Groups 09/10 durability and G12 final acceptance. No other gate or epic is closed. No extra tests ran during this recording step.

## G03.2 — Layout and structure interactions

Completed 2026-09-06. Canonical gate: [TODO G03.2](TASKS.md#todo-g03-2).

- Passed two seeded native workloads (770 and 24301, 48 interaction steps each), combining deep nesting, references, independent geometry, hide/show, local layouts, moves, profiles, deletion and name reuse. Publication and source/hit mapping assertions passed; explicit cleanup restored baseline occurrence/resource counts. Peak source fan-out was 10 occurrences and global reconciliation scope 8 roots; the compositor retains no persistent cache.
- Exact checks: `python3 scripts/native-build.py layout-edit-check --output /tmp/plymux-g032` passed; `cargo test --offline --locked -p plymux-core --test recursive_gate realization_depth -- --nocapture` passed (1 case, 1 filtered out); `git diff --check` passed. Fixture errors were repaired before the final passing runs. [Detailed results and measurement limits](doc/G03-EVIDENCE.md#g032--layout-and-structure-interactions).
- Build/result: `b3355214` plus G03.2 regression fixtures, Rust 1.98.1, Linux x86-64 GNU. Native identity `1c04e629c7f773cc7c7c78568ae91010af5921ea4ea3670a2d8eb4bc71f05c84`; completion inspection verified all 180 input and 23 artifact hashes against the passing contract. Group 03 implementation and Group 02 prerequisites preceded the gate; applicable G03.1 evidence was reused.

G03.3–G03.6 remain pending. Groups 05/06 own real producers/physical clients, Groups 09/10 durability, and G12 final acceptance. No extra tests ran during this recording step.

## G03.3 — Live contract review

Completed 2026-09-06. Canonical gate: [TODO G03.3](TASKS.md#todo-g03-3).

- Recorded implemented Q-03/Q-04 layout/reference/profile rules, selector binding, annotation/source identity and native callback boundaries in [Live workspace contracts](doc/LIVE-WORKSPACE-CONTRACTS.md). Corrected stale profile obligations, saved-descendant validation and same-target update rules; synchronized E-07/E-11 evidence without closing either epic.
- Verification: reviewed actual core/native code and topic contracts; checked relative contract file links, parsed epic JSON and matching E-07/E-11 evidence links, ran `git diff --check`, and regenerated/verified documentation SHA256SUMS. All passed. No application tests reran.
- Build/result: `e958e051` plus documentation changes only. Reused valid G03.1/G03.2 runs after Group 03 implementation and Group 02 prerequisites completed. SHA-256 inspection confirmed matching artifacts for G032 and G03.1 composition-review, entry, borrow, snapshot and moves reports; all 180 G032 inputs also matched. Older input differences are unrelated gate fixtures, with no product code changes. [Exact preceding commands/build identities and review evidence](doc/G03-EVIDENCE.md#g033--live-contract-review).

G03.4–G03.6 remain pending. Groups 04–06 own retained C, real terminal producers and physical clients; Groups 09/10 own durability and package/reference closure; G12 owns final acceptance. No wire/disk schema or epic completion is claimed. No extra tests ran during this recording step.

## G03.4 — Prefix scope through native services

Completed 2026-09-06. Canonical gate: [TODO G03.4](TASKS.md#todo-g03-4).

- Passed synthetic S-24/S-25 native scope: distinct prefixes select all three workspace levels in two independent roots; single-prefix traversal, repeated occurrences, boundary rejection and stale targets after moves/root changes preserve focus, geometry and ownership.
- Exact gate: `python3 scripts/native-build.py prefix-check --output /tmp/plymux-g034` passed (`native prefix passed`). Reused unchanged G03.1 `cargo test --offline --locked -p plymux-core --test focus prefix_` evidence (3 passed). `git diff --check` and documentation hash verification passed. [Detailed gate evidence](doc/G03-EVIDENCE.md#g034--prefix-scope-through-native-services).
- Build/result: `8b0960c5` plus the native gate fixture, Rust 1.98.1, Linux x86-64 GNU; identity `e67a58ad7f0fb42e575b74f794e60bbed944eda94ac4dc7795ddc4fc0f766831`. Completion inspection confirmed all 181 input and 27 artifact hashes matched the passing contract. Group 03 implementation and Group 02 prerequisites preceded the gate; no product code changed or cases failed/skipped.

G03.5/G03.6 remain pending. Group 06 owns physical decoding/timers/client input, Group 05 real terminal behavior, Groups 07/08 application interaction, and Groups 09/10 durable profiles/restore. No extra tests ran during this recording step.

## G03.5 — Public workspace command integration

Completed 2026-09-06. Canonical gate: [TODO G03.5](TASKS.md#todo-g03-5).

- Verified command-built nested/repeated views, independent layout/focus, profile capture/resume, rename/move/delete/rebind, empty containers and exactly two synthetic provider starts/teardowns. The inventory includes typed command targets/variants and retained byte adapters; 138 incorrect registry scopes reject.
- Exact checks: `python3 scripts/native-build.py workspace-check --output /tmp/plymux-g035`; `python3 scripts/native-build.py creation-check --output /tmp/plymux-g035-creation`; `python3 scripts/native-build.py lifecycle-check --output /tmp/plymux-g035-lifecycle`; `python3 scripts/native-build.py focus-check --output /tmp/plymux-g035-focus`; `python3 scripts/native-build.py references-check --output /tmp/plymux-g035-references`; `python3 scripts/native-build.py profiles-check --output /tmp/plymux-g035-profiles`. All passed; valid G03.1 moves/G03.2 layout evidence reused. Fixture argument/publication assertions were corrected before the final passing run. [Detailed evidence and inventory](doc/G03-EVIDENCE.md#g035--public-workspace-command-integration).
- Build/result: `99d349db` plus gate fixtures/build action, Rust 1.98.1, Linux x86-64 GNU; native identity `713ffa29bed5836c5374dca9f695170346839bd6dcf5a519f4dfb3164d65ae1c`. Final combined report matches all 184 inputs/27 artifacts; family artifacts match, with only unused new gate fixtures/build-branch input differences. Group 03 implementation and Group 02 prerequisites preceded the gate. Added file links, documentation hashes and `git diff --check` passed.

G03.6 remains pending. Group 05/05.16 owns real producers; G06/G12 rerun the services with real processes and both clients; Groups 09/10 own durable profiles. No extra tests ran during this recording step.

## G03.6 — Native workspace delivery

Completed 2026-09-06. Canonical task: [TODO G03.6](TASKS.md#todo-g03-6).

- Delivered the combined native recursive workspace service: command-created independent views, layouts/navigation, references, profiles, named entry, both Prefix strategies, scoped client/surface/buffer state, and invalid-target/deletion/empty-container behavior. Installed host, SDK and modules are usable at `/tmp/plymux g036 ready`; [delivery evidence](doc/G03-DELIVERY.md) records artifacts and later owners.
- Exact passing checks: `python3 scripts/plymux-package.py build --output /tmp/plymux-g036-package`; `python3 scripts/plymux-package.py install --image /tmp/plymux-g036-package/image --prefix '/tmp/plymux g036 ready'`; `'/tmp/plymux g036 ready/bin/plymux-host' --load workspace --load layout --load synthetic-text --load annotations --command workspace.command list`; `python3 scripts/workspace-installed-check.py --prefix '/tmp/plymux g036 ready' --output /tmp/plymux-g036-consumer --rustc /root/.rustup/toolchains/1.98.1-x86_64-unknown-linux-gnu/bin/rustc`; `python3 scripts/native-build.py client-state-check --output /tmp/plymux-g036-client-state`. Reused valid G03.1–G03.5 evidence after all Group 03 implementation and Group 02 prerequisites completed.
- Build/result: `12bdfdd2` plus delivery runner/docs, Rust 1.98.1, Linux x86-64 GNU; identity `6b22a4f38748b7cba269ae2aa3bbd708ffc0d0b96431a761d5f44cddda213654`. Installed consumer passed (4 inputs/26 artifacts match); refreshed client-state passed (184/23 match). Capability inspection passed 616 rows/six crosswalks; documentation hashes and diff checks passed. No unresolved failures or skipped required cases.

Group 03 has no pending gate. E-07/E-11 remain in progress: Group 05 owns real producers, Group 06 ordinary clients/protocol, Groups 09/10 durability, and G12 final installed-product acceptance. No extra tests ran during this recording step.

## 04.01 — Producer and client boundaries

Completed 2026-09-06. Canonical task: [TODO 04.01](TASKS.md#todo-04-01).

- Delivered the [source audit and operational context contracts](doc/TERMINAL-BOUNDARIES.md): producer interpretation/process/application input versus physical backend/decoder, with explicit inputs, ownership, ordered effects, deadlines, cleanup and storage bridge exits. Captured hidden global coupling, focus encoding in `window.c`, and descriptor ownership outside `tty_close`; synchronized E-05 as in progress.
- Verification: compared all 13 listed C/header files byte for byte with `git show e476c1230b958df0cb12977517d24b3dc931375b:<path>`; all matched. Reviewed added relative file links and matching E-05 Markdown/JSON state/evidence. Regenerated the 44-file documentation manifest; `(cd doc && sha256sum -c SHA256SUMS)` and `git diff --check` passed. No application tests ran.
- Source/result: `a15be6d8` plus boundary documentation; pinned tmux 3.7c source unchanged. This completes the audited boundary decision, not executable terminal extraction. 04.02–04.14 own implementation, Groups 05/06 integration and Group 12 bridge retirement. G04.1–G04.5 remain pending.

No extra tests ran during this recording step.

## 04.02 — Incremental producer parser

Completed 2026-09-06. Canonical task: [TODO 04.02](TASKS.md#todo-04-02).

- Delivered standalone retained-C recognition and the owning `plymux-terminal` Rust interface: explicit producer action sinks, incremental control/escape/UTF-8 handling, bounded string collection, monotonic deadlines, reset, callback reentry rejection and panic containment. Pinned tables/notices and comparison fixtures are retained; the production parser has no old pane/engine or libevent dependency. [Implementation and evidence](doc/TERMINAL-PARSER.md).
- Focused checks passed: `cargo test --offline --locked -p plymux-terminal --test recognition` (3 tests); `cargo clippy --offline --locked -p plymux-terminal --all-targets -- -D warnings`; `cargo fmt -p plymux-terminal -- --check`.
- Reused passing `PATH=/usr/bin:/bin CC=/usr/bin/gcc python3 scripts/check-terminal-parser.py --sanitize` (234 cases, 1,383 chunk schedules, seed 402, UBSan) and `python3 scripts/check-terminal-semantics.py > /tmp/plymux-semantic-result.json` (7 real-PTY comparisons of screen/history, cursor, alternate state, title and replies). Relevant source, fixture, harness, baseline binary and object hashes match. The final lifetime fixture passed `PATH=/usr/bin:/bin /usr/bin/gcc -std=c11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -I terminal terminal/parser.c tests/terminal/native-lifetime.c -o /tmp/plymux-native-lifetime`, then `/tmp/plymux-native-lifetime`. System GCC resolved the earlier toolchain link failure; no failed build was counted as passing.
- Build/result: `e5b2660d` plus the extraction, Rust 1.98.1, Linux x86-64 GNU; parser SHA-256 `3dcab1a72902e5d9803e5dad984db2c3e7a5e60bd7f617b829063d18889e5b87`. No unresolved 04.02 failure or skipped required check.

G04.1–G04.5 remain pending. 04.03/04.04/04.13 own ordered outputs, producer state and complete semantic handlers; 05.14 owns canonical-provider integration, Group 06 ordinary clients, and G12 final installed acceptance. No extra tests ran during this recording step.

## 04.03 — Captured terminal mutations and ordered effects

Completed 2026-09-06. Canonical task: [TODO 04.03](TASKS.md#todo-04-03).

- Delivered retained-C producer storage with owned observations captured before overwrite, scroll and eviction; independently coalesced display damage; and bounded, policy-controlled effects/queries sharing sequence order with content changes. Replies preserve issue order across drains, with cancellation, expiry and stale-request rejection. Fixed extended-slot growth and clipboard-query overtaking. [Implementation, ownership and detailed evidence](doc/TERMINAL-OUTPUT.md).
- Focused checks passed: `cargo test --offline --locked -p plymux-terminal --test output --test effects` (7 output + 6 effect tests, no skips); `cargo test --offline --locked -p plymux-terminal --test output` (7 passed again after allocation preflight repair); `cargo clippy --offline --locked -p plymux-terminal --all-targets -- -D warnings`; `cargo fmt -p plymux-terminal -- --check`.
- Native checks passed: `PATH=/usr/bin:/bin CC=/usr/bin/gcc python3 scripts/check-terminal-grid.py --sanitize` (20 fixed snapshots / 741 trace lines, UBSan). The ownership fixture compiled with `PATH=/usr/bin:/bin /usr/bin/gcc -std=c11 -Wall -Wextra -Werror -DPLYMUX_GRID_TEST -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -I terminal terminal/capture-grid.c tests/terminal/capture-grid-lifetime.c -o /tmp/plymux-capture-grid-lifetime`; `timeout -s KILL 5 /tmp/plymux-capture-grid-lifetime > /tmp/plymux-capture-grid-final-asan.log 2>&1` exited 0 with no diagnostics, including the repaired 1,024-operation retention case. An earlier terminated ASan invocation is not counted as a pass; its cause was not established.
- Build/result: `d6a42802` plus 04.03, Rust 1.98.1, Linux x86-64 GNU. Completion inspection matched the recorded final C/Rust/fixture hashes. Scoped whitespace, documentation links/hashes and capability inspection passed. No unresolved 04.03 implementation failure or missing required focused check.

G04.1–G04.5 remain pending. 04.04/04.13 own complete terminal state/semantic handlers, 05.03/05.14 canonical publication/provider integration, 04.05/05.08 reply transport, and Groups 06/08 client effects; G12 owns final installed acceptance. No extra tests ran during this recording step.

## 04.04 — Producer compatibility state

Completed 2026-09-06. Canonical task: [TODO 04.04](TASKS.md#todo-04-04).

- Delivered producer-owned modes, cursor/margins, ordinary and alternate save slots, tabs, palette/metadata, separate primary/alternate storage and captured resize within geometry, storage and publication bounds. Fixed live and saved cursor restoration through retained overflow. [Implementation, inventory, authority and retirement owners](doc/TERMINAL-STATE.md).
- Focused checks passed on the repaired build: `cargo test --offline --locked -p plymux-terminal --test state --test resize` (11 state + 8 resize cases); `cargo clippy --offline --locked -p plymux-terminal --all-targets -- -D warnings`; `cargo fmt -p plymux-terminal -- --check`. Reused seven passing output cases from `cargo test --locked --offline -p plymux-terminal --test resize --test output` for unchanged mutation operations. Two cursor expectations match standalone pinned-screen comparisons; the first regression failed before repair and passed afterward.
- Native checks passed: `PATH=/usr/bin:/bin CC=/usr/bin/gcc python3 scripts/check-terminal-grid.py --sanitize` (27 snapshots / 954 trace lines, UBSan). Compiled the ownership fixture with `/usr/bin/gcc -B/usr/bin/ -std=c11 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=all -I terminal terminal/capture-grid.c tests/terminal/grid-resize-lifetime.c -o build/terminal-state-evidence/grid-resize-lifetime`; `ASAN_OPTIONS=detect_leaks=1 build/terminal-state-evidence/grid-resize-lifetime` exited 0 without diagnostics. The earlier toolchain link failure was resolved and was not counted as a pass.
- Build/result: `7a0c434e29826388da4cc0e0be881c3c45d9174d` plus 04.04, Rust 1.98.1, Linux x86-64 GNU. Completion inspection matched all nine recorded final source/fixture hashes. Capability inspection, changed-file links/whitespace and the 48-file documentation manifest passed. No unresolved implementation failure or missing required focused check.

G04.1–G04.5 remain pending. 04.08 owns width/resources, 04.12–04.14 encoding/complete semantic handlers/profile, 05.01 the canonical/producer split, 05.14 provider integration and G12 final installed acceptance. No extra tests ran during this recording step.

## 04.05 — Owned PTY/process lifecycle and I/O

Completed 2026-09-06. Canonical task: [TODO 04.05](TASKS.md#todo-04-05).

- Delivered shared-runtime PTY launch with explicit executable/argv/cwd/environment, controlling terminal and process groups, hidden ingestion, ordered partial I/O, resize/signals, independent EOF/exit, deadlines, cancellation and reaping. Fixed implicit shell fallback and preserved ownership through admission failure and final callbacks. [Implementation, limits and detailed evidence](crates/plymux-native/PROCESS.md).
- Focused checks passed: `cargo test --offline --locked -p plymux-native process_tests:: -- --test-threads=1` (9 cases); `cargo test --offline --locked -p plymux-native --lib io::tests` (5 cases); `cargo test --offline --locked -p plymux-native --lib reactor::tests` (3 cases); `cargo clippy --offline --locked -p plymux-native --all-targets -- -D warnings`; `/usr/bin/gcc -std=c11 -fPIC -Wall -Wextra -Werror -fsyntax-only runtime/process.c`. Zero failures/skips on the final applicable runs; unchanged I/O/readiness evidence reused after the exec repair.
- Build/result: `d8b06a25` plus 04.05, Rust 1.98.1, x86-64 GNU/Linux. `python3 scripts/native-build.py build --output build/native-process-0405` passed with contract `376facb5487a03495b861e79cd27fdb13e770f847ecdfd23431516d06fd4f8aa`; both affected native examples compiled against it. Completion inspection matched recorded source, test executable and build artifact identities. Changed-file formatting, documentation integrity and capability inspection passed; no unresolved implementation failure or missing required focused check.

G04.1–G04.5 remain pending. 04.12–04.14 own encoding, full interpretation and launch/profile policy; 05.14/05.16 own canonical producer integration and exit/restart policy; Group 06 owns ordinary clients and G12 final installed acceptance. No extra tests ran during this recording step.

## 04.06 — Physical-terminal capability and output mechanisms

Completed 2026-09-06. Canonical task: [TODO 04.06](TASKS.md#todo-04-06).

- Delivered `plymux_terminal::physical`: owned terminfo capabilities and TTY startup/restoration, composed-cell encoding, differential/scroll/BCE output, bounded partial-write buffering and an independent disposable cache. No old pane/scene ownership or scheduler is required. Shutdown preserves accepted output and restores OS settings; invalid/oversized frames cannot change output/cache state. [Implementation, limits, exact native commands and detailed evidence](crates/plymux-terminal/PHYSICAL.md).
- Focused checks passed: `cargo test --offline --locked -p plymux-terminal --test physical_output --test physical_tty` (9 output + 8 real-PTY cases); `cargo test --offline --locked -p plymux-terminal --lib capabilities::tests -- --test-threads=1` (4 cases, unchanged capability evidence reused); `cargo clippy --offline --locked -p plymux-terminal --all-targets -- -D warnings`; `cargo fmt -p plymux-terminal -- --check`. Zero failures/skips on the final applicable runs.
- `cargo build --offline --locked -p plymux-terminal --example physical-fixtures`, then `python3 scripts/check-physical-output.py > build/physical-0406/output-result.json`: five 24×6 display/cursor/alternate-state comparisons passed against pinned tmux 3.7c, with seven-byte fragments, covering composed output, wide edits, scrolling, resync and VT100 ACS. The native capability lifetime fixture passed eight contexts under ASan/UBSan/leak checks, exit 0 without diagnostics, using system GCC and `ASAN_OPTIONS=detect_leaks=1:abort_on_error=1:handle_segv=0`. The earlier incompatible toolchain and terminated default-ASan-handler invocation are not passing evidence; the latter's cause remains unestablished.
- Build/result: `5bbb5f36` plus 04.06, Rust 1.98.1, Debian 12 x86-64 GNU/Linux; combined source/fixture SHA-256 `2514f13cf5453f8aa7f3538de53c909074a164d005b1b396075412fead2f3849`. Completion inspection matched recorded source and executable identities. Scoped formatting, documentation integrity and capability inspection passed.

G04.1–G04.5 remain pending. 04.07/04.08/04.09 own decoding, shared width/resources and the combined FFI audit; 06.01/06.03/06.06/06.21 own ordinary client frames, input, resync and suspend/resume; 06.25 owns client effects and G12 final installed acceptance. No extra tests ran during this recording step.

## 04.07 — Physical input decoding and explicit deadlines

Completed 2026-09-06. Canonical task: [TODO 04.07](TASKS.md#todo-04-07).

- Delivered `plymux_terminal::input::Decoder`: owned key/UTF-8, mouse, focus, literal paste and terminal-reply events; explicit monotonic deadlines/erase configuration; bounded byte admission; query correlation, cancellation and quarantine; permanent transport cleanup. Retained C recognition is independent of server routing and Vim policy. [Implementation, exact native commands and evidence](crates/plymux-terminal/INPUT.md).
- Focused checks passed: `cargo test --offline --locked -p plymux-terminal --lib input::` (13 cases); `cargo test --offline --locked -p plymux-terminal --test input_decoder` (12 cases); `cargo test --offline --locked -p plymux-terminal --test physical_tty physical_decoder` (one real-PTY case); `cargo test --offline --locked -p plymux-terminal --lib capabilities::tests -- --test-threads=1` (four cases); `cargo clippy --offline --locked -p plymux-terminal --all-targets -- -D warnings`; `cargo fmt -p plymux-terminal -- --check`.
- `PATH=/usr/bin:/bin CC=/usr/bin/gcc python3 scripts/check-input-decoder.py --sanitize` passed 342 pinned inventory entries and 83 native probes under UBSan. The borrowed-buffer fixture compiled with `/usr/bin/gcc -B/usr/bin -std=c11 -Wall -Wextra -Werror -g -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie terminal/input-keys.c tests/terminal/input-keys-lifetime.c -o /tmp/plymux-input-keys-lifetime`; `ASAN_OPTIONS=detect_leaks=1 /tmp/plymux-input-keys-lifetime` exited 0 without diagnostics. The initial toolchain link failure was resolved using system GCC.
- Build/result: `0c2e5c68` plus 04.07, Rust 1.98.1, Debian 12 x86-64 GNU/Linux; combined source/fixture SHA-256 `c3911819714e28dcb676029750456ee4f43c3a798a04604e89352c9a5103eec4`. Completion inspection matched all 18 recorded source and four executable identities. No unresolved implementation failure or missing required focused check; documentation/capability integrity checks passed.

G04.1–G04.5 remain pending. 04.08–04.12 own shared resources, combined FFI/regression review and application encoding; 06.03/06.04/06.06 own ordinary-client input/query/reconnect integration, 06.13–06.15/06.31 Prefix policy, 06.25 effects and 06.33 shared input authority. G12 owns final installed acceptance. No extra tests ran during this recording step.

## 04.08 — Unicode, styles and retained resources

Completed 2026-09-06. Canonical task: [TODO 04.08](TASKS.md#todo-04-08).

- Delivered explicit immutable Unicode policies, retained C combining/colour algorithms, typed palettes, DEC ACS projection and shared OSC 8 resources. Grid/history observations, saved state and independent physical frames retain their payloads through reset; final release returns the original resource budget. Long safe links render without the obsolete 2048-byte rejection. Vendored Unicode sources and package notices are included; SIXEL remains explicitly disabled.
- Focused checks passed: `cargo test --offline --locked -p plymux-terminal --test unicode` (6), `cargo test --offline --locked -p plymux-terminal --test colour` (8), `cargo test --offline --locked -p plymux-terminal --test resources` (6), and `cargo test --offline --locked -p plymux-terminal --lib input::replies` (8).
- Combined checks passed: `cargo test --offline --locked -p plymux-terminal --test output --test resize --test state --test resource_lifecycle` (7 + 8 + 11 + 6); `cargo test --offline --locked -p plymux-terminal --test resource_lifecycle --test physical_output` (6 reused + 9). Total: 69 distinct focused Rust cases, zero final failures/skips. `CC=/usr/bin/gcc python3 scripts/check-colour.py` passed 512 table and 16 RGB comparisons. Both native ownership fixtures passed ASan/UBSan/leak checks without diagnostics; [exact commands, results and identities](crates/plymux-terminal/RESOURCES.md#focused-verification--2026-09-06).
- `cargo clippy --offline --locked -p plymux-terminal --all-targets -- -D warnings` and `cargo fmt -p plymux-terminal -- --check` passed. Seven package notice copies matched their sources; scoped documentation/capability integrity passed. Build: `db05d5a7c8d6295e364d84974a16f4c010c278f4` plus 04.08, Rust 1.98.1, Debian 12 x86-64 GNU/Linux. Completion inspection matched the recorded 47-file source identity `fe974b91eca65ac0716a90727169485bed98ca8a4cb9e42aace05a856739df79` and three executable identities.

G04.1–G04.5 remain pending. 04.13/04.14 own complete semantic actions and profile/install integration; 05.04/05.14 and 06.25 own canonical/provider/client resources, 07.04–07.06 view themes, and 09.05/09.06/10.05 durable resource schemas. No extra tests ran during this recording step.

## 04.09 — Audited Rust/C resource ownership

Completed 2026-09-06. Canonical task: [TODO 04.09](TASKS.md#todo-04-09).

- Delivered fallible `Parser::try_feed` callbacks with first-error/panic containment and no replay of prior effects; corrected three unsafe terminfo validation mismatches and formatted-output bounds; rejected overflowing native grid/parser allocation extents. Audited owning wrappers, allocation/free pairs, borrowed buffers, reentry, destruction and code residence, with recoverable errors distinguished from native/Rust fail-stop behavior. [Contracts and detailed evidence](crates/plymux-terminal/FFI.md).
- Focused checks passed: `cargo test --offline --locked -p plymux-terminal --test recognition` (7); `cargo test --offline --locked -p plymux-terminal --test output --test resize` (7 + 8); `cargo test --offline --locked -p plymux-terminal --lib capabilities::tests -- --test-threads=1` (5); `cargo test --offline --locked -p plymux-terminal --test physical_tty --test physical_output` (10 + 9); `cargo test --offline --locked -p plymux-native --lib process_unadmitted_launch_guard_cleans_up_after_transfer_and_unwind -- --test-threads=1` (1). Total: 47 focused Rust cases. Terminal Clippy/formatting and process-test formatting passed; the standalone borrowed-action fixture produced expected compiler error E0521.
- Native parser, grid, process and capability fixtures passed ASan/UBSan lifetime/failure checks, including allocation faults, empty/large buffers, retained copies, descriptor exhaustion and cleanup. [Exact commands, artifact identities and limitations](crates/plymux-terminal/FFI.md#focused-verification) retain one undiagnosed PIE sanitizer exit 139 alongside later passing default-handler and non-PIE runs; the failed invocation is not passing evidence. System libtinfo itself is uninstrumented.
- Build/result: `7b73cd965d1c738a67c2333e2b15ee63a7c098f2` plus 04.09, Rust 1.98.1, Linux x86-64 GNU, system GCC 12.2. Completion inspection matched the 82-file source/fixture digest `b79ff7a5f8eae203d3116fe2c4fa03052319329eefa65b0966dcbf06b29c012e` and all ten recorded artifacts. Scoped documentation/capability integrity passed; unchanged earlier component evidence retains its recorded scope.

G04.1–G04.5 remain pending. 04.10 owns driver integration, 04.13/04.14 complete terminal semantics/continuation and launch/profile delivery, 05.03/05.14 canonical capture/providers, Group 06 ordinary clients, and G12 installed acceptance. No extra tests ran during this recording step.

## 04.10 — Extracted regression, replay and lifecycle drivers

Completed 2026-09-06. Canonical task: [TODO 04.10](TASKS.md#todo-04-10).

- Delivered original tty-key/OSC11 assertion adaptations, reusable parser/physical-input fuzz replay, headless PTY lifecycle checks and standalone build/link inspection. Original fixtures and notices remain intact; [provenance, commands, source/artifact identities and later owners](tests/terminal/DRIVERS.md) distinguish extracted mechanisms from complete semantic/client integration.
- Focused checks passed: `cargo test --offline --locked -p plymux-terminal --test upstream_regressions -- --nocapture` (2 tests, 374 key + 216 colour assertions, whole/bytewise); `cargo test --offline --locked -p plymux-native --lib process_terminal_tests:: -- --test-threads=1` (2 tests covering hidden ingestion, independent backends, exactly-once actions/input, cancellation, failed exec and cleanup).
- `PATH=/usr/bin:/bin CC=/usr/bin/gcc python3 scripts/check-terminal-fuzz.py --sanitize --write-corpus build/terminal-fuzz-0410/corpus` passed 13 parser seeds/39 comparisons under ASan+UBSan. `python3 scripts/check-terminal-fuzz.py --target input --write-corpus build/terminal-fuzz-0410/input-corpus` passed 10 seeds/30 schedules after repairing diagnostic-event coalescing. [Actual Clang libFuzzer fixed replay and bounds checks](tests/terminal/FUZZING.md#focused-commands-and-results) also passed; no mutation campaign ran.
- `python3 scripts/check-terminal-isolation.py --output build/terminal-0410/isolation.json` passed a fresh build, both ported tests, five composed-frame outputs and forced linkage of all eight C leaves with only libc/libtinfo dependencies. Focused Clippy, formatting and documentation integrity passed. Build: `9a990e47` plus 04.10, Rust 1.98.1, Linux x86-64 GNU, GCC 12.2/Clang 14. Completion inspection matched the 132-file source digest `b5eaf08c61ce73f51d752a6e5cb4190b171a810b33f2fbe634c6bb518b68a7a5`, 72 isolated inputs and four available test executables; no unresolved required focused failure.

G04.1–G04.5 remain pending. 04.12–04.14 own application encoding, complete semantic handlers/continuation and launch profiles; 05.14 owns canonical ingestion, Group 06 ordinary clients/commands, and G12 installed acceptance. No extra tests ran during this recording step.

## 04.11 — Measured retention outcomes and bridge exits

Completed 2026-09-06. Canonical task: [TODO 04.11](TASKS.md#todo-04-11).

- Updated all 18 [retention records](doc/UPSTREAM-RETENTION.md) with actual extracted subsets, coupling, allocation/copy costs and concrete history/client/persistence/retirement owners. Added bounded native allocation and public Rust capture/output probes; corrected stale extraction and physical cache/resource descriptions.
- Focused checks passed: native GCC compile and `build/terminal-retention-0411/retention-costs` ([exact flags, workload and results](tests/terminal/RETENTION.md#native-allocation-observations)); `cargo run --offline --locked -p plymux-terminal --example retention-costs`; `rustfmt --check --edition 2024 crates/plymux-terminal/examples/retention-costs.rs`; `cargo clippy --offline --locked -p plymux-terminal --example retention-costs -- -D warnings`. The native probe returned all owners to zero tracked allocations; the 80×24 grid workload used 37,656 live requested bytes and peaked at 98,344 during narrowing. Rust measured 128 copied cell payload bytes for one overwrite and zero encoded bytes for unchanged frames. Limits and excluded costs remain explicit.
- Build/result: `8938a389b091e7935d68d94d1a1820e2a3ee9ae8` plus 04.11 probes/docs, Rust 1.98.1, GCC 12.2, Linux x86-64 GNU. Completion inspection matched all eight recorded probe/source/artifact identities, the unchanged 132-file 04.10 source manifest and 72 isolated inputs, reusing valid earlier evidence. Scoped documentation/epic/capability checks and all 48 documentation hashes passed; no required focused failure remains.

G04.1–G04.5 remain pending. 04.12–04.14 finish encoding/handlers/profiles; Group 05 owns canonical history/readers, Group 06 ordinary client adapters, Groups 09/10 saved formats, and 12.01–12.03 final retirement. No extra tests ran during this recording step.

## 04.12 — Application-facing input encoding

Completed 2026-09-06. Canonical task: [TODO 04.12](TASKS.md#todo-04-12).

- Delivered explicit producer-mode/profile key, mouse, focus and literal/streamed paste encoding without old pane/global-option/I/O discovery. Bounded atomic admission suppresses duplicate logical sequences, retains exact bytes on pressure, and handles closure/panic without ambiguous replay. [Implementation, provenance, commands and artifact identities](crates/plymux-terminal/APPLICATION-INPUT.md) include the repaired upstream stray ESC on invalid Ctrl+Meta rejection.
- Focused checks passed: `PATH=/usr/bin:/bin CC=/usr/bin/gcc python3 scripts/check-application-input.py --sanitize` (587 key + 90 mouse pinned comparisons, explicit atomic-rejection repair, ASan/UBSan buffer checks); `PATH=/usr/bin:/bin:/root/.cargo/bin CC=/usr/bin/gcc AR=/usr/bin/ar RUSTFLAGS='-C linker=/usr/bin/gcc -C link-arg=-B/usr/bin' cargo test --offline --locked -p plymux-terminal --test application_input` (6 tests); `cargo test --offline --locked -p plymux-native --lib process_application_input_tests:: -- --test-threads=1` (2 real-PTY tests: 36-byte literal delivery once, 256-chunk pressure/retry, stale process and resource cleanup). No required case skipped or unresolved focused failure.
- Build/result: `631163a3` plus 04.12, Rust 1.98.1, GCC 12.2, Linux x86-64 GNU; native oracle pin `e476c1230b958df0cb12977517d24b3dc931375b`. Completion inspection matched nine recorded source/fixture/executable identities, three pinned reference files and 48 documentation hashes. Native imports are only memcpy/strchr/strlen. Focused formatting, Python parsing, documentation/epic/capability checks passed.

G04.1–G04.5 remain pending. 04.13/04.14 own full semantic mode/profile integration; 05.08/05.14 canonical producer input/reply authority; 06.04/06.14/06.18 ordinary view mapping, Prefix, focus and paste policy; 12.02 final legacy dispatch removal. No extra tests ran during this recording step.

## 04.13 — Supported terminal actions and continuation

Completed 2026-09-06. Canonical task: [TODO 04.13](TASKS.md#todo-04-13).

- Delivered the production `semantics::Terminal` interpreter: screen/cursor/margins/tabs, primary/alternate state, modes/rendition, metadata/resources and ordered reports/effects. Fragmented input, resize and publication pressure retain continuation without duplicate delivery; repaired timeout reset, right-edge combining padding, encoded C1 handling, malformed SGR groups and REP failure retention. The [closed action matrix and verification record](crates/plymux-terminal/SEMANTICS.md#verification) identify actual handlers, compatibility decisions and source/artifact identities.
- Focused checks passed: `cargo test --offline --locked -p plymux-terminal --lib semantics::` (36 cases); `python3 scripts/check-terminal-screen.py` (17 pinned tmux screen comparisons); `cargo test --offline --locked -p plymux-native --lib real_pty_interprets_terminal_families_and_returns_ordered_replies -- --nocapture` (one real-PTY case, three reply handshakes, resize and complete cleanup). The combining-continuation C fixture passed ASan/UBSan without diagnostics using the exact compile/run commands in the linked record. `cargo clippy --offline --locked -p plymux-terminal --lib -- -D warnings` passed; after two conditional style fixes, `cargo test --offline --locked -p plymux-terminal --lib semantics::continuation_tests` (7) and `cargo test --offline --locked -p plymux-terminal --lib device_status_geometry_and_mode_queries_use_producer_state_and_profile` (1) passed again, reusing the other valid results.
- Build/result: `6cc15c51` plus 04.13, Rust 1.98.1, GCC 12.2.0, Linux x86-64; reference pin `e476c1230b958df0cb12977517d24b3dc931375b`. Completion inspection matched all 14 recorded source/artifact identities and 48 documentation hashes; independent code review found no remaining required implementation defect. Scoped formatting, documentation/epic/capability integrity and whitespace checks passed. No required focused case was skipped or remains failing.

G04.1–G04.5 remain pending. 04.14 owns launch profiles/assets, 05.14 canonical provider integration, 06.25 ordinary-client effects, 09.14/09.17/10.14 durable restoration, and G12 final installed acceptance. No extra tests ran during this recording step.

## 04.14 — Production launch specification and producer profile

Completed 2026-09-06. Canonical task: [TODO 04.14](TASKS.md#todo-04-14).

- Delivered ordinary launch/inspect/input/output/cancel/forget services with distinct executable and shell recipes, explicit cwd/environment/UTF-8 locale/geometry, stable process identity and retained lifecycle outcomes. Shipped `plymux-256color` terminfo/profile, verified bundled runtime dependencies and the installed `plymux-run` entrypoint. Repaired exit-time reply handling, blocked-output cleanup, large-screen continuation and missing SONAME packaging. [Implementation, exact focused commands and artifact identities](crates/plymux-native/LAUNCH.md#verification).
- Focused Rust checks passed: `cargo test --offline --locked -p plymux-native --lib launch::tests` (6); `cargo test --offline --locked -p plymux-terminal profile::tests::producer_queries_and_input_follow_the_shipped_profile -- --exact` (1); `cargo test --offline --locked -p plymux-native --lib io::tests::bounded_fifo_pause_and_stale_identity -- --exact` (1); `cargo test --offline --locked -p plymux-native --lib process_launch_tests` with the recorded GCC linker environment and staged `PLYMUX_TEST_TERMINFO` (3 real-PTY cases). Native-library Clippy and scoped formatting/static checks passed.
- `python3 scripts/plymux-package.py build --output build/terminal-launch-0414` and installation at `/tmp/plymux 0414 ready` passed. `python3 scripts/check-terminal-launch.py --prefix '/tmp/plymux 0414 ready' --output /tmp/plymux-launch-0414-check-final` passed all 19 cases: default shell, literal/shell arguments, child setup, real Vim, relocation and bundled-library resolution, 512×256 continuation, exact 300 KiB output, append preservation, exit/failure outcomes, blocked stdout/stderr cleanup and profile integrity. No skips or unresolved failures; this repaired run supersedes the initial 17-case result.
- Build/result: `a9dd69b2` plus 04.14, Rust 1.98.1/GCC 12.2, Linux x86-64 GNU. Contract `165ab191cc9a1b57aa6a52fa0a3b636e6336a35fc74a845ebe403d4243f45518`; package manifest SHA-256 `b1b7d199a6f8109b30c381b5b730276f530e39dcd2abe5abba357f21164b1b77`; final result SHA-256 `4412aa6e2a36ce380071a9eb607133fe37393033437b6b661cf9fd30f3a3fe19`. Completion inspection matched all 284 build inputs, 56 installed files, current fixture/results and documentation hashes.

G04.1–G04.5 remain pending after 04.15–04.18. 05.07/05.14/05.16 own sizing/canonical content/lifecycle; 05.17 shell metadata; 06.23/06.25 ordinary bootstrap/client effects; Groups 09–11 restoration/participants/templates; G06.5/G12.5 installed ordinary-client/final integration. No extra tests ran during this recording step.

## 04.18 — Static and dynamic plugin builds and dispatch

Completed 2026-09-06. Canonical task: [TODO 04.18](TASKS.md#todo-04-18).

- Delivered concrete `Host<Catalog>` dispatch for all 14 existing module methods, common static/dynamic admission and lifecycle, shared first-party implementations, external static crate selection, and relocatable hybrid/static-only packages. Activation, dependency/conflict validation, delegation, publication, cancellation and destruction retain common ownership boundaries; static-only excludes plugin loading and rejects dynamic requests explicitly.
- Focused checks passed: `cargo check --offline --locked -p plymux-native --lib`; `cargo check --offline --locked -p plymux-modules`; `cargo test --offline --locked -p plymux-native --lib admission::tests` and its `--no-default-features` variant (four cases each). `examples/native-catalog/check-parity.py` passed all-static, all-dynamic and both mixed directions, plus static-only/thin-LTO. `check-hotpath.py` passed three 4,096-update samples at batch sizes 1 and 64 per configuration; optimized assembly confirms concrete handler calls, without claiming a speedup. [Exact commands, callback/lifetime outcomes and artifact hashes](crates/plymux-native/STATIC-PLUGINS.md#focused-verification).
- Installed `scripts/check-plugin-modes.py` passed 23 cases covering relocation, the six first-party modules, workspace/PTY behavior, external authoring, mixed dispatch and loading rejection. After external artifact provenance changed, the 12 affected static cases passed again; the final help-only refresh passed both installed asset lookups. Loader inspection confirmed no plugin loader/discovery/bootstrap or plugin-shared files in static-only. [Exact package commands, results and evidence-reuse proof](packaging/README.md#plugin-mode-verification-0418).
- Build/result: `6adc60a6` plus 04.18, Rust 1.98.1, Linux x86-64 GNU. Final hybrid contract `e84d29084b8108c0711889d79f11973a88715fe627488fbea85d9925366cf1d3`; static-only `924991f9145ee09e0fc3243a15986b403f8ba7719b2f2256bbf376354dff2b57`. Completion inspection matched current source inputs, fixture artifacts and all 47 hybrid/36 static installed files, independently reconstructed the prior static component identity, and found no outstanding required focused failure or skip.

04.15–04.17 own typed events, queries, per-kind ordering and deferred/reentrant delivery. G04.1–G04.5 remain pending; G06 owns product consumers, 11.07/G11.3 external-authoring integration, and 12.09/G12.5 final installed configurations. No group gate or epic was closed, and no extra tests ran during this recording step.

## 04.15 — Typed native registration and subscriptions

Completed 2026-09-06. Canonical task: [TODO 04.15](TASKS.md#todo-04-15).

- Delivered nominal typed host/plugin kinds, concrete static callbacks, separately admitted dynamic callbacks, compiled per-kind static order, frozen dynamic order, indexed scoped subscriptions, nested membership epochs and cancellation. The actual host committed feed uses registered callbacks. Reciprocal kind owners work without artificial lifecycle dependencies; slot kind metadata is sealed to its typed callback.
- Focused checks passed: `cargo test --offline --locked -p plymux-native --lib events::` (29 hybrid/24 static-only), `cargo test --offline --locked -p plymux-native --lib admission::tests::event_` (6 per mode), and the lifecycle-cycle rejection (1 per mode). After sealing slot contracts, `cargo test --offline --locked -p plymux-native --lib events::tests::nominal_type_mismatch_and_wrong_concrete_targets_are_rejected_before_delivery` passed again in both modes. Static-only commands use `--no-default-features`. [Exact commands and evidence reuse](crates/plymux-native/EVENTS.md#focused-verification).
- Packaged external checks passed: `examples/native-events/check.py` (20 hybrid/9 static-only commands), `check-reciprocal.py` (8), and final `check-slot-contract.py` (5 per mode), including required compiler/startup rejections. These prove separate dynamic ownership with static event/query consumers, matching scope/order, teardown, and compile-time rejection of slot-kind replacement. [Exact package/fixture invocations and final repair results](crates/plymux-native/EVENTS.md#slot-contract-immutability-repair).
- Build/result: `e1b6c4e9a5c5edf4c38fd85fbf5d84f055c2dbf8` plus 04.15, Rust 1.98.1, Linux x86-64 GNU. Final SDK contracts: hybrid `4719500f4b3d46133ed672fbf4c66afef15a4c130a302a5328f6769fbe5dd131`; static-only `f36d9f810bb3e76e64758bf487d22e6cb1787cc43a1af8666407645ddabe38ac`. Completion inspection matched current source/SDK/fixture/artifact identities and independently reconstructed valid prior source evidence. No required focused failure or skip remains; README-only historical hash drift does not change executable evidence.

04.16 owns projected dispatch/reentry, typed result storage and legacy peer-storage migration; 04.17 owns deferred/causal integration. G04.1–G04.5 remain pending after all Group 04 implementation. Groups 05/06/09 own product consumers, 11.07/G11.3 external authoring, and G12 final installed acceptance. No tests ran during this recording step.

## 04.16 — Projected synchronous events and typed queries

Completed 2026-09-07. Canonical task: [TODO 04.16](TASKS.md#todo-04-16).

- Delivered explicitly projected live-state events, read-only all-response queries, sound model/local-state reentry, independent result storage, separate kind/plugin policies and partial/cancellation/panic outcomes. Concrete static handlers retain their generic gateway through nesting; persistent dynamic routing runs second. Legacy peer gathering and repeated command/provider owner lookups are removed. Actual host entrypoints coalesce edits and admit fresh reactions after the immutable committed feed.
- Focused checks passed: `cargo test --offline --locked -p plymux-native --lib events::projected::tests::` (11 hybrid/9 static-only), `host::projected_host::tests` (6 per mode), `host::legacy_gateway_tests` (2 per mode), affected registration tests (8) and the real-PTY interpretation/reply case (1). The additional ignored-nested-panic regression passed in both modes after reproducing and repairing further callback entry; its affected host publication test also passed. Static-only uses `--no-default-features`. [Exact commands, outcomes and evidence reuse](crates/plymux-native/SYNCHRONOUS.md#focused-verification).
- Fresh packaged `examples/native-projected/check.py` checks passed 23 hybrid/15 static-only commands, including five expected compiler rejections each, actual loaded-plugin nesting and retained answer destruction. At 256 calls per optimized case, small/reused query results and nested routing allocate nothing; fresh four-answer collections allocate once per query. Direct static targets and eliminated empty leaves retain accounting. Legacy catalog parity passed nine hybrid/four static-only commands on the unchanged migrated host; [package/fixture commands and comparison limits](crates/plymux-native/SYNCHRONOUS.md#focused-verification) retain both build generations.
- Build/result: `f5866fc6` plus 04.16, Rust 1.98.1, Linux x86-64 GNU. Final SDK identities: hybrid `64d8c3fe99301821535eb1ece10179e010878c6332dc75903605dc6d193645dc`; static-only `10eb0ec507bce44ee5c9c6c2beb7763af0a0711006f4749828ead558a5c5fd49`. Completion inspection matched all 222 package source inputs per mode, 13 fixture inputs and generated artifacts; independent code review found no remaining required defect. No required focused failure or skip remains.

04.17 owns returned/deferred causal delivery and 04.19 narrowed publication locality. G04.1–G04.5 remain pending after all Group 04 implementation; 05.11/06.33 own consumers, 11.07/G11.3 external authoring, and G12 final installed acceptance. No tests ran during this recording step.

## 04.17 — Deferred event batches and bounded causal dispatch

Completed 2026-09-07. Canonical task: [TODO 04.17](TASKS.md#todo-04-17).

- Delivered owned after-handler/next-turn batches, bounded admission/reservations, fresh scoped validation, cancellation and explicit partial errors. Persistent recipient cursors preserve static-first/dynamic-second order without replay; iterative fair draining permits long finite chains with bounded causal metadata. Actual observer/worker paths retain causality and explicit mutation authority; reactor registrations, interests and poll storage are reused. Resource-removal narrowing and invalidation phase/occurrence defects were reproduced and repaired.
- Focused checks passed: `cargo test --offline --locked -p plymux-native --lib deferred_host::tests::` (8 base cases per mode, including 4,096 alternating events); subsequent filters `deferred_host::tests::failures_keep_concrete_details_with_bounded_retention` (1), `deferred_host::tests::removing_` (2) and `deferred_host::tests::host_invalidations_` (2), each in both modes. Static-only adds `--no-default-features`. Valid recipient, causal-worker, scheduler/IO/reactor and real-PTY results are reused; [exact commands and component evidence](crates/plymux-native/DEFERRED.md#focused-verification).
- Fresh packaged `examples/native-deferred/check.py` checks passed 7 hybrid/4 static-only commands: each host completed 512 deferred events, 512 inline events and 1,024 query responses over 128 turns, including phase/order/scope/destruction cases. Unchanged legacy `examples/native-causality/check.py` evidence remains valid (11 hybrid/3 static-only commands), including loaded observers, read-only workers, authorized mutations and stale/deleted/cancelled snapshots. [Exact package invocations, results and evidence-reuse boundaries](crates/plymux-native/DEFERRED.md#final-packaged-sdk-results).
- Build/result: `7405aee7` plus 04.17, Rust 1.98.1, Linux x86-64 GNU. Final attribution SDK identities: hybrid `2e3d7dccc86e2cb4050e45c13b21229c1107e17b78038af86885e75b51f21854`; static-only `0c534aa348533a8be37ebba2f82501674f93d93bbd596df481f9c4c644439276`. Completion inspection matched all 228 source inputs, 5 fixture inputs and 6 hybrid/3 static artifacts, plus installed package identities; [final report hashes and repair evidence](crates/plymux-native/DEFERRED.md#host-invalidation-attribution-repair). No required focused failure or skip remains.

04.19 locality work and G04.1–G04.5 remain pending. 05.03/05.11, 06.33/06.41 and 09.03 own source/annotation, interaction/application-work and persistence integration; 06.49 owns installed measurement, 11.07/G11.3 external authoring, and G12 final acceptance. No group gate or epic was closed, and no tests ran during this recording step.

## 04.19 — Scoped navigation and publication locality

Completed 2026-09-07. Canonical task: [TODO 04.19](TASKS.md#todo-04-19).

- Delivered ordinary focus/navigation through root-bound prepared edits and actual narrow navigation fields, without whole-model staging. Cached subscription indexes preserve old/new membership and shared-resource notification. Atomic pre-apply rejection, hidden/repeated identities, independent geometry, conservative broad/failed writes, empty-scope behavior and owned causal continuation are verified.
- Focused core checks passed: `cargo test --offline --locked -p plymux-core --test focus` (6), `cargo test --offline --locked -p plymux-core --test focus_locality -- --nocapture` (6), `cargo test --offline --locked -p plymux-core --test publication --test client_state` (8), and `cargo test --offline --locked -p plymux-core --test publication_locality -- --nocapture` (5). Work/allocation counts remain fixed with unrelated objects, views and subscriptions varied independently; oversized valid edits use conservative fallback.
- Native `cargo test --offline --locked -p plymux-native --lib host::navigation_tests::` passed 6 cases in hybrid and 6 with `--no-default-features`. `cargo test --offline --locked -p plymux-modules --test navigation_locality -- --nocapture` passed in both default static-only and `--features dynamic-plugins` modes. Thirty-two ordinary commands allocate 1,666 times / 1,082,128 bytes in either mode, unchanged with 1 versus 128 unrelated roots/streams; each publication visits zero layout nodes and rebuilds zero closures. `python3 scripts/native-build.py focus-check --output build/0419-focused/native-focus` passed the separately built workspace/provider integration. [Exact commands, outcomes and limits](crates/plymux-native/LOCAL-PUBLICATION.md#focused-verification).
- Build/result: `8ab703cb` plus 04.19, Rust/Cargo 1.98.1, Linux x86-64 GNU debug builds. Final SDK identity `7b0269ff9fcb0a673b744065f6d6d64a02666528e9f64c19b7ed37cbe0053b75`; completion inspection matched all 293 recorded inputs and 28 artifacts. No required focused failure or skip remains.

G04.1–G04.5 remain pending. 05.05/05.09/05.10/05.15 own rendering/cache integration; 06.49 owns the installed server/PTY/client path and measurement. No group gate or epic was closed, and no extra tests ran during this recording step.

## G04.1 — Preserved headless behavior

Completed 2026-09-07. Canonical gate: [TODO G04.1](TASKS.md#todo-g04-1).

- Verified preserved producer state/history/effects independently from physical output: fragmented parsing, queries, alternate screen, Unicode, mode-sensitive application input, real PTY exit/cleanup, decoder deadlines, terminal restoration and partial writes. All 19 Group 04 implementations and their prerequisites finished before the gate checks.
- Passing evidence: 173 distinct selected Rust tests; 234 parser cases/1,383 chunk schedules (seed 402); 27 grid snapshots; 677 native application-input comparisons; 342 decoder entries/83 probes; 528 colour comparisons; 23 screen streams; five physical display fixtures. [Exact commands, results, source/artifact identities and later owners](doc/G04-EVIDENCE.md#g04-1) record the bounded gate.
- Repaired missing original-fixture adaptations. Final `cargo test --offline --locked -p plymux-terminal --test upstream_regressions -- --nocapture` passed six tests, including all 507 original application-key assertions. `/usr/bin/python3 scripts/check-terminal-screen.py --output build/g04-1/producer/screen-cases` passed 23 cases. Unaffected results were reused. The unchanged UTF-8 script reproduced exit 1 on pinned tmux for exactly the U+110000 row; Plymux matches its unchanged U+FFFD golden. No unresolved required failure or skip remains.
- Build/result: `924fc52f4994afe38e719c30bb46cf95bd267bc2` plus retained-fixture adapters, Rust 1.98.1/GCC 12.2, Linux x86-64 GNU debug/test builds; pinned reference `e476c1230b958df0cb12977517d24b3dc931375b`. Completion inspection matched actual logs, final artifact identities and all 23 saved producer comparisons. Production sources and original goldens were unchanged during the gate.

G04.2–G04.5 remain pending; Group 05 owns canonical producer/view integration, Group 06 ordinary clients, Groups 09/10 durability, and G12 final installed acceptance. No epic was closed and no tests ran during this recording step.

## G04.2 — Instrumented failure paths and native event integration

Completed 2026-09-07. Canonical gate: [TODO G04.2](TASKS.md#todo-g04-2).

- Verified parser/input and PTY/callback ownership, failure effects, static/dynamic event/query ordering, equal and narrower mutable reentry, fair scoped continuations, cancellation and bounded pending storage. Added missing narrower A → B → A and ordinary tab-switch/hidden-continuation assertions; all Group 04 implementation and prerequisites finished before these bounded gate checks.
- Passing evidence: 512 parser libFuzzer executions with ASan/UBSan (seed 4022, maximum 512 bytes), instrumented parser allocation/reentry and C PTY failure seams; 138 physical-input cases under Memcheck (414 schedules); ten parent PTY lifecycle tests and one real-PTY interpreter/callback test; separately built mixed projected/deferred hosts under Memcheck. The empty-control-matched 48-byte libtest suppression and fork-child diagnostic limits are explicit; initial reports and seeds are preserved.
- Current hybrid/static-only SDK checks passed `examples/native-events/check.py`, `examples/native-projected/check.py --behavior-only`, `examples/native-deferred/check.py` and `examples/native-catalog/check-parity.py`. The 72 focused native test executions and `cargo test --offline --locked -p plymux-modules --test navigation_continuation -- --nocapture` in both default and `--features dynamic-plugins` modes passed. [Exact commands, results, identities, qualifications and reuse proof](doc/G04-EVIDENCE.md#g04-2) record the complete gate.
- Build/result: `87fb097dabe58fcbbb0a393dc699469dc81ca80f` plus G04.2 fixtures, Rust 1.98.1, GCC 12.2.0, Clang 14.0.6 and Valgrind 3.19.0 on Linux x86-64 GNU. Completion inspection matched current SDK, fixture, executable, corpus and log identities, including all 234 inputs per fresh SDK and reused 04.19's 293 inputs/28 artifacts. No production repair or unresolved required failure/skip remains.

G04.3–G04.5 remain pending; Group 05 owns canonical producer/projection integration, Group 06 ordinary installed clients, Group 09 durable reactions, G11.3 external-author parity and G12 final acceptance. No epic was closed and no tests ran during this recording step.

## G04.3 — Independence and bounded costs

Completed 2026-09-07. Canonical gate: [TODO G04.3](TASKS.md#todo-g04-3).

- Verified isolated producer/physical-backend builds and dependencies, real-PTY output/ACK/resize, copy/batch/overlap costs, static/mixed typed event/query and causal costs, concrete optimized static targets, and relocated static-only plugin execution without dynamic-plugin loading. All Group 04 implementations and prerequisites were complete before these checks.
- Passing evidence: `scripts/check-terminal-isolation.py` (18 commands, six regressions, five frames); `scripts/check-terminal-costs.py` and bounded `bench/measure.py --case output --case latency --case resize --profile release --lines 64 --samples 5` (three cases each); native/Rust retention counters; `examples/native-projected/check.py --reuse-behavior` (12 hybrid/seven static-only commands) and nine sequential 256-call samples. Relocation/code/dependency inspections passed. Valid matching-dispatch, finite-chain, registry/idle and 04.19/G04.2 navigation results were reused. [Exact commands, results, identities, repaired fixture failures and timing limitations](doc/G04-EVIDENCE.md#g04-3).
- Build/result: `9d3bc1044166833361287371a56c9a7627219e4f` plus measurement fixtures, Rust 1.98.1/GCC 12.2, Linux x86-64 GNU. Current G04.2 SDK identities remain valid: hybrid `c2ceb92a08641326a4fb88d73cbdf0780832220f683cae5f60d132e2ca20dfa0`, static-only `8ac1e5bef98987c3ebfc847b250de947cf4cdee2142f5cf2280c55dd20177408`. Completion inspection matched 640 source/artifact comparisons and the recorded evidence manifest. No unresolved required failure or skip remains; optional package-wide Clippy warnings are explicitly excluded from passing claims.

G04.4/G04.5 remain pending. 05.14 owns canonical ingestion, Group 05 projection/cache consumers, 06.23 the ordinary installed server/client path, 06.49 its measurements, G11.3 external-author parity and G12 final acceptance. No epic was closed and no tests ran during this recording step.

## G04.4 — Terminal and process completeness

Completed 2026-09-07. Canonical gate: [TODO G04.4](TASKS.md#todo-g04-4).

- Verified all 55 declared terminal families and extracted effect/resource/capability outcomes using valid G04.1/G04.2 evidence. All 19 implementation items and G04.1–G04.3 were complete before these checks. Repaired the installed checker for compiled terminal providers and actual runtime dependencies; added explicit restart/replacement and live-signal regressions.
- Passing checks: `python3 scripts/check-terminal-launch.py --prefix build/g04-4/launch/hybrid-prefix --output build/g04-4/launch/hybrid-results` and the same command with `--prefix build/g04-4/launch/static-only-prefix --output build/g04-4/launch/static-only-final` passed 19 cases each, including real shells/Vim, profile integrity and failure cleanup. `cargo test --offline --locked -p plymux-native --lib -- process_launch_tests::explicit_ process_launch_tests::live_stop_ --test-threads=1 --nocapture` passed all three selected real-child tests. [Exact environments, reusable results, repaired initial failure, artifact identities and limitations](doc/G04-EVIDENCE.md#g04-4) are recorded; no required skip or unresolved failure remains.
- Build/result: `4ebc68efb6038d792de269f076817ba89d62a88a` plus G04.4 checker/tests, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU. Both unchanged G04.2 SDK packages retain matching installed artifacts; the new lifecycle source is test-only. Completion inspection verified the final executable, 47 hybrid/36 static-only installed files and recorded result hashes.

G04.5 remains pending. 05.14/05.16 own canonical provider/lifecycle integration, 06.23/G06.5 ordinary-client launches, 06.25/G06.6 client/resource effects, and G12 final installed assets/storage after bridge removal. No epic was closed and no tests ran during this recording step.

## G04.5 — Combined reusable terminal and native SDK delivery

Completed 2026-09-07. Canonical task: [TODO G04.5](TASKS.md#todo-g04-5).

- Verified reusable terminal interpretation/input/effects, shared PTY lifecycle, physical-client rendering/input/TTY restoration, installed profiles and extended registered/projected/query/deferred SDK interfaces in hybrid and static-only modes. All 19 implementations, 02.12 and G04.1–G04.4 passed before this combined verdict; all 18 U-records and four bounded bridges retain concrete integration owners.
- Reused [G04.1–G04.4 gate results](doc/G04-EVIDENCE.md#g04-5), including the 55-family terminal matrix, 38 installed shell/Vim/profile/failure cases, three explicit lifecycle regressions, 72 focused native executions, isolated linkage and scoped locality/cost evidence. Read-only `python3 build/g04-5/installed/audit.py` and `python3 build/g04-5/retention/record-review.py` verified current artifacts and source continuity. Exact original commands, repaired failures, instrumentation limits and reuse qualifications remain linked in the combined record.
- Build/result: `0bb1c0afb0565f6e325c66826b2030bb467e96cb` reviewed on Linux x86-64 GNU, Rust 1.98.1/GCC 12.2; unchanged current G04.2 production SDKs, 47 hybrid/36 static-only installed files and the matching G04.4 lifecycle executable. Completion inspection confirmed retained outcomes and artifact hashes. No required skip, unresolved failure or external blocker remains.

No Group 04 gate remains pending. Canonical integration remains 05.14/05.16/G05; ordinary launch/effects and the early installed multiplexer path remain 06.23/06.25/06.49/G06; external-author parity remains G11.3 and final installed storage/assets/retirement G12. Epic and final capability stages remain open. No tests ran during this recording step.

## 05.01 — Canonical history and producer ownership decision

Completed 2026-09-07. Canonical task: [TODO 05.01](TASKS.md#todo-05-01).

- Selected bounded C producer storage and Rust canonical chunks after comparing canonical C adaptation and selective replacement. Recorded exact resize/history/alternate requirements, chunk/index capacities, memory/copy and pin budgets, Q-13's storage decision, and actual reader cutover owners. Runtime behavior is unchanged; this completes the ownership decision.
- Focused verification: `cargo test --offline --locked -p plymux-terminal --test resize --test state` passed 19 cases (8 resize, 11 state), zero failed/ignored. [Exact environment, command and result](crates/plymux-terminal/STORAGE.md#verification) identify the fresh `build/0501/target` dev/test build on `d2c1da31ff7612e3d78c89d86df85646e733fe51`, Rust 1.98.1/GCC 12.2, Linux x86-64 GNU. Completion inspection matched 63 runtime/build inputs and both test executables; existing G04.3 allocation/copy evidence was reused.
- Static review passed local links/anchors, JSON and prior-field preservation, the capability inspector (629 planned rows, zero errors), and all 51 documentation hashes.

05.02–05.04/05.11/05.14 own canonical implementation and provider/source cutover; 05.05/05.15 own projection and aggregate pressure/cache integration. All G05 gates and E-06/E-08 delivery remain pending. No extra tests ran during this recording step.

## 05.02 — Logical content, revisions and stable anchors

Completed 2026-09-07. Canonical task: [TODO 05.02](TASKS.md#todo-05-02).

- Implemented immutable typed content, producer epochs, retained span/revision roots, boundary-affinity anchors and explicit overwrite/delete/unavailable outcomes. The real terminal fragment adapter preserves raw text, widths, styles, owned links and row provenance; old snapshots survive producer destruction. Repaired and verified a cross-run Unicode boundary defect.
- Focused checks: `cargo test --offline --locked -p plymux-core --lib source::` passed 9 cases; `cargo test --offline --locked -p plymux-core --test source` passed 7; `cargo test --offline --locked -p plymux-terminal --test source` passed 3. All 19 passed with zero failed/ignored. `cargo check --offline --locked -p plymux-native --lib` passed. [Exact environment, repaired failures, results and reuse limits](crates/plymux-core/SOURCE.md#verification) identify `c5136f12e3eb62f770d13d1548ffa74267f7358c` plus 05.02 changes, Rust 1.98.1/GCC 12.2, Linux x86-64 GNU, and isolated `build/0502/target` artifacts. Completion inspection matched 11 source/build files and all three test executables to recorded hashes.

All G05 gates remain pending. 05.03 owns ordered capture/action provenance; 05.04 retention/pins/source checkpoints; 05.05 projections; 05.11/05.14 common source/publication and terminal provider integration; 05.15 aggregate pressure. No gate or epic was closed, and no tests ran during this recording step.

## 05.03 — Ordered canonical terminal capture

Completed 2026-09-07. Canonical task: [TODO 05.03](TASKS.md#todo-05-03).

- Connected the real producer collector to transactional canonical history and ordinary observer publication without views or attached clients. Preserved overwritten values, stable anchors, links, explicit hard breaks/tabs, ordered scroll/retention operations and resize provenance. Capture pressure retains the failed batch/input suffix for retry; independent glyph boundaries and paginated export were repaired.
- Focused checks: `cargo test --offline --locked -p plymux-terminal --test history -p plymux-modules --test terminal_capture` passed all 8 history and 2 native runtime cases, including fragmented/80-line output, retained anchors, real-PTY hidden output over 300 KiB, exactly-once replies and pressure cleanup. The boundary repair also passed 7 core content cases; valid 4 source-batch, 8 action/fragment and 11 screen results were reused. [Exact commands, environment, repaired failures and filter qualifications](crates/plymux-terminal/HISTORY.md#verification) record their distinct scopes; no required failure or skip remains.
- Build/result: `5ea3d0a3` plus the verified 05.03 changes, isolated dev/test build `build/0503/target`, Rust 1.98.1 (`48a229cea`)/GCC 12.2 on Linux x86-64 GNU. Completion inspection reviewed the actual code, diff, focused evidence and later integration owners.

All G05 gates remain pending. 05.04 owns integrated retention/pin policy, 05.05/05.06 projections/classification, 05.11/05.14 common source/provider integration, 05.12 persistence contributions and 05.15 aggregate pressure. No gate or epic was closed, and no tests ran during this recording step.

## 05.04 — Bounded sharing, pins and retention

Completed 2026-09-07. Canonical task: [TODO 05.04](TASKS.md#todo-05-04).

- Implemented bounded shared chunks/index nodes, inline glyph/record metadata, admitted range/full-snapshot pins, stable trimming, rolling retention with explicit loss, and preserve-mode backpressure. Ordinary terminal services expose pins, release/retry and separate ownership charges. Repaired staged capacity accounting, active-segment chunk pressure and provider revocation on unavailable/malformed reads.
- Focused verification: `cargo test --offline --locked -p plymux-terminal --test history --test retention -- --nocapture` passed 15 cases; `cargo test --offline --locked -p plymux-modules --test terminal_capture --test terminal_retention -- --nocapture` passed 3 real-PTY cases. Source unit, identity/batch/pin and fragment checks supply 35 further passing cases, with valid unchanged results reused. [Exact commands, environment, measurements, repaired failures and reuse limits](crates/plymux-terminal/RETENTION.md#focused-verification) record all 53 distinct cases; no required failure or skip remains.
- Build/result: `d15f5b26` plus the verified 05.04 changes, Rust 1.98.1 (`48a229cea`)/GCC 12.2, Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched 198 source inputs, 9 focused executables and the evidence hashes; documentation integrity also passed.

All G05 gates remain pending. 05.05/05.09/05.10 own projection/annotation consumers, 05.11/05.14 common source/provider integration, 05.15 aggregate/cache pressure, and 05.12/09.19 persistence/spill. No gate or epic was closed and no tests ran during this recording step.

## 05.05 — Independent source-to-display projections

Completed 2026-09-07. Canonical task: [TODO 05.05](TASKS.md#todo-05-05).

- Delivered shared borrowed-source projection through the ordinary native text provider and real-PTY history service: independent widths, stable anchored viewports, reversible Unicode/tab mappings, bounded resumable wrapping, cache pressure/reset recovery and retained overwritten observations. Production composition maintains occurrence relationships and reuses unchanged surfaces/frames. Repaired error paths that discarded other pending viewports, offscreen glyph failures and displacement overflow.
- Focused verification: `cargo test --offline --locked -p plymux-core --test source_projection projection_errors_ -- --nocapture` passed 4 cases (16 filtered); `cargo test --offline --locked -p plymux-core --test source_projection a_new_width_reuses_known_source_line_index_without_prefix_layout -- --exact --nocapture` passed 1 (19 filtered); `cargo test --offline --locked -p plymux-modules --test terminal_projection -- --nocapture` passed 1 real-PTY case after the repair. `cargo test --offline --locked -p plymux-native --lib composition -- --nocapture` previously passed 11 cases (143 filtered). [The evidence record](doc/VALIDATION.md#0505-independent-projections-and-dirty-composition--2026-09-07) links exact environments, all 68 distinct focused cases, repaired failures, measurements and valid reuse qualifications; no group suite is claimed.
- Build/result: `d357f6a94d3a9504c91a6daaf89d9dd07dbf6c17` plus verified 05.05 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched 208 source inputs, 11 focused executables and 6 evidence files to their recorded hashes and reviewed the actual repaired code. No required focused failure or external blocker remains.

All G05 gates remain pending. 05.06 owns terminal classification, 05.09/05.10 tagged annotations, 05.11/05.14 common source/full terminal provider integration, 05.15 aggregate lifecycle/admission, and 06.03/06.49 ordinary installed frame consumption. No gate or epic was closed, and no tests ran during this recording step.

## 05.06 — Terminal region capabilities

Completed 2026-09-07. Canonical task: [TODO 05.06](TASKS.md#todo-05-06).

- Delivered incremental, charged transcript/grid classification, certified emitted-line reflow, and exact current-grid clipping/panning through ordinary commands and borrowed services. Preserved source/link identities, explicit mixed-region reasons, stale mapping rejection and retention loss; repaired endpoint identity, wide-cell styling, recoverable command errors and screen-switch update pagination. Neither presentation claims exact application relayout.
- Focused verification: `cargo test --offline --locked -p plymux-modules --test terminal_capabilities --test terminal_projection -- --nocapture` passed 2 new real-PTY cases and 1 existing projection case after the final repairs. `cargo test --offline --locked -p plymux-terminal --test regions -- --nocapture` passed 7 cases. [Exact commands, environment, all results and repaired failures](crates/plymux-terminal/CAPABILITIES.md#focused-verification) also record 4 grid, 9 history, 6 retention and 1 core range cases: 30 distinct focused checks passed, with valid unchanged evidence reused. Documentation integrity passed; no required failure or skip remains.
- Build/result: `7f32d83973f0c13f0a80ef6211085a36cb2fab89` plus verified 05.06 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection reviewed the actual code/diff and matched all 29 source/document files and 7 focused executables to recorded hashes.

All G05 gates remain pending. 05.07/05.08 own sizing/input, 05.09–05.11/05.14 annotation/common source/provider binding, 05.15 aggregate/cache lifecycle, and 06.03/06.49 ordinary installed frame consumption. No gate or epic was closed, and no tests ran during this recording step.

## 05.07 — Leaf-local producer sizing

Completed 2026-09-07. Canonical task: [TODO 05.07](TASKS.md#todo-05-07).

- Delivered eleven sizing policies, configurable comparison ties, explicit principal handoff/loss, stable arrival and size epochs, and ordinary inspection/configuration over actual enrolled views. One prepared PTY/interpreter transaction preserves independent review geometry; reattachment, postcommit pressure/retry and alternate-screen cropping retain correct ownership and effects.
- Focused verification: `cargo test --offline --locked -p plymux-native --lib terminal_sizing::tests:: -- --nocapture` passed 5 cases (154 filtered); `cargo test --offline --locked -p plymux-terminal --test resize_transaction --test resize -- --nocapture` passed 11; `cargo test --offline --locked -p plymux-modules --test terminal_sizing -- --nocapture` passed 3 real-PTY cases in 1.04 seconds. All 19 passed, zero failures/ignored. The main PTY case verifies 25 resize signals, final epoch 26 and exactly-once query replies. [Exact environment, repaired failures and results](crates/plymux-native/TERMINAL-SIZING.md#focused-verification) include quota recovery and saved-primary reflow.
- Build/result: `d81c2750e783f363a4dddcbf3df77dc2bd743e67` plus verified 05.07 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched 23 source/document files and 4 test executables to recorded hashes. Documentation integrity passed.

All G05 gates remain pending. 05.08 owns input authority, 05.12 versioned sizing capture, 05.14 automatic content/provider enrollment and 06.20 installed controls; G06.5 and final G12 acceptance remain pending. No gate or epic was closed, and no tests ran during this recording step.

## 05.08 — Shared application input and terminal replies

Completed 2026-09-07. Canonical task: [TODO 05.08](TASKS.md#todo-05-08).

- Delivered one bounded producer input/reply writer, event deduplication, intact transport-chunked paste with cancellation, aggregate focus and optional exclusive control. Exact retained frame mappings reject stale/unmappable input; review stays view-local. Opaque producer-lifetime leases prevent old events reaching a forgotten/relaunched request with the same live view. Modes, profile, byte-sink ownership and cleanup are explicit.
- Focused verification: 7 authority, 4 mapping and 4 distinct real-PTY cases passed, with valid unaffected evidence reused. After the lifetime repair, `cargo test --offline --locked -p plymux-native --lib terminal_input::tests::event_receipts_deduplicate_across_clients_and_attach_leases_reject_stale_traffic -- --exact --nocapture` passed 1 case (169 filtered, 0.00s); `cargo test --offline --locked -p plymux-modules --test terminal_input replacement_producer_rejects_old_leases_on_the_same_request_and_view -- --nocapture` passed 1 case (3 filtered, 0.07s). Neither had failures or ignored cases. [Exact commands, environment, earlier results and repaired failures](crates/plymux-native/TERMINAL-INPUT.md#focused-verification) include ordering, reply uniqueness, capture-pressure cancellation, mapping and cleanup evidence; no whole-target rerun was required for the repair.
- Build/result: `4f3f1dc858c8e1155407f9590ef93a47d1fa4bcd` plus verified 05.08 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched all 22 source/document files and 2 focused executables to recorded hashes. Documentation integrity passed.

G05.1–G05.4 remain pending. 05.14 owns automatic resource/provider/compositor binding; 05.12 persistence excludes pending input and transient leases; 06.04/06.14/06.18 own client/protocol/prefix integration, and 06.22/06.39 connect buffer selection. G06/G12 acceptance remains pending. No gate or epic was closed, and no tests ran during this recording step.

## 05.09 — Tagged inline virtual-text flow

Completed 2026-09-07. Canonical task: [TODO 05.09](TASKS.md#todo-05-09).

- Delivered borrowed tagged Unicode/tab flow, retained contribution-buffer ranges, maintained annotation membership, local visibility and shared projection plans with exact source/annotation mappings. Paint-only styled-run split/merge preserves text and measured flow; excessive partitions return unavailable and recover after correction. Ordinary buffer/style commands and projection inspection use the shared host path.
- Focused verification: 29 distinct cases passed (10 model, 7 tagged projector, 1 existing source-prefix, 3 native helper and 8 ordinary provider cases), reusing unaffected results. Final repair: `cargo test --offline --locked -p plymux-modules --test inline_projection paint_only_styled_run_split_merge_and_boundary_changes_reuse_flow -- --exact --nocapture` passed 1 case (7 filtered, 0.00s); `cargo test --offline --locked -p plymux-modules --test inline_projection bounded_work_reports_plain_shared_inline_overlay_and_unchanged_frame_paths -- --exact --nocapture` passed 1 (7 filtered, 0.02s). Both had zero failures/ignored. [Exact commands, environment, repaired failures and measurements](crates/plymux-native/INLINE-PROJECTION.md#focused-verification) include two-width reuse, allocation/copy/callback counts and bounded recovery.
- Build/result: `e6763fec0e5b728bf2e5ebbdb428151d5472e125` plus verified 05.09 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched 30 source/document files and 5 focused executables to recorded hashes. Documentation integrity passed.

G05.1–G05.4 remain pending. 05.10 owns precise overlay damage/reuse, 05.11 common interaction contracts, 05.14 terminal provider binding, and 05.15 aggregate cache/lifetime pressure; Group 06 and G12 own installed client/final acceptance. No gate or epic was closed, and no tests ran during this recording step.

## 05.10 — Non-displacing overlays and precise repaint

Completed 2026-09-07. Canonical task: [TODO 05.10](TASKS.md#todo-05-10).

- Delivered retained source/inline surfaces and overlay glyph/maps, post-inline source anchoring, occurrence-local placement, deterministic priority and whole-glyph clipping/restoration. The production compositor repaints old/new damage within the requested root, preserves unrelated frames and rejects incoherent revisions. Geometry callbacks read one immutable source phase; hidden/offscreen work stays lazy, caches are bounded, and pending/admission failures recover without partial mappings or disabling the provider.
- Focused verification: 30 distinct cases passed with unaffected evidence reused. `cargo test --offline --locked -p plymux-modules --test overlay_projection -- --nocapture` passed 6 cases (0.02s). After the final cache-admission repair, `cargo test --offline --locked -p plymux-native --lib text_projection::overlay::tests::retained_layers_are_bounded_and_resource_release_drops_maps_and_glyphs -- --exact --nocapture` passed 1 case (173 filtered, 0.02s). `cargo check --offline --locked -p plymux-native` passed. [Exact environment, remaining commands, repaired failures and reuse qualifications](crates/plymux-native/OVERLAYS.md#focused-verification) record compositor, inline, bounded-cache and competing-view continuation checks. The 50,000-byte two-view case preserved source/overlay layout work and the other scene's identity while repainting 3 glyphs over 4 damaged columns; copy/comparison costs remain explicit.
- Build/result: `8fe5226b1788d3a6e850f7ecec796c900ee6251d` plus verified 05.10 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched 24 source/document files and 3 focused executables to recorded hashes, with the linked final-change reuse qualifications. Documentation integrity passed; no required focused failure or skip remains.

G05.1–G05.4 remain pending. 05.11 owns broader source/interaction/query integration, 05.14 real terminal provider binding, and 05.15 aggregate cache/lifecycle pressure; Group 06 and G12 own installed client/final acceptance. No gate or epic was closed, and no tests ran during this recording step.

## 05.11 — Expose source, annotation, and interaction contracts

Completed 2026-09-07. Canonical task: [TODO 05.11](TASKS.md#todo-05-11).

- Delivered borrowed source access, bounded owned pins, atomic contribution batches, source-only inspection/export and explicit decorated export with complete provenance. Coherent mapping distinguishes passive inspection, explicit activation and annotation-only positions without fabricating application clicks; fixed-grid providers support overlays and reject unsupported inline flow. The ordinary annotation consumer uses scoped invalidation, on-demand static/dynamic projected policy queries and revision-validated causal async publication. Retargeting an existing annotation now reconciles subscriptions and dirty acknowledgements across source/scope changes.
- Focused verification: after the retarget repair, `cargo test --offline --locked -p plymux-modules --test source_annotation_publication` and the same command with `--features dynamic-plugins` each passed 2 cases (0.01s); `cargo test --offline --locked -p plymux-modules --test source_annotation_events` passed 6 (0.00s). No failures or ignored cases remained. Valid earlier evidence covers 5 source-contract/10 annotation cases, 4 interaction/3 boundary cases, 2 async-ticket cases, 7 hybrid event cases and 8 inline/6 overlay cases. The hybrid SDK build, bootstrap metadata compilation and generated-catalog Python syntax check passed. [Exact commands, environment, repaired failures and reuse limits](crates/plymux-native/SOURCE-INTERACTION.md#focused-verification) distinguish the dynamic registry bridge from pending installed module-loading acceptance.
- Build/result: `0079a8e2dea60bc39308f614937febb6d6e6cc7f` plus verified 05.11 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched 236 source/document hashes and 12 focused artifact inventory hashes to the recorded snapshot; the inventory does not imply additional tests ran. Documentation integrity passed.

G05.1–G05.4 remain pending. 05.12 owns persistence inputs, 05.14 canonical terminal-provider integration, and 05.15 aggregate cache/pin pressure; Groups 06–08 own installed clients, annotation policies and Vim/fuzzback/easy-motion consumers. G12 owns final installed acceptance. No gate or epic was closed, and no tests ran during this recording step.

## 05.12 — Versioned native persistence inputs

Completed 2026-09-07. Canonical task: [TODO 05.12](TASKS.md#todo-05-12).

- Delivered bounded retained text/profile/annotation inputs and canonical terminal history with explicit producer-state contributions through ordinary native services. Identities, revisions, anchor dependencies and assets survive edits and producer teardown; projections require neither effect replay nor sidecar row addresses. Capture rejects stale or uncommitted source boundaries, retains allocation charges until final release, and explicitly distinguishes saved display from unsupported live parser continuation.
- Focused verification: `cargo test --offline --locked -p plymux-core --test persistence_inputs --test snapshots` passed 6 cases; `cargo test --offline --locked -p plymux-terminal --test persistence_inputs` passed 3; `cargo test --offline --locked -p plymux-modules --test persistence_inputs` and the same command with `--features dynamic-plugins` each passed 2 (0.04s). No failures or ignored cases remained. Terminal checking and both module bootstrap metadata compilations passed. [Exact environment, commands, repaired failures and reuse qualifications](crates/plymux-native/PERSISTENCE-INPUTS.md#focused-verification) include the real-PTY consumer, exactly-once reply, independent projections, admission and cleanup checks; metadata compilation does not claim installed dynamic loading.
- Build/result: `3942e4e242beef17fed6a1c8e324f8609b20573c` plus verified 05.12 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection reviewed the code/diff and matched 243 source/document hashes and 6 focused artifact inventory hashes to recorded evidence. Documentation integrity passed; no required focused failure or external blocker remains.

G05.1–G05.4 remain pending. 05.14 owns production provider binding, 05.15 aggregate pressure, Groups 09/10 durable encoding/publication/recovery and migration, and 12.01/12.02 final bridge retirement. No gate or epic was closed, and no tests ran during this recording step.

## 05.13 — Early application and Vim feasibility

Completed 2026-09-07. Canonical task: [TODO 05.13](TASKS.md#todo-05-13).

- Delivered a reusable 8,192-line canonical source fixture with retained anchors, independent projections and append/overwrite/owner-drop checks. Real Neovim windows share one buffer while preserving geometry/navigation and displaying shared edits; pinned Vim reference cases map selection back to the same retained source. The compiled libvim study records global-context and copied-storage limitations, with explicit adaptation/replacement paths rather than reduced required behavior.
- Focused verification passed: `cargo run --offline --locked -p plymux-core --example application-fixture -- build/0513/history.txt`; `/usr/bin/python3 tests/feasibility/neovim_views.py --nvim /home/linuxbrew/.linuxbrew/Cellar/neovim/0.12.2/bin/nvim --fixture build/0513/history.txt --source-metadata build/0513/history.json`; `python3 tests/feasibility/vim_reference.py --fixture build/0513/history.txt --libvim build/0513/libvim --output build/0513/vim-reference.json`. [Exact environment, tool pins, results and repaired harness failures](tests/feasibility/README.md#focused-verification) distinguish passing starter assertions from the candidate's negative findings. Documentation integrity passed; no required focused failure or skip remains.
- Build/result: `67a5b004ff54c55530d42bcf2965a4de76ee8b89` plus verified 05.13 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev artifacts in `build/0503/target`. Completion inspection reviewed the actual code and matched 36 source/probe, 52 documentation and 6 focused artifact hashes to recorded evidence.

G05.1–G05.4 remain pending. 05.14/05.15 own production provider/pressure integration; 07.01/07.02 own Q-06's complete application proof and 08.01/08.02 own Q-07's reference/core decision. G07/G08/G12 retain their integration and installed acceptance obligations. No gate or epic was closed, and no tests ran during this recording step.

## 05.14 — Canonical terminal provider

Completed 2026-09-07. Canonical task: [TODO 05.14](TASKS.md#todo-05-14).

- Delivered ordinary real-PTY content creation with one canonical resource shared by independent live/history/transcript views, source reads/pins, annotations, input and versioned persistence capture. Retained observations survive overwrite; no String archive mirror or per-view byte/effect replay remains. Clipped wide glyphs preserve styled blank fragments without false source/input coordinates.
- Focused verification: `cargo test --offline --locked -p plymux-modules --test terminal_provider -- --nocapture` passed the original PTY case in static and dynamic-enabled builds (one each, 0.04s). After reproducing the clipping defect, the same target filtered by `live_wide_glyph_clipping` passed in both modes (one each, 0.02s); `cargo test --offline --locked -p plymux-native --lib clipped_glyph_presentation_preserves_style_without_source_or_provider_hits` passed (one, 0.00s). [Exact commands, environment and additional focused core/creation/input/sizing/capture/projection/source checks](crates/plymux-modules/TERMINAL-PROVIDER.md#focused-verification) preserve valid earlier results; [repair evidence](crates/plymux-modules/TERMINAL-PROVIDER.md#wide-glyph-clipping-repair) supersedes affected inputs. The unrelated parent-cycle `safe_fields` failure also reproduces on the original source and is not counted as passing.
- Build/result: `917240b7348a7f9b23cca1c0b44058ce9e729e5e` plus verified 05.14 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched 37 Rust inputs and three focused executables; source fingerprint `7a50f2cf76fa26c509558af989707c4c8cd909bf72fdc0408e2c6df7031d4a2a`. Documentation integrity passed.

G05.1–G05.4 remain pending. 05.15 owns aggregate pressure/cache lifecycle, joint 05.16/05.18 restart/grace, 05.17 shell context, Group 06 installed clients and 06.25 effects, Groups 08–10 interaction/durability, and 12.01/12.02 final bridge retirement. No gate or epic was closed, and no tests ran during this recording step.

## 05.15 — Production retention and view-cache lifecycle

Completed 2026-09-07. Canonical task: [TODO 05.15](TASKS.md#todo-05-15).

- Delivered shared owner-labelled range pins, explicit Preserve retirement and automatic pressure recovery without losing promised data. Historical projections reuse local geometry through tail appends; bounded caches reclaim hidden, closed and replaced views. Large annotated archives use demanded source parts, and client output accounts for partial frames. Publication pressure invalidates stale ready frames/input maps; deadline and resize-quota recovery preserve accepted work.
- Focused verification: `cargo test --offline --locked -p plymux-modules --lib pressure_tests -- --nocapture` passed 2 cases (0.10s); `--test terminal_provider final_worker_pin` passed 1 (0.15s); `--test terminal_sizing committed_resize_survives_timer_quota` passed 1 (1.03s), using the same Cargo package/prefix. All 16 affected native projection and 11 composition cases have passing focused evidence, alongside core pin/dependency/tagged projection, real-PTY retention, ordinary text and slow-client checks. [Exact commands, environment, repaired failures and evidence reuse](crates/plymux-native/RETENTION.md#focused-verification) include the 20,000-glyph archive and earlier dynamic-enabled worker result. No required focused failure remains.
- Build/result: `f92e2afa5ca39bd1331caac4b42ace061e4ef3d9` plus verified 05.15 changes, Rust 1.98.1/GCC 12.2 on Linux x86-64 GNU, dev/test artifacts in `build/0503/target`. Completion inspection matched 35 Rust inputs and nine focused executables to `build/0515/identity.json`; source fingerprint `55c26366a8320c815703b019c49a86728a59e65f95788a41c3049710e82a6264`.

G05.1–G05.4 remain pending behind 05.16–05.18. 06.03/06.18 own client frame/semantic-pin integration, 08.35 protected Vim/dirty-document consumers, 09.19 durable spill/restart, and G12 final installed acceptance. No gate or epic was closed; no tests ran during this recording step.

## 05.16 — Process lifecycle and content teardown

Completed 2026-09-07. Canonical task: [TODO 05.16](TASKS.md#todo-05-16).

- Delivered ordinary native create/inspect/restart/replace/signal/delete operations over real PTYs. Exit publication follows final output capture and reaping; restart preserves resource/history with a new producer epoch, while replacement preserves the content object and creates a new resource. Generations and operation receipts prevent duplicate launches. Joint 05.18 integration removes actual homes immediately, retains bounded orphan grace, and supports identity-preserving reattachment or final cleanup. View closure leaves owned producers alive; provider unload waits for cleanup acknowledgement.
- Focused verification: `cargo test --locked --offline -p plymux-modules --test terminal_lifecycle -- --test-threads=1` passed the original 5 cases (0.33s); the same target filtered by `deletion_during_launch_and_exited_grace_do_not_leak_or_relaunch -- --exact --test-threads=1` passed the updated case (0.05s). `cargo test --locked --offline -p plymux-modules --test terminal_lifecycle cleanup_blocks -- --test-threads=1` reproduced all 3 unload failures before repair, then passed all 3 (0.10s). `cargo check --locked --offline -p plymux-modules` passed the final persistence admission guard. [Exact mechanism commands, results and evidence reuse](modules/TERMINAL-LIFECYCLE.md#focused-verification) record 7 escrow, 11 model lifecycle, 2 producer-restart, 6 workspace-removal, 1 content-binding and 3 native launch/cancellation cases; [repair evidence](modules/TERMINAL-LIFECYCLE.md#pending-cleanup-unload-repair) supersedes the affected inputs.
- Build/result: `3741098830bf2315b3a1747bb6b3950b2e31a22e` plus verified 05.16/05.18 changes, pinned Rust on Linux x86-64 GNU, dev/test artifacts in `target/debug`. Completion inspection matched all 242 source inputs and 7 focused executables to `build/0516/identity.json`; final source fingerprint `0a01dea0dbc6ba6dc94c54c6d24b5f1a60f24ed73a9b3350eba67e3597b7a16a`. Earlier unaffected results remain valid; no required focused failure remains.

G05.1–G05.4 remain pending, with 05.17 unfinished. G06.5/G06.6 own ordinary CLI/TUI integration, 06.45 structural undo, 09.28 history/grace serialization, 09.25 executable transfer and 09.29–09.31 separate crash continuity. Only 05.16 is marked complete here; no gate or epic was closed and no tests ran during this recording step.

## 05.18 — Bounded orphan producer grace

Completed 2026-09-07. Canonical task: [TODO 05.18](TASKS.md#todo-05-18).

- Delivered explicit, bounded runtime ownership after structural removal: actual homes disappear immediately, references become unresolved, and the same resource/process continues output and exit collection during grace. Configurable admission limits preserve existing absolute deadlines; inspection, identity-checked reattachment and deliberate destruction report retained or expired state without launching substitutes. Cleanup survives request cancellation, rejects stale tokens, reaps once and prevents provider unload until acknowledged. Closing the last view leaves owned producers alive.
- Reused focused checks: `cargo test --locked --offline -p plymux-core --test escrow` passed 7 cases; `cargo test --locked --offline -p plymux-modules --no-default-features --features workspace --test workspace_removal` passed 6. `cargo test --locked --offline -p plymux-modules --test terminal_lifecycle -- --test-threads=1` passed the original 5 real-PTY cases; the same target filtered by `deletion_during_launch_and_exited_grace_do_not_leak_or_relaunch -- --exact --test-threads=1` passed its updated case. `cargo test --locked --offline -p plymux-modules --test terminal_lifecycle cleanup_blocks -- --test-threads=1` reproduced 3 unload failures, then passed all 3 after repair. [Shared lifecycle/launch checks and exact results](modules/TERMINAL-LIFECYCLE.md#focused-verification) and [repair evidence](modules/TERMINAL-LIFECYCLE.md#pending-cleanup-unload-repair) remain valid; no required focused failure remains.
- Build/result: joint 05.16/05.18 implementation in `d0090cc9`, pinned Rust on Linux x86-64 GNU, dev/test artifacts in `target/debug`. Completion inspection matched all 242 source inputs and 7 focused executables to `build/0516/identity.json`; source fingerprint `0a01dea0dbc6ba6dc94c54c6d24b5f1a60f24ed73a9b3350eba67e3597b7a16a`.

G05.1–G05.4 remain pending, with 05.17 unfinished; G05.3 owns mechanism integration. 06.45/G06 own structural undo and ordinary clients, 09.28 history/grace serialization, and 09.25 executable transfer without resetting deadlines. Only 05.18 is marked complete in this recording step; no gate or epic was closed and no tests ran.

## 05.17 — Live shell command context

Completed 2026-09-08. Canonical task: [TODO 05.17](TASKS.md#todo-05-17).

- Delivered packaged opt-in Bash/Zsh startup adapters, an acknowledged private metadata channel, and bounded native command/cwd lookup against canonical source. Admitted multiline/repeated commands remain distinct from terminal text; nested shells, moves, orphan grace and restart retain correct context and producer identity. Missing cooperation stays explicit; input reports expire from runtime receipt and invalidate on job/lifecycle changes.
- Focused verification: `cargo test --locked --offline -p plymux-terminal --test shell_context` passed 12; `cargo test --offline --locked -p plymux-native --lib process_shell_metadata -- --test-threads=1` passed 4; `cargo test --locked --offline -p plymux-native --lib launch::tests::shell_adapters_are_explicit_and_never_reuse_old_channel_authority -- --exact` passed 1; `cargo test --locked --offline -p plymux-modules --test shell_context -- --test-threads=1` passed 7 (1.85s). `python3 scripts/check-shell-adapters.py` passed for Bash 5.2.15 and Zsh 5.9, including existing hooks and bounded channel failure/timeout. [Full focused evidence](modules/SHELL-CONTEXT.md#focused-verification) records build/syntax/asset-copy checks and repaired failures; no required focused failure or skip remains.
- Build/result: `d52fe332f9232ea2a7146b97b2d0ac96267cb909` plus verified 05.17 changes, Rust 1.98.1 on Linux x86-64 GNU, debug/test artifacts in `target/debug`. Completion inspection matched 406 inputs and three executables to `build/0517/identity.json`; input SHA-256 `cee6ec54091aa766229c90298596c90de5617c3acdd50d73edb5da4d1090fa00`.

G05.1–G05.4 remain pending. 06.47 owns launch/promotion, 06.55/06.56 routing/drafts, Group 08 review/path consumers, and 09.20/09.22 with G09.4 durable shell continuity. Only 05.17 is marked complete here; no gate or epic was closed and no tests ran during this recording step.

## G05.1 — Independent projections and one producer

Completed 2026-09-08. Canonical task: [TODO G05.1](TASKS.md#todo-g05-1).

- Verified one canonical PTY source across nested independent transcript layouts, eight alternating resizes, preserved source anchors/rendition and unchanged opposite scenes. The cursor-addressed application matches pinned tmux 3.7c with honest clipping/panning limits. All 11 sizing policies, both area ties and principal handoff/loss pass 32 probes with 23 ordered actual PTY changes.
- Exact passing commands: `cargo test --locked --offline -p plymux-modules --test terminal_projection_gate -- --nocapture` (1 case, 0.06s); `cargo test --locked --offline -p plymux-modules --test terminal_sizing_gate -- --nocapture` (1, 0.51s); `cargo test --offline --locked -p plymux-modules --test terminal_cursor_gate -- --nocapture` (1, 0.11s). All three passed with zero failed/ignored; [gate evidence](doc/G05-EVIDENCE.md#g05-1) records fixture repairs and qualified reuse of unchanged component results.
- Build/result: `a760a8e6ef79506632a58ec2891bfa4b5915568c` plus the three gate targets, Linux x86-64 GNU, Rust 1.98.1, default static catalog debug/test. Completion inspection matched 472 source inputs and four executables; source fingerprint `2521ab6810a99fa7ab5029d806e0af3f7fb7c4cf428f002b869882340a8b071c`. All 18 implementations and G03/G04 prerequisites were complete before the gate; no unresolved required failure or skip remains.

G05.2–G05.4 remain pending. Group 06 owns installed client/frame/sizing/effect integration, Group 08 review/input consumers, Group 09 durability and G12 final installed acceptance. No epic was closed and no tests ran during this recording step.

## G05.2 — Loss preservation and annotation composition

Completed 2026-09-08. Canonical task: [TODO G05.2](TASKS.md#todo-g05-2).

- Verified 48 hidden lines, 18 acknowledged parser fragments, original retained selection anchors after host teardown, alternate-screen restoration and exactly-once resize/query effects. Two native annotation contributors preserve canonical source and independent views through inline wrapping, local overlays, hidden/disjoint updates, reveal, resize and removal; read-only projection counters record actual reuse and copies.
- Exact passing commands: `cargo test --locked --offline -p plymux-modules --test terminal_loss_gate -- --nocapture` (1 case, 0.16s); `cargo test --locked --offline -p plymux-modules --test terminal_annotation_gate -- --nocapture` (1 case, 0.06s). Both passed with zero failed/ignored. [Gate evidence](doc/G05-EVIDENCE.md#g05-2) records counters, repaired inspection/fixture issues and qualified reuse of unchanged component/G05.1 results.
- Build/result: `4c533ec542e7a1b835f3e0038c9049314643604b` plus the two gate targets and `terminal.projection.inspect`, Linux x86-64 GNU, Rust 1.98.1, default static catalog debug/test. Completion inspection matched 474 source/build inputs and two executables; source fingerprint `26a587814d0b28816fce41fe6d64cc42cdad2ec78727a7d24f11e0af0c366e2e`. All 18 implementation items and G03/G04 prerequisites were complete before the gate; no required failure or skip remains.

G05.3/G05.4 remain pending. Ordinary clients remain Group 06, full review/`gv` Group 08, durable restoration/spill Groups 09/10, external-plugin parity G11.3 and final installed acceptance G12. No epic was closed and no tests ran during this recording step.

## G05.3 — Observed ingestion, view churn and orphan ownership

Completed 2026-09-08. Canonical task: [TODO G05.3](TASKS.md#todo-g05-3).

- Verified 12 acknowledged PTY bursts, 49 complete lines/1,301 canonical bytes, zero-view ingestion, independent view churn, two demanded annotation generations and final pin/projection-cache release. Two orphan-grace children preserve resource/process/PID identity and retained output through reattachment, expiry or exit, then finish cleanup with two confirmed reaped PIDs. Repaired the ordinary observer's canonical-source capture, read-only worker authority and cancelled-origin capacity release.
- Exact passing commands: `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib observer::tests -- --nocapture` (5 cases, 0.04s); `CARGO_INCREMENTAL=0 cargo test --locked --offline -p plymux-modules --test terminal_churn_gate -- --nocapture` (1, 0.19s); `cargo test --locked --offline -p plymux-modules --test terminal_grace_gate -- --nocapture` (1, 0.11s). All passed with zero failed/ignored. [Gate evidence](doc/G05-EVIDENCE.md#g05-3) records ownership/copy/latency measurements, repaired failures and qualified reuse of the unchanged terminal/workspace-only grace path.
- Build/result: `399d35c11b97fb5d207b4e9f97c9d183877d2d1b` plus the observer repair and gate targets, Rust 1.98.1, Linux x86-64 GNU, default static catalog debug/test. Completion inspection matched all 476 final source/build inputs and both observer/churn executables; fingerprint `d55c9ab4f6e91d59d0e335219299f06f84338b044d18049d8a8713eaec62ada1`. Grace's original executable and 163 unchanged inputs remain valid; its unused observer input is the sole difference. All 18 implementations and G03/G04 prerequisites were ready; no required gate failure or skip remains.

G05.4 remains pending. Group 06 owns ordinary clients and stopped-reader output/shutdown integration; diagnostic stdout still needs a draining reader. Structural undo remains 06.45, full review Group 08, durability Groups 09/10, external parity G11.3 and final installed acceptance G12. No epic was closed and no tests ran during this recording step.

## G05.4 — Combined native terminal delivery

Completed 2026-09-08. Canonical task: [TODO G05.4](TASKS.md#todo-g05-4).

- Verified the combined native provider: real owned PTYs share canonical retained source across independent views, inline/overlay annotations, public sizing/input, Bash/Zsh command/cwd context, restart/replacement, bounded orphan grace, retention cleanup and versioned capture. All 18 implementations, G03/G04 prerequisites and G05.1–G05.3 passed; [combined evidence](doc/G05-EVIDENCE.md#g05-4) records reusable results, usable native entrypoints, measurements and concrete later owners.
- Refreshed only the two cases affected by shell integration: `CARGO_INCREMENTAL=0 cargo test --locked --offline -p plymux-modules --test terminal_lifecycle drained_exit_restart_and_replacement_keep_explicit_source_and_process_identities -- --exact --nocapture` (1 passed, 0 failed/ignored, 7 filtered, 0.12s); `CARGO_INCREMENTAL=0 cargo test --locked --offline -p plymux-modules --test terminal_provider production_content_binds_pty_views_source_annotations_input_and_capture -- --exact --nocapture` (1 passed, 0 failed/ignored, 2 filtered, 0.04s). Valid preceding gate evidence was reused; no required failure or skip remains.
- Build/result: `c76a7b89a3f4592a8edfabc2ca9cd9f7e0a04630`, Rust 1.98.1, Linux x86-64 GNU, default static catalog debug/test. Completion inspection matched 476 source/build inputs and both current executables to `build/g05-4/identity.json`; source fingerprint `d55c9ab4f6e91d59d0e335219299f06f84338b044d18049d8a8713eaec62ada1`. Production code is unchanged; the capability crosswalk and epic handoffs retain their qualified native scope.

No Group 05 gate remains pending. E-06/E-08/E-23 remain in progress: Group 06 owns ordinary installed clients/effects and stopped-reader output/shutdown, Group 07 application/policy consumers, Group 08 full review/editing, Groups 09/10 durability/restore, G11.3 external parity and G12 final installed acceptance. Diagnostic stdout still requires a draining reader. Only G05.4 was marked complete here; no tests ran during this recording step.

## 06.01 — Public connection and extension contracts

Completed 2026-09-08. Canonical task: [TODO 06.01](TASKS.md#todo-06-01).

- Specified [wire contract 1.0](doc/WIRE-PROTOCOL.md): bounded framed JSON over a local Unix stream; lossless typed identities/bytes; negotiation, authorization, command/schema discovery, effect-aware replies and extension compatibility. Nonvisual command/metadata watches require no attach/view/PTY. Semantic rendition and complete cursor intent remain independent of each client's physical fallback and the producer contract.
- Verified against the actual native registry, identity, launch, outcome and I/O code. [Focused evidence](doc/VALIDATION.md#validation-06-01): `python3 scripts/capability-ledger.py` passed 740 rows/13 inventories; `python3 build/06-01/check-links.py` passed 2,047 links/1,603 fragments across 12 changed Markdown files; inline Python parsed three JSON examples; `git diff --check -- doc` passed; `(cd doc && sha256sum --check SHA256SUMS)` passed 62 entries. Existing unrelated `codette.toml:9` whitespace was preserved. No application build or suite was required or run for this specification.
- Source/result: `427edc16e17f1b0afceb7b036af65ad371e3ecd2` plus existing D-35/D-36/D-37 planning and this contract; contract SHA-256 `5a345fc33e25a51821d981125bcbf8c42b243615422c73913cada8bd97d858bc`. Completion inspection confirmed the current artifact matches that evidence. All 41 ledger additions are specification-only; existing runtime evidence is unchanged.

Commit preparation preserves the protocol semantics and canonical task/backlinks while retargeting three unrelated planning crosslinks. Current contract SHA-256: `81895a85a178f244c0abcdbf05448617a78c67999cc7d053659b3c3b66dda6c7`; original counts/digest above describe the broader implementation working tree. The scoped index passed 697 ledger rows/nine inventories and 5,386 links/3,780 fragments; its manifest covers 59 documents. The carried pending 11.17 owner still needs separate 06.60 default-appearance work. No runtime checks were repeated.

All G06 gates remain pending. 06.17/06.18/06.49 own the listener/codec/initial clients, 06.02–06.04 semantic/frame/input, 06.58/06.59 metadata/nonvisual delivery, 06.62 full rendition/cursor integration, and G12 final installed/native/SSH acceptance. Only 06.01 was marked complete; no tests ran in this recording step.

## 06.08 — Selector grammar and endpoint policy

Completed 2026-09-08. Canonical task: [TODO 06.08](TASKS.md#todo-06-08).

- Finalized the [selector/endpoint contract](doc/SELECTORS-AND-ENDPOINTS.md): exact CLI names, full escaped ownership paths and typed IDs, deterministic aliases/default socket and server pins, separate profile/resume intent, explicit creation/start/restore/template operations and effect-aware errors. Native API review confirmed compatibility; pending receipts retain their connection until completion.
- [Focused evidence](doc/VALIDATION.md#validation-06-08): `python3 scripts/capability-ledger.py` passed 740 rows/13 inventories; `python3 build/06-08/check-links.py` passed 2,018 links/1,580 fragments across 11 changed Markdown files; `git diff --check -- doc` passed; `(cd doc && sha256sum --check SHA256SUMS)` passed 63 hashes. Snapshot comparison preserved earlier capability/epic evidence and canonical tracker blocks. No application build/test was required for this decision task.
- Source/result: `61ce346b35d8e226b52a2b9198d0ca9051bca807` plus the existing planning tree and this contract; SHA-256 `71f0f0c9534a4e1fb9e936c62481e1ee9898e8273285660700913b93d5d51d93`. Completion inspection matched the recorded contract, reviewed native inputs and all 14 final document hashes. No runtime implementation or installed result is claimed.

Commit scope preserves the verified contract unchanged. The counts above describe
the implementation working tree with unrelated planning present; the scoped commit
contains 697 capability rows/nine inventories and 60 manifested documents. It
retains only eight selector-contract fields and two epic evidence links, without
promoting runtime/installed results or other tasks.

All G06 gates remain pending. 06.16–06.19 own configuration/endpoints/codec/CLI, 06.09–06.11 ordinary entry, 06.07/06.39 resume credentials/retention, 06.49 the first installed path, and Groups 09–12 their durable/template/final consumers. Only 06.08 was marked complete; no tests ran during this recording step.

## 06.16 — Typed startup configuration

Completed 2026-09-08. Canonical task: [TODO 06.16](TASKS.md#todo-06-16).

- Delivered bounded declarative loading with installed/XDG/HOME/explicit-file discovery, includes and invocation precedence, typed independent scopes, source-located errors, and validation before initialization. Installed defaults/custom-example assets operate real terminal launch/history and view Prefix/wrap settings. Ordinary `configuration.inspect/options` report current owner state, declaration or `state:OWNER` provenance, and bounded errors for unavailable/unrepresentable values.
- [Exact focused evidence and repaired failures](doc/VALIDATION.md#validation-06-16): 29 distinct Rust cases passed across valid recorded runs (9 parser/loader, 9 host, 9 terminal, 2 view). Commands included `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib host::config_host::tests`, `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib terminal_configuration_`, and `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test configuration`; the linked record lists parser and exact affected-case reruns. `python3 scripts/configuration-check.py --prefix '/tmp/plymux-0616 prefix'` passed all 20 installed cases, including real configured Bash/locale/TERM output through a PTY and rejection before process effects.
- Build/result: base `69c672ccea77830398e8e6f032a79f4919916719` plus 06.16 changes, Rust 1.98.1/Linux x86-64 GNU hybrid contract `9afd602a1d3abf3f05555d317e148475ce5c04a9b98cad4f2bf98244fc63e4a7`. Native product/package build and install passed; installed manifest SHA-256 `670895a840ce445ae6e179dcf3ab66bb4030f0f776434ac3bc1593aea4797844`. Completion inspection matched 324 native inputs, 343 package inputs and all 60 installed files; `build/06-16/identity.json` identifies artifacts and logs. Static documentation/ledger/hash checks passed as recorded.

All G06 gates remain pending. 06.17 owns endpoints, 06.20 live changes/reload, 06.31/06.36 full source-derived bindings/session actions, 06.46 compiled configuration, and 06.49 ordinary listening server/client integration; arriving feature owners register their actual settings. Only 06.16 was marked complete. No additional tests ran during this recording step.

Commit preparation retained the verified code/package inputs and scoped documentation to 06.16. The staged static review passed 697 ledger rows/nine inventories, 29 configuration evidence additions, 2,978 links/2,278 fragments and 60 document hashes. Unrelated planning changes remain in the working tree; no runtime checks were repeated.

## 06.17 — Local endpoints, ownership and connection discovery

Completed 2026-09-08. Canonical task: [TODO 06.17](TASKS.md#todo-06-17).

- Delivered installed foreground startup and public status over the shared Unix endpoint/wire service: explicit/default/alias selection, namespace pins, kernel peer checks, bounded connections, startup exclusion, conservative stale recovery and identity-checked cleanup. Status creates no content or server. Initial ownership-record publication now atomically preserves a competing live socket with a colliding name.
- [Exact focused evidence and repaired failures](doc/VALIDATION.md#validation-06-17): `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib endpoint::tests` passed all 9 affected cases; the new collision regression failed before repair. `python3 scripts/endpoint-check.py --prefix '/tmp/plymux-0617 prefix' --case ownership --output build/06-17/installed-collision.json` passed 4 installed ownership groups (24 CLI commands, 7.351s, no skips). Prior `cargo test --offline --locked -p plymux-native --lib endpoint` and affected-case reruns supplied 27 distinct passing Rust cases; the prior installed runner without `--case` passed 16 scenarios, including identical workspace names in independent servers, interrupted starts, disconnects and abrupt/orderly loss. Unaffected evidence is reused; the linked record distinguishes both builds and notes the supplementary private-installation UID probe skip, while the actual kernel peer-UID rejection passed.
- Build/result: base `eb1bb9e6a86788c3fe38a4501569a11086eb040f` plus 06.17 changes, Rust 1.98.1/Linux x86-64 GNU hybrid contract `08673496763452d7c95128dd0705c29b938f91d675ace66bd08685201b390e0d`. Native product/package build and installation passed; manifest SHA-256 `d9aa29f21f7bcf075be64beee913d1accd32302724abff75128f2054ac332792`. Completion inspection matched 333 native inputs, 352 package inputs and all 62 installed files; `build/06-17/identity.json` records current and reused evidence.

All G06 gates remain pending, including G06.5/G06.6. General codec/commands and full startup/stop/workspace-client integration remain with 06.18/06.19/06.23/06.24/06.49; 12.15 owns SSH and G12 final installed acceptance. Only 06.17 was marked complete; its canonical body and backlinks, other tasks and earlier evidence remain intact. No tests ran during this recording step.

Commit preparation preserved the verified code/package inputs and scoped documentation to 06.17. Static review passed 697 capability rows/nine inventories, four endpoint evidence additions, two epic evidence links, 3,012 links/2,294 fragments and 60 document hashes. Unrelated planning remains in the working tree; no runtime checks were repeated.

## 06.49 — First installed server and ordinary-client path

Completed 2026-09-08. Canonical task: [TODO 06.49](TASKS.md#todo-06-49).

- Delivered installed CLI, terminal and persistent nonvisual clients through the shared endpoint/registry/host: explicit owned outer/child workspaces and real shells, independent nested geometry/navigation/reflow, ordered input, live subtree movement, detach/reconnect with continued capture, actionable failed-launch recovery and orderly cleanup. The resize repair renews a hidden/restored occurrence’s provider lease without replaying accepted input. Installed help documents the usable commands and limits.
- [Exact focused checks, repaired failures and retained evidence](doc/VALIDATION.md#validation-06-49): `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test client_services terminal_resize::ordinary_input_reacquires_hidden_leaf_without_replaying_root_serials -- --exact` passed one real-PTY regression (seven filtered). Prior valid service/client/wire/composition filters and exact paste, stale-edit and launch-feedback regressions are reused as recorded. `python3 scripts/installed-path-check.py --prefix '/tmp/plymux-0649 prefix' --output build/06-49/installed-path.json` passed all three cases, 112 commands, zero skips, in 1.621s, including resize/input deduplication, physical TTY restoration, producer/home identities, failed-exec restart and process/endpoint cleanup.
- Build/result: base `8bd041c66d6c4fc650a56b7df10412910a3ad523` plus 06.49 changes, Rust 1.98.1/Linux x86-64 GNU hybrid contract `e13146385b2f25d00c00ce4f9d162ea30442da7b52daa4b4b1dd907325b53c07`. `CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output build/06-49/package --plugin-mode hybrid` and `python3 scripts/plymux-package.py install --image build/06-49/package/image --prefix '/tmp/plymux-0649 prefix'` passed. Completion inspection matched all 340 native inputs, 36 task files and 63 installed files against `build/06-49/identity.json`; report SHA-256 `a4d136c976c87a87e3a89bee5e3982d8c6261cb9506db49f64517209cd317f92`.

All G06 gates, full M-2 and G12 acceptance remain pending. Group 07/09 consumers can use these interfaces subject to their named prerequisites; 06.18/06.19/06.21/06.23–06.24/06.30–06.33 and 06.46–06.71 retain their full remaining scope, and 09.29 owns surviving-process recovery. Only 06.49 was marked complete; its canonical body/backlinks and earlier evidence remain intact. No tests ran during this recording step.

Commit preparation scopes the evidence to 06.49 and preserves unrelated planning in the working tree. The staged static review passes 697 existing capability rows/nine inventories, 42 additive component records, five synchronized epic evidence additions, 2,976 links/2,301 fragments and 60 document hashes. The earlier 740-row/63-document review describes the full working tree, including uncommitted planning. All implementation inputs and installed artifacts retain their verified hashes; only the generated product-catalog input remains outside Git. No runtime tests were repeated for the commit.

## 06.50 — Flat content discovery and maintained single-pane interface

Completed 2026-09-08. Canonical task: [TODO 06.50](TASKS.md#todo-06-50).

- Delivered installed `content list`, `single-pane` and Ctrl-b f through shared ordinary discovery, server-managed selectors, rendering and addressed input. Bounded revisioned inventory/subscriptions expose actual homes, stable resource identities, capabilities and lifecycle while excluding private buffers/state. Switching preserves producers, homes and ongoing output; stale selections and old input bindings have no effects, and cancel/disconnect clean up presentation resources.
- [Exact focused checks and repaired failures](doc/VALIDATION.md#validation-06-50): `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test content_discovery` passed four cases; its affected `selector_preserves_identity_and_rejects_rename_delete_and_old_binding -- --exact` rerun passed after the installed stale-publication repair. Two exact core lifecycle/retarget tests, the native `ordinary_discovery_tests` filter and both affected crate checks passed as recorded. `python3 scripts/content-discovery-check.py --prefix '/tmp/plymux-0650 prefix' --output build/06-50/content-discovery.json` passed six installed cases, 114 commands, zero skips, in 1.428s, including real physical TTY switching, exact input effects, stale replacement, lifecycle updates, disconnect cleanup and shutdown reaping.
- Build/result: base `2b65fc458f893301cd65a3c27130544bfde38f16` plus 06.50 changes, Rust 1.98.1/Linux x86-64 GNU hybrid contract `5bfc96ef26b948ba1309bdb9d8f5e74513472a3f493b030e8c910baf395a9c97`. Package build/install passed; completion inspection matched 26 task files, 343 native inputs and all 60 installed artifacts against `build/06-50/identity.json`. Report SHA-256: `62d714fe1c11f9f08d8253330b2554be753532afa0eae24be62cb9dffe6fb2d1`.

All G06 gates remain pending, including G06.5/G06.7, with G12.5 owning final installed acceptance. 06.02/06.05/06.06/06.30 retain broader protocol/client/selector integration, 06.53 local rendering, and 06.33/08.31–08.41 richer input/editing. Only 06.50 was marked complete; no epic was closed and no tests ran during this recording step.

Commit preparation preserves the verified code and installed artifacts while isolating 06.50 documentation/tracker evidence from unrelated planning. The scoped static review passes 697 capability rows/nine inventories, one component record, two epic evidence additions, 2,915 links/2,266 fragments and 60 document hashes; no runtime checks were repeated.

## 06.51 — Concrete tmux-style pane layout contract

Completed 2026-09-08. Canonical task: [TODO 06.51](TASKS.md#todo-06-51).

- Delivered installed `panes` and ordinary `pane.*` commands/bindings for implicit-workspace sessions, windows and tiled panes. Shared core realization implements pinned split topology, integer rounding/minimums, borders, resize, swap, zoom/restore and displayed-frame mouse targeting. Independent views preserve actual homes and producer identities; explicit split-new launches one configured shell, including the repaired first-shell bindings in empty windows. Small-terminal recovery, stale/cancelled input and detach/shutdown cleanup are verified.
- [Exact focused checks, reference identity and repaired failures](doc/VALIDATION.md#validation-06-51): `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-core --test pane_layout` passed seven cases; the recorded native command/service and client/compositor filters plus affected exact regressions passed 19 more. `python3 scripts/pane-layout-check.py --prefix '/tmp/plymux-0651 prefix' --reference-report build/06-51/reference.json --output build/06-51/pane-layout.json` passed six installed cases, 89 command records, zero skips, in 3.221s on contract `48a890159afa878b584b6a224cbc015f89e90219b620af234e1fb487fe30c633`. That valid evidence is reused for unchanged core/provider/service/compositor code. After the empty-window binding repair, `python3 scripts/pane-layout-check.py --prefix '/tmp/plymux-0651 prefix' --case empty-window --output build/06-51/empty-window.json` passed one case, 33 commands, zero skips, in 2.219s: physical `%`/`"` create exactly one shell each, input effects are exactly `AB`, and the independent producer/view remain unchanged.
- Build/result: base `884d2195` plus 06.51 changes, Rust 1.98.1/Linux x86-64 GNU hybrid contract `c68fdaff89cd9e0fed65d7cdfaa04998c591f2f1922f7f4d75cc6ef6c4af01e6`. `CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output build/06-51/package --plugin-mode hybrid` and `python3 scripts/plymux-package.py install --image build/06-51/package/image --prefix '/tmp/plymux-0651 prefix'` passed. Completion inspection matched 37 task files, 349 native inputs and 60 installed files against `build/06-51/identity.json`; repaired-case report SHA-256 `6147d250637423bbe661b4aa67f836d04472092109517304587e4b25c1c6a1b7`.

All G06 gates remain pending, including G06.5/G06.7; G12.5 owns final installed acceptance. Floating layouts and local/shared rendering retain 06.52–06.54 ownership; full binding/status customization, structural undo and client-context shell inheritance retain 06.31/06.43/06.45/06.47 ownership. Only 06.51 is marked complete; no gate or epic was closed and no tests ran during this recording step.

Commit preparation preserves the verified implementation and installed artifacts while isolating 06.51 documentation/tracker evidence from unrelated planning. The scoped static review passes 697 capability rows/nine inventories, one component record, three epic evidence additions, 2,935 links/2,279 fragments and 60 document hashes. No runtime checks were repeated.

## 06.52 — Independent floating panes and mouse interaction

Completed 2026-09-08. Canonical task: [TODO 06.52](TASKS.md#todo-06-52).

- Delivered installed `floating` and ordinary pane/profile controls over shared workspace layout and composition: independent move/resize/stack/focus-to-front, opaque overlap and wide-glyph repaint, displayed-frame targeting, cancelled stale drags, exact nested focus, and profile save/apply with fresh occurrence IDs. Producer homes/resources and the independent tiled view remain unchanged.
- [Exact focused commands, results and repaired failures](doc/VALIDATION.md#validation-06-52): `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-core --test floating_layout --test pane_layout` passed 12 cases; the same command for `-p plymux-modules --test pane_commands --test pane_services` passed nine. Native `--lib composition`, its affected `floating_overlap_is_opaque` repair and `ordinary_client::` filters passed 33 more using the recorded system-linker environment: **54 focused cases total**. `python3 scripts/floating-pane-check.py --prefix '/tmp/plymux-0652 prefix' --output build/06-52/floating.json --timeout 45` completed two semantic/profile cases before a physical checker key-encoding failure (113 commands, 8.272s); only those completed cases are reused. After correcting the checker, `--case physical --output build/06-52/floating-physical.json` passed physical controls plus cleanup (41 commands, zero skips, 4.780s). Real input effects are exactly `BA`/`ABAA` at the expected PIDs; terminal restoration, presentation release and explicit shutdown reaping pass.
- Build/result: base `1478d495` plus 06.52, Rust 1.98.1/Linux x86-64 GNU hybrid contract `e2399e034622aa4d45252a1b84b519b1d130f34b7f2fae3f644c74d1e7a63ada`. Package build/install passed; all 60 installed files match. Of 352 native inputs, 351 match and the sole later delta is a `cfg(test)` compositor fixture, with unchanged production behavior. `build/06-52/identity.json` records hashes and the combined passing verdict while preserving failed attempts.

All G06 gates remain pending, including G06.7; 09.23 owns durable profile publication/recovery, G09.5 persisted-profile integration and G12.5 final installed acceptance. Local rendering/sharing remain with 06.53/06.54. Only 06.52 was marked complete; no gate or epic closed and no tests ran during this recording step.

Commit preparation preserves the verified implementation and installed artifacts
while isolating 06.52 from unrelated planning. Scoped static review passes 697
capability rows/nine inventories, one component record, two synchronized epic
evidence additions, 2,937 links/2,285 fragments and 60 document hashes. The prior
740-row/63-document counts describe the full working tree. No runtime tests were
repeated for this commit.

## 06.53 — Reusable rendering and coherent presentation streams

Completed 2026-09-08. Canonical task: [TODO 06.53](TASKS.md#todo-06-53).

- Delivered negotiated canonical-source, semantic, projected-surface and composed-frame streams with independent baselines, bounded replacement/cancellation and server-owned frame/input authority. The maintained terminal client switches `render local` / `render server` through one shared pure compositor; the installed SDK supports an independent external consumer. Source/annotation provenance, producer identities and unrelated streams survive changes.
- [Exact focused commands, environments and repaired failures](doc/VALIDATION.md#validation-06-53): `cargo test --offline --locked -p plymux-native --lib` with `composition`, `endpoint_wire::`, `frame_binding_tests` and `ordinary_client::` filters; `cargo test --offline --locked -p plymux-modules --test presentation_subscriptions -- --nocapture`; the same module command with `--test pane_services`. These passed 71 distinct cases; the affected fully qualified negotiation regression also passed and is not double-counted. `python3 scripts/client-rendering-check.py --prefix '/tmp/plymux-0653 prefix' --output build/06-53/rendering-final.json --case all` passed four installed cases, 122 commands, zero skips, in 4.094s: equivalent local/server output, interrupted transitions, 60 ordered live PTY markers, exact `BA`/`LS` effects and cleanup. `python3 scripts/render-sdk-check.py --prefix '/tmp/plymux-0653 prefix' --output build/06-53/render-sdk.json` passed the external offline build/run in 6.968s after repairing missing packaged compatibility headers.
- Build/result: base `46d9e16c3485a745acb5d4fa87cdfdb53eed38d0` plus 06.53, Rust 1.98.1/Linux x86-64 GNU hybrid contract `f2a1d367a7ff72b504745fb0898bb87d5601c46618c24a83c932ef3caeee1a06`. Package build/install passed; all 414 build inputs, 184 installed files and 42 task files matched `build/06-53/identity.json` at completion inspection. Failed earlier attempts remain recorded separately from passing evidence.

All G06 gates remain pending, including G06.2/G06.3/G06.7; G11.3 and G12.5 retain combined SDK/final installed acceptance. 06.54 owns further sharing, Group 08 actual effective-document consumers, 11.07 final SDK packaging and 12.12–12.15 platform clients/SSH. Only 06.53 is marked complete; its full canonical block and earlier evidence remain intact. No tests ran during this recording step.

Commit preparation preserves the verified implementation and installed artifacts
while isolating 06.53 from unrelated planning. Scoped static review passes 697
capability rows/nine inventories, nine component records, two synchronized epic
evidence additions, 3,015 local links/2,338 fragments and 60 document hashes.
The earlier 740-row/63-document review describes the full working tree. Only
06.53's canonical checkbox changes; no runtime checks were repeated.

## 06.54 — Compatible render reuse and bounded delivery

Completed 2026-09-08. Canonical task: [TODO 06.54](TASKS.md#todo-06-54).

- Delivered explicit provider dependency tokens, compatible immutable leaf/composite/encoded-run reuse, separate occurrence hit maps and input receipts, aggregate retention admission and copy/work counters. Unchanged polls avoid replacement work while refreshing TTY input readiness. Committing source/semantic mode now retires only that stream's superseded display receipt; cancellation and independent receipts remain valid.
- [Exact focused commands, environments and preceding results](doc/VALIDATION.md#validation-06-54) record 55 passing component cases. The [receipt repair](doc/VALIDATION.md#validation-06-54-receipt-repair) adds `cargo test --offline --locked -p plymux-modules --test presentation_subscriptions noncoordinate_mode_commit_retires_only_its_stream_receipt -- --exact --nocapture`: one passed, zero failed/ignored, ten filtered, 0.12s. `python3 scripts/render-sharing-check.py --prefix '/tmp/plymux-0654 prefix' --output build/06-54/receipt-installed.json --case mode-release` passed two installed cases, 101 command records, zero skips, 0.718s; both transitions release 618,576 bytes and surviving receipts produce exactly `ABCD`. Valid earlier sharing (six cases/74 commands) and physical rendering (two cases/34 commands) evidence is reused for unchanged paths on its recorded prior build.
- Build/result: source base `f928f7b16a4bfa3312d4138c92befcff0a6da45e` plus 06.54, Rust 1.98.1/Linux x86-64 GNU hybrid contract `8a71e3405e810be2c9fc617aa7f24836b6ca077fbe15dd693b4f3062a4578e6a`. Package build/install passed; `build/06-54/identity.json` records 416 build inputs and 184 installed files. Completion inspection matched the 40 task files, repair test inputs/binary/log, and installed runtime/checker hashes. Failed attempts remain separately recorded.

All G06 gates remain pending, including G06.2/G06.3/G06.7, with G12 final acceptance. 06.03/06.18 own broader transport scheduling, 08.33–08.36 effective-document consumers, and 11.07/12.12–12.15 final SDK/platform delivery. Only 06.54 is marked complete; its full canonical block and earlier evidence remain intact. No tests ran during this recording step.

## 06.02 — Semantic snapshots and ordered subscriptions

Completed 2026-09-08. Canonical task: [TODO 06.02](TASKS.md#todo-06-02).

- Delivered typed native snapshots and ordinary `semantic/1` subtree/resource/view subscriptions over the public commit boundary: actual ownership/order, canonical source, annotations, profiles and provider/command descriptors. Immutable updates preserve intermediate revisions; connection privacy, bounded queues, explicit gap/resnapshot and cleanup preserve independent readers and producer identities.
- [Exact focused commands, environments and results](doc/VALIDATION.md#validation-06-02): `cargo test --offline --locked -p plymux-modules --test semantic_subscriptions -- --nocapture` (7 passed); the same command with `--test semantic_publication_privacy` (1 passed); `cargo test --offline --locked -p plymux-native --lib semantic::tests::semantic_stream_ids_share_the_model_allocator_without_visual_side_effects -- --exact --nocapture` (1 passed); native `--lib endpoint_wire::tests::semantic_ -- --nocapture` (3 passed) and `--lib endpoint_wire::registry::ordinary_discovery_tests::ordinary_discovery_pages_expose_complete_metadata_and_selected_schemas -- --exact --nocapture` (1 passed). Total: 13 distinct focused cases, zero failures/ignored; the affected demux rerun also passed.
- Installed evidence: `python3 scripts/semantic-subscriptions-check.py --prefix '/tmp/plymux-0602 prefix' --output build/06-02/installed-semantic.json` completed two scope/privacy/order cases before an incorrect retention-size fixture assertion. Those valid cases are reused; only pressure/cleanup was rerun with `--case pressure --output build/06-02/installed-semantic-pressure.json` (2 passed, 159 operations, 5.175s, no skips). The combined four-case verdict in `build/06-02/installed-semantic-result.json` preserves failed attempts and proves 32 fast-reader commits, two complete slow-reader updates followed by gap revision 50, resnapshot revision 71, resumed delivery and cleanup. The producer correctly exposed its retained 20534-byte range; the requested 64 KiB was an upper limit.
- Build/result: base `d328e481bf38e787598e9407dadf86119ae92447` plus 06.02, Rust 1.98.1/Linux x86-64 GNU hybrid contract `25be3a92d6e8f9f9e08c2d13ef75d4337f8138e94748b41e41e1aebe5a81dfed`. Package build/install passed; completion inspection matched all 420 build inputs and 184 installed files.

All G06 gates and G12 final acceptance remain pending. 06.03/06.18 own frame/scheduling integration, 06.34 concurrent-session integration, 06.59/06.71 retained command/watch consumers, 06.62 rendition/cursors and 11.07 final SDK delivery. Only 06.02 is marked complete; its canonical body and earlier evidence remain intact. No tests ran during this recording step.

## 06.62 — Terminal text styles and owned cursor presentation

Completed 2026-09-08. Canonical task: [TODO 06.62](TASKS.md#todo-06-62).

- Delivered complete shared rendition and revisioned cursor intent through canonical source/history, annotations, semantic subscriptions, frames and local/server rendering. Public UI roles share the style vocabulary; per-client capability diagnostics/fallbacks preserve producer intent. Focused ownership, occlusion, ordered output and restoration keep background cursors, partial writes, suspend/resume and picker retargeting coherent without replaying input.
- [Exact focused commands, build identities and results](doc/06-62-EVIDENCE.md) record 22 passing Rust cases and 15 unique installed descriptions. Attribute/reset, underline/color, history/reflow, rich/limited clients, semantic/UI delivery, cursor ownership and lifecycle checks retain their recorded scope. Valid results from the partially failed semantic invocation are explicitly separated from its failed history fixture; repaired checks passed, and failed attempts remain recorded.
- Latest repair: `python3 scripts/text-styles-check.py --prefix '/tmp/plymux-0662 prefix' --case picker --timeout 35 --output build/06-62/installed-picker.json` passed in 1.365s. The old package reproduced `input cursor owner changed`; the repair preserves attachment, restores the selected producer cursor, reopens/cancels picker and prompt, delivers three buffered input lines exactly once, and restores terminal/resource/process state. `build/06-62/installed-summary.json` and `picker-repair-result.json` retain report, source and log hashes.
- Build/result: base `f426db209fd4ade5cb924c72e2dd2bb70dc7ef69` plus 06.62 changes, Rust 1.98.1/Linux x86-64 GNU hybrid package `2e8977dd24097e1c73866892ec98207ddf7f3df202af0f752365bed6133e92f5`. Package build/install passed; completion inspection matched all 429 build inputs and 186 installed files. Earlier unaffected results retain their own recorded builds.

All G06 gates remain pending; G06.2/G06.5/G06.6 reuse applicable evidence. G07 owns full theme intersections, 08.32/08.37–08.41 editing engines, 09.14/09.23 and 10.14/10.15 durable contributions, 11.07/11.08 SDK examples, and 12.12–12.15 native drawing/remote integration; G12 owns final acceptance. The independent 06.72 defect stays open. Only 06.62 is marked complete here, with its full canonical body/backlinks and earlier evidence preserved. No tests ran during this recording step.

<a id="todo-06-72"></a>
## 06.72 — Fix zoom frame-budget failure and recoverable presentation rejection

### Completion recorded 2026-09-08

Canonical task: [06.72](TASKS.md#todo-06-72). Recorded at HEAD `728d56ea13e329a5844222e22c4ee879d07fc620`.

<!-- task-completion: 06.72 761301053082ae2bd522a120513a0919441051ad504da798a92bbbbd73acfad2 -->
Delivered the immediate 210×61 split/zoom repair in both local and server presentation. Scene accounting now uses actual owned capacity, trims construction slack and counts shared backing once; snapshot admission accepts the complete local rendition/provenance packet. Genuine budget rejection keeps the TTY connected with an unavailable screen, cancels transient input ownership, discards stale input, and supports resize recovery and decoded Ctrl-b detach without replaying accepted effects.

[Exact commands, environments, failed/repaired attempts and build identities](doc/06-72-EVIDENCE.md) record eight passing focused Rust cases:

- `cargo test --offline --locked -p plymux-native --lib frame_budget_tests -- --nocapture`: 2 passed.
- `cargo test --offline --locked -p plymux-native --lib ordinary_client::tty::recovery::tests -- --nocapture`: 3 passed, including the final decoder-driven detach regression.
- `cargo test --offline --locked -p plymux-native --lib renderer_snapshot_tests -- --nocapture`: 1 passed.
- `cargo test -p plymux-modules --test client_services terminal_resize::unavailable_presentation_cancels_paste_without_replaying_or_affecting_other_roots -- --exact --nocapture`: 1 passed.
- `CARGO_INCREMENTAL=0 cargo test -p plymux-modules --test terminal_input replacement_producer_rejects_old_leases_on_the_same_request_and_view -- --exact --nocapture`: 1 passed.

The four exact `python3 scripts/zoom-budget-check.py` invocations in the linked record passed with zero skips. Server/local 210×61 workflows produced exactly `SZPUAQ` with stable real producers and independent clients (4.688s/4.305s), on hybrid `f7a6f06f7e7f7f573a0041ecf46164c2a73f96bf80db0433a8f5a1940cfb113f`. Both actual four-MiB rejection/recovery cases passed on final hybrid `8051c3d058998ce1b12f3b55059dc45454d2c9284d3071db0253693f33e98b20` (3.930s/6.021s): 16,256 styled cells, exact `ARC`, rejected stale receipts, unaffected peer input/output, zero stream charge after close, second rejection and clean emergency detach. The final change touched unavailable-screen detach only; the unaffected workflow evidence is reused on its recorded build.

Build/result: Rust 1.98.1, Linux x86-64 GNU; source base `8ffcf52e57af` plus this repair and documentation-only planning commit `728d56ea13e3`. Package build/install succeeded at `/tmp/plymux-0672 prefix`. Completion inspection matched all 374 native inputs, 186 installed files and five recorded report hashes. The installed pre-repair baseline reproduced exit 1 with `frame backing exceeds four MiB`; this expected failing behavior is preserved separately from passing repair results.

[Known issue](doc/KNOWN-ISSUES.md#todo-06-72), T66/T68/T69 component records and E-07/E-10 handoffs are updated. [06.73](TASKS.md#todo-06-73) still owns arbitrarily large finite views through bounded incremental work; larger fixed limits do not complete that contract. All G06 gates remain pending, including G06.2/G06.6/G06.7; G12.5 owns final installed acceptance and reuses applicable evidence. Broader 06.03/06.18/06.21 and platform 12.12–12.15 work remains open. Only 06.72 is recorded complete; no tests ran during this recording step.
<!-- /task-completion: 06.72 761301053082ae2bd522a120513a0919441051ad504da798a92bbbbd73acfad2 -->

<a id="todo-06-73"></a>
## 06.73 — Support arbitrarily large views with bounded incremental presentation

### Completion recorded 2026-09-08

Canonical task: [06.73](TASKS.md#todo-06-73). Recorded at HEAD `43a026d579d667b28d5ed3ed8e467fb294e64933`.

<!-- task-completion: 06.73 71329e243879e8c1c1763ab48402a45d73f32ae67635da749acae9bbac559a1c -->
Delivered checked `u32` logical geometry, bounded demanded source/provider projection and composition, explicit `client.regions/1` services and reusable renderer version 2. Ordinary server/local clients consume and acknowledge individual physical regions without assembling a whole view. Stable transfers keep progress beyond old frame deadlines; stale/missing coverage grants no input authority. Actual retention admission preserves prior receipts on rejection. Independent plain/inline/overlay continuations release cancelled or superseded owners, isolate source cuts and retry pressure; unfinished cursor metadata/stacking remains pending and wide-glyph cursor ownership is preserved.

[Exact focused commands, failed/repaired attempts, workloads and build identities](doc/06-73-EVIDENCE.md) retain the complete verification record. Latest affected focused commands passed:

- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib composition_region_tests -- --nocapture`: 7 passed, covering full-range geometry, distant source/annotation mapping, independent continuation recovery and pending/wide cursor behavior.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib text_projection::overlay::tests -- --nocapture`: 3 passed after the source-cut repair, including independent overlay progress, lazy projection and resource release.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test client_services regional_ -- --nocapture`: 5 passed, including both frame/surface cursor retries, exactly-once input, cancellation, concurrent progress and eight-stream supersession.
- `python3 scripts/regional-presentation-check.py --prefix '/tmp/plymux-0673 prefix' --output build/06-73/overlay-server.json --case overlay-progress --mode server --cells 2 --bytes 32768 --timeout 40` and the corresponding `--mode local --output build/06-73/overlay-local.json` command: both passed, zero skips (2.189/3.151 seconds). Cancelling one scan admits a replacement; all eight live two-cell demands finish with exact Unicode, stable epochs, nine peer control requests and zero presentation charges after close. Peak charged storage is 416,464/434,384 bytes.

Earlier valid installed results retain their recorded builds and scope: both modes complete all 76,800 styled dense cells in 1,200 bounded packets exceeding 33 MB aggregate, distant coverage in a `u32::MAX` square, floating overlap and 65,790 physical content cells with partial writes, resize/zoom, exact input and independent peers. Separate protocol cases verify healthy progress beyond five seconds and genuine exhausted-stream recovery. These ten cases use `5d7e3b30…`/`f0f313f7…`; later plain/inline progress cases pass on `9c9992a6…`. The linked record gives their full identities and exact commands, including preserved failures; no missing or skipped case is claimed as passing.

Final build/result: source base `43a026d579d667b28d5ed3ed8e467fb294e64933` plus this implementation, Rust 1.98.1/Linux x86-64 GNU, hybrid contract `3ec3404338453894a65f6869e786058cae981468d21f87a76c9938dc73d05089`, installed at `/tmp/plymux-0673 prefix`. Completion inspection matched all 379 native inputs, 435 package inputs, 186 installed files, the package manifest and final overlay report hashes.

[View scaling](doc/VIEW-SCALING.md), the [native regional contract](crates/plymux-native/REGIONAL-PRESENTATION.md), T66/T67/T68/T69 component evidence, E-07/E-10 mirrors and documentation validation are updated. All G06 gates remain open; G06.2/G06.3/G06.6/G06.7 reuse this evidence, and G12.5 owns final installed acceptance. 06.03/06.18/06.21 retain broader client delivery, 11.07 the SDK, and 12.12–12.15 native/SSH integration. Full capability and epic stages remain unchanged. No tests ran during this completion-recording step.
<!-- /task-completion: 06.73 71329e243879e8c1c1763ab48402a45d73f32ae67635da749acae9bbac559a1c -->

<a id="todo-06-77"></a>
## 06.77 — Preserve long editor input and complete large paste operations

### Completion recorded 2026-09-09

Canonical task: [06.77](TASKS.md#todo-06-77). Recorded at HEAD `30f612f7ba301fbbdefbe8484e903c590bb3605c`.

<!-- task-completion: 06.77 fb9c146d58cd515326de1dcf99a0dd4d29cc81b697d2735824b6061fe94caa6f -->
Delivered complete logical paste through bounded reusable chunks with captured producer/view/lease/mode, exact retry identities, ordered brackets/replies, and explicit accepted/runtime-forwarded/discarded/uncertain accounting. Native decoding, missing-data and command-document admission failures now latch the shared paste authority so End cannot certify a shortened operation. Cancellation releases retained data; TTY failures, stop and EOF preserve partial receipts and quarantine physical remainder without retargeting or replay. Ordinary prompt/query editors accept complete finite Unicode with fallible admission, recoverable drafts and explicit optional policy; command arguments/results cross bounded `client.documents/1` packets.

[Exact focused commands, source/build identities, reproduced failures and repaired results](doc/06-77-EVIDENCE.md) record twenty passing selected installed cases with zero skips across their identified builds. Evidence includes exact 77,026-byte native/TTY paste, 1,260,013 payload bytes under real PTY backpressure, rejected-middle/cancel/focus/peer cleanup, typed/pasted multibyte prompt/query acceptance, explicit policy rejection preserving prior text, failed-draft recovery, an 84,014-byte text-source command and a 1,048,590-byte query round-trip. Earlier eighteen results retain their valid `1ef63b6e`/`2d5efa38` identities and scopes; no group suite was repeated.

Latest exact focused checks passed individually:

- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib terminal_input::tests::paste_decoder_rejection_requires_cancel_and_cannot_poison_another_owner_or_operation -- --exact --nocapture`.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib ordinary_client::tty::tests::failed_transport_quarantines_the_complete_physical_paste_before_restoring_terminal -- --exact --nocapture`.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib endpoint_wire::tests::command_document_policy_rejections_cancel_upload_and_keep_the_connection_usable -- --exact --nocapture`.
- `target/debug/deps/plymux_native-fd2b8b3fb70a603d endpoint_wire::registry::ordinary_discovery_tests::ordinary_discovery_pages_expose_complete_metadata_and_selected_schemas --exact --nocapture`.
- `python3 scripts/input-integrity-check.py --prefix '/tmp/plymux-0677 prefix' --case native-command --output build/06-77/final-native-command.json --timeout 30`: passed in 2.748s, delivering exactly 172,509 payload bytes with 40,960-byte and 65,536-byte chunks; malformed/missing middle data blocks End/replacement, cancels with exact prefix counters and recovers the same lease.
- `python3 scripts/input-integrity-check.py --prefix '/tmp/plymux-0677 prefix' --case native-command-policy --output build/06-77/final-native-command-policy.json --timeout 30`: passed in 2.745s; an 8,192-byte upload policy rejects a 65,536-byte chunk, preserves the 103-byte admitted prefix and original error, releases staging, blocks End, then permits explicit cancel and fresh same-lease input.

Build/result: implementation based on `f43e1e79ce27196cfd22fd34d317397f5a869f98`, with the independent documentation commit `30f612f7` preserved. Final Linux x86-64 GNU/Rust 1.98.1 hybrid identity is `c7f5901bdc16471d2d0c43800808d655a7cf9c74995b11e586531ff7123f24a0`; package build/install passed, image `build/06-77/package/image`, installed prefix `/tmp/plymux-0677 prefix`. Completion inspection matched all 384 native inputs, 440 package inputs and 186 installed files. Manifest SHA256: `e4785f0e1ba6254ee803ab8f3745495f168f4bb2a87d5cb688198c759bd961dc`. Earlier failures and fixture corrections remain documented.

[Input contract](crates/plymux-native/TERMINAL-INPUT.md), [editing contract](doc/EDITING-ENGINES.md), [wire contract](doc/WIRE-PROTOCOL.md#command-documents), six capability component records and E-10/E-13 evidence mirrors are updated. Full capability/epic stages remain unchanged. All G06 gates remain pending, particularly G06.4/G06.6/G06.7; G12 owns final acceptance. 06.22/06.33/06.56/06.63 and Group08 retain complete command, pending-draft, buffer and editing-engine integration ownership. Only 06.77 is recorded complete; no tests ran during this recording step.
<!-- /task-completion: 06.77 fb9c146d58cd515326de1dcf99a0dd4d29cc81b697d2735824b6061fe94caa6f -->

<a id="todo-06-83"></a>
## 06.83 — Recover terminal resource pressure without permanently faulting interpretation

### Completion recorded 2026-09-09

Canonical task: [06.83](TASKS.md#todo-06-83). Recorded at HEAD `21cefe437f0682b9815a33d1344ff9c2c9a32e72`.

<!-- task-completion: 06.83 81446dcbe73689b448dc28f490f03b56e9c07f62dd85ffade354c250285d7eb7 -->
Delivered recoverable OSC 8 admission in the interpreter and ordinary provider. Aggregate resource pressure retains the exact operation and accepted input suffix; eligible handle release or explicit policy adjustment resumes ordered work. Individually over-policy links produce a visible, bounded rejection without changing the prior rendition or permanently faulting later text/replies. `terminal.resources` exposes charges, policy and outcomes; `terminal.resources.policy` validates future admission without evicting retained handles. Safe obsolete-revision reclamation repairs the canonical-reader retention cycle after acknowledged history retirement.

[Focused evidence and exact commands](doc/06-83-EVIDENCE.md) preserve both reproduced failures, repairs and build-specific results. Verification passed with no skips:

- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-terminal --test resource_pressure --test resources --test resource_lifecycle -- --nocapture`: 16 passed. Aggregate count/byte pressure, explicit per-sequence rejection, two retained views, 700 ordered writes, exactly-once replies, policy changes, cross-thread final release and cleanup. The strengthened exact `competing_views_release_the_exact_pending_operation_and_unconsumed_suffix_once` case also passed.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib terminal::resource_pressure_tests::eligible_history_pin_release_resumes_exact_hyperlink_operation_and_suffix -- --exact --nocapture`: one passed, 0.01s. Ordinary pin release resumes exact `NEWplain`, preserves distinct link identities, clears pending capture/pins and restores both views while a competing producer remains usable.
- `target/debug/deps/plymux_modules-e34c518d6e4efd7e terminal::resource_pressure_tests::explicit_policy_change_resumes_owned_operation_without_revoking_existing_links --exact --nocapture` and the same binary with `terminal::resource_pressure_tests::over_policy_hyperlink_is_visible_rejection_without_losing_prior_state_or_replies --exact --nocapture`: one passed each.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib terminal::resource_pressure_tests::released_view_observation_wakes_retry_without_a_history_pin_generation_change -- --exact --nocapture`: one passed, 0.11s. Exactly one scheduled retry resumes after external view release, without a history-pin generation change. Query assertions in the other cases verify exactly-once provider reply ownership, not application consumption.

Build/result: base `21cefe437f0682b9815a33d1344ff9c2c9a32e72` plus 06.83 changes, Linux x86-64/Rust 1.98.1. Final module test binary SHA-256 `93caf7ec66abc6c765d9e6d2078c311e7172c8f7bcbb7ed795d608594a22fbba`; the earlier three provider cases used `b5ea635ef19a4ff49a040505a61ac409ac69ada5c4d32749678722ce078cd120`, before only the timer fixture was strengthened. The linked record preserves terminal binary identities and qualified reuse. Completion inspection matched all 351 recorded source/manifests and four focused binaries; final source-manifest SHA-256 `05df1bf0c05e365e5cbd975b3b66924a7ed5c404afda5a0565d13387e4ac8f4c`.

Resource/interpreter/provider contracts, T11-01-01/T18-01-01 component records and E-08/E-10 mirrors are updated without advancing full capability or epic stages. All G06 gates remain pending; 06.25/G06.6 own combined resource/effect integration, 06.84 owns control-string framing and G12 owns final installed acceptance. Only 06.83 is recorded complete. No tests ran during this recording step.
<!-- /task-completion: 06.83 81446dcbe73689b448dc28f490f03b56e9c07f62dd85ffade354c250285d7eb7 -->

<a id="todo-06-90"></a>
## 06.90 — Contain stale and cancelled owned completions to their job

### Completion recorded 2026-09-09

Canonical task: [06.90](TASKS.md#todo-06-90). Recorded at HEAD `21cefe437f0682b9815a33d1344ff9c2c9a32e72`.

<!-- task-completion: 06.90 d96fcdf540157411571c0e74240b3c6eb9c3d7e4d62b9bfcd926561e97ba9959 -->
Implemented the narrow native completion repair in `host.rs` against `21cefe43`:
stale source-worker and cancelled owned timer/worker/source-worker/child events
are consumed without calling stale callbacks or returning a fatal scheduler error.
Observed command jobs retain Failed/Cancelled; raw workers release their existing
unobserved state without inventing a receipt. Sibling/later work proceeds and
already-owned process effects survive ambient cancellation. Direct service refusal,
fatal panic and invalid publication handling remain explicit.

[Exact source hashes and focused evidence](doc/VALIDATION.md#validation-third-restriction-audit)
record seven causal tests, one fatal-panic test and one process-independence test
passing. The latter required staging terminfo after an initial missing-fixture
failure. The packaged snapshot fixture was adapted/reviewed but its installed
campaign was not rerun. Broader lifecycle/queued-command containment is 06.89;
G06.6 and installed/final acceptance remain pending.
<!-- /task-completion: 06.90 d96fcdf540157411571c0e74240b3c6eb9c3d7e4d62b9bfcd926561e97ba9959 -->

<a id="todo-06-86"></a>
## 06.86 — Retain complete asynchronous command results until delivered or released

### Completion recorded 2026-09-09

Canonical task: [06.86](TASKS.md#todo-06-86). Recorded at HEAD `f1fd15a2253787d26f314c1defb57ae2d9196f6d`.

<!-- task-completion: 06.86 cb3baade8105be7aa90bc808b775535066f3d9f89dff7a446b818918976bde9a -->
Delivered connection-owned asynchronous results with nonconsumptive inspection, complete typed/schema/revision-preserving bounded reads, cooperative cancellation and explicit release. Failed delivery preserves retrieval without repeating effects; independent observations release separately. CLI/prompt completion has no fixed total wait, supports chosen timeout/cancellation, and preserves uncertain-effect receipts. Raw job requests retain their individual wire semantics; metadata inspection cannot consume unread results. Disconnect releases observation without promising rollback, reconnect ownership or restart durability.

- Final focused checks: `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib ordinary_client::job_request_tests -- --nocapture` passed 2 real-socket cases; `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib ordinary_client::completion::tests -- --nocapture` passed 5 cases. The socket regressions first reproduced premature release and unintended waiting, then passed after repair. They verify complete 2,000-ID results, pending inspection/release, cancellation uncertainty, idempotent release and exact execution/release counts.
- [Detailed focused evidence](doc/06-86-EVIDENCE.md) records 22 distinct passing cases across the initial and repaired builds, exact commands and resolved fixture/parser failures. Reused native/wire cases cover exact 1,048,577-byte text, 32,769 typed IDs, full 7,000-byte failure diagnostics, rejected delivery recovery, downstream ownership/schema, capacity recovery and peer progress. Controlled time covers completion beyond 35 seconds. The affected library compiles; the recorded first-party modules build and actual ordinary-entrypoint typecheck passed. No full suite, installed acceptance or group gate is claimed.
- Build/result: Linux x86-64, Rust 1.98.1, base `f1fd15a2253787d26f314c1defb57ae2d9196f6d` plus scoped working-tree changes. Repaired 390-file source manifest SHA-256 `5263e96c5774d56e879d51a6c421f06ef577cbf0b50fe208d91f016d9b44a92d`; test executable SHA-256 `d495123492c0b563910248656329f8100e193bca44cc9f06a582d7854efef2e7`. Completion inspection matched every source input and the executable. The linked record preserves earlier build identities without relabeling reused results.

Topic contracts, capability component evidence and synchronized E-10/E-19 records are updated; broader capability and epic stages remain in progress. [06.18](TASKS.md#todo-06-18), [06.19](TASKS.md#todo-06-19) and [06.66](TASKS.md#todo-06-66) own later integration; 06.85 owns duplex progress. G06.5/G06.6 and final G12 acceptance remain pending. Only 06.86 is recorded complete; no extra tests ran during this recording step.
<!-- /task-completion: 06.86 cb3baade8105be7aa90bc808b775535066f3d9f89dff7a446b818918976bde9a -->

<a id="todo-06-84"></a>
## 06.84 — Preserve terminal control-string framing across bounded slow and large input

### Completion recorded 2026-09-09

Canonical task: [06.84](TASKS.md#todo-06-84). Recorded at HEAD `9f490ded4d2cc27678c0af45098625173c48bbde`.

<!-- task-completion: 06.84 d5bcaf0b30a143df0773496a3c6e53ed76b6de359c12320d2c56c68e653085dd -->
Delivered progressing OSC/DCS/APC/rename intake with incremental storage, idle-lease renewal, complete metadata/effects beyond the former 1-MiB/4-KiB cutoffs, and explicit nonfatal rejection diagnostics. Size/allocation/idle/EOF/cancellation/sink failures preserve quarantine through the proper terminator or cancellation boundary, including quoted DCS escapes; no rejected tail becomes text, commands or replies. Actual producer EOF preserves prior state/completed effects and cancels unanswered queries at the real clock. View reconnect preserves the live parser. `terminal.resources` exposes bounded diagnostics; `terminal.effects` retains and returns a complete oversized effect through the existing result-document transport.

Verified **37 distinct Rust cases plus the deterministic C allocation/reentry fixture**, reusing valid results and rerunning affected failures only:

- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-terminal --test control_strings --test recognition -- --nocapture`: 12 passed.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-terminal --lib semantics::strings::tests -- --nocapture`: 13 passed; the subsequently added `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-terminal --lib semantics::strings::tests::final_eof_settles_incomplete_string_query_and_sync_at_current_time -- --exact --nocapture` passed one more.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-terminal --test effects -- --nocapture`: 7 passed; the subsequently added `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-terminal --test effects final_eof_cancels_only_unanswered_queries_and_preserves_completed_effects -- --exact --nocapture` passed one more.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib control_string_tests -- --nocapture`: two passed, one exposed misleading quota diagnostics. After repair, `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib control_string_tests::explicit_string_policy -- --nocapture` passed the affected case, establishing all three provider outcomes.
- `PATH=/usr/bin:/bin /usr/bin/gcc -std=c11 -Wall -Wextra -Werror -O1 -g -DPLYMUX_TEST_ALLOC_FAILURE -I terminal terminal/parser.c tests/terminal/native-lifetime.c -Wl,--wrap=calloc,--wrap=realloc,--wrap=free -o build/06-84/native-lifetime`, then `build/06-84/native-lifetime`: passed constructor/partial-payload allocation failure, release, quarantine and callback reentry checks.

[Focused evidence and exact source/binary identities](doc/06-84-EVIDENCE.md) record the repaired DCS quoting defect, large metadata/clipboard cases, a 320-KiB provider title over 34 seconds of synthetic time, reconnect and repeated complete native reads. Build: Linux x86-64 GNU, Rust 1.98.1/system GCC, base `9f490ded4d2cc27678c0af45098625173c48bbde` plus this implementation; production manifest SHA-256 `4781c8c16dcd8902d8a83af3bb424f956f9f5f86b4fdae2121d4265329017a6b`. Completion inspection matched every listed source and test binary; the aggregate manifest label was corrected without changing tested code.

Topic contracts, six capability component records and E-05/E-08 evidence are updated without promoting whole rows or epics. All G06 gates remain pending; 06.25/G06.5/G06.6 own combined effects integration, 09.30 portable continuation, and G12 final installed acceptance. Required [06.92](TASKS.md#todo-06-92) remains open for the separately discovered orphan-growth accounting gap. Only 06.84 is recorded complete. No tests ran during this recording step.
<!-- /task-completion: 06.84 d5bcaf0b30a143df0773496a3c6e53ed76b6de359c12320d2c56c68e653085dd -->

<a id="todo-06-92"></a>
## 06.92 — Account live producer growth during reversible orphan retention

### Completion recorded 2026-09-09

Canonical task: [06.92](TASKS.md#todo-06-92). Recorded at HEAD `dc142372a5eac63482cb16a35e5fd515a6ec1699`.

<!-- task-completion: 06.92 b64ff5e4202a5131ba73ded7ac936a3ad972cb61ed95ab30caa1c186fe059400 -->
Delivered removal-owned native retention leases and revocable terminal permits in place of the fixed extra GiB growth estimate. The provider reserves before interpretation, preserves the ordered input suffix and completed effects on quota pressure, and resumes after capacity relief or reattachment without renewing the absolute grace deadline. Current parser capacity, sanitized metadata, capture/effect storage and shared source/asset interests are charged; historical producer ledgers cover external pins across replacement and return reservation on final release. Rollback, reattachment and acknowledged final cleanup release their own leases.

[Focused evidence and complete command/results](doc/06-92-EVIDENCE.md) record **21 distinct passing cases** and `CARGO_INCREMENTAL=0 cargo check --offline --locked -p plymux-modules --lib`. Exact principal checks:

- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib retention::tests -- --nocapture`: 2 passed; `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test workspace_removal -- --nocapture`: 8 passed, including shared growth, rejected preparation, unchanged deadlines, reattachment and partial cleanup.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib orphan_tests -- --nocapture`: 1 passed. The real shared grace budget admits fragmented title/URI input, pauses before consumption, preserves framing through 60 seconds of synthetic waiting, recovers exact data/effects, reattaches an owned query once and returns all reservation. Final workload: 384-byte title, 404-byte URI, 77,093-byte observed retained peak, 47,508,346-byte title policy and 47,515,930-byte asset policy including finite future queue/source allowances.
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test terminal_lifecycle orphan_grace_ingests_reattaches_and_expires_the_same_real_process -- --exact --nocapture`: 1 passed with a real PTY. The same command with `replaced_producer_hyperlink_interest_remains_charged_until_its_last_owner_releases` passed 1 case, verifying release of old source and 32-KiB hyperlink ownership/reservation after replacement.
- The linked record identifies the remaining 8 passing terminal metadata/capture/EOF, shell capacity, process admission, frame sharing, source pinner and historical asset-lifetime cases, including their exact commands. The reproduced stale diagnostic charge was repaired and its affected provider case rerun successfully. No zero-selected or failed run is counted as passing.

Build/result: Linux x86-64, Rust 1.98.1, base `dc142372a5eac63482cb16a35e5fd515a6ec1699` plus these changes. Completion inspection matched all 28 recorded production files: manifest SHA-256 `9b5348429c8737d76e692f4915f551c1d588723727ccce3f4724781eeda6e9e1`. Final provider and lifecycle binary SHA-256 values are `936c3a7e9c0ac9e8b7a6192290ceae795985d94b9e0925c638a3b5df1dab20bd` and `803c163812ffdb19b5528e187af45f1bff3f83a82f15f536b2d0ab919e8d1246`; both matched during inspection. Catalogue/generated-view, documentation manifest and whitespace checks passed, with no application suite rerun.

The lifecycle/resource-limit contracts, seven capability component records and E-08/E-11 evidence are updated without promoting broader stages. G06.5/G06.6 remain pending for ordinary-client integration; 09.28 owns durable structural-history/grace integration and G12 final installed acceptance. Only 06.92 is recorded complete. No tests ran during this recording step.
<!-- /task-completion: 06.92 b64ff5e4202a5131ba73ded7ac936a3ad972cb61ed95ab30caa1c186fe059400 -->

<a id="todo-06-80"></a>
## 06.80 — Render long valid graphemes without rejecting the view

### Completion recorded 2026-09-09

Canonical task: [06.80](TASKS.md#todo-06-80). Recorded at HEAD `c680bc3630d752bcf2961e4a7196c5918748cafb`.

<!-- task-completion: 06.80 f9f1e684bf16ebb4134cbf0db418f467f6b152498343d2bbf967d4c6e7efb90c -->
Delivered complete long graphemes through resumable Unicode analysis, retained
UTF-8 pieces, native plain/inline/overlay projection, shared local/server rendering
and ordinary regional glyph/provenance reads. Full export, source/contributor
identity, wrapping, clipping and interior caret/hit mappings survive work and
packet boundaries. Physical output resumes exact partial bytes and acknowledges
only complete output; explicit device fallback preserves logical text. Cancellation
and stale owners release unfinished work without granting input authority.

[Focused evidence](doc/06-80-EVIDENCE.md) records all exact commands, repaired
failures, workload sizes and executable identities. Passing checks include
`CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-core --test source_projection long_ -- --nocapture`
(6 cases), core archive/tagged provenance cases (1/3), native glyph realization
(3), partial-append recovery (2), above-32-MiB shared-backing admission (1),
`CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib frame_budget_tests -- --nocapture`
(4), `CARGO_INCREMENTAL=0 cargo test -p plymux-native --lib ordinary_regional_ -- --nocapture`
(5), and final
`CARGO_INCREMENTAL=0 cargo test -p plymux-native --lib long_glyph_service_ -- --nocapture`
(2). The actual service cases preserve an 80,001-byte glyph and all 400 inline
contributors through bounded reads and receipt ownership. Final
`CARGO_INCREMENTAL=0 cargo test -p plymux-terminal --test physical_output -- --nocapture`
passed 15/15; the linked record also retains regional/real-PTY checks,
capability fallback, pinned-producer compatibility, decoder/schema checks and
compile-only adapter verification.

Build/result: Linux x86-64 GNU, pinned Rust 1.98.1, baseline
`c680bc3630d752bcf2961e4a7196c5918748cafb` plus the verified 06.80 worktree.
The 54 changed/new Rust source manifest hashes to
`ba42fb3b9ece884a2e6bcffbe3f7e500f73a5c147a79b9b8ae29b002da489f40`;
final native test executable SHA-256 is
`a589636da462beb74b2452db985b3c444544d791d98b27ebd9946c870380784e`.
Completion inspection matched both identities and reviewed actual implementation,
focused results and prerequisite evidence. Topic contracts, capability component
records and E-06/E-10/E-23 evidence reflect delivery without promoting broader
scope.

All G06 gates remain pending; G06.2/G06.5/G06.6/G06.7 own combined client/provider/output
integration, G12.5 final installed acceptance and 12.12–12.15 later native-client/font
integration. 06.81 retains its logical-range work. PTY bytes do not establish
unobserved emulator/font fidelity. No additional tests ran during this recording
step; no other task, gate or epic is completed by this entry.
<!-- /task-completion: 06.80 f9f1e684bf16ebb4134cbf0db418f467f6b152498343d2bbf967d4c6e7efb90c -->

<a id="todo-06-89"></a>
## 06.89 — Keep lifecycle publication and queued-command pressure local to the operation

### Completion recorded 2026-09-09

Canonical task: [06.89](TASKS.md#todo-06-89). Recorded at HEAD `e6bea6061da72da7eeacbfa8fc8f547751ca6914`.

<!-- task-completion: 06.89 23987249949c5e105c32f947c98bc16723fa3eaa9978484ca7ad9b4191d479e7 -->
- Delivered admission before live module withdrawal, dependency-ordered resumable cleanup and caller-owned lifecycle receipts. A one-record publication window completes larger closures without replaying callbacks or dropping unfinished worker/process ownership. Queued commands retain success, refusal, cancellation or fatal outcomes; ordinary endpoint status/stop and unrelated producers continue through expected pressure. Final shutdown reports incomplete observation honestly, and panic/model/publication invariants retain fatal handling.
- Verified 28 focused cases, zero failures or ignored cases: `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib lifecycle_tests -- --nocapture` passed 7; `target/debug/deps/plymux_native-fd2b8b3fb70a603d queued_command_ --nocapture` passed 6; the same executable with `process::retirement_tests --nocapture` passed 3 and `host::scheduler_tests:: --nocapture` passed 7. Five exact existing process, revocation and causal cases passed 1 each; [exact filters, commands, original-source reproducer failure and final results](doc/06-89-EVIDENCE.md#reproducer-and-focused-checks) distinguish the repaired build from the failing baseline. No full suite or group gate ran.
- Build/result: base `e6bea6061da72da7eeacbfa8fc8f547751ca6914` plus 06.89, Linux x86-64 GNU, Rust 1.98.1, default-feature native debug tests. Completion inspection matched all nine changed/new Rust sources to manifest SHA-256 `237a821f24b482ad463b87d25afdac677c46bf3d784e84fb98c1de15017f05b7` and the executable to `3bbe751c730dc8209dd1c45984bf285061c8641e5d0a755ca9227e377d5e13d8`. [Validation and documentation records](doc/VALIDATION.md#validation-06-89) include topic contracts, six capability component records and synchronized E-04/E-10/E-19 evidence without advancing their broader status.

06.20 owns configuration/live-change consumption, 06.24 complete shutdown handling, and G06.6 combined runtime integration. All G06 gates and G12 final installed acceptance remain pending. Only 06.89 is recorded here; earlier evidence and unrelated changes are preserved. No additional tests ran during this recording step.
<!-- /task-completion: 06.89 23987249949c5e105c32f947c98bc16723fa3eaa9978484ca7ad9b4191d479e7 -->

<a id="todo-06-82"></a>
## 06.82 — Make producer geometry and history capacity follow effective resource policy

### Completion recorded 2026-09-09

Canonical task: [06.82](TASKS.md#todo-06-82). Recorded at HEAD `8653a436224bec832871209692352d5eea48bf31`.

<!-- task-completion: 06.82 96a9daff7e4b082148fa577956cf8b2a14de6131a29af2948f5637ea000c4181 -->
- Delivered explicit PTY geometry/state/capture policy, permitting positive producer sizes beyond the old 512×256 profile while preserving independent views and principal/envelope sizing. `terminal.history-bytes` controls canonical and operation-byte admission together unless operation bytes are explicitly overridden; independent record, pin and producer budgets have effective provenance and charged-use inspection. Validated live `terminal.retention.policy` preserves data, protected interests and old policy on refusal, reserves orphan growth before effects and retries owned pending capture. Ordinary clients can discover/invoke the two host-owned read-only configuration inspection services.
- [Exact focused commands and resolved failures](doc/06-82-EVIDENCE.md#focused-native-checks): 59 Rust cases passed—5 producer-profile, 17 state/resize/accounting, 12 source/pinner/retention, 9 terminal-retention, 13 terminal-configuration, 2 orphan-policy and 1 ordinary configuration-adapter case. The final affected commands include `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib terminal_configuration_ -- --nocapture`, `CARGO_INCREMENTAL=0 cargo test --locked --offline -p plymux-modules --lib retention::tests:: -- --nocapture`, and `CARGO_INCREMENTAL=0 cargo test -p plymux-native --lib host::config_host::tests::ordinary_configuration_services_preserve_provenance_and_world_revision -- --exact`. No required focused failure or skip remains.
- `python3 scripts/producer-policy-check.py --prefix '/tmp/plymux-0682 prefix' --output build/06-82/producer-policy-installed.json` passed 5 installed cases and 8 PTY query/input exchanges in 1.397 seconds: actual 650×24 launch and 650×300 resize, exact application geometry, duplicate-input suppression, independent views, capture-policy denial before ioctl, and coherent effective/live budgets. Small native budgets separately verify state/canonical/metadata/count/pin denial and recovery. Earlier adapter and fixture-binding failures remain recorded, with repairs verified on the final build.
- Build/result: base `8653a436224bec832871209692352d5eea48bf31` plus verified changes, pinned Rust 1.98.1/Linux x86-64 GNU, hybrid contract `553a2f0c6bba4420a8596e15670128dff56535aa62c287736250a16b45af9c08`. Package build/install passed. Completion inspection matched 17 changed Rust sources, all 470 package inputs, 414 native inputs and 189 installed files; source-manifest SHA-256 `9c15fdc8d52393983f545202600fdeac9fd17d5264932a8c1174bc150c6a0828`, installed-report SHA-256 `6f8c727e6af2d390f0059fb0c3ef1cece901dfba4c1eff608ad5b849e9dcf33b`.

Topic contracts, 14 capability component records and E-08/E-10 evidence already reflect the verified scope; broader stages remain unchanged. All G06 gates, including G06.5/G06.6, and final G12 acceptance remain pending. 06.20 owns broader live configuration/reset, 06.81 logical source/context ranges, and 09.28/09.32 durable retention and segmented persistence. Only 06.82 is completed here; its canonical body/backlinks and prior evidence remain intact. No tests ran during this recording step.
<!-- /task-completion: 06.82 96a9daff7e4b082148fa577956cf8b2a14de6131a29af2948f5637ea000c4181 -->

<a id="todo-06-85"></a>
## 06.85 — Service ordinary subscription events while commands and stdin are waiting

### Completion recorded 2026-09-09

Canonical task: [06.85](TASKS.md#todo-06-85). Recorded at HEAD `3b9b223f6ac7fc70de9f67244f0e4c4e2fe58eb1`.

<!-- task-completion: 06.85 fd976377e6528b89f41cfb262e9dddf89498de45846d75d62d0891ee29559528 -->
Delivered shared duplex `WireClient` callback requests and incremental event polling, plus installed control input/event scheduling and bounded output backpressure. Events progress during commands, multipart document transfers and idle/partial stdin; framing, ordering, correlation, deadlines and observed receipts survive pressure. Stalls and cancellation report structured partial outcomes without replaying uncertain mutations. Topic contracts, nine capability component records and synchronized E-10/E-29 evidence are updated without advancing broader stages. [Detailed results and repair history](doc/06-85-EVIDENCE.md); [validation](doc/VALIDATION.md#validation-06-85).

Source: `3b9b223f6ac7fc70de9f67244f0e4c4e2fe58eb1` plus the 06.85 working changes, Rust 1.98.1/Linux x86-64 GNU hybrid package. Native contract: `97341679b67bd7226336e939910ebb72da12f60edae02efe9157f436e17237b2`; final installed manifest SHA-256: `ba05af540c539df93c18417855040726f03c0bc856608de369720cab24b12dd0`. Recorded integrity review matched 416 native inputs, 472 package inputs and 189 installed files.

Focused native commands passed **15 distinct cases** (5 control, 7 duplex, 3 existing transport cases), with no skips:

```sh
CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib ordinary_client::control::tests -- --nocapture
target/debug/deps/plymux_native-fd2b8b3fb70a603d duplex_tests --nocapture
target/debug/deps/plymux_native-fd2b8b3fb70a603d semantic_client_demultiplexes_events_and_bounds_undrained_queue --nocapture
target/debug/deps/plymux_native-fd2b8b3fb70a603d ordinary_client_keeps_correlations_and_never_reuses_timed_out_stream --nocapture
target/debug/deps/plymux_native-fd2b8b3fb70a603d command_documents_cross_packets_and_return_complete_long_query_once --nocapture
```

The transport cases ran before the final control-only repair; their implementation is unchanged. The detailed record distinguishes those runs from the final control executable and retains the initial failure and affected passing rerun.

Build, install and focused installed verification passed:

```sh
python3 scripts/plymux-package.py build --output build/06-85/package --plugin-mode hybrid
python3 scripts/plymux-package.py install --image build/06-85/package/image --prefix '/tmp/plymux-0685 prefix'
python3 scripts/duplex-control-check.py --prefix '/tmp/plymux-0685 prefix' --output build/06-85/duplex-installed.json
```

**Four installed cases passed, zero skips, 5.284 seconds:** complete 74-part initial snapshot and update (148 events/3,675,725 encoded bytes), idle/partial stdin, one correlated committed command, slow 4096-byte output pipe, unsubscribe and responsive independent peer; separate deliberate saturation followed by a usable resnapshot and update; bounded stdout/stderr stalls; and SIGINT cancellation with exact partial output extent. Final report SHA-256: `988129e115eb819fa07d1a46d278a3e11a8cd2d4835b72913b51afb0e0562742`. Earlier launcher-policy and signal-handler failures were repaired, rebuilt and rerun; they are not passing evidence.

All G06 gates and G12 final acceptance remain pending. [06.18](TASKS.md#todo-06-18), [06.59](TASKS.md#todo-06-59) and [06.71](TASKS.md#todo-06-71) own later dispatcher, retained watch and notification integration; native/SSH consumers reuse this foundation. No additional tests ran during completion recording.
<!-- /task-completion: 06.85 fd976377e6528b89f41cfb262e9dddf89498de45846d75d62d0891ee29559528 -->

<a id="todo-06-87"></a>
## 06.87 — Complete large-subtree removal through bounded cleanup without orphan-size ceilings

### Completion recorded 2026-09-09

Canonical task: [06.87](TASKS.md#todo-06-87). Recorded at HEAD `5e026e9721209f8f67556db626a24c43b0af626b`.

<!-- task-completion: 06.87 6f999f58951da84e6f0be9ca4ede479f5c7e5c949654d1fc5eb0e0f2310e9579 -->
Delivered final recursive removal as one coherent logical publication, with independently owned provider cleanup across fair finite callback turns. Zero-grace removal no longer consumes reversible resource/receipt quota. Ordinary paged inspection, continuation and completed-summary release retain removed identities, failed cleanup and exact effects after cancellation/disconnect. Successful teardown releases its provider pin and is never replayed; unfinished work blocks provider withdrawal and forgetting. Genuine grace admission preserves prior state and promised deadlines, including quota charges until final acknowledgement.

Focused checks passed on Rust 1.98.1/Linux x86-64, default Cargo test profile, base `5e026e9721209f8f67556db626a24c43b0af626b` plus 06.87 changes:

- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-core --test lifecycle large_final_removal_preserves_shared_owners_observers_and_existing_escrow -- --exact --nocapture` — 1 passed (0.17 s).
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test workspace_removal -- --nocapture` — 11 passed (0.32 s).
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test large_removal_wire -- --nocapture` — 1 passed (3.56 s).
- `CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test terminal_lifecycle cleanup_blocks_provider_unload_until_reaped -- --nocapture` — 3 passed (0.05 s).

All 16 distinct cases passed with zero ignored or unresolved failures. The ordinary Unix endpoint removed 517 objects owning 257 resources with batch size 3 and another pending cleanup; an independent client reconciled after requester disconnect. Final accounting confirms 258 provider releases exactly once, one surviving resource and zero timers. Native cases also cover 65 simultaneous final receipts, complete identity paging, failed-provider recovery, cancellation and intact genuine grace denial. Three real PTY cases verify reaping before provider unload.

[Detailed evidence](doc/06-87-EVIDENCE.md) records the actual initial failures and repairs, final logs and four executable hashes. Completion inspection matched all 13 changed-source/lock/toolchain entries and all four executables. Source manifest SHA-256: `de2068132518514461ecfcf829ff859a766b04ad6688e99c73af4746b1e04074`; removal implementation SHA-256: `fcafbaf5507edf5116a401c23d29644d1655f50c116f58d73cfb060d941ccc64`.

The [lifecycle guide](modules/TERMINAL-LIFECYCLE.md#final-removal), topic contracts, seven capability component records and E-10/E-11 evidence are updated. Broader capability/epic stages remain unchanged. 06.24/06.45 and G06.5/G06.6 own combined lifecycle/undo integration; Group 09 owns durable cleanup/grace transfer and G12 final installed acceptance. No group gate, full suite, new installed package or long campaign is claimed. No extra tests ran during this recording step.
<!-- /task-completion: 06.87 6f999f58951da84e6f0be9ca4ede479f5c7e5c949654d1fc5eb0e0f2310e9579 -->

<a id="todo-06-91"></a>
## 06.91 — Publish complete source-anchor rebasing across large fan-out

### Completion recorded 2026-09-09

Canonical task: [06.91](TASKS.md#todo-06-91). Recorded at HEAD `e53d80f72a01651e3c0610e82229a7d899e85850`.

<!-- task-completion: 06.91 285462f45099537fbb4fff7f21d740e4060f13a47445fd3143dd5eb6bf3aeafc -->
Delivered admitted, resumable source publication over every live resource occurrence and content/view annotation membership, followed by one validated source/anchor commit. More than 4,096 views or irrelevant annotations no longer strand valid anchors. The terminal preserves the previous usable cut under pressure, continues through owned timers, releases cancelled preparation, and retains exact offsets, independent view state and actual prefix-loss outcomes. Metadata changes during preparation, closed producers and resize retry use the same coherent path.

Verified focused commands: `CARGO_INCREMENTAL=0 cargo test -p plymux-core --test external_sources --no-default-features` (10 passed); `cargo check -p plymux-modules --lib` (passed); `CARGO_INCREMENTAL=0 cargo test -p plymux-modules --lib anchor_publication_tests -- --nocapture` (4 passed); `CARGO_INCREMENTAL=0 cargo test -p plymux-modules --lib terminal::content::pressure_tests -- --nocapture` (5 passed). **19 distinct cases passed**, zero ignored or unresolved failures. Cases include 4,107 model views, 4,107 source annotations and 4,107 irrelevant annotations with seven-record turns; 4,103 producer views with 8,206 annotations; and actual Host/process scheduling with three-record turns.

Build: base `e53d80f72a01651e3c0610e82229a7d899e85850` plus verified 06.91 changes, Rust 1.98.1/Linux x86-64 test profile. Source manifest SHA-256 `62319b629391c036ce032412f00e00dc82653a4ae31ad265b0cf70b4225a86e9`; final Host executable SHA-256 `64cd1d87def220f6fa713f5f3527dd8292b8b4efb26a3bdc3617a3b466630610`. [Detailed evidence](doc/06-91-EVIDENCE.md) identifies logs, executable/source hashes, repaired failures and valid reuse of the four direct cases before the final timer/fixture-only changes. Completion inspection matched current source and artifacts to this evidence.

All G06 gates remain pending. 06.81/06.88 retain logical annotation batches/canonical edits; 07.07/07.08, 08.35 and G06.6/G07/G08 own later integration, and G12 owns final installed acceptance. Applicable topic documents, ten capability component records and synchronized E-06/E-23 evidence are updated without promoting broader stages. No tests ran during this recording step.
<!-- /task-completion: 06.91 285462f45099537fbb4fff7f21d740e4060f13a47445fd3143dd5eb6bf3aeafc -->

<a id="todo-06-75"></a>
## 06.75 — Deliver complete resumable discovery and inspection

### Completion recorded 2026-09-09

Canonical task: [06.75](TASKS.md#todo-06-75). Recorded at HEAD `fe01253494078539cb101f567b3d97e72a02bad2`.

<!-- task-completion: 06.75 805acde23ae06a94b079447a2c98df7984d39ec463e7a511979df58389e7b721 -->
Delivered complete retained content/model discovery, direct root and known-ID lookup, full CLI aggregation and picker navigation, complete scoped semantic cuts, and unpartitioned effective configuration inspection. Private files, explicit completion/cancellation/expiry and current-identity checks preserve coherent membership and privacy. Source/semantic presentation now streams admitted record/page scratch and preserves its acknowledged baseline on pressure. Initial discovery capture remains synchronous; full source export retains owner 06.65.

[Focused evidence](doc/06-75-EVIDENCE.md) records 40 distinct passing cases with exact commands, executable hashes, failures/repairs and valid reuse. Native discovery covers 8,205 resources and more than 16,384 objects; model discovery covers 2,203 objects and 1,101 owned views; configuration checks reconstruct all 48 values and 24 schemas above one MiB. Final affected commands were `CARGO_INCREMENTAL=0 cargo test -p plymux-modules --test presentation_subscriptions complete_ -- --nocapture` (2 passed, 1.20s), and the same target with exact filters `source_and_semantic_keep_canonical_text_separate_from_applied_annotations`, `replacement_commit_cancel_expiry_and_independent_receipts`, and `noncoordinate_mode_commit_retires_only_its_stream_receipt`, each followed by `-- --exact --nocapture` (1 passed each, 0.02s/0.24s/0.41s). These verify complete cuts above four MiB under a two-MiB shared preparation budget, exact source/annotation membership, pressure recovery, cancellation and independent receipts.

Installed checks passed: `python3 scripts/discovery-scaling-check.py --prefix '/tmp/plymux-0675 prefix' --output build/06-75/installed-discovery.json` (6 cases, 139.379s: 8,401 objects, 1,031 resources, physical picker, late lookup, root creation, another client and a 5,577,401-byte semantic cut in 227 parts); `python3 scripts/client-rendering-check.py --prefix '/tmp/plymux-0675 prefix' --output build/06-75/installed-presentation-repair.json --case subscriptions` (3 cases, 1.611s, 218 commands, zero skips). The corrected fixture validates each cursor against its own frame receipt before comparing intent; its earlier failed assertion remains recorded separately.

Build: base `fe01253494078539cb101f567b3d97e72a02bad2` plus 06.75 changes, Rust 1.98.1/Linux x86-64 GNU. Hybrid package build/install passed. Final native contract `764073a4718d3bc9d979319e03bcac3dda19e7b3425317fc7070da15d4ec6aa9` matches all 424 source inputs; installed executable SHA-256 `860b028d0d4486a1d871735d6eedfb546ae81ba3bde9f80c41733332a3dec442`. Unchanged discovery evidence retains its earlier contract `65317c758b03707d96118cc077c878cc99d97400fc3b2328b9cca001351d394d`. The linked record identifies installed artifacts, focused binaries and reuse boundaries.

All G06 gates remain pending, including G06.2/G06.5/G06.7, with G12 owning final installed acceptance. Broader clients/selectors remain 06.03/06.05/06.06/06.30, configuration mutation/startup 06.20/06.79, buffers 06.22/06.39, full source export 06.65 and SDK/platform delivery 11.07/12.12–12.15. Topic documents, nine capability component records and E-10/E-24 evidence already reflect this delivery without promoting their broader stages. Only 06.75 is recorded complete; no tests ran during this recording step.
<!-- /task-completion: 06.75 805acde23ae06a94b079447a2c98df7984d39ec463e7a511979df58389e7b721 -->

<a id="todo-06-74"></a>
## 06.74 — Remove fixed hierarchy and pane topology cutoffs

### Completion recorded 2026-09-09

Canonical task: [06.74](TASKS.md#todo-06-74). Recorded at HEAD `1f8331b84046344b25795077ae17b6232d099750`.

<!-- task-completion: 06.74 6573afaa01f63ad9a8e062f747cd639e62d35eb0a296504af7deec4056d2fcd2 -->
Delivered iterative hierarchy/reference/focus/profile traversal, resumable private realization, stack-safe pane/render/JSON consumers and demanded hidden-window initialization beyond the former depth/node/pane/window cutoffs. True cycles, stale input bindings and failed admission reject coherently; profile apply/resume preserve saved selection, warmed occurrence identities and independent clients, including atomic rejection of deleted external references.

[Focused evidence and exact commands](doc/06-74-EVIDENCE.md) record 59 distinct passing cases, including `CARGO_INCREMENTAL=0 cargo test -p plymux-core --test hierarchy_scaling -- --nocapture` (5), `CARGO_INCREMENTAL=0 cargo test -p plymux-core --test profile_hidden_windows -- --nocapture` (2), and the exact small-stack pane-order/public-layout export regressions. Before-repair failures and the affected reruns are retained; unchanged results are reused.

Build/result: source base `1f8331b84046344b25795077ae17b6232d099750` plus 06.74, Linux x86-64 GNU/Rust 1.98.1, hybrid contract `44d2d12b590f10f4478267cb8910c851ca8f2ad4c0694cb59a386269f548a7f5`. `python3 scripts/plymux-package.py build --output build/06-74/package --plugin-mode hybrid` and `python3 scripts/plymux-package.py install --image build/06-74/package/image --prefix '/tmp/plymux-0674 prefix'` passed. `python3 scripts/hierarchy-scaling-check.py --prefix '/tmp/plymux-0674 prefix' --output build/06-74/installed-hierarchy.json` passed five cases, zero skips, 10.180 s/4,594 commands: 165-level ancestry, 137/138 panes, 300 hidden windows retaining 304 occurrences through profile application and reaching 306 only on demand, exactly-once input on the original PTY, independent clients and release preserving all 437 resources. Completion inspection matched 44 task source/check hashes, 430 native inputs, 486 package inputs and 194 installed files.

All G06 gates remain pending; G06.2/G06.7 and applicable G06.3/G06.4 intersections reuse this evidence. Group 09/09.32 owns durable capture and remaining aggregate persistence limits; G12 owns final installed-product acceptance. Topic, capability and epic component records reflect this delivery without closing broader scopes. No tests ran during this recording step.
<!-- /task-completion: 06.74 6573afaa01f63ad9a8e062f747cd639e62d35eb0a296504af7deec4056d2fcd2 -->

<a id="todo-06-88"></a>
## 06.88 — Construct complete canonical source edits across bounded preparation

### Completion recorded 2026-09-09

Canonical task: [06.88](TASKS.md#todo-06-88). Recorded at HEAD `e0e1aa662591935e8e2c3c4614e41202be97b6d0`.

<!-- task-completion: 06.88 a3474b491966a70b3b2406f2f3787730b6c7aa06c537d8c35265467b032e4410 -->
Delivered complete canonical append-span, append and replacement through detached admitted preparation and one validated publication. Synchronous edits, batches and terminal collectors share the builder; native SDK authors use the same API. Exact UTF-8, styles, assets, producer metadata and grapheme/Tab semantics survive the former 64-MiB, 65,536-run and 1,048,576-Unicode-unit ceilings. Cancellation, stale/foreign/incomplete commit and staging/final-root pressure preserve the prior revision and release candidates; shared asset/Tab pins retain correct ownership and accounting.

[Focused evidence and API handoff](doc/06-88-EVIDENCE.md) records **31 distinct passing cases**. All commands used `CARGO_INCREMENTAL=0`: `cargo test -p plymux-core --test source_construction -- --nocapture` (7 passed); `cargo test -p plymux-core --lib source::content::tests -- --nocapture` (10 passed); `cargo test -p plymux-core --test source --test source_batch -- --nocapture` (7 + 4 passed); `cargo test -p plymux-terminal --test history_construction -- --nocapture` (2 passed); `cargo test -p plymux-modules --test terminal_provider production_content_binds_pty_views_source_annotations_input_and_capture -- --exact --nocapture` (1 passed). The affected `cargo test -p plymux-core --test source_construction large_asset_lists_and_captured_tab_payload_remain_complete_authored_units -- --exact --nocapture` rerun passed after the final shared-payload refinement. The original three boundary failures and corrected terminal fixtures remain recorded; no unresolved failure or skipped required case is counted as passing.

Build/result: `e0e1aa662591935e8e2c3c4614e41202be97b6d0` plus 06.88 changes, Rust 1.98.1 (`48a229cea`), Linux x86-64 GNU, Cargo dev/test. Completion inspection matched all nine recorded final source hashes, ten log hashes and six current test artifacts in `build/06-88/identity.json`. The real PTY case verifies existing source, independent review, annotation, export, input and retained-capture consumers. Topic records, ten capability components and synchronized E-06/E-19 evidence retain their broader pending statuses.

06.81 owns logical retained ranges; 06.65 full export, 07.07/07.08 annotation policy, 08.35 protected review and 09.32 durable capture remain explicit later owners. G06.5/G06.6/G06.7, G07.2/G07.4 and final G12 acceptance remain pending. No extra tests ran during completion recording.
<!-- /task-completion: 06.88 a3474b491966a70b3b2406f2f3787730b6c7aa06c537d8c35265467b032e4410 -->

<a id="todo-06-81"></a>
## 06.81 — Retain large logical source and annotation ranges across bounded chunks

### Completion recorded 2026-09-09

Canonical task: [06.81](TASKS.md#todo-06-81). Recorded at HEAD `b7e1f069127e8f1e5e2f59968068b8ab50d2992e`.

<!-- task-completion: 06.81 f8c9b52aba19055e1ea5a89058280853c7cc239ef7b16ce484708339025498b5 -->
Delivered complete logical retained ranges and annotation results across bounded UTF-8 backing chunks, preserving source/revision/range and annotation/causal identity without mandatory contiguous materialization. Native and ordinary authoring, worker results, lazy inline/overlay rendering and canonical-provider retention share admitted ownership. Cancellation, release-driven retry, overwrite/retirement and coherent replacement preserve existing data. Configurable aggregate pin, binding and pending-preparation policies replace per-range and whole-batch cutoffs; provider/interaction adapters retain actual stale, unavailable, boundary and resource failure causes.

Incremental annotation preparation accepts more than 4,096 updates and dependencies, followed by one revalidated publication. Completion review reproduced incorrect `SourceOverflow` after a target was removed or shortened between preparation turns. The repair moves final live accounting behind commit-time target revalidation, preserving the actual missing/stale error, current bindings and pending-charge cleanup.

[Detailed focused evidence, exact commands and repaired failures](doc/06-81-EVIDENCE.md) records **33 distinct passing cases: 16 core, 6 native and 11 ordinary/provider**, counting affected reruns once. Every Cargo command below used `CARGO_INCREMENTAL=0`:

- `cargo test -p plymux-core --test source_ranges -- --nocapture` (4 passed), then the added `default_provider_pin_coalesces_tiny_utf8_slices_into_complete_bounded_chunks` case on that target with `-- --exact --nocapture` (1 passed).
- `cargo test -p plymux-core --test annotation_preparation -- --nocapture` (final 6 passed, 0.06 s) and `cargo test -p plymux-core --test source_annotation_contracts batch_ -- --nocapture` (final 3 passed, 0.00 s) revalidated the inter-turn repair.
- `cargo test -p plymux-core --test source_annotation_contracts detached_pins_obey_byte_and_empty_interest_limits_and_outlive_model -- --exact --nocapture` and the same command with `source_borrows_and_owned_pins_preserve_identity_and_release_last_interest` (1 passed each).
- `cargo test -p plymux-native --lib retained_large_annotations_project_chunked_text_without_materialization -- --nocapture` (1 passed, 0.02 s); `cargo test -p plymux-native --lib source_events::tests -- --nocapture` (final 5 passed, 0.02 s).
- `cargo test -p plymux-modules --test source_annotation_ranges --test source_annotation_events --test source_annotation_publication -- --nocapture` (10 passed); `cargo test -p plymux-modules --test source_annotation_ranges -- --nocapture` revalidated both affected cases after final result-target validation.
- `cargo test -p plymux-modules --test terminal_provider complete_canonical_range_survives_pin_pressure_overwrite_and_retirement -- --exact --nocapture` (1 passed, 4.92 s, 3 unrelated cases filtered).

Checks retain exact 400,008-byte ordinary buffers, 350,005-byte worker input and 280,019-byte output; native retention/projection crosses 32-KiB backing boundaries without flattening. An actual PTY retains 264,013 bytes through real pin-interest pressure, release/retry, overwrite, retirement and producer teardown. Earlier failed product/fixture runs remain documented and are not counted as passes. Build/result: source base `b7e1f069127e8f1e5e2f59968068b8ab50d2992e` plus verified 06.81 changes, Linux x86-64 GNU, Rust 1.98.1 (`48a229cea`), Cargo 1.98.1 dev/test. Completion inspection matched all 21 current source/test hashes in `build/06-81/source-sha256.txt` and the passing logs. Recorded task/ledger/link/manifest checks passed; no tests ran during this recording step.

Authoritative topic documents, 19 capability component records and synchronized E-06/E-23 evidence already reflect this delivery without promoting broader stages. Later integration remains with 07.07/07.08 (annotation policy), 08.35 (protected review), 06.63 (dirty drafts), 09.19 (durability) and 06.65 (full export); 06.73 retains its completed presentation evidence. G06/G07/G08 and final G12 acceptance remain pending. Only 06.81 is recorded complete.
<!-- /task-completion: 06.81 f8c9b52aba19055e1ea5a89058280853c7cc239ef7b16ce484708339025498b5 -->

<a id="todo-06-78"></a>
## 06.78 — Support OS-admissible launch arguments and environment

### Completion recorded 2026-09-09

Canonical task: [06.78](TASKS.md#todo-06-78). Recorded at HEAD `1c70b5986814c6d1d12d1f48c35005188a4cef21`.

<!-- task-completion: 06.78 55b10a67498ad682d570fa1696afbd8823d585248c248178452647c590a69788 -->
Delivered complete literal launch arguments and policy-selected Unix environment bytes through the shared resolver/runtime, direct installed utility and ordinary command documents. Removed the 64-KiB/4,096-string guards, filtered captured context before final payload accounting, and advertised compatible `environment_v1` byte entries. Aggregate preparation/retained-record policies account actual recipes, copies and receipts; fallible bounded preparation, cancellation and explicit release preserve process ownership and exactly-once live retry identities. Actual OS `E2BIG`, NUL/key/conflict validation and secret redaction remain intact. Provider preparations and restart receipts use the same admission and release mechanisms.

[Exact commands, behavior, corrections and build identities](doc/06-78-EVIDENCE.md) record **23 passing focused Rust cases and six passing installed cases**, with no skips. All Cargo commands used `CARGO_INCREMENTAL=0`:

- `cargo test -p plymux-native --lib launch::tests -- --nocapture` — seven passed.
- `cargo test -p plymux-native --lib large_literal_launch_preserves_many_arguments_and_selected_os_environment -- --nocapture` — one passed.
- `cargo test -p plymux-native --lib actual_exec_e2big_is_retained_without_child_or_retry_effects -- --nocapture` — one passed.
- `cargo test -p plymux-native --lib launch_storage_pressure_and_queued_cancel_preserve_receipts_and_sibling_progress -- --nocapture` — one passed.
- `cargo test -p plymux-native --lib process::retention_tests -- --nocapture` — one passed.
- `cargo test -p plymux-native --lib process::retirement_tests -- --nocapture` — three passed, including expected caught worker panic.
- `cargo test -p plymux-native --lib launch_wire_tests -- --nocapture` — three passed.
- `cargo test -p plymux-modules --test terminal_lifecycle drained_exit_restart_and_replacement_keep_explicit_source_and_process_identities -- --exact --nocapture` — one passed.
- `cargo test -p plymux-modules --lib terminal::content::pressure_tests -- --nocapture` — five passed.

`python3 scripts/plymux-package.py build --output build/06-78/package --plugin-mode hybrid` and `python3 scripts/plymux-package.py install --image build/06-78/package/image --prefix '/tmp/plymux-0678 prefix'` passed. `python3 scripts/launch-scaling-check.py --prefix '/tmp/plymux-0678 prefix' --output build/06-78/installed-launch.json` passed six cases in 5.652 s: exact 5,006-argument/120,105-byte payloads, binary selected environment and large omitted context, complete upload cancellation, actual exec overflow, NUL rejection, running-child cancellation/reaping and sibling progress. Child-received values were compared exactly; retries retain one receipt without repeated effects. Initial zero-match test filters, disk-full linker failure and corrected upload-cancellation fixture are recorded separately and excluded from passing results.

Build/result: base `1c70b5986814c6d1d12d1f48c35005188a4cef21` plus 06.78, Rust 1.98.1/Linux x86-64 GNU; hybrid contract `80f08dba6399cbed0635d9735bc88a138bb336efb74edf848dc7608aedde92ee`. Installed manifest SHA-256 `6fdb89bfb4a1d322fcef25ff60d4b4f8a080cafe86488259a499ecffa8a06d06`; installed result SHA-256 `c65bd1ab6a1caff2538464059379abae587ce9925b8955428ccc1a8099a2dae9`. Completion inspection matched all 438 native inputs, 199 installed files and 15 task source/check hashes; earlier package integrity matched 494 inputs. Exact logs and identities remain under ignored `build/06-78/`.

[Launch](crates/plymux-native/LAUNCH.md), [process](crates/plymux-native/PROCESS.md), [resource/runtime contracts](doc/RESOURCE-LIMITS.md#launch), five capability components and E-10/E-19 evidence mirrors are updated, with broader stages unchanged. G06.5/G06.6 and final G12 acceptance remain pending; 06.47/06.66 own later cooperating-shell/job integration, 06.76 population admission and 06.20 broader live configuration. Only 06.78 is recorded complete. No extra tests ran during this recording step.
<!-- /task-completion: 06.78 55b10a67498ad682d570fa1696afbd8823d585248c248178452647c590a69788 -->

<a id="todo-06-76"></a>
## 06.76 — Replace fixed runtime populations with resource-based admission

### Completion recorded 2026-09-09

Canonical task: [06.76](TASKS.md#todo-06-76). Recorded at HEAD `2ba834922a2fcbb61988a2250843a600db29db02`.

<!-- task-completion: 06.76 415d420b4f1020042d13cc2f77ce559eb72f819ab0139a3af622cccb9497d64f -->
Delivered live resource admission for processes, shared descriptors, I/O, connections, roots, subscriptions, auxiliary surfaces and retained creation/launch/job receipts. Ordinary controls expose effective policy, provenance and use; quota changes require no recompilation. Queued launches reserve resources before effects independently of worker concurrency. Authenticated leased recovery supports inspection, cleanup, release/retry and shutdown under saturation. Private successful creation receipts retire; pending/failed/uncertain requests retain their retry fences and full paged diagnostics. Cache-pressure job inspection preserves effect uncertainty instead of inventing a committed publication.

[Focused evidence and exact commands](doc/06-76-EVIDENCE.md) record **28 distinct passing Rust cases and eight passing installed cases**, with failures/repairs and valid reuse scopes explicit:

- Native `runtime_capacity_`: 11 passed; `client_services::jobs::tests::`: final seven passed (1.32 s), refreshing six prior cases and overlapping one capacity case. Final command: `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo test --offline --locked -p plymux-native --lib client_services::jobs::tests:: -- --test-threads=1`.
- Module `creation_receipts`: five passed; module `client_services resource_policy`: two passed; terminal preparation capacity: one passed; core `client_state resource_policy_`: three passed. Checks exceed the former live populations and 256 cumulative creations, verify complete independent I/O, shared shell/child descriptor admission, safe cleanup and exact effects under small quotas.
- `python3 scripts/runtime-capacity-check.py --prefix '/tmp/plymux-0676 prefix' --output build/06-76/installed-capacity.json`: five passed (6.511 s), including 70 clients, 20 roots, quota denial/release/retry and management recovery.
- `python3 scripts/runtime-fd-recovery-check.py --prefix '/tmp/plymux-0676 prefix' --output build/06-76/installed-fd-recovery.json`: three passed (4.014 s), with real server `RLIMIT_NOFILE=64`, 47 ordinary clients plus three recovery leases, prompt busy denial and restored admission after release.

Build/source: base `2ba834922a2fcbb61988a2250843a600db29db02` plus scoped 06.76 changes, Rust 1.98.1/Linux x86-64 GNU. The final job repair executable SHA-256 is `03c272302bf3f3cb2142138fefe024b896964459d765e898354d5a508d37ee6b`; `build/06-76/job-effects-repair-identities.json` matches current sources, executable and log. Installed capacity contract `421079e123e4b44fdf610c3f2bec89e5dfc34c5b40491007c059cb1b7ebd4477` and preceding FD contract `cfc386ed0dee27f25ca0e8bfad0597f5e86275ed740f4535073798d36d108fac` retain the unchanged scopes stated in the evidence; they precede the final job-effect metadata repair verified by the seven focused cases.

Topic contracts, 30 capability components and E-04/E-10 evidence mirrors are updated without promoting their broader stages. G06.5/G06.6 and other Group 06 gates remain pending; 06.20/06.24 own later control/cleanup integration, 09.29 process-owner integration and G12 final installed acceptance. Only 06.76 is recorded complete. No extra tests ran during this recording step.
<!-- /task-completion: 06.76 415d420b4f1020042d13cc2f77ce559eb72f819ab0139a3af622cccb9497d64f -->

<a id="todo-06-79"></a>
## 06.79 — Scale configuration and plugin catalogs beyond fixed startup quotas

### Completion recorded 2026-09-09

Canonical task: [06.79](TASKS.md#todo-06-79). Recorded at HEAD `f96ac2619d5f7bda62494540b07fba4140a3db66`.

<!-- task-completion: 06.79 acc8abab1e4a3fa7be0daf57c13d166e185f215b8b800db6f5291dca223d852f -->
- Delivered complete admitted configuration and native catalogs: iterative canonical includes, incremental parsing, exact precedence/provenance, full schema/conflict validation and atomic failed-preparation rollback. Cold declarations remain separate from active factories; concrete static gateways and complete static-then-dynamic results are preserved. Live subscription/provider charges release, and rich cursor bindings survive profile/reset operations with revisioned inspection and explicit pressure recovery. Startup policy is inspectable through `configuration.resources`, including the repaired zero/unlimited catalog path.
- Focused evidence: **43 distinct Rust cases passed**, with affected reruns counted once. `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo test --offline --locked -p plymux-native --lib config_capacity_ -- --test-threads=1 --nocapture` passed eight cases; the same native command with `config::tests::` passed seven and `catalog_scaling_` passed five. Fourteen ordering cases, three query/panic/membership cases, two `plymux-core --test cursor_context` cases, two `plymux-modules --test cursor_policy_capacity` cases and one discovery case also passed. The final exact regression, `target/debug/deps/plymux_native-fd2b8b3fb70a603d events::tests::catalog_scaling_unlimited_metadata_preserves_order_and_finite_admission --exact --test-threads=1 --nocapture`, passed one case. [Complete command vectors, results, failures/repairs and reuse scope](doc/06-79-EVIDENCE.md) include 5,001 declarations, 1,300 exact bindings, 5,018 schemas, depth120, 151 files under live scratch admission, 70 compiled/two active modules, 4,201 slots, 16,420 ordered answers and 300 cursor bindings. The initial zero-match exact filter is not counted as behavioral verification.
- Build/result: base `f96ac2619d5f7bda62494540b07fba4140a3db66` plus 06.79, Rust 1.98.1, Linux x86-64 GNU. The repaired static SDK/modules build (`CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo build --offline --locked -p plymux-modules --lib`) and three development entrypoint compilations passed. `python3 scripts/config-startup-check.py --bin-dir build/06-79/unlimited-repair/development-prefix/libexec/plymux --output build/06-79/unlimited-repair/development-startup.json` passed ten groups: nine actual runtime groups and one containing twelve mocked launcher checks. Both bounded and unlimited startup preserve all 90 input files and winning provenance; live servers report exact policy/use and stop with exit zero. Result SHA-256: `3710e7850b56343547838b8195dd517181694915c08e16503d29b1e756f2e700`. Completion inspection matched 39 source/check identities with three repair replacements and the recorded native/SDK/entrypoint/result hashes. Earlier hybrid metadata checks and the 300-handler emitter check retain their explicit scope; no installed acceptance is claimed.

[Topic, capability and epic records](doc/VALIDATION.md#validation-06-79) already reflect the delivered component, including the unlimited-policy repair, without advancing broader stages. 06.20/06.46/08.41/11.07 own later live configuration, compiled product, editing and SDK integration; 09.32 owns durable profile encoding. G06/G08/G11 and final G12 remain pending. Only 06.79 is recorded complete here; no tests ran during this recording step.
<!-- /task-completion: 06.79 acc8abab1e4a3fa7be0daf57c13d166e185f215b8b800db6f5291dca223d852f -->

<a id="todo-06-03"></a>
## 06.03 — Implement view frames and bounded resynchronization

### Completion recorded 2026-09-09

Canonical task: [06.03](TASKS.md#todo-06-03). Recorded at HEAD `119c667bc4f62eba415b6124da888d2533b0e0de`.

<!-- task-completion: 06.03 01f29fae45ef22acf9a909dfa0ca82c6c576101c4380afadfef5dbb0bddc12be -->
- Delivered complete server/local regional presentation with nested revision and hit metadata, precise leaf/terminal damage, authored rendition and focused cursor semantics. Deltas name a complete acknowledged baseline; stale or interrupted coverage triggers complete regional replacement. Pending replay precedes composition, coalesces obsolete source revisions and preserves independent peer progress. Physical output drains before ACK, stale input is rejected, and ACK/cancel/close release live presentation ownership without stopping producers or losing authoritative history/effects. The [implementation and focused evidence](doc/06-03-EVIDENCE.md) and [regional protocol](crates/plymux-native/REGIONAL-PRESENTATION.md) describe the complete path.
- Removed remaining legacy item and single-packet hierarchy restrictions from regional capture. Negotiated immutable metadata, glyph and provenance continuations preserve exact contents beyond individual packet budgets. Actual connection working-byte admission preserves previous receipts on pressure; cumulative successful work releases admission. Complete iterative `render-input` decoding accepts input beyond the old nesting/4-MiB ceiling, with fallible allocation and an optional launcher-forwarded `PLYMUX_RENDER_INPUT_BYTES` policy that refuses explicitly before output. Source/history semantics remain independent of the disposable damage cache and presentation budgets.
- **Focused Rust evidence:** 37 distinct tests passed across the recorded source-equivalent builds, with no ignored cases. Exact commands, logs, previous failures and reuse boundaries are in the linked evidence. The final boundary commands were `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo test --offline --locked -p plymux-native --lib regional_frame_ -- --nocapture` (2 passed, 4.78s), the same command with filter `regional_metadata_` (5 passed, 25.51s), and filter `client_services::regions::glyph_tests::` (4 passed, 0.79s). Direct native-binary reruns of `ordinary_client::regions::glyph_tests::`, `ordinary_client::regions::damage_tests::`, and `ordinary_discovery_regional_spans_expose_negotiation_and_bounded_read_schemas`, each with `--nocapture`, passed 6, 2 and 1 cases. Valid earlier focused damage/provider, endpoint progress/framing, terminal journal and physical receipt results are reused. Cases include 1,054 real hierarchy occurrences, all forty overlapping source versions, 66,049 cells across 771 tiles, exact long text/provenance across epochs, pressure/retry, stale rejection and cleanup.
- **Runnable development evidence:** `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo build --offline --locked -p plymux-modules --lib`, `python3 build/06-03/compile-development-entrypoints.py` and `python3 build/06-03/stage-development-assets.py` passed. `python3 scripts/frame-delivery-check.py --prefix build/06-03/development-prefix --output build/06-03/frame-delivery-runtime-metadata.json --mode both --case baseline` passed eight groups in 9.990s. The same invocation with output `build/06-03/terminal-damage-runtime-metadata.json` and case `terminal-damage` passed two groups in 3.929s. Output `build/06-03/hierarchy-metadata-runtime.json` and case `hierarchy-metadata` passed two groups in 8.718s on the final stdio/launcher build. These verify actual PTY rendition/cursor/palette updates, stalled-reader recovery, peer progress, release to zero, 196-node local rendering across 35 metadata packets, explicit stdin policy refusal/retry, and exact rendering of a 4,194,307-byte glyph. No case was skipped. This is a runnable development fixture, not installed-package or group-gate acceptance.
- **Build/result identity:** base `119c667bc4f62eba415b6124da888d2533b0e0de` plus the scoped changes, Linux x86-64, Rust `1.98.1 (48a229cea 2026-09-01)`. Final native test binary SHA-256 `96516746d2322c91dcf71525b9039284e7e14f7c32f5e614a40e9249a11b1258`; the metadata run used `5ee8214302b69e1d45b46ecf60e2e8e507ba7308fcff395c60bfc558d93ac9ab` before test-fixture-only changes. Final development client SHA-256 `198578f607a6c95954dfdc6d57b6212e980f92fcea0b21dfd509273f18476805`, host `11d9ab1ccb72a4d17bdd4863bbe1c6d5209b77f5c234e5adfc29e5f517aae124`, runner `70141974ae5a7d645f0b8617aa9f2fd7fced334d0d2b71c96b6d54be21b3595d`. Completion inspection matched all 116 checked source/log/binary hashes in `build/06-03/identities.json`. Earlier runtime reports retain their actual pre-stdio build identities; the later stdio change is verified by the final real-entrypoint reproducer. Interrupted setup and repaired failures remain documented, not counted as passes.

Applicable topic, capability and synchronized epic records carry component evidence; broader stages and E-10 remain in progress. G06.2/G06.3/G06.6/G06.7 and G12.5 remain pending. 06.18/06.21 own protocol/control/output integration, 11.07 packaged SDK integration, and 12.12–12.15 native clients/SSH parity. No group suite or additional test ran during completion recording. Earlier evidence is preserved; only this task is being completed.
<!-- /task-completion: 06.03 01f29fae45ef22acf9a909dfa0ca82c6c576101c4380afadfef5dbb0bddc12be -->

<a id="todo-06-04"></a>
## 06.04 — Implement public view-aware input

### Completion recorded 2026-09-09

Canonical task: [06.04](TASKS.md#todo-06-04). Recorded at HEAD `32851bf778062694f37ab28255cfc32e3b3e47b1`.

<!-- task-completion: 06.04 fe7132efe3a9b75625c5f9b1d3d023ddde807d2255620d002bae148039736f2a -->
Delivered public `view.input` for key, streamed paste, mouse, focus, local terminal review and explicitly targeted registered commands. Current focus/content binding and acknowledged frame provenance guard new actions; nested/decorated mapping preserves provider coordinates or rejects stale/unmapped points. Shared structural edits and private presentation changes retain their native authority. Physical TTY mouse/focus reporting works for ordinary single-pane/attach views as well as pane roots.

Exact root-serial retries return the original success or possible-effect error without repeating commands or input. Final receipts survive commands that retire their own initiating view, remain private to the original connection, and release through `view.input.ack` after complete observation. ACK preserves live serial, Prefix, paste and cancellation state. Partial Prefix/cancellation failures preserve accepted effects, remaining cleanup and exact retry authority. Backpressure retains the original unaccepted event and pauses successors; obsolete leases cannot detach replacement producers.

Resource boundaries preserve complete operations: command arguments/results use document continuation beyond packets; paste streams reusable chunks; point validation uses representation-derived row scratch instead of a whole-view area ceiling. Live enrollment follows actual allocation with optional explicit view policy. Queue drain, document release, receipt ACK, view closure and disconnect reclaim their respective live charges. Inspection exposes outstanding receipt counts and serialized bytes. Focused cases include 513 views, complete 80,000-byte command arguments/results, refused paste uploads with retained progress, and eight close/open/ACK cycles returning receipt and root admission to zero while an independent peer and producer remain alive.

[Detailed focused evidence, exact commands, repaired failures and build identities](doc/06-04-EVIDENCE.md) records **19 distinct passing Rust cases** and **eight passing development-runtime groups**, with no group suite or gate run. The latest repair used:

- `PATH=/mnt/plymux/build/06-04/linker:$PATH CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo test --offline --locked -p plymux-native --lib public_input_ack_ -- --nocapture`: three passed, zero failed, 0.01 s; compile/link 39.63 s.
- `target/debug/deps/plymux_native-fd2b8b3fb70a603d client_services::input_events::tests::public_input_exact_retries_conflicts_and_stale_frame_preserve_once_only_effects --exact --nocapture`: one passed, zero failed.
- `target/debug/deps/plymux_native-fd2b8b3fb70a603d client_services::input_events::tests::public_input_cancel_failure_preserves_guard_progress_and_remaining_leases --exact --nocapture`: one passed, zero failed. These two affected reruns are not counted twice.
- `python3 scripts/view-input-check.py --prefix build/06-04/development-prefix --output build/06-04/semantic-input.json --mode both --case semantic`: six groups passed, zero skips, 9.727 s; exactly 451 application bytes per rendering mode.
- `python3 scripts/view-input-check.py --prefix build/06-04/development-prefix --output build/06-04/physical-input-acknowledged.json --mode both --case physical`: two groups passed, zero skips, 10.773 s; exactly 54 application bytes per mode, terminal state restored and producer identities preserved.

Build/result identity: base `32851bf778062694f37ab28255cfc32e3b3e47b1` plus scoped working changes, Linux x86-64/Rust 1.98.1. Final native test executable SHA-256 is `7c7fd1e74e606cb5d01a0cad3f2abf5f0cb76764ce1d487715c4843d7e306004`; `build/06-04/input-ack-identity.json` records its four source hashes, commands and results. Completion inspection matched all 20 final scoped source hashes and this executable to the recorded evidence. Earlier runtime results retain their preceding development-build scope, whose executable hashes still match; they are not claimed as runs of the later receipt/cancellation repair or installed-package acceptance. The staged development fixture includes three runnable entrypoints and 22 runtime/assets files. Earlier compile, disk/link and fixture failures remain documented rather than counted as passes.

[Public protocol](doc/CLIENT-PROTOCOL.md#public-view-input-categories), [input contract](crates/plymux-native/TERMINAL-INPUT.md), [capability records](doc/CAPABILITY-LEDGER.md) and mirrored E-10 evidence are updated. The recorded capability inspector reports 742 rows, 13 crosswalks and zero errors, without acceptance execution; static source/artifact, links, epic mirror and documentation-manifest checks pass. The completion inspection corrected one mapping-test description that had overstated its overlay fixture and updated its manifest hash.

All Group 06 gates remain pending, particularly G06.4/G06.6/G06.7; G12 owns final installed-product acceptance. Concrete later integration owners remain 06.18/06.21 for protocol/physical lifecycle, 06.30/06.33 for interaction/prompt, 06.55/06.56 for contextual routing/drafts, 06.22/06.63 for buffers and Group 08 for full review/editing. E-10 and broader capability stages remain open. Only 06.04 is recorded complete; earlier evidence and unrelated changes are preserved. No tests ran during this tracker-recording step.
<!-- /task-completion: 06.04 fe7132efe3a9b75625c5f9b1d3d023ddde807d2255620d002bae148039736f2a -->

<a id="todo-06-06"></a>
## 06.06 — Build the ordinary terminal client

### Completion recorded 2026-09-09

Canonical task: [06.06](TASKS.md#todo-06-06). Recorded at HEAD `775e65c129a0619fbbefb4bb33d8f795d396ca07`.

<!-- task-completion: 06.06 bb5474e6e77b01a11334bee42d83b0304047e706b3440f50b11ff3dec923945a -->
Verified implementation on source base `775e65c129a0619fbbefb4bb33d8f795d396ca07` plus the scoped working changes, Linux x86-64, Rust `1.98.1 (48a229cea 2026-09-01)`. [Detailed component evidence](doc/06-06-EVIDENCE.md) preserves exact commands, successive build identities, original failures, repairs and passing affected checks. G05.1–G05.4, 04.06, 04.07, 06.03, 06.04 and 06.49 supply the verified prerequisites; this task has no joint-work members.

The ordinary terminal client drives the physical backend from public composed frames and sends public semantic input. Startup, capability reduction, differential/scroll output, decoder deadlines, resize, partial writes, shutdown, complete decoration/cursor intent and resets share the existing backend. Dense latest-desired replacement uses actual completed output as its baseline: unsent drawing can be replaced, while started encoder units and independent controls finish first. Regional output retains each received tile through private whole-glyph fragments and acknowledges it only after its complete physical delivery. Last-output state stays local and disposable; producer ownership and actual hierarchy remain on the server.

Display refusal preserves held/undecoded input, drafts, original paste leases and frozen destinations; automatic retry resumes after capacity returns without requiring resize or discarding input. Live input charges release on consumption. Complete glyphs and hyperlink URIs stream across output work quanta and private scratch budgets. Stale or uncertain requests are reported without replay or retargeting. Paste receipts distinguish acknowledged start effects, accepted payload, uncertain current chunks and proven unaccepted bytes; failed cancellation preserves both errors and exact already-read input. Completion/quarantine releases counters so later operations cannot inherit cumulative history. Physical CLI diagnostics preserve these receipts on stderr without requiring JSON mode.

Restoration renews its 500-ms idle observation after positive writes, allowing long progressing admitted output to complete before resets and termios/descriptor restoration. Actual inactivity returns explicit partial resource/written/pending/state details. The owned terminal retains pending output for continuation; actual exit cleanup does not claim blocked escape output completed. A primary input error retains a nested restoration failure and its original receipt.

Focused verification reuses valid recorded scopes: **22 distinct Rust cases and one rebuilt ordinary client/host PTY case**, with no remaining failed or skipped required case. Cargo commands used `PATH=/mnt/plymux/build/06-04/linker:$PATH CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1`; the existing linker wrapper strips debug data. Representative exact commands and final affected results:

| Command | Recorded result |
| --- | --- |
| `cargo test --offline --locked -p plymux-terminal --test physical_output latest_dense_ -- --nocapture` | Five pass, 0.01 s: unsent/partial supersession, long glyph, independent controls, deferred refusal/recovery, exact long URI across 512-byte scratch and released retained text. |
| `cargo test --offline --locked -p plymux-native --lib ordinary_client::tty::recovery_tests -- --nocapture` | Three pass, 1.02 s on the receipt-repair build: real-PTY presentation refusal/retry, interruption and uncertain PasteData with failed cancellation. Original paste/input and exact effect receipts survive. |
| `cargo test --offline --locked -p plymux-native --lib ordinary_tty_restoration_ -- --nocapture` | Two pass, 0.79 s after a warning-free 42.15 s build. Exact 60,024-byte URI through 512-byte scratch; progressing restoration exceeds the former total deadline; actual stall reports its state then the same terminal resumes. Ordered resets, text release, termios and descriptor flags pass. |
| `build/06-06/plymux-diagnostics-tests diagnostics_tests::physical_interruption_prints_complete_escaped_receipt_without_json_mode --exact --nocapture` | One pass, 0.023 s: five receipt classes in physical stderr and explicit JSON stdout modes preserve exact 8-KiB input, causes, admission and counts. |
| `build/06-06/plymux-diagnostics-tests diagnostics_tests::physical_restoration_failures_preserve_primary_and_nested_diagnostics --exact --nocapture` | One pass, 0.003 s: direct and nested physical restoration failures retain all diagnostics without replacing original input effects. |
| `cargo build --offline --locked -p plymux-modules --lib`; `python3 build/06-06/compile-development-entrypoints.py`; `python3 build/06-06/stage-development-assets.py` | Final libraries pass in 22.66 s, all three entrypoints link and 22 development files stage. Three pre-existing library warnings and four diagnostic-build unused-code warnings remain recorded. |
| `python3 scripts/ordinary-output-check.py --prefix build/06-06/development-prefix --output build/06-06/ordinary-output.json` | Pass, no skips, 6.443 s: actual kernel backpressure and A/B/C supersession preserve all 2,400 cells, final cursor, exactly 195 application input bytes, producer identity and terminal restoration across 140,957 output bytes. |

The detailed record includes the remaining exact differential-cache, 80-stall/15,440-byte admission-release, emergency-detach, private tile/receipt, buffer preservation, prompt rollback, paste aggregate-effect, quarantine and 70,000-byte lifecycle commands. Superseded reports and fixture/compiler failures are preserved at their original scope; only repaired passing results count. Final result logs and append-only source/artifact identities are under `build/06-06/`, with earlier overwritten reports archived there.

Final SHA-256 identities:

- Native test executable: `3aea39541ec1c4d45dcec6ca2c0d8e610cb84baf408919221f1cd0c63797bfc0`.
- CLI diagnostic executable: `c9232b3f68293b8540b9e6f9cc8422d2e22b2b53371c3ecdbe18357fbd5f6bfd`.
- Ordinary development client: `ac49abf306c2e8a46c6f2a474f43b69954947548ab9e1b237ce2be4f053f7ef9`.
- Development manifest: `e90b0b9fd247214f7a5568960e1d35ed8abf8521259f3691076f91b38f6360fe`.
- Expected/actual application input: `ad7ebc5adea45fc01f5fd8c03f6210449109244d22092a791eb5af59cbc8df95`.

The preceding completion inspection matched 12 current source identities, nine artifacts, all 22 staged files and the passing runtime's artifact hashes. Recorded static review passed capability inspection (742 rows, 13 crosswalks, zero errors), local links, epic consistency, unchanged broader capability stages, Python syntax, whitespace and the 93-file documentation manifest. [Client protocol](doc/CLIENT-PROTOCOL.md), [physical contract](crates/plymux-terminal/PHYSICAL.md), [capability ledger](doc/CAPABILITY-LEDGER.md), machine capability records, E-10 human/machine records and [validation record](doc/VALIDATION.md) already describe this verified component delivery.

All G06 gates remain open. 06.18 owns complete connection/stream obligations, 06.21 broader physical lifecycle integration, and 06.25 complete terminal effects. G06.2/G06.3/G06.5/G06.6/G06.7 own combined integration after Group 06 implementation finishes; 11.07 and 12.12–12.15 retain SDK/native/SSH integration, and G12 owns final installed-product acceptance. Development artifacts do not establish package acceptance. E-10 and broader capability stages remain in progress. Only 06.06 is recorded complete; no extra tests or commit ran during this tracker-recording step.
<!-- /task-completion: 06.06 bb5474e6e77b01a11334bee42d83b0304047e706b3440f50b11ff3dec923945a -->

<a id="todo-06-07"></a>
## 06.07 — Implement connection/view/profile lifecycle

### Completion recorded 2026-09-09

Canonical task: [06.07](TASKS.md#todo-06-07). Recorded at HEAD `f96bad8ac95651caca4fa96542305e434b63b2a1`.

<!-- task-completion: 06.07 6a2572c57c5287f3fca6bf9c80ce2c83436256f4e4676f8ca45f6e47edaf7339 -->
Implemented ordinary logical-client retention and exclusive live reconnect through
`client.identity`, `client.retain`, `client.resume`, `client.release` and detach.
Private preferences/buffers survive retained disconnect; empty transient owners
and live view admission are reclaimed. Credential files are privately published
and synced before retention, preserve existing paths, and pin server namespace
and incarnation. Failed setup reports confirmed/refused/unknown binding and
available-file state with aggregate effects and preserved input/output recovery
receipts on physical stderr. Profile selection creates independent views at
current dimensions, never claims another logical owner, and never replays pending
input. Server-owned producers continue with zero clients.

Ordinary profile capture/apply/resume preserves complete semantic records while
requesting compact native receipts, avoiding a post-publication reply-limit
failure that could disable the workspace module. Discovery at 4,096 bytes uses
an existing named result schema rather than truncating metadata. The full scope,
commands, preserved initial failures and repairs, and later integration owners
are in [06.07 focused evidence](doc/06-07-EVIDENCE.md), with the authoritative
[live protocol contract](doc/CLIENT-PROTOCOL.md#live-reconnect-and-profile-resume-0607).

Verified **14 distinct focused Rust cases and one real host/control/PTY scenario**,
with no unresolved failure or skipped required case. Commands ran from the root
with `PATH=/mnt/plymux/build/06-04/linker:$PATH`,
`CARGO_TARGET_DIR=/dev/shm/plymux-0607-target`, `CARGO_INCREMENTAL=0` and
`CARGO_BUILD_JOBS=1`:

- `cargo test --offline --locked -p plymux-native --lib resume_file_ -- --nocapture`:
  four passed, including exact publication/read, incarnation pins, non-UTF-8
  paths, unsafe files/directories and interrupted-publication cleanup.
- `cargo test --offline --locked -p plymux-native --lib lifecycle_options_preserve_paths_profile_and_physical_classification -- --nocapture`:
  one passed.
- `cargo test --offline --locked -p plymux-modules --test client_lifecycle -- --nocapture`:
  three lifecycle cases passed; the initial fourth fixture failed. Its repair
  passed with the exact `profiles_resume_independently_at_current_dimensions_and_quota_release_allows_retry`
  filter, and final affected verification was
  `cargo test --offline --locked -p plymux-modules --test client_lifecycle profile -- --nocapture`:
  two passed. Five distinct module cases therefore pass, reusing unchanged
  lifecycle results. They cover exact private data, exclusive resume, 24 complete
  retention/release/root-pressure/close/retry/detach cycles, independent geometry,
  and all 32,769 namespace preferences through public apply/save/resume at 137×39
  followed by a successful workspace operation.
- `cargo test --offline --locked -p plymux-native --lib client_lifecycle_failure_preserves_input_and_separates_retention_outcomes -- --nocapture`:
  one passed after the recorded compile repair; five aggregate-effect cases
  retain exact binary input and nested restoration details.
- `cargo test --offline --locked -p plymux-native --lib ordinary_discovery_ -- --nocapture`:
  two passed after the recorded descriptor repair, including complete pagination
  at the minimum packet size.
- `python3 build/06-07/compile-lifecycle-diagnostics.py` built the matching CLI test
  entrypoint and ran only
  `diagnostics_tests::physical_client_lifecycle_failures_print_complete_recovery_receipts --exact --nocapture`:
  one passed, covering local publication, confirmed retention and unknown retention.
- `python3 scripts/client-lifecycle-check.py --prefix build/06-07/development-prefix --output build/06-07/client-lifecycle.json`:
  passed in 2.134 s, four labeled outcomes in one scenario, 108 commands, zero
  skips. Real failed non-TTY startup preserves and recovers the same retained
  owner. Independent views resume at 62×15, 29×9 and a physical 67×18 while another
  client keeps 37×13. Zero-client output, exact `AdP` input, terminal restoration,
  original producer ownership and explicit final shutdown/reaping pass.

Build: source base `f96bad8ac95651caca4fa96542305e434b63b2a1` plus scoped 06.07
changes, Linux x86-64 GNU, Rust 1.98.1 (`48a229cea`, 2026-09-01).
`cargo build --offline --locked -p plymux-modules --lib` passed on final source;
`python3 build/06-07/compile-development-entrypoints.py` and
`python3 build/06-07/stage-development-assets.py` built three matching static-only
catalog entrypoints and staged 22 assets. This is a runnable development fixture,
not an installed SDK/package acceptance verdict. Source/test/SDK/entrypoint hashes
and exact rustc arguments are recorded in
`build/06-07/source-artifact-identities.json` and the linked evidence.

- Final client SHA-256: `eb69559e01a8db0bf118398b5d63fab4240baa7e54f7c4e9fc8314048931910d`.
- Final host SHA-256: `85b7c9b906185714e4d49f6aa05037ea5e06e39b36ea4c6fdfc7daf8209eb026`.
- Runtime report SHA-256: `cf59696414362e16595e0b758eac013ab6bb0286cd050751aa9312a49eb9a9f2`.
- Exact application input SHA-256: `5836ca4a35f08f0d466adf6b7b529b39495287169a70f0224ac1c93cf6ab55cd`.

Existing scoped static verification passed: `python3 scripts/capability-ledger.py`
reported 742 rows, 13 crosswalks and zero errors without executing acceptance;
`python3 build/06-07/static-review.py` checked 2,904 local links, 18 source hashes,
three test artifacts, 22 staged files, matching E-10 evidence, 16 unchanged broader
capability stages, Python syntax, whitespace and the 94-file documentation manifest.
The completion review rechecked actual code and matched recorded source/artifact
identities; it did not rerun application tests.

Topic documents, the capability ledger and E-10 Markdown/JSON evidence are updated;
E-10 and broader capability stages remain unchanged. G06.2/G06.5/G06.7/G06.8 and
G12 acceptance stay pending. Broader command/profile family delivery remains
06.18/06.19, physical lifecycle 06.21, private-buffer workflows 06.39/06.63, and
durable client/profile recovery Groups 09/10. No group gate or full suite ran.
<!-- /task-completion: 06.07 6a2572c57c5287f3fca6bf9c80ce2c83436256f4e4676f8ca45f6e47edaf7339 -->

<a id="todo-06-09"></a>
## 06.09 — Implement consistent named resolve-and-enter

### Completion recorded 2026-09-09

Canonical task: [06.09](TASKS.md#todo-06-09). Recorded at HEAD `173b673ab5e78322be9208f9614dc56cb8d6b13f`.

<!-- task-completion: 06.09 6d663338449dfdf59bd10d0107b2c66e0b4c80b78e9eaa8e6c2a55ecdd947e66 -->
Implemented ordinary exact name/path/ID and profile name/ID entry through
`workspace.enter`, using the native expected-revision graph boundary. Each entry
returns stable target/view/connection identities and a complete coherent initial
ownership/presentation document rooted at the requested workspace. The shared
attach/panes/floating client consumes that cut before rendering. Missing,
ambiguous, foreign-server, wrong-kind, stale and incompatible-profile outcomes
are explicit; no first-match selection, implicit creation or root fallback occurs.
Physical ambiguity diagnostics retrieve the complete candidate document.

Complete paths and results continue across packet boundaries. Entry cuts use
384-byte UTF-8 pieces, private unlinked files, exact byte/revision continuity and
explicit read/release ownership. `runtime.snapshot-bytes` protects live metadata
and capture allocations; actual temporary storage and live-root policy remain
explicit resource constraints. Release/disconnect reclaim files, reservations
and empty descriptor tables. Failed post-bind capture preserves the bound IDs;
initial lost replies preserve intent/request evidence, and terminal failures
retain input/restoration details, snapshot tokens and actual detach outcomes.
Expected native stale/resource rejection does not disable the workspace module.

[Detailed focused evidence](doc/06-09-EVIDENCE.md), the
[entry contract](doc/WORKSPACE-ENTRY.md),
[ordinary protocol](doc/CLIENT-PROTOCOL.md) and
[native entry implementation notes](crates/plymux-native/ENTRY.md) record the
scope, resource boundaries, original failures/repairs and later integration owners.

Verified **16 distinct focused Rust cases** and one two-server/control/PTY
scenario with five passing outcomes and no skips. Cargo commands below ran from
the repository root with `PATH=/mnt/plymux/build/06-04/linker:$PATH`,
`CARGO_TARGET_DIR=/dev/shm/plymux-0609-target`, `CARGO_INCREMENTAL=0` and
`CARGO_BUILD_JOBS=1`:

- `cargo test --offline --locked -p plymux-core --test identities -- --nocapture`:
  three passed, 0.00 s; stable identity, scope and stale/geometry boundaries.
- `cargo test --offline --locked -p plymux-native --lib named_entry_ -- --nocapture`:
  final six passed, 0.10 s; exact profiles, server pins, initial/partial receipts,
  complete UTF-8 continuation, real terminal initialization failure and a
  5,000-segment path exceeding 1 MiB dispatched exactly once.
- `cargo test --offline --locked -p plymux-native --lib named_entry_wrong_server_and_partial_snapshot_failure_keep_effects_explicit -- --nocapture`:
  one affected case passed, 0.00 s after adding the exact retained snapshot token
  to unconfirmed-release recovery. This is included in the six client cases.
- `cargo test --offline --locked -p plymux-native --lib ordinary_discovery_ -- --nocapture`:
  two passed, 0.09 s; complete registry/schema discovery at minimum packet size.
- `cargo test --offline --locked -p plymux-modules --test workspace_entry -- --nocapture`:
  initial three passed and two fixture failures, 1.02 s. Passing cases preserve
  65 hidden windows, independent profiles, all 9,000 namespace preferences in a
  document exceeding 1 MiB, and truthful post-bind snapshot failure with cleanup.
- `cargo test --offline --locked -p plymux-modules --test workspace_entry entry_rejects_ -- --nocapture`:
  repaired case passed, 0.10 s; all 270 ambiguity candidates, exact failure kinds,
  revision conflict and no binding.
- `cargo test --offline --locked -p plymux-modules --test workspace_entry entry_admission_ -- --nocapture`:
  repaired case passed, 0.20 s; live-root policy, module survival, prebind snapshot
  pressure and 24 entry/close/release cycles returning charges to baseline.

The two Rust fixture failures used an unavailable quota option and a revision
that was still current. Their repaired focused runs establish five distinct
passing module cases; the initial failed logs remain preserved.

`cargo build --offline --locked -p plymux-modules --lib` passed in 18.01 s.
`python3 build/06-09/compile-development-entrypoints.py` built the actual three
static-only entrypoints, and `python3 build/06-09/stage-development-assets.py`
staged 22 current launcher/terminfo/runtime files. This is a focused runnable
development fixture, not an SDK/package acceptance result.

`python3 scripts/workspace-entry-check.py --prefix build/06-09/development-prefix --output build/06-09/workspace-entry.json`
passed in **9.849 s**, five outcomes, no skips. Complete rooted snapshots reach
769,492 bytes in 2,005 chunks; the physical ambiguity diagnostic retrieves its
complete 706-byte/two-chunk result. Two servers resolve identical literal names
independently; name/path/ID/profile entry keeps peer geometry and producer homes.
Physical attach/panes never display the outside producer; input is exactly `x`
once and terminal settings restore. Stale name reuse is rejected; stable-ID entry
keeps the original target. Twenty-four entry/close/release cycles return document
count, document bytes and metadata charge to zero, with identical replay after
view closure and idempotent release. Three earlier runtime fixture failures
(native-only profile adapter, missing pane mode, duplicate sibling names) were
corrected through existing public behavior; archived failed reports remain in
`build/06-09/initial-*`.

Build/source identity: HEAD `173b673ab5e78322be9208f9614dc56cb8d6b13f` plus scoped
working changes, Linux x86-64 GNU, Rust `1.98.1 (48a229cea 2026-09-01)`.
The completion inspection matched all 27 recorded source/build inputs and eight
library/entrypoint/test artifacts to the existing results without rerunning tests.

- Scoped source fingerprint: `3849593c2a545bb4ffe86dfa02e546fe3cb4456cd84d251232a136cd8c2fc87c`.
- `plymux`: `f050ecd071db49afc0280890abf6daf3e6c93c87e6b23dd8d5116a283ddecc86`.
- `plymux-host`: `19043e2b90236178f2c208b7deec7a3cd817a6d37f267d3dfd93052d9b796ad4`.
- `plymux-run`: `bca77b34016e74cd90221996eb933322dcdeb6656eb536e3a44cca5fdfa40f4a`.
- Runtime result SHA-256: `3346823a6ac16acfddc4a20c961ad78eff7b4e0e16d32b395c5939378ef1fb24`.

Previously run `python3 scripts/capability-ledger.py` reported 742 rows,
13 inventory crosswalks and zero errors without executing acceptance.
`python3 build/06-09/static-review.py` passed local links/canonical task anchors,
JSON/epic mirrors, source/artifact identities, Python syntax, whitespace and the
95-file documentation manifest. Its initial implicit-heading anchor assumption
was corrected in the checker. Five `component_0609` capability records and matching
E-10/E-24 evidence preserve all broader stages/statuses and prior evidence.

All G06 gates and G12 installed-product acceptance remain pending. 06.10 owns
combined reference-client/annotation parity, 06.11 live-change identity
integration, 06.18/06.19 the remaining full codec/CLI families, 06.21 physical
lifecycle and Groups 09/10 durable recovery. E-10 and E-24 remain in progress.
Only this implementation item is recorded complete; no joint members or group
gates are closed. No tests ran during this tracker-recording step.
<!-- /task-completion: 06.09 6d663338449dfdf59bd10d0107b2c66e0b4c80b78e9eaa8e6c2a55ecdd947e66 -->

<a id="todo-06-05"></a>
## 06.05 — Build the non-TUI reference client

### Completion recorded 2026-09-09

Canonical task: [06.05](TASKS.md#todo-06-05). Recorded at HEAD `1cafce1f6c5c44c1c54f543f4189a9db51321afd`.

<!-- task-completion: 06.05 a0267956933e4e59696f1bbd0bba0c1cabcfb14eade0a94f41ecaee4c8958b94 -->
Delivered the independent, installable Python standard-library [reference client](clients/REFERENCE-CLIENT.md). It connects directly to the authenticated ordinary socket and consumes public entry, ownership, semantic, source and native-discovery services. Two clients open the same interior target, resize independently, move its actual subtree and invoke a discovered plugin command while preserving producer/resource/source identities. It neither invokes the first-party control client nor derives state from terminal capture. [Scripted assertions](scripts/reference-client-check.py) retain coherent state for later integration.

Complete input and results continue through command documents and retained snapshot pages. Canonical source presentation now streams the full retained UTF-8 range and exact authored/effective rendition records through admitted pieces into private storage, without the old 256-KiB tail or whole-text scratch charge. Equal adjacent styles coalesce across provider storage boundaries. Commit/cancel/close/disconnect release live admission; repeated successful captures do not accumulate a workload ceiling. Native discovery identifies its live-page consistency. Actual memory, temporary storage and configured server policies remain explicit; stale/resource/partial outcomes retain effects and recovery receipts. Stopped stdout retains the exact serialized reply in a private file and stops subsequent commands without replay.

The [focused implementation evidence](doc/06-05-EVIDENCE.md) records commands, original failures, repairs and result identities. Twenty-three distinct cases passed (17 Python and six Rust; affected reruns are not additional cases):

| Exact focused command | Actual result |
| --- | --- |
| `python3 tests/client/test_reference_wire.py -v` | Ten passed, 0.401 s: strict authenticated framing, complete command/inspection documents, progressing transfers, fixed partial-message deadline, exact receipts and release. |
| `python3 tests/client/test_reference_client.py -v` | Seven passed, 0.075 s: committed/malformed outcomes, pending metadata, entry/source recovery, failed output/storage and injected result-allocation failure without replay. |
| `cargo test --offline --locked -p plymux-modules --test presentation_subscriptions complete_retained_source_streams_large_native_and_chunked_text_with_small_scratch -- --exact --nocapture` | One passed after fixture repair, 0.24 s; affected coalescing rerun passed, 0.26 s. Exact 650,010-byte native/external text, escaped Unicode, nonzero retained offsets, 512-KiB free scratch, pressure/baseline recovery and release. |
| `cargo test --offline --locked -p plymux-modules --test presentation_subscriptions long_unicode_source_preserves_retained_text_and_unsupported_representations -- --exact --nocapture` | One passed, 0.02 s. |
| `cargo test --offline --locked -p plymux-modules --test presentation_subscriptions source_and_semantic_keep_canonical_text_separate_from_applied_annotations -- --exact --nocapture` | One passed, 0.01 s. |
| `cargo test --offline --locked -p plymux-modules --test presentation_subscriptions source_rendition_coalesces_glyph_spans_and_preserves_both_style_boundaries -- --exact --nocapture` | One passed, 0.04 s: 32,768 provider spans become three exact style runs. |
| `cargo test --offline --locked -p plymux-native --lib ordinary_discovery_ -- --nocapture` | Two passed, 0.05 s. |
| `cargo test --offline --locked -p plymux-native --lib ordinary_discovery_pages_expose_complete_metadata_and_selected_schemas -- --nocapture` | Affected metadata case passed again after repair, 0.05 s. |

Cargo used `PATH=/mnt/plymux/build/06-04/linker:$PATH`, `CARGO_TARGET_DIR=/dev/shm/plymux-0605-target`, `CARGO_INCREMENTAL=0`, `CARGO_BUILD_JOBS=1` and no custom Rust flags. Source base is `1cafce1f6c5c44c1c54f543f4189a9db51321afd` plus the scoped changes, on Linux x86-64 GNU / Rust 1.98.1. `cargo build --offline --locked -p plymux-modules --lib` passed; `python3 build/06-05/compile-development-entrypoints.py` rebuilt the three real entrypoints against matching libraries, and `python3 build/06-05/stage-development-assets.py` staged 26 files. The twelve-source fingerprint is `b292919a4b89caa8fd6d5a5d874031af9c8089249ebd829aabdbbca4bc5a51af`; `source-artifact-identities.json` records executable, library and test identities.

Five runtime outcomes passed across two runs on identical artifact/package identity `973834f213a052192b399095b77f0399437d35522cb6040b7560088563b76f56`:

- `python3 scripts/reference-client-check.py --prefix build/06-05/development-prefix --output build/06-05/reference-client.json` passed the independent views, discovered command/subtree move and error/cumulative-release scenarios (nine complete capture cycles). Its later stopped-output wait exhausted the fixture's 60-second budget; the original failed report remains unchanged as `build/06-05/reference-client-output-case-budget.json`. Only the three completed scenarios are reused.
- `python3 scripts/reference-client-check.py --prefix build/06-05/development-prefix --case output --output build/06-05/reference-client-output.json` passed output recovery and cleanup in 19.528 s. The complete source was 342,091 bytes; after stdout stalled at 65,536 bytes, a mode-0600 file retained the exact 346,873-byte reply. The independent observer and producer remained usable; disconnect preserved content and ordinary shutdown reaped the producer and removed the endpoint.

`build/06-05/reference-client.json` is the explicitly combined component verdict, not a successful all-case run or group gate. Its SHA-256 is `b02278bebe3d362a8708c7e815126d125ae25c739a875967e6f4c0a97344a703`; original report hashes, inputs and statuses remain recorded. The large producer fixture uses explicit measured history-retention policy; earlier pressure/timeout/fixture failures are preserved rather than labelled passes or hidden by truncating results.

`python3 -B build/06-05/check-reference-package.py` passed actual client-only copy/install/reinstall/relocation/help/removal checks under Python 3.11.2 from `/tmp`, with an empty HOME and paths containing spaces; unowned data remained intact and no bytecode appeared. This and the runnable development fixture do not claim SDK or native package acceptance. The prior `python3 scripts/capability-ledger.py` returned zero errors with `acceptance_executed: false`; `python3 build/06-05/static-review.py` passed scoped links, mirrors, source/result identities, syntax, whitespace and the 96-file document hash manifest.

Applicable topic contracts, nineteen capability components and matching E-10/E-24 records already reflect this delivered component without advancing broader stages. [06.10](TASKS.md#todo-06-10) owns combined annotation/client parity, [06.11](TASKS.md#todo-06-11) live-change/readiness integration and [06.65](TASKS.md#todo-06-65) selected export/pipe and alternate representations. G06/G12 remain pending. Only 06.05 is recorded complete; no extra tests or commit ran during this tracker-recording step.
<!-- /task-completion: 06.05 a0267956933e4e59696f1bbd0bba0c1cabcfb14eade0a94f41ecaee4c8958b94 -->

<a id="todo-06-10"></a>
## 06.10 — Expose identical entry and annotation capabilities to both clients

### Completion recorded 2026-09-10

Canonical task: [06.10](TASKS.md#todo-06-10). Recorded at HEAD `20745c4e23811a337aba6682bbc0057203b7a32a`.

<!-- task-completion: 06.10 7a270ac74f137fe3e0fc5ca8226609b0043088b4f493cadc1ee5622bac2a235f -->
Implemented ordinary CLI/reference entry and annotation parity through the same
public `workspace.enter`, annotation commands and presentation services. Interior
entry preserves actual home and producer/resource identities. Decoration version 1
explicitly separates canonical source and semantic annotation records from already
decorated surfaces/frames, preventing a second annotation pass. Both clients
validate that contract; legacy unnegotiated source capture remains compatible.

Complete annotation text, styled runs and retained contributions stream through
admitted UTF-8 pieces into connection-owned documents. Packet/scratch budgets do
not cap total supported annotation data. Capture completion/cancellation/close
releases live admission; resource/stale failures preserve prior baseline and
receipt/cleanup state. Full visual regions retain their existing complete path.

The shipped first-party diagnostic module has an [operator guide](modules/ANNOTATIONS.md)
and working asynchronous source-summary refresh/status/cancel. The new
[external provider](examples/reference-annotations/README.md) compiles separately
against the public native library, publishes admitted inline/overlay batches,
rejects foreign/stale/resource requests without module shutdown, and clears only
its own derived namespace. Post-mutation publication errors retain affected
IDs/counts. Six owned example/guide assets are integrated into package provenance.

[Detailed evidence](doc/06-10-EVIDENCE.md) records exact commands, original
failures/repairs, source/artifact identities and later integration owners.
Verified 18 distinct focused cases (nine Python, nine Rust):

- `python3 -B -m unittest discover -s tests/client -p test_reference_client.py`: nine passed.
- With `PATH=/mnt/plymux/build/06-04/linker:$PATH CARGO_TARGET_DIR=/dev/shm/plymux-0610-target CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1`, `cargo test -p plymux-modules --test presentation_subscriptions negotiated_semantic_cut_streams_large_annotation_fields_with_piece_admission -- --nocapture`: one passed; three exact 2,200,000-byte fields survive with only 1,048,576 bytes of snapshot scratch.
- `/dev/shm/plymux-0610-target/debug/deps/presentation_subscriptions-507df0d0e31401ab source_and_semantic_keep_canonical_text_separate_from_applied_annotations --exact --nocapture`: one passed.
- With the same environment, `cargo test -p plymux-native --lib ordinary_client::presentation::complete_metadata_tests -- --nocapture`: four passed.
- `/dev/shm/plymux-0610-target/debug/deps/plymux_native-fd2b8b3fb70a603d endpoint_wire::registry::ordinary_discovery_tests --nocapture`: two passed.
- `/dev/shm/plymux-0610-target/debug/deps/presentation_subscriptions-507df0d0e31401ab complete_semantic_preparation_streams_all_annotation_runs_with_shared_admission --exact --nocapture`: one passed; pressure/release/retry preserves all 1,100 records and full runs, ending at zero live capture admission.

Final matching libraries built with `cargo build --offline --locked -p plymux-modules --lib`
in that environment. `python3 build/06-10/compile-development-entrypoints.py`
compiled the external rlib and actual three entrypoints; `python3 build/06-10/stage-development-assets.py`
staged 32 owned files. `python3 scripts/annotation-client-check.py --prefix build/06-10/development-prefix --output build/06-10/annotation-client.json`
passed five cases in 5.646 seconds with no skips: interior entry, inline versus
overlay geometry, local/server/physical single decoration, independent visibility,
exact canonical source, real source-summary completion, external command/metadata
continuation, foreign ownership rejection, repeated clear/re-add and cleanup.
The external annotation contains 70,432 bytes and its semantic document 103,794
bytes; canonical source stays exactly 57 bytes.

`python3 -B build/06-10/check-reference-annotation-package.py` passed actual
asset copy/install/relocate/remove checks, preserving an unowned file.
`python3 scripts/capability-ledger.py` reported zero errors and no acceptance run;
`python3 build/06-10/static-review.py` passed scoped links, JSON/epic mirrors,
source/result/artifact identities, Python syntax, whitespace and documentation
manifest verification. The repaired test-only compilation mistake, empty initial
test filter and missing helper in the initial identity record remain documented;
none counts as passing evidence. No new runtime failure or full suite occurred.

Build base: `20745c4e23811a337aba6682bbc0057203b7a32a` plus scoped 06.10 changes.
Final source fingerprint: `8f75dbb4e5dfd1048a4eaed7b7918dcd966266830ea01cb8b890a4920d734908`.
Runtime manifest: `df00d05ac1a8e61b596aa176a5661dafff26e968ef9b26ffeb32f448390568a2`.
Native library: `b2d48a15c4e9940e094d1d47233790a64912f55e2f2935e8cfbbed8d024c6c0e`;
external provider: `6b82410cc9d45293e9531861f483a6770847ed2f976cfdf7eb88170b92bb5a02`.
Full identities/results remain under `build/06-10/`. This is a focused runnable
development build and asset installation proof, not hybrid SDK or full-package acceptance.

Applicable topic documents, 16 additive capability components and synchronized
E-10/E-23/E-24 evidence are updated without promoting broader stages/statuses.
G05 prerequisites and 06.09/06.53 evidence are reused. 06.11 owns live-change/
readiness integration; 06.18/06.19 complete codec/CLI families; 07.07/07.08 full
annotation policy; Groups09/10 durable recovery. All G06/G12 integration and
final installed-product gates remain pending.
<!-- /task-completion: 06.10 7a270ac74f137fe3e0fc5ca8226609b0043088b4f493cadc1ee5622bac2a235f -->

<a id="todo-06-11"></a>
## 06.11 — Preserve entry identity through live changes

### Completion recorded 2026-09-10

Canonical task: [06.11](TASKS.md#todo-06-11). Recorded at HEAD `81477b4d212f185caaa1fdd5ff92692704c7bc20`.

<!-- task-completion: 06.11 9fdc27bd053ee3bf6e6dabbe41fd26316c68b883a9e9f0a90c63770eff244770 -->
Verified the existing live-entry implementation and added executable native, presentation and real-client regressions. Production source changes were unnecessary: views and saved profiles remain bound to stable IDs through rename and move, while fresh labels and name/path lookup reflect current metadata. Deletion and name reuse leave existing views visibly unresolved at the original ID; stale revision/input and incompatible profile requests reject without retargeting, changing prior state or stopping the provider. Refreshed controls support recovery and explicit closure. Independent physical/reference clients preserve unrelated targets, producers, homes and shared annotations; physical input occurs exactly once and detach restores terminal settings.

The complete retained entry cut remains readable at its captured revision during live mutation: **579,559 bytes in 1,510 chunks**, including **36 hidden windows**, with exact content checked. Release returns all entry-document byte/count/metadata charges to zero; closing the temporary view releases its live view admission. The page quantum is not a whole-result ceiling. Existing 06.09 pressure/retry and 24-cycle admission results remain valid on the unchanged path. Expected resource/stale outcomes retain explicit effects and recovery rather than becoming success or producer shutdown. See the [full evidence and boundary review](doc/06-11-EVIDENCE.md), [entry contract](doc/WORKSPACE-ENTRY.md), [resource semantics](doc/RESOURCE-LIMITS.md) and [native API](crates/plymux-native/ENTRY.md).

Focused verification already executed:

- `PATH=/mnt/plymux/build/06-04/linker:$PATH CARGO_TARGET_DIR=/dev/shm/plymux-0610-target CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo test -p plymux-modules --test workspace_entry_live --no-fail-fast` — **2 passed**, 0 failed/ignored, 0.01 s; six concrete refusal/recovery scenarios. Log: `build/06-11/workspace-entry-live.log`.
- `CARGO_TARGET_DIR=/dev/shm/plymux-0610-target /root/.cargo/bin/cargo test --locked --offline -p plymux-modules --test workspace_entry_presentation` — **1 passed**, 0 failed/ignored, 0.07 s; both regional frame and surface modes, fresh semantic metadata, unresolved rendering, stale input and recovery. Log: `build/06-11/workspace-entry-presentation.log`.
- `PATH=/mnt/plymux/build/06-04/linker:$PATH CARGO_TARGET_DIR=/dev/shm/plymux-0610-target CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo build --offline --locked -p plymux-modules --lib` — passed, 18.507 s.
- `python3 build/06-11/compile-development-entrypoints.py` and `python3 build/06-11/stage-development-assets.py` — passed; three matching runnable entrypoints and 32 staged owned files. Exact compiler commands and results are in `build/06-11/development-entrypoint-build.json`; staging is recorded in `development-assets.json` in that directory.
- `python3 scripts/entry-live-check.py --prefix build/06-11/development-prefix --output build/06-11/entry-live.json --timeout 60` — **5 cases passed**, no skips, 9.927 s, using a real PTY and three independent reference clients. Checks include retained-cut continuation/release, live rename/move/delete/name reuse, exactly one byte of application output, surviving ownership, terminal restoration and explicit shutdown/reaping.
- `rustfmt --edition 2024 --check crates/plymux-modules/tests/workspace_entry_live.rs crates/plymux-modules/tests/workspace_entry_presentation.rs` and `python3 scripts/capability-ledger.py` — passed. Recorded static review validates 30 scoped source hashes, 27 artifact/result hashes, 13 additive capability components, synchronized epic evidence, local links and the regenerated 98-file documentation manifest. The subsequent completion inspection rechecked recorded source/artifact/document hashes without rerunning application tests.

Build identity: source HEAD `81477b4d212f185caaa1fdd5ff92692704c7bc20` plus the new regression sources, runtime driver and documentation; Linux x86-64 GNU, Rust `1.98.1 (48a229cea 2026-09-01)`. The focused development-prefix manifest SHA-256 is `a1c8c11edae3e1f894e4a914ef514494203bf7b1e4edcf1998030e63ec3e493d`; scoped source fingerprint is `cfdb25bf13f2400c5cb94002c57a934a6b4c1cec41fccddab138f0d94d3dc52a`. `build/06-11/source-artifact-identities.json` records exact libraries, binaries, test executables and results. Native/module library hashes match 06.10. The [detailed evidence](doc/06-11-EVIDENCE.md) preserves initial fixture failures and interrupted/non-passing attempts; only final passing runs establish completion. This prefix is a focused development fixture, not full SDK/package acceptance.

Prerequisites G05 and 06.09/06.10 were complete. Reused [06.09 evidence](doc/06-09-EVIDENCE.md) establishes cross-server same-name isolation, same-server ambiguity and path/ID disambiguation; [06.10 evidence](doc/06-10-EVIDENCE.md) establishes ordinary client/annotation parity. Applicable topic documents, the [capability ledger](doc/CAPABILITY-LEDGER.md), `doc/capabilities.json`, and E-10/E-24 human/machine epic evidence were updated without closing their broader scope or replacing earlier evidence.

Later integration remains assigned to [07.05](TASKS.md#todo-07-05)/[07.06](TASKS.md#todo-07-06) for ancestry themes/view overlays, [09.10](TASKS.md#todo-09-10)/[09.23](TASKS.md#todo-09-23) for restored readiness and durable profiles, [10.13](TASKS.md#todo-10-13) for restored/cloned entry and annotations, and [11.02](TASKS.md#todo-11-02)/[11.05](TASKS.md#todo-11-05) for workflow identity and named entry. 06.18/06.19 retain complete codec/CLI families. **All G06/G12 gates remain pending.** No full suite or group gate was run, and no tests were rerun for this tracker-recording step.
<!-- /task-completion: 06.11 9fdc27bd053ee3bf6e6dabbe41fd26316c68b883a9e9f0a90c63770eff244770 -->

<a id="todo-06-18"></a>
## 06.18 — Implement the wire codec, dispatcher, and connection state machine

### Completion recorded 2026-09-10

Canonical task: [06.18](TASKS.md#todo-06-18). Recorded at HEAD `69d19285b0068e7c56fee987852c77de919df9ba`.

<!-- task-completion: 06.18 fedd00ddbf0abb2fa4d45ecc83949ca7de8dacf895bce59728c9f301fcfe2601 -->
Delivered the production `core.commands/1` codec on the authenticated ordinary listener: live native registry/schema discovery and typed dispatch, canonical i64 values, connection-owned nonce operation get/cancel/release, independent core/legacy result interests, sequenced registry/operation controls, and Rust/Python client validation and duplex progress. Complete arguments, registry descriptors and results continue through public command documents with the original method/schema/target and effect receipt. Packet budgets remain separate from logical workload size; actual runtime receipt count/byte policy includes core metadata, releases completed live admission, and preserves retained results across resource pressure. Existing semantic and regional presentation/input services retain their complete-batch, resync, acknowledgement and ownership rules.

[Full implementation, focused evidence and later owners](doc/06-18-EVIDENCE.md) records **32 distinct passing Rust tests and 27 passing Python tests**, plus **five real-listener codec cases** and **eight frame/surface runtime cases**. Exact commands include:

- `cargo test --locked --offline -p plymux-native --lib client_services::core_commands::tests:: -- --nocapture` — four pass, including independently executed Python and Rust clients using production EndpointListener/serve, 4096-byte packets, complete UTF-8 values, 2000-ID results, cancellation/release/reconnect isolation, exactly seven handler admissions and zero views.
- `cargo test --locked --offline -p plymux-native --lib client_services::core_registry::tests:: -- --nocapture` — three pass after the final alias guard; complete descriptor continuation, selection/schema isolation and withdrawal/cursor recovery.
- The nine additional executable filters and their 25 passing cases are listed exactly in the evidence and `build/06-18/final-focused.json`: duplex clients, legacy job requests, encoding grammar, control sequencing, policy/revision negotiation, unselected-method classification, document schema preservation, semantic reply reservation and ordinary backpressure. Valid preceding executable results are reused; only the final registry guard required its affected rerun.
- `python3 -m unittest discover -s tests/client -p test_reference_wire.py` — 18 pass; `python3 -m unittest discover -s tests/client -p test_reference_client.py` — nine pass. Source-bound output is in `build/06-18/wire-python.json/.log`.
- `cargo build --locked --offline -p plymux-modules --lib`, followed by the recorded development entrypoint/asset helpers, rebuilds three executables, the external reference provider and a 32-file static development prefix; this is not SDK/package acceptance.
- `python3 scripts/wire-codec-check.py --prefix build/06-18/development-prefix --output build/06-18/wire-codec.json` — five pass in 2.956 seconds; 16 full 65536-byte payloads total 1048640 framed bytes across 128 short writes while independent status progresses.
- `python3 scripts/frame-delivery-check.py --prefix build/06-18/development-prefix --output build/06-18/frame-delivery.json --mode both --case baseline` — eight pass in 11.407 seconds, zero skips; complete baselines/deltas, stale input/ACK refusal, replacement and cumulative admission release preserve independent content ownership.

Build identity: base `69d19285b0068e7c56fee987852c77de919df9ba` plus scoped changes; pinned Rust 1.98.1, Linux x86-64 GNU, locked/offline Cargo. Changed implementation/fixture fingerprint `0a232ce15d803832cdfe3d9e16841b3394f2fd6a8dabc1983886a0ca8e85c01c`; development manifest SHA-256 `925d774a9c02d61ca258680040c9d62abdcce36967105bcac30d492a7a47153d`. The evidence records individual executable/source/result identities, repaired compilation and fixture failures, interrupted invocations and empty filters; none is counted as passing. Earlier service evidence is retained at its original scope.

Updated [wire contract](doc/WIRE-PROTOCOL.md), [client protocol](doc/CLIENT-PROTOCOL.md), [runtime contract](doc/RUNTIME-AND-COMMANDS.md), [resource semantics](doc/RESOURCE-LIMITS.md), native guides, eighteen additive [capability components](doc/CAPABILITY-LEDGER.md), matching E-10/E-19 records, changelog and validation. Scoped review confirms preserved earlier records/statuses, valid links/JSON/Python syntax, zero capability-inspector errors and a regenerated 99-file documentation manifest.

Only 06.18 is recorded complete. G06/G12 remain open; 06.19/06.20/06.21, 06.55–06.59/06.71, 08.32–08.41, 11.07 and 12.12–12.15 retain their explicit CLI, lifecycle, feature, SDK and native/SSH integration scope. No optional Group13 work, group gate or broader epic is completed. No tests ran during this recording step.
<!-- /task-completion: 06.18 fedd00ddbf0abb2fa4d45ecc83949ca7de8dacf895bce59728c9f301fcfe2601 -->

<a id="todo-06-20"></a>
## 06.20 — Implement configuration inspection, live changes, and module activation policy

### Completion recorded 2026-09-10

Canonical task: [06.20](TASKS.md#todo-06-20). Recorded at HEAD `68c1f83af42f6b46c2db0655f2c8b6c7d5ff6ea8`.

<!-- task-completion: 06.20 ee5d56b25d40e2ac12ce552e825107dd7f3f77b4756c98fa8ef447e35c291f9a -->
Verified 2026-09-09 against the implementation and its recorded focused results. [Detailed evidence, repaired failures and reuse boundaries](doc/06-20-EVIDENCE.md) preserve the earlier runs; [the final inspection repair](doc/06-20-EVIDENCE.md#inspection-state-repair) records the previously failing supported cases.

- **Delivered behavior:** installed `configuration.inspect/options/capabilities`, `configuration.set`, `configuration.reset` and `configuration.source` share the ordinary native/wire service. They report scope, effective value, provenance, applicability and authoritative build capabilities. Complete source batches validate every owner before effects and publish precise view changes; invalid or foreign/stale input preserves the previous cut. Unexpected native failures expose retained partial effects instead of claiming rollback or stopping unrelated producers. [The configuration contract](crates/plymux-native/CONFIGURATION.md) documents the actual handlers and recovery.
- **Bindings and inspection:** complete typed Prefix tables preserve order, case, sequences and explicit actions across native/wire document transport. Inspection distinguishes shipped defaults, current defaults, retained overrides and shadowing; reset restores the proper scope and clears pending input. Rich Prefix state no longer aborts scoped/global/named configuration listings: explicit status rows retain declaration provenance and point to the complete table. Withdrawn plugin scopes and unavailable scalars remain inspectable, including exact non-UTF-8 shell bytes, while mutation liveness stays strict.
- **Module/build policy:** ordinary inventory/search and activation plans preflight dependencies and exact artifact bytes, then report the supported rebuild/restart workflow. Resumable disable retains callback/code/data lifetime, saved resources and exactly-once transient cleanup. Missing plugins and invalid reloads report explicit outcomes without data loss. Fixed builds omit authoritative configuration/binding mutators and report rebuild requirements while retaining inspection, configured execution and context actions. Engine switching is an independent capability. [Module policy](crates/plymux-native/MODULE-POLICY.md) records the ownership boundary and later integration.
- **Resource behavior:** admission protects live/peak configuration, preparation, publication and retained result storage; work/message quanta do not truncate complete operations. Recorded cases preserve all 1,026 changes for 1,025 views plus a runtime setting, exact large Unicode values over 100 set/reset cycles, closed-scope admission over sixteen installed cycles, and rich tables beyond former binding/token/packet limits. Pressure rejects before effects; release permits complete retry and small management/reset recovery. No completed-command history charge accumulates.

Focused checks already passed; no tests were run during this completion-recording step. The final repair's exact commands were:

```sh
CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib --no-run
target/debug/deps/plymux_native-c53e11ca5051c4e6 unavailable_option_owner_does_not_abort_configuration_inspection --test-threads=1
target/debug/deps/plymux_native-c53e11ca5051c4e6 inspection_contains_owner_failures_and_preserves_model_and_schema --test-threads=1
target/debug/deps/plymux_native-c53e11ca5051c4e6 boxed_modules_forward_configuration_hooks --test-threads=1
target/debug/deps/plymux_native-c53e11ca5051c4e6 complete_configuration_inspection_ --test-threads=1
CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --test live_configuration rich_prefix_overrides_keep_complete_configuration_inspection_available -- --exact
CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-modules --lib terminal::configuration_tests::terminal_configuration_inspection_never_replaces_non_utf8_shell_paths -- --exact
```

These select seven passing cases, with no selected skips: full listings after withdrawal/rich overrides, exact provenance and OS bytes, unchanged state/revision, reset recovery, callback/schema/panic boundaries, complete large native/wire output and released admission. Earlier valid focused preparation/publication, owner, module-policy, artifact-preflight, fixed/engine-independent and complete Prefix boundary results are retained with their exact commands and identities in the detailed evidence. The corrected fixture assertions, failed/interrupted attempts and installation-race attempt are recorded there and are not counted as passes.

Installed verification used `python3 scripts/plymux-package.py build --output build/06-20/package`, adding `--runtime-configuration disabled` for the fixed variant, followed by `python3 scripts/plymux-package.py install --image build/06-20/package/image --prefix PREFIX`. After each installation completed, these checks passed:

```sh
python3 scripts/config-live-check.py --prefix '/tmp/plymux-0620 prefix' --output build/06-20/installed-normal-inspection.json
python3 scripts/config-live-check.py --prefix '/tmp/plymux-0620-fixed prefix' --output build/06-20/installed-fixed-inspection.json
```

- Normal: **14 passed in 4.679 seconds**, build `544d10c38db0fa4395f40b1247822dc0abe38fa0d81efe46936ac1b2b5625c0f`.
- Fixed configuration: **5 passed in 3.980 seconds**, build `63076daf936989e019a92d03698714fd87fde7a6efba401900d31f0d59e50f4e`.

Both are usable installed Linux x86-64 GNU hybrid products with Rust 1.98.1 and independent engine switching enabled. The final installed case retains all 67 bindings, a nine-token sequence and an 84,000-byte Unicode token through three configure/inspect/reset cycles; all unrelated listing rows, peer state and revision/effects remain correct. Every installed manifest's 210 files matched, and each build's 477 native inputs were verified. Completion review matched all 33 final source hashes, three test executables and twelve result/contract records; the shared generated catalog was independently reconstructed from each build's recorded module identities. Source HEAD is `68c1f83af42f6b46c2db0655f2c8b6c7d5ff6ea8` plus the scoped implementation, with fingerprint `c2dbd8eb214825ae6d1c2001d249a9b8a5b27f7a807de4e61d5cdc25d76b872a` in `build/06-20/inspection-source-identity.json`.

Applicable topic documents, 34 existing capability component records, and matching E-03/E-04/E-19 Markdown/JSON evidence already record delivered behavior. The recorded static review passed 742 planned capability rows/13 crosswalks with zero errors, source/link/whitespace checks and the 100-file documentation checksum manifest. Broader capability stages and epic status remain unchanged.

**Pending integration:** G06 and G12 remain open. Physical Prefix input and complete action tables remain 06.13/06.31/06.36; status/collapse 06.42/06.43; compiled provenance/rebuild integration 06.46; palette/scheduled/gradual policies 06.60/06.61; engine/mapping consumers 08.40/08.41 and installed SDK integration 11.07. These extend the delivered shared service. No joint work member is declared, no other task or group gate is being completed, and no broad suite was run for this item.
<!-- /task-completion: 06.20 ee5d56b25d40e2ac12ce552e825107dd7f3f77b4756c98fa8ef447e35c291f9a -->

<a id="todo-06-21"></a>
## 06.21 — Complete physical-terminal client lifecycle and shell recovery

### Completion recorded 2026-09-10

Canonical task: [06.21](TASKS.md#todo-06-21). Recorded at HEAD `073f45ce1359caf62c235c4135f59f6724f96183`.

<!-- task-completion: 06.21 1ff3f0fd6fcd225f437e411dc278d4562795275a8e9541f702bc64c38c43b5cf -->
Delivered the installed physical terminal lifecycle: verified same-device read/write TTY acquisition (including read-only stdin), foreground/raw ownership, current shell termios and erase-key recapture on resume, full supported mode/attribute/cursor resets, explicit initialization cleanup, catchable signal/EOF exit and fresh-server reconnect. Cooperative suspension finishes an active paste before yielding to the outer shell; external stop/continue retains input and reconstructs physical presentation authority. Independent peer geometry and producer identity remain unchanged. [Detailed implementation evidence](doc/06-21-EVIDENCE.md) records the contracts, actual checks, corrected fixture failures and later owners.

Resource review: complete terminal feature declarations and terminal-name lookup have no arbitrary whole-value cutoff. Output drain size is a work quantum; the 500-ms restoration policy renews on actual progress. Positive writes followed by an error retain precise accepted/pending counts for the explicit restoration attempt, alongside primary input/transport errors. Destructor cleanup may progress later without certifying final escape state. Live input/presentation admission releases through completion/acknowledgement; suspension does not truncate, replay or retarget an admitted paste. Actual OS/device/memory constraints and impossible SIGKILL/disconnected-device restoration remain explicit.

Build: base `073f45ce1359caf62c235c4135f59f6724f96183` plus scoped working changes, Linux x86-64 GNU / Rust 1.98.1. Normal hybrid installed package contract `38e8c585d124c07af2efac56d1053d1784980806c92cc60c06560de6efba2cba`, runtime configuration and engine switching enabled, prefix `/dev/shm/plymux-0621-prefix`. All 477 recorded source inputs and 210 installed files match their recorded hashes. Client SHA-256 `91a11265596397fcf777e150724da1d5f0b3fa128b45efc6f9303ebd38b2728c`; native library `8a70c3fb575a6f89920a61f441266aa93cfb1b3091af30c19a1de7883da2825e`. Full identities are retained in `build/06-21/source-artifact-identities.json` and the linked evidence.

Focused verification: **16 Rust cases passed**, no skips. Build commands:

```sh
CARGO_TARGET_DIR=/dev/shm/plymux-0621-target CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo test --offline --locked -p plymux-terminal --test physical_tty --test physical_output --no-run
CARGO_TARGET_DIR=/dev/shm/plymux-0621-target CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo test --offline --locked -p plymux-native --lib --no-run
```

The ten physical cases below each ran on their recorded `physical_tty`/`physical_output` executable with `<case> --exact --nocapture`; exact executable hashes are in the detailed evidence and `build/06-21/physical-focused-result.json`:

- `tty_acquisition_opens_readonly_input_independently_and_rejects_distinct_devices`
- `raw_input_preserves_literal_ff_with_shell_parity_marking`
- `physical_resume_recaptures_shell_settings_without_reusing_display_state`
- `failed_resume_retires_unwritten_startup_and_keeps_kernel_restoration_observable`
- `decoder_erase_refresh_preserves_complete_pending_paste_framing`
- `startup_and_exit_reset_inherited_screen_and_key_modes_for_each_profile`
- `physical_endpoint_restores_escape_state_and_modes_after_resize_and_partial_drain`
- `cursor_appearance_changes_are_delivered_and_restored_as_one_owned_stream`
- `physical_pty_transports_complete_long_grapheme_with_bounded_writes_and_restoration`
- `latest_dense_frame_finishes_admitted_hyperlink_beyond_control_scratch`

The subsequent accounting repair passed:

```sh
CARGO_TARGET_DIR=/dev/shm/plymux-0621-target CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 cargo test --offline --locked -p plymux-terminal --test physical_output failed_drain_reports_exact_successful_prefix_and_resumes_without_replay -- --exact --nocapture
```

It records exactly three bytes before EIO, retains the remainder and completes through two-byte drains without replay. Its executable SHA-256 is `af80e40917c172353e570a58dc15666a66deb8ad607bfa4686ba47f148e990a3`.

The final native executable `/dev/shm/plymux-0621-target/debug/deps/plymux_native-c53e11ca5051c4e6`, SHA-256 `9fe01b9e9236a052a4674cd19acfaf12a9b14a20aedf1dbd5065bb173bb4f294`, passed each of these exact filters with `--exact --nocapture`:

- `ordinary_client::tty::recovery_tests::ordinary_tty_continuation_preserves_paste_and_input_during_display_pressure`
- `ordinary_client::tty::recovery_tests::ordinary_tty_hangup_reports_incomplete_restoration_with_pending_output`
- `ordinary_client::tty::recovery_tests::ordinary_tty_restoration_continues_while_long_output_progresses`
- `ordinary_client::tty::recovery_tests::ordinary_tty_restoration_stall_retains_receipt_and_resumes_same_output`
- `ordinary_client::physical_profile::tests::physical_profile_applies_complete_feature_declarations_in_order`

These cover retained paste plus 140 queued keys across continuation during refused display admission, hangup diagnostics, a complete 60,024-byte URI progressing beyond 500 ms, genuine idle refusal with same-output recovery, and complete ordered feature declarations. The intermediate zero-test typo is retained as unverified, not counted as a pass.

Installed verification used:

```sh
python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package
python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0621-prefix
python3 scripts/physical-lifecycle-check.py --prefix /dev/shm/plymux-0621-prefix --case shell --output build/06-21/installed-physical-shell-final.json --timeout 60
python3 scripts/physical-lifecycle-check.py --prefix /dev/shm/plymux-0621-prefix --case startup --output build/06-21/installed-physical-startup.json --timeout 60
python3 scripts/physical-lifecycle-check.py --prefix /dev/shm/plymux-0621-prefix --case server-loss --output build/06-21/installed-physical-server-loss.json --timeout 60
python3 scripts/physical-lifecycle-check.py --prefix /dev/shm/plymux-0621-prefix --case paste --output build/06-21/installed-physical-paste-suspend.json --timeout 60
python3 scripts/ordinary-output-check.py --prefix /dev/shm/plymux-0621-prefix --output build/06-21/installed-output.json
```

**15 installed lifecycle cases passed**, no skips: shell 10/3.548 s, startup 2/2.380 s, server-loss 2/2.810 s, paste 1/1.596 s. Real controlling shells verify foreground ownership, `stty`, suspend/fg, external stop/resync, Prefix detach, SIGINT/SIGTERM/SIGHUP/SIGQUIT, xterm/vt100 profiles, read-only stdin, no-TTY CLI, startup refusal, producer exit/reaping and EOF/reconnect. The paste case completes a 19,712-byte suffix across work chunks, producing all 96 UTF-8 rows/16,608 exact result bytes once in the original producer before restored suspension. The separate installed backpressure case passes in 4.931 s: complete 2,400-cell/cursor output, exactly 195 input bytes, restored terminal and unchanged producer/peer ownership. Earlier fixture failures remain recorded and corrected; unchanged passing cases retain their original build scope.

[Topic documentation](doc/CLIENT-PROTOCOL.md), [resource boundaries](doc/RESOURCE-LIMITS.md), [capability components](doc/CAPABILITY-LEDGER.md), matching E-10 Markdown/JSON evidence and [validation](doc/VALIDATION.md#validation-06-21) are updated without changing broader stages or previous evidence. Prior static checks passed: task graph 383 tasks/376 units/zero cycles; capability ledger 742 rows/13 inventories/zero errors; 3,214 local links/zero errors; JSON/mirror/preservation, Python syntax, whitespace and 101-file documentation manifest.

G06.6 and other applicable G06 gates remain pending until Group 06 implementation is complete; G12.5/12.09 retain final installed acceptance and full distribution. [06.25](TASKS.md#todo-06-25) owns combined failure workflows; 06.19, 06.55/06.56 and 06.67/06.41 retain complete CLI, contextual input/navigation and managed locking/idle-policy work. E-10 and broader capability verdicts remain open. No full suite or extra test ran during this completion-recording step.
<!-- /task-completion: 06.21 1ff3f0fd6fcd225f437e411dc278d4562795275a8e9541f702bc64c38c43b5cf -->

<a id="todo-06-22"></a>
## 06.22 — Implement source buffers, clipboard transport, export, and application paste

### Completion recorded 2026-09-10

Canonical task: [06.22](TASKS.md#todo-06-22). Recorded at HEAD `ef15608c27c2c8bf3fded32b2851111d2cb93f42`.

<!-- task-completion: 06.22 4c227d9948ee053deb22ec1ac8539e92936973612e20e093c14511b8a5f961e8 -->
Delivered complete ordinary source/buffer services and explicit client-owned clipboard and application input. `buffer store/list/remove/export/copy/paste` and `send-text` share native/model services with independent clients. Ordered byte-buffer uploads validate final length before atomic publication; immutable reads survive replacement/deletion. Source exports retain exact revision/range text, with separate continued decorated-view exports. Original/effective/canonical currently report their equivalence for unedited captured sources; annotations, queries, hidden IDs and typeahead are excluded from default source text.

Paste preserves the displayed target/binding and serial, receives every frame page before admission, and continues through the producer encoder with exact bytes and one bracketed-paste pair. It retries only proven unaccepted backpressure. Stale/exited/uncertain failures retain the original buffer and acknowledged input receipt. Clipboard exchange targets one exact ordinary client, advertises actual capability, and preserves failed/unknown outcomes. Failed local reads and failed destination publication retain owner-only recovery files after one-shot disconnect; completed operation results survive cleanup failure without restoring a replayable command draft.

[Combined implementation/build evidence](doc/06-22-EVIDENCE.md), [buffer evidence](doc/06-22-BUFFER-EVIDENCE.md), [source evidence](doc/06-22-SOURCE-EVIDENCE.md), and [clipboard evidence](doc/06-22-CLIPBOARD-EVIDENCE.md) record exact commands, inputs, hashes, repaired failures and semantic boundaries. Chunk/packet/region sizes govern individual work; they impose no logical payload/result ceiling. Explicit live buffer allocation policy, source-pin policy, snapshot scratch and actual filesystem/OS constraints remain visible. Commit, release and disconnect retire live admissions; expected resource/stale outcomes do not discard source/results or stop unrelated producers.

Previously executed focused commands used `CARGO_TARGET_DIR=/dev/shm/plymux-0621-target CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1`:

- `cargo test -p plymux-core --test buffer_transfers`: 4 passed.
- `cargo test -p plymux-modules --test buffer_transfers --test buffer_mutation_limits`: 3 passed.
- `cargo test -p plymux-core --test clipboard`: 3 passed.
- `cargo test -p plymux-native --lib source_export -- --nocapture`: 6 passed.
- `cargo test -p plymux-modules --test source_exports --test clipboard_services`: 3 passed (2 source, 1 clipboard).
- `cargo test -p plymux-native --lib ordinary_client::buffers::tests -- --nocapture`: 2 passed. The resulting `/dev/shm/plymux-0621-target/debug/deps/plymux_native-c53e11ca5051c4e6` executable separately ran `ordinary_client::clipboard::tests` (5 passed) and `admitted_command_wait_errors_do_not_restore_dispatchable_drafts` (1 passed). Final executable SHA-256: `cf71821d914847a0c33dbc9eb3516a02c9ca7b7af9fc48fb98093f1b52690fe8`.

The normal hybrid product build/install succeeded with `CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package` and `python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0622-final-prefix`. Source baseline is `ef15608c27c2c8bf3fded32b2851111d2cb93f42` plus the verified 06.22 changes, Linux x86-64 GNU, Rust 1.98.1 (`48a229cea`). Contract: `c51bbbc75b9d1b2a39ae98d829bb993ebba7c09a43ac698a2515202f05a41431`. Completion inspection matched all 492 recorded native source inputs, 214 installed package files and retained result/harness hashes to the actual tree/artifacts.

- `python3 scripts/source-buffer-check.py --prefix /dev/shm/plymux-0622-final-prefix --output /dev/shm/plymux-0622-installed-buffer-final.json`: 9/9 passed, no skips, 6.152 seconds. Complete 16,777,225-byte binary import/export, real source capture, deliberate 80,011-byte paste, 52,000-byte UTF-8/NUL send-text, physical copy/paste, exited-producer preservation and explicit clipboard absence; combined application input exactly 212,058 bytes.
- `python3 scripts/clipboard-exchange-check.py --prefix /dev/shm/plymux-0622-final-prefix --output /dev/shm/plymux-0622-installed-clipboard.json`: 6/6 passed, no skips, 2.377 seconds. Independent-client 4096-byte packets carried three complete 77,074-byte binary exchanges; exact target/claim/release/cancellation/disconnect checks passed. A client-local executable fixture verified 136,018-byte UTF-8 roundtrip, pre-effect binary rejection, 37,001-byte failed-reader recovery and complete capture recovery after publication rejection. This fixture does not certify real desktop interoperability.

Authoritative topic documents, twenty additive capability components and synchronized E-10/E-13/E-23/E-30 evidence already reflect this delivery without promoting broader stages/statuses. Recorded static validation passed: task graph, capability ledger, scoped JSON/epic/prior-evidence checks, local links, Python syntax, whitespace and the 105-file documentation manifest. Prior evidence is preserved. All G06 gates, G08 and final G12 acceptance remain pending, including applicable real desktop clipboard checks. Concrete later owners are 06.25 (combined client effects), 06.63 (full buffer manager/stdin/stdout/append), 06.65 (managed capture/pipes), 08.22 (typed registers/selections), and 08.33/08.36 (effective review editing/original toggle). Only 06.22 is recorded complete; no tests ran during this tracker-recording step.
<!-- /task-completion: 06.22 4c227d9948ee053deb22ec1ac8539e92936973612e20e093c14511b8a5f961e8 -->

<a id="todo-06-23"></a>
## 06.23 — Implement server startup and explicit first-workspace bootstrap

### Completion recorded 2026-09-10

Canonical task: [06.23](TASKS.md#todo-06-23). Recorded at HEAD `694b56193807496cf9f3bc48f996371b38873207`.

<!-- task-completion: 06.23 fba271b568b80b67552f504eabb6ff1698412ec884197e199f7236df3d61fb09 -->
Delivered installed foreground/background server startup, with private acknowledged child handoff, actual server/incarnation/PID/readiness, private append-only diagnostic logs, and explicit empty-server lifetime with zero clients. Ordinary `workspace bootstrap` creates the complete workspace/session/window/slot/content chain through production creation/launch services, choosing the configured default shell or exact requested executable/cwd/argv. Named entry remains non-creating; detach and reattach preserve the producer and accepted work.

Boot/configuration, graph publication, missing-module and selected-application readiness are distinct. Restoration entry is withheld for its later owner. Successful bootstrap stages release live creation receipts, allowing repeated complete operations under a one-receipt policy; failures retain actual IDs, stage and launch outcome. Echo progress preserves nonpositional terminal input on the same route/producer epoch, while real stale destinations preserve exact unaccepted input. Failed stdout delivery retains the full command outcome and exact OS-accepted prefix on stderr. Native startup and later service-admission failures retain unknown external effects and recovery guidance even after successful cleanup; plain cancellation reports the actual child and cleanup state.

[Full focused evidence, repaired failures and integration owners](doc/06-23-EVIDENCE.md) and [documentation validation](doc/VALIDATION.md#validation-06-23) preserve all prior attempts and actual build identities. No full suite or group gate was run. Focused checks already completed:

- With `CARGO_INCREMENTAL=0 CARGO_TARGET_DIR=/dev/shm/plymux-0623-tests`, `cargo test --locked --offline -p plymux-modules --test server_bootstrap -- --nocapture` passed the two initial production bootstrap/readiness cases. The later `cargo test --locked --offline -p plymux-modules --test server_bootstrap bootstrap_receipt_policy_reports_actual_effects_without_graph_publication -- --exact` passed one receipt-policy regression.
- Under that same environment, `cargo test --locked --offline -p plymux-native --lib bootstrap_keeps_explicit_default_shell_and_complete_os_arguments -- --nocapture` and `cargo test --locked --offline -p plymux-native --lib endpoint::tests::background_log_preserves_evidence_and_rejects_links -- --exact` each passed one case.
- With `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0623-tests`, `cargo test -p plymux-modules --test client_services terminal_resize::regional_terminal_input_survives_echo_but_rejects_restarted_producer -- --exact --nocapture` passed one real-PTY case. `cargo test -p plymux-native --lib ordinary_client::tty::tests::stale_unaccepted_keys_interrupt_without_rebinding_or_losing_input -- --exact --nocapture` and `cargo test -p plymux-native --lib ordinary_client::tty::tests::interrupted_display_input_receipt_keeps_exact_retry_held_and_undecoded_bytes -- --exact --nocapture` each passed one case.
- `TMPDIR=/dev/shm python3 scripts/server-startup-check.py --prefix /dev/shm/plymux-0623-prefix --output /dev/shm/plymux-0623-installed.json` passed eight installed cases, 48 command records, three successful physical clients and zero skips in 7.207 seconds. It verifies real startup/bootstrap/attach/detach/reattach, 84,000 exact argument bytes, repeated one-receipt admission, failed launch with retained graph, missing modules, zero-client work, competing ownership and interrupted-start recovery. Executable SHA256 `ccf4b2be50cb92cd5ece4fcec0ae6053c8b4ad7ad28cade6b553a945d1813eaf`; result SHA256 `291c9bbc9533400a89a9137b4e3159b6bdb152ed034280d9f2a794d20d95b8a7`.
- `TMPDIR=/dev/shm python3 scripts/server-startup-check.py --prefix /dev/shm/plymux-0623-prefix --output-only --output /dev/shm/plymux-0623-output-counted.json` passed four cases, 21 command records and zero skips in 3.448 seconds. Plain/JSON output errors preserve actual effects/results; an undrained nonblocking pipe accepts exactly 4,096 of 5,166 reply bytes, with the complete unchanged result retained on stderr and the server still usable. Executable SHA256 `7efdbb3e924681a9d29c4178cc4db1fed29ae784fc9455490719aca7b3d3813e`; result SHA256 `14ece3ba6edd13a9e6bf37c03beeb6978f70bdadad085b99a072cb6a2e508a63`.
- `TMPDIR=/dev/shm python3 scripts/server-startup-check.py --prefix /dev/shm/plymux-0623-prefix --failure-only --output /dev/shm/plymux-0623-startup-effects-attempt3.json` passed seven cases, 11 command records and zero skips in 5.525 seconds. The installed SDK fixture verifies actual retained initializer/cleanup markers, descriptor policy 96 and post-initialization EMFILE, proven pre-native no-effect rejection, plain cancellation with exact reaped child, and explicit stale-endpoint recovery. Final executable SHA256 `8122807ec6ff86b4f126a04333fd37120d7575a85e58300e0d7ae68b41cf8e4b`; result SHA256 `e2a5185c2bfbc85af41ae905e34a28990da084170a420999738b11be9423dbb0`. Preliminary harness setup/descriptor-path attempts are preserved and are not passing results. The unchanged earlier lifecycle/input/output paths reuse their valid recorded evidence.

Source is `694b56193807496cf9f3bc48f996371b38873207` plus this task's reviewed implementation. The Linux x86-64 GNU hybrid native contract is `153e8d4c256dc2f0eeb15d62a4796686d09ba001c24ffb8e01f6da7c07395db8`, using pinned Rust 1.98.1. `CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package` and `python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0623-prefix` passed. All 495 native input hashes and 214 installed files match. Completion inspection also matched current source/harness, installed executable and retained report hashes. Temporary package/result locations are evidence artifacts, not files to commit.

Applicable topic contracts, 13 additive capability component records and the three synchronized E-03/E-10/E-24 evidence entries are updated without promoting broader status. Prior static checks passed task metadata/generated integrity (383 tasks, 376 units, no cycles), capability inspection (742 rows, 13 inventories, zero errors), preservation/mirror comparisons, 5,071 local Markdown paths, harness syntax, scoped diff whitespace and all 106 documentation manifest entries.

G06/G12 remain pending. 06.24 owns full stop/signals/failure policy; 06.19 the remaining command inventory; 06.13/06.31/06.36 the remaining binding/interaction vocabulary; Groups 09/10 and 09.29–09.31 durable reconstruction and surviving-process ownership. G06.5/G06.6 consume the installed lifecycle result; G12 owns final installed-product acceptance. Only this implementation item is being recorded complete. No additional tests ran during this recording step.
<!-- /task-completion: 06.23 fba271b568b80b67552f504eabb6ff1698412ec884197e199f7236df3d61fb09 -->

<a id="todo-06-24"></a>
## 06.24 — Implement server stop, signals, and failure cleanup

### Completion recorded 2026-09-10

Canonical task: [06.24](TASKS.md#todo-06-24). Recorded at HEAD `e873f9e5ac3fdb4bb4756d3da1203cb530a3a168`.

<!-- task-completion: 06.24 c13c9d547398911b9ec267ea4e543ee3c3973b5a8bec9d867beb3de796c38b01 -->
Delivered ordinary `server stop [--force]` and `server.shutdown` final-outcome observation, public native begin/poll durability hooks, catchable signal handling, and owned cleanup. Stop closes new-work admission, cancels queued native requests with retained receipts and released queue admission, and preserves every participant's selected revision, actual durable boundary, failure or unfinished state. Disabled persistence makes no application-save claim. Explicit force and fatal native failures never promote pending/failed saves to success; plain and JSON diagnostics retain the complete outcome.

Final cleanup advances across all admitted owners in 64-slot work quanta. Every scope closes before joins, only finished workers are joined during polling, and all scopes drain before reverse dependency module destruction. Cooperative cancellation cleanup can outlast packet timeouts while status transport stays responsive; the synchronous fatal/Drop fallback safely finishes partial cleanup. Client cleanup errors retain ownership for retry or explicit force. Owned process groups are terminated and leaders reaped; ordinary client loss/detach leaves unrelated producers alive. Endpoint retirement validates ownership and preserves replacement paths, with removal/sync failures reported. Existing partial-startup/native-initialization failure evidence is reused from [06.23](doc/06-23-EVIDENCE.md).

Serialized replies drain in order before shutdown close. Complete report documents preserve exact values beyond packet limits. Stop observers retain counted connection admission and get a final idle lease starting no earlier than result availability, renewed by progress. The default CLI observation has no aggregate deadline; caller deadlines/interruption preserve the last report without replay, cancellation or automatic force. Typed no-effect shutdown refusals allow disposable rendering/ACK and shutdown-owned detach to finish normally after terminal restoration; input/resize/clipboard uncertainty, buffered physical input and restoration failures remain errors.

[Full focused evidence, failed attempts, repairs and result identities](doc/06-24-EVIDENCE.md), including the [cleanup continuation repair](doc/06-24-EVIDENCE.md#cleanup-continuation-repair), records 15 distinct passing Rust cases and 16 distinct passing installed cases using valid earlier outcomes and affected reruns. No full suite or group gate ran. Focused checks already completed:

- `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0624-tests cargo test --locked --offline -p plymux-native --lib shutdown_host::tests -- --nocapture`: seven passed, zero failed/ignored, 0.01 seconds. Includes 137 participants/modules across continuation, complete cancelled receipts and released admission, selected boundaries, panic/force guards, retained cancellation workers, all-scope drain before any destructor, and exactly-once fallback from partial cleanup phases. Log SHA256 `dafeb63031fedc17fc5961dc9648cdd9150d8d86552e7c2e2410c4a1427faf7d`; test executable SHA256 `1fa1df3816847e00b2bb0d86ced6d97d947f86e44769e8e085719c6bf56ccdf5`.
- With that same environment, `cargo test --locked --offline -p plymux-native --lib ordinary_client::tty::tests::orderly_shutdown_frame_ack_restores_normally_without_hiding_input_or_restore_failures -- --exact --nocapture`: one expanded regression passed, 0.00 seconds. Log SHA256 `dda23f8387e27ad5a6608b872cbefaaa6aa920a1a093c397f2af0d06bb148c86`; executable SHA256 `2409cc502c5196ca6a40535ce67620cc328937fb5d3fd1d1475bef20e7b7afd9`.
- Earlier focused `cargo test --offline --locked -p plymux-native --lib ordinary_client::shutdown::tests -- --nocapture` and `cargo test --offline --locked -p plymux-native --lib ordinary_client::parser::tests::server_force_requires_the_explicit_stop_option -- --exact`, with that environment, passed four observer and one parser case. `/dev/shm/plymux-0624-tests/debug/deps/plymux_native-c53e11ca5051c4e6 endpoint::tests::explicit_retirement --nocapture` passed two ownership/idempotence cases on executable `8d3c9173870df33bdfb52d84d586a27ec15149ab1a347c7caac53edfd9beeab9`. Their recorded identities and evidence limitations remain in the linked record.
- `TMPDIR=/dev/shm python3 scripts/server-stop-check.py --prefix /dev/shm/plymux-0624-prefix --case cleanup-delay --output /dev/shm/plymux-0624-delay-cleanup-poll.json`: two passed, 129 command records, zero skips, 6.859 seconds. Both raw recovery and default CLI observers receive the final pending/forced boundary through 2,400 ms worker cleanup; native teardown follows worker return and the previous checkpoint stays intact. Result SHA256 `e88fc2c3074235371d3cf7045d2f718f501257f0c4002a81956adeaf8fd63847`.
- The same installed prefix command with `--case drain --output /dev/shm/plymux-0624-drain-cleanup-poll.json`: one passed, two commands, zero skips, 1.119 seconds; all 2,293 ordered replies / 462,257 bytes precede close. Result SHA256 `2a6ec28029ec5e8880558755cb81c9132b372a72b59eb127688a67563d7423ed`. These two checks use contract `cbb11070349bda7e8209e6682cff30cb5c324aef97918dd9d1aa5e04b9fe0f3b`, executable `8f6d1eac6442827476db28b4d0998adea16106ac69ae5fa07971d099935b2ca5`; their unchanged paths retain this evidence.
- The same installed prefix command with `--case signals --output /dev/shm/plymux-0624-signals-shutdown-refusal.json`: four passed, 29 commands, zero skips, 3.370 seconds on the final build below. TERM/INT/HUP/QUIT restore exact terminal state and reap owned parent/descendant identities; forced plain diagnostics exactly match the final report. Result SHA256 `fe8e838c34e19a2bd0570b3e97cfb4eec7a5bb70cfc188547b806239077d0ca4`.

The linked record preserves six successful contributor outcomes from an earlier combined attempt that later failed: disabled persistence, delayed real fsync/rename/directory-fsync publication, failed-save/force, worker cancellation, cleanup failure, and an exact 240,020-byte Unicode durable boundary. Earlier passing recovery-lease, listener-failure and second-signal cases retain their recorded builds and hashes. Failed combined attempts remain failed; affected repairs have actual passing results above.

Source is HEAD `e873f9e5ac3fdb4bb4756d3da1203cb530a3a168` plus this reviewed implementation, Linux x86-64 GNU hybrid, pinned Rust 1.98.1. `CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package` and `python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0624-prefix` succeeded. Final native contract is `e98e1f590a4c48043a3c9814f95215c6392e3ef782e05bc630511f6bf0e75e83`; executable SHA256 `b00e33e7129035427741bafc4bf1d17e9fe6571c1b1f3909391287931c2993bd`. Completion inspection matched the actual reviewed source/docs snapshot, all 500 native inputs, 214 installed files and affected result hashes. Temporary builds/logs/results are evidence artifacts, not repository deliverables.

Applicable runtime/resource/persistence/protocol and native guides, two additive capability components, and synchronized E-03/E-05/E-14 evidence already reflect this behavior without promoting broader scope. [Recorded static validation](doc/VALIDATION.md#validation-06-24) passed task metadata (383 tasks/376 work units/no cycles), capability inspection (742 rows/13 crosswalks/no errors; acceptance not executed), preservation/mirror checks, 5,955 local links/4,343 anchors, syntax/whitespace and the 107-file documentation manifest.

All G06 gates remain pending, including G06.2/G06.6 combined protocol/runtime integration. 09.15/G09 owns the production durable-store drain/failure path; Group 10 application checkpoints; 09.29–09.31 surviving-process ownership; G12 final installed-product acceptance. Only 06.24 is recorded complete; earlier evidence, canonical blocks and unrelated changes are preserved. No extra tests ran during this tracker-recording step.
<!-- /task-completion: 06.24 c13c9d547398911b9ec267ea4e543ee3c3973b5a8bec9d867beb3de796c38b01 -->

<a id="todo-06-25"></a>
## 06.25 — Deliver supported terminal resources and visible effects end to end

### Completion recorded 2026-09-10

Canonical task: [06.25](TASKS.md#todo-06-25). Recorded at HEAD `10f4663e79f9dbb02218414b83d57c848cd3ff10`.

<!-- task-completion: 06.25 6313b0f5821e7ad53a057bbf1df184f584646c353c0594f8952bba2caddead88 -->
Implemented the pinned terminal resource/effect path through canonical ownership, projection, both renderer modes, ordinary wire services and physical clients. Immutable namespaced OSC 8 resources retain complete payloads across history, scrolling, reset, retained revisions and client resync. Per-view placement and capability reduction preserve producer palette/query/cursor authority and explicit plain-text fallback. `terminal.effects.state/claim/ack/policy` and `terminal.resources.policy` provide producer-owned policy and one delivery decision across competing views. Physical title, bell, progress and permitted passthrough use ordered output; clipboard adapters run in the selected client with exact input/result recovery files. Output metadata does not authorize workspace or filesystem commands.

The complete operation survives message/work chunks and live admission pressure. Pending delivery's default 2-MiB watermark is distinct from diagnostic history; explicit clipboard reply policy defaults to 1 MiB. Refused reply admission retains the same claim and complete result for policy adjustment, and successful completion releases live admission. Hyperlink policy retains its inspectable count/byte/per-link admission and complete-framing rejection semantics. Query promises and receipt storage are reserved before effects. Claimed queries retain their reply barrier without an arbitrary whole-operation deadline. Exit/EOF and ordinary cancellation now settle barriers even under capture pressure, drain retained tail/reply continuation, and separately report provider-abandoned reply bytes and runtime-discarded input. Stale ACKs, publication errors and uncertain disconnected effects remain visible without replay or lost recovery files. Client feedback distinguishes a stale server receipt from local adapter completion and preserves both server diagnoses.

Scope and exact resource/consumer semantics are recorded in the [native terminal effects contract](crates/plymux-native/TERMINAL-EFFECTS.md), [terminal lifecycle](modules/TERMINAL-LIFECYCLE.md), [resource-limit contract](doc/RESOURCE-LIMITS.md) and [detailed focused evidence](doc/06-25-EVIDENCE.md). The pinned matrix keeps SIXEL disabled; generic OSC 9 notifications and new image protocols are not advertised. OSC 9;4 progress is supported. Clipboard adapters accept explicit selection `c` and UTF-8 plain text without NUL; other selections/binary payloads receive an explicit refusal without substitution. The executable clipboard fixture does not establish desktop-specific interoperability.

Recorded source/build identity: baseline `10f4663e79f9dbb02218414b83d57c848cd3ff10` plus this task's working-tree implementation, Linux x86-64 GNU hybrid build, pinned Rust 1.98.1. The final normal package build and install passed:

```sh
CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package
python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0625-feedback-prefix
```

Final package contract: `d94e6bcdc9ac7f10b5fc96f6bc9916c2ddb99480a5dccdbdb807299f8d53767f`; installed executable SHA256: `8a5f1fec453564f0cdc610f7292d347c7472e6c428672e1a4a47e77c9e9d235c`. All 509 native source inputs and 215 installed files matched their recorded hashes. The preceding completion inspection confirmed current source/artifact/result identities. Final build and install logs are `/dev/shm/plymux-0625-feedback-package.log` and `/dev/shm/plymux-0625-feedback-install.log`, with full hashes in the detailed evidence.

Focused verification comprises **20 distinct passing Rust cases**, with zero failures/ignores in the passing runs. Cargo commands below used `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0621-target`; direct executable commands refer to the recorded test binaries. Unchanged results retain their individual build identities in the detailed evidence rather than being represented as reruns of the final binary.

```sh
cargo test --offline --locked -p plymux-terminal --test physical_effects
cargo test --offline --locked -p plymux-modules --test terminal_resources canonical_hyperlinks_palette_reset_and_retained_views_reach_both_renderers -- --exact --nocapture
cargo test --offline --locked -p plymux-modules --lib terminal::delivery::tests -- --nocapture
cargo test --offline --locked -p plymux-modules --lib terminal::retention::tests::orphan_effect_policy_reserves_query_growth_before_change_and_releases_completion -- --exact --nocapture
cargo test --offline --locked -p plymux-native --lib ordinary_client::clipboard::terminal_effect::tests -- --nocapture
cargo test --offline --locked -p plymux-native --lib ordinary_client::tty::tests::orderly_shutdown_frame_ack_restores_normally_without_hiding_input_or_restore_failures -- --exact --nocapture
cargo test --offline --locked -p plymux-native --lib ordinary_client::tty::effects::tests
/dev/shm/plymux-0621-target/debug/deps/plymux_native-c53e11ca5051c4e6 ordinary_client::physical_profile::tests::physical_extension_declarations_preserve_explicit_client_fallback --nocapture
/dev/shm/plymux-0621-target/debug/deps/plymux_native-c53e11ca5051c4e6 ordinary_client::tty::resource_projection_tests --nocapture
```

Those filters account for 4 physical, 1 canonical resource, 5 delivery, 1 orphan admission, 2 clipboard, 1 shutdown, 4 client receipt, 1 profile and 1 resource-wire cases. They cover complete 40,000-byte titles through 512-byte work budgets/three-byte writes, partial passthrough recovery, 600 effects beyond diagnostic/watermark boundaries, a retained 300,000-byte clipboard result and exact 400,009-byte OSC 52 reply, resource release, two views, capability fallback and ordinary-client restoration.

The final five-case delivery run passed in 0.64 seconds: actual natural exit and `terminal.cancel` preserve the complete tail, account for all 600 reports as 2,400 provider-abandoned reply bytes with zero runtime-discarded input, keep duplicate late ACKs stale and release admission after the remaining title ACK. Final provider test binary SHA256: `a0b72cdaf219cc977df158d6ce1557eb202cccb7cbdb13edcce1ad746f378aa9`; `/dev/shm/plymux-0625-cancel-final.log` SHA256: `dbb7897248492e602a3d6fa2298d60b963f98c5e0d5702cde5b6c72844637594`.

The final four-case client receipt run passed in 0.10 seconds. Its new stale-query regression uses a real clipboard worker, wire peer and physical client receipt state machine: exact 55,000-byte UTF-8 reply across 16-KiB reads, one reader invocation, separately labelled server/local outcomes, both server diagnoses, intact recovery bytes after teardown and continuing ordinary requests. Final native test binary SHA256: `e78ef2d5dcf66305c7e41141be4db11f2204dfb15b51ab67b5da486bae48b8e8`; `/dev/shm/plymux-0625-stale-feedback-after.log` SHA256: `a32f65d81ec60e93a10909b1fab02661d8d6aad294f1b4d254462831bee1f324`.

**Eight distinct installed cases passed, zero skips**, using installed entrypoints, real PTY producers and ordinary clients:

```sh
python3 scripts/terminal-effects-check.py --prefix /dev/shm/plymux-0625-prefix --output /dev/shm/plymux-0625-terminal-effects-attempt3.json --timeout 120
python3 scripts/terminal-effects-check.py --prefix /dev/shm/plymux-0625-final-prefix --case eof-pressure --output /dev/shm/plymux-0625-eof-installed-final.json --timeout 30
python3 scripts/terminal-effects-check.py --prefix /dev/shm/plymux-0625-final-prefix --case cancel-pressure --output /dev/shm/plymux-0625-cancel-installed-final.json --timeout 30
```

The initial six cases passed in 2.056 seconds on contract `10a3f17035b2f3c27563ecd12cac07995eccfd59e539a57a589c18ec4e237a43`: complete 80,008-byte title claims, one physical title/bell delivery across two clients, disconnected-claim fencing, default-denied and explicitly allowed clipboard effects with 184,024-byte payload/245,376-byte producer reply, complete 240,024-byte Unicode hyperlink with independent fallback, and exact client restoration without destroying the shared producer. Result SHA256: `9eeb82d2249f71dcbe10af9a7a518d80cd5d616a64131432b3405d391aabc9f3`.

The exit and ordinary-cancel pressure cases passed in 1.670 and 1.623 seconds on contract `926bc083558aeb227e78a149bd1fc94424f81416de0cba10935fab55c3801667`. Both views preserve `EOF25-TAIL-PRESERVED`; capture drains, all 2,400 reply bytes are accounted, late ACKs remain stale, no second-view replay occurs and live queues return to zero. Result SHA256 values are `52f8cfbae059ea14938501663e2e227fc4ec09017fcbebf470899a44459f4d9d` (EOF) and `154fd8932e92a9f05e4c9ce78d7698adee4c53acbe1ce686298640b1838b3e4f` (cancel). These installed results retain their actual builds: the final feedback repair changed only the client ACK feedback branch and its test fixtures, leaving server/provider, wire, resource and physical encoding inputs unchanged. No installed rerun after that repair is claimed.

The [validation record](doc/VALIDATION.md#validation-06-25), topic contracts, changelog, [capability ledger](doc/CAPABILITY-LEDGER.md), nine additive `component_0625` records in [capabilities](doc/capabilities.json), and matching E-05/E-08/E-10 records in [epics](doc/EPICS.md) and [epic data](doc/epics.json) already contain this delivery. Recorded static checks passed: task catalogue/render (383 tasks, 376 work units, no cycles), capability inspector (742 rows, 13 inventories, zero errors), matching additive epic records with all 30 statuses preserved, changed Markdown paths, harness syntax, whitespace and regenerated documentation manifest. Earlier failed reproductions, fixture attempts and build failures remain documented separately; they are not counted as passes.

All declared prerequisites are complete and there is no joint-work member. This records implementation completion only. **G06.5/G06.6 and final G12 acceptance remain pending.** Durable resource serialization/restore remains with 09.14/09.17 and 10.14, checked later by G09/G10/G12. Broader capability stages, epic statuses and monitoring owners remain open. No full suite, broad platform matrix, soak or comprehensive benchmark was run, and no extra tests were run during this tracker-recording step.
<!-- /task-completion: 06.25 6313b0f5821e7ad53a057bbf1df184f584646c353c0594f8952bba2caddead88 -->

<a id="todo-06-33"></a>
## 06.33 — Implement shared per-view ownership of interactive input sessions

### Completion recorded 2026-09-12

Canonical task: [06.33](TASKS.md#todo-06-33). Recorded at HEAD `2c8336309a7f34f643fc8d9cae51dda62423f9dc`.

<!-- task-completion: 06.33 1b8281adcc436d0516453c83a51b97190c44323119464ac1dee0b7de5dee7088 -->
Delivered one server-owned per-view interaction facility for Prefix, command entry, resource pickers and registered native modes. Public native policy/input hooks preserve actual contributor ownership, causal tickets, request/view/focus/source identities, exact input receipts and explicit completion/cancellation/failure states. Ordinary TTY clients mirror server state and dispatch full commands only after explicit submission. Independent views remain independently interactive; stale input cannot replay into another invocation or producer. Runtime editor-context, protected-review and continuously maintained classification/draft interfaces have concrete later integration owners.

Complete text and split-UTF-8 paste span transport chunks without newline execution or arbitrary total document limits. Fallible allocation and an inspectable optional aggregate byte policy govern live retained state. Exact resource-refused events can retry; receipt replacement, acknowledgment and release reclaim live admission. Prefix cancellation reserves native cleanup before retirement. Replaced cursor owners are reconciled by exact invocation before result release; publication pressure retains full recovery data and cleanup tokens, and newer cursor owners win. Native release returns `CleanupPending` while its token remains owned.

[Implementation, exact commands, result hashes and preserved earlier failures](doc/06-33-EVIDENCE.md) and [native contract](crates/plymux-native/INTERACTIONS.md) accompany the code. Source base: `2c8336309a7f34f643fc8d9cae51dda62423f9dc` plus the scoped 06.33 changes. Final installed SDK/native contract: `d94fae6d1787bae85a5737b58f4e4de9acd79e0b1ce117d332ac6ef7737bbb31`; all 517 package input fingerprints match the source cut. Installed executable SHA-256: `44ba0f402b48739c5a48c7bbdc97d5f2dc0883238de439aa63f12382350f4aa9`.

Focused checks actually passed, using `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0621-target` for Cargo:

- `cargo test --offline --locked -p plymux-native --lib interaction -- --nocapture`: 24 passed, 0 failed/ignored, 573 filtered, 0.02s.
- `cargo test --offline --locked -p plymux-modules --test interaction_hooks -- --nocapture`: 3 passed, 0 failed/ignored/filtered, 0.00s. Includes same-batch replacement, newer cursor preservation and one-record publication pressure/drain/retry.
- `cargo test --offline --locked -p plymux-modules --test content_discovery selector_ -- --nocapture`: 2 passed, 0 failed/ignored, 5 filtered, 0.01s.
- Reused unchanged `/dev/shm/plymux-0621-target/debug/deps/plymux_native-c53e11ca5051c4e6 ordinary_client::tty::tests::admitted_command_wait_errors_do_not_restore_dispatchable_drafts --exact --nocapture`: 1 passed at its recorded earlier build. Combined evidence contains 30 distinct focused cases.

`CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package` and `python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0633-prefix` completed successfully. After installation, `python3 scripts/interaction-check.py --prefix /dev/shm/plymux-0633-prefix --output /dev/shm/plymux-0633-cursor-interaction.json --timeout 30` passed all three physical-client cases with no skips in 2.382s: complete 110,821-byte multiline command paste, fast typeahead, independent views, once-only commands, 30 exact application bytes, cancellation, TTY restoration and producer survival through detach. Report SHA-256: `f58c7f6bfbb7abd3d40c8e4ec606f348ee4725386aa43790f72a9f9adbbcc2d5`; SDK identity and all three artifact hashes match.

Applicable topic contracts, six additive capability records and synchronized E-10/E-25 evidence are updated without closing their broader scope. Recorded static checks passed: capability ledger 742 rows/13 crosswalks/0 errors, prior-record preservation, scoped whitespace and all 109 documentation checksum entries. G06/G08.6/G12 remain pending; 06.55/06.56 and 08.31–08.41 retain concrete shell/draft/selected-engine consumers, and 08.36/10.21 retain dirty-document persistence. Only 06.33 is recorded complete. No extra tests ran during this tracker-recording step.
<!-- /task-completion: 06.33 1b8281adcc436d0516453c83a51b97190c44323119464ac1dee0b7de5dee7088 -->

<a id="todo-06-13"></a>
## 06.13 — Connect both Prefix strategies to ordinary client input

### Completion recorded 2026-09-12

Canonical task: [06.13](TASKS.md#todo-06-13). Recorded at HEAD `e7fbcf0ba1c1517d59b88121e81f2ce5d0c69b9c`.

<!-- task-completion: 06.13 7ace4c329603f1c3dda9f5b8cc404bf8be0f4f0097733b86a5bfc7cb3c9035b1 -->
Delivered ordinary level-specific Prefix recognition and single-prefix Up/Down target traversal through the shared native target services. Complete configured sequences retain their exact input; command prompts and pane defaults use the selected workspace object, occurrence, initiating root and revision. Case-sensitive `PREFIX+s` toggles stable current/previous session identities and `PREFIX+S` opens the private session picker in either strategy. Physical byte decoding remains separate from workspace dispatch. Ordinary/non-TUI and native inspection, selection, stepping and dispatch share those services.

The picker traverses all admitted rows beyond its 16-row preview and retains complete query/result documents across transfer chunks. Snapshot admission uses the actual `runtime.snapshot-bytes` policy. Rejection preserves prior text and exact unconsumed input; cancellation/acceptance/release reclaim live admission. Escape under full publication/query admission retains its consumed receipt, including after stale focus. Cleanup retry preserves a committed selection without repeating the switch. The TTY holds queued successors until cleanup retires the interaction and a fresh binding is observed; expected pressure does not detach it or stop an unrelated producer.

[Full focused evidence and build history](doc/06-13-EVIDENCE.md), including [picker lifecycle repair](doc/06-13-EVIDENCE.md#picker-repair) and [Escape/input resumption repair](doc/06-13-EVIDENCE.md#escape-repair), preserves the actual commands, repaired failures and historical artifact identities. Base source is `e7fbcf0ba1c1517d59b88121e81f2ce5d0c69b9c` plus these scoped working changes, with Rust 1.98.1 (`48a229ceaefd4985c50990b14116b6d856af0985`), Linux x86-64 GNU, Cargo test profile, debug information and overflow checks enabled.

The final affected commands were:

```sh
CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target cargo test --offline --locked -p plymux-native --lib prefix_selector_cleanup_pressure_keeps_receipt_and_retires_input_address_before_resume -- --nocapture > /dev/shm/plymux-0613-picker-client-repair-final.log 2>&1
CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target cargo test --offline --locked -p plymux-modules --test session_actions --test session_picker_keys -- --nocapture > /dev/shm/plymux-0613-escape-module-final.log 2>&1
```

Both exited zero: one native case passed in 0.13s (54.41s build, 601 filtered), and 11 session cases plus one decoded-key case passed in 0.10s/0.07s (27.55s build, none ignored/filtered). These 13 cases verify 40-row navigation, exact 135,003-byte queries, active/stale Escape with a one-record publication queue, query refusal/retry, committed acceptance, generic release, uncertain-result ownership, repeated admission reclamation and the next usable input serial. The native case checks cancelled/accepted outcomes with 90,000-byte queries and exact retained focus. The final identity record `/dev/shm/plymux-0613-escape-identity.json` has SHA-256 `89b65143773631d3fc78dedcc162e5b5b9a100a76ff0b87c8179ef74006c7b38`; its twelve source/build/log hashes were matched during completion review. Final native/module logs have SHA-256 `4f9d7c20f91180c8a8472fd6dc76981b31aa1856316485084441c1d258acde3d` and `0043ee32d55a5d625849c67be430b68b2daeb5157277a82974c9865d174d759e`.

Earlier valid component evidence records 31 distinct cases across Prefix recognition, native/wire command parity, target scope and pane/session defaults; the final affected cases overlap that record and are not an additional independent total. The bounded installed command `python3 scripts/prefix-input-check.py --prefix /dev/shm/plymux-0613-prefix --output /dev/shm/plymux-0613-physical.json --timeout 30` passed five cases, zero skips, in 12.673s on hybrid contract `c63a82f60bfbdc232f8a1b36f7f95a2dea39a305c734c45d1be62c87a38a8ac5`. Two actual TTYs exercised three levels, a 17-token sequence, both strategies and independent session navigation; the original producer received exactly 30 ordinary bytes and no Prefix/picker bytes, and both TTYs restored. That installed result predates the later picker repairs; their focused results above establish the changed paths.

Applicable Prefix/client/resource contracts, ten additive capability components and matching E-10/E-25/E-28 records are updated. Existing static review reports 742 capability rows, 13 crosswalks, zero errors and acceptance unexecuted; prior evidence/statuses are preserved, links resolve, whitespace passes and the 110-file documentation manifest verifies. No extra tests ran during this tracker-recording step.

G06.4/G12 remain pending. Concrete later owners are 06.14 for timing/precedence/literal forwarding, 06.15 for remaining lifecycle/public parity, 06.30 for richer command UI, 06.31 for the full effective default inventory/configurable action maps and 06.36 for complete context-switcher workflows. This completion does not close those tasks, broader capabilities or epics.
<!-- /task-completion: 06.13 7ace4c329603f1c3dda9f5b8cc404bf8be0f4f0097733b86a5bfc7cb3c9035b1 -->

<a id="todo-06-14"></a>
## 06.14 — Define Prefix timing, mode precedence, and literal forwarding

### Completion recorded 2026-09-12

Canonical task: [06.14](TASKS.md#todo-06-14). Recorded at HEAD `2292321f34abaa5849ccd90cead4ed63fb437ba4`.

<!-- task-completion: 06.14 51f8c065383ffcce1fede293fa29bd1961f5d5c8c1b09ce90169ea59a8578e57 -->
Delivered shared-clock Prefix recognition and invocation expiry, deterministic partial/repeated sequence handling, explicit ambiguity/unknown-key/cancellation outcomes, and per-view ownership. Eligible context policies run before outer Prefix/picker actions while preserving exact sequences, case and modifiers. Timeout consumes the boundary input without executing a command or forwarding it to an application; custom timeout documents remain recoverable.

`PREFIX+b` and ordinary `view.input` kind `prefix-literal` send the complete initiating decoded sequence to its captured producer. A 64-key work quantum yields with an exact request continuation, frozen lease and accepted/remaining counts. Host publication admission, provider reply/capture pressure and continued canonical publication retain input for exact retry. Recoverable resource diagnoses survive native/wire translation; representation overflow and capture faults remain distinct failures. Cancellation/stale outcomes report actual accepted and discarded portions, retire the command serial and never retarget the suffix. Successful work releases live sequence admission, and TTY retries fence later physical input.

[Full implementation and focused evidence](doc/06-14-EVIDENCE.md), including [timing/attach repairs](doc/06-14-EVIDENCE.md#timing-and-attach-repair) and [capture/publication admission repair](doc/06-14-EVIDENCE.md#publication-admission-repair), preserves original failures, focused repairs, build identities and reuse boundaries. Base source: `2292321f34abaa5849ccd90cead4ed63fb437ba4` plus scoped 06.14 changes; Rust `1.98.1 (48a229cea 2026-09-01)`, Linux x86_64, default features, unoptimized debug test profile. G05.1–G05.4, 06.13 and 06.33 prerequisites were complete; no joint-work members are declared.

All recorded Cargo commands used `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target`:

| Exact command after the environment prefix | Recorded passing result |
| --- | --- |
| `cargo test --offline --locked -p plymux-native --lib prefix_` | 30 passed, 582 filtered, 0 ignored; 0.21 s. |
| `cargo test --offline --locked -p plymux-native --lib interaction::tests::` | 17 passed, 593 filtered, 0 ignored; 0.02 s. |
| `cargo test --offline --locked -p plymux-modules --test prefix_precedence` | 4 passed, 0 filtered/ignored; 0.01 s. |
| `cargo test --offline --locked -p plymux-modules --test session_actions escape` | 2 passed, 9 filtered, 0 ignored; 0.05 s. |
| `cargo test --offline --locked -p plymux-native --lib literal_prefix` | Final affected run: 6 passed, 607 filtered, 0 ignored; 0.06 s. |
| `cargo test --offline --locked -p plymux-modules --lib publication_admission_keeps_input_serial_until_complete_cut_and_capacity_release` | 1 passed, 53 filtered, 0 ignored; 0.01 s. |
| `cargo test --offline --locked -p plymux-modules --lib eligible_history_pin_release_resumes_exact_hyperlink_operation_and_suffix` | 1 passed, 53 filtered, 0 ignored; 0.01 s. |
| `cargo test --offline --locked -p plymux-modules --test terminal_input capture_pressure_still_allows_streaming_paste_cancellation` | 1 passed, 4 filtered, 0 ignored; 0.06 s. |
| `cargo test --offline --locked -p plymux-terminal --test retention_policy live_limits_distinguish_metadata_canonical_and_record_pressure_and_retry_exactly_once` | 1 passed, 1 filtered, 0 ignored; 0.00 s. |

These overlapping runs establish 53 distinct component cases using valid unchanged earlier evidence. They include exact deadlines with both timer orders, independent roots, context-action precedence and once-only callback failures, complete Unicode timeout results, all 447 bytes across three 149-key operations, cancellation/stale cleanup after 64 of 91 keys, real host queue pressure and provider metadata exhaustion/release, duplicate suppression, complete source publication and paste cancellation. The older history fixture was repaired to drain and verify its exact DSR reply before expecting capture readiness; its final affected run passes. No full suite, installed package rebuild, platform matrix or broad campaign ran for this item.

Completion inspection matched all 18 affected Rust source hashes and the final artifact/log identities. Final source manifest `/dev/shm/plymux-0614-publication-sources.sha256`: `03ab3cf6eb8d45a00d8a3686e7fcc72d02ec3837eb0f9480e6ccc48e97018086`. Final native test binary: `6db97947b345c0f4aab46f910ac417ff29be82d231cb94df5b81b245301a4c7b`; final module test binary: `ef0ef96b70cb5ca72596b5a0a02f3e0b46235a4a60731421151367fb209b9cef`. The final literal log has SHA-256 `511c592c68363105426f922a460dd545f9ecf45db463b029b500f0a9bc189e3f`; the real publication-admission log has SHA-256 `cbbf26f33e18fd62129a1b4707f827777e98157489283746d7b67a9c2ee3bba7`. The linked evidence identifies each successive build separately.

Applicable Prefix/client/resource/history contracts, Q-16, five capability components and synchronized E-10/E-25/E-28 records are updated without closing broader scope or replacing prior evidence. Recorded static validation passed: 742 capability rows, 13 crosswalks, zero errors with acceptance unexecuted; 45 scoped links/anchors; matching capability/epic mirrors; whitespace; and the 111-file documentation manifest.

G06.4/G12 remain pending. Concrete later owners are 06.15 for broader lifecycle/native/ordinary parity, 06.31 for the complete effective binding inventory and configurable action maps, 08.31–08.41 for actual editing engines, 08.28–08.30 for first-party workflow integration and G08.6 for integrated editor behavior. Only 06.14 is being recorded complete. No additional tests ran during this tracker-recording step.
<!-- /task-completion: 06.14 51f8c065383ffcce1fede293fa29bd1961f5d5c8c1b09ce90169ea59a8578e57 -->

<a id="todo-06-30"></a>
## 06.30 — Ship the terminal command and target-selection interface

### Completion recorded 2026-09-12

Canonical task: [06.30](TASKS.md#todo-06-30). Recorded at HEAD `af060cc3ad094a75bf36c1254a528d713d41f806`.

<!-- task-completion: 06.30 b5f087e92ef1f7c1e14964073823964c72e415de2a067e0f0c47189edc4de37d -->
Delivered the [ordinary command interface](crates/plymux-native/COMMAND-PROMPT.md): public catalogue discovery and complete help, typed hierarchy/view/profile selection with exact retained identities, explicit submit/cancel, and independent shared revisioned UTF-8 prompt text, cursor, selection and undo/redo. The ordinary parser and registered dispatch execute the commands; assistance never forwards prompt text to the producer. Stale selections and conditional replacement conflicts preserve the command for explicit correction.

[Live accepted-command history](crates/plymux-native/COMMAND-HISTORY.md) records exact accepted arguments, target, causal/client context, revisions and outcomes at shared dispatch. Public inspection preserves established result representations and transport/logical-client privacy. Independent history job observation preserves caller receipts and relinquishes live admission after completion; explicit record release returns retention capacity. Internal input/render/cleanup services do not consume user history quota. Admission refusal precedes effects and reports `effect:none`; uncertain or already committed effects retain their recovery state.

Complete data crosses page/message boundaries: target cuts use private anonymous files with explicit storage and metadata admission, editor policy preserves exact refused input and undo, and command documents carry full help, prompt text and profile results. Focused cases preserve all 1,137 targets over repeated pages, 156,000-byte help, 140,000-byte replacement, 1.2MB history data, 259 release/reuse cycles and complete profile results with 16,400 layout leaves beyond 1MiB.

[Full commands, build identities, result hashes and preserved failed attempts](doc/06-30-EVIDENCE.md) record **24 distinct passing component cases**, reusing valid unaffected results. The exact executed filters on `/dev/shm/plymux-0613-target/debug/deps/plymux_native-c53e11ca5051c4e6` were `command_editor_` (5 passed), `command_assist_` (3 passed; final rerun also passed), `command_history_ --nocapture` (5 passed), `complete_profile_and_blueprint_round_trip_beyond_former_topology_bounds` (1 passed), `core_catalog_pages_preserve_all_fields_filter_access_and_invalidate_on_withdrawal` (1 passed), and `retained_jobs_have_independent_interests_and_cancellation_preserves_effect_uncertainty --nocapture` (1 passed).

The service checks used:

```sh
CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target cargo test --offline --locked -p plymux-native --lib command_prompt_
CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target cargo test --offline --locked -p plymux-native --lib command_prompt_replace_
```

The first service run recorded six passing target/catalog/wire/rendering cases and two fixture failures. Those two replacement fixtures were corrected and the affected filter passed both cases, zero failures, in 0.01s. The final replacement/assistance binary SHA-256 is `cc9fb880689fbc434396233f1d125ae40357b5df0f9a3e104220f9c02e3c2fff`; earlier valid checks retain their separate identities in the linked record. Failed or terminated attempts are not counted as passes.

Source base: `af060cc3ad094a75bf36c1254a528d713d41f806` plus scoped changes; Rust 1.98.1, Linux x86-64 GNU. Package build and fresh-prefix installation passed:

```sh
env -u CARGO_TARGET_DIR CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package
python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0630-prefix
python3 scripts/interaction-check.py --prefix /dev/shm/plymux-0630-prefix --output /dev/shm/plymux-0630-command-assistance.json --case command-assistance --timeout 30
```

Installed hybrid contract: `2d0b21122516f0991d1cf2207f46bafe2c9c57b137d31cd252345d2b6fc0bfe6`. The installed check passed **two physical cases**, no skips, in 2.197s: Tab/F1/F2, exact parent selection, physical cursor/undo edits, exactly one creation, independent peer input, F3 inspection, cancellation and restored terminals. The original producer received exactly the 33 ordinary-input bytes `PEER30-ORDINARYAFTER30-ASSISTANCE` and survived detach until explicit stop. F3 inspected the first accepted record; separate native/service cases establish new-command recording. Report SHA-256: `51b55ebb16924a9a2fdaac341c16f2463eb8810b1ecb42ad5f211a795e342311`. Completion inspection matched all 535 native inputs, 216 installed files, three harness inputs and recorded log hashes without rerunning tests.

Applicable topic documents, twelve additive capability records, the matching E-10 Markdown/JSON component, validation record and 112-file documentation manifest are updated. Prior evidence and broader stages are preserved. Recorded static validation found 742 capability rows, 13 crosswalks and zero errors (`acceptance_executed:false`), with valid scoped links and whitespace.

G06/G12 gates remain pending. 06.55/06.56 own contextual routing and separate pending-draft/handoff, 06.57 visit navigation, 08.31–08.41 concrete inherited/overridden Vim/Emacs/nano engines, 08.32/08.36 Vim/review operations, and 09.22 durable history. No broader capability or epic is marked complete. Only 06.30 is recorded here; no tests ran during this tracker-recording step.
<!-- /task-completion: 06.30 b5f087e92ef1f7c1e14964073823964c72e415de2a067e0f0c47189edc4de37d -->

<a id="todo-06-34"></a>
## 06.34 — Implement simultaneous session subscriptions and independent view choices

### Completion recorded 2026-09-12

Canonical task: [06.34](TASKS.md#todo-06-34). Recorded at HEAD `e046a911c5fff88d8f4216abcf87898931574ca5`.

<!-- task-completion: 06.34 206eeaca845f19c94217889681260f733fca08b7a28150fb44ec3697f30f75eb -->
Implemented concurrent ordinary semantic, full-snapshot presentation and regional frame interests in the shared model subscription registry, with explicit connection/subscription/target/view ownership. The persistent reference client consumes two sessions over one real connection and supports subscribe, next, pause, resnapshot/resync and unsubscribe. Addressed window selection, focus, layout, zoom, wrapping and exactly-once input remain independent across occurrences and clients. Closing or pausing an interest releases only its own capture/frame authority; stale handles and old acknowledgements cannot retarget input or resume a removed stream.

The former eight-wire/64-native population ceilings are replaced by the existing live `runtime.client-subscriptions` operator policy (zero means no count ceiling). Metadata and captures use inspectable snapshot/presentation admission; complete semantic cuts use private files and complete regional coverage continues through packet/metadata/glyph chunks. The reference client's explicit next-batch watermarks permit admitted cuts to finish, release consumed storage, and expose stream-local gaps with resnapshot recovery. Expected quota, storage and stale outcomes preserve unrelated interests and owned producers. Final review also repaired paused resnapshot cancellation incorrectly reporting active.

[Detailed focused evidence](doc/06-34-EVIDENCE.md) records exact commands, repaired failures, artifact identities and valid result reuse. Recorded component checks, with zero failures/ignored cases in their passing runs:

- `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target cargo test --offline --locked -p plymux-native --lib semantic::tests`: 7 passed, including 70 interests, shared quota/retry, isolated file failure, native pause/closure, retargeting and resource-owner retirement.
- The same Cargo prefix with `--lib client_services::regions::`: 9 passed, including complete glyph/provenance/deep-metadata continuation. The two `client_services::regions::registry_tests` cases were rerun on the final native test artifact after identity/pause changes; both passed.
- Native artifact `/dev/shm/plymux-0613-target/debug/deps/plymux_native-c53e11ca5051c4e6` ran `endpoint_wire::tests::welcome_reports_actual_subscription_admission_without_a_packet_count_ceiling --exact` and `endpoint_wire::client::duplex_tests::duplex_subscription_admission_accepts_unlimited_and_large_operator_policy --exact`: both passed. Artifact SHA256 `4dda26547f66664cb0d9f582ef78188b36f88868a1b53176371104264790dbf9`.
- `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target cargo test --offline --locked -p plymux-modules --test presentation_subscriptions presentation_pause_resnapshot_and_unsubscribe_preserve_other_stream_authority -- --exact`: final repair passed 1/1 in 0.01 seconds; SHA256 `3f032a18f730d947b279ffb5e523047ffdf6414902b677ef6dc4d2e9b0225fe6`. Earlier passing `stream_capacity_connection_scope_and_cleanup_are_bounded --exact` and `replacement_commit_cancel_expiry_and_independent_receipts --exact` results remain valid outside that response-label repair, as detailed in the evidence.
- `python3 -B scripts/reference-subscriptions-unit.py`: 7 passed, covering complete oversized/interleaved cuts, cumulative admission release, local pressure/storage gaps, batch fences and actual pipe newline/EOF input.

The normal Linux x86-64 GNU hybrid package was built and installed with runtime configuration and engine switching enabled:

```sh
env -u CARGO_TARGET_DIR CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package
python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0634-prefix
python3 -B scripts/simultaneous-subscriptions-check.py --prefix /dev/shm/plymux-0634-prefix --output /tmp/plymux-0634-simultaneous-final.json --timeout 60
```

Final installed result: five cases passed, 412 recorded commands, 8.356 seconds, no skips. It preserves exact 34,800-byte source, all 24 ordered updates while stdin is partial, 864/480 cells across 36/20 regions, independent same-window layout/zoom/wrapping and exactly-once addressed input. Cleanup leaves both connections with zero roots/views/subscriptions/metadata and zero snapshot retained bytes; all four original producer/resource/home identities survive.

Source base is `e046a911c5fff88d8f4216abcf87898931574ca5` plus the scoped working changes. Final native contract is `f602b2d649cbcdff5d2514eaf05d59422cb70d1e44a4dd0a6e809a22d76879c4`; all 536 native inputs, 602 package inputs and 216 installed files matched their recorded hashes. Package manifest SHA256 is `109769c96162c29f628a7f0f86ff02d2260e7f0dc8c844cfde415fc669ea2db8`; final JSON result SHA256 is `be06d294c7de58b18015fd726b443018c3cb0e7fae07a502e45c5e08448cf441`. The completion inspection confirmed those identities against the actual tree and reused valid checks rather than rerunning them.

Applicable client protocol/surfaces and implementation contracts, 12 [capability component records](doc/CAPABILITY-LEDGER.md), E-29 Markdown/JSON evidence, [validation record](doc/VALIDATION.md) and documentation checksums are updated. Earlier evidence, epic status and broader capability stages remain unchanged. Recorded static inspection reports 742 planned capability rows, 13 crosswalks and zero errors; task metadata, local links, whitespace and the 113-file documentation manifest passed. G06.7 and G12 remain pending; 06.35–06.38 own auxiliary/switcher/action integration, 06.59/06.71 retained-command/watch/output workflows, and 11.07 SDK delivery. No full suite or broad campaign ran, and no tests were rerun during this tracker-recording step. Only this task is being recorded complete.
<!-- /task-completion: 06.34 206eeaca845f19c94217889681260f733fca08b7a28150fb44ec3697f30f75eb -->

<a id="todo-06-35"></a>
## 06.35 — Implement separately presented auxiliary surfaces and size negotiation

### Completion recorded 2026-09-12

Canonical task: [06.35](TASKS.md#todo-06-35). Recorded at HEAD `46f01244638b7739a962ce133f04abcd7fd38753`.

<!-- task-completion: 06.35 9a82dca7bbf39610b2617e705fffe302019893b8575be62f269f2027859fc19b -->
Delivered ordinary connection-private auxiliary content surfaces through `surface.open/describe/subscribe/poll/update/resize/close`. Typed invocation, authoritative query/highlight, optional origin, explicit action destination, popup/panel/native negotiation and independent revision-fenced cell geometry coexist with the underlying session streams. The installed TTY adopts the content selector into a 44 by 16 popup while the reference client consumes the same feature as a semantic model; other clients and producer geometry/content remain unchanged.

Complete inventories, queries and frames continue beyond work/packet chunks through retained anonymous-file cuts, model pages, frame coordinates and command documents. Inspectable live surface/subscription and snapshot-byte policies release admission on replacement/close/disconnect. Acceptance reserves its receipt before navigation, preserves exact queries and actual notification failures after origin invalidation or cursor-publication pressure, and supports describe/poll/close/identical retry without repeating the committed action. Cleanup preserves its recovery identity and never shuts down an unrelated producer.

[Implementation, exact commands, preserved failures and result identities](doc/06-35-EVIDENCE.md), including the [acceptance lifecycle repair](doc/06-35-EVIDENCE.md#acceptance-repair), record focused verification. Final affected checks, with zero failures or ignored cases:

- `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target cargo test --offline --locked -p plymux-native --lib auxiliary -- --nocapture` — 6 passed in 0.18s, including exact 123,000-byte acceptance and 165,000-byte cancellation queries, pre-effect admission refusal, committed notification errors, all three cleanup recovery routes, released ownership and TTY background/clipping/admission behavior.
- `CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/dev/shm/plymux-0613-target cargo test --offline --locked -p plymux-modules --test auxiliary_surfaces` — 4 passed in 0.02s, including the complete 23-item inventory, 22,113-cell canvas, large exact Unicode query, stale geometry and repeated acceptance into its own origin with receipt release.
- Valid unchanged evidence is reused for `python3 -B scripts/reference-surfaces-unit.py` (2 passed) and the exact regional chrome test identified in the evidence (1 passed); their original build identities remain recorded.
- `env -u CARGO_TARGET_DIR CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /dev/shm/plymux-0621-package` and `python3 scripts/plymux-package.py install --image /dev/shm/plymux-0621-package/image --prefix /dev/shm/plymux-0635-accept-prefix` — passed.
- `python3 -B scripts/auxiliary-surfaces-check.py --prefix /dev/shm/plymux-0635-accept-prefix --output /tmp/plymux-0635-accept-installed.json --timeout 60` — 6 installed cases passed, 248 commands, 3.928s, zero skips. Complete model/frame/query continuation, count-admission reuse, private revisions, acceptance replay and simultaneous physical popup/native semantics preserve continuing producer output and exactly `AFTER35` application input.

Build identity: base HEAD `46f01244638b7739a962ce133f04abcd7fd38753` plus scoped 06.35 changes; Linux x86_64 GNU, Rust 1.98.1, optimized hybrid package with overflow checks/unwinding and runtime configuration/engine switching. Final native contract `8f79d478a0bc2fd82d34c3d4c147152ce6f141467698b0079ad894ec9f1b41e1`. Completion inspection matched all 539 native inputs, 605 package inputs and 216 installed files to their recorded hashes. Final installed report SHA-256: `6f4ead83326bb92b7891452e295dd9c33e7316781b9e27429784f2d490786b71`. The initial package/evidence is preserved separately; the usable repaired prefix is `/dev/shm/plymux-0635-accept-prefix`.

The [surface contract](crates/plymux-native/AUXILIARY-SURFACES.md), authoritative client topics, 19 [capability component records](doc/CAPABILITY-LEDGER.md), matching E-28 Markdown/JSON and [validation record](doc/VALIDATION.md) are updated. Recorded static checks pass: 742 planned capability rows, 13 crosswalks, zero errors, scoped links/E-28 mirror, whitespace and the 114-file documentation manifest. Earlier evidence and broader statuses remain intact. G06.7/G06.8 and G12 stay pending; 06.36/06.37/06.38 own switcher/input integration, 06.63 buffer workflows, 06.68 menu/utility models, and Group 08 concrete editing engines. No full suite or extra tests ran during this tracker-recording step. Only 06.35 is being recorded complete.
<!-- /task-completion: 06.35 9a82dca7bbf39610b2617e705fffe302019893b8575be62f269f2027859fc19b -->

<a id="todo-06-38"></a>
## 06.38 — Integrate surface input, focus, stale actions, and disconnect cleanup

### Completion recorded 2026-09-12

Canonical task: [06.38](TASKS.md#todo-06-38). Recorded at HEAD `3926e3f5eea65a2f379104c4778c05c373bbd7fa`.

<!-- task-completion: 06.38 8a9523da8cb148ef49e499b3f508e7ecce79ccf9b8527121388b94740abc338a -->
Implemented connection/origin-scoped auxiliary focus leases, captured origin/return bindings, explicit destination effects, and sequenced surface input over the shared native interaction store. Ordinary clients and native plugins observe the same retained lifecycle and explicit coalescing gaps. Exact latest retries return their original outcomes; stale or altered input cannot replay into an application. Accept/cancel, target/provider/origin invalidation and disconnect release only owned interests. Conditional focus restoration respects newer choices, and reconnect allocates fresh identities. Query, focus, pending actions and receipts are ephemeral; presentation and relative geometry are separate saveable preferences.

Complete query/result text continues across packet and page chunks. Live snapshot admission covers metadata and retained receipts; replacement and close/disconnect release their charges. Ended selectors preserve exact query and notification outcomes until explicit release. Storage/publication refusal retains actionable recovery, and poll retries publication without replaying input. The final TTY repair handles translated lifecycle `resource_limit`: adoption refusal leaves the original selector and input owner usable, then a paced retry adopts that same owner without replay or client exit.

[Detailed implementation, boundary review, exact commands and preserved failures](doc/06-38-EVIDENCE.md) and the [native service contract](crates/plymux-native/AUXILIARY-SURFACES.md) accompany the implementation. Source base is `3926e3f5eea65a2f379104c4778c05c373bbd7fa` plus the scoped task changes; Rust 1.98.1, Linux x86_64 GNU. Passing focused evidence, with zero failed/ignored cases in these runs:

- `cargo test --offline --locked -p plymux-native --lib interaction::surfaces::tests -- --nocapture`: 5 passed; focus/return chains, 96 admission/release cycles, origin closure and acceptance reconciliation.
- `cargo test --offline --locked -p plymux-native --lib content_cleanup -- --nocapture`: 6 passed; exact accepted/cancelled queries and outcomes, publication-pressure cleanup, storage failure and retained-query publication recovery.
- `cargo test --offline --locked -p plymux-native --lib ordinary_client::tty::resources::tests -- --nocapture`: 7 passed; focus epochs through retry/paste and confirmed release before ordinary input resumes.
- `cargo test --offline --locked -p plymux-modules --test surface_lifecycle --test auxiliary_surfaces -- --nocapture`: 9 passed; real providers, independent surfaces/subscriptions, target/origin closure, fresh reconnect identities and repeated 132,000-byte-query lifetimes through constrained live admission.
- `python3 scripts/reference-surfaces-unit.py`: 5 passed; exact 125,000-byte query and result continuation over 4-KiB packets, stale focus and cancellation.
- Final repair: `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 cargo test --offline --locked -p plymux-native --lib adoption_ -- --nocapture`: 2 passed, 659 filtered, 0.03s after a 50.44s affected build. Actual second-stage lifecycle refusal preserves a 100,800-byte query and original-owner physical input while pressure remains, retries adoption and returns admission to baseline. The TTY's actual recovery entrypoint preserves a 90,000-byte query through both resource-limit and backpressure outcomes.

Initial Cargo commands used the historical target/flags recorded in the detailed evidence before the concurrent storage-policy update. The final repair built on disk with one job after disk/memory checks. Its native test binary SHA-256 is `b343b4b5fd4ae7c5663db9866329781cb7cb88341b7fac354af5db18deeb16bf`; all 442 recorded crate/vendor source inputs match. `target/evidence-0638/adoption-recovery-build.json` records the command, inputs and result (SHA-256 `b836745cd9f32c54e732922915ed3d75411a13177e6aaa05b46c045344703102`).

The preceding installed component build has native contract `163e977ae083fd35fdb4a0c3cae7f4a4630a0c2c0dccde8a6170519d0661b85c`. `python3 scripts/surface-lifecycle-check.py --prefix /dev/shm/plymux-0638-prefix --output /tmp/plymux-0638-installed-lifecycle.json` passed 2 cases, 51 commands, 1.354s; `python3 scripts/auxiliary-surfaces-check.py --prefix /dev/shm/plymux-0638-prefix --output /tmp/plymux-0638-installed-surfaces.json` passed 6 cases, 249 commands, 3.942s; no skips. These exercise complete model/frame/query continuation, explicit acceptance, simultaneous physical popup/native semantics, continuing producer output and exact resumed application input. The verified image was subsequently copied to `/mnt/plymux/target/install-0638`, with all 216 installed files matching its manifest. Reports/build records remain under `target/evidence-0638`. This installation predates the final TTY adoption repair; its valid results are retained under their original build identity, supplemented by the two affected-source regressions above.

Applicable topics, 19 additive capability records, the three opening-row repair records and synchronized E-28/E-29 component evidence are updated without promoting broader scope. Prior static checks passed: capability inspector 742 rows/13 crosswalks/zero errors, scoped relative links and all 115 documentation hashes. G06.7/G06.8, G08 concrete editing-engine intersections, G09 durable exclusions and G12 final installed acceptance remain pending. 06.36/06.37 own real switcher/buffer consumers; 06.63/06.68 retain their complete editing/utility workflows. Only 06.38 is recorded complete. No extra tests ran during this tracker-recording step; prior evidence and unrelated user changes are preserved.
<!-- /task-completion: 06.38 8a9523da8cb148ef49e499b3f508e7ecce79ccf9b8527121388b94740abc338a -->

<a id="todo-06-36"></a>
## 06.36 — Ship private workspace and session context switchers

### Completion recorded 2026-09-13

Canonical task: [06.36](TASKS.md#todo-06-36). Recorded at HEAD `6b102a02d764fa8793033d2b18e8d925b6043d43`.

<!-- task-completion: 06.36 b6b2001cf1c16b7734ae98ce7d53d48f32babe3a15ed3085537b25812647a096 -->
Implemented the real workspace/session hierarchy provider and private switcher controls over the ordinary shared surface lifecycle. Complete hierarchy rows retain stable object/home/occurrence identities, full names, depth, expansion, highlight/current selection and live/changed/deleted status. Filtering searches collapsed descendants; refresh publishes a new cut and stale rename/move/delete actions reject identity substitution. The captured initiating root and workspace scope remain authoritative throughout interaction.

Installed TTY `PREFIX+S` adopts the same input owner into an independently sized 44 by 16 popup; `PREFIX+s` uses the native current/previous stable session pair for that navigation context. Semantic/reference actions distinguish session selection, retargeting the captured root and opening another addressable view, with explicit destination binding. Adding subscriptions and moving owned content remain separate commands. Cancellation, stale cleanup and committed acceptance preserve exact query/outcome until release, respect newer focus and leave unrelated clients, subscriptions and producers running.

The complete hierarchy/traversal and retained input/results use inspectable `runtime.snapshot-bytes` admission; surface/subscription counts use existing live operator policy. Pages, packets and frame windows are delivery chunks, not total workload ceilings. Exact query/result documents continue across packets, pending publication retains its consumed input, and cancellation/close returns live admission. Repeated completed work does not accumulate quota charges. Native `LimitExceeded`, resource and stale outcomes remain explicit rather than becoming silent success or producer shutdown. Package/native build entrypoints now honor one Cargo job without incremental caches, and the complete package build no longer inherits an arbitrary two-minute total deadline.

[Detailed implementation, resource review, preserved failures and exact results](doc/06-36-EVIDENCE.md) and the [ordinary surface contract](crates/plymux-native/AUXILIARY-SURFACES.md) accompany the delivery. Source base: `6b102a02d764fa8793033d2b18e8d925b6043d43` plus scoped working changes; Rust 1.98.1, Linux x86_64 GNU. Eight distinct focused checks passed, with no failures or ignored cases in their passing runs:

- With `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`, `cargo test --offline --locked -p plymux-modules --test session_actions hierarchy_ -- --nocapture`: 3 passed, final run 0.04s. Complete hierarchy, collapsed search, private scope, rename/refresh fencing, separate open-view, 24 candidates across seven-row pages, an exact 175,000-byte query and three release cycles under a one-surface policy, including generic cancellation.
- `target/0638-recovery/debug/deps/session_actions-e291819c4e300d0b TEST --exact --nocapture`, separately for `picker_crosses_preview_chunks_preserves_pair_until_accept_and_releases_admission`, `unavailable_previous_identity_never_substitutes_another_occurrence`, and `picker_query_pressure_preserves_unconsumed_input_for_exact_retry`: 3 passed. The first also passed after the final accounting/cancellation repair. Final session test binary SHA-256: `f9c0543a1d243246798befa6b17f92cc03d94db0d9d5490ef9e1315ea5dcf105`.
- With the same Cargo environment, `cargo test -p plymux-native --lib session_hierarchy_popup`: 1 passed. `target/0638-recovery/debug/deps/plymux_native-6440a9ce33791e5c ordinary_client::tty::resources::tests::auxiliary_popup_adoption_retries_pressure_without_reopening_or_replaying_input --exact --nocapture`: 1 passed. TTY test binary SHA-256: `d926ee0da015042c9cbda80a7f348f81fe9c20d9ac060567d4e25bcd7ff98280`; this binary precedes provider-only repairs but has the final changed TTY code.

The hybrid package was built and installed on disk:

```sh
CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /mnt/plymux/target/package-0636
python3 scripts/plymux-package.py install --image /mnt/plymux/target/package-0636/image --prefix /mnt/plymux/target/install-0636
python3 scripts/context-switcher-check.py --prefix /mnt/plymux/target/install-0636 --output /mnt/plymux/target/evidence-0636/installed-context.json
```

Installed result: 2 cases passed, 277 ordinary commands, 7.501 seconds, no skips. Verified 21 visible hierarchy rows across seven pages, exact 147,000-byte Unicode query transfer, collapsed nested search, stale rename rejection/revalidation, distinct open-view/retarget behavior and physical Prefix S/s. The 44 by 16 popup coexists with another client and two continuing subscribed producers; zero picker bytes reach either producer, cancellation frees admission and detach restores the physical terminal. Original ownership remains intact. Contract: `b940af711207733e1b4657cac77f01f5199a4252d585fb49ab53df9263f11cd4`; all 544 native source inputs, 219 installed artifacts and recorded harness inputs matched during completion inspection. Build, install, identity and result records remain in `target/evidence-0636`, with the runnable prefix at `target/install-0636`.

The initial surface revision failure was repaired before the affected checks passed. The installed fixture's initial wrong ID-kind failure and stopped/timeout build attempts remain recorded separately; none is counted as passing evidence. Combined implementation verdict: passed for the hierarchy provider and both installed ordinary client entrypoints, reusing valid preceding native/session/lifecycle evidence without another broad campaign.

Applicable client surfaces, named entry, Prefix routing and implementation contracts are updated, together with six additive capability component records, synchronized E-28/E-29 records, changelog and validation/checksum records. Earlier evidence and broader stages/statuses remain intact. Recorded static checks passed: capability inspector 742 rows/13 crosswalks/zero errors, 2,782 relative file links and the 116-file documentation manifest. G06.7/G06.8 and G12 remain pending; 06.31 owns the complete binding inventory, 06.37/06.63 buffer workflows, 06.68 broader chooser/menu/utility behavior, and G08/G09 retain their concrete engine/durability integration. Only 06.36 is being recorded complete. No tests were rerun in this tracker step, and unrelated user changes are preserved.
<!-- /task-completion: 06.36 b6b2001cf1c16b7734ae98ce7d53d48f32babe3a15ed3085537b25812647a096 -->

<a id="todo-06-15"></a>
## 06.15 — Complete Prefix lifecycle, feedback, and public parity

### Completion recorded 2026-09-13

Canonical task: [06.15](TASKS.md#todo-06-15). Recorded at HEAD `303388f8253c8580c1c97e2171af4cf559c86bf8`.

<!-- task-completion: 06.15 557d9c8849439130ab42307fbfd4ab238311a2bc966c646277a0544b831ec847 -->
Delivered the live Prefix lifecycle and public feedback component through native, semantic and physical entrypoints. Ordinary `view.interaction.inspect` exposes the complete selected target/level and scope independently of keyboard ownership; both TTY render paths use the ordinary prompt theme without changing producer source. Captured paths validate reference placement liveness/home and target identities. Move/delete/reused names reject obsolete scope, while root-local cancellation remains usable after an unavailable focus chain. Direct interior/reference entry, independent clients, focused-branch changes, stale input, reconnect and profile resume preserve real ownership and restore idle routing. Repeated `PREFIX+s` and `PREFIX+S` use the addressed context without structural session swaps.

Physical timeout now clears its selected generation without further input and preserves a newer native selection. Callback completion, explicit cancellation/release, resize/navigation and selector handoff share that ownership rule. Queue pressure retains cleanup ownership, hides expired feedback and exposes `prefix_cleanup_error`; recovery publishes once. A committed view edit retains its result while cleanup retries separately. Empty expired invocations consume the boundary event once with exact serial replay; custom documents remain recoverable. Complete paths, labels and key sequences retain their values beyond presentation/work chunks, with live admission released on completion and no arbitrary cumulative workload ceiling.

[Full focused evidence and build history](doc/06-15-EVIDENCE.md), including the [timeout repair](doc/06-15-EVIDENCE.md#timeout-repair), preserves actual commands, initial failures, repairs and prior results. Base source: `303388f8253c8580c1c97e2171af4cf559c86bf8` plus the scoped working changes. Rust 1.98.1, Linux x86-64 GNU. Cargo checks used `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`.

Focused verification, reusing unchanged preceding component evidence:

- `cargo test --offline --locked -p plymux-core --test prefix_lifecycle -- --nocapture`: 3 passed. The focused `focus prefix_rejects_stale_path_and_copied_scope` case and `hierarchy_scaling deep_reference_entry_and_focus_keep_complete_paths_and_independent_sources` case each passed; the latter retains all 165 path entries and selects level 41.
- `cargo test --offline --locked -p plymux-native --lib prefix_public_selection_feedback -- --nocapture`, `... prefix_scope_feedback ...`, and `... prefix_pending_input_feedback ...`: one case each passed. Full Unicode labels, clipping, independent mirrors, prompt precedence and regional/dense parity are covered.
- `cargo test --offline --locked -p plymux-modules --test prefix_input --test prefix_lifecycle -- --nocapture`: final affected combined run passed 8 input and 10 lifecycle cases (`target/evidence-0615/timeout-view-transition.log`). After the final active-replacement test and rejected-view guard, `cargo test --offline --locked -p plymux-modules --test prefix_lifecycle -- --nocapture` passed all 11 cases, no ignored cases (`timeout-lifecycle-complete.log`). Final lifecycle executable SHA-256: `de896593b95e81418bc905524fff6380d1e14aa3e93c5c5ed1e8984ecf454041`.
- `cargo test --offline --locked -p plymux-native --lib prefix_timeout_feedback_clears -- --nocapture`: 1 passed. `target/0638-recovery/debug/deps/plymux_native-6440a9ce33791e5c timed_out_custom_prefix_retires_input_but_preserves_complete_results_before_disconnect --nocapture`: 1 passed. The tested mirror binary has SHA-256 `e0014ea9465254967e6d5ef2bda12df12802726584aca9b2b6fc1eae14248633`; its unchanged client code is also exercised by the final installation.

The runnable hybrid package was rebuilt and installed on disk with one Cargo job:

```sh
CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output /mnt/plymux/target/package-0615
python3 scripts/plymux-package.py install --image /mnt/plymux/target/package-0615/image --prefix /mnt/plymux/target/install-0615
python3 scripts/prefix-lifecycle-check.py --prefix /mnt/plymux/target/install-0615 --output /mnt/plymux/target/evidence-0615/installed-prefix-lifecycle-timeout-final.json
```

Final installed result: 2 cases, 72 commands, 17.182 seconds, no skips. Both server/local render modes show then remove the target after configured 300 ms expiry with no intervening physical input; each consumes its cancellation key and forwards subsequent bytes exactly. All 62 application bytes, peer navigation, producer source/process/ownership and terminal restoration pass. Contract `0ea6a8621423ea59b2d4bffa7f37d5cec374ece5156cef75694e29cdb5871afa` matches all 546 native inputs, 612 package inputs and 220 installed files. The final harness SHA-256 is `310532c5760d55c91df27391f40ae3d0e9d72419107bd672f18776652322613e`. Build, install, identity and result records remain in `target/evidence-0615`; the usable prefix is `target/install-0615`.

Earlier valid installed strategy evidence remains on its original contract `930418ba7cd1b6afa1ef8ba510687f0e8e43c284c5f55ed2e81c92e2089a301c`: `python3 scripts/prefix-input-check.py --prefix /mnt/plymux/target/install-0615 --output /mnt/plymux/target/evidence-0615/installed-prefix-input.json --timeout 30` passed 5 cases, 95 commands, 13.002 seconds, no skips. It covers both strategies, three levels, complete 17-token bindings, repeated addressed session toggles/picker entry and exact producer bytes. It is not relabeled as a run on the final contract. Initial failures and the untested intermediate build remain explicitly separated from passing evidence.

Applicable topic contracts, all twelve additive capability records and matching E-10/E-25/E-28 component notes are updated. Static checks passed: 742 planned ledger rows, 13 crosswalks, zero errors, acceptance unexecuted; 3,124 relative file links resolve, whitespace passes and the 117-file documentation manifest verifies. No tests were run during this tracker-recording step.

Combined verdict: the 06.15 live routing/lifecycle/feedback implementation is verified. G06.4 remains the combined routing gate after Group 06 implementation; G06.7/G06.8 retain live surface/delivery integration. 06.31 owns the complete source-derived binding/action inventory, Group 08 concrete engine consumers, Groups 09/10 durable preference/restore integration and G12 final installed acceptance. Broader capability stages, epic statuses and earlier evidence remain unchanged.
<!-- /task-completion: 06.15 557d9c8849439130ab42307fbfd4ab238311a2bc966c646277a0544b831ec847 -->

<a id="todo-06-12"></a>
## 06.12 — Replace the synthetic demonstration leaf with the real system

### Completion recorded 2026-09-13

Canonical task: [06.12](TASKS.md#todo-06-12). Recorded at HEAD `bf0d0defd7018bbcbea07fb22e40fb4c3874ef03`.

<!-- task-completion: 06.12 be05c4bd8d275897db3979d3a2d60a1b7e8a57ed53e5910cd120f1991d5c7f29 -->
Delivered the [installed real architecture demonstration](crates/plymux-native/ARCHITECTURE-DEMO.md), [ordinary-client driver](scripts/real-architecture-check.py), and [two separately loaded SDK modules](examples/real-architecture/README.md). Actual nested workspace/session/window/slot ownership contains one real PTY producer. Independent wide/narrow recursive views share its source, with a repeated occurrence only in the wide tree. Ordinary reference and physical terminal clients enter the interior workspace by exact name; a live subtree move preserves descendant homes, source/resource/process identity and entered roots. Explicit producer sizing survives view resize, exact physical input reaches the same child, and terminal restoration plus process/endpoint cleanup succeed.

The editor directly mutates the actual shared annotation run's foreground/bold fields and explicitly publishes once. The separate public observer records that watched commit and matching publication revision. Shared inline text changes wrapping; overlay text preserves downstream geometry. Both physical render modes and semantic clients expose the annotations without changing canonical source. A separate legacy fixed-grid case verifies cursor overwrite, real clipping of the offscreen EDGE marker and restoration at identical cell coordinates.

[Detailed focused evidence](doc/06-12-EVIDENCE.md) preserves source/producer/view identities, exact commands, raw result identities, initial fixture failures and repairs. Source base is `bf0d0defd7018bbcbea07fb22e40fb4c3874ef03` plus scoped 06.12 changes; Linux x86-64 GNU, Rust `1.98.1 (48a229cea 2026-09-01)`. G05.1–G05.4 and 06.05/06.06/06.10/06.11/06.15/06.49 were ready; no joint-work members are declared.

Actual build/install commands:

```sh
CARGO_BUILD_JOBS=1 python3 examples/real-architecture/build.py --prefix target/install-0615 --output target/architecture-0612/plugins
python3 /tmp/plymux-stage-0612.py
python3 scripts/plymux-package.py install --image target/package-0612/image --prefix target/install-0612
```

Both dynamic modules compiled successfully against the installed SDK. The asset-only staging script is retained as `target/architecture-0612/stage-assets.py`; it reuses unchanged verified native artifacts rather than claiming a fresh runtime compilation. The normal package builder now ships nine example/helper sources. The ordinary installer installs 233 owned files. Native contract `0ea6a8621423ea59b2d4bffa7f37d5cec374ece5156cef75694e29cdb5871afa` matches all 546 current native inputs. Final package manifest is `59f9ad34cc8d99335681c7243ac928ff3147e1b8d6bdba545d98b4fdb88c512d`; ten recorded task/package source assets and four dynamic library/manifest files match their recorded bytes. Build/result provenance remains in `target/architecture-0612/identity.json` and `target/package-0612/build-record.json`.

Focused installed results, with valid reuse rather than duplicate gate runs:

- `python3 -B target/install-0612/share/plymux/examples/real-architecture/real-architecture-check.py --prefix target/install-0612 --case architecture --output target/architecture-0612/installed-cleanup-final.json --timeout 60` passed the final repaired architecture case: 112 commands, four assertion groups, 3.965 seconds, no skips. Driver SHA-256 is `76038eed5d01480e636dfaf8eddadd119b13cdfb500133592dd05810d459d68b`; result SHA-256 is `f0f21f67d73b70feefa37c00f84c999245cebbcda105168ee847f73cc768d177`.
- `python3 -B target/install-0612/share/plymux/examples/real-architecture/real-architecture-check.py --prefix target/install-0612 --output target/architecture-0612/installed-final.json --timeout 60` passed the earlier two-case run: 138 commands, five assertion groups, 5.581 seconds, no skips. Its unchanged legacy case's 26 commands remain valid on identical native/module artifacts. That run's vacuous cleanup assertion is superseded by the final architecture run above. Earlier package manifest `3dd3ff07136c2cc33e847cf4f69033e4965fd2e881fc8b4e8c920d080dcfc08e` and result `8014c650f12b84070bbf0211a02ce767e871e8fb47564da2bf3f608104b7d7bc` retain their separate identities.

Two complete 140,006-byte UTF-8 annotation cycles cross ordinary packet boundaries, preserve exact returned text and PTY source, reject stale edits without changing state or observer counters, and release preparation admission to zero. The actual aggregate annotation preparation policy is exposed separately from snapshot policy; allocation/resource refusals preserve prior state and report recovery. Publication declarations reserve every matching occurrence before effects. Expected command errors do not stop the module or producer; unexpected post-effect failures identify retained annotation/revision for inspection. Final cleanup inspection requires actual admission records, exactly one remaining nonvisual inspector connection, zero presentation charges, zero recovery/retiring connections and zero globally retained snapshot bytes. The public observer retains IDs/counters without borrowed state or cumulative logs. Counts are conservative publication declarations, not parser-work or speedup claims.

Applicable topic documentation, twenty additive capability component records and matching E-10/E-24 Markdown/JSON notes are updated without changing broader stages or earlier evidence. Prior static checks passed: capability ledger 742 planned rows/13 crosswalks, zero errors and acceptance unexecuted; 3,273 relative file links; whitespace; and the 118-file documentation manifest. Completion inspection reconfirmed actual source/artifact/result identities. No tests ran during this tracker-recording step.

The 06.12 implementation is verified. G06.1/G06.3–G06.5 retain combined client/architecture checks after Group 06 implementation; G06.9 owns complete group delivery and G12 final installed acceptance. 07.07/07.08 own full annotation policy/theme intersections, Groups 09/10 durable entry/source recovery, and 11.07/G11.3 external-author packaging parity. All those broader gates and scopes remain pending; only this task is recorded complete.
<!-- /task-completion: 06.12 be05c4bd8d275897db3979d3a2d60a1b7e8a57ed53e5910cd120f1991d5c7f29 -->

<a id="todo-06-39"></a>
## 06.39 — Implement common-by-default and client-private buffer services

### Completion recorded 2026-09-13

Canonical task: [06.39](TASKS.md#todo-06-39). Recorded at HEAD `1f21a2a17760555e2864da9bcf153e5b0a3260d7`.

<!-- task-completion: 06.39 d9bb0cef59d78e3173b040d831d511eb805345e651b92b40dfb5b4addaec260b -->
Implemented the real shared buffer store with common creation by default, opt-in logical-client-private creation, future-only preferences, scoped names/ID lookup/filter/metadata, stable identities and versions, exact replacement/append/rename, collection revision/manual order and independent default selection. Ordinary CLI/prompt services use the same owner checks and complete chunked transfers. Protected retain/resume files preserve access to private one-shot work; fresh clients remain independent. Logical-owner command history survives explicit resume without leaking through socket rebind. Foreign, absent and retired transfer cancellation now have one caller-interest outcome: foreign probes preserve staging/read snapshots, and owner release frees live admission without tombstones.

[Detailed implementation and focused evidence](doc/06-39-EVIDENCE.md), including the [cancellation privacy repair](doc/06-39-EVIDENCE.md#transfer-cancellation-privacy-repair), records exact commands, source/artifact identities, initial failures, repairs and reuse boundaries. Source base: `1f21a2a17760555e2864da9bcf153e5b0a3260d7` plus scoped working changes; Linux `x86_64-unknown-linux-gnu`, pinned Rust 1.98.1. G05.1–G05.4, 06.07 and 06.22 prerequisites are complete; no joint-work members are declared.

Focused Cargo checks used `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`. Each command below starts with `cargo test --offline --locked`:

- `-p plymux-core --test buffer_collections --test buffer_transfers --test client_state`: 17 passed.
- `-p plymux-core --test buffer_collections ordinary_resource_inspection`: 1 passed.
- `-p plymux-core --test buffer_collections default_capture_revision`: 1 passed.
- `-p plymux-modules --test buffer_scopes --test buffer_transfers --test buffer_mutation_limits`: 5 passed.
- `-p plymux-native --lib command_history`: 6 passed.
- `-p plymux-native --lib ordinary_client::buffers::tests`: 2 passed.
- `-p plymux-modules --test buffer_scopes transfer_cancel_hides_foreign_liveness_and_preserves_owner_data_and_admission -- --exact`: 1 passed after reproducing the old failure; zero failed/ignored, two filtered.

The normal product build/install succeeded with `python3 scripts/plymux-package.py build --output target/package-0639` and `python3 scripts/plymux-package.py install --image target/package-0639/image --prefix target/install-0639`. Installed checks:

- `python3 scripts/buffer-scope-check.py --prefix target/install-0639 --output target/evidence-0639/installed-final.json --timeout 90`: seven cases passed, 214 commands, 5.478 seconds, no skips, on contract `c54535599969c1efd07ac9c1fb266a4a841e7be081cf3a22ca98c20179dd38af`. Exact binary file transfers, replacement/append/empty values, one real-producer default paste, owner resume/history isolation, stale recovery and quota release passed.
- `python3 scripts/buffer-scope-check.py --prefix target/install-0639 --output target/evidence-0639/cancel-installed-exact.json --case transfer-cancel --timeout 90`: two cases passed, 231 commands, 2.735 seconds, no skips, on repaired contract `d0a9b6a6c3311339599b3e894f062ca9120d22ea85b424ab68b85ff287484f2e`. Forty-eight cancellation outcomes match; exact original staging survives refusal and foreign probes, immutable reads survive replacement, and three quota/retry cycles release all live usage. The separate native repair regression verifies 65,549 exact bytes across message chunks.

The repaired installed package manifest SHA-256 is `fb0642f37fe4316958526159a81a41c1a4745567944bc84fec2f9f70e8f59d87`. Completion inspection matched all 549 native inputs and 226 installed files, the final case script/report hashes and focused repair inputs/logs. The preceding 32 Rust and seven installed cases remain valid evidence on their recorded builds for unchanged behavior; the additional focused regression and installed cancellation cases verify the affected repair. Earlier failed module/fixture attempts remain recorded and are not counted as passes. No full suite, broad campaign or group gate ran.

Resource admission covers live stored/staged/read-interest bytes and counts under explicit operator policy, with zero configured ceilings by default. Individual chunks do not cap complete payloads or collections. Stale/refused mutation preserves prior data and accepted staging; successful commit/cancel/disconnect releases transfer admission. Exact readback and continued peer operation establish recovery without silent truncation, lost publication or unrelated producer shutdown. Native error receipts retain their conservative effect state rather than claiming unverified no effects.

Topic contracts, 29 capability component records with 18 additive cancellation repair records, and synchronized E-30 Markdown/JSON evidence reflect delivered behavior without promoting broader stages. Recorded static validation passed capability integrity (742 rows, 13 crosswalks, zero errors; acceptance not executed), affected script syntax, 3,110 relative file links, whitespace and all 119 documentation checksums. Prior task integrity evidence remains 383 tasks, 376 work units and zero cycles.

All G06 gates remain pending, including G06.8; G12 owns final installed acceptance. Concrete later owners remain 06.40 (individual publication/events), 06.63 (picker/draft/tag/batch/automatic retention), 08.22 (register consumers) and 09.24 (durable ownership). Only 06.39 is recorded complete; broader capabilities/epics remain open, earlier evidence and unrelated changes are preserved, and no tests ran during this tracker-recording step.
<!-- /task-completion: 06.39 d9bb0cef59d78e3173b040d831d511eb805345e651b92b40dfb5b4addaec260b -->

<a id="todo-06-40"></a>
## 06.40 — Implement explicit publication of individual private buffers

### Completion recorded 2026-09-13

Canonical task: [06.40](TASKS.md#todo-06-40). Recorded at HEAD `2ff3c457317a5a11bf4a08f5f3b9ca46eb54d751`.

<!-- task-completion: 06.40 eebb110aa9ff9700fabf1fe1e9f2175f199e4e6054f507f736d78be214ca9505 -->
Implemented owner-authorized publication of one private buffer through `workspace.buffer-publish {connection,buffer,expected-revision,name?}`, ordinary `buffer publish`, and native services. Optional destination-name resolution is atomic with the scope change: the stable ID and exact shared bytes survive, the buffer leaves its private collection and joins the end of common order, and unrelated buffers are never overwritten or exposed. Explicit stale, foreign/deleted, collision and already-common outcomes prevent accidental duplicate effects. Creation-scope automatic eligibility preserves implicit and explicit defaults. Existing private replace/append staging remains recoverable but cannot commit after its captured scope changes; publication performs no paste.

The ordinary `buffers` semantic scope publishes complete authorized metadata after the same commit, including collection revisions, stable IDs, exact names, sizes and ranks. Other owners' private changes emit no buffer update. Large metadata uses document continuation; live service subscriptions avoid unrelated hierarchy scans. Slow-feed or snapshot-admission failures expose gap/resnapshot recovery while committed bytes remain usable; polling, release and disconnect reclaim live admission. Transport rebind revokes pending old-owner cuts.

[Detailed implementation and focused evidence](doc/06-40-EVIDENCE.md) records the actual commands, initial fixture failure, repair, source/build identities and pending gates. Source base: `2ff3c457317a5a11bf4a08f5f3b9ca46eb54d751` plus the scoped working changes; Linux `x86_64-unknown-linux-gnu`, Rust `1.98.1 (48a229cea 2026-09-01)`. G05.1–G05.4 and 06.39 prerequisites are complete; no joint-work members are declared.

Focused Cargo checks used `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`. Each command below starts with `cargo test --offline --locked`:

- `-p plymux-core --test buffer_publication`: four original cases passed, including a 3 MiB+17-byte payload at full byte/count/transfer policy, exact retained readers, rank/default preservation and both staged write modes.
- `-p plymux-modules --test buffer_publication`: two cases passed, including a 2 MiB+13-byte payload, a destination name over 6 KiB, one native publication and pre-effect queue refusal/release/retry.
- `-p plymux-core --test buffer_publication service_subscription`: one added case passed after correcting the fixture's `Name(String)` construction; counted lifecycle/quota recovery requires no hierarchy membership or conservative rebuild traversal.
- `-p plymux-native --lib semantic::buffer_tests`: three cases passed, covering coherent private/common events, exhausted snapshot admission with complete recovery, and ten updates to a fast consumer while the slow feed gets a gap. Final release returns snapshot admission to zero.
- `-p plymux-native --lib buffer_metadata_wire_continues`: one case passed and passed again after the final pending-cut revocation change; the exact 73,732-byte UTF-8 name continues across packets and rebind discards unsent private metadata. Eleven distinct Rust cases passed; the affected rerun is not counted twice.

The normal hybrid build/install passed with `CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 python3 scripts/plymux-package.py build --output target/package-0640` and `python3 scripts/plymux-package.py install --image target/package-0640/image --prefix target/install-0640`.

`python3 scripts/buffer-publication-check.py --prefix target/install-0640 --output target/evidence-0640/installed.json --timeout 90` passed five installed cases, 409 commands, 5.243 seconds, zero skips. Paired clients read all 2,097,165 published bytes under full 2,097,300-byte/five-buffer/two-transfer admission with unchanged usage. Both feeds observed the same commit while retaining different private rows. Privacy/history, stale/conflict/repeated/deleted outcomes, retained drafts/readers, ranks/defaults and CLI retained-owner publication/export of 65,810 exact binary bytes passed. Rejected private export preserved the existing destination. Generic native rejection receipts retain conservative `effect:unknown`; actual state/readback checks establish absence of unintended changes rather than assuming it from the receipt.

Native contract: `85738e3a11e7c7decb270de3e75f4bd507c8468340437fc450aa84bd1f1be300`. Package manifest SHA-256: `724e26096ff6432a433f455d6ac57af867e6f8a0abdf98c6029e8a18014bc402`. Installed result SHA-256: `09ca89c9f3219503097a9366bc2556348eeb04c35b72360656e577f12c626b54`. Completion inspection matched all 553 native inputs, 227 installed files, recorded focused logs/test binaries and the harness hash. The evidence directory preserves build/install output and the corrected fixture failure. No full suite or group gate ran.

Topic contracts, native semantic documentation, synchronized E-30 Markdown/JSON and 19 additive capability component records describe delivered behavior without promoting broader stages. Recorded static checks passed capability integrity (742 rows, 13 crosswalks, zero errors; acceptance not executed), task integrity (383 tasks, 376 work units, zero cycles), 3,130 affected relative file links, whitespace and all 120 documentation checksums. Existing prior evidence and unrelated AGENTS.md changes are preserved.

Only 06.40 is recorded complete. 06.37 owns picker integration, 06.63 draft/tag/batch/retention workflows, 08.22 registers and 09.24 durable ownership. G06.8 and G12 acceptance remain pending; E-30 and broader capability scopes remain open. No tests ran during this tracker-recording step.
<!-- /task-completion: 06.40 eebb110aa9ff9700fabf1fe1e9f2175f199e4e6054f507f736d78be214ca9505 -->

<a id="todo-06-37"></a>
## 06.37 — Ship scope-aware buffer pickers and migrate auxiliary UI providers

### Completion recorded 2026-09-13

Canonical task: [06.37](TASKS.md#todo-06-37). Recorded at HEAD `4e6be2e7b28a1d684ba20f0c7bf1c487e9f79379`.

<!-- task-completion: 06.37 24354b738e26d9530fd25e49235069754c1bf16fab26054a8624f2f4549d667b -->
Implemented the common/owner-private buffer picker through ordinary surface registration, focus, input and lifecycle. `Prefix =` opens an independent invocation with private query, highlight, preview, sort and stable-ID tags. Fetch, captured destination paste, selected/tagged deletion, individual publication, rename, append and manual reorder use real scope-aware buffer services with stable IDs and revision fences. Refresh never silently replaces the selected identity. The shared text/hex editor supports edit, commit, retained cancel/reopen, undo and save-as; client-local load/save/append and producer paste preserve complete bytes through continued transfers. Command catalogue, history and typed-target assistance use ordinary command surfaces and captured invocation ownership, preserving producer content and peer UI.

Complete metadata/query/results continue beyond packet/page windows under the inspectable snapshot policy. Drafts, displaced undo bytes, transfers and logical-owner recovery use actual buffer resource admission. Accepted editor text and unfinished UTF-8/hex/paste remain recoverable across refusal and disconnect. Receipt replacement, commit/discard, transfer release and surface close release their respective live admission. Initial editor refusal releases the fresh input owner; client acknowledgements retain exact outcomes before downstream publication, and identical request retries never replay file or producer effects. Query publication failures retain consumed receipts and pending state. Physical observation has its own fence: failed polls restart at page zero and hold exact successor input until the current revision arrives, even after the server cut has recovered and invalidated the old offset.

[Detailed evidence](doc/06-37-EVIDENCE.md) preserves exact commands, build identities, workload sizes, earlier failed fixtures/product failures and verified repairs. Source base: `4e6be2e7b28a1d684ba20f0c7bf1c487e9f79379` plus the scoped implementation; Linux `x86_64-unknown-linux-gnu`, Rust `1.98.1 (48a229cea 2026-09-01)`. G05.1–G05.4 and 06.22/06.35/06.38/06.39/06.40/06.75/06.77 prerequisites are complete; no joint-work members are declared.

Focused checks used `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`, followed by `cargo test --offline --locked`:

- `-p plymux-core --test buffer_drafts`: six passed. Exact 100,003-byte binary drafts, immutable segmented batches, atomic deletion, 256 edits/undos under a 256-byte policy, and preadmitted recovery of 80,003-byte unfinished text under a lowered 12-byte buffer policy.
- `-p plymux-modules --test buffer_picker --test command_surfaces --test buffer_drafts`: nine original cases passed (5/1/3), including exact 62,006-byte editing across input chunks, complete 12,000-record native draft/recovery listings beyond a 1 MiB quantum, private scope and stale selection, owner recovery and ordinary command surfaces. Affected reruns verify host-maintenance owner survival, projected-cursor close and real command-history dispatch.
- `-p plymux-native --lib command_assist_wire_browser -- --nocapture`: one passed, including complete 65,538-byte Unicode history arguments and captured ordinary catalogue/typed-target menus without producer input.
- `-p plymux-modules --test buffer_picker buffer_close_preserves_exact_shared_query_after_cut_admission_refusal`: one added case passed, preserving all 120,000 query bytes through refused cut/close admission and releasing session/snapshot ownership after recovery.
- `-p plymux-modules --test buffer_picker initial_editor_admission_releases_owner_and_retries_exact_query -- --nocapture` and `-p plymux-modules --test buffer_picker client_completion_retains_receipt_through_modal_and_cut_refusal -- --nocapture`: one added case each passed. The subsequent affected `-p plymux-modules --test buffer_picker` rerun passed all eight then-existing cases, verifying rollback, exact acknowledgements, unique operation serials and admission release.
- `-p plymux-modules --test buffer_picker query_publication_refusal_reports_pending_until_exact_recovery -- --nocapture`: one added case passed, preserving complete 210,000-byte name/query/receipt state through repeated failed recovery and truthful recovered-but-invalid pagination.
- Final TTY checks `-p plymux-native --lib buffer_query_ -- --nocapture` (two passed, 672 filtered) and `-p plymux-native --lib buffer_client_completion_retry_preserves_effect_and_runs_identical_successor_once -- --nocapture` (one passed, 673 filtered) verify held UTF-8 input, obsolete-page restart/current-revision recovery, unchanged captured selection, distinct client operations and exactly-once effects. Logs: `target/evidence-0637/page-recovery-tty.log` and `page-recovery-ack.log`.

These are 23 distinct focused Rust cases; reruns are counted once. No full suite or group gate ran.

The normal hybrid package build/install passed with `CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 python3 scripts/plymux-package.py build --output target/package-0637` and `python3 scripts/plymux-package.py install --image target/package-0637/image --prefix target/install-0637`.

`python3 scripts/buffer-picker-check.py --prefix target/install-0637 --output target/evidence-0637/installed-query-pending.json --case all --timeout 90` passed five installed component cases, 213 commands, 4.780 seconds, zero skips on contract `7a5115f2cf295e0c05520e037aa07bc266334711b41180d867a8bfc5c70a17c1`. Its four unchanged server/semantic cases remain valid: complete authorized cuts and peer independence, retained conflicting editing, manual/tagged operations, and disconnect/F5 owner recovery. Only the TTY observation files changed subsequently, plus the generated catalogue's artifact digests.

The affected installed physical rerun, `python3 scripts/buffer-picker-check.py --prefix target/install-0637 --output target/evidence-0637/installed-page-recovery.json --case physical --timeout 90`, passed one case, 68 commands, 4.027 seconds, zero skips. It saves, loads and pastes all 35,089 binary bytes (`ce2fb880d9496fe109fd7057712694395242989590a13e3e930d6015080591dc`), closes the picker, releases its surface/snapshot admission and restores ordinary producer input without key leakage. Latest native contract: `4cc4cebbd2b0798b5926ddd59bd9915ee1bedfaf6d616a68f40096ae4807dc7e`. All 563 native inputs and 230 installed owned files match. Contract file SHA-256: `840cc771cc6d4614e7d0efaf97f3f0657f918cdd64b013d9251755245e9e6cf3`; package manifest SHA-256: `1f75b441de7207a8a2668c63724204ea27c02f9e398cf1a19dcf30b237327703`; physical report SHA-256: `9460d99081e5fa06b0cb864fff620e6b5b25b2a40b87758d2f495b8961618ecd`. `target/evidence-0637/page-recovery-identities.json` and its matching contract/build-record/package records preserve identity and log/binary hashes. Completion inspection confirmed those inputs, installed files and focused logs still match; existing evidence is reused.

Applicable [client surfaces](doc/CLIENT-SURFACES.md), [buffer management](doc/BUFFER-MANAGEMENT.md), [native surface contract](crates/plymux-native/AUXILIARY-SURFACES.md), [draft contract](crates/plymux-core/BUFFER-DRAFTS.md), runtime topics, 34 additive [capability records](doc/CAPABILITY-LEDGER.md), synchronized E-28/E-30 Markdown/JSON, changelog and [validation record](doc/VALIDATION.md#validation-06-37) describe actual handlers and later owners. Recorded static checks passed: 742 capability rows, 13 crosswalks, zero errors; 383 tasks, 376 work units, zero cycles; 3,150 relative file links; whitespace and all 121 documentation checksums. No application tests ran in this tracker-recording step.

Only 06.37 is recorded complete. 06.63 retains management consolidation/automatic retention; 06.68 additional utilities; 08.31/08.37 complete selected editing engines; 08.22 registers; 09.24 durable ownership. G06.7/G06.8 and G12 acceptance remain pending, as do broader capability and epic stages. Earlier evidence and unrelated user changes are preserved.
<!-- /task-completion: 06.37 24354b738e26d9530fd25e49235069754c1bf16fab26054a8624f2f4549d667b -->

<a id="todo-06-41"></a>
## 06.41 — Deliver native application ownership and asynchronous completions

### Completion recorded 2026-09-13

Canonical task: [06.41](TASKS.md#todo-06-41). Recorded at HEAD `fe5fc2a025c6a2c9ecdb64dc4225c7e93168bfd2`.

<!-- task-completion: 06.41 a7b2d24e4bbc4eba384ba9fbf299c71789f454d700137e86f584cc7c74673bca -->
Delivered the ordinary typed native application SDK and shipped `native-application` module: create/replace/load/status/cancel/retry/result.save/release/close services operate canonical UTF-8 content without a subprocess or PTY. Independent views share application state while retaining geometry, navigation and input ownership. Fresh callbacks validate application generations, target identities and source/view revisions. View closure preserves application-owned work; application removal and failed-owner quarantine preserve unrelated applications and workspace services.

One shared host CPU/blocking-I/O pool admits queued/running inputs, result capacity, shared pins and independent consumer interests through their actual lifetimes. Cancellation retains native code/data until the closure and captured destructors finish, and submitted/acknowledged/uncertain external effects remain distinct from completion. Complete results spill beyond the 64 KiB memory reservation and continue in 16 KiB transfer chunks. Resource refusal preserves the original document and entire result, with automatic retry or explicit recovery/export. Successful application work releases live admission; stale, cancelled and failed prefixes cannot retry into canonical text. Source growth is admitted before effects, including `ModelError::LimitExceeded` handling.

Public `Module::provider_inputs()` declarations replace first-party input-name routing. Static and dynamic modules share provider/service ownership and schema validation. Captured, admitted authority incarnations prevent input or cleanup from reaching a replacement owner; retargeting preserves the old request/lease until cancellation. Complete chunked UTF-8 paste, exact refusal/lost-reply retries, publication of accepted input, cancellation and final live-storage release are implemented.

[Full behavior, exact commands, preserved failures and results](doc/06-41-EVIDENCE.md) and the [SDK contract](crates/plymux-native/APPLICATIONS.md) accompany the implementation. Focused Cargo checks used `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`:

- `cargo test --offline --locked -p plymux-native --lib application_work::tests:: -- --nocapture`: seven pass; complete spill reads, independent coalesced interests, CPU/I/O progress, retained cancelled effects and released admission. `target/0638-recovery/debug/deps/plymux_native-6440a9ce33791e5c applications::tests:: --nocapture`: five pass for typed application/two-view ownership, stale targets and destruction.
- `cargo test --offline --locked -p plymux-modules --test native_application -- --nocapture` and the individually recorded affected reruns establish five passing cases. Complete 208,000-byte spills survive materialization refusal with 96 KiB free admission and automatically apply after pressure release. Stale export preserves all bytes and existing files. A blocked FIFO worker remains charged through quarantine while workspace commands continue; actual completion precedes destruction.
- `cargo test --offline --locked -p plymux-native --lib provider_input -- --nocapture`: two pass. `cargo test --offline --locked -p plymux-native --lib independent_provider_declares_wire_input_and_keeps_exact_paste_and_captured_cleanup -- --nocapture`: one passes with independently named services, complete 160,000-byte paste and captured retarget cleanup. Three exact existing input-route/retry/paste-fence filters pass on the final native binary; their names and logs are in the linked record.
- `cargo test --offline --locked -p plymux-modules --test native_application_input -- --nocapture`: two pass, including complete 180,000-byte paste across chunk/scalar boundaries and reusable admission. `cargo test --offline --locked -p plymux-modules --lib native_input_queued_recovery_publishes_one_original_revision_even_when_new_input_rejects -- --nocapture`: one passes for queued-input publication and automatic recovery. The recorded targeted process-input and shutdown checks also pass.

Built using `CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output target/package-0641` and installed with `python3 scripts/plymux-package.py install --image target/package-0641/image --prefix target/install-0641`. Source base is `fe5fc2a025c6a2c9ecdb64dc4225c7e93168bfd2` plus the scoped working changes; Rust 1.98.1, Linux x86-64 GNU hybrid contract `b98390e8e937073b7763962e39530e4af110a6b933f898a9c90b491445bb6f36`. Package manifest SHA-256: `77f8b290d4eaaa72710a3a62b1d671e817bb1212f783b4316c04f9fe5f8a1966`. Completion inspection matched all 572 native inputs, 648 package inputs and 230 installed files to recorded hashes.

`python3 scripts/native-application-check.py --prefix target/install-0641 --output target/evidence-0641/provider-input-installed-final.json` passes one installed case, 98 commands, zero skips, 4.279s: actual input, independent views, complete 180,000-byte load/export after resize/view closure, preserved peer model and observed shutdown. `python3 scripts/native-application-dynamic-check.py --prefix target/install-0641 --output target/evidence-0641/provider-input-dynamic.json` passes one installed SDK case, zero skips, 10.025s: public input registration, two complete 220,000-byte spill loads, stale rejection, admission release and shutdown. Earlier compile/fixture failures and disk-sync readiness/shutdown observation timeouts remain explicit; the focused checker uses its existing total deadline and supported CLI wait, and requires actual completed cleanup. No failed attempt is counted as passing.

Applicable topic contracts, T52/T53/T59 additive capability records, E-03/E-09/E-19 component notes and documentation validation/checksums have been updated. Broader capability stages and epic scopes remain open. G06.6/G06.9 retain combined group integration; 06.44 owns the tree consumer, 07.12 separate embedded application code, G11.3 external authoring, and 06.65/06.66/06.67/06.68/06.70 their process/job consumers. Groups 09/10 own persistence and G12 final installed acceptance. No group gate or full suite was run or claimed, and no tests ran during this completion-recording step.
<!-- /task-completion: 06.41 a7b2d24e4bbc4eba384ba9fbf299c71789f454d700137e86f584cc7c74673bca -->

<a id="todo-06-93"></a>
## 06.93 — Capture configured tmux and compare ordinary-client presentation

### Completion recorded 2026-09-13

Canonical task: [06.93](TASKS.md#todo-06-93). Recorded at HEAD `fe5fc2a025c6a2c9ecdb64dc4225c7e93168bfd2`.

<!-- task-completion: 06.93 ead456ebbb2b44e2e6fb11e4af11baa204f8217819f713e86ad41cd039692b84 -->
Delivered the configured attached-client comparison runner, pinned owner light/dark main/inner tmux fixtures, real installed-client controls, libvterm observation and fixed-font PNG/SVG/HTML/JSON differences. [Focused evidence](doc/06-93-EVIDENCE.md) records source fe5fc2a025c6a2c9ecdb64dc4225c7e93168bfd2 plus harness changes, the verified 227-file installed snapshot and all exact runtime/config/font identities.

`/usr/bin/python3 -m unittest discover -s tests/visual -p 'test_*.py' -v` passes 25 focused cases. Four final main commands produce 32 complete unequal tmux/Plymux pairs with graceful client/server cleanup; strict parity returns 1, diagnostic mode 0. Local/server comparisons agree in all eight main phases for both palettes. Eighteen inner-role width observations are retained separately because shutdown observation failed; G06.6 explicitly owns reconciliation of that failure. Earlier harness/readiness failures and the interrupted combined run remain in the evidence. Missing source-derived status/top bars/palettes remain with 06.42/06.60; no visual parity, epic completion or group gate is claimed.
<!-- /task-completion: 06.93 ead456ebbb2b44e2e6fb11e4af11baa204f8217819f713e86ad41cd039692b84 -->

<a id="todo-06-94"></a>
## 06.94 — Add cumulative configured-reference stages and strict visual regression checks

### Completion recorded 2026-09-13

Canonical task: [06.94](TASKS.md#todo-06-94). Recorded at HEAD `fe5fc2a025c6a2c9ecdb64dc4225c7e93168bfd2`.

<!-- task-completion: 06.94 992d0e33fa491f333fd82847ee5d5a9975ba45ca72fbe0add559d39fd77027d9 -->
Delivered cumulative baseline/geometry/palette/full source-reference stages, executable commented configuration export, edited-reference input and short strict comparisons. [Focused evidence](doc/06-94-EVIDENCE.md) records unchanged full references, exact input/runtime identities and commands.

`/usr/bin/python3 -m unittest discover -s tests/visual -p 'test_*.py' -v` passes 33 cases, including actual private tmux stage options and uncomment/re-source behavior. Two real installed paired-client initial cases complete with restored clients and clean fixture shutdown: baseline reports 99 differing cells in 2.469409s; an edited geometry config enables the actual pane label and reports 189 differences in 3.071700s. Both strict comparisons correctly exit1; no product stage is certified passing. No Cargo build or broad campaign ran. 06.42/06.60 establish and retain genuine passing stages while completing required default appearance.
<!-- /task-completion: 06.94 992d0e33fa491f333fd82847ee5d5a9975ba45ca72fbe0add559d39fd77027d9 -->

<a id="todo-06-42"></a>
## 06.42 — Compose structured status at every hierarchy level

### Completion recorded 2026-09-13

Canonical task: [06.42](TASKS.md#todo-06-42). Recorded at HEAD `cb1c300522130191f7bf106762712f383def2d6c`.

<!-- task-completion: 06.42 db463e92f80959b627571d97cae7422bd2da116932e05ff7a66135b04c1c1343 -->
Delivered shared structured status at workspace, session, window and pane levels through the ordinary `structured-status` module and public core/native facilities. Stable contribution, owner and node identities retain exact text/source ranges, arrangement, semantic roles, declared actions, provider state and revisioned metadata dependencies. Each occurrence independently owns placement, visibility, geometry, collapse and node/row/column anchors. Terminal and semantic clients consume the same retained structure; exact hit maps dispatch ordinary commands at their declared targets without writing status into canonical application text.

Flat retained trees and semantic summaries have no packet-derived text, node-count or depth ceiling. Width-specific extents and layout caches are separate from shared data; hidden updates do not format descendants and clean contributions reuse their layouts. Complete command, semantic and glyph documents preserve text and results beyond individual chunks. Optional `status.policy` accounts live generations and retained readers; final-reader retirement releases admission. Stale/resource refusal preserves current data and reports no effect. Post-edit publication failure records retained effects and offers publication-only recovery. The installed check also exposed and repaired premature shutdown observation: one correlated query now survives idle windows and complete report chunks until the caller's deadline or cancellation, preserving framing deadlines and truthful uncertain outcomes.

[Detailed behavior, exact commands, build identities and preserved failures](doc/06-42-EVIDENCE.md) and the [installed command guide](modules/STRUCTURED-STATUS.md) accompany the implementation. G05.1–G05.4, 05.09–05.11, 06.41 and 06.49 were ready; no joint-work members are declared. Existing topic, capability and E-07/E-10/E-12/E-23 component records identify this delivery without marking their broader scope complete.

**Focused verification:** 28 distinct Rust cases pass on their recorded affected builds. Cargo used `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`:

- `cargo test --offline --locked -p plymux-core --lib model::status::tests -- --nocapture`: six pass, including 10,001-node trees, independent geometry, stale identity, cumulative admission release and retained document readers.
- `cargo test --offline --locked -p plymux-modules --lib structured_status::tests -- --nocapture`: two pass, including exact 162,000-byte inspection, refusal/retry and publication recovery without repeating effects.
- `cargo test --offline --locked -p plymux-render --lib status::tests -- --nocapture`: seven pass, including Unicode/action geometry, 400-level collapse, inherited anchor context, exact/estimated extents and an 80 KB grapheme.
- `cargo test --offline --locked -p plymux-native --lib status_wire::tests -- --nocapture`: two pass, preserving a 240,000-byte document and complete 12,000-entry arrays while retaining object-only transport envelopes.
- The recorded native executable runs one passing case for each exact filter: `composition::status::tests::status_cache_reuses_clean_layout_and_leaves_hidden_updates_unrealized`, `renderer_wire::status_tests::structured_status_renderer_roundtrip_preserves_actions_and_long_glyph_handles`, and `client_services::semantic::codec::status_stream_tests::complete_status_document_streams_large_text_actions_and_provider_details`. Complete streamed text/actions/provider metadata cross more than 100 writer chunks with exact raw argument bytes and final admission release.
- `cargo test --offline --locked -p plymux-native --lib duplex_shutdown_observation -- --nocapture`: three pass. The same resulting executable, `target/0638-recovery/debug/deps/plymux_native-40f6565111b352d1 ordinary_client::shutdown::tests --nocapture`, passes five shutdown cases. Delayed complete reports, cancellation/deadlines and ordinary/partial-frame limits retain their actual semantics. Final native test binary SHA-256: `a3188e93e7761ae2db75643b7454ad5e1566fdd1069db662f6cdeb64e757d41a`.

**Installed result:** built with `CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 python3 scripts/plymux-package.py build --output target/package-0642` and installed with `python3 scripts/plymux-package.py install --image target/package-0642/image --prefix target/install-0642`. Linux x86-64 GNU hybrid, Rust 1.98.1, source base `cb1c300522130191f7bf106762712f383def2d6c` plus scoped working changes; native contract `73954aaff744e0212ccba3f7cc55665aa7b6b529dc5dd7cab41273c81e4e473c`.

`/usr/bin/python3 scripts/structured-status-check.py --prefix target/install-0642 --output target/evidence-0642/structured-status-shutdown-repaired.json` passes seven cases, 156 commands, zero skips in 8.076 seconds. Two actual attached clients at 81×18 and 43×12 and independent semantic views verify all four levels, nesting, placement/collapse, exact 200,014-byte Unicode data, a reachable tail anchor, correct physical mouse action and clean shutdown. Removal returns live admission to exactly 11,061 bytes across five contributions. Six unchanged frames remain at 25 layouts/73 node visits; the visible update reaches 26/76; hidden updates add none, while explicit deep demand visits all 192 nodes. Total composition is 84–95 microseconds for unchanged frames and 355 microseconds for the first visible update in this representative case. All ten final PNG hashes match the visually reviewed geometry/clipping/update/action captures. Both terminal clients restore state and exit zero; the server reports stopped/retired and exits zero without fallback termination.

`target/evidence-0642/verified-build-inputs.json` verifies all 579 native inputs, 656 package inputs, 234 installed files, 19 SDK files and 579 installed build inputs with zero mismatches. The completion review reconfirmed current source and installed executable hashes. Earlier parser, interpreter and shutdown failures remain preserved separately from the final pass. Documentation integrity and tracker/capability metadata checks passed during implementation; no tests run in this recording step.

**Pending integration:** G06.5/G06.7, combined G06.9 delivery, G07.2 and G12 acceptance remain open. 06.32 consumes the service; 06.58 owns metadata producers, 06.60 source-derived default fields/top bars, and 06.61 final theme policies. 11.17's external Git provider remains a later consumer. No full suite, broader capability, epic or group gate is claimed complete.
<!-- /task-completion: 06.42 db463e92f80959b627571d97cae7422bd2da116932e05ff7a66135b04c1c1343 -->

<a id="todo-06-60"></a>
## 06.60 — Ship dotfiles-derived default theming and status presentation

### Completion recorded 2026-09-13

Canonical task: [06.60](TASKS.md#todo-06-60). Recorded at HEAD `f7a648c063c0d63676589678fa25867e2cfbe29f`.

<!-- task-completion: 06.60 9bdf0a366ed5a9b93b0c732e1892cfcc6b47bb92952f064abf224b448252b15a -->
Delivered the installed ordinary `default-presentation` module with source-derived fixed light/dark palettes, actual per-Workspace top window lists, bottom Slot/producer labels, configurable full rendition roles, independent occurrence geometry and ordinary window-selection actions. The [installed source inventory/operator guide](modules/DEFAULT-PRESENTATION.md) maps dotfiles revision `25e957f3f82281a3eab64c1485cb96821eda4fc1`, effective includes, source paths/lines, exact fields/widths and justified native adaptations. Runtime operation requires neither the dotfiles checkout nor an external Git daemon. Explicit application colors, attributes and cursor policy retain authority.

Read-only semantic providers retain actual command/cwd provenance, OS account/hostname, local/UTC clock and explicit unavailable/stale/error persistence/restoration states. One module-owned timer publishes eligible clock changes; admission refusal retains the accepted minute and exposes inspect/refresh recovery without duplicates or unrelated producer shutdown. The disposable 128-entry/8-MiB cache does not cap hierarchy, window inventory or text. Logical identities survive eviction; complete demanded documents remain usable without retention, and operation-local ownership releases live scratch/admission. Exact text survives command/result chunks and display clipping. The repaired Prefix path admits an already-owned nonpositional key using the original interaction, route, serial and deadline, preserving ordinary positional acknowledgement requirements. Independent border-role fallback now preserves the unspecified provider role.

[Detailed implementation, exact commands, build lineage and preserved failures](doc/06-60-EVIDENCE.md) accompany this record. G05.1–G05.4, 06.16, 06.20, 06.42, 06.49 and 06.62 were complete; no joint-work members are declared. Topic, capability T54/T98 component records and synchronized E-07/E-10/E-12/E-23 evidence describe this delivered component while retaining broader scope and pending gates.

**Focused verification already run:** Cargo commands used `CARGO_TARGET_DIR=/mnt/plymux/target/0638-recovery CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`.

- `cargo test --offline --locked -p plymux-modules --lib default_presentation_ -- --nocapture`: 11/11 pass in 0.07s, including source width tiers, complete Unicode/control text, window identity/actions and 130 presentations through the 128-entry cache.
- `cargo test --offline --locked -p plymux-native --lib host::presentation_tests -- --nocapture`: 4/4 pass in 0.13s, including a complete 120,001-byte grapheme with zero retention, independent disable/reset/recovery, read-only publication and six timer ticks under one live slot.
- `cargo test --offline --locked -p plymux-modules --lib default_presentation_timer_refusal_recovers_once_and_outlives_retry_cancellation -- --nocapture`: 1/1 pass in 6.01s, including repeated admission refusal/recovery, unchanged work identity and cancellation-independent accepted lifetime.
- `cc -std=c11 -fPIC -Wall -Wextra -Werror -fsyntax-only runtime/system-presentation.c` succeeds; `cargo test --offline --locked -p plymux-native --lib system_presentation::tests -- --nocapture` passes 2/2, covering small growing buffers, actual identity, isolated timezone and calendar overflow.
- `cargo test --offline --locked -p plymux-native --lib prefix_presentation -- --nocapture`, `target/0638-recovery/debug/deps/plymux_native-40f6565111b352d1 client_services::input_events::tests::public_input_prefix_exact_deadline_consumes_partial_and_complete_input_with_either_timer_order --exact --nocapture`, and `cargo test --offline --locked -p plymux-native --lib public_interaction_prefix_cancel_admission_preserves_owner_for_exact_retry -- --nocapture` each pass 1/1. Wrong owners, retargeting, original deadlines and publication refusal retain truthful outcomes.
- `cargo test --offline --locked -p plymux-native --lib single_border_role_override_preserves_provider_other_role_and_ancestor_precedence -- --nocapture`: 1/1 pass; 55.73s compile, 0.00s execution. Both one-role overrides, inherited precedence and no-provider fallback are checked. Test binary SHA-256: `4094d07f9571218d36efa31857c91689a91473d14538e3de448b200a2e6fb9ff`.

**Installed identity and results:** ordinary `python3 scripts/plymux-package.py build --output target/package-0660` and `python3 scripts/plymux-package.py install --image target/package-0660/image --prefix target/install-0660` produce final Linux x86-64 GNU contract `a3f3cb8ac4c4398fe7dc1f8e09160adc6b84ee0ceef3105e2a68e6e65037a0ec`, source HEAD `f7a648c063c0d63676589678fa25867e2cfbe29f` plus task changes. All 669 recorded source inputs and 237 installed files match; completion review reconfirmed current hashes. Manifest SHA-256: `297a5ed584c75ec6a86153cef0335b95787752ffc7d98ec93d35bc9f0c56a892`; native library SHA-256: `505190b74bf76ca07bcdd7d8dca0b2aeba149f6d98fd420e7971d61ea1d7e039`.

`/usr/bin/python3 scripts/default-presentation-check.py --prefix target/install-0660 --output target/evidence-0660/default-presentation-custom-complete-a3f3.json --depth 40 --custom-only --timeout 180` passes four affected cases, 335 commands, no skips in 88.060s. Forty bars, thirty-nine nested labels and the unique deepest body render completely in 9.444s at 100×90; level-20 direct entry retains deeper bars and the producer. All 46 active separator cells have exact requested RGB/bold/italic; all 43 inactive cells retain provider styling. The peer remains unchanged. Both original `Ctrl-b d` inputs detach once, exit zero and restore terminals in 0.144/0.111s; the same producer PID/resource/home remains live. Fixture server/reference cleanup exits zero without fallback or stderr.

Valid earlier results are reused with their actual build identities. The 42 strict whole-cell/style/cursor captures on 51de/24f8 cover cumulative baseline/geometry/palette/full main/inner light/dark, split/focus/resize/zoom, widths 54/95/110/130 and local rendering; all seven exact commands and artifacts remain in the detailed record. Explicit reference-only refresh resolves a diagnosed pinned tmux combining-mark emission defect; original failures, raw bytes and pre-refresh differences remain preserved, with no masked product/status region. Six unaffected 53ca hierarchy/provider/input cases and its three-case metadata/detach run remain valid. The latter exact command was `/usr/bin/python3 scripts/default-presentation-check.py --prefix target/install-0660 --output target/evidence-0660/default-presentation-metadata-detach-53ca.json --metadata-detach-only --timeout 120`: 31 commands, 2.412s, complete 180,014-byte typed clock retained across configuration/status chunks in an 81-column view, unchanged peers and normal detach. The refused oversized ordinary-name fixture remains a failure under the accepted 1–255-byte name grammar; it is not counted as successful creation or used to shorten supported metadata.

`target/evidence-0660/default-presentation-installed-combined.json` explicitly maps reused evidence and the replacement customization case; SHA-256 `9fdceca01aa2533c8d5cadadf35b61449bd0d0099707a11bba3c713a162d671b`. It does not claim all cases ran on the final binary. Prior incomplete captures, invalid fixtures, stale detach and repaired border fallback remain documented. Documentation link/JSON/epic/capability integrity and the 128-file manifest passed during implementation. No additional tests ran in this recording step.

**Pending integration:** 06.32 consumes these defaults; 06.61 owns automatic transitions; 07.04–07.06/G07.2 own the full property/application cascade; Group 08 owns finder/hint consumers; Group 09 supplies persistence/restoration authority; 06.67 owns alerts; 11.17 owns optional Git status. G06.5/G06.7, G06.6 lifecycle, whole-group delivery and G12 final acceptance remain open. No broader capability, epic or group gate is completed here.
<!-- /task-completion: 06.60 9bdf0a366ed5a9b93b0c732e1892cfcc6b47bb92952f064abf224b448252b15a -->

<a id="todo-06-95"></a>
## 06.95 — Preserve incremental display state during Prefix, prompt and focus updates

### Completion recorded 2026-09-13

Canonical task: [06.95](TASKS.md#todo-06-95). Recorded at HEAD `200cd8edd539144c7136cc6b9b83b4231745700b`.

<!-- task-completion: 06.95 af245fad3da9549aa0c982f68a5f8d5e73b440aa1ccf71ca29aad285e8ed7bad -->
The ordinary terminal client now retains regional baselines during Prefix, prompt/help edits and pane-focus/status updates. Local feedback restores the latest source cells under its two physical rows, preserves complete wide/long glyphs and paints only changed spans. Both rendering modes share exact disjoint status/border damage, first-batch plans with metadata continuation, validated cursor/layout reuse and physical receipts. Genuine geometry, renderer, source and body-style changes retain their required complete updates. Local chrome never acknowledges a wire region or releases a semantic input-binding wait.

The [detailed evidence](doc/06-95-EVIDENCE.md) records delivered behavior, exact commands, original defect baselines, intermediate failures and verified repairs. [Regional presentation](crates/plymux-native/REGIONAL-PRESENTATION.md) and the [interactive contract](doc/CLIENT-PROTOCOL.md#interactive-redraw-progress) identify the implementation and protocol. Prerequisites 06.03, 06.06, 06.13 and 06.37 are complete; there are no joint-work members.

Resource review preserves the complete useful operation: packet/work budgets subdivide delivery, metadata plans continue beyond one message, and successful ACK/cancel/stale replacement releases live plan ownership. The two-row underlay follows actual terminal width and shares exact glyph contents; the status cache remains disposable with exact uncached fallback. No resource constant was raised. The final cleanup repair retains the admitted stream handle before first-inline-plan allocation. Its explicit regional-client-assembly refusal closes that subscription before retry without publishing incomplete frames/input authority, losing input or stopping the producer.

**Focused evidence:** 21 distinct component cases pass across the recorded builds. Existing results cover 1,264 rectangles/1,896 cells across metadata packets, complete long glyphs and provenance, a 200,003-byte wide glyph, 300 prompt cycles, sparse status/focus demand in a 100,000-column logical view, stale/partial ACK rejection, released admission and complete paste/140 queued-key recovery. The linked record preserves exact filters and build identities. The final three affected commands were:

```sh
CARGO_TARGET_DIR=/mnt/plymux/target/0695-tests CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 cargo test --offline --locked -p plymux-native --lib ordinary_regional_inline_plan_admission_failure_closes_owner_before_retry -- --nocapture
target/0695-tests/debug/deps/plymux_native-40f6565111b352d1 --exact ordinary_client::regions::metadata_tests::ordinary_regional_metadata_cancel_and_faults_never_acknowledge_partial_data --nocapture
target/0695-tests/debug/deps/plymux_native-40f6565111b352d1 --exact ordinary_client::regions::damage_tests::receiver_disjoint_damage_requires_complete_plan_and_keeps_repair_live --nocapture
```

Each exits zero with one passing case, no failures/ignored cases and 725 filtered out; elapsed test times are 0.01/0.11/0.00 seconds after a 51.30-second build. The new case checks three refused first opens followed by exact complete recovery in each rendering mode, maximum one live stream and no premature ACK. Native executable SHA-256: `e75f1bfc2bf47606683bfbd518da8c86a387104865dd71858750836fb5239c4b`. Source base: `200cd8edd539144c7136cc6b9b83b4231745700b` plus scoped working changes. `target/evidence-0695/inline-plan-admission-repair.json` records matching source, executable and three log hashes.

**Installed redraw evidence:** `CARGO_BUILD_JOBS=1 python3 scripts/plymux-package.py build --output target/package-0695` and `python3 scripts/plymux-package.py install --image target/package-0695/image --prefix target/install-0695` passed. `/usr/bin/python3 scripts/interactive-redraw-check.py --prefix target/install-0695 --output target/evidence-0695/redraw-status-final` passed 58/58 strict actions (28 server, 30 local), all complete with valid regional receipts. Complete cells/styles/cursor, prompt restoration, exactly-once keyboard/mouse input, actual zoom/resize/renderer transitions and wide-view continuation pass. Both clients exit zero with restored terminals and no fixture/meter/cleanup errors. All six repeated-edit assertions add zero layouts. Repeated prompt edits paint one cell/190 bytes at about 33 ms; Prefix paints its actual two bands without clearing, 1,097 bytes at 165.98/184.41 ms server/local versus the preserved 9,335-byte/all-row defect. These are individual observations, not a statistical speedup claim. Required changed-body/geometry paint and remaining scheduling waits are reported honestly.

Installed contract: `bb33f5bbc0e4a20376102db1889b5cf32bff92e9ee2e143aa21b3eb8fb8d1bd2`, Linux x86-64 GNU/Rust 1.98.1 hybrid package. All 236 installed files match their manifest. The 592 native/670 package input records describe that installed snapshot; only the subsequent cleanup assignment/test seam and regression differ in current code. Completion inspection reproduced those two original hashes by reversing exactly those changes in memory. Thus installed results remain valid for unchanged successful redraw behavior; the later failure-path repair is verified on the separate current native build, not falsely attributed to that installation.

Applicable topic/known-issue records, 12 additive capability components and matching E-10 Markdown/JSON evidence are updated without promoting broader scopes. Recorded static review passes 742 capability rows/13 crosswalks with zero errors and acceptance unexecuted, source/result identities, E-10 mirror, 1,966 local link paths, authored whitespace and the 129-file documentation manifest. Earlier evidence is preserved.

Only this implementation item is completed. G06.3/G06.6, all remaining Group 06 gates and G12 acceptance stay pending. 06.96 owns ready-work scheduling/artificial waits; 06.97 owns coherent Rust/C package optimization. No tests or builds ran during this tracker-recording step, and no group suite or expensive campaign is claimed.
<!-- /task-completion: 06.95 af245fad3da9549aa0c982f68a5f8d5e73b440aa1ccf71ca29aad285e8ed7bad -->

<a id="todo-06-96"></a>
## 06.96 — Remove artificial waits from ready regional rendering and continuation delivery

### Completion recorded 2026-09-13

Canonical task: [06.96](TASKS.md#todo-06-96). Recorded at HEAD `c9c135d0ae4b7aa35617190b5c1c7f680fe78d9c`.

<!-- task-completion: 06.96 b1ef89cf0998a392eaa2107de3f798658f82ab4bdf1fc0642cac76aee4add6de -->
Delivered fair ready-work scheduling for ordinary regional rendering: already-ready physical fragments, protocol continuations and control/ACK steps use zero-timeout polling with input/control service between quanta. Blocked device output, pending providers and refused input capacity retain actual readiness/deadline waits. Encoded-byte and decoder-entry admission partitions oversized rows; complete glyphs, styles, source/hit/cursor metadata and retained documents continue across packets. Current acknowledged routing admits keyboard input during later display work, while exact pointer coverage/projection refusals preserve the original request, serial and pane drag capture. Unchanged replies, cancellation and resynchronization release held input appropriately; emergency detach reports retained unaccepted bytes. [Detailed implementation, resource review and focused evidence](doc/06-96-EVIDENCE.md) and the [regional contract](crates/plymux-native/REGIONAL-PRESENTATION.md) describe the complete path.

Work/transport budgets remain per-unit allowances, not total viewport/input ceilings. The existing 16 MiB connection working policy and shared snapshot admission remain actual resource boundaries. ACK/cancel/close/supersession release live payload, plan and interest ownership; cumulative successful documents do not consume admission. Expected no-effect pressure permits exact retry, stale identities remain explicit, and neither outcome stops an unrelated producer. The focused packet case checks complete 64/120/210-column rows, 32-cell/4096-byte work, exact replay and released retention; the existing 1,054-node metadata case supplies complete beyond-packet metadata and slow-peer authority evidence.

**Focused native verification:** thirteen distinct cases pass across preserved, identified builds, with no ignored cases. The linked evidence lists every exact filter, result, executable hash, earlier failure and repair; unaffected results are reused. Representative exact commands:

```sh
CARGO_TARGET_DIR=/mnt/plymux/target/0696-tests CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 cargo test --offline --locked -p plymux-native --lib ordinary_client::tty::ready_input_tests -- --nocapture
CARGO_TARGET_DIR=/mnt/plymux/target/0696-tests CARGO_BUILD_JOBS=1 CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 cargo test --offline --locked -p plymux-native --lib acknowledged_regional_input_survives_disposable_point_scene_invalidation -- --nocapture
target/0696-tests/debug/deps/plymux_native-40f6565111b352d1 regional_packet_partition_preserves_complete_rows_styles_sources_and_receipts --nocapture
```

These pass three cases in 0.10 s, one case in 0.04 s, and one case in 1.31 s respectively on their recorded builds. The final authority executable SHA-256 is `d08742c76ec7b33d6fe201fbaf85a3c01ac40e0fa772690f327e04efc0bd4d70`; its two affected route/capacity reruns also pass. Preserved logs distinguish failed fixture setup, interrupted compilation and actual repaired input/drag failures from passing evidence.

**Installed verification:** 49 complete ready-redraw actions pass: 12 server/normal, 11 server/small, 13 local/normal and 13 local/small. Exact invocations:

```sh
/usr/bin/python3 scripts/ready-redraw-check.py --prefix target/install-0696 --output target/evidence-0696/installed-final
/usr/bin/python3 scripts/ready-redraw-check.py --prefix target/install-0696 --output target/evidence-0696/installed-small-final --mode server --budgets small
/usr/bin/python3 scripts/ready-redraw-check.py --prefix target/install-0696 --output target/evidence-0696/installed-local-final --mode local --budgets both
```

Only the first command's passing server/normal subrun is reused; its failed server/small sibling remains a failure and is replaced by the second command's passing result. Both rendering modes complete 120×36/210×66 and packet-boundary cases, normal/forced-small budgets, short partial-write/stall/cancel/resize recovery, exact producer input, glyph/style/source/hit/cursor data, independent second-consumer progress, physical ACK and terminal restoration. Every observed ready display turn uses zero-timeout polling. Forced-small wide updates complete through 468/469 cumulative documents and 3939/4181 pieces. [Metrics and limitations](doc/06-96-EVIDENCE.md#passing-installed-outcomes-and-observations) report first/useful-feedback/full-update latency, completion, CPU, waits, bytes and live storage without claiming a controlled speedup ratio. `target/evidence-0696/installed-metrics.json` SHA-256 is `c3b8e32fa50e16742417b993361177a5c0c177e1cfbdcc6fc749372bb90288c5`.

The remaining packaging gap was repaired by copying the corrected example through the existing package helper and installing it, preserving every native binary byte. Its provider configuration now applies only to the regional-drag case. Executed from `/tmp`, the actual shipped script passes one case in **0.869 s**, zero skips:

```sh
python3 /mnt/plymux/target/install-0696/share/plymux/examples/real-architecture/pane-layout-check.py --prefix /mnt/plymux/target/install-0696 --case regional-drag --output /mnt/plymux/target/evidence-0696/regional-drag-installed-asset.json --timeout 45
```

Two no-effect coverage refusals preserve capture/geometry; physical ACK permits one exact resize, duplicate receipt does not repeat it, release/cancel/stale clear capture, source ownership stays unchanged and close returns presentation retention to zero. A focused invocation check preserves ordinary configuration for the other cases. The [asset follow-up](doc/06-96-EVIDENCE.md#installed-example-refresh-0696-continuation) preserves the earlier 673/674 source mismatch and repair history rather than rewriting it.

**Build identity:** base `c9c135d0ae4b7aa35617190b5c1c7f680fe78d9c` plus scoped changes, Linux x86-64 GNU / Rust 1.98.1. Reused server results remain on native `9579e6b285ab7ec0faa84ee21b6eee9f98fd0d5418f4da579e449ca8dd51e1b9`; repaired local/drag results use native `17ea876e9a2dc08adfc84f6396f3b83d23a054c4c0e912149acfe7890972ce7f`. Current asset package manifest SHA-256 is `71e9944eb7bb54432c3cc224b3d331bab5893498c4d9f1d484055623e0661435`. Completion inspection matched all 596 current native inputs, 674 package inputs and 236 installed files, plus the recorded raw report hashes. The shipped drag report SHA-256 is `da97e839af9b6cbb5a8936edec6258d78eb87a06259d251250cd021d6524ee56`. Earlier runtime reports retain their actual package identities; the asset refresh does not relabel them as new runs.

Applicable topic documents, nine additive capability components and synchronized E-10/E-21 component evidence are updated, preserving broader status and earlier evidence. Prior static verification passed capability integrity (742 rows, 13 crosswalks, zero errors, acceptance not executed), changed Python syntax, JSON/epic mirrors, local links, whitespace and the 130-file documentation manifest. G06.3/G06.6 own combined integration after all Group 06 implementation; separate 06.97 owns coherent Rust/C package profiles and G12 final installed-product acceptance. These gates remain pending. Only 06.96 is recorded complete; no extra tests or commit ran in this tracker-recording step.
<!-- /task-completion: 06.96 b1ef89cf0998a392eaa2107de3f798658f82ab4bdf1fc0642cac76aee4add6de -->

<a id="todo-06-97"></a>
## 06.97 — Use coherent optimized Rust and C profiles in installed product builds

### Completion recorded 2026-09-13

Canonical task: [06.97](TASKS.md#todo-06-97). Recorded at HEAD `e2fa799de603c95014be7f0cca230bce46250fe7`.

<!-- task-completion: 06.97 b5062f985c30f0d6d681312c93427f897dfa82280036b086771c2e7ee491254b -->
Implemented coherent installed Rust/C profiles through the existing native/product/package builders. Cargo dependencies, retained C adapters/helpers, first-party modules, direct host/client/producer-runner entrypoints and the hybrid SDK now share the declared release policy: optimization level 3, Rust debuginfo 1, required overflow checks and unwind, with debug assertions off. Explicit development packages use optimization level 0 and debug assertions; the instrumented workflow remains distinct. Hybrid/static-only linkage, target policy and both runtime configuration and engine-switching capabilities are preserved. Successful Cargo/C/entrypoint receipts, tool/object hashes and profile inputs participate in build provenance and compatibility identity. The standalone renderer workspace preserves the same safety/profile settings.

The complete build is no longer terminated by an arbitrary compilation deadline; caller cancellation and compiler errors remain visible. File hashing streams bytes. The installed-path fixture now drains coherent snapshot pages and releases retained cuts, uses current paste-start/data/end with exact duplicate receipts, and checks real representation/encoding boundaries. The shipped external workflow retains original immutable worker input and captures its current source guard after publication; stale-source protection remains intact. Failed SDK compilation preserves the previous published module pair. [Detailed implementation, failures, resource semantics and evidence](doc/06-97-EVIDENCE.md) preserve preceding results and source-only refresh history.

**Build and installed identity:** base `e2fa799de603c95014be7f0cca230bce46250fe7` plus these scoped working changes, x86-64 GNU/Linux, Rust 1.98.1. Both release packages were built with one Cargo job on disk, after disk/memory checks:

```sh
CARGO_BUILD_JOBS=1 python3 scripts/plymux-package.py build --output target/package-0697-hybrid
CARGO_BUILD_JOBS=1 python3 scripts/plymux-package.py build --output target/package-0697-static --plugin-mode static-only
python3 scripts/plymux-package.py install --image target/package-0697-hybrid/image --prefix target/install-0697-hybrid
python3 scripts/plymux-package.py install --image target/package-0697-static/image --prefix target/install-0697-static
```

Hybrid native identity: `5029de7355325a6d56de0576a96002e10e67c7be0083795f3e7bff0cf3a60cc3`; final package manifest SHA-256: `b6f939f9a022894b1797974c581172a672e202b5f9f5cdee20b053b24dfd799e`. Static-only native identity: `9906cb6828cb7362b02ac4a2aab4a9bc1528a5d1e12640fa8aadeb1132ad6a3b`; final manifest SHA-256: `85112e3532a6a2af979e77c164900a8b688e3f841add65a7ff733358569068bf`. Source-only final asset publication uses `python3 target/evidence-0697/refresh-workflow-assets-final.py hybrid` and the corresponding `static` command followed by ordinary installation. Preserved receipts establish unchanged runtime binaries across these asset refreshes; prior runtime checks remain tied to their actual manifests.

**Focused checks actually run:**

```sh
python3 scripts/installed-path-check.py --prefix target/install-0697-hybrid --output target/evidence-0697/hybrid-installed-path-protocol-repaired.json
/usr/bin/python3 scripts/ready-redraw-check.py --prefix target/install-0697-hybrid --output target/evidence-0697/hybrid-redraw --mode both --budgets normal
/usr/bin/python3 scripts/ready-redraw-check.py --prefix target/install-0697-static --output target/evidence-0697/static-redraw --mode local --budgets normal
CARGO_BUILD_JOBS=1 python3 target/evidence-0697/sdk-check.py
python3 scripts/package-profile-check.py --build target/package-0697-hybrid --prefix target/install-0697-hybrid --output target/evidence-0697/hybrid-final-integrity.json
python3 scripts/package-profile-check.py --build target/package-0697-static --prefix target/install-0697-static --output target/evidence-0697/static-final-integrity.json
```

All final checks pass. Installed lifecycle verification passes three cases, zero skips, in 26.683 seconds: startup/PTY/input, independent views/reflow, duplicate receipts, hidden/revealed input, Unicode, detach/reconnect, failure/restart and cleanup. Snapshot continuation ends with zero retained cuts; four frame pages preserve 360 `é` and 263,558 encoded bytes. Its report SHA-256 is `b789aaff653b72b67a9df3f1c0892c8f0fdaaeab35c7966d9626aea84f639adf`.

Redraw passes 37 actions (11 hybrid server, 13 hybrid local, 13 static-only local). Complete 120×36/210×66 output, packet-boundary widths, brief transport stall, cancellation/superseding resize, independent consumer, exact `STVW`/`RU` input, stable producer ownership, acknowledged output and terminal restoration pass. Ready turns use zero-timeout polls; blocked/idle waits remain. Prior 06.96 forced-small-budget and admission-release evidence retains its scope. Recorded CPU/latency observations are mixed and do not establish a speedup or substitute for the separate 06.95/06.96 repairs.

SDK compilation from the installed example and host invocation pass with `root=workflow-working`. A prior native contract is rejected before loading; deliberate compiler failure leaves successful artifact/manifest hashes unchanged. SDK report SHA-256: `67b6d34bf48f681ec48f369228cbced0f43e489512f88bb910240facdd46b13c`. Final integrity verifies 596 native and 675 package inputs in each mode, 236 hybrid/225 static installed files, seven Cargo artifacts and eleven emitted C objects per mode at optimization level 3. Final integrity report hashes are `650769abd8eded8dfd81eae2dabb665a9a400ee624eb2a198b968fb6c6a543ba` (hybrid) and `8fb70a179a8796b5358d3e1ca89c9daf88ceec53c3600be50c049bcfa2116840` (static). Completion inspection confirmed those source/artifact hashes and unchanged tested runtime binaries. Original fixture/example failures and the premature during-install manifest inspection remain preserved separately.

Applicable build/native-plugin topic documents, seven additive capability records, synchronized E-10/E-21 component records and the validation/checksum bundle are updated. Earlier static verification passed 388-task dependency integrity, 742 capability rows/13 crosswalks with no errors and acceptance not executed, affected Python syntax, JSON/epic agreement, added local links, whitespace and the 131-file documentation manifest. Development profile generation was inspected, but dev-package execution and sanitizer campaigns are not claimed.

Only this implementation item is recorded complete. G06.3 and all other pending Group 06 gates, later SDK/packaging owners 11.07/12.09 and final G12 integration retain their scope. No group suite, expensive campaign, extra test, build or commit ran during this tracker-recording step. Earlier evidence and unrelated changes are preserved.
<!-- /task-completion: 06.97 b5062f985c30f0d6d681312c93427f897dfa82280036b086771c2e7ee491254b -->

<a id="todo-06-61"></a>
## 06.61 — Ship fixed, scheduled and gradual first-party theme policies

### Completion recorded 2026-09-13

Canonical task: [06.61](TASKS.md#todo-06-61). Recorded at HEAD `30427a4da08d9c95c23b5871e6e580ad3b3aecd9`.

<!-- task-completion: 06.61 28b514251038d9ff726770adc7d8ed628bcd2dea7774d672d0065d5e6ed65d30 -->
Delivered the ordinary first-party `theme-fixed`, `theme-scheduled` and
`theme-gradual` plugins, their shared palette/time implementation, native SDK
facilities, default presentation integration, installed defaults, operator guide
and three usable configuration examples. Policies support independent view,
logical-client and explicitly selected named-profile settings; explicit timezone
and location inputs; deterministic missing/stale/denied, clock-jump, DST and polar
fallbacks; manual/automatic controls and policy replacement. Semantic colors and
complete rendition endpoints compose with explicit overrides while preserving
literal application colors, discrete properties and cursor authority. Ordinary
configuration includes the captured, stale-fenced `current-view` target.

Resource handling preserves the complete operation: 64-demand work turns resume
with a cursor, the eight-entry calculation cache is disposable, and publication
admission handles more than 1,024 affected roots without a whole-workload ceiling.
Successful work releases live timer admission. Lookup or publication refusal
retains accepted paint, demand and actionable recovery state. In particular,
transient selection lookup errors remain independently visible per view until
owned work revalidates, evaluates and publishes changed paint; confirmed hidden,
removed or reselected views retire normally. Fixed/manual recovery releases its
last retry timer after success. Producers retain their identities and remain live.

[Detailed evidence](doc/06-61-EVIDENCE.md), including exact commands, retained
failures and earlier build identities, and the
[selection lookup repair](doc/06-61-EVIDENCE.md#selection-lookup-repair) provide the
full verification record. Source baseline is
`30427a4da08d9c95c23b5871e6e580ad3b3aecd9` plus this task's working-tree changes,
using Rust 1.98.1 on GNU x86-64. The final policy source SHA-256 is
`11d2a51dd2de072178f07da7f8fd5539196777e470a2e133c324c2b141c150a7`.

Focused verification used
`CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/mnt/plymux/target/0661 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0`
for the following Cargo commands:

- `cargo test --offline --locked -p plymux-native --lib theme -- --nocapture`:
  nine passed. The separately recorded `theme_scope` filter and
  `command_prompt_current_view_configuration_preserves_defaults_peer_and_stale_context`
  filter each passed one case with the same command prefix and suffix.
- `cargo test --offline --locked -p plymux-modules --lib theme_policy -- --nocapture`:
  the repair run passed fifteen cases and failed one new fixture's assumption
  about an inherited conservative host publication marker. After correcting that
  assertion, `cargo test --offline --locked -p plymux-modules --lib selection_lookup_refusal_retains_accepted_paint_until_exact_owned_recovery -- --nocapture`
  passed one case in 0.01 seconds. These establish sixteen distinct passing cases
  on the same production code, including 70-demand continuation, quota recovery,
  repeated lookup refusal, exact affected paint publication, peer preservation,
  independent errors and fixed-policy timer cleanup. The initial failed run is
  retained and is not described as passing. The final focused executable SHA-256
  is `9d013517b7b2ae1b132b5499f4d759ec996e807b073052c5e47976cebfc289ef`.
- The `default_presentation` filter passed nineteen affected cases; the corrected
  `default_presentation_unavailable_policy_retains_independent_manual_endpoint`
  filter passed one case, reusing the unchanged production-code evidence.
- `CARGO_BUILD_JOBS=1 rustc --edition=2024 --test crates/plymux-native/src/theme_time.rs -o /mnt/plymux/target/theme-time-0661-tests`
  followed by `/mnt/plymux/target/theme-time-0661-tests --nocapture`: six passed,
  covering timezone/DST/calendar, malformed input and polar boundaries.

The final repaired optimized hybrid package and installed result have identity
`cec563030fe50a558452dc6771dc8c355112e1e6daca6f6ad97cd9759289519c`.
These commands all exited zero:

```sh
CARGO_BUILD_JOBS=1 python3 scripts/plymux-package.py build --output target/package-0661
python3 scripts/plymux-package.py install --image target/package-0661/image --prefix target/install-0661
/usr/bin/python3 scripts/theme-policy-check.py --prefix target/install-0661 --output target/evidence-0661/installed-selection-repair.json
```

The installed check passed eight cases and 143 ordinary commands, zero skips,
in 6.995 seconds. Ten captured terminal states verify fixed, scheduled and
intermediate gradual paint, independent controls, full rendition/literal colors,
and two physical clients with exact local/server composition, retained producer
identity and successful detach/terminal restoration. Report SHA-256:
`6d5898cba3553f9cc3ea2a3a863d2c98aaffcee84275fc66433fa433d6a87c7f`.
Package manifest SHA-256:
`9595a52aa208d998e7ea633c4a15197e275d2f056f619a2642059b3ed4c596a1`.
Recorded integrity comparisons verified 604/604 native inputs, 687/687 package
inputs and 241/241 installed files.

The installed external SDK check
`CARGO_BUILD_JOBS=1 python3 scripts/theme-policy-sdk-check.py --prefix target/install-0661 --output target/evidence-0661/sdk-final.json`
passed one case, zero skips, in 8.077 seconds on the preceding recorded package
`087ba1ab448ef955a94b14ff76382341bf60bf75bf543cb3edc7a4be14db3dfd`.
It verifies an independently built ordinary module, scoped theme/presentation
callbacks, read-only owned work, requested paint and preserved peer/literal state.
This evidence remains valid because the public native API is unchanged and the
runtime library is byte-identical at SHA-256
`9c671510f7dc36218f1413567e46b8e8f97a5160b466e1858c26584ef76209ab`;
it is not a new SDK run on the repaired package.

The topic/operator/resource contracts, twelve additive capability components and
E-03/E-12/E-19 records already include the delivered behavior and recovery repair.
[Documentation validation](doc/VALIDATION.md#validation-06-61) records actual
catalogue, capability, link, epic-mirror and 132-file manifest checks. Broader
capability and epic statuses remain unchanged. Prerequisites are complete and
there are no joint-work members. G06.5/G06.7 own subsequent Group 06 integration,
G07.2 owns the complete theme cascade, Groups 09/10 own durable preferences, and
G12 owns final installed-product acceptance. Those tasks and gates remain open;
no full suite or group gate is claimed here. No additional tests were run in this
tracker-recording step.
<!-- /task-completion: 06.61 28b514251038d9ff726770adc7d8ed628bcd2dea7774d672d0065d5e6ed65d30 -->

<a id="todo-06-43"></a>
## 06.43 — Implement view-local hierarchy collapse and expansion

### Completion recorded 2026-09-13

Canonical task: [06.43](TASKS.md#todo-06-43). Recorded at HEAD `c16e309e8a79ff2870d2313ba8a70e9c116c0a28`.

<!-- task-completion: 06.43 d97bff8533f2b0fcda007678a9f8e6ee3f2c90a29703624e0052f68b693c994f -->
Delivered ordinary `workspace.collapse`, `workspace.expand` and
`workspace.collapse-inspect` commands, plus `presentation.collapse` and
`presentation.expand` prompt/status adapters using the captured root and Prefix
workspace. Workspace/session/window/pane and directly entered content occurrences
collapse independently, expose compact structured status and an expand action,
and retain local layout, selection, focus, zoom and review state. Expansion
reconciles current geometry, deliberate navigation, moves and deletion. Hidden
presentation stays lazy; actual containment, retained content and producer
identity/lifetime remain unchanged. Stale commands/actions reject without
retargeting input; cancelled interactions preserve drafts and release admission.
The packaged [operator guide](modules/HIERARCHY-COLLAPSE.md) describes the ordinary
terminal controls and explicit non-TUI commands.

Complete affected geometry publication and result storage are admitted before
effects. Iterative preparation has no arbitrary hierarchy/declaration ceiling;
expected stale/resource rejection preserves the prior state. Focus notification
failures preserve committed effects and their full diagnostic through continued
command documents, without disabling an unrelated provider. Focused regressions
exercise 520 panes / 1,040 changed descendant rectangles over four cycles in an
already nonempty publication batch, every declaration and exact resource counts,
a 28 KiB Unicode status name, a one-column expand action, and complete 16,800-byte
UTF-8 rejection text after both focus callbacks.

Source/build identity: x86-64 GNU/Linux, Rust 1.98.1; implementation base
`2d9b9fe1829e8001dc5482541c2455ab4cd15504` plus the task changes. Final package
provenance records metadata-only HEAD
`c16e309e8a79ff2870d2313ba8a70e9c116c0a28`. The verified optimized hybrid identity
is `a28dd5363601e89b8cfa33793664739d2d1610a617ecc4796e2b1915515c4eca`.
The completion review matched all 608 native and 692 package source inputs and
all 243 installed artifact hashes. Detailed commands, logs, artifact hashes,
repaired initial failures and review findings are preserved in
[the component evidence](doc/06-43-EVIDENCE.md).

Focused Cargo checks already run, with this environment supplied on each command:

```sh
CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/mnt/plymux/target/0661 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0
```

| Exact command | Recorded result |
| --- | --- |
| `cargo test --offline --locked -p plymux-core --test collapse -- --nocapture` | 7 passed, 0 failed/ignored; 0.91s |
| `cargo test --offline --locked -p plymux-modules --test hierarchy_collapse -- --nocapture` | 2 passed, 0 failed/ignored; 0.00s |
| `cargo test --offline --locked -p plymux-core --test focus invalid_requests_are_atomic_and_collapsed_children_unavailable -- --nocapture` | 1 passed, 0 failed/ignored; 0.00s |
| `cargo test --offline --locked -p plymux-modules --test hierarchy_collapse complete_large_focus_notification_preserves_committed_visibility_and_callable_owners -- --nocapture` | 1 passed, 0 failed/ignored; 0.00s |
| `cargo test --offline --locked -p plymux-modules --lib default_presentation_collapsed_occurrences_keep_exact_status_and_expand_actions -- --nocapture` | 1 passed, 0 failed/ignored; 0.01s |
| `cargo test --offline --locked -p plymux-modules --lib default_presentation_collapse_adapter_uses_bound_workspace_and_preserves_root_and_peer -- --nocapture` | 1 passed, 0 failed/ignored; 0.00s |
| `cargo test --offline --locked -p plymux-native --lib presentation_preparation_reads_shared_producer_once_and_refreshes_each_cut -- --nocapture` | 1 passed, 0 failed/ignored; 0.01s |
| `cargo test --offline --locked -p plymux-native --lib hidden_and_cyclic_occurrences_are_bounded_without_resource_changes -- --nocapture` | 1 passed, 0 failed/ignored; 0.00s |

Installed affected-path commands already run successfully:

```sh
CARGO_BUILD_JOBS=1 python3 scripts/plymux-package.py build --output target/package-0643
python3 scripts/plymux-package.py install --image target/package-0643/image --prefix target/install-0643
/usr/bin/python3 scripts/hierarchy-collapse-check.py --prefix target/install-0643 --output target/evidence-0643/installed-final.json
```

The [final installed report](target/evidence-0643/installed-final.json) passed
6 cases, 129 ordinary commands, zero skips in 5.499 seconds. Semantic clients
and two real terminals (96x24 and 72x20) independently collapsed nested
occurrences sharing one PTY, retained exact local state and producer output,
rejected stale input, and restored exact cells through the ordinary prompt and
mouse expand action. Peer cells/cursor and producer PID/resource/home remained
unchanged; no UI command/mouse bytes reached the producer. Both clients detached
and restored terminals; the server exited zero with empty stderr. Collapsed and
restored terminal images were visually inspected in the
[retained gallery](target/evidence-0643/installed-final/index.html). Report SHA-256:
`f17f89f163255201414d732d1a26b2a7f9dc8ebb4eee8f542177e677621a24f3`;
driver SHA-256:
`55c8a59afbb03d6938ede73eb4131490ca20e18d3bfe6d76093b9ed40409a400`.

Existing static evidence records `python3 scripts/tasks.py check --generated`
(389 tasks, 382 work units, zero cycles), `python3 scripts/capability-ledger.py`
(742 rows, 13 inventory crosswalks, zero errors; `acceptance_executed:false`),
changed-document link/JSON/epic-mirror review, `git diff --check`, and
`sha256sum --check --quiet SHA256SUMS` from `doc/`. Applicable containment,
client-surface, plugin-application and resource-boundary contracts, capability
component records, synchronized E-07/E-10/E-11 evidence, changelog, validation
record and documentation manifest were updated without closing broader scope.

Only this implementation item is complete. No full suite or group gate ran;
Group 06 still has implementation work. 06.32 owns the visibility consumer,
06.44 tree presentation, 09.23 selected durable preferences, G06.5/G06.7 combined
integration and G12 final installed acceptance. Those obligations remain pending.
This tracker-recording step reuses verified evidence and runs no additional tests.
<!-- /task-completion: 06.43 d97bff8533f2b0fcda007678a9f8e6ee3f2c90a29703624e0052f68b693c994f -->

<a id="todo-06-98"></a>
## 06.98 — Identify and fix excessive long-running demo-server memory growth

### Completion recorded 2026-09-13

Canonical task: [06.98](TASKS.md#todo-06-98). Recorded at HEAD `2abdb1738affda8a292739ebf3d4814fe4b5655e`.

<!-- task-completion: 06.98 fc6eaef1265c9f48f5ea858eda4f598f65bbd925d260a0f8a3bad5dcb377cc92 -->
Verified against implementation base `2abdb1738affda8a292739ebf3d4814fe4b5655e` plus the 06.98 working changes on x86-64 GNU/Linux. Full incident metadata, owner attribution, measurements, failures, source hashes and focused results are preserved in [the 06.98 evidence record](doc/06-98-EVIDENCE.md).

Automatic physical-client effect polling incorrectly entered accepted user command history, retaining cloned arguments/results after successful polls and client retirement. The same faulty path exists in the copied incident build and the pre-repair current build. Three fixed ordinary services (`view.effects.state`, `view.effects.claim`, `view.effects.ack`) now share native validation, connection/view authority, job admission and complete result transport without creating user-history records. Explicit commands still retain their complete history. Both document-transfer allowlists support the services without requiring `core.commands`; full ACK bytes and resource/stale recovery remain usable across packet chunks without replaying an external effect or stopping its producer. No history/view/workload ceiling, eviction or restart workaround was introduced.

The original reported PID was absent, so its exact nine-hour workload/heap cannot be reconstructed. Available setup and the copied incident installation were preserved and verified (230 files; native identity `b98390e8e937073b7763962e39530e4af110a6b933f898a9c90b491445bb6f36`). Fresh isolated observations reproduce the retention on that installation and on current pre-repair identity `a28dd5363601e89b8cfa33793664739d2d1610a617ecc4796e2b1915515c4eca`. The current negative control completed exact workload and cleanup, then failed the stable-history assertion as expected: 24 records at baseline, 73 after two idle seconds, 236 after ten cancelled UI cycles and 396 after output/quiet/detach. Occupied allocator storage rose from 4,448,336 to 12,290,000 bytes; anonymous memory grew 251.2 KiB per cycle over the last five UI cycles. Diagnostics released only their own records.

Focused commands already run during implementation (not rerun for this tracker update):

```sh
CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/mnt/plymux/target/0661 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0 cargo test --offline --locked -p plymux-native --lib effects::tests -- --nocapture
target/0661/debug/deps/plymux_native-40f6565111b352d1 --exact ordinary_client::tty::ready_input_tests::ordinary_tty_ready_tiles_accept_input_and_unchanged_reply_releases_held_suffix --nocapture
target/0661/debug/deps/plymux_native-40f6565111b352d1 --exact ordinary_client::tty::recovery_tests::ordinary_tty_retries_presentation_pressure_preserving_paste_and_queued_keys --nocapture
CARGO_BUILD_JOBS=1 python3 scripts/plymux-package.py build --output target/package-0698
python3 scripts/plymux-package.py install --image target/package-0698/image --prefix target/install-0698
/usr/bin/cc -std=c11 -O2 -Wall -Wextra -Werror -fPIC -shared -pthread tests/native/memory-allocator.c -o target/evidence-0698/memory-allocator.so
python3 scripts/memory-allocator-launcher.py --prefix target/install-0698 --library target/evidence-0698/memory-allocator.so --output target/evidence-0698/repaired-sampler.py
/usr/bin/python3 scripts/server-memory-check.py --prefix target/install-0643 --output target/evidence-0698/current-unfixed-attached --cycles 10 --output-cycles 10 --fixed-clock --allocator-launcher target/evidence-0698/current-sampler.py --expect-stable-history --wire
/usr/bin/python3 scripts/server-memory-check.py --prefix target/install-0698 --output target/evidence-0698/repaired-attached --cycles 30 --output-cycles 10 --fixed-clock --allocator-launcher target/evidence-0698/repaired-sampler.py --expect-stable-history --wire
/usr/bin/python3 scripts/server-memory-check.py --prefix target/install-0698 --output target/evidence-0698/repaired-output-retention-rerun --cycles 1 --output-cycles 10 --fixed-clock --allocator-launcher target/evidence-0698/repaired-sampler.py --expect-stable-history --wire
/usr/bin/python3 scripts/terminal-effects-check.py --prefix target/install-0698 --output target/evidence-0698/effects-delivery.json --case delivery
```

The native selection passed five cases; the two exact existing input cases each passed. No failures or ignores remained. They cover 256 automatic requests without history/admission accumulation, continued service under exhausted explicit-history admission, exact 221,184-byte ACK data, unchanged explicit attribution, foreign-view/operation rejection, document continuation without `core.commands`, resource retry, stale recovery and partial physical output without replay. Final test executable SHA-256: `8d87585826786c8c95e3a94bca121dbe17c8b866f4cee0c23ff773debd563acb`.

Build/install and the repaired runs passed. Installed optimized hybrid identity: `d5456460119b3c622531e4050058de74812755593175796ec212877e67d342ac`; native library SHA-256: `53e174a1003e9062b3a24d2dd5f540ad3a207a73ed681c9b7fc9e5bbef6f265f`. Build verification found zero mismatches across 243 installed files, 12 runtime artifacts, 610 native inputs, 694 package inputs and 14 retained C artifacts. All 610 native source inputs still matched the reviewed working tree at completion inspection.

The repaired 30-UI/10-output-cycle run passed 161 exact display/input assertions in 33.447 seconds. History stayed at 14 setup/user records through 682 automatic claims, idle, cancelled interactions, output, quiet and detach. Anonymous memory increased only 4 KiB over UI cycles 10–30 (0.2 KiB/cycle), with zero growth over the last five cycles. Baseline RSS/PSS/anonymous memory was 26,712/19,875/6,624 KiB; quiescent values were 28,280/21,411/7,872 KiB; detached sampled maxima were 28,752/24,301/8,344 KiB. Kernel RSS high-water was 28,948 KiB; sampled allocator occupancy peaked at 6,162,288 bytes; all sampled server swap was zero. Allocator samples are timestamped observations, not continuous heap profiling; the detailed record documents nearest-sample timing and libc retained capacity.

The 13.450-second source-accounting adjunct also passed with history fixed at 14. Cancelled UI work added no canonical data; actual producer redraws added separately reported source/record charges, quiescence added none, and detach caused the existing producer fallback-resize redraw. Hidden producer retention stayed unchanged. Detach released one physical root, six views, one subscription and the 262,144-byte connection reservation while preserving shared producers until explicit fixture shutdown. Exact input, restored cells/styles/cursor, independent producer/containment state, terminal restoration and zero-status client/server cleanup passed.

Installed effect delivery passed six cases/59 commands with zero skips, including complete 80,008-byte title and 240,024-byte Unicode URI transfer, single delivery across competing physical clients, claim/ACK admission release and uncertainty handling, plus 184,024-byte clipboard payload and exact 245,376-byte encoded reply with one adapter invocation per write/read. Corrected fixture failures and an adjunct startup-lock failure remain recorded separately; none is counted as a pass.

The known issue, authoritative protocol/effect/resource contracts, applicable capability rows and E-10 component evidence are updated. Broader capability/epic scope remains open. G06.3 and G06.6 own reuse of this evidence at the Group 06 gate; G12 owns final installed-product acceptance, and 09.22 retains durable explicit-history ownership. No full group suite, long soak or group gate was run or closed for this implementation. Earlier evidence is preserved.
<!-- /task-completion: 06.98 fc6eaef1265c9f48f5ea858eda4f598f65bbd925d260a0f8a3bad5dcb377cc92 -->

<a id="todo-06-32"></a>
## 06.32 — Present hierarchy, modes, and lifecycle state in the ordinary client

### Completion recorded 2026-09-13

Canonical task: [06.32](TASKS.md#todo-06-32). Recorded at HEAD `a81cd715a29605cd6fbd32cc73b2e0683357717b`.

<!-- task-completion: 06.32 81cb49d935d9d50e9963b6bac91d8da2d179535eb4dcf4a2d36b09fd93e5f402 -->
Delivered ordinary shared hierarchy and lifecycle presentation through the default-presentation module, structured status and public semantic subscriptions. Actual workspace/session/window/pane/content identities, view versus home, selected/focused state, Prefix/mode and command feedback remain inspectable when display rows clip them. Empty and unresolved roots display recovery guidance; direct interior entry, repeated/collapsed occurrences, resize and view-local themes preserve producer ownership, independent peers, source provenance and explicit application styles. UI labels remain separate from canonical text and PTY input.

Provider context includes typed lifecycle, request/generation, exit code/signal, partial state and complete diagnostics. Unresolved roots retain fenced detach/command recovery; retargeting requires an explicit replacement. Existing physical clients recover from an exactly identified retired regional stream before accepting fresh input. Confirmed feedback dismisses with Escape without sending that key to the application or erasing shared results. Public connection/view-scoped interaction observations retain complete private command documents and completion receipts before retirement; unrelated observers cannot read them.

Resource handling preserves complete values beyond display/cache/message chunks. Snapshot policy charges live context and releases consumed observations. Publication refusal or observer failure preserves exact completion and partial-effect receipts without replay or unrelated producer shutdown. Native semantic queues retain eight updates per interest and 16 MiB across interests, with explicit gap/current-resnapshot recovery rather than a promise of complete event history. Owned view subscriptions can open after target deletion, preserve the unresolved identity, and release live admission on resnapshot/unsubscribe/retarget/close. Provider withdrawal admits immutable text declarations for exact resource/provider bindings before effects; full canonical export remains available while callbacks and input authority are withdrawn. Unknown/opaque bindings remain rejected, and resource/binding retirement releases declaration metadata. Source pins retain their ordinary live admission and release policy.

[Detailed implementation, exact commands, build lineage and preserved failures](doc/06-32-EVIDENCE.md), the [operator guide](modules/DEFAULT-PRESENTATION.md#hierarchy-and-recovery-context-0632) and [public contract](doc/CLIENT-PROTOCOL.md#hierarchy-and-lifecycle-observations-0632) accompany this completion. G05.1–G05.4, 06.42, 06.43, 06.49, 06.60 and 06.61 were complete; there are no joint-work members. Topic/resource documents, three additive capability components (T50-01-01/T50-01-02/T98-01-01), and synchronized E-10 Markdown/JSON records already describe the delivery while preserving broader stages/status and earlier evidence.

**Focused verification already run:** 22 distinct selected native cases and 20 module cases pass on the recorded affected builds. Cargo used `CARGO_BUILD_JOBS=1 CARGO_TARGET_DIR=/mnt/plymux/target/0661 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0`, with `--offline --locked`:

- `cargo test --offline --locked -p plymux-modules --lib ordinary_status_ -- --nocapture` passes four final hierarchy/lifecycle/hidden-layout cases. `target/0661/debug/deps/plymux_modules-cc896d4948d3813b default_presentation::formatting::tests --nocapture` passes 14 formatter cases. The recorded `content_lifecycle_presentation` and `lifecycle_only_exit_is_published_while_canonical_source_admission_is_blocked` module filters each pass, including real process exit/source-pressure behavior. Final formatter executable SHA-256: `8bc463c9f04b7cc936367804cfcc801ea6ddf7a70b856311f05ae2773b5dd7fb`.
- The exact native filters and outputs in the linked record cover full provider diagnosis, source provenance, private interaction publication/retirement, observer failure, complete partial errors, stale captured recovery, direct-root input controls, regional retarget recovery and Prefix/feedback ownership. The complete-feedback case preserves a 118,784-byte command and 208,896-byte completion through 4096-byte reads, with gap recovery and final admission release.
- `cargo test --offline --locked -p plymux-native --lib semantic_subscription_opens_after_target_deletion_and_retains_complete_recovery -- --nocapture` passes one case, none ignored: complete recovery strings repeated 4096 times, configured one-live-subscription refusal, three release/reopen cycles, retarget/close and intact peer. Executable SHA-256: `50323db261bbee461302ddc60ca943508d2651c12f5eb3f30a8366ea7b8425d1`.
- `cargo test --offline --locked -p plymux-native --lib withdrawn_text_provider_preserves_exact_canonical_export_and_releases_live_retention -- --nocapture` and the same resulting executable with `non_text_provider_cannot_export_placeholder_as_captured_source --nocapture` each pass. All 520,000 UTF-8 source bytes survive withdrawal and repeatable continued reads; pressure refuses before effects, retry succeeds, repeated disable has no new effects, and export/deletion/rebinding release admission. Native executable SHA-256: `142de7c31e0ef0a4aa526decf0da65c16cc90aecdf26741bd74c8eaeba528d5f`.

**Installed build/result:** Linux x86-64 GNU hybrid, pinned Rust 1.98.1, final source base `a81cd715a29605cd6fbd32cc73b2e0683357717b` plus these scoped working changes. `CARGO_BUILD_JOBS=1 python3 scripts/plymux-package.py build --output target/package-0632` and `CARGO_BUILD_JOBS=1 python3 scripts/plymux-package.py install --image target/package-0632/image --prefix target/install-0632` pass. Final contract is `c0277e5e77eaae57c816acb1a4015634b69f6c63ded2ac6f9a77ea3eb989071f`; package manifest SHA-256 is `e46d467a5483837950439b45277b6643d023695652d873d15e3d685db40194db`, runtime library SHA-256 `34b9ab588bd911d3d4073a58b3375f0a2d0cf905269ac6cc9246a5b08b68364c`. The verifier matches all 614 native inputs, 698 package inputs, 614 installed provenance inputs and 243 installed files. Completion inspection reconfirmed current source, driver and installed hashes without rerunning tests.

`/usr/bin/python3 scripts/ordinary-status-check.py --prefix target/install-0632 --output target/evidence-0632/ordinary-status.json --timeout 120` passes eight cases, 136 commands, zero skips in 20.440 seconds. The paired physical/public path covers empty hierarchy, direct interior roots, independent repeated/collapsed views, explicit source styling, Prefix/Escape, visible rejection and exact input, resize, actual exited7 status, unresolved-root retarget, and unavailable-provider recovery. The same full-scope subscription takes an explicitly recorded latest-state cut before exit is signalled, then receives draining revision426 and exited7 revision427 for generation1 with zero gaps or post-exit resnapshot; earlier event-history completeness is not asserted. Completed provider withdrawal has empty errors, exact canonical source/home remain readable, and activation truthfully reports restart-required with no effects. All five terminal attachments restore termios and exit0; server/reference exit0 before fallback, with empty server stderr. Report SHA-256: `c93d1f2051af26c5a169c2d994dce2393495f7e57ceb5b073314f964609d3531`.

**Required visual evidence:** `/usr/bin/python3 scripts/visual-parity-check.py --ratchet --prefix target/install-0632 --reference-binary /mnt/plymux-visual-parity/target/visual-parity/tmux-3.7c --output target/evidence-0632/visual-ratchet-prefix-owner-fixed` passes both full-stage dark/light main/server initial 96×26 scenes in 16.158 seconds with zero differing cells, exact cursors and complete observation/rendering. No reference refresh, masking or status substitution was used. It ran on `be3ed9429740ba4c9d22b7b93d563386f789d76d68a7d1aa66cd50aa69de070b`, manifest `9ffd01b7008ef6fd481daf7d37bbe601ecbdeca7e0c105bb3059c6964d824beb`, pinned tmux SHA-256 `ea46602fa7fd12d0a9a2cd37c97acb6e4737eac4b381551a3ac73c6cce5a4216`. Its unchanged presentation path remains valid after the focused subscription/export admission repairs; completion inspection checked the archived inputs. Earlier failed attempts and their exact drivers/artifacts remain preserved.

Static document integrity passed for 3438 local destinations, exact component mirrors and all 138 manifest files; the capability inspector passed 742 rows and 13 crosswalks without certifying application acceptance. Driver syntax and diff checks passed. No tests ran in this recording step.

**Pending integration:** G06.5/G06.6/G06.7, whole-group delivery and G12 remain open. 06.44 owns tree UI, 06.67 activity policy, Group 09 durable/automatic recovery and 12.13/12.14 GUI integration. This implementation completion does not close broader capabilities or E-10, and no broad suite, matrix, soak or benchmark campaign is claimed.
<!-- /task-completion: 06.32 81cb49d935d9d50e9963b6bac91d8da2d179535eb4dcf4a2d36b09fd93e5f402 -->

