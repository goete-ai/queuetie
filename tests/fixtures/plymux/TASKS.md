# Plymux — Task catalogue

This is the authoritative task catalogue. [TODO.md](TODO.md) is the generated
remaining-work view; [task tracking](doc/TASK-TRACKING.md) describes metadata,
advisory selection and deferrals that expire from Git commits. Run
`python3 scripts/tasks.py plan --next 10` for the live forecast; TODO.md is a
snapshot. If you know there are other more important tasks to do first, do that
instead, respecting actual prerequisites and the active task. Each task retains
its stable identity, full definition and completion checkbox here. Dependency
metadata determines readiness; prose records the capability and rationale. Use
`python3 scripts/tasks.py show ID` for the complete working context. After verified
completion, `python3 scripts/tasks.py complete ID --evidence-file PATH` records
agent-authored evidence and updates the checkbox and generated view; it does not
certify scope or run checks.

**Planning baseline:** [documentation revision 0.8](doc/README.md), 2026-09-05, incorporating workspace Prefix targeting, the absorbed dotfiles navigation plugins, and source-grounded persistence/templating behavior, client-local interactive surfaces, concurrent session subscriptions, and opt-in private buffers. [D-18](doc/DECISIONS.md#d-18) records accepted behavioral defaults and permission for small maintained third-party patches. **Implementation status:** Group 01 focused implementation and Groups 02/03 native delivery have [recorded evidence](DONE.md); Group 04 terminal extraction is in progress. [D-19](doc/DECISIONS.md#d-19) pins tmux 3.7c and Rust 1.98.1; [D-20](doc/DECISIONS.md#d-20) preserves their source history in this repository. [D-21](doc/DECISIONS.md#d-21) clarifies host/plugin responsibilities and lazy virtual text. [D-22](doc/DECISIONS.md#d-22) adds required projected native events and inline typed queries, owned by pending 04.15–04.17. [D-23](doc/DECISIONS.md#d-23) adds static/dynamic plugin dispatch and a static-only build delivered in 04.18. [D-24](doc/DECISIONS.md#d-24) fixes per-kind order before dispatch and makes defining-module query contexts immutable and event contexts mutable in 04.15–04.17. [D-25](doc/DECISIONS.md#d-25) permits arbitrarily long finite host-drained chains with yielding rather than total-work cancellation. Real PTY and ordinary-client integration remains Groups 04–06 work; native component completion does not certify M-2/G06.9. See [build evidence](doc/BUILD-BASELINE.md).

[D-39](doc/RESOURCE-LIMITS.md) adds required repairs [06.74–06.81](#todo-06-74)
and [09.32](#todo-09-32) for source-inspected arbitrary restrictions. Complete
finite operations span bounded work units while preserving inputs, results and
identities. The new input-integrity repair has the highest advisory priority at a
coherent boundary; active work and existing completion evidence remain intact.

The [second audit](doc/RESOURCE-LIMITS.md#second-source-audit-after-the-planning-commit)
adds [06.82–06.87](#todo-06-82) and concrete extensions to 06.63/06.76/06.78 for
progress, resource recovery and complete operation/effect ownership. These are
required repairs over delivered foundations, with evidence reused at their
existing gates; no completion is implied by documenting the defect.

The [third audit](doc/RESOURCE-LIMITS.md#third-restriction-audit) adds
[06.88–06.91](#todo-06-88), classifies `ModelError::LimitExceeded` callers and
extends existing admission/authoring owners. Focused representative repairs are
recorded separately from the still-pending full capabilities and group gates.
The [ordinary boundary review](doc/RESOURCE-LIMITS.md#ordinary-boundary-review)
applies to affected implementation paths without requiring recurring global audits.

This is the executable-work breakdown of the [30 epics](doc/EPICS.md), organized into implementation groups with extended testing between them. The topic documents, [requirements](doc/REQUIREMENTS.md), and [decisions](doc/DECISIONS.md) remain authoritative for scope. This file adds task granularity and proposed execution order; it does not declare unresolved implementation choices settled or replace `doc/epics.json` with another epic definition.

The [interactive redraw diagnosis](doc/CLIENT-REDRAW-DIAGNOSIS.md) adds required
[06.95–06.97](#todo-06-95) at priority 10 for unnecessary screen replacement,
waits between ready rendering/transport chunks, and mixed Rust/C optimization
in installed packages. Schedule these repairs at the next coherent task boundary;
preserve active work and existing evidence. G06.3 reuses their focused results;
their implementation does not wait for final Group 12 performance tuning.

The [required themed focus repaint](doc/KNOWN-ISSUES.md#themed-focus-repaint)
follow-up adds [06.99](#todo-06-99) at priority 5. Active/inactive pane backgrounds
must remain distinct while complete recoloring becomes as responsive as the
configured tmux reference. This is prerequisite-ready work after the active task,
not deferred Group 12 tuning; prior 06.95–06.98 evidence remains intact.

[Live command-history retention](doc/COMMAND-HISTORY-RETENTION.md) adds
[06.100](#todo-06-100) at priority 20, below the priority-5 focus repaint repair.
It delivers usable rolling byte/record limits before persistence; 09.22 consumes
that same live policy and record stream later. Current work and completed memory
repair evidence remain intact. This addresses intentional accumulation and
retention behavior, not a newly diagnosed leak.

[Plugin applications](doc/PLUGIN-APPLICATIONS.md) and [live server replacement](doc/LIVE-SERVER-REPLACEMENT.md) add pending work within the existing requirement/epic families: native application ownership, structured hierarchy status and collapse, a tree application, selectable leaf sizing, structural undo with orphan grace, compiled configuration, shell-context launch/promotion, and executable replacement preserving children. These additions do not expand the scope of completed Group 03 or 04.18 evidence. The Neovim plugin is a client of an external Neovim process; embedded native application code is a separate path.

[D-29](doc/DECISIONS.md#d-29) adds required [content discovery, concrete layouts and
client rendering](doc/CLIENT-SURFACES.md) in 06.50–06.54 and [same-boot main-server
crash survival](doc/LIVE-SERVER-REPLACEMENT.md#server-crash-survival) in 09.29–09.31.
All eight items start pending. Actual containment and server-managed view state
remain authoritative. Client-count-triggered rendering migration, mandatory full
intermediate rasters, shared-memory transport and a rendering relay remain
implementation options. Crash-call attribution and subsequent automatic refusal
are rejected; no callsite quarantine or special throwing API is required.

[D-30](doc/DECISIONS.md#d-30) adds pending [08.32](#todo-08-32)–[08.36](#todo-08-36)
for complete Vim mode lifecycle, lazy revisioned review edits, shared sequence
mappings, protected live/frozen admission and ordinary dirty-document/raw-effective
controls. [10.21](#todo-10-21) owns durable edit-document/source-closure recovery.
Normal is the default captured-review entry for Vim; new review documents are independent unless
explicitly shared. Live/frozen admission and following remain independent; no
live/frozen default is selected. Existing completed implementation bodies and
evidence remain unchanged. G08 delivers the live path without waiting for G09;
G10 verifies its actual durable intersection.

[D-32](doc/DECISIONS.md#d-32) adds pending [08.37–08.41](#todo-08-37) for
[pluggable editing engines and profiles](doc/EDITING-ENGINES.md). By default, all Plymux text editors inherit one engine from their
user/logical-client profile, with explicit context overrides under D-34 and shared
rich mapping definitions configured once per engine. Full Vim, Emacs and nano integrations are required;
Vim mode defaults remain engine-specific. The normal distribution includes all
three engines, runtime configuration and safe runtime switching. Custom compiled
profiles may independently omit engines, live mutators or switching with explicit
build capabilities; no new scripting interpreter or optional JIT is implied.

[D-33](doc/DECISIONS.md#d-33) makes the inspected `~/dotfiles/tmux/`
configuration the general source for shipped multiplexer binding defaults;
[default-binding policy](doc/PREFIX-ROUTING.md#default-bindings) and the
[pinned source](doc/SOURCES.md#l-06) govern 06.31's effective binding inventory.
In particular, `PREFIX+s` toggles the current and previously selected session in
the initiating navigation context, and `PREFIX+S` opens its private session
picker. Preserve case, user overrides and each context's effective editing-engine semantics;
ship native command bindings without a runtime dependency on the author's dotfiles.

[D-34](doc/DECISIONS.md#d-34) refines D-32: one engine across all Plymux editors
is the default, with explicit engine overrides by context kind or addressed
context. Precedence is instance override, then kind rule, then profile default;
contexts using the same engine share mapping definitions configured once.
08.37/08.40/08.41 own resolution, inspection and safe runtime changes. Changing
the default updates inheriting contexts while preserving overrides; targeted
changes affect only their addressed contexts. The separate runtime-switching
flag governs effective engine changes, including configuration reload, without
preventing startup configuration of mixed-engine contexts.

[D-35](doc/DECISIONS.md#d-35) extends the dotfiles source policy to the
[default visual presentation](doc/THEMES-AND-WORKFLOWS.md#default-presentation):
its palettes and status content, with the window-list bar at the top at every
workspace depth supported by the selected schema/drawing plugins. The default
omits the external Git segment and needs no daemon. New pending 06.58–06.61 own
[entity metadata and nonvisual connections](doc/ENTITY-METADATA.md), that installed
default presentation, and three ordinary theme-policy plugins: fixed,
scheduled/solar light-dark switching, and gradual geolocation-based solar change.
11.17 ships and demonstrates the external Git-status daemon example through the
same public command/metadata services. Styling, policy, time/location inputs and
view overrides remain configurable; these additions claim no completed behavior.

[D-36](doc/DECISIONS.md#d-36) adds pending [06.62](#todo-06-62) for the complete
[terminal text-style and cursor presentation path](doc/TEXT-STYLES-AND-CURSORS.md):
tmux-compatible attributes and combinations, the full underline family and color,
and block/bar/underline cursors with blink, color, visibility and default/reset.
One semantic style contract serves applications, themes, UI, annotations and
editing engines; capability reduction is local to the presenting client. The
focused interaction determines the presented cursor, so background application
updates cannot hijack a prompt/editor. Existing producer/rendition mechanisms are
foundation evidence, not an installed end-to-end claim. Groups 07–12 complete their
actual theme, engine, persistence, SDK and native-client intersections without
becoming reverse prerequisites for the Group 06 path.

[D-37](doc/DECISIONS.md#d-37) requires a pinned
[tmux user-feature crosswalk](doc/TMUX-FEATURE-PARITY.md), covering commands,
options, formats, hooks, chooser actions and other user-visible behavior rather
than assuming the existing Plymux capability ledger enumerates all of tmux.
[06.63](#todo-06-63) delivers complete [copy/paste buffer management](doc/BUFFER-MANAGEMENT.md).
[06.64](#todo-06-64) owns live parity closure and continued crosswalk maintenance;
06.65–06.71 give discovered capture/pipe, jobs/synchronization, access/activity,
chooser/utility, environment/linking, format and control-client gaps concrete
implementation owners. Native equivalents preserve user capabilities and accepted
Plymux ownership/view semantics; exact legacy command/key/wire spellings remain
separate compatibility choices. Building the inventory marks none of these new
items complete, and later engine/durable/native consumers retain their own gates.

**Known client defect:** [06.72](#todo-06-72) tracks the [split/zoom frame-limit exit](doc/KNOWN-ISSUES.md#todo-06-72) seen in the installed demo. It is a high-priority candidate for the next task selection after the current coherent task. The implementor may choose another ready item when a prerequisite or more urgent repair warrants it, briefly recording the reason; this note does not interrupt active work. The smaller-window workaround is not a fix.

## How to execute this backlog

At each new task boundary, run `python3 scripts/tasks.py plan --next 10` for the
shared advisory forecast and current deferrals. Inspect a candidate's canonical
body, joint members, prerequisite status and linked documents with `show ID`,
then record the chosen ready work with `select`. Inline metadata defines
prerequisites and durable ordering; the
implementor can choose another ready task with a reason. If you know there are
other more important tasks to do first, do that instead, respecting these
prerequisites. Continuations resume the current task. Use `defer ID --reason TEXT`
for a temporary postponement (five Git commits by default; `--for-commits N` can
extend it) and `undefer ID` for explicit removal. Live planning computes expiry
without an agent update and keeps the deferral record; short forecasts include
still-deferred candidates in soonest-expiring order, with their labels and
blockers intact. After verified completion, write the evidence body to a file and
run `complete ID --evidence-file PATH` to record it in DONE.md, mark the canonical
checkbox and regenerate the pending-only TODO snapshot. `sync` remains available
for manual reconciliation and derived-view recovery. See
[task tracking](doc/TASK-TRACKING.md) for the exact contract and
[dependency curation](doc/TASK-DEPENDENCIES.md) for staged-interface rationale.

[D-28](doc/DECISIONS.md#d-28) selects the reviewed performance mechanisms in the
existing pending owners: reentrant typed dispatch and scoped publication,
shared compact content and local lazy geometry, bounded async/frame admission,
pre-mutation persistence capture, incremental checkpoints, scoped undo and
prepared live replacement. These are implementation obligations with focused
checks, not additional tasks or a claim that their code or gates already pass.

- Task IDs `01.01`, `02.01`, etc. are stable. Retain completed items and their evidence; add child IDs when splitting work, and never recycle IDs. New checkboxes start open. A task closes with its stated deliverable and focused verification. Groups 02–12 close with their relevant integration/delivery checks; Group 01 has no additional gate.
- One implementation sequence is the whole Group NN: all its implementation items and added children, followed by its GNN.* gate. Work within that group can be implemented together. Use focused checks during implementation. At a completed group, run the relevant integration checks that establish its working delivery; reuse valid evidence. Group boundaries do not mandate expensive testing. Reserve final supported-platform/package acceptance for G12. A newer explicit user request for an earlier run takes precedence. Share valid results across gate items; fix failures and rerun only checks whose evidence the repair invalidates. Independent branches can continue while another group's gate runs. See [AGENTS.md](AGENTS.md) and [codette.toml](codette.toml) for the execution policy.
- Choose verification by the product risk or question it resolves, not an elapsed-time quota. Use short reproducible cases and representative measurements; stop when they answer the question. No fixed-duration soak, fuzz campaign, exhaustive benchmark or broad platform campaign is required by this backlog. Extended testing needs a demonstrated unresolved risk and explicit scope after the product and its supported-platform packages exist.
- Keep architectural performance review broad now while current verification stays focused. Consider plausible improvements before measurements exist, clearly marking hypotheses, expected benefits and ownership/correctness tradeoffs; [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries) separates this design work from the later trace campaign. Review data locality/allocation/copy and retention (05.04/05.15), typed gateways and compiled feature closure/code size (04.16/06.46), invalidation/batching and the input-to-output pipeline (04.17/05.05/06.03), persistence write amplification (09.03/09.04/09.19), and parallel pure derived work over retained immutable inputs outside live mutation borrows (05.09/06.41). These are design lenses, not accepted implementations or measured defects. Discuss and select useful candidates through their actual owners; unselected speculation does not create a generic framework, new acceptance gate or reason to hold completed delivery open. Planned interfaces, representations, ownership and data flow deserve at least as much scrutiny as implemented code, before implementation hardens their boundaries.
- Keep an evidence directory, with `tests/`, `bench/`, and `doc/evidence/` as proposed locations to settle in 01.02. Each gate produces runnable commands, logs, scenario assertions, measurements, known failures/skips, and a short verdict. A missing prerequisite is a recorded limitation, never a passing test. Required capability failures keep the relevant gate/epic open.
- The last `GNN.*` item in each group that has gates is its **delivery completion gate**: the larger working result of the whole sequence. Close it only after every implementation item/child and preceding gate in that group is complete and the stated result is evidenced on an identified build. Link the runnable entrypoints, artifacts, and applicable earlier results in DONE.md; reuse valid evidence instead of launching another full campaign for this checkpoint. If the combined delivery exposes missing work, add a stable implementation item in the owning group, finish it, and repeat only invalidated checks. Later consumers named in a gate retain their own delivery obligations; optional Group 13 remains outside required completion.
- [D-21](doc/DECISIONS.md#d-21) assigns common runtime/process, lifetime, input/publication and source/view/projection machinery to host/SDK facilities, with feature policy in ordinary plugins and physical presentation in ordinary clients. Shared library placement does not create first-party privilege. Existing 04.05/04.14, 05.05/05.09–05.11/05.15/05.16 and 06.33 own remaining production integration; G05/G06 verify it. This responsibility clarification does not mark any task or gate complete.
- Rust for the new engine/SDK, ordinary safe direct field access, actual ownership, independent recursive views, first-party plugin/client parity, both virtual-text modes, named entry, both workspace Prefix strategies, and first-party fuzzback/easy-motion are accepted requirements. Useful tmux C may remain permanently. Toolchain/linkage, storage, scheduling, CLI syntax, and detailed policies need the specific decision tasks below.
- Distinguish three completion levels: model/synthetic proof, real-system implementation, and integrated required-scope acceptance. Starting a dependent integration requires the relevant usable interface; it need not wait for every later cross-feature scenario of the supplying epic. In particular, deliver E-23's annotation contract before final Vim/persistence integration and complete its durability evidence with E-14/E-15.
- Maintain U-01 through U-18 throughout implementation. Every temporary adapter has an owner, state authority, consumers, resource bounds, and a retirement task. E-22 closes this work; it is not a second rewrite scheduled after everything else.
- Groups 01–12 constitute the required implementation backlog, including the ordinary runtime, configuration, command/UI, and installation obligations in [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md). Finishing a specification, inventory, wrapper, or demonstration does not finish the production capability it describes. Close broad parent items only after their concrete delivery tasks and supported capability rows are complete.
- New numbered tasks refine existing parents without renumbering them. Within a group, follow explicit prerequisites and the capability dependencies rather than assuming numerical order alone; decisions and registries precede their consumers even when the detailed child task was added later. Add newly discovered required work here before closing its parent. No required capability can be left as an unnamed future follow-up when G12 passes.

Task selection follows the [installed-path priority sequence](#installed-path-priority-sequence), including across unfinished groups. An active-group preference or numeric order cannot select 06.48 before its explicit G09.6 scheduling prerequisite. Continue eligible Group 07/09 work instead; an unfinished scheduling prerequisite leaves a task pending, not externally blocked. All Group 06 implementation still precedes its G06 gates.

## Group map and dependency order

| Group | Implement together | Start after | Roadmap relationship | Delivery completion |
| --- | --- | --- | --- | --- |
| 01 | Reproducible upstream baseline and executable state model | None | M-0; E-01/E-02 | Completed implementation evidence; no additional gate |
| 02 | Rust host, loaded native plugins, borrowing, publication | Completed 01.01–01.12 | M-1; E-03/E-04; begin E-19 | [G02.4](#todo-g02-4) |
| 03 | Recursive layouts, live hierarchy operations, selector/annotation foundations | G02 | M-1; E-07/E-11; early E-23/E-24/E-25 | [G03.6](#todo-g03-6) |
| 04 | Extract tmux terminal/physical-client mechanisms; extend native events, plugin builds and scoped mutation locality | Completed 01.01–01.12; extraction parallel with 02/03; profile/install uses 02.12; 04.15–04.19 follow native Group 02/03 interfaces before G04 closes | M-1/M-2; E-05; E-03/E-04/E-19 native extensions | [G04.5](#todo-g04-5) |
| 05 | Canonical text/history, leaf sizing, virtual-text layout, orphan resource grace | G03 and G04 | M-2; E-06/E-08; E-23 core | [G05.4](#todo-g05-4) |
| 06 | Ordinary clients, resource discovery, tiled/floating layouts, reusable rendering, native applications/status/tree, structural undo and visit history, compiled config, shell-context launch and pending drafts | G05; protocol design can start after G03 | M-2; E-10/E-24/E-25; E-23 transport | [G06.9](#todo-g06-9) |
| 07 | External application views, embedded application proof, themes and live annotation/entry policies | 06.49 and usable 06.41/06.33 application/input contracts; consume named Group 06 features for integration without waiting for G06 | M-3; E-09/E-12; E-23/E-24 integration | [G07.5](#todo-g07-5) |
| 08 | Pluggable Vim/Emacs/nano across all editing contexts, rich mappings/profiles, lazy review edits, protected admission, fuzzback/easy-motion | G07; reference/engine/plugin spikes start during 05/06 | M-3 through M-5; E-13/E-19/E-26/E-27 | [G08.7](#todo-g08-7) |
| 09 | Continuous persistence, retention, planned replacement and same-boot main-server crash survival | Start after 06.49 and usable publication/runtime services; G09 completion needs G07 and named Group 06 interfaces including 06.52 profiles, 06.56 drafts and 06.57 visit history, not G06 | M-4; E-14; early observer begins in 02 | [G09.6](#todo-g09-6) |
| 10 | Subtree packages, cooperative checkpoints, dirty Neovim and review-document restoration | Start after G09; complete interaction intersections after G08; adapter research can start earlier | M-4; E-15/E-16/E-17 | [G10.6](#todo-g10-6) |
| 11 | Workflow templates and complete public SDK dogfooding | Start after G07 and G10; final G11 delivery also requires G06 | M-5; E-18/E-19 | [G11.5](#todo-g11-5) |
| 12 | Finish bridge retirement, native macOS/Linux clients, SSH attachment and required-scope acceptance | G06, G08, G10, G11, and all earlier applicable gates | M-5; E-22 then E-21 | [G12.6](#todo-g12-6) |
| 13 | Optional native JIT evaluation and implementation | G02 plus usable E-19 SDK examples | Optional E-20; does not block G12 | [G13.2](#todo-g13-2) |

Final acceptance requires all required branches, even when work or testing overlaps. Start persistence early enough to influence publication/storage design. Start the real-application and Vim spikes before committing substantial interaction code. Group 02 installs its current host/modules/SDK through 02.12; each later group installs its own real assets, and 12.09 closes the complete distribution. A later integration assertion has an explicit owning task/gate and does not hold an earlier mechanism gate open.

<a id="installed-path-priority-sequence"></a>
### Installed-path priority sequence

Follow this dependency order when selecting work; numeric IDs are stable references, not execution order. Group 06 remains one sequence whose implementation may interleave with independently enabled Groups 07–10. Its G06 gates still wait for **all** Group 06 implementation, including 06.48–06.57.

1. After G05, prioritize [06.49](#todo-06-49)'s real installed server/CLI/terminal/non-TUI path. Settle 06.01/06.08's protocol/selector decisions, then implement the necessary startup configuration, listener/codec/dispatcher, bootstrap, client lifecycle and ordinary controls in their shared production owners. 06.49 owns completing and checking this minimum usable path; it does not wait for every command in 06.19, compiled configuration in 06.46, full status/tree presentation, shell promotion or adoption. Broad runtime/client parents stay open wherever their remaining stated scope is unfinished.
2. Use that installed path to complete actual feature contracts and consumers: 06.33/06.41 application/input ownership; 06.07/06.09–06.11 view/profile/entry; 06.13–06.15 Prefix; 06.35–06.44 client surfaces/buffers/status/tree; 06.45 structural history; 06.46 compiled configuration; 06.47 shell launch cooperation; 06.50–06.54 content discovery, concrete layouts and reusable client rendering; and 06.55–06.57 contextual shell input, pending command drafts and branching navigation visit history. Deliver the usable shell routing/draft editor and Plymux command prompt through existing Group 06 services before G06. Complete editing-engine integration is required through 08.31–08.41 before G08 closes: each user/logical-client interaction profile supplies an inherited default engine for all its Plymux text editors, including review, drafts, command prompts and search/picker queries, with explicit context-kind and addressed-context overrides under D-34 and shared mapping definitions per engine. Vim retains full modal editing with command editors initially Insert; required Emacs/nano engines implement their own editing semantics. These later consumers use the usable Group 06 interfaces without making full G06 depend on full G08. 08.41 consumes usable 06.16/06.20/06.46 configuration/build services, not the full G06 gate. Deliver 06.50/06.51 early, then floating/local presentation through those same services. Select 09.29's surviving process-owner boundary during runtime planning without making its completed recovery implementation a prerequisite to 06.49. These are not all prerequisites to starting Group 07 or 09: each consuming task needs its actual usable interfaces. Configuration proceeds from 06.16's typed foundation and 06.20's standard inspection/live-change service to 06.46's compiled extension and its own provenance/rebuild integration.
3. Group 07 starts after 06.49 and usable 06.41/06.33 application/input contracts. Final G07 additionally consumes its working entry/Prefix/annotation/status/tree paths, including 06.07/06.09–06.11/06.15/06.42–06.44 and 06.46 for the embedded proof. Group 09 starts after 06.49 and usable public publication/lifecycle services; full G09 additionally requires G07 and the implemented 06.07/06.09–06.11/06.22/06.33–06.46 contracts consumed by persistence, private buffers, undo and replacement, plus 06.52, 06.56 and 06.57 for floating-profile, draft-data and visit-history round trips at G09.5. Implement 09.29–09.31 alongside planned replacement; no final cleanup callback is available after an unplanned crash. Neither branch waits for 06.48 or G06. Group 08 proceeds after G07 under its existing dependencies.
4. **Schedule 06.48 only after G09.6 and 06.47.** This accepted product-priority ordering delivers ordinary use, real applications and durability before uncertain running-job adoption; it does not claim that adoption technically requires persistence or executable replacement. Retain 06.48's full implementation/support/failure obligations. Do not repeatedly investigate it because it is the next unchecked Group 06 ID.
5. Finish 06.48 and every other outstanding Group 06 implementation item, then run the relevant bounded G06 gates. Group 10 starts after G09 and closes interaction intersections after G08. Group 11 may implement workflows after G07/G10, but G11.5 additionally requires full G06 delivery for complete SDK/parity. G12 explicitly requires G06, G08, G10, G11 and all earlier applicable gates.
6. Deliver [12.12–12.15](#todo-12-12) near the end of the required cycle: shared native-client foundations, AppKit/SwiftUI macOS and GTK4 Linux applications, and SSH remote attachment. They consume the completed public client/rendering/interaction/SDK interfaces and existing 02.12 installation foundations. Final 12.09 packaging consumes their finished assets, then 12.10/G12 close required scope; native implementation does not wait for that final packaging closure. These clients precede G12.6 and do not add a required group after optional Group 13. A macOS client connecting to a Linux server does not require a macOS server port.

Runtime/configuration/CLI parent references from these consumer tasks name the **implemented public interfaces** supplied through 06.49 and the feature owner, not completion of every later command/option in an aggregate parent. No task may consume a missing interface or close a broad parent solely from this early path. This staged interface dependency avoids a false G06 → G09 → 06.48 → G06 cycle while preserving every group completion rule.

## Complete-product capability index

This index complements requirement/epic traceability: it identifies the concrete ordinary behavior that must exist when the backlog is finished. [01.12](#todo-01-12) maintains its operation/provider rows as executable evidence. The linked implementation items supplement their earlier contract/model tasks; the final [installed-product gate](#todo-g12-5) requires every required row and every preceding required group gate. Optional JIT is the only optional group.

| Delivered capability | Concrete production work | Integration evidence |
| --- | --- | --- |
| General-purpose operation completeness beyond internal work/table limits | [06.74–06.81](#todo-06-74), [09.32](#todo-09-32), with [06.65](#todo-06-65)/[06.73](#todo-06-73) | Reuse focused cases at [G06.2](#todo-g06-2), [G06.6](#todo-g06-6), [G09.1](#todo-g09-1), [G12.3](#todo-g12-3) |
| First installed server, ordinary clients and real shared terminal content | [06.49](#todo-06-49), using shared production owners | Focused 06.49 installed evidence; full delivery remains [G06.9](#todo-g06-9) |
| Native host, services, and controlled module lifetime | [02.03](#todo-02-03), [02.11](#todo-02-11), [03.20](#todo-03-20) | [G02](#todo-g02-1), [G03.5](#todo-g03-5), [G06.6](#todo-g06-6) |
| Static/dynamic ordinary plugins and a build without dynamic plugin loading | [04.18](#todo-04-18), [11.07](#todo-11-07) | [G04.2](#todo-g04-2), [G04.3](#todo-g04-3), [G11.3](#todo-g11-3), [G12.5](#todo-g12-5) |
| Registered host/plugin events, projected callbacks and inline typed queries | [04.15](#todo-04-15), [04.16](#todo-04-16), [04.17](#todo-04-17) | [G04.2](#todo-g04-2), [G04.3](#todo-g04-3), [G05.2](#todo-g05-2), [G11.3](#todo-g11-3) |
| Scoped navigation and publication work proportional to affected state | [04.19](#todo-04-19), with [04.16](#todo-04-16)/[04.17](#todo-04-17) dispatch integration | [G04.2](#todo-g04-2), [G04.3](#todo-g04-3); installed measurements in [06.49](#todo-06-49) |
| Build/install, runtime assets, and SDK outside the checkout | [02.12](#todo-02-12), [11.07](#todo-11-07), [12.09](#todo-12-09) | [G11.3](#todo-g11-3), [G12.5](#todo-g12-5) |
| Server endpoints, empty-server/first-shell bootstrap, stop | [06.17](#todo-06-17), [06.23](#todo-06-23), [06.24](#todo-06-24), [09.15](#todo-09-15) | [G06.5](#todo-g06-5), [G06.6](#todo-g06-6), [G09.4](#todo-g09-4) |
| Configuration, CLI dispatch/help/results, live options | [06.16](#todo-06-16), [06.19](#todo-06-19), [06.20](#todo-06-20) | [G06.5](#todo-g06-5), [12.10](#todo-12-10) |
| Client-local switchers/buffer lists and independently sized presentation | [03.21](#todo-03-21), [06.35](#todo-06-35) through [06.38](#todo-06-38), [09.23](#todo-09-23) | [G06.7](#todo-g06-7), [G09.5](#todo-g09-5), [G12.5](#todo-g12-5) |
| Concurrent session subscriptions and per-view window/zoom/layout/flow | [06.34](#todo-06-34), [03.16](#todo-03-16), [03.17](#todo-03-17), [09.23](#todo-09-23) | [G06.7](#todo-g06-7), [G09.5](#todo-g09-5), [G12.5](#todo-g12-5) |
| Common-by-default buffers, opt-in private ownership, individual publication | [06.39](#todo-06-39), [06.40](#todo-06-40), [09.24](#todo-09-24) | [G06.8](#todo-g06-8), [G09.5](#todo-g09-5), [G12.5](#todo-g12-5) |
| Wire protocol, semantic/frame subscriptions, independent clients | [06.02](#todo-06-02), [06.03](#todo-06-03), [06.18](#todo-06-18), [06.21](#todo-06-21) | [G06.2](#todo-g06-2), [G06.6](#todo-g06-6) |
| Create/name/order/move/delete every supported owned kind | [03.13](#todo-03-13), [03.14](#todo-03-14), [03.15](#todo-03-15), [05.16](#todo-05-16) | [G03.5](#todo-g03-5), [G06.5](#todo-g06-5) |
| Independent layouts, navigation, references, and profiles | [03.16](#todo-03-16), [03.17](#todo-03-17), [03.18](#todo-03-18), [03.19](#todo-03-19) | [G03.5](#todo-g03-5), [G06.5](#todo-g06-5), [G10.5](#todo-g10-5) |
| Named interior entry and both workspace Prefix strategies | [06.09](#todo-06-09), [06.13](#todo-06-13), [06.14](#todo-06-14), [06.15](#todo-06-15) | [G06.4](#todo-g06-4), [G12.5](#todo-g12-5) |
| Terminal controls, queries, input, launch profiles, and effects | [04.13](#todo-04-13), [04.14](#todo-04-14), [05.16](#todo-05-16), [06.25](#todo-06-25) | [G04.4](#todo-g04-4), [G06.6](#todo-g06-6), [G12.1](#todo-g12-1) |
| Canonical source/history, projections, retention, shell context | [05.14](#todo-05-14), [05.15](#todo-05-15), [05.17](#todo-05-17), [09.19](#todo-09-19) | [G05.1](#todo-g05-1), [G05.3](#todo-g05-3), [G09.4](#todo-g09-4) |
| Source-preserving inline virtual text and overlays | [05.09](#todo-05-09), [05.10](#todo-05-10), [07.07](#todo-07-07), [09.09](#todo-09-09) | [G05.2](#todo-g05-2), [G07.2](#todo-g07-2), [G10.4](#todo-g10-4) |
| Usable command/selection/status UI and default/custom bindings | [06.30](#todo-06-30), [06.31](#todo-06-31), [06.32](#todo-06-32), [06.33](#todo-06-33) | [G06.5](#todo-g06-5), [G06.6](#todo-g06-6), [G08.6](#todo-g08-6) |
| Real cooperative application views and both theme cascades | [07.09](#todo-07-09), [07.10](#todo-07-10), [07.11](#todo-07-11) | [G07.4](#todo-g07-4), [G12.2](#todo-g12-2) |
| Every applicable Vim family, source buffers/export/clipboard/paste | [06.22](#todo-06-22), [08.18](#todo-08-18) through [08.27](#todo-08-27), [08.31](#todo-08-31), [08.10](#todo-08-10) | [G08.1](#todo-g08-1), [G08.6](#todo-g08-6), [G10.5](#todo-g10-5) |
| Full Vim mode lifecycle and shared general/Vim sequence mappings | [08.32](#todo-08-32), [08.34](#todo-08-34), with [06.31](#todo-06-31)/[06.33](#todo-06-33) | [G08.1](#todo-g08-1), [G08.6](#todo-g08-6), [G12.5](#todo-g12-5) |
| Full Vim modal command editors, initially Insert when Vim is selected | [08.31](#todo-08-31) through [08.34](#todo-08-34), with [06.30](#todo-06-30)/[06.33](#todo-06-33)/[06.56](#todo-06-56) | [G08.1](#todo-g08-1), [G08.6](#todo-g08-6), [G08.7](#todo-g08-7), [G12.5](#todo-g12-5) |
| Inherited editing-engine default with explicit context overrides and shared per-engine mappings; complete Vim/Emacs/nano integrations | [08.37](#todo-08-37), [08.38](#todo-08-38), [08.39](#todo-08-39), with [08.31](#todo-08-31)/[08.34](#todo-08-34) | [G08.1](#todo-g08-1), [G08.6](#todo-g08-6), [G11.3](#todo-g11-3), [G12.5](#todo-g12-5) |
| Rich shared mappings/functions/expressions, compiled or runtime configuration, independent switching/rebinding build choices | [08.24](#todo-08-24), [08.34](#todo-08-34), [08.40](#todo-08-40), [08.41](#todo-08-41), with [06.16](#todo-06-16)/[06.20](#todo-06-20)/[06.46](#todo-06-46) | [G08.6](#todo-g08-6), [G11.3](#todo-g11-3), [G12.4](#todo-g12-4), [G12.5](#todo-g12-5) |
| Lazy review edits, original/effective toggles and dirty document controls | [08.33](#todo-08-33), [08.36](#todo-08-36), with [08.26](#todo-08-26)/[08.31](#todo-08-31) | [G08.2](#todo-g08-2), [G08.6](#todo-g08-6), [G12.5](#todo-g12-5) |
| Protected baseline/admitted content and independent freeze/follow under every editing engine | [08.35](#todo-08-35), with [05.15](#todo-05-15)/[09.19](#todo-09-19) | [G08.2](#todo-g08-2), [G08.3](#todo-g08-3), [G08.6](#todo-g08-6) |
| Durable review edits/undo and retained raw source with explicit shared views | [10.21](#todo-10-21), with [09.14](#todo-09-14)/[10.14](#todo-10-14)/[10.15](#todo-10-15) | [G10.1](#todo-g10-1), [G10.4](#todo-g10-4), [G10.5](#todo-g10-5), [G12.5](#todo-g12-5) |
| First-party fuzzback and easy-motion with complete interaction | [08.11](#todo-08-11) through [08.17](#todo-08-17), [08.28](#todo-08-28), [08.29](#todo-08-29), [08.30](#todo-08-30) | [G08.4](#todo-g08-4), [G08.5](#todo-g08-5), [G08.6](#todo-g08-6) |
| Continuous and explicit persistence, recovery generations, histories | [09.14](#todo-09-14) through [09.22](#todo-09-22) | [G09.1](#todo-g09-1), [G09.2](#todo-g09-2), [G09.4](#todo-g09-4) |
| Subtree packages, restore/clone, cooperative checkpoints, dirty Neovim | [10.14](#todo-10-14) through [10.20](#todo-10-20) | [G10.1](#todo-g10-1), [G10.2](#todo-g10-2), [G10.5](#todo-g10-5) |
| Workspace/session/window templates and real editor/LLDB/w3m workflow | [11.10](#todo-11-10) through [11.16](#todo-11-16), [11.01](#todo-11-01) through [11.06](#todo-11-06) | [G11.1](#todo-g11-1), [G11.2](#todo-g11-2), [G11.4](#todo-g11-4) |
| Ordinary external plugin parity for all first-party facilities | [11.07](#todo-11-07), [11.08](#todo-11-08), [11.09](#todo-11-09), [12.10](#todo-12-10) | [G11.3](#todo-g11-3), [G11.4](#todo-g11-4), [G12.5](#todo-g12-5) |
| Final retained-component cutover, native clients, performance fixes, complete product | [12.01](#todo-12-01) through [12.15](#todo-12-15) | [G12.1](#todo-g12-1) through [G12.5](#todo-g12-5) |
| Native applications, owned background completions, and external Neovim client distinction | [06.41](#todo-06-41), [07.09](#todo-07-09), [07.10](#todo-07-10), [07.12](#todo-07-12) | [G06.6](#todo-g06-6), [G07.4](#todo-g07-4), [G11.3](#todo-g11-3) |
| Structured status at workspace/session/window/pane levels, view-local collapse, tree application | [06.42](#todo-06-42), [06.43](#todo-06-43), [06.44](#todo-06-44) | [G06.5](#todo-g06-5), [G06.7](#todo-g06-7), [G07.2](#todo-g07-2) |
| Newest/smallest/largest/explicit-principal leaf producer sizing | [05.07](#todo-05-07), [06.20](#todo-06-20) | [G05.1](#todo-g05-1), [G06.5](#todo-g06-5) |
| Branching structural undo, bounded orphan grace and persistence-plugin serialization | [05.18](#todo-05-18), [06.45](#todo-06-45), [09.28](#todo-09-28) | [G05.3](#todo-g05-3), [G06.5](#todo-g06-5), [G06.6](#todo-g06-6), [G09.1](#todo-g09-1), [G09.4](#todo-g09-4) |
| Compiled configuration and reachable static plugin selection | [06.46](#todo-06-46), [11.07](#todo-11-07), [12.09](#todo-12-09) | [G06.5](#todo-g06-5), [G11.3](#todo-g11-3), [G12.5](#todo-g12-5) |
| Direct shell-context launches and cooperating-shell promotion; separate supported job adoption | [06.47](#todo-06-47), [06.48](#todo-06-48) | [G06.5](#todo-g06-5), [G06.6](#todo-g06-6), [G12.5](#todo-g12-5) |
| Planned server executable replacement preserving external children | [09.25](#todo-09-25), [09.26](#todo-09-26), [09.27](#todo-09-27) | [G09.2](#todo-g09-2), [G09.4](#todo-g09-4), [G12.5](#todo-g12-5) |

| Flat content inventory and maintained single-pane interface | [06.50](#todo-06-50) | [G06.5](#todo-g06-5), [G06.7](#todo-g06-7), [G12.5](#todo-g12-5) |
| Exact tmux-style pane behavior and independent floating layouts | [06.51](#todo-06-51), [06.52](#todo-06-52), [09.23](#todo-09-23) | [G06.5](#todo-g06-5), [G06.7](#todo-g06-7), [G09.5](#todo-g09-5), [G12.5](#todo-g12-5) |
| Public source/semantic/leaf/frame choice and reusable local rendering | [06.53](#todo-06-53), [11.07](#todo-11-07) | [G06.2](#todo-g06-2), [G06.3](#todo-g06-3), [G12.5](#todo-g12-5) |
| Dependency-based render reuse and bounded copies/retained memory | [06.54](#todo-06-54), [05.15](#todo-05-15) | [G06.3](#todo-g06-3), [G12.3](#todo-g12-3), [G12.5](#todo-g12-5) |
| Same-boot external application survival after main-server crash | [09.29](#todo-09-29), [09.30](#todo-09-30), [09.31](#todo-09-31) | [G09.2](#todo-g09-2), [G09.4](#todo-g09-4), [G12.5](#todo-g12-5) |
| Shared shell classification, per-view active routing, pending drafts and verified unsubmitted handoff | [06.55](#todo-06-55), [06.56](#todo-06-56) | [G06.5](#todo-g06-5), [G06.6](#todo-g06-6), [G12.5](#todo-g12-5) |
| Per-context branching visit history, deletion contraction and durable bookmarks | [06.57](#todo-06-57), [09.23](#todo-09-23), [10.13](#todo-10-13), [10.15](#todo-10-15) | [G06.5](#todo-g06-5), [G06.7](#todo-g06-7), [G09.5](#todo-g09-5), [G10.5](#todo-g10-5) |
| Native macOS AppKit/SwiftUI and Linux GTK4 applications with shared rendering and native input/accessibility | [12.12](#todo-12-12), [12.13](#todo-12-13), [12.14](#todo-12-14), [12.09](#todo-12-09) | [G12.2](#todo-g12-2), [G12.4](#todo-g12-4), [G12.5](#todo-g12-5) |
| SSH remote attachment through ordinary clients without a macOS server prerequisite | [12.15](#todo-12-15), with [06.17](#todo-06-17)/[06.18](#todo-06-18) | [G12.2](#todo-g12-2), [G12.4](#todo-g12-4), [G12.5](#todo-g12-5) |

## 01 — Reproducible fork baseline and executable state model

**Scope:** E-01, E-02. Read [reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md), [retention](doc/UPSTREAM-RETENTION.md), [containment](doc/CONTAINMENT-AND-VIEWS.md), and [language decision](doc/LANGUAGE-DECISION.md). This group establishes evidence and model invariants before extraction.

<a id="todo-01-01"></a>

- [x] **01.01 — Establish the actual tmux source baseline**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-01](doc/EPICS.md#e-01); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Obtain a coherent upstream checkout and pin its exact commit, source origin, local changes, and integrity information.
  3. Preserve the original Plymux and tmux histories through the two-parent merge specified by D-20; develop the fork in the combined root and document future ordinary upstream merges. Establish a ledger for permitted small third-party patches with pinned source/patch identities, purpose, build instructions, focused verification, and update/removal notes; owning component tasks add their actual patches while this baseline stays reproducible unmodified.
  4. Preserve tmux attribution, source identities, licenses, and applicable fixtures.
     - Do not use the old documentation's source-page inspection as a completed clone/build audit.
     - **Done when:** another checkout can reproduce the same unmodified source baseline.
  5. **Completed 2026-09-05:** pinned full-history tmux 3.7c checkout, strict repeatable bootstrap, provenance/update procedure, and empty patch ledger. The subsequent [D-20 merge](doc/DECISIONS.md#d-20) preserves both ancestries and imports all source into the tracked repository root; the separate reference clone remains optional. [Build evidence](doc/BUILD-BASELINE.md) and [completion record](DONE.md#todo-01-01) distinguish source acquisition from later Plymux integration evidence.

<a id="todo-01-02"></a>

- [x] **01.02 — Record the initial build and platform contract**


<!-- task: {"requires": ["01.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-01](doc/EPICS.md#e-01); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Prioritize the owner's daily environment and enumerate a small initial support matrix under D-18; resolve the remaining Q-01 baseline choices and select the Rust edition/toolchain, C compiler, target triples, native dependencies, build flags, and debug/release/sanitizer configurations.
  3. Create the minimal mixed Rust/C build scaffolding, dependency locks, and developer/CI entrypoints needed for this group.
  4. Record the initial platform scope and its acceptance; do not imply portability beyond tested targets.
  5. Keep proposed crate names flexible until boundaries are demonstrated.
  6. **Progress 2026-09-05:** Rust 1.98.1/edition 2024 selected, compiler/Cargo/rustfmt/Clippy installed, and local C dependencies installed. Rust/C smoke and upstream build pass under [D-19](doc/DECISIONS.md#d-19); complete product build scaffolding, platform scope, and build configurations remain open.
  7. **Implementation evidence 2026-09-05:** owner accepted this host as the initial target, deferring macOS. The [core workspace/build entrypoints](crates/plymux-core/README.md) and [recorded focused results](doc/BUILD-BASELINE.md#0102--product-build-and-accepted-initial-target) now supply the local-only Cargo lock, retained-C boundary, debug/release/C-UBSan builds, and CI entrypoint. Completion recording remains with the runner hook; full Group 01 gates remain pending.

<a id="todo-01-03"></a>

- [x] **01.03 — Inventory upstream test evidence**


<!-- task: {"requires": ["01.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [pinned inventory and runner evidence](doc/UPSTREAM-TEST-INVENTORY.md); [E-01](doc/EPICS.md#e-01).
  2. Enumerate actual tests, fuzz harnesses, scripts, fixtures, required programs, and driver assumptions in the pinned tree.
  3. Classify behavior as applicable, architecture-specific, intentionally changing, or currently unexecutable, with reasons.
  4. Prepare the unchanged upstream suite and use focused smoke checks to validate its harness. Reuse an affected upstream case when a Plymux change needs a behavioral reference; record baseline failures without requiring the whole upstream suite.
  5. Preserve original tests and provenance when creating adaptations later.

<a id="todo-01-04"></a>

- [x] **01.04 — Build a repeatable workload and measurement harness**


<!-- task: {"requires": ["01.02", "01.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [workload harness and evidence](doc/BASELINE-MEASUREMENTS.md); [E-01](doc/EPICS.md#e-01).
  2. Capture PTY input/output traces and workloads for terminal controls, sustained/hidden output, interactive latency, resize, long history, Unicode, and process shutdown.
  3. Measure throughput, latency distributions, CPU, allocations/copies where observable, and memory against declared sizes.
  4. Separate release performance runs from instrumented correctness runs.
  5. Save commands, fixture hashes, environment and warmup/repetition rules; establish regression thresholds from measurements before optimization claims.

<a id="todo-01-05"></a>

- [x] **01.05 — Refine all 18 upstream retention records**


<!-- task: {"requires": ["01.01", "01.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-01](doc/EPICS.md#e-01).
  2. Map U-01 through U-18 to pinned source/function subsets and their actual callers, globals, types, I/O, and scheduling dependencies.
  3. For each, distinguish behavior/algorithms worth preserving from implementation, storage, ownership, and policy to retain, split, or replace.
  4. Record interim/final owner, evidence required, and replacement trigger.
  5. Add explicit exit consumers and bounds for every proposed grid, history, event-loop, or old-engine bridge.
  6. Inventory alone does not prove permanent fit.

<a id="todo-01-06"></a>

- [x] **01.06 — Define durable identities and state placement**


<!-- task: {"requires": ["01.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-02](doc/EPICS.md#e-02).
  2. Implement a small Rust model with host root, owned objects/slots, shared resources, view instances, saved profiles, and explicit reference bindings.
  3. Keep names, ownership paths, object IDs, resource IDs, connection IDs, and profile IDs distinct.
  4. Give every occurrence a separate view ID, including repeated targets within one client.
  5. Keep layout rectangles, focus, wrapping, selection, and scroll state out of shared geometry authority.

<a id="todo-01-07"></a>

- [x] **01.07 — Encode ownership and lifetime operations**


<!-- task: {"requires": ["01.06"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-02](doc/EPICS.md#e-02).
  2. Model create/embed, move/reparent, create-content, open-view, split-view, close-view, delete-content, and clone as distinct operations with explicit scope.
  3. Reject ownership cycles and define bounded/rejected reference expansion cycles.
  4. Assert one real home per owned object, zero-client survival, and no producer creation from opening a view.
  5. Include sessions embedded directly in slots and root views aimed at interior workspaces.

<a id="todo-01-08"></a>

- [x] **01.08 — Prove borrowable storage before fixing public layouts**


<!-- task: {"requires": ["01.07"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-02](doc/EPICS.md#e-02).
  2. Separate content, per-view state, plugin-local state, and dispatch bookkeeping enough to lend real disjoint references.
  3. Exercise dynamically selected objects, broad exclusive world access, identity-preserving moves, and a shared-content/read plus view/write layout context.
  4. Decide storage only as far as this proof needs; product ownership need not be nested Rust allocations.
  5. Identify every proposed unsafe borrow-splitting/storage seam for later audit.

<a id="todo-01-09"></a>

- [x] **01.09 — Model source, annotation, and selector identities early**


<!-- task: {"requires": ["01.06", "01.07"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Virtual text](doc/VIRTUAL-TEXT.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-02](doc/EPICS.md#e-02).
  2. Add conceptual source anchors/revisions/affinity, shared versus view-scoped annotations, namespace identity, and derived projection mappings.
  3. Implement selector-to-object binding over the actual ownership model and profile-to-target compatibility checks.
  4. Distinguish source offsets from decorated cells, and endpoint selection from workspace lookup.
  5. Write representative empty/end-of-line anchors and rename/move/name-reuse examples before the rendering or CLI implementation fixes accidental semantics.

<a id="todo-01-10"></a>

- [x] **01.10 — Create executable model fixtures and traceability**


<!-- task: {"requires": ["01.07", "01.08", "01.09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-02](doc/EPICS.md#e-02).
  2. Build one canonical fixture containing at least three nesting levels, two sessions, a reference occurrence, two roots, and one repeated target in a single client.
  3. Add deterministic/randomized operation sequences with invariant checks and shrinkable/replayable failures.
  4. Link the fixture to S-01/S-02/S-03/S-14/S-16/S-20/S-22, marking unimplemented real-terminal/durable portions explicitly.
  5. Establish where subsequent tasks attach evidence without marking whole scenarios complete prematurely.

<a id="todo-01-11"></a>

- [x] **01.11 — Inventory the persistence and templating inspirations**


<!-- task: {"requires": ["01.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Templating behavior](doc/TEMPLATING.md); [Local source evidence](doc/SOURCES.md#l-03); [E-14](doc/EPICS.md#e-14); [E-15](doc/EPICS.md#e-15); [E-18](doc/EPICS.md#e-18).
  2. Pin the maintained `~/dotfiles/tmux` persistence/resurrect and `~/dotfiles/project` source identities, modifications, relevant entrypoints, contracts, licenses/notices, fixtures, and test prerequisites separately from upstream tmux.
  3. Inspect manual/headless save, selected generations, artifact publication, session serialization, restore collisions, shell histories/lineage, temporary-tool exclusions, and process/editor strategies against actual runtime code.
     - Record source prose drift, partial publication windows, and unrun assertions explicitly; inherited README claims do not prove native durability or idempotence.
  4. Inspect template discovery/provenance, explicit context substitution, immutable planning, collision/publication behavior, and tmux bridge examples as light design inspiration.
     - Do not require the legacy project language catalog, Make helpers, runtimepath framework, `session.tmux` format, or shell keystroke launch paths merely because they are present.
  5. Map useful behavior/fixtures to 09/10/11, record native adaptations under Q-08/Q-09/Q-11, and identify any compatibility import that requires a separate supported-scope decision before implementation.

<a id="todo-01-12"></a>

- [x] **01.12 — Establish the executable product capability and command ledger**


<!-- task: {"requires": ["01.05", "01.10", "01.11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime and command inventory](doc/RUNTIME-AND-COMMANDS.md#commands); [Complete delivery](doc/RUNTIME-AND-COMMANDS.md#delivery); [Requirements](doc/REQUIREMENTS.md); [E-01](doc/EPICS.md#e-01); [E-02](doc/EPICS.md#e-02); [E-21](doc/EPICS.md#e-21).
  2. Enumerate the supported operation families and their object/provider combinations, from empty-server bootstrap through ordinary workspace/session/window/pane use, configuration, interaction, continuity, extensions, and installation.
     - Include unsupported destinations, empty containers, stale identities, and absent capabilities as explicit outcomes; do not treat a happy-path demo as the whole operation.
  3. Give every row a concrete delivery task, public command or invocation, production handler location, focused verification, and integration gate. Start with the planning links and fill implementation evidence as code arrives.
  4. Cross-check terminal feature, Vim applicability, first-party registration, persistence schema, template root, and packaged-asset inventories against this ledger. Track missing rows as named work instead of relying only on R/E/S references.
  5. Distinguish design/prototype evidence from production delivery and final installed-product evidence; enforce these distinctions in later group reviews.
     - **Done when:** no declared capability is owned only by an audit or demo task; G12 can check every supported operation against executable installed behavior. Maintaining and closing the populated ledger continues through 12.08.

<!-- Retired gate anchors retained for historical evidence links; not tasks. -->
<a id="todo-g01-1"></a>
<a id="todo-g01-2"></a>
<a id="todo-g01-3"></a>
<a id="todo-g01-4"></a>

Group 01's implementation evidence is sufficient to start Groups 02 and 04.
The former baseline, stress, audit-review and delivery gates were removed by the
owner on 2026-09-06. No upstream validation campaign or repeated audit is required.

## 02 — Rust host, ordinary native modules, and mutation publication

**Scope:** E-03, E-04; begin E-19. Read [native plugins](doc/NATIVE-PLUGINS.md) and [architecture](doc/ARCHITECTURE.md). Settle Q-02 through a separately built and dynamically loaded module, not only a linked-in example.

<a id="todo-02-01"></a>

- [x] **02.01 — Specify and prove the native build/linkage contract**


<!-- task: {"requires": ["01.01", "01.02", "01.03", "01.04", "01.05", "01.06", "01.07", "01.08", "01.09", "01.10", "01.11", "01.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-03](doc/EPICS.md#e-03).
  2. Choose shared SDK/type/dependency artifacts, crate/linkage strategy, bootstrap representation, allocator/destructor ownership, panic/error behavior, and runtime/target constraints.
  3. Record the exact compatibility inputs beyond compiler version.
  4. Implement a cross-module allocation, callback, destruction, and shared-type proof before expanding the SDK.
  5. Keep native compatibility independent of future wire/disk schemas.

<a id="todo-02-02"></a>

- [x] **02.02 — Implement artifact preflight and registration**


<!-- task: {"requires": ["02.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-03](doc/EPICS.md#e-03).
  2. Bind compatibility metadata to the module bytes being loaded; check it before dynamic loading can run initialization code.
  3. Validate registration and declared dependencies before lending typed state.
  4. Cover missing/corrupt metadata, unsupported targets, incompatible shared artifacts, and dependency cycles.
  5. Describe post-load initialization effects accurately; a rejected handshake does not undo constructors.
     - Do not present metadata checks as native-plugin sandboxing.

<a id="todo-02-03"></a>

- [x] **02.03 — Implement host bootstrap and module lifetime**


<!-- task: {"requires": ["02.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-03](doc/EPICS.md#e-03).
  2. Provide registration, dispatch, scheduling, owned resources, and shutdown in a minimal host.
  3. State the chosen scheduling policy, with one mutation thread as the documented initial candidate, and identify which responsibilities are ordinary modules.
  4. Specify module residency, callback cancellation/draining, worker completion, destructor ordering, and failed initialization cleanup.
  5. Keeping code resident until shutdown is sufficient; arbitrary hot unload is not required.

<a id="todo-02-04"></a>

- [x] **02.04 — Expose actual state through useful borrowed contexts**


<!-- task: {"requires": ["02.03", "01.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-03](doc/EPICS.md#e-03).
  2. Publish shared model/view types and lend scoped reads/writes to ordinary safe Rust handlers.
  3. Support direct field assignments, disjoint dynamic acquisition, broad exclusive operations, and shorter reborrows into another plugin.
  4. Separate acquisition from access so fields do not require repeated handle resolution.
  5. Keep foreign-pointer conversion and alias validation inside explicit audited host seams; helpers must not replace native field access.

<a id="todo-02-05"></a>

- [x] **02.05 — Implement retained data and asynchronous work rules**


<!-- task: {"requires": ["02.04"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-03](doc/EPICS.md#e-03).
  2. Provide owned results, persistent IDs, and immutable retained snapshots that remain valid after an entrypoint.
  3. Require reacquisition for later live edits and revision checks before applying stale worker results.
  4. Ensure disk/compiler/analysis work cannot retain borrowed engine state across waits.
  5. Test snapshot readers while live state mutates and is removed; account for memory retained by snapshots.

<a id="todo-02-06"></a>

- [x] **02.06 — Define publication and partial-edit semantics**


<!-- task: {"requires": ["02.04"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. Implement direct edits plus explicit touch/commit, with coherent object/field/range/revision changes.
  3. Separate atomic publication from rollback, precise tracking from optional conservative invalidation, and failed/partial mutations from successful commits.
  4. End mutation borrows before unrelated observers run.
  5. Specify reentrancy, panic/error handling, and reconciliation of derived indexes without claiming arbitrary field writes are automatically detected or journaled.

<a id="todo-02-07"></a>

- [x] **02.07 — Add optional managed edits and batched effects**


<!-- task: {"requires": ["02.06"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. Implement ergonomic edits/transactions over the same public objects as raw assignments.
  3. Coalesce shared-content, structural, view-only, inline-layout, and overlay-paint invalidations separately.
  4. Demonstrate a grouped move and style edit published as one coherent change.
  5. Verify raw-plus-publication and managed paths produce equivalent declared effects while a view-only edit leaves other views' geometry untouched.

<a id="todo-02-08"></a>

- [x] **02.08 — Audit memory safety independently of notification discipline**


<!-- task: {"requires": ["02.05", "02.07"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. Identify every unsafe index, callback, storage operation, and C/loader invariant reachable from public fields.
  3. Make freely writable logical state and omitted publication incapable of causing undefined behavior in safe callers.
  4. Exercise valid but unusual field values and missed notifications; define logical-error handling separately.
  5. Document explicit unsafe escape paths and their allocation, aliasing, and lifetime obligations.

<a id="todo-02-09"></a>

- [x] **02.09 — Dogfood with separately built useful plugins**


<!-- task: {"requires": ["02.05", "02.07", "02.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. Extract initial workspace/layout behavior into ordinary modules and build an external example that directly edits shared and view fields, delegates a borrow, moves content, and retains a snapshot.
  3. Add a public commit/output observer that will later be replaced by persistence.
  4. Build examples without private host imports and demonstrate the runtime remains useful with optional modules disabled.

<a id="todo-02-10"></a>

- [x] **02.10 — Establish SDK correctness and hot-path evidence**


<!-- task: {"requires": ["02.09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. Add positive examples and compile-fail cases for overlapping exclusive references, escaped contexts, expired references, and unscheduled borrowed work.
  3. Exercise incompatible modules, safe delegation versus hidden reentry, callbacks, teardown, and rebuild while old code remains live.
  4. Inspect optimized representative direct field loads/stores and measure batched callback costs; compilation success alone is insufficient evidence for the dynamic boundary.

<a id="todo-02-11"></a>

- [x] **02.11 — Implement the production scheduler and bounded work queues**


<!-- task: {"requires": ["02.03", "02.04", "02.05", "02.06", "02.07", "02.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [Scheduling and publication](doc/ARCHITECTURE.md#5-scheduling-borrowed-contexts-and-publication); [Retention](doc/UPSTREAM-RETENTION.md#u-14); [E-03](doc/EPICS.md#e-03); [E-04](doc/EPICS.md#e-04); [E-10](doc/EPICS.md#e-10).
  2. Implement descriptor readiness, ordered I/O work, child-reaping hooks, timer deadlines, request dispatch, mutation publication, and owned worker-result delivery; register actual PTY/client/Prefix consumers in their owning later tasks to the chosen scheduler with one declared owner per descriptor/timer.
  3. Implement bounded dispatch batches and explicit queues for producers, commands, clients, and workers. Preserve ordered authoritative content and use separate policies for droppable obsolete frames, input, and durable records.
     - State when producer reads are paused or pressure is reported; do not silently discard history or starve interactive input behind sustained output.
  4. End live mutation borrows before observer dispatch or blocking work; return asynchronous results with identity/revision validation. Cancellation and resource deletion must invalidate pending work without stale callback access.
  5. Instrument queue depth, dispatch time, producer/input latency, worker ownership, and timer delays sufficiently to enforce the selected workload budgets; implement the fixes revealed by starvation or unbounded growth.
  6. **Done when:** real descriptors/timers and separately loaded asynchronous plugin workloads exercise bounded, responsive scheduling and cancellation under 02.03–02.08. Actual PTY/client load is required by G06.6; durable-writer integration is owned by 09.15/09.16 and G09, so those later consumers do not block G02.

<a id="todo-02-12"></a>

- [x] **02.12 — Implement incremental installation and runtime asset discovery**


<!-- task: {"requires": ["02.02", "02.03", "02.09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Delivery contract](doc/RUNTIME-AND-COMMANDS.md#delivery); [Native build contract](doc/NATIVE-PLUGINS.md); [E-03](doc/EPICS.md#e-03); [E-19](doc/EPICS.md#e-19).
  2. Implement build and staged-install targets for the current Rust host, ordinary modules, shared SDK/type artifacts, and their native dependencies; install into an isolated configurable prefix outside the checkout.
  3. Implement runtime discovery and compatibility checks for installed modules and assets. Exercise paths containing spaces, relocated supported prefixes, missing assets, and mismatched module/build identities without relying on the developer's home or dotfiles.
  4. Provide the asset registration/install mechanism used by later terminal definitions, default bindings/configuration, application adapters, templates, and help. Each feature task installs its actual assets as it lands; do not fabricate those future assets to pass this group.
  5. Build and load the separately compiled example from the staged SDK, run the current host/module proof from the installed location, and provide package-owned removal without deleting user state.
     - **Done when:** G02's real host/module/SDK artifacts work outside the source tree and later groups can extend the same distribution path. G06.5/G07.4/G10.5/G11.4 exercise their installed features; 12.09 completes the final distribution.

### G02 — Loaded-module, borrowing, and publication gate

<a id="todo-g02-1"></a>

- [x] **G02.1 — Exercise the actual dynamic boundary**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-03](doc/EPICS.md#e-03); [E-04](doc/EPICS.md#e-04).
  2. Build host and plugin separately from documented artifacts; load the plugin and perform S-08/S-16's native access, delegation, and publication operations. Real client and durable-persistence portions remain required at G06/G09.
  3. Run positive and compile-fail suites and S-17's deliberate loader compatibility failures. The extracted C parser/lifecycle integration remains required at G04.
  4. Confirm known incompatible modules fail before dynamic load and accepted registration precedes typed access.
<a id="todo-g02-2"></a>

- [x] **G02.2 — Verify lifetimes and observer ordering**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-03](doc/EPICS.md#e-03); [E-04](doc/EPICS.md#e-04).
  2. Run a short, reproducible integration workload covering dispatch, raw/managed edits, snapshots, failed initialization, partial edits, callback errors, and orderly shutdown under applicable instrumentation.
  3. Validate complete commit observations and disjoint view effects; use Rust-only checking where suitable and native instrumentation for loaded code.
  4. State tool coverage limits.
<a id="todo-g02-3"></a>

- [x] **G02.3 — Review parity and costs**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [E-03](doc/EPICS.md#e-03); [E-04](doc/EPICS.md#e-04).
  2. Compare observer results for both mutation styles, inspect the external example for unsafe ordinary handlers or proxy substitutions, and record optimized access/batching measurements.
     - **Exit:** real safe field access through a working build-coupled loader and coherent publication; persistence is still an observer prototype.

<a id="todo-g02-4"></a>

- [x] **G02.4 — Delivery completion: installed native host and usable direct-state SDK**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [Scheduling](doc/ARCHITECTURE.md#5-scheduling-borrowed-contexts-and-publication); [Installed delivery](doc/RUNTIME-AND-COMMANDS.md#delivery); [E-03](doc/EPICS.md#e-03); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. **Delivered result:** an installed Rust host loads separately compiled ordinary modules, lends actual shared/model/view state safely, publishes coherent changes, and schedules bounded asynchronous work. An external author can build and run the example against the installed SDK outside the checkout.
  3. One working path combines artifact preflight, direct and managed edits, delegated borrowing, an identity-preserving move, retained snapshots, and a public observer. Mismatched modules, partial edits, cancellation, failed initialization, and shutdown have demonstrated outcomes.
  4. Real descriptor/timer and worker workloads establish the scheduler and code/resource lifetime contract. Record the resolved native linkage/build identity and the host/module/SDK installation and removal commands for subsequent consumers.
  5. **Close when:** 02.01–02.12 and G02.1–G02.3 establish this installed delivery with shared evidence. Workspace command services, extracted C integration, actual PTY/client load, and durable writing retain their Group 03/04/06/09 owners; the current persistence observer is explicitly a prototype.

## 03 — Recursive layouts and live workspace services

**Scope:** E-07, E-11; foundation for E-23/E-24 and E-28/E-29/E-30 client/view/buffer identities. Resolve Q-03/Q-04's live behavior and prototype Q-14/Q-15 through synthetic providers before coupling to terminal storage.

<a id="todo-03-01"></a>

- [x] **03.01 — Implement recursive per-occurrence realization**


<!-- task: {"requires": ["G02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Build each view tree from shared membership with its own split topology, orientation/ratios, selected session/window, collapsed/zoomed state, geometry, focus path, and review position.
  3. Support two occurrences of the same target within one client.
  4. A resize propagates only through the chosen occurrence's descendants; rendering must not consult a global selected child or workspace rectangle.

<a id="todo-03-02"></a>

- [x] **03.02 — Define blueprint and local-layout reconciliation**


<!-- task: {"requires": ["03.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Implement the accepted default: untouched views follow shared blueprints, customized views retain their arrangements and expose new content as available to place. Define remaining insertion/reparenting/profile-transfer mechanics and explicit apply/reset behavior.
  3. Implement deterministic insertion/removal and profile transfer rules.
  4. Use examples with old-parent, new-parent, directly targeted, and repeated-reference views; do not overwrite unrelated local topology when shared membership changes.
  5. Record the remaining Q-03 mechanics and expected results against D-18; customized layouts cannot silently reset on membership changes.

<a id="todo-03-03"></a>

- [x] **03.03 — Compose surfaces directly and map input recursively**


<!-- task: {"requires": ["03.01", "01.09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Compose native child surfaces with clipping, borders, focus paths, and hit testing, without emitting/reparsing an inner ANSI stream.
  3. Preserve source/annotation identity through nested transforms.
  4. Implement zero/tiny dimensions, clipped/hidden descendants, and reference cycle handling.
  5. Separate unavailable presentation from producer lifetime so hiding or clipping content never stops ingestion.

<a id="todo-03-04"></a>

- [x] **03.04 — Implement identity-preserving structural commands**


<!-- task: {"requires": ["03.02", "03.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Expose create/embed, move, open/split/close-view, delete, and membership changes through the workspace service.
  3. Publish parentage, indexes, inherited-policy dependencies, and affected view reconciliation together.
  4. Preserve resource handles, process identities, bookmarks, and anchors across moves.
  5. Validate cycles and destination constraints before partial structural changes become observable.

<a id="todo-03-05"></a>

- [x] **03.05 — Implement reference lifetime and saved-profile semantics**


<!-- task: {"requires": ["03.02", "03.04"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Implement visibly unresolved references on target deletion and resolve remaining Q-04 tombstone cleanup/rebind/profile-ownership mechanics. Fresh attachment creates independent client state; explicit logical-client resume is distinct from profile selection. Define concurrent resume outcomes.
  3. Preserve an interior target's real home when it becomes a root view.
  4. Make last-view closure distinct from deleting content.
  5. Specify which local state follows a move and which stays with an occurrence; leave actual disk serialization to 09/10.

<a id="todo-03-06"></a>

- [x] **03.06 — Build workspace discovery and atomic identity binding**


<!-- task: {"requires": ["03.04", "03.05"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Maintain derived name/path indexes over actual owned objects.
  3. Implement exact-name, qualified-path, and ID resolution with explicit ambiguity/missing results, plus a coherent resolve-and-open boundary or revision/retry contract.
  4. Test rename, move, delete, and old-name reuse.
  5. A successful view retains its bound object ID rather than resolving the original text again.

<a id="todo-03-07"></a>

- [x] **03.07 — Define annotation records and the two layout seams**


<!-- task: {"requires": ["03.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Virtual text](doc/VIRTUAL-TEXT.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11); [E-23](doc/EPICS.md#e-23).
  2. Implement shared/view-scoped namespace records, source/view-relative anchors, mode, styled runs, ordering, visibility, and lifetime classification.
  3. Add tagged inline runs before wrapping and overlays after layout in a synthetic text scene.
  4. Expose actual fields through ordinary borrowed contexts and publish separate revisions.
  5. Keep placement caches derived; reserve source-to-cell and cell-to-source/annotation mapping in the compositor API.

<a id="todo-03-08"></a>

- [x] **03.08 — Expose provider and command registration**


<!-- task: {"requires": ["G02", "03.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Let ordinary modules register content/view capabilities, structural commands, semantic state, and composed surfaces.
  3. Implement a pure Rust synthetic text provider that never instantiates the legacy C grid.
  4. Supply actual shared read plus view write contexts for layout callbacks.
  5. Define missing-provider behavior and ensure first-party command registration does not depend on private bootstrap ordering.

<a id="todo-03-09"></a>

- [x] **03.09 — Build the synthetic architecture demonstration**


<!-- task: {"requires": ["03.04", "03.05", "03.06", "03.07", "03.08", "01.10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Use the 01.10 fixture to show wide/narrow root views with different descendant topologies, an interior root entered by selector, repeated target occurrences, shared direct edits, inline shifts, overlays, and a live model move.
  3. Instrument view invalidation, source revisions, resource counts, and commit observations.
  4. Label the producer synthetic and retain this fixture for later real-PTY replacement.

<a id="todo-03-10"></a>

- [x] **03.10 — Model the focused workspace chain and Prefix target**


<!-- task: {"requires": ["03.01", "03.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-25](doc/EPICS.md#e-25).
  2. Derive an ordered chain of workspace occurrences from each active view's recursive focus path, with at most one focused workspace at each workspace nesting level.
  3. Distinguish workspace levels from intervening sessions/windows/slots and from other clients' independent chains.
  4. Store workspace and occurrence IDs plus relevant revisions for the selected Prefix target.
  5. Prefix target selection must not change ownership, duplicate content, or create a global focus winner.

<a id="todo-03-11"></a>

- [x] **03.11 — Specify both required Prefix strategies**


<!-- task: {"requires": ["03.10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-25](doc/EPICS.md#e-25); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Define configurable level-specific prefixes that target the focused workspace at their assigned level, and a single-prefix mode with explicit up/down traversal through the focused workspace chain.
  3. Implement D-18 defaults: single-prefix starts at the deepest focused workspace, traversal changes command scope only, and targeting resets after command/cancel. Levels are relative to the entered root; ordinary traversal stops there. Resolve remaining Q-16 bindings, numeric labels, missing-level, timeout/repeat/mode and revision details.
  4. Provide an explicit ancestor-entry operation above the current root; distinguish changing the entered root from ordinary Prefix traversal and validate actual ancestry for interior/reference views.
  5. Both strategies are required; neither can be omitted as redundant.

<a id="todo-03-12"></a>

- [x] **03.12 — Implement view-local target selection and dispatch state**


<!-- task: {"requires": ["03.11", "03.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-25](doc/EPICS.md#e-25).
  2. Register ordinary services to inspect the chain/target, select a level, step up/down, cancel, and dispatch a command to a stable workspace/occurrence identity.
  3. Define coherent behavior when focus, membership, move/deletion, or view root changes while a prefix is pending; validate revisions or cancel rather than reusing a stale numeric index.
  4. Expose actual borrowed state to native plugins and a meaningful view-local target indicator.

<a id="todo-03-13"></a>

- [x] **03.13 — Implement workspace, session, window, and content creation commands**


<!-- task: {"requires": ["03.04", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#commands); [E-02](doc/EPICS.md#e-02); [E-11](doc/EPICS.md#e-11).
  2. Implement registered commands to create each supported owned kind with explicit destination ID, name/metadata, insertion intent, and content/provider specification. Support a workspace in an owning slot, a directly embedded session, a window in a session, and terminal/native content in a window slot.
  3. Validate parent/child compatibility, occupied destinations, missing providers, duplicate request IDs, and naming/index policy before publishing structural effects. Return the actual object/resource IDs and structured per-operation results.
  4. Connect creation to the registered provider/launch request interface, exercising immediate and pending results with the synthetic provider now. Integrate real terminal launch/lifecycle in G05/G06. Separate empty owned structure, process-launch intent, and a view of existing content.
  5. Publish resulting membership, lookup, default-layout, and relevant view changes together; optional opening/focus intent identifies the affected view explicitly.
     - **Done when:** an ordinary native command consumer creates every supported kind from an empty model, including a directly embedded session, with correct homes and exact provider-creation requests; real launch counts and both wire clients rerun at G05/G06.
     - **Integration ownership:** G03.5 verifies these production handlers through native callers and registered providers; 05.16 adds real process lifecycle, and G06.5/G06.6 verify the same handlers through CLI, terminal, and non-TUI clients.

<a id="todo-03-14"></a>

- [x] **03.14 — Implement names, membership changes, and live subtree moves**


<!-- task: {"requires": ["03.04", "03.05", "03.06", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Named entry](doc/WORKSPACE-ENTRY.md); [S-04](doc/SCENARIOS.md#s-04); [E-11](doc/EPICS.md#e-11).
  2. Provide concrete rename and supported membership/move commands for workspace/session/window/pane kinds, with explicit source identity, destination, placement, and expected graph revision. Distinguish shared membership ordering from a local layout's placement.
  3. Implement validation for self/descendant moves, invalid destination kinds, occupied slots, missing targets, and concurrent deletion or renaming. Return explicit conflicts rather than silently selecting another object.
  4. Update actual home edges, child indexes, derived names/paths, inherited-policy dependencies, profile/reference bindings, and affected view reconciliation in one publication scope.
  5. Preserve process/resource identities, retained source anchors, and directly targeted views; apply the chosen transfer policy only to the initiating occurrence's state.
     - **Done when:** native public commands move every supported subtree kind while the synthetic provider updates multiple views; resource IDs/references stay stable and old-parent/new-parent/direct views reconcile. Real output/PID and wire-client evidence follows at G05/G06.
     - **Integration ownership:** G03.5 verifies these production handlers through native callers and registered providers; 05.16 adds real process lifecycle, and G06.5/G06.6 verify the same handlers through CLI, terminal, and non-TUI clients.

<a id="todo-03-15"></a>

- [x] **03.15 — Implement close-view and remove-content lifecycle commands**


<!-- task: {"requires": ["03.04", "03.05", "03.12", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [E-11](doc/EPICS.md#e-11); [S-01](doc/SCENARIOS.md#s-01).
  2. Implement separate public actions for closing a presentation, detaching a connection/view, removing owned content, and removing a nonempty subtree under the chosen explicit policy. Closing the last view must not terminate its resources.
  3. Connect explicit content removal to the registered provider teardown contract, release owned membership/assets appropriately, and reconcile all referencing occurrences/profiles. Verify provider cleanup callbacks now; real process teardown integration follows in G05/G06.
  4. Handle the last pane/window/session, empty containers, already-removed IDs, pending commands, and retained immutable readers without accidental root promotion, hidden ownership transfer, or invalid references.
  5. Rebuild a valid remaining focus chain and report the removed/unresolved target to affected clients. Do not silently restart a process or create replacement content to fill an empty scene.
     - **Done when:** native command results distinguish view close from deletion, hidden owned content survives, registered provider cleanup completes, and repeated requests cannot remove an unrelated replacement. Physical detach/CLI/terminal evidence follows at G06.
     - **Integration ownership:** G03.5 verifies these production handlers through native callers and registered providers; 05.16 adds real process lifecycle, and G06.5/G06.6 verify the same handlers through CLI, terminal, and non-TUI clients.

<a id="todo-03-16"></a>

- [x] **03.16 — Implement the public layout editing command family**


<!-- task: {"requires": ["03.02", "03.03", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-07](doc/EPICS.md#e-07); [Q-03](doc/OPEN-QUESTIONS.md#q-03); [S-02](doc/SCENARIOS.md#s-02).
  2. Implement operations to split a presentation horizontally/vertically, adjust split ratios or sizes, rearrange occurrences, collapse/reveal children, and zoom/unzoom an occurrence. Repeated views and new owned content are separate command intents.
  3. Support applying/resetting a shared default blueprint to an identified view, retaining local overrides according to Q-03, and explicitly applying a chosen layout to multiple views only when requested.
  4. Validate tiny/zero geometry, minimum-size conflicts, missing occurrences, and stale layout revisions. Reconcile changed membership without destroying unrelated local topology or dropping hidden owned children.
  5. Expose actual layout inputs and resolved topology through public registered commands so keybindings/clients can consume them in Group 06; exercise handlers through native invocation rather than test-only field assignments.
     - **Done when:** an ordinary native command caller constructs different nested topologies over one hierarchy and resizes/zooms one view without changing another's geometry or provider count; G06 reruns the same handlers through shipped controls.
     - **Integration ownership:** G03.5 verifies these production handlers through native callers and registered providers; 05.16 adds real process lifecycle, and G06.5/G06.6 verify the same handlers through CLI, terminal, and non-TUI clients.

<a id="todo-03-17"></a>

- [x] **03.17 — Implement ordinary selection and focus navigation through containers**


<!-- task: {"requires": ["03.03", "03.12", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Prefix routing](doc/PREFIX-ROUTING.md); [E-07](doc/EPICS.md#e-07); [E-25](doc/EPICS.md#e-25).
  2. Implement selecting a workspace/session/window/content occurrence by explicit identity and navigating the supported sibling/parent/child/directional relationships within an addressed view. Actual current selections remain per occurrence.
  3. Update the focused descendant path and derive one focused workspace per populated workspace nesting level. Remembering focus in an inactive branch must not add a second active Prefix target.
  4. Define and implement focus behavior for collapsed/deleted children, empty containers, repeated references, and unavailable application views. Separate selecting a workspace Prefix target from transferring application input focus.
  5. Publish selection/focus changes and invoke provider focus events exactly once where the provider contract requires them; another root view must retain its independent selected descendants.
     - **Done when:** native commands navigate two independently addressed view contexts through a three-level hierarchy, with coherent focus/Prefix chains and exact provider focus events; physical/client routing reruns at G06.
     - **Integration ownership:** G03.5 verifies these production handlers through native callers and registered providers; 05.16 adds real process lifecycle, and G06.5/G06.6 verify the same handlers through CLI, terminal, and non-TUI clients.

<a id="todo-03-18"></a>

- [x] **03.18 — Implement reference-view creation and explicit view retargeting**


<!-- task: {"requires": ["03.05", "03.06", "03.12", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [Q-04](doc/OPEN-QUESTIONS.md#q-04); [E-11](doc/EPICS.md#e-11).
  2. Provide public commands to open another root view at an existing interior target, create a reference-view binding in a slot, split another occurrence of existing content, and explicitly switch an identified view's target.
  3. Preserve the referenced object's actual home and distinguish binding ownership from content ownership in both returned semantic state and the terminal presentation.
  4. Implement missing-target/tombstone display, bounded/rejected reference cycles, and explicit binding replacement or rebinding. Rebinding must not copy/launch content or silently adopt a same-named replacement.
  5. Reconcile view-local profile/focus/Prefix eligibility through the chosen target-change policy without overwriting independent occurrences.
     - **Done when:** native command callers create repeated appearances, inspect distinct occurrence IDs and one home, and recover explicitly from missing references without duplicate providers; shipped client actions rerun at G06.
     - **Integration ownership:** G03.5 verifies these production handlers through native callers and registered providers; 05.16 adds real process lifecycle, and G06.5/G06.6 verify the same handlers through CLI, terminal, and non-TUI clients.

<a id="todo-03-19"></a>

- [x] **03.19 — Implement the saved-view-profile command lifecycle**


<!-- task: {"requires": ["03.05", "03.06", "03.07", "03.12", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [Q-04](doc/OPEN-QUESTIONS.md#q-04); [Q-15](doc/OPEN-QUESTIONS.md#q-15); [E-11](doc/EPICS.md#e-11).
  2. Implement create/capture, list/inspect, rename/update, remove, and resume/apply operations for named view profiles using real profile and target identities. State which preferences each operation copies or references.
  3. Capture supported layout overrides, selected descendants, wrapping/review anchors, annotation visibility, and meaningful Prefix/focus preferences; exclude physical-client dimensions and unfinished input sequences from global authority.
  4. Implement incompatible-target, deleted-target, duplicate-name, and simultaneous-resume results. A resumed occurrence has independent transient focus/layout state unless an explicitly supported relationship says otherwise.
  5. Expose profile records and mutation events through ordinary native services, with explicit identity/reference fields for later persistence/clone/reconnect integration. G06/G09/G10 add those consumers; disk serialization is not a G03 prerequisite.
     - **Done when:** native commands capture two profiles over one interior workspace, close/resume view instances at new widths, and preserve bound targets/independent preferences through rename/move/name reuse; real reconnect and durability rerun later.
     - **Integration ownership:** G03.5 verifies these production handlers through native callers and registered providers; 05.16 adds real process lifecycle, and G06.5/G06.6 verify the same handlers through CLI, terminal, and non-TUI clients.

<a id="todo-03-20"></a>

- [x] **03.20 — Implement provider, service, and command registries as usable SDK facilities**


<!-- task: {"requires": ["G02", "03.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#commands); [E-03](doc/EPICS.md#e-03); [E-19](doc/EPICS.md#e-19).
  2. Implement registration records for provider/service/command identity, owner module, native dependencies, supported scopes/capabilities, typed arguments/results, and separately versioned public schemas. Resolve collisions and unavailable dependencies explicitly.
  3. Implement command argument validation and target-context acquisition for shared objects versus view occurrences; dispatch useful handlers with actual scoped state, structured success/error/async-job results, and ordinary publication.
  4. Provide command discovery/help metadata and native introspection for the later CLI, terminal command UI, configuration/keybinding loader, and non-TUI services. Native callers retain direct access without mandatory wire encoding or per-field reflection.
  5. Implement unregister/disable/failure cleanup for callbacks, pending operations, command/provider availability, and unresolved data under module lifetime rules. Resident code need not be unloaded; typed data/callback destructors must retain valid owners.
     - **Done when:** an independently built module registers a provider/typed command, a native consumer discovers/invokes it, malformed/scoped calls fail, and owner revocation/failure leaves no dangling registration. Both clients/configuration consume this same registry in Group 06.
     - **Integration ownership:** G03.5 verifies these production handlers through native callers and registered providers; 05.16 adds real process lifecycle, and G06.5/G06.6 verify the same handlers through CLI, terminal, and non-TUI clients.

<a id="todo-03-21"></a>

- [x] **03.21 — Model client surfaces, stream identities, and buffer ownership**


<!-- task: {"requires": ["03.05", "03.12", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Containment](doc/CONTAINMENT-AND-VIEWS.md); [D-17](doc/DECISIONS.md#d-17); [Q-18](doc/OPEN-QUESTIONS.md#q-18); [E-02](doc/EPICS.md#e-02); [E-28](doc/EPICS.md#e-28); [E-29](doc/EPICS.md#e-29); [E-30](doc/EPICS.md#e-30); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Implement distinct connection/logical-client, subscription, view, auxiliary-surface/invocation, origin/return-target, and buffer-owner/scope identities in actual server-managed native state. “Client-owned” means per-client state held by the server and its ordinary plugins; the client requests changes and controls presentation. Shared content/model IDs do not own private query, highlight, focus, geometry, or buffer visibility.
  3. Expose native registration and borrowed state for surface models/actions and per-subscription publication; distinguish common buffers, owner-private real buffers, and ephemeral picker state. Common creation uses server-wide scope by default. Model resumable logical-client identities distinct from wire connections/profiles, fresh independent attachments, and explicit resume of retained preferences/private buffers.
  4. Model one connection with multiple sessions, two views of one session selecting different windows, and two occurrences of one window using different zoom/layout/text flows. Keep one canonical resource/ingestion authority and independent focus chains.
  5. Exercise actual native handlers with registered model providers, identity/conflict/lifetime cases, and a simulated private-to-common visibility change; reserve wire and real picker implementations for Group 06.
  6. **Done when:** G03 native fixtures and SDK contracts can express every required ownership/presentation distinction without shared current-window/zoom or pane-mode fields. 06.34–06.40 deliver the ordinary client path and G06.7/G06.8 its full gate.

### G03 — Recursive model and layout integration gate

<a id="todo-g03-1"></a>

- [x] **G03.1 — Assert independent realization**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Execute synthetic portions of S-01 through S-04, S-16, S-20, and S-22.
  3. Compare topology, focus, wrap mapping, source IDs, and home edges before/after changes in either view.
  4. Verify direct interior entry preserves actual ancestor relationships and no view operation creates a producer.
<a id="todo-g03-2"></a>

- [x] **G03.2 — Verify layout and structure interactions**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Run a short, reproducible integration workload covering seeded combinations of deep nesting, repeated references, tiny dimensions, hide/show, local overrides, moves, delete/tombstone, and name/profile operations.
  3. Assert bounded recursion, coherent publication, valid hit mapping, and no cross-view geometry changes.
  4. Record worst observed fan-out and cache growth.
<a id="todo-g03-3"></a>

- [x] **G03.3 — Freeze usable contracts, not speculative details**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Architecture](doc/ARCHITECTURE.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Record Q-03/Q-04 live decisions, selector binding rules, annotation/source identity, and callback contracts.
  3. List remaining durability and terminal-specific obligations.

<a id="todo-g03-4"></a>

- [x] **G03.4 — Prove Prefix target scope in the model**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-25](doc/EPICS.md#e-25).
  2. Exercise S-24/S-25 model portions on three nested workspace levels, intervening non-workspace containers, two independent root views, and repeated occurrences.
  3. Select each level by its distinct prefix and traverse up/down using the single-prefix mode.
  4. Assert one selected workspace per level on each chain, no cross-view focus/geometry changes, and explicit boundary/stale-target outcomes after moves or root changes.
     - **Exit:** the synthetic M-1 proof, including both Prefix target strategies, works through ordinary native services; real terminal compatibility and persistent profiles remain open.

<a id="todo-g03-5"></a>

- [x] **G03.5 — Exercise every workspace and view operation through public commands**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#commands); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. Enumerate each shipped structural, layout, focus, reference, and profile command with valid/invalid target kinds and supported argument variants; ensure every family has an actual handler and a result assertion.
  3. Build the nested/repeated-view fixture by those commands rather than private test field injection, then rename/move/remove content and capture/resume profiles through the same interfaces.
  4. Verify one home, stable identities, exact launch/teardown counts, independent topology/focus, missing-reference outcomes, and valid empty-container behavior. Rerun with real processes and both clients at G06/G12 once their services exist.
     - **Exit:** the workspace/view model is an operable public service, not only synthetic structs and invariant tests.

<a id="todo-g03-6"></a>

- [x] **G03.6 — Delivery completion: operable recursive workspace and view services**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [Prefix routing](doc/PREFIX-ROUTING.md); [Client surfaces](doc/CLIENT-SURFACES.md); [Command inventory](doc/RUNTIME-AND-COMMANDS.md#commands); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11).
  2. **Delivered result:** ordinary native callers can create and operate a recursive workspace hierarchy through registered production services, with independently realized views, named entry, references, saved profiles, and both workspace Prefix target strategies.
  3. Build the nested/repeated-view example through those commands, then move content, customize layouts, resize one occurrence, select different windows, close/reopen views, and resume profiles. Shared identities and real parentage remain stable while each occurrence keeps its own navigation and geometry.
  4. Provider/command registration and server-managed client/subscription/surface/buffer identities support the later client protocol without introducing shared picker, current-window, or zoom authority. Annotation/source mappings and structural publication work through the same native facilities.
  5. **Close when:** 03.01–03.21 and G03.1–G03.5 evidence the complete native service path, including invalid targets, deletion, and empty-container outcomes. Registered synthetic providers are valid here; real process resources arrive in Group 05, CLI/terminal/protocol consumers in Group 06, and durable profiles in Groups 09/10.

## 04 — Extract and preserve tmux mechanisms

**Scope:** E-05; prepare E-10/E-22. Terminal extraction can run beside 02/03 after the completed Group 01 implementation. Use pinned-source findings, [U-01 through U-18](doc/UPSTREAM-RETENTION.md), and [reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md). The required E-03/E-04/E-19 [native event extension](doc/NATIVE-EVENTS.md) follows the completed native interfaces in 04.15–04.17, before Group 05 annotation consumers. Required [static/dynamic plugin support](doc/NATIVE-PLUGINS.md#static-and-dynamic) in 04.18 supplies the common catalog and optimized dispatch/build choices; complete its catalog/current dispatch/build paths before 04.15–04.17 add the new event families. These add new implementation to the still-open group; earlier Group 02/03 evidence retains its original scope and does not certify D-22/D-23/D-24.

[04.19](#todo-04-19) adds scoped navigation/publication locality under [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries). It retires the current global metadata staging and reconciliation costs for affected-scope operations while preserving atomic failure and conservative validation for arbitrary full-world or structural writes. Completed Group 03 evidence retains its historical scope; all Group 04 implementation, including 04.19, precedes G04.

<a id="todo-04-01"></a>

- [x] **04.01 — Draw narrow producer and client boundaries**


<!-- task: {"requires": ["01.01", "01.02", "01.03", "01.04", "01.05", "01.06", "01.07", "01.08", "01.09", "01.10", "01.11", "01.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Audit parser, screen actions, writes, PTY/process handling, terminal capabilities, input decoder, and physical TTY rendering dependencies.
  3. Separate the server terminal-provider responsibility from the ordinary client's physical-terminal responsibility.
  4. Define explicit contexts instead of hidden discovery of tmux sessions, panes, clients, options, or command queues.
  5. Avoid choosing whole files for permanent retention just because they compile.

<a id="todo-04-02"></a>

- [x] **04.02 — Extract incremental parser recognition and semantic actions**


<!-- task: {"requires": ["04.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Preserve applicable control/escape parsing behavior across arbitrary byte chunking, malformed/truncated sequences, and UTF-8 boundaries.
  3. Route parsed actions through an explicit producer context; split recognition from old storage handlers where needed.
  4. Keep useful C and its fixtures.
  5. Add differential state/effect traces against the pinned baseline for preserved behavior before adapting representation.

<a id="todo-04-03"></a>

- [x] **04.03 — Separate history, display damage, and terminal effects**


<!-- task: {"requires": ["04.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Define three ordered outputs: loss-aware canonical content/history changes, coalescible presentation invalidation, and producer side effects/replies.
  3. Capture observations before scroll/overwrite/eviction rather than reconstructing them from final dirty rectangles.
  4. Preserve action and reply ordering across batches.
  5. Explicitly assign query, clipboard, notification, and other applicable effects to their supported policy/owner.

<a id="todo-04-04"></a>

- [x] **04.04 — Isolate producer compatibility state**


<!-- task: {"requires": ["04.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Inventory modes, cursor/margins, alternate screens, wrap state, saved state, attributes/resources, and history dependencies needed for exact terminal behavior.
  3. Wrap the working state without making its grid the new universal content/view object.
  4. Document authority and temporary sidecar overlap now; the final canonical/producer split is chosen in 05.01, with a concrete retirement consumer list.

<a id="todo-04-05"></a>

- [x] **04.05 — Implement owned PTY/process lifecycle and I/O**


<!-- task: {"requires": ["04.01", "02.11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Assign descriptor/process allocation, environment application, controlling-terminal setup, job control, process-group signals, reads/writes, resize, child exit, EOF, errors, timers, and shutdown to the shared runtime process/PTY facility under [D-21](doc/DECISIONS.md#d-21). Providers supply launch/environment policy through the same public facility; native plugin ownership does not create a second process or scheduling authority.
  3. Preserve applicable upstream behavior while replacing old pane/job/global scheduler ownership.
  4. Make hidden/no-client resources continue ingestion.
  5. Test launch-failure cleanup, partial I/O, and cancellation without duplicate close, leaked children, or a second scheduling authority.

<a id="todo-04-06"></a>

- [x] **04.06 — Extract physical-terminal capability and output mechanisms**


<!-- task: {"requires": ["04.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Preserve suitable terminfo/capability handling, physical-terminal startup/restoration and output-state resets, encoding, diff/scroll optimizations, and buffering behind an explicit client backend interface.
  3. Accept composed surfaces rather than reconstructed old pane objects.
  4. Separate old scene selection, status/border/layout policy, and server-owned client TTY assumptions from reusable encoding.
  5. Keep the last-output grid a disposable client cache.

<a id="todo-04-07"></a>

- [x] **04.07 — Extract input decoding and explicit deadlines**


<!-- task: {"requires": ["04.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Preserve applicable key, UTF-8, mouse, focus, paste, and extended-input decoding behavior.
  3. Replace implicit global timers/options with explicit clocks, deadlines, configuration, and semantic event outputs.
  4. Test fragmented/ambiguous escape sequences and timeout boundaries deterministically.
  5. Separate physical-terminal decoding from provider input routing and from Vim interaction policy.

<a id="todo-04-08"></a>

- [x] **04.08 — Adapt Unicode, style, and resource ownership**


<!-- task: {"requires": ["04.03", "04.04", "04.06"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Audit U-10 through U-13 for width rules, cells/attributes, colors, hyperlink/image or other supported resource identities and lifetime.
  3. Decide which algorithms remain C and which representations must change for immutable content and independent views.
  4. Preserve declared compatibility behavior and cleanup across history retention, view caches, and producer reset; do not keep unsafe borrowed C pointers as durable identities.

<a id="todo-04-09"></a>

- [x] **04.09 — Implement and audit the Rust/C resource seam**


<!-- task: {"requires": ["04.02", "04.03", "04.04", "04.05", "04.06", "04.07", "04.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Specify each allocation/free pair, buffer validity interval, callback context, reentrancy restriction, error return, panic boundary, and code lifetime.
  3. Distinguish process-terminating C fatal/allocation helpers from recoverable errors; wrapping does not make them recoverable.
  4. Build resource-owning Rust wrappers with narrow raw bindings.
  5. Exercise empty/large buffers, callback errors, failed startup, retained results, and destruction ordering.
     - A successful parse alone does not close this task.

<a id="todo-04-10"></a>

- [x] **04.10 — Port applicable regression/fuzz drivers with provenance**


<!-- task: {"requires": ["01.03", "04.09", "04.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Adapt upstream behavioral tests to the extracted contexts while retaining originals and recording changes to their driver assumptions.
  3. Add terminal action/state/effect oracles and headless lifecycle tests.
  4. Make producer and physical-client extraction build/run without old sessions, pane layout, client registries, or command queues; use dependency/link inspection to catch hidden fallback dependencies.

<a id="todo-04-11"></a>

- [x] **04.11 — Update measured retention outcomes and bridge exits**


<!-- task: {"requires": ["01.05", "04.10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Revisit every U-record affected by extraction with actual source subsets, remaining coupling, performance/copy costs, owner, and a retained/split/replaced/temporary hypothesis.
  3. Tie history readers to 05, client adapters to 06, persistence formats to 09/10, and final removal to 12.
  4. Keep justified C as a valid target outcome and explain any selective replacement by architecture, soundness, measurements, or maintenance evidence.

<a id="todo-04-12"></a>

- [x] **04.12 — Extract application-facing input encoding**


<!-- task: {"requires": ["04.01", "04.04"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Preserve U-09's mode-sensitive key, mouse, paste, and focus encoding with explicit producer modes/profile, already-resolved coordinates, and a byte sink.
  3. Remove old pane visibility, global options, and buffer/routing assumptions.
  4. Keep this boundary distinct from physical-terminal input decoding.
  5. Compare encoded actions and resulting application behavior with pinned fixtures; input from multiple views must not duplicate a logical action.

<a id="todo-04-13"></a>

- [x] **04.13 — Complete the supported terminal action and continuation matrix**


<!-- task: {"requires": ["01.03", "01.05", "04.02", "04.03", "04.04"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal product contract](doc/RUNTIME-AND-COMMANDS.md#terminal); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention](doc/UPSTREAM-RETENTION.md#u-01); [E-05](doc/EPICS.md#e-05); [E-08](doc/EPICS.md#e-08).
  2. Turn the pinned parser/state inventory into a closed matrix of supported control sequences, action handlers, state transitions, external effects, and preserved or intentionally changed behavior. Include code not exercised by the available upstream tests.
  3. Implement missing or storage-incompatible handlers for cursor/save/restore, margins/origin, insert/wrap modes, erase/edit/scroll, tab stops, primary/alternate screens, reset, attributes, and supported device/status queries.
  4. Preserve incremental parser continuation and geometry-dependent state across fragmented input, resize, reset, overwrite, screen changes, and supported producer-state restoration; one producer interpretation remains authoritative.
  5. Attach state/effect oracles and real PTY cases to each supported family, including malformed/truncated sequences and transitions spanning output batches; fix behavior lost during extraction or canonical-storage adaptation.
  6. **Done when:** every promised terminal behavior has a working production handler and verified continuation/effect path in the extracted component. Depends on 01.03/01.05 and 04.02–04.04; 05.14 integrates the canonical provider, and G12 repeats every supported row after final cutover. An inventory, wrapper, or recognized token without its action cannot close the task.

<a id="todo-04-14"></a>

- [x] **04.14 — Implement the production launch specification and producer terminal profile**


<!-- task: {"requires": ["04.05", "04.12", "02.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime/terminal contract](doc/RUNTIME-AND-COMMANDS.md#terminal); [Terminal geometry](doc/TERMINAL-AND-REFLOW.md); [Retention](doc/UPSTREAM-RETENTION.md#u-13); [E-05](doc/EPICS.md#e-05); [E-08](doc/EPICS.md#e-08); [E-18](doc/EPICS.md#e-18).
  2. Implement launch specifications consumed by ordinary pane commands, templates, and restore: executable/argv, explicit shell recipes, working directory, environment policy, initial producer geometry, and terminal profile. Keep arguments distinct from shell evaluation. Terminal/application providers own recipe, default-shell, environment and profile policy; submit the resolved specification to 04.05's shared runtime process facility.
  3. Apply the provider-selected locale/encoding, default shell and child environment through the runtime facility that sets up the controlling terminal, process/session groups, descriptors and signal state on each supported platform; report setup/exec failures to the owning slot.
  4. Choose and ship the application-facing terminal identity/capability/terminfo contract. Make advertised modes, queries, colors, keyboard/mouse/paste encoding, and actual handlers agree independently of physical-client capabilities.
  5. Make launch metadata and process identity available to shell metadata, persistence, and application participants through ordinary services; opening another view or moving a live subtree never reruns the launch.
  6. **Done when:** the extracted launch service starts its default shell and declared real applications using the staged profile/assets from 02.12, with correct child setup and explicit setup/exec failure outcomes. Depends on 04.05/04.12 and usable 02.12 packaging; Group 04 may start in parallel with 02 but completes this integration after those assets exist. 05.07/05.16 and 06.23 integrate sizing/content/bootstrap, and G06.5/G12.5 repeat the cases through installed ordinary commands.

<a id="todo-04-15"></a>

- [x] **04.15 — Register typed native events and scoped subscriptions**


<!-- task: {"requires": ["04.18", "G02", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native events](doc/NATIVE-EVENTS.md#registration); [Per-kind ordering](doc/NATIVE-EVENTS.md#ordering); [Query/event state shapes](doc/NATIVE-EVENTS.md#state-contracts); [Native plugins](doc/NATIVE-PLUGINS.md); [D-22](doc/DECISIONS.md#d-22); [E-03](doc/EPICS.md#e-03); [E-19](doc/EPICS.md#e-19).
  2. Implement distinct event-kind, occurrence and subscription identities. Register built-in kinds for actual model/runtime consumers and let ordinary plugins register their own typed kinds and subscribe to each other's through the same facilities. Declare payload/context/result types, phase and delivery semantics; incompatible native build/type contracts cannot dispatch. The defining module owns each context shape: immutable application references for queries, declared scoped mutable references plus shared inputs for events. Host and plugin callers use that same contract; subscribers cannot request additional state. Payloads are arbitrary defining-plugin Rust types distinct from application-state contexts, delivered natively without mandatory encoding/copying; returned/cross-turn payloads must own or explicitly retain their data and keep destructor code valid.
  3. Select subscriptions by kind and relevant object/resource/view/range scope through maintained indexes. Accept per-kind before/after callback-slot/plugin constraints, with explicit optional targets and deterministic unconstrained ties. Topologically order each kind separately within the static and dynamic linkage groups, with a fixed static-first then dynamic phase for every delivery. Generate known static orders at build time and freeze admitted dynamic-group orders at launch before normal activation/dispatch/readiness. Cross-group constraints agreeing with static-before-dynamic are satisfied by the fixed phase boundary; any request requiring dynamic-before-static fails validation before activation, at build time when known and otherwise at launch. Do not compute a global interleaving graph. Phase/order conflicts known from build inputs fail compilation; conflicts discovered only from admitted launch declarations exit nonzero before activation with kind/slot/request diagnostics. Do not discard edges or confuse per-kind order with module dependencies or valid nested reentry. Runtime scoped instances use frozen slot ranks and deterministic instance order; new kinds/slots/order require restart, and idle ticks do not poll plugins or recompute order.
  4. Register callback entrypoints and their state/lifetimes so 04.16 can reborrow explicitly lent state on repeated-plugin entry. Use 04.18's common static/dynamic catalog interface, retaining concrete static targets and the current static-first/dynamic-second phase rule; depend on its completed catalog/current dispatch rather than hard-coding loaded modules. Its historical evidence does not define the updated pending ordering contract. Keep callback/destructor code valid for registrations, payloads and returned values; do not acquire an overlapping mutable module instance through a registry. Export actual static constraints and concrete call targets for independent per-group planning and cross-group phase validation; dynamic declarations cannot reorder static slots or alter static tie-breaks. Keep declaration collection separate from initialization and report loader-constructor limitations honestly on fatal startup. Keep event-kind reentry declarations separate from plugin reentry declarations, with explicit active intervals; ordinary payload types do not require equality or hashing.
  5. **Done when:** static and separately built dynamic plugins register host/custom kinds and only matching subscribers run, with focused mismatch, unsubscribe, stale-identity and shutdown checks. Depends on 04.18 and 02.01–02.12/03.20's actual registration/state interfaces. Ship the extended SDK contract through 02.12's packaging path; 04.16/04.17 deliver dispatch, and G04.2/G04.3 verify their combined behavior before Group 05 consumers. Focused evidence also covers different per-kind orders within each linkage group, filtered/runtime instances, missing/optional targets, build-time static conflict rejection, launch-only conflict rejection, dynamic-group cycles, agreeing cross-group constraints and a dynamic-before-static request exiting before readiness. Dynamic declarations leave static ordering/tie-breaks unchanged. 04.16/04.17 reuse these separate plans and the fixed static-first phase boundary for queries and events without dispatch-time sorting or mixed recipient merging.
  6. Build persistent recipient membership/order plans at admitted launch or supported configuration/topology changes, with atomic publication between callbacks/dispatch epochs. Static ordinary plugins retain a concrete heterogeneous type collection and compiler-visible dispatch; do not erase static recipients into a common Vec. Dynamic plugin tables/plans are persistent, not freshly gathered per callback; their entire storage/dispatch phase is compiled out of static-only builds. Preserve the restart requirement for catalog/kind/order changes; supported scoped membership changes publish a new validated generation without changing frozen order constraints.
  7. Freeze recipient membership for each outer synchronous dispatch and its nested calls. Attachments requested during that scope become eligible only after it ends; cancellation may suppress a callback that has not started. Retain stable target identities/storage until active traversal ends, without copying recipient lists. Define focused subscribe-then-nested-publish and cancel-before-entry cases under [D-28](doc/DECISIONS.md#d-28); deferred delivery still validates its declared generation and phase at resumption.

<a id="todo-04-16"></a>

- [x] **04.16 — Deliver projected synchronous events and typed queries**


<!-- task: {"requires": ["04.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Projected native events and queries](doc/NATIVE-EVENTS.md#synchronous); [Native plugins](doc/NATIVE-PLUGINS.md); [D-22](doc/DECISIONS.md#d-22); [E-03](doc/EPICS.md#e-03); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. Let publishers explicitly project the state lent to their handler into an event's borrowed bundle. Host-dispatched subscribers receive sequential shorter reborrows of that actual state, with equal or narrower mutable scope permitted. Express lifetimes and access modes through sound Rust types; no ambient world lookup, shared-to-mutable upgrade or escaping callback borrow. Each event's module defines the mutable context shape; it may include shared inputs. Query definitions instead expose only shared application-state references, including plugin-owned feature records, to both host and plugin callers.
  3. Support legitimate equal/narrower-scope A → B → A, including state needed by the callback implementation. Use reentrant entrypoints or explicitly lent local components; preserve the legacy mutable-instance exclusion where a second borrow would alias. Registry bookkeeping cannot itself block sound nesting or require overlapping mutable borrows. Evaluate event-kind and plugin active-entry policies independently while enforcing actual borrow validity; do not mistake a completed host-drained handling for an active call. Payload-sensitive opt-in checks, if selected for a kind, must define their scope/meaning and cannot serve as a generic termination detector.
  4. Provide an inline typed query callable from the plugin's own algorithm: invoke all eligible subscribers in 04.15's frozen per-kind order with the defining module's immutable query context and return a cheap ordered collection of their T values, without serialization, mandatory cloning or per-result boxing. The caller chooses empty/default, merge and override policy. Preserve result/code lifetimes; report subscriber errors separately and distinguish a complete collection from actual inline-stack/resource-limit, cancellation or fatal-failure partial results without replaying earlier effects. Query contexts expose no hidden immediate/deferred mutation capability. Return proposed changes for the caller to apply after shared borrows end; static/dynamic queries cannot override this typing rule.
  5. Distinguish synchronous intermediate-state events from immutable committed change records. Nested events share an open publication scope; errors/panics retain explicit partial outcomes and already-performed effects. Finish the legacy read-only committed-feed phase before mutable reaction events acquire fresh state in a new scope, retaining cause-record identity, separately current state revision and the causal root/accounting. Reaction edits produce a subsequent publication and cannot rewrite the original committed record. Use the causal/budget interface completed by 04.17. Sequential and nested event callbacks stack edits on the same live state in one tick; later subscribers, nested queries and resumed publishers see preceding writes, and the open outer scope can publish their combined result. A reaction after a closed publication may still run in that tick; do not introduce per-plugin copies, commits or implicit next-tick deferral.
  6. **Done when:** focused static/dynamic/mixed plugin cases exercise valid A → B → A and resumed outer access, all/zero/multiple query results and caller overrides, partial failures and nested publication; compile-time cases reject widening, escaped borrows and overlapping callback-local mutable state, query application writes and hidden mutating services. Verify immutable query contexts from host/plugin callers and later application of returned proposals, plus fresh post-commit reaction publication. Depends on 04.15; 04.17 completes deferred/causal integration before G04.2/G04.3. Source/annotation policy consumes this in 05.11 and input/interaction in 06.33; installed external-plugin parity remains G11.3. Include a same-tick A-edit/B-event-edit/C-nested-edit trace with a query reading accumulated state, visible changes on A resume and one coalesced outer publication.
  7. Replace the current InstanceRef/ModuleCalls per-callback and reborrow collect adapters across existing delegated lifecycle/service/command/provider/content/focus/observer/worker call families as well as the new events/queries. Plugins receive a scoped host event/query/service gateway, not collections of references to peer plugin instances. The host routes through the concrete static collection or persistent dynamic plan and creates a short-lived scoped reference only to the actual target. No per-callback recipient-gathering Vec or rebuilt peer list is permitted in either static or dynamic dispatch; typed query result values remain a distinct required collection.
  8. Verify this migration with focused nested/static/dynamic/mixed dispatch and allocation/instrumentation cases covering both initial calls and shorter reborrows. Inspect optimized static targets and persistent dynamic plan reuse; preserve once-only order, sound target-state borrowing and atomic topology-generation transitions between callbacks/epochs. These pending extensions retire the current adapter without altering completed 04.18's historical body or evidence scope.
  9. For each event/query delivery, traverse the concrete heterogeneous static type list first, then the persistent dynamic-plugin Vec; dynamic handlers cannot interleave with static recipients within that delivery. Each group follows its own frozen topological order. Cross-group static-before-dynamic constraints are satisfied by the phase boundary; requests requiring dynamic-before-static fail validation before activation, at compile time when known and otherwise at launch. There is no mixed-group merge plan. Feature-gate the entire dynamic storage/loading/iteration phase out of static-only builds; source-available ordinary plugins may be recompiled into the static catalog. Do not introduce an all-peer borrowed vector, a static enum vector or a common erased recipient vector. Query result values remain distinct from recipient storage. Verify both-group order, agreeing/rejected cross-group constraints, nested gateway deliveries with their own phase order, and absence of dynamic storage/loading in static-only builds.
  10. Keep build-known static event/query kinds, handlers, projected contexts and the host gateway concrete through nested dispatch so unused handling paths can optimize away and used static calls can inline where beneficial. A typed tuple followed by boxed callbacks or an object-safe gateway on every static call recreates the barrier and does not satisfy this contract; runtime wire/command lookup remains valid at its actual dynamic boundary. Demonstrate elimination of build-known empty handlers/unused paths without dropping required observable accounting, and absence of dynamic-feature machinery in static-only builds. Use a focused optimized comparison against an equivalent direct-function sequence with the same behavior, validation/publication and accounting, inspecting remaining dispatch/allocation costs. This is a pay-for-used-behavior requirement, not a demand to force every function inline or build a new benchmark framework.
  11. Reuse resolved owner identities and immutable command/provider metadata across dispatches, updating them with the admitted registry generation. Retire the deep RegisteredOperation clone and linear module-owner search in Host::command_inner, and the owner String clone/linear search repeated for each Host::realize leaf. Keep runtime command selection, schema validation, target lifetime checks and owned results at their real boundaries; this does not forbid allocations needed for payload/result ownership. Coordinate with [04.19](#todo-04-19)'s scoped publication work and the [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries).
  12. Use reentrant function entrypoints with immutable handler configuration and explicitly lent mutable application/local state as the default new callback shape. Specialize direct traversal by stable kind and concrete handler/catalog types; the generic gateway must not recursively encode its caller/projection history. Keep each typed query collection independently owned with a cheap small-result path or explicit caller-owned reusable storage; nested queries and still-live prior results cannot share destructive global scratch storage. Verify that state lent through A → B → A remains usable on return, nested results coexist, and ordinary runtime instance/filter data does not require configuration-value or causal-path specialization.

<a id="todo-04-17"></a>

- [x] **04.17 — Deliver deferred event batches and bounded causal dispatch**


<!-- task: {"requires": ["04.15", "04.16", "02.11", "02.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Deferred native events](doc/NATIVE-EVENTS.md#asynchronous); [Causal limits](doc/NATIVE-EVENTS.md#limits); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [D-22](doc/DECISIONS.md#d-22); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. Accept cheap ordered batches of owned event intents returned by a handler and explicit cross-turn publication. Declare after-handler same-turn versus next-turn phase, commit ordering and pressure/spill outcomes; no stack borrow or projector escapes and no next-turn event runs inline. Async admission does not claim subscribers already ran. Deferred recipients use 04.15's independently frozen per-kind group orders and fixed static-first/dynamic-second phases; queueing cannot interleave the groups or add/renegotiate ordering constraints.
  3. Capture permitted target identities/generations and access modes from the publishing scope; reacquire fresh validated state only within that bound. Handle deletion, stale revision, cancellation and owner teardown. Read-only observers cannot gain world mutation by scheduling; separately admitted deferred commands/effects have explicit authority and retain their causal parent. Query contexts do not expose this deferred mutation capability; callers apply their returned proposals after the shared query scope ends.
  4. Track event kind/occurrence, publisher, originating operation, parent, in-progress batch, phase, active-plugin context, nesting and cumulative causal work cheaply. Carry attribution and diagnostic accounting across returned batches, async hops, workers and resulting commands without retaining unbounded ancestry or failing on diagnostic-counter overflow. Per-turn allowances replenish for fairness; total causal work is not a rejection threshold. Repeated plugin identity is information, not a prohibition.
  5. Permit arbitrarily long finite chains of distinct host-drained handlings, including repeated A → B → A → B. Bound outstanding queue/retention and true inline stack/resource use, not total causal-chain length. Drain owned pending work iteratively and yield fairly only at completed handler/mutation boundaries with all borrows and inline subcalls finished; publish completed edits and resume remaining work in order after fresh validation, without dropped/replayed effects or claiming root completion. Use explicit cancellation and real duplicate/stale/declared-contract errors; counts and repetition do not prove nontermination. Coalesce declared invalidations while preserving distinct effects. Native code that never returns is not safely preempted by this dispatcher.
  6. **Done when:** migrate affected observer/scheduler/worker paths for static and dynamic plugins and ship the SDK with focused cases for ordered returned batches, retained inputs, scope-escalation rejection, stale targets/cancellation, and mixed sync/query/async chains, including a long finite alternating chain spanning many fair quanta with constant stack and bounded diagnostic storage, explicit cancellation/backpressure and actual invalid-delivery errors. Depends on 04.15/04.16 and 02.11/02.12. Finish all Group 04 implementation before bounded G04.2/G04.3 integration; 05.03/05.11 consume source/annotation events, 06.33 consumes interaction events, and 09.03 consumes committed changes for persistence. G04.5 reuses these results without repeating a broad campaign.
  7. Deferred, returned-batch, observer and worker continuations reuse 04.15's persistent plans and 04.16's scoped host gateway. Retain owned target IDs/plan generations and the current static/dynamic phase position across turns rather than peer references or gathered recipient vectors; validate generation/scope after a safe topology transition, preserving static-first/dynamic-second delivery and explicit cancellation/stale-target outcomes. Resumption cannot re-enter completed static recipients after starting that delivery's dynamic phase or replay completed callbacks. Fair resumption and reborrowing must not recreate the per-callback InstanceRef/ModuleCalls collect adapter.
  8. Reuse reactor registration/owner/poll buffers and update interests and lifecycle bindings when their actual state changes. Retire Host::wait/tick's repeated all-module descriptor gathering and duplicate unchanged-binding invalidation, IoRegistry::descriptors' temporary list and the extra reactor::poll descriptor rebuild where reusable storage suffices. Preserve read/write interest changes, timer deadlines, fair readiness delivery, cancellation, descriptor lifetime and the registered-child/worker wake/reap fallback; changes during a tick must become visible before affected work runs. Use the existing poll backend and explicit registration/invalidation ownership, without requiring a new OS backend or scheduler framework. Focused cases distinguish useful ready work from unchanged idle registry work, with later installed measurements in 06.49; see [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries).
  9. Drain mutable reactions to committed records iteratively only after their immutable feed finishes. Same-tick reaction chains keep distinct cause-record/current-live revisions and the causal root, and resume under ordinary fair quanta without recursive publication-finalization stack growth. Reuse 04.15's outer-dispatch membership boundary. Expose admission/reservation integration for 06.41's whole-job lifetime and 09.03's pre-mutation durable capture; ordinary queue pressure is an observable admission outcome, not an automatic replay or post-effect rollback promise.

<a id="todo-04-18"></a>

- [x] **04.18 — Support static and dynamic plugin builds and dispatch**


<!-- task: {"requires": ["G02", "03.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Static and dynamic native plugins](doc/NATIVE-PLUGINS.md#static-and-dynamic); [Native events](doc/NATIVE-EVENTS.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [D-23](doc/DECISIONS.md#d-23); [E-03](doc/EPICS.md#e-03); [E-19](doc/EPICS.md#e-19).
  2. Provide a build-selected catalog for ordinary static plugin crates and dynamic admission into the same registration/lifecycle model. External crates use the same static integration as first-party crates; keep namespaced implementation/descriptors separate from dynamic bootstrap wrappers. Retain configured activation, dependency checks, unique identities, failure cleanup and shutdown; reject duplicate/conflicting static/dynamic registrations before duplicate initialization.
  3. Support both forms at every existing host-managed plugin dispatch, including lifecycle, service/command/provider/content/focus callbacks, observers and scheduled/worker completions. Provide the common catalog/dispatch integration consumed by 04.15–04.17 for their new registered events, inline queries and deferred batches; those items own both forms as each new callback family is implemented. Visit eligible multicast recipients exactly once in common deterministic order and resolve targeted calls to their single owner. Preserve projection, sound local-state reentry, publication, cancellation, panic/error boundaries and shared causal limits across static/dynamic nesting.
  4. Keep concrete static targets visible to optimizing dispatch compilation using generics/generated direct calls or an equivalently verified path. A static factory erased into the existing Box<dyn Module> loop or opaque function-pointer table alone does not establish this result. Coordinate release visibility/inlining/LTO and mixed SDK/type/allocator ownership; preserve exact dynamic artifact admission without duplicating runtime state or incompatible Rust types. Expose declarative static callback identities/constraints to 04.15's compile-time planner and launch merger, with a build-error or forced fatal-start mechanism; do not bake incidental static tie-breaks into hybrid precedence.
  5. Deliver hybrid and static-only plugin builds. The latter compiles out plugin loading/discovery, raw loading bypasses and dynamic bootstrap/plugin-shared SDK dependencies; it need not statically link OS libraries. Report the mode and compiled/active catalog, and diagnose explicit dynamic-load requests as unsupported rather than silently ignoring required configuration. Ship matching relocatable assets/build guidance, preserving the selected first-party feature set in both modes.
  6. Use focused cases of the same ordinary implementations linked statically, loaded dynamically and mixed: activation/dependencies/conflicts, existing dispatch-family coverage, recipient order/once-only effects and returned values, sound cross-form delegation, cancellation/failure and destruction. New event/query reentry, all-subscriber typed results and deferred causal integration are verified by 04.15–04.17 after their interfaces exist; current mutable-instance exclusions remain necessary until that redesign. Inspect optimized hot calls and a short representative cost/code-size case; verify a relocated static-only installation without plugin shared files and inspect enabled code/dependencies for loader absence. No broad platform/benchmark campaign is required.
  7. **Done when:** common registration and both dispatch/build/install paths work with focused evidence. Depends on the existing 02.01–02.12/03.20 interfaces and finishes before 04.15. Its focused proof uses the existing working callback families; 04.15–04.17 then deliver both plugin forms for their new typed-event/query/deferred families before G04.2/G04.3. G04.5 reuses the combined verdict; G06 verifies real product consumers, 11.07/G11.3 verifies external authoring in both forms, and 12.09/G12.5 verifies final installed configurations.

<a id="todo-04-19"></a>

- [x] **04.19 — Make scoped navigation and publication work local**


<!-- task: {"requires": ["G03", "04.15", "04.16", "04.17"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Native events](doc/NATIVE-EVENTS.md); [E-03](doc/EPICS.md#e-03); [E-04](doc/EPICS.md#e-04); [E-07](doc/EPICS.md#e-07).
  2. Replace the ordinary focus command's repeated global metadata staging with prepared edits over the affected view/navigation/layout footprint. The current focus_commands → focus operation → layout blueprint/realization path can call lifecycle_stage three times, cloning unrelated model metadata and view layouts, then perform global geometry/reconciliation searches. Use explicit affected-state preparation, maintained local relationships and invalidation so focusing one nested occurrence does not copy every object, client, subscription or unrelated view. Preserve atomic failure, stable hidden occurrence identities, actual containment, independent geometry/navigation and producer identity; do not trade rollback guarantees for an unchecked in-place shortcut.
  3. Make precise scoped publication validate and notify the declared affected state without rewalking unchanged view layouts for navigation-only changes or rebuilding every subscription's object closure and ancestry on every batch. Retire Model::validate_published_view's Layout/Navigation shared whole-layout traversal where the scoped operation establishes narrower effects, and reuse subscription membership/ancestry with explicit structural/reference/lifetime invalidation. Update affected subscriptions through maintained relationships, including shared resources, nested views, removals and stale targets; never miss notification because a moved object's previous membership was discarded too early.
  4. Keep conservative full-world/structural validation and invalidation when arbitrary native writes, failed or uncommitted callbacks, or uncertain effects require them. Preserve Host::finish_publication's successful empty-scope fast path and explicit partial/error outcomes. Broad mutable access or an incomplete declaration cannot silently acquire the precise scoped fast path; validation still precedes successful publication and already-performed writes retain their existing failure semantics. Scoped optimization does not require hashing/cloning the whole model after each callback.
  5. **Done when:** ordinary production focus/navigation and their committed publications use the local path with focused evidence for nested/repeated/hidden views, unchanged identities, atomic failure, subscriber membership changes and conservative fallback. Vary unrelated metadata/view/subscription counts independently of the affected footprint and record work/allocation counts to expose global copying, layout validation or closure reconstruction; preserve required output/accounting. Depends on completed Group 03 model/command interfaces and the supplied 04.15/04.16 registration, gateway and publication contracts; integrate 04.17 continuations before G04. Prepare the bounded G04.2/G04.3 cases and reuse valid focused results, without arbitrary latency thresholds or a broad campaign. 06.49 owns the later installed end-to-end latency/composition measurement; 05.05/05.09/05.10/05.15 own rendering and cache production integration.
  6. Issue actual narrow navigation-field bundles to qualify for precise publication; a declared navigation touch cannot narrow an already-issued whole-view/world mutable borrow. The atomic failure obligation above applies to preparing/validating the managed focus edit before application. Once arbitrary subscriber code runs, preserve its real partial edits and the existing failure contract rather than promising rollback of that callback or external effects. Focused rejection cases distinguish pre-apply unchanged state from a later callback's explicitly partial publication. See [D-28](doc/DECISIONS.md#d-28).

### G04 — Extracted terminal regression and native-boundary gate

<a id="todo-g04-1"></a>

- [x] **G04.1 — Compare preserved behavior headlessly**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Run all applicable baseline/adapted cases, checking producer state/history/effects independently from physical output.
  3. Exercise arbitrary chunk boundaries, queries, alternate screen, Unicode, process exit, decoder deadlines, mode-sensitive application input encoding, terminal restoration, and partial writes.
  4. Explain intentional differences with evidence; do not weaken goldens to absorb unexplained regressions.
<a id="todo-g04-2"></a>

- [x] **G04.2 — Exercise failure paths under instrumentation**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Run a short, reproducible integration workload covering combined parser/input fuzz and repeated PTY/callback/startup/shutdown with supported C/Rust sanitizers or equivalent tools.
  3. Check leaks, invalid access, double destruction, reentry, and effects emitted during errors.
  4. Preserve crashers, seeds, coverage limitations, and minimized regressions.
  5. After all Group 04 implementation finishes, run the bounded [native event integration](doc/NATIVE-EVENTS.md) across static, dynamic and mixed dispatch: separately built host/custom subscriptions, sound equal/narrower A → B → A, all-subscriber inline queries, returned batches, cross-turn scope validation, failure/cancellation and long finite mixed chains, fair resumption, bounded outstanding storage and actual invalid-delivery diagnostics. Reuse valid focused lifetime/compiler evidence; missing or skipped required cases remain open. Include 04.18's configured activation, registration conflicts, dispatch-family parity and static-only loading rejection using valid focused results where applicable. Verify different valid/opposite orders within each linkage group, fixed static-first/dynamic-second delivery, immutable query typing, static/dynamic-group conflict rejection, accepted agreeing cross-group constraints and fatal dynamic-before-static rejection before activation/readiness. Check that dynamic declarations never change static tie-breaks and that static-only builds omit the entire dynamic phase; reuse valid compile checks and process-exit evidence.
  6. Integrate 04.19's local focus/navigation publication with nested callbacks and deferred continuation, checking atomic failed operations, stable hidden identities, affected subscriber fan-out and the conservative full-world/structural fallback. Reuse its focused evidence; this bounded case does not reopen completed Group 03 gates.
<a id="todo-g04-3"></a>

- [x] **G04.3 — Prove independence and compare costs**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05).
  2. Build isolated producer and physical-backend harnesses without instantiating the old engine, inspect dependencies, and rerun baseline throughput/latency/resize workloads.
  3. Record copies, callback batching, and overlap.
  4. Use representative zero/one/several-subscriber event/query cases to record allocation/copy and causal-tracking costs, matching-only dispatch and bounded queue/metadata storage. Idle ticks must not scan subscribers or regenerate annotations. Reuse valid 04.15–04.17/G04.2 results; no exhaustive benchmark campaign is implied. Inspect the static path's actual optimized call targets and measure a bounded comparable static/dynamic workload, plus relocated static-only startup and loader/code/dependency absence; record build mode and plugin catalog. Record that event/query dispatch traverses frozen orders without per-occurrence constraint resolution. Distinguish bounded pending work/diagnostics from unrestricted total finite chain length, using a short multi-quantum alternating-chain case.
  5. Reuse 04.19's scoped work/allocation evidence with unrelated metadata/views varied independently of changed state; verify that local navigation does not regain global staging, unchanged-layout validation or per-subscription closure rebuilding through native integration. Include 04.16 registry reuse and 04.17 unchanged-registration/idle reuse where their focused results remain valid. The later 06.49 measurement assesses the installed product path rather than inferring throughput from isolated dispatch or locality evidence.
     - **Exit:** preserved mechanisms are usable through explicit owners; canonical storage and ordinary-client integration still have their own gates.

<a id="todo-g04-4"></a>

- [x] **G04.4 — Verify production terminal and process completeness**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal product contract](doc/RUNTIME-AND-COMMANDS.md#terminal); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [E-05](doc/EPICS.md#e-05); [E-08](doc/EPICS.md#e-08).
  2. Run every supported terminal matrix family through the extracted mechanism harness, then launch real shells/full-screen applications through the actual launch specification and staged producer profile.
  3. Exercise exec/setup failure, rapid exit with buffered final output, signals, explicit restart/replacement, deletion, hidden output, and platform-specific terminal setup/cleanup.
  4. Verify extracted effect/resource outputs and capability inputs with explicit state/effect oracles. Assign actual client/resource integration to 06.25/G06.6 and final storage repetition to G12.
  5. **Done when:** every declared extraction/launch/profile case passes with the real retained mechanisms and processes. G06.5/G06.6 must rerun them through ordinary clients, and G12 must use final installed assets after bridge removal; those are separate mandatory integration gates.

<a id="todo-g04-5"></a>

- [x] **G04.5 — Delivery completion: reusable terminal, PTY, and physical-client mechanisms**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Upstream reuse/testing](doc/UPSTREAM-REUSE-AND-TESTING.md); [Terminal product contract](doc/RUNTIME-AND-COMMANDS.md#terminal); [E-05](doc/EPICS.md#e-05).
  2. **Delivered result:** Plymux can call the preserved tmux terminal/process and physical-TTY mechanisms through explicit Rust/C ownership boundaries, independently of the old session/window/pane engine. The declared terminal action matrix has real handlers, continuation state, input encoding, and ordered effects.
  3. The actual launch service starts supported shells/applications with the staged producer profile; output parsing, replies, key/mouse/paste input, child exit, and terminal setup/restoration work in the extracted harnesses. Setup failures and teardown retain explicit resource ownership.
  4. Deliver the reusable interfaces, installed terminal assets, adapted regressions, attribution, and U-record dispositions with measured costs and native-boundary evidence. Preserve justified C and record the owners/bounds of remaining storage or integration bridges.
  5. **Close when:** every Group 04 implementation item and G04.1–G04.4 establish these working mechanisms, including 02.12's installation dependency, the registered/projected/query/deferred event extension with static/dynamic dispatch and both plugin build modes, and 04.19's scoped navigation/publication locality. Record that combined SDK/terminal verdict using preceding evidence. The canonical provider and ordinary-client integration remain Group 05/06 deliveries and repeat the relevant behavior through their real consumers.

## 05 — Canonical text/history, terminal projections, and virtual-text layout

**Scope:** E-06, E-08; E-23 composition. Read [terminal/reflow](doc/TERMINAL-AND-REFLOW.md) and [virtual text](doc/VIRTUAL-TEXT.md). Settle Q-05 and Q-13's storage authority here, before broad interaction and persistence depend on temporary grids.

<a id="todo-05-01"></a>

- [x] **05.01 — Choose canonical history and producer working-set ownership**


<!-- task: {"requires": ["G03", "G04"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Compare adapting retained C to canonical data with a bounded producer compatibility working set publishing loss-aware changes, including any justified selective replacement.
  3. Assign one authority to each datum and document exact producer resize/alternate-screen/history needs.
  4. Set memory/copy bounds for temporary overlap, identify every sidecar reader to migrate, and record the Q-13 decision.
     - Do not disable needed producer behavior merely to claim deduplication.

<a id="todo-05-02"></a>

- [x] **05.02 — Implement logical content, revisions, and stable anchors**


<!-- task: {"requires": ["05.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Represent shared resource IDs, producer epochs, logical spans, retained revisions, offsets, and boundary affinity independently of storage addresses.
  3. Preserve hard breaks versus terminal soft wraps, tabs, graphemes/display widths, attributes, links/assets, and region provenance.
  4. Define append, overwrite, delete, and unavailable-revision outcomes so an anchor cannot silently point at unrelated text occupying a reused row.

<a id="todo-05-03"></a>

- [x] **05.03 — Capture complete declared history before destructive updates**


<!-- task: {"requires": ["05.02", "04.03", "04.17"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Connect the extracted action stream to incremental append/overwrite/scroll/retention records before producer storage evicts observations.
  3. Preserve ordering across fragmented input and batches exceeding the visible screen.
  4. Feed ordinary observers independently of visible frames or attached clients.
  5. Verify retained old revisions remain identifiable after overwrites; final display damage is only presentation evidence.

<a id="todo-05-04"></a>

- [x] **05.04 — Implement bounded sharing, pins, and retention**


<!-- task: {"requires": ["05.01", "05.02", "05.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Share immutable content chunks/assets among producer needs, views, selections, snapshots, and annotation anchors where valid.
  3. Define pin/release accounting, explicit retention loss, pressure limits, and the interface for later spill/persistence.
  4. Measure canonical history, producer working set, retained revisions, temporary overlap, and per-view caches separately.
  5. A second view must not create another archive or force full-history copying on each update.
  6. Use bounded immutable chunks for retained terminal history and a small mutable producer working set, shared across views and snapshots. Chunk boundaries are independent of logical-line length; account for partial-chunk retention and allocation/reference-count overhead rather than creating an allocation per character. Integrate the representation with 05.01/05.02 and capture-before-loss in 05.03; do not force native document/external application models into terminal storage. Focused append, overwrite, long-line and retained-slice cases distinguish shared bytes from per-view metadata and preserve required overwritten observations.

<a id="todo-05-05"></a>

- [x] **05.05 — Implement independent source-to-display projections**


<!-- task: {"requires": ["05.02", "05.03", "05.04", "03.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Lay out compatible text at each view's width with reversible logical/source mappings and stable review anchors.
  3. Mark affected lines/descendants dirty for content or width changes and recompute on demand for visible/requested ranges plus needed wrapping/mapping context. Reuse unchanged source-layer work across views and keep geometry-aware view results local; hidden source changes do not eagerly generate or compose annotations.
  4. Key caches by source revision, applicable flow annotations, and view inputs; keep overlay/style repaint distinct.
  5. Exercise empty lines, hard/soft breaks, tabs, combining/wide characters, and retained overwritten text in two widths.
  6. Integrate dirty projection into the production compositor: replace Host::compose's all-model view-parent rebuild with maintained relationships for the requested root, and reuse unchanged visible leaf surfaces instead of invoking every provider and constructing a fresh Painter for each request. Bound work to changed/requested ranges and their necessary layout context while preserving nested clipping, focus/hit mapping and independent view geometry. 05.15 owns cache/index invalidation and reclamation; 06.03 consumes coherent frame changes. Review the current BTreeMap cell assembly and other copies against focused measurements rather than mandating a wholesale container rewrite; see [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries).
  7. Store viewports by stable source anchor plus local display displacement and use sparse, width-specific resumable wrapping checkpoints with bounded retained width variants. Rendering a viewport must not require the whole resource's exact wrapped height; exact distant display-line motion may request incremental context work with honest pending/unavailable state. Keep source indexes reusable across widths and validate tabs/graphemes/inline-contribution continuation at checkpoints. Coordinate 05.15 cache reclamation and keep actual coordinate actions on resolved mappings.

<a id="todo-05-06"></a>

- [x] **05.06 — Classify terminal regions by demonstrated capability**


<!-- task: {"requires": ["05.03", "05.05"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Implement faithful transcript reflow where provenance supports it, explicit mixed text/grid regions, and an exact noncooperative grid projection with declared review/clipping/panning limits.
  3. Test shell transcripts, width-dependent tables, progress rewrites, alternate screens, and cursor-addressed applications.
  4. Expose the capability through ordinary services; heuristic reconstruction cannot be advertised as exact application relayout.

<a id="todo-05-07"></a>

- [x] **05.07 — Select leaf-local producer sizing and epoch policy**


<!-- task: {"requires": ["05.01", "04.14", "03.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Implement explicit producer dimensions and selectable newest-view, smallest-view, largest-view, and explicit-principal sizing policies under [Plugin applications](doc/PLUGIN-APPLICATIONS.md). These policies choose only one legacy leaf producer contract; every view retains its own geometry. Implement configurable dimension-wise minimum/maximum and whole eligible-view selection by area, with documented deterministic ties, alongside newest-view, explicit-principal and explicit-dimension choices. Support other reasonable comparison policies through the ordinary policy interface rather than hard-coding one interpretation. Resolve Q-05 numeric defaults, eligible/hidden/collapsed views, recency/ties, source-loss/handoff and epoch mechanics with real PTY evidence; do not invent an accepted numeric default. Document when size changes and how requests are ordered.
  3. Keep review geometry independent from producer geometry.
  4. Interpret each stream once under its actual terminal contract; do not run differently sized ANSI interpreters per view or choose a globally authoritative client rectangle.

  5. Expose the selected policy, principal identity, effective producer dimensions and reason through ordinary services/configuration. Check opposite aspect ratios, principal loss, explicit dimensions and repeated occurrences against the selected contract; G05.1 runs the bounded combined PTY case and G06.5 verifies installed controls.


<a id="todo-05-08"></a>

- [x] **05.08 — Route application input and terminal replies correctly**


<!-- task: {"requires": ["05.05", "05.06", "05.07", "04.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Convert view/frame coordinates through source or exact producer mappings before application input encoding.
  3. Implement explicit stale/unmappable input results, view-local review commands, and central event ordering for the shared input context of legacy applications, with optional exclusive input control.
  4. Keep a paste intact against interleaved application input, including transport chunking; send paste, focus, and terminal responses exactly as the provider contract requires; another view cannot duplicate a query reply or application action.
  5. Record application-facing modes/profile/byte-sink ownership explicitly.

<a id="todo-05-09"></a>

- [x] **05.09 — Implement tagged inline virtual-text flow**


<!-- task: {"requires": ["05.05", "03.07"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Virtual text](doc/VIRTUAL-TEXT.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [E-23](doc/EPICS.md#e-23).
  2. Use shared host/SDK projection machinery to project separately stored shared/view annotations, including retained ranges of separately owned contribution buffers, into tagged runs before wrapping so real source can move to later display rows without changing its offsets or bytes. Plugins supply content and semantic policy through common revisioned records. Provide a lazy source-scoped layer reusable across compatible views and a separate geometry-aware layer per view; scope is distinct from inline/overlay placement. Invalidate by declared dependencies, compose only demanded ranges, and never materialize a view-dependent decorated canonical store or recompute all N providers each tick.
  3. Preserve source and annotation identity in both mapping directions.
  4. Handle co-located order, end-of-line/empty anchors, tabs, and grapheme width consistently.
  5. Make visibility changes local and measure the annotation-free path as well as annotation-heavy layout at declared source/visible-range/contribution sizes. Compare inline reflow, overlay-only repaint and unchanged-frame reuse with allocation/copy and callback counts; avoid full-history work per view and compulsory per-cell plugin callbacks.
  6. Remove layout_context's global annotation selection/reselection scans from each leaf realization by maintaining applicable source/view membership and validated revision dependencies. Provide an annotation-free projection path that preserves required source mappings without building unused inline/overlay indexing structures. Replace the synthetic annotation_layout path's unconditional per-source-boundary overlay bookkeeping only where no active consumer needs it; annotation-bearing views retain exact identity, ordering and mapping semantics. Integrate with 05.05/05.10 and 05.15's lifetime/invalidation ownership; see [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries).
  7. Carry compact tagged text/style/provenance runs across source composition and layout, splitting at real mapping/style/grapheme/overlay boundaries. Ordinary contiguous offsets can remain implicit; exceptional tabs/wide glyphs/annotations retain exact mappings. Avoid compulsory owned glyph strings and full source descriptors per cell per stage, while allowing dense cells in the physical output cache. This selects a production representation without requiring arbitrary container rewrites or erasing native application source semantics.

<a id="todo-05-10"></a>

- [x] **05.10 — Implement non-displacing overlays and precise repaint**


<!-- task: {"requires": ["05.09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Virtual text](doc/VIRTUAL-TEXT.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [E-23](doc/EPICS.md#e-23).
  2. Position source-anchored overlays using the post-inline source map and view-relative overlays using their declared occurrence.
  3. Apply deterministic priority, clipping, and old/new damage tracking in the shared compositor using plugin-supplied contributions and layer policy; overlay width never feeds back into wrapping. Reuse coherent source/annotation maps and invalidate affected view ranges, distinguishing flow, placement and style changes. Geometry-aware contributors read a declared coherent layout phase; prevent unbounded relayout feedback from their own contributions, and defer hidden overlay generation/composition until requested.
  4. Removal reveals unchanged source and attributes.
  5. Prevent half-wide-character artifacts and frames mixing incompatible content/annotation/layout revisions.
  6. Reuse the unaffected source surface and overlay mapping across overlay-only changes, composing only old/new damage in the requested root. Create or retain overlay boundary/index work only when the applicable contributions or other actual mapping consumers require it; an annotation-free frame must not pay for unused overlay maps. Integrate this path into the production compositor rather than stopping at synthetic Painter behavior, preserving required source hit mapping and coherent revisions; see [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries).

<a id="todo-05-11"></a>

- [x] **05.11 — Expose source, annotation, and interaction contracts**


<!-- task: {"requires": ["05.04", "05.06", "05.08", "05.09", "05.10", "04.17"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Virtual text](doc/VIRTUAL-TEXT.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [E-23](doc/EPICS.md#e-23).
  2. Define annotation-only cell behavior, passive versus explicit activation, source-only inspection/export, and explicit decorated export.
  3. Keep yanks/search/path extraction source-oriented and publish mapping hooks for Vim/fuzzback/easy-motion.
  4. Fixed-grid-only providers can support overlays; inline reflow requires a faithful supported text projection.
  5. Annotation-only positions cannot fabricate application clicks.
  6. Provide direct borrowed access, batched contribution updates and optional helpers over the same records, including explicit source/contribution-buffer pins, retention bounds, release ownership and stale-target outcomes. Async producers publish only against validated source revisions. Native projection does not require wire serialization, ANSI reparsing or full decorated-source copies; 05.15 owns production pressure/cache reclamation. Use 04.15–04.17's scoped subscriptions, projected inline queries and causal async publication for real source/annotation changes and policy hooks; queries run only on demand and invalidation marks dirty rather than eagerly generating hidden text.

<a id="todo-05-12"></a>

- [x] **05.12 — Prepare versioned persistence inputs without freezing native layout**


<!-- task: {"requires": ["05.11", "03.19"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Supply retained content/profile/annotation snapshots and explicit producer-state contributions through public native facilities.
  3. Include identities, revisions, retained anchor dependencies, and assets needed for later save/restore.
  4. Rebuilding a projection must never replay terminal effects or require sidecar row addresses.
  5. Remove migrated bridge-only readers as their consumers switch, and record the remaining list for 12.

<a id="todo-05-13"></a>

- [x] **05.13 — Start real-application and Vim feasibility spikes**


<!-- task: {"requires": ["05.11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Assign the Q-06 real-tool proof in 07.01/07.02 and the Q-07 reference/core study in 08.01/08.02 now.
  3. Give both working source/anchor/provider APIs and large-history fixtures.
  4. Capture concrete blockers before expanding UI/SDK surfaces; a failed Neovim or Vim-core candidate calls for an alternative implementation path, not reduced required scope.

<a id="todo-05-14"></a>

- [x] **05.14 — Deliver the canonical terminal provider as a production service**


<!-- task: {"requires": ["05.01", "05.02", "05.03", "05.04", "05.05", "05.06", "05.07", "05.08", "05.09", "05.10", "05.11", "05.12", "04.02", "04.03", "04.04", "04.05", "04.06", "04.07", "04.08", "04.09", "04.10", "04.11", "04.12", "04.13", "04.14"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal product contract](doc/RUNTIME-AND-COMMANDS.md#terminal); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention](doc/UPSTREAM-RETENTION.md#u-03); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [E-22](doc/EPICS.md#e-22).
  2. Implement the selected 05.01 store/producer-working-set design behind the ordinary provider registration, routing every production PTY mutation into canonical content, retained revisions, batched damage, and terminal effects.
  3. Implement actual provider operations for acquiring/retaining source ranges, querying capabilities, mapping anchors, constructing faithful projections, applying input, and obtaining versioned persistence contributions; remove placeholder or demo-only implementations.
  4. Preserve all declared hidden/overwritten/scrolled history before destructive mutation, with producer continuation state separate from retained source. New views use shared data without replaying arbitrary terminal bytes or effects.
  5. Migrate current Group 05 consumers to the production contracts and retire their bridge-only readers/duplicate archives. Later consumers and full bridge retirement remain assigned to 08.10 and 12.01/12.02. Document and measure any permanently retained producer working set rather than leaving a second full archive behind the interface.
  6. **Done when:** production PTY creation, independent native views, source access, annotation composition, and versioned contribution capture use the same real provider/content identities; future consumers have concrete integration owners. Depends on 04.02–04.14 and 05.01–05.12. G05 closes production source/projection/input/contribution services; 06.25 owns client effects, 08–10 own interaction/durability consumers, and G12 owns final bridge retirement.

<a id="todo-05-15"></a>

- [x] **05.15 — Implement retention-pressure and view-cache lifecycle in production**


<!-- task: {"requires": ["05.04", "05.05", "05.14", "02.11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Persistence](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [E-14](doc/EPICS.md#e-14).
  2. Implement the selected history limits, pin/release ownership, eviction notifications, retention-loss outcomes, and actual pressure handling; connect spill/compaction to 09 when the selected policy requires it rather than stopping at an interface declaration.
  3. Implement projection/cache creation, incremental update, invalidation, reuse, and reclamation for resize, hide/show, repeated occurrences, close, target deletion, and profile replacement.
  4. Coordinate snapshot/selection/annotation/tool/checkpoint pins so live users retain promised revisions, released tools do not leak history, and unavailable source is reported explicitly without stale-row substitution.
  5. Apply pressure independently to canonical history, producer working set, retained assets, view maps, and client caches; fix full-history copying, global invalidation, or unbounded overlap exposed by representative workloads.
  6. **Done when:** long-running streaming/review/view-churn workloads honor chosen retention and memory bounds while source identity and unaffected views remain correct. Depends on 05.04/05.05/05.14, 02.11, and the live retention policy selected in 05.04. 09.19 owns durable spill/compaction integration and its restart evidence; an unbounded demonstration cannot close G05.
  7. Own the maintained view-parent/annotation membership and dirty surface/map cache lifetimes used by 05.05/05.09/05.10 and 06.03. Update only affected relationships and invalidation on structural edits, source/contribution revisions, profile changes and hide/show/close, preserving stable hidden identities and releasing retired pins. Unchanged requested frames reuse coherent work; hidden or unrelated roots do not trigger provider realization or global parent/annotation reconstruction. Use focused changed-root versus unrelated-view/contribution cases under [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries), including stale cache prevention and bounded retention.
  8. Separate coherent publication/frame sequence numbers from local source-range/contribution dependency versions used for reuse. Tail append must preserve unaffected historical viewport caches; paint-only style changes reuse wrapping/hit maps unless a provider declares a real geometry dependency. Own bounded width-specific wrap checkpoints and retire pins from superseded desired/in-flight frame state with 06.03. Focused cases cover local versus broad conservative invalidation, width-variant eviction and slow-client retention; no global revision may unconditionally invalidate every range.
  9. Expose owner-labelled retention interests and pressure admission for 08.35: a Vim interaction protects its captured baseline and every subsequently admitted piece across all modes, while dirty edit documents retain their required base/deltas beyond mode exit. Memory bounds control residency/shared backing and supported spill, never silent truncation of promised data. Implement the shared pin/admission foundation here; 08.35 owns its live/frozen consumer and 09.19 durable spill integration, so those later consumers do not hold G05 open or retroactively change completed 05.04 evidence.

<a id="todo-05-16"></a>

- [x] **05.16 — Implement process exit, explicit restart/replacement, and content teardown**


<!-- task: {"requires": ["03.13", "03.14", "03.15", "04.14", "02.11", "05.14"], "after": [], "priority": 100, "unit": "terminal-lifecycle"} -->
  1. **References:** [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [Workspace/content commands](doc/RUNTIME-AND-COMMANDS.md#commands); [Containment](doc/CONTAINMENT-AND-VIEWS.md); [E-05](doc/EPICS.md#e-05); [E-08](doc/EPICS.md#e-08); [E-11](doc/EPICS.md#e-11).
  2. Implement launch-pending/running/exited/failed resource states, child status/signal reporting, and output draining before final exit publication; retain history and expose the declared exited-surface behavior.
  3. Keep retained-on-exit and explicit restart/replacement policy in the provider, using the shared launch service and runtime process facility from 04.05/04.14, preserving or replacing resource/history identity according to the chosen operation and starting an honest new producer epoch. A restart is distinct from restoring the original process.
  4. Reject or handle input to exited/unavailable producers explicitly. Closing views leaves owned resources alive; explicit content deletion reconciles every reference and hands eligible newly orphaned resources to 05.18's bounded grace owner. Explicit final destruction and grace expiry terminate/release the producer once. Deletion removes actual hierarchy ownership immediately; grace retention is not an extra home or a reference becoming owner.
  5. Cancel related I/O/timers, release snapshots/assets when permitted, reap children, and publish state to clients/persistence once; test rapid exit, signal termination, failed restart, deletion during pending work, and no-client output.
  6. **Done when:** ordinary create/restart/replace/delete commands operate real processes without leaked children, duplicated launches, truncated final output, or hidden view-driven lifetime changes. Depends on 03's native pane commands, 04.14, 02.11, and 05.14. Implement this lifecycle path and 05.18 together: establish the resource/teardown interface, then integrate grace before closing either item. Invoke those same handlers through native services at G05 and repeat CLI/TUI teardown at G06.5/G06.6.

<a id="todo-05-17"></a>

- [x] **05.17 — Implement live shell command-context and metadata integration**


<!-- task: {"requires": ["04.14", "05.11", "05.14", "05.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence shell behavior](doc/PERSISTENCE.md); [Terminal semantics](doc/TERMINAL-AND-REFLOW.md); [Vim context](doc/VIM-INTERACTION.md); [E-06](doc/EPICS.md#e-06); [E-14](doc/EPICS.md#e-14); [R-16](doc/REQUIREMENTS.md#r-16).
  2. Select and record the initial supported metadata/history-shell matrix, using the maintained Bash/Zsh behavior as candidates, and implement the actual startup/hook adapters and their version/capability handshake. Package enable/disable and launch integration without breaking existing user startup or prompt hooks. 06.47 separately requires Bash, Zsh and fish for launch-context and cooperating-shell promotion; its shell coverage does not by itself prove each shell's complete history/checkpoint capability.
  3. Bind admitted command, prompt, cwd, start/completion/status, and shell-epoch events to actual local producer/resource identities and canonical source regions through the selected trusted metadata channel. Arbitrary printed terminal text cannot register a trusted shell or authorize an action.
  4. Provide source-context lookup for review/path operations and launch/recovery metadata, with explicit absent/partial coverage when hooks are disabled or unsupported. Preserve multiline and repeated admitted command identity, shell-kind boundaries, nested shell transitions, and final events at process exit.
  5. Exercise real supported interactive shells through the production provider: command success/failure, cwd changes, history-admission settings, nested shells, output overwrite, resource moves, and disabled integration. Keep source text and typed/observed/inferred metadata distinct.
     - **Done when:** live source consumers can resolve real captured command context before G08's path/navigation tests. 09.20/09.22 add durable history, import/restart deduplication, and restoration over these adapters; G09.4 verifies the installed continuity path.
  6. Expose the cooperative metadata and provenance needed by [06.55](#todo-06-55): shell/resource epoch, foreground-job generation, command context and explicit keyboard-input classification with freshness/invalidation. Keep absent or ambiguous reports distinguishable from a positive no-keyboard-input report. This metadata foundation does not itself deliver 06.56's draft editor or authorize inferring readiness from terminal output.

<a id="todo-05-18"></a>

- [x] **05.18 — Retain orphaned producers under bounded undo grace**


<!-- task: {"requires": ["05.14", "02.11", "03.15"], "after": [], "priority": 100, "unit": "terminal-lifecycle"} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Containment](doc/CONTAINMENT-AND-VIEWS.md); [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [E-08](doc/EPICS.md#e-08); [E-11](doc/EPICS.md#e-11).
  2. Implement an explicit runtime owner for resources orphaned by undoable structural removal, with stable resource/process identity, grace deadline, retained source and pending I/O ownership. Remove the actual home immediately and leave references visibly unresolved; retained resources do not invent containment or make surviving views own producers.
  3. Continue bounded output ingestion and exit collection during grace, permit identity-checked reattachment before expiry, and distinguish an already exited process from a still-live one. Undo after exit or expiry reports the actual recovery strength; it cannot claim to revive the original process or silently launch a substitute.
  4. Implement configurable grace/retention limits, inspection and deliberate final destruction, with exactly-once expiry/cancellation/reaping. Define pressure handling and branch-history retention together with 06.45; retaining many undo branches cannot retain unlimited live children or source.
  5. Check removal while launch/I/O/work is pending, reattachment at the deadline, process exit in grace, repeated removal, stale resource IDs and final cleanup using short controlled cases. Closing the last ordinary view still does not start an orphan deadline for content that retains its actual owner.
  6. **Done when:** production resources survive eligible removal for the declared grace and reattach with unchanged identities, while expiry and explicit destruction clean up once. Build on 05.14, 02.11 and 05.16's usable process-lifecycle interface, completing 05.16/05.18 together before G05; G05.3 checks the mechanism, 06.45/G06 exercise real structural undo. 09.28 serializes history/grace records through the persistence plugin; 09.25 reuses them for executable transfer without resetting grace deadlines or reopening completed Group 03 model evidence.

### G05 — Terminal storage, source identity, and composition gate

<a id="todo-g05-1"></a>

- [x] **G05.1 — Verify two faithful text projections and one producer**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Feed a real PTY inside the nested fixture, display different widths/topologies, and repeatedly resize each view independently.
  3. Check one ingestion path/producer, unchanged opposite-view geometry, exact source identity, and preserved attributes/anchors.
  4. Test a cursor-addressed application separately against the producer oracle and its declared projection limits.

  5. Exercise each 05.07 producer sizing policy, both dimension-wise and area-based smallest/largest definitions, principal loss/handoff, and a pair of opposite-aspect-ratio views. Inspect actual PTY dimensions/resize order and prove only the leaf producer contract changes while each view retains its own geometry.


<a id="todo-g05-2"></a>

- [x] **G05.2 — Exercise loss and annotation edge cases**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Run hidden multi-screen batches, fragmented text/control input, progress overwrite with retained selections, alternate-screen switches, and producer resize.
  3. Add enough inline text to change wrapping, then overlays that leave it unchanged; remove/hide both and inspect source/effect counters.
  4. Cover S-18/S-20's available portions and retain fixtures for later `gv`/restore tests. Exercise multiple source-scoped providers plus view-local geometry-aware contributions in two widths: idle frames reuse results, disjoint edits preserve clean ranges, hidden edits defer composition, and reveal/resize produces correct mappings without recomposing an unchanged other view.
<a id="todo-g05-3"></a>

- [x] **G05.3 — Measure sustained ingestion and view churn**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08).
  2. Run a short, reproducible integration workload covering mixed output/resize/annotation/retention with the public observer attached and with zero visible views.
  3. Record history completeness, memory ownership categories, copies, pins, invalidation fan-out, callback batch sizes, and latency. Include idle frames and hidden-range mutations with multiple annotation providers, recording generation/composition counts and declared visible/context ranges to prove lazy work; distinguish shared source-layer reuse from local view recomposition.
     - **Exit:** E-06/E-08's usable canonical/projection boundary and native E-23 composition exist; protocol and durable/Vim evidence follow.

  4. Run bounded 05.18 removal/reattachment/expiry cases with continuing output and an exiting child. Record stable resource/PID identity, retained bytes, grace ownership and final reap counts; the later structural undo UI is a G06 consumer.


<a id="todo-g05-4"></a>

- [x] **G05.4 — Delivery completion: live canonical terminal content with independent text flows**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Retention](doc/UPSTREAM-RETENTION.md); [Shell context](doc/PERSISTENCE.md); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [E-23](doc/EPICS.md#e-23).
  2. **Delivered result:** real owned processes feed one canonical terminal content/history provider that supports independently sized native views, stable retained-source access, and both inline and overlay virtual text. View creation, closure, and layout changes preserve the producer's identity and interpretation authority.
  3. Through native services, launch a shell, inspect the same output at two widths, retain overwritten/hidden output, add/remove both annotation modes, and exercise exit/restart/deletion. Supported shell adapters supply real command/cwd context to source consumers. Select leaf sizing through public native controls and remove/reattach a resource during its bounded orphan grace without replacing its producer.
  4. The live provider implements retention pressure, pin/cache cleanup, ordered input/effects, and versioned contribution capture. Measurements account for canonical history, producer working set, snapshots, and view caches; any remaining bridge has a concrete retirement owner. Record application/Vim spike findings for Groups 07/08.
  5. **Close when:** all Group 05 implementation items and G05.1–G05.3 evidence the integrated provider and lifecycle path. Ordinary clients and client effects follow in Group 06, full review/edit interaction in Group 08, and durable storage/spill in Group 09.

## 06 — Ordinary clients, named entry, and the first real architecture proof

**Scope:** E-10, E-24 live service; E-03/E-19 native application/configuration integration; E-11 structural undo; E-23 status/composition transport; E-28/E-29/E-30 live surfaces, subscriptions, independent window views, and buffer scope. [Plugin applications](doc/PLUGIN-APPLICATIONS.md) assigns the new native application, hierarchy presentation, shell launch and undo paths. Read [client protocol](doc/CLIENT-PROTOCOL.md), [workspace entry](doc/WORKSPACE-ENTRY.md), and [client surfaces](doc/CLIENT-SURFACES.md). Resolve the initial wire contract, Q-15 syntax/lookup/profile rules, and Q-18 live presentation/subscription/owner semantics with both clients.

<a id="todo-06-01"></a>

- [x] **06.01 — Specify public connection and extension contracts**


<!-- task: {"requires": ["G03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Architecture](doc/ARCHITECTURE.md); [E-10](doc/EPICS.md#e-10).
  2. Choose transport/encoding/version negotiation, request IDs, errors, capability discovery, and extension unknown-message handling.
  3. Separate connection capabilities, per-view preferences, and provider capabilities.
  4. Define the supported access/authorization boundary and command/schema registry; external messages carry identities and values, never native pointers.
  5. Record precise initial protocol scope and compatibility policy.
  6. Include [06.58/06.59](doc/ENTITY-METADATA.md#connections) scoped key-value services and retained nonvisual command/watch connections in the ordinary contract. Capability negotiation must permit authorized command/metadata use without visual attachment, a view, frame subscription or PTY; server selection and stable typed targets remain independent.
  7. Include [06.62](doc/TEXT-STYLES-AND-CURSORS.md#capabilities) semantic text attributes, underline variants/color and complete cursor intent in the public capability/version contract. Negotiate presentation support per client without erasing shared semantic values or varying the producer’s stable terminal contract; document unsupported-feature and fallback outcomes.


<a id="todo-06-02"></a>

- [x] **06.02 — Implement semantic snapshots and subscriptions**


<!-- task: {"requires": ["G05", "06.01", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Architecture](doc/ARCHITECTURE.md); [E-10](doc/EPICS.md#e-10).
  2. Expose actual ownership, shared content/annotations, profiles, provider capabilities, and registered commands without screen parsing.
  3. Begin subscriptions at a coherent snapshot/revision boundary and deliver ordered complete changes with selective subtree/resource/view scope.
  4. Use the same public commit feeds as native observers where appropriate; in-process collaboration does not require serializing everything through the wire protocol.

<a id="todo-06-03"></a>

- [x] **06.03 — Implement view frames and bounded resynchronization**


<!-- task: {"requires": ["G05", "06.02", "06.49", "06.54", "06.73"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Architecture](doc/ARCHITECTURE.md); [E-10](doc/EPICS.md#e-10).
  2. Deliver composed nested surfaces with view, content, layout, annotation, and composition revisions.
  3. Preserve useful runs/regions and batch boundaries.
  4. Bound queues and let slow presentation subscribers skip obsolete frames and resynchronize; durable/history consumers retain their separate loss policy.
  5. One limited or stalled client must not globally reduce capabilities or indefinitely block unrelated clients.
  6. Consume 05.05/05.09/05.10/05.15's maintained root relationships, dirty surfaces and precise damage directly in ordinary frame delivery. An unchanged view request or another client's update must not rebuild the all-view parent map, re-realize unchanged leaf providers or reconstruct every scene cell; resynchronization may request the necessary full frame with explicit bounded ownership. Preserve coherent revision/hit mapping and per-client queue policy, including annotation-free reuse. 06.49 measures this installed path; see [performance work boundaries](doc/ARCHITECTURE.md#performance-work-boundaries).
  7. Apply presentation backpressure before composition: retain bounded in-flight output and the latest desired revision/dirty state per subscription, composing when delivery can accept work. Delta encoding names a baseline actually held by the receiver; skipping frames either preserves that dependency or resynchronizes with a bounded replacement snapshot. Release superseded cache/source pins, keep frame-aware hit mappings or explicit stale rejection, and coordinate 06.18/06.21 control/input scheduling around bounded frame chunks. Check a stalled subscriber catching up without rendering each obsolete revision or dropping authoritative effects/history.
  8. Carry 06.62’s semantic attribute/color runs and focused-context cursor descriptor, including shape, blink, color, visibility and default/reset, with coherent view/frame revisions. Style-only or cursor-only changes participate in damage/delta/resync and actual receiver baselines; source styles remain unreduced when physical capabilities differ.
  9. Consume [06.73](#todo-06-73)'s arbitrarily large-view path: a full resynchronization means complete logical coverage assembled/presented through bounded regions or chunks, without a mandatory whole-view allocation, cell ceiling or total page limit. Keep regional baselines, committed layout and current hit/cursor authority coherent. The existing delivered frame services are its foundation; this broader task closes after scalable presentation works.


<a id="todo-06-04"></a>

- [x] **06.04 — Implement public view-aware input**


<!-- task: {"requires": ["G05", "05.11", "05.16", "06.49", "06.77"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Architecture](doc/ARCHITECTURE.md); [E-10](doc/EPICS.md#e-10).
  2. Address key, paste, mouse, focus, review, and command events by the appropriate view/provider and frame revision.
  3. Map through nested geometry and decorated-source provenance; remap using retained frames or explicitly reject stale coordinate actions.
  4. Distinguish shared structural edits from local presentation changes.
  5. Test duplicate requests/retries where side effects need protection rather than blindly replaying input.

<a id="todo-06-05"></a>

- [x] **06.05 — Build the non-TUI reference client**


<!-- task: {"requires": ["G05", "06.07", "06.09", "06.49", "06.75"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Architecture](doc/ARCHITECTURE.md); [E-10](doc/EPICS.md#e-10).
  2. Provide a minimal independently usable program that inspects ownership/source, opens two views of the same target, changes one width/wrap preference, moves a subtree, and invokes a discovered plugin command.
  3. Add scripted assertions and coherent state capture for subsequent gates.
  4. It must consume ordinary services and not depend on terminal capture or private first-party functions.

<a id="todo-06-06"></a>

- [x] **06.06 — Build the ordinary terminal client**


<!-- task: {"requires": ["G05", "04.06", "04.07", "06.03", "06.04", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Architecture](doc/ARCHITECTURE.md); [E-10](doc/EPICS.md#e-10).
  2. Drive the 04 backend from public composed frames and emit semantic input through the same protocol as the reference client.
  3. Implement startup/terminal restoration, capability-sensitive output, efficient diffs/scrolling, decoder deadlines, partial writes, resize, and shutdown.
  4. Keep last-output state local and disposable.
     - Do not reconstruct old tmux session/pane objects to obtain rendering behavior.
  5. Integrate latest-desired-frame replacement with the physical backend's accepted/partially written output state. Finish valid encoder boundaries and track what actually reached the terminal before replacing unsent drawing; do not compute a delta against an output grid that was only planned. Focused fragmented writes and superseded frames preserve escape-sequence validity, correct final display and exactly-once input/reply obligations through 06.03/06.18.
  6. Deliver [06.62](doc/TEXT-STYLES-AND-CURSORS.md#delivery) complete text decoration and cursor intent through the physical backend, with client-specific capability fallback and per-context focus ownership. Extend position-only cursor handling, encode attribute/cursor resets and track actual emitted state across partial/superseded output instead of certifying delivery from retained flags alone.


<a id="todo-06-07"></a>

- [x] **06.07 — Implement connection/view/profile lifecycle**


<!-- task: {"requires": ["G05", "03.19", "06.02", "06.49", "06.76"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Architecture](doc/ARCHITECTURE.md); [E-10](doc/EPICS.md#e-10).
  2. Support multiple occurrences per connection, close/detach without content deletion, live reconnect, and explicit compatible-profile resume at new dimensions.
  3. Apply the chosen independent-instance or exclusivity policy for simultaneous resumes; avoid accidental shared focus/layout.
  4. Server-owned resources continue with zero clients.
  5. Retained profiles are semantic view preferences, not a global saved terminal size.

<a id="todo-06-08"></a>

- [x] **06.08 — Finalize selector grammar and endpoint policy**


<!-- task: {"requires": ["G03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Settle Q-15's CLI spelling, endpoint aliases/default discovery, exact names, escaped qualified paths/IDs, optional profile intent, and error/status formats.
  3. Paths include relevant intervening session/window/slot structure.
  4. Treat selector strings as data.
  5. Keep create/start/restore/template operations explicit; default entry failure is non-creating.
  6. The feature selects a Plymux server, with no unmodified-tmux federation requirement.

<a id="todo-06-09"></a>

- [x] **06.09 — Implement consistent named resolve-and-enter**


<!-- task: {"requires": ["G05", "03.06", "06.07", "06.08", "06.49", "06.74", "06.75"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Use the 03.06 graph service to validate access/profile and bind a view at one graph boundary, or an explicit expected-revision/retry boundary.
  3. Return target/view IDs and the first coherent snapshot rooted at the requested workspace.
  4. Reject missing/ambiguous names, wrong endpoints, incompatible profiles, and unavailable targets explicitly.
  5. No root fallback, first-match selection, or transient unrelated root frame is acceptable.

<a id="todo-06-10"></a>

- [x] **06.10 — Expose identical entry and annotation capabilities to both clients**


<!-- task: {"requires": ["G05", "06.09", "06.53"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [Virtual text](doc/VIRTUAL-TEXT.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24); [E-23](doc/EPICS.md#e-23).
  2. Use one public entry operation from the CLI and reference client, including interior targets.
  3. Transport both virtual-text modes in composed frames and separate source/annotation metadata for automation.
  4. Define composed-versus-semantic rendering negotiation to prevent double decoration.
  5. Ship an ordinary first-party status/diagnostic annotation provider and a separately built provider example.

<a id="todo-06-11"></a>

- [x] **06.11 — Preserve entry identity through live changes**


<!-- task: {"requires": ["G05", "06.09", "06.10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Test rename/move/deletion races, same names in different servers, ambiguous names within one server, path/ID disambiguation, and name reuse after binding.
  3. Existing views and profiles stay ID-bound, while labels and future lookups follow current metadata.
  4. Entry and disconnect preserve the workspace's home, resources, shared annotations, and existing clients' targets.
  5. Complete theme and restored-readiness intersections in 07/09/10/11.

<a id="todo-06-12"></a>

- [x] **06.12 — Replace the synthetic demonstration leaf with the real system**


<!-- task: {"requires": ["G05", "06.05", "06.06", "06.10", "06.11", "06.15", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Assemble real PTY output, actual nested ownership, two recursively distinct views, a repeated occurrence, a dynamically loaded direct-edit plugin, public commit observer, ordinary terminal/reference clients, live subtree move, named interior entry, and both virtual-text modes.
  3. Record source/producer/view IDs and counters so the demonstration proves sharing and invariance beyond screenshots.
  4. Keep legacy fixed-grid compatibility as a separate explicit case.

<a id="todo-06-13"></a>

- [x] **06.13 — Connect both Prefix strategies to ordinary client input**


<!-- task: {"requires": ["G05", "03.12", "06.04", "06.33", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-25](doc/EPICS.md#e-25).
  2. Implement level-specific prefix decoding and single-prefix target traversal on top of the public target services from 03.12. Route the [source-derived defaults](doc/PREFIX-ROUTING.md#default-bindings), including case-sensitive `PREFIX+s` previous-session toggle and `PREFIX+S` session picker, through the selected workspace and initiating view/navigation context in either strategy.
  3. Keep physical key-sequence recognition/deadlines separate from workspace dispatch.
  4. Send targeted commands using the selected workspace and occurrence/revision rather than ambient active-pane or nested-server inference.
  5. Provide the same target inspection/select/step/dispatch operations to the non-TUI client and native commands.

<a id="todo-06-14"></a>

- [x] **06.14 — Define Prefix timing, mode precedence, and literal forwarding**


<!-- task: {"requires": ["G05", "06.13", "06.33"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-25](doc/EPICS.md#e-25).
  2. Resolve Q-16's partial sequence, ambiguity, timeout, repeat, cancel, unknown key, and send-literal-prefix behavior with deterministic decoder clocks.
  3. Specify precedence between workspace Prefix, Vim/review commands, fuzzback query input, easy-motion labels, and application keys. Preserve the source inventory's key-table/context, sequence, case and modifier distinctions when expressing it through Plymux key planes; `s` and `S` are distinct bindings. D-32's engine-specific semantics and eligible context-action precedence still apply.
  4. Hold/discard/forward typeahead according to explicit state; never deliver a consumed command twice or replay cancelled UI input into a producer.
  5. Keep each view's pending interaction state independent.

<a id="todo-06-15"></a>

- [x] **06.15 — Complete Prefix lifecycle, feedback, and public parity**


<!-- task: {"requires": ["G05", "06.09", "06.13", "06.14", "06.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-25](doc/EPICS.md#e-25).
  2. Display the selected target/level through ordinary view state/theme/annotation facilities without altering producer source.
  3. Test direct interior entry, repeated references, independent clients, focused-branch changes, live move/rename/delete, stale frames, disconnect/reconnect, and profile resume. Include repeated `PREFIX+s` toggles and `PREFIX+S` picker entry through the addressed context, with unchanged other-client navigation and no structural session swap.
  4. Persist only declared meaningful configuration/target preferences later, never unfinished key sequences.
  5. Close E-25 live routing after both strategies work through the first-party and ordinary non-TUI interfaces.

<a id="todo-06-16"></a>

- [x] **06.16 — Implement configuration loading, defaults, and scoped options**


<!-- task: {"requires": ["G05"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Configuration contract](doc/RUNTIME-AND-COMMANDS.md#configuration); [Native plugins](doc/NATIVE-PLUGINS.md); [Prefix routing](doc/PREFIX-ROUTING.md); [E-03](doc/EPICS.md#e-03); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19); [E-25](doc/EPICS.md#e-25).
  2. Implement the chosen configuration syntax, file discovery, explicit file selection, defaults/override order, supported includes/substitutions, and source-located parse/type/value diagnostics; treat data and explicit command execution as distinct constructs.
  3. Register typed options and their allowed scopes through ordinary module facilities, covering startup/module selection, terminal profiles, default launches, workspace/layout defaults, themes, bindings/Prefix modes, interaction tools, and persistence/templates as they arrive.
  4. Resolve stored declarations into effective values without recreating old global tmux options; keep server, node, resource, view/profile, client, and plugin settings distinct where their contracts differ.
  5. Ship a usable complete default configuration and minimal documented custom configuration; define unknown/unavailable plugin options and conflicting/invalid settings without silently accepting unusable values. Consume 06.31's [dotfiles-derived default inventory](doc/PREFIX-ROUTING.md#default-bindings) as installed native declarations, including `PREFIX+s`/`PREFIX+S`, with documented user-override precedence and no runtime local-dotfiles dependency.
  6. **Done when:** installed Plymux can load defaults and user configuration to operate all shipped features, report exact errors, and expose effective values through ordinary services. Depends on 03's registration services and integrates each feature's configuration declarations; command mutations follow 06.20.

  7. Deliver the typed declaration, validation, effective-value and startup-default foundation consumed by 06.49 and later 06.46. This task does not depend on compiled configuration or its final inspection integration; 06.46 owns that extension over the same settings. Each arriving feature owns its actual registrations and focused option behavior, so absent future features do not hold this foundation open or become silently accepted options.
  8. Register 08.32–08.36's mode-entry, raw/effective presentation, review-document scope, live/frozen admission and follow controls through the same typed options. Normal is the default captured-review entry mode for the Vim engine and review edit documents are independent by default; live versus frozen admission has no selected default in this plan. 08.34 supplies retained multi-key mapping declarations for general and Vim modes without requiring users to build intermediate key planes.
  9. Support the user's choice of compiled configuration or a runtime file plus runtime changes, with compiled defaults accepting runtime overrides when enabled. Preserve one typed model, explicit precedence/provenance and errors; source choice is distinct from whether live configuration/binding mutators or engine switching are built in. [08.41](#todo-08-41) registers the profile's inherited engine default, explicit context-kind/addressed-context overrides and rich mapping definitions configured once per engine. Effective engine resolution is addressed-context override, then context-kind rule, then profile default, with inspectable provenance. Runtime configuration does not imply a new scripting interpreter or optional JIT.
  10. Consume [06.60/06.61](doc/THEMES-AND-WORKFLOWS.md#default-presentation) source-derived palette/status/top-bar defaults and the three theme-policy registrations as they arrive. Configuration keeps user overrides, policy/time/location provenance and selected schema applicability explicit; default operation needs neither local dotfiles nor the Git daemon example. 06.58 entity metadata is separately addressed data, not an alternate untyped options authority.


<a id="todo-06-17"></a>

- [x] **06.17 — Implement server endpoints, listener ownership, and connection discovery**


<!-- task: {"requires": ["G05", "02.11", "06.08", "06.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [Workspace entry](doc/WORKSPACE-ENTRY.md); [Ordinary clients](doc/CLIENT-PROTOCOL.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Implement the chosen local endpoint transport: create/bind/listen/accept/connect, selected aliases/default discovery, and the initial access/permission boundary on every supported platform.
  3. Implement concurrent-start exclusion, endpoint ownership, stale endpoint diagnosis/removal, and startup/shutdown cleanup that cannot remove a different live server's endpoint.
  4. Distinguish absent, denied, incompatible, starting/restoring, and ready servers through actionable CLI/protocol outcomes. Selecting an endpoint never becomes implicit workspace creation or an ambient nested-server fallback.
  5. Verify simultaneous servers with identical workspace names, failed binds, interrupted startups, client disconnects, and orderly/abrupt server loss using real independent processes.
  6. **Done when:** installed clients discover and connect to the selected server consistently and failed starts leave no misleading endpoint authority. Depends on 02.11, 06.08, and 06.16; 06.23/06.24 own startup/stop integration over this endpoint service, verified at G06.5/G06.6. This item establishes local endpoints; [12.15](#todo-12-15) adds required SSH attachment over the ordinary protocol near the end of delivery, without requiring federation or a new network-facing server.

<a id="todo-06-18"></a>

- [x] **06.18 — Implement the wire codec, dispatcher, and connection state machine**


<!-- task: {"requires": ["G05", "02.11", "06.01", "06.02", "06.03", "06.04", "06.17", "06.49", "06.85", "06.86"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime/client contract](doc/RUNTIME-AND-COMMANDS.md#runtime); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19).
  2. Implement the selected framing/encoding, handshake/version/capability negotiation, command/query dispatch, result/error replies, extension messages, and connection teardown; 06.01's specification must have an actual production codec.
  3. Support fragmented/coalesced reads, partial writes, malformed payloads, invalid identities, unsupported versions/extensions, and disconnect/cancel during pending operations with bounded allocation and connection queues.
  4. Implement request ordering, result correlation, retries, and command/input deduplication at their declared scopes; never blindly replay side-effecting launch, structural, or application-input requests after reconnect.
  5. Connect real snapshot/frame/semantic subscription streams from 06.02/06.03 to the codec, enforce the chosen access boundary, and preserve complete committed batches plus each stream's distinct loss/resync policy.
  6. **Done when:** independently built ordinary clients exercise all supported services over the real listener with no in-process or terminal-private fallback. Depends on 02.11, 06.01–06.04, 06.17, and the production command/provider registry.
  7. Carry revisioned review-document identity, selected raw/effective representation, per-view engine-specific state (including Vim mode when selected), stream-admission/follow state and mapping/input-session identity through ordinary commands and subscriptions when 08.32–08.36 arrive. Represent source-backed and inserted-text anchors explicitly; an inserted span has no fabricated raw or PTY coordinate. Mode/representation changes preserve effect ownership and cannot replay pending keys to the application.
  8. Carry [06.55/06.56](doc/SHELL-INPUT.md#routing) shared tri-state classification, each view's active forward/draft behavior, default/manual provenance and process-launch generation, draft identity/revision and handoff outcomes, and [06.57](#todo-06-57) scoped visit-history queries/commands over the ordinary protocol. Native applications and SSH transport in 12.12–12.15 reuse this codec and access/lifecycle boundary; transport loss cannot replay input or turn a retained draft into an executable request.
  9. Transport the authoritative interaction-profile/engine/mapping identities and revisions, editing-context/document identities, capabilities and context actions from 08.37–08.41. A remote GUI cannot supply a private engine choice, bypass a disabled server mutator or split one profile across inconsistent engines; clients report unsupported features and display server-owned results through ordinary services.
  10. 06.58/06.59 extend these same production services with scoped metadata commands, revisioned watches and persistent nonvisual connections. A nonvisual connection needs no graphical/terminal view or frame stream; enforce bounded snapshots/update delivery, cancellation, context-conditional writes and fresh-baseline reconnect through the ordinary access boundary.
  11. Integrate [06.73](doc/VIEW-SCALING.md)'s negotiated scaling schemas into these same services. Per-message, queue and in-flight work limits remain bounded while a complete view can span arbitrarily many progressing chunks. Do not assemble a whole logical frame in one capped parser/client buffer or silently truncate it; preserve coherent metadata, regional mapping/input ownership, cancellation and fair control traffic.


<a id="todo-06-19"></a>

- [ ] **06.19 — Implement the complete ordinary command-line interface**


<!-- task: {"requires": ["G05", "01.12", "06.17", "06.18", "06.20", "06.22", "06.23", "06.24", "06.25", "06.30", "06.31", "06.32", "06.34", "06.36", "06.37", "06.39", "06.40", "06.41", "06.43", "06.44", "06.45", "06.46", "06.47", "06.48", "06.50", "06.51", "06.52", "06.53", "06.55", "06.56", "06.57", "06.58", "06.59", "06.62", "06.63", "06.65", "06.66", "06.67", "06.68", "06.69", "06.70", "06.71", "06.75", "06.77", "06.78"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Command contract](doc/RUNTIME-AND-COMMANDS.md#commands); [Workspace entry](doc/WORKSPACE-ENTRY.md); [Ordinary clients](doc/CLIENT-PROTOCOL.md); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11); [E-19](doc/EPICS.md#e-19); [E-24](doc/EPICS.md#e-24).
  2. Implement `plymux` argument parsing and command execution for the full registered inventory: server lifecycle, explicit content creation, discovery/inspection, workspace/session/window/pane/view operations, named attach/detach, configuration/bindings, provider input/export, and plugin commands.
  3. Carry explicit endpoint/object/view/resource selectors and structured arguments into the same handlers used by interactive clients. Implement the selected command sequencing/batch and failure semantics without converting ordinary strings into shell fragments.
  4. Implement human-readable and chosen structured results, usable exit statuses, help/version, command/argument discovery, stderr diagnostics, non-TTY execution, and cancellation of long-running requests.
  5. Deliver every promised tmux compatibility spelling/test-driver mapping through the new registry, with deliberate unsupported/changed behavior explicit; do not keep the old command engine to manufacture parity.
  6. **Done when:** scripts and users can perform every Group 06 registered command and discover/invoke ordinary external plugin commands using the staged installed executable, and equivalent CLI/terminal/non-TUI requests have matching effects. Depends on 01.12, 03's command services, 06.17/06.18; 08–11 own their real command registrations and G12 verifies the complete final inventory.
  7. 06.49 delivers the initial usable production parser/dispatcher/transport and core commands in these same modules. Feature owners register their commands against that interface without waiting for this aggregate item's complete inventory. Keep this parent open until all its required command families, including 06.46/06.47/06.48, have their real handlers and invocation coverage; its final closure is not a prerequisite to implementing those families.
  8. Include [06.58/06.59](doc/ENTITY-METADATA.md#commands) metadata set/get/unset/list/watch and retained nonvisual requests in the full command inventory. Select coherent endpoint, typed entity selector, key and literal value grammar rather than adopting the user’s illustrative spelling as a frozen CLI. One-shot and persistent requests use the same handlers, errors and revision semantics. Feature registration uses 06.49’s usable dispatcher without waiting for this aggregate closure.
  9. Register 06.63’s complete buffer management and 06.65–06.71’s capture/pipe, sequencing/jobs/synchronization, access/locking/activity, chooser/utility, environment/linking, format and control-client operations through the same production dispatcher. 06.64’s upstream crosswalk defines each native equivalent and explicit compatibility outcome; conceptual feature-family labels or a partial command registry cannot close their ordinary user paths.


<a id="todo-06-20"></a>

- [x] **06.20 — Implement configuration inspection, live changes, and module activation policy**


<!-- task: {"requires": ["G05", "06.16", "06.49", "06.75", "06.79", "06.82", "06.89"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Configuration contract](doc/RUNTIME-AND-COMMANDS.md#configuration); [Native plugins](doc/NATIVE-PLUGINS.md); [Themes](doc/THEMES-AND-WORKFLOWS.md); [E-03](doc/EPICS.md#e-03); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19).
  2. Implement ordinary inspect/set/reset/source-or-reload operations for the chosen configuration model, reporting effective value, declaration scope/provenance, and startup-only versus live applicability. Binding inspection distinguishes shipped source-derived defaults, effective user overrides and shadowing; reset restores the shipped default in its proper scope, preserving case-sensitive `PREFIX+s`/`PREFIX+S`.
  3. Validate changes before publication and reconcile only affected state: view settings stay local, producer-contract changes are explicit, and theme/annotation/binding updates use their own invalidation and pending-input rules.
  4. Implement module selection/search/dependency diagnostics and the supported activate/disable/rebuild/restart workflow with artifact preflight; active callbacks/data retain their code lifetime and disabling a module cleans up its owned transient contributions.
  5. Define configuration reload failure and missing-plugin handling without claiming rollback of arbitrary native side effects or silently discarding saved plugin data; expose the same outcomes to native and wire clients.
  6. **Done when:** users can inspect and change the supported configuration through installed commands, get accurate restart/rebuild requirements, and recover from invalid reloads without corrupting live scopes. Depends on 02.01–02.08, 06.16's typed foundation and the ordinary command transport/dispatch supplied through 06.49; use each feature's service as it arrives. This standard inspection/live-change facility does not wait for every command in 06.19 or for 06.46; arbitrary hot unload remains outside scope.

  7. Supply shared inspection/set/reset/applicability controls through which feature owners expose options. 05.07/05.18 own sizing/grace registrations, 06.42/06.43 own status/collapse preferences, and 06.46 owns compiled provenance and rebuild/live-change restrictions. Those consumers extend this standard facility without becoming reverse prerequisites for its completion.
  8. Implement the supported build choice to omit live configuration/binding mutation handlers in the authoritative server, retaining read-only inspection, execution of configured bindings, context actions and normal editing state transitions. Advertise unavailable mutations and rebuild requirements to every client, including remote/native clients. The normal distribution keeps runtime configuration/rebinding enabled. 08.40's live engine-switching capability is an independent flag: fixed bindings may still switch among included engines, while a switch-disabled build may rebind its configured engines if mutators are enabled. Preconfigured startup context overrides remain supported, but default changes, override set/clear and reload cannot bypass the engine-switching capability to change effective engines at runtime.
  9. Register 06.60/06.61 palette, status placement/content and fixed/scheduled/gradual policy controls through this same service. Inspect source-derived defaults, effective declarations, clock/location sources and fallback state; a runtime policy change preserves explicit scope and unaffected client preferences. Entity metadata mutations in 06.58 use their own documented data/producer lifetime, not configuration reload.


<a id="todo-06-21"></a>

- [x] **06.21 — Complete physical-terminal client lifecycle and shell recovery**


<!-- task: {"requires": ["G05", "04.06", "04.07", "06.06", "06.07", "06.17", "06.18"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal/client contract](doc/RUNTIME-AND-COMMANDS.md#terminal); [Ordinary clients](doc/CLIENT-PROTOCOL.md); [Retention](doc/UPSTREAM-RETENTION.md#u-07); [E-10](doc/EPICS.md#e-10).
  2. Implement real TTY acquisition, raw mode, startup negotiation, input/output event-loop attachment, and physical terminal mode/state restoration on normal exit and supported interrupted/failed initialization paths.
  3. Handle detach, hangup/EOF, signals, suspend/resume, server disappearance, reconnect, and partial output; on resume/resync rebuild the client cache instead of trusting stale physical state.
  4. Restore cursor visibility/style, screen/scroll regions, mouse/paste/focus/key modes, attributes, and saved terminal settings as required by the selected backend. Physical resize remains view-local except an explicit producer-sizing policy action.
  5. Provide clear no-TTY behavior while allowing the general CLI to operate noninteractively; test real shell launch/exit/suspend/resume and differing terminal capability profiles outside the source-tree harness.
  6. **Done when:** an installed client can be attached, suspended, resumed, detached, interrupted, and disconnected without leaving its shell's terminal broken or changing another view's geometry. Depends on 04.06/04.07, 06.06/06.07, 06.17/06.18, and 02.12's incrementally installed assets; 12.09 closes the full distribution.
  7. Use 06.62’s complete attribute/cursor lifecycle contract for color, shape, blink, visibility and defaults as well as position. Supported attach-failure, detach, suspend/resume, server-loss and reconnect paths restore or reconstruct actual physical state; incomplete output cannot leave a stale cached cursor/style authority.


<a id="todo-06-22"></a>

- [x] **06.22 — Implement source buffers, clipboard transport, export, and application paste**


<!-- task: {"requires": ["G05", "04.12", "05.11", "05.14", "06.49", "06.77", "06.81"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Command/interaction contract](doc/RUNTIME-AND-COMMANDS.md#interaction); [Vim interaction](doc/VIM-INTERACTION.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Ordinary clients](doc/CLIENT-PROTOCOL.md); [E-10](doc/EPICS.md#e-10); [E-13](doc/EPICS.md#e-13); [E-23](doc/EPICS.md#e-23).
  2. Implement the ordinary buffer/source-export services consumed by group 08's actual register/selection model: retrieve captured source ranges, inspect/store/delete declared buffers, and explicitly export source or decorated presentation under their distinct contracts.
  3. Implement supported system clipboard exchange through the owning ordinary client, with explicit capability/unavailable results and target scope when multiple clients are attached. Native plugins use the same services and source identities.
  4. Implement explicit paste/send-text to the selected application through the producer encoder, preserving text/encoding policy, bracketed paste, mode-sensitive behavior, and exactly-once request/input ownership.
  5. Keep annotations, tool queries/labels, cancelled typeahead, and hidden result IDs out of default yanks/exports/paste; define error behavior for stale source, unsupported clipboard clients, exited producers, and large payloads with bounded transport.
  6. **Done when:** users can copy real output, inspect/export it, and deliberately paste it through installed CLI/TUI/non-TUI services. Depends on 04.12, 05.11/05.14, and the usable production protocol/parser/dispatcher interface supplied through 06.49 and 06.18; it does not wait for the full 06.19 inventory. Implement the live source-selection/buffer contract here; 08.22 supplies complete Vim register semantics over it, and G08 verifies that integration. 06.25 consumes the client effect/clipboard path without a reverse dependency or second selection store.
  7. Integrate explicit original-raw, effective-edited and decorated-presentation exports with 08.33/08.36. The raw/effective toggle selects inspection data independently from annotation visibility, live/frozen admission or viewport following. Default Vim yanks/puts use real effective document text and typed registers; exporting or leaving review never implicitly sends mutations to a PTY.

<a id="todo-06-23"></a>

- [x] **06.23 — Implement server startup and explicit first-workspace bootstrap**


<!-- task: {"requires": ["G05", "04.14", "06.16", "06.17", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [Workspace entry](doc/WORKSPACE-ENTRY.md); [Architecture](doc/ARCHITECTURE.md); [E-03](doc/EPICS.md#e-03); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Implement the real `plymux` startup path for the chosen foreground/background modes: resolve runtime/configuration locations, initialize required modules in dependency order, start ordinary services, and report startup failure through the invoking process.
  3. Implement explicit empty-server and first-workspace creation through the production workspace/launch commands, supplying a root workspace, session, window, content slot, and default shell or requested executable when creation is requested.
     - Starting an empty server and attaching to an existing target do not implicitly duplicate content. Named attach remains non-creating.
  4. Publish boot/configuration/graph/application readiness distinctly, including restoration in progress, unavailable required modules, failed launch, and a usable empty server. A client receives the selected target only after its relevant state is ready.
  5. Preserve server/resource lifetime with zero attached clients and implement the declared behavior for an empty server; test startup from fresh directories and after an interrupted prior startup.
  6. **Done when:** installed commands can start a server, create the first real workspace/process, attach, detach, and reattach without a test fixture constructing the graph. Depends on 03's production commands, 04.14 and the usable 06.16 startup configuration plus 06.17/06.18/06.19 interfaces implemented through 06.49, not completed aggregate command/configuration scope. Restoration readiness integrates with 09.

<a id="todo-06-24"></a>

- [x] **06.24 — Implement server stop, signals, and failure cleanup**


<!-- task: {"requires": ["G05", "02.11", "05.16", "06.17", "06.21", "06.23", "06.87", "06.89", "06.90"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [Persistence](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Retention](doc/UPSTREAM-RETENTION.md#u-13); [E-03](doc/EPICS.md#e-03); [E-05](doc/EPICS.md#e-05); [E-14](doc/EPICS.md#e-14).
  2. Implement explicit server-stop and supported OS-signal handling: stop accepting new work, complete/cancel pending requests under a declared rule, notify clients, and remove only runtime endpoints/resources owned by this instance.
  3. Coordinate the selected durable boundary and report save failures or unfinished participants; distinguish a successful orderly stop from forced termination without pretending that every active application was saved.
  4. Cancel/drain callbacks, timers, workers, client writes, and plugin-owned transient UI before their state or code is destroyed. Apply the documented terminate/preserve policy to child process groups and reap owned exits.
  5. Implement cleanup for partial startup, failed module initialization, listener failure, producer failure, and client loss; keep unrelated owned resources running when their contract permits.
  6. **Done when:** normal stop, forced-stop policy, signals, and partial initialization leave consistent endpoint/process ownership and honest recovery status. Depends on 06.23/02.11, 05.16, 06.17/06.21, plus the public flush/status shutdown hooks with persistence disabled or a real test contributor. 09.15 implements the actual durable-store drain/failure integration at G09; arbitrary native-code isolation or hot unload is not required.

<a id="todo-06-25"></a>

- [x] **06.25 — Deliver supported terminal resources and visible effects end to end**


<!-- task: {"requires": ["G05", "04.03", "04.08", "04.13", "05.14", "06.18", "06.22", "06.49", "06.82", "06.83", "06.84"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal product contract](doc/RUNTIME-AND-COMMANDS.md#terminal); [Retention](doc/UPSTREAM-RETENTION.md#u-11); [Ordinary clients](doc/CLIENT-PROTOCOL.md); [E-05](doc/EPICS.md#e-05); [E-08](doc/EPICS.md#e-08); [E-10](doc/EPICS.md#e-10).
  2. Implement the pinned supported hyperlink/image/graphics, palette/color, title, bell/notification, clipboard, and other inventoried extension responsibilities through production handlers and explicit policy services.
  3. Keep shared payload/resource IDs, producer semantic state, per-view placement/clipping, and physical-client capability reduction separate; unsupported client display capability has a defined visible/semantic outcome.
  4. Route effects through ordinary client/plugin facilities with explicit producer/view scope and one delivery decision; multiple views do not duplicate replies or external effects, and output does not authorize unrelated commands.
  5. Implement reset, scroll, eviction, deletion, client resync, and declared durable resource lifecycle; test assets across two views, differing capabilities, retained revisions, and save/restore where supported.
  6. **Done when:** every extension retained in the feature matrix works through parsing, canonical ownership, projection, and ordinary clients, with resource cleanup and policy outcomes verified. Depends on 04.03/04.08/04.13, 05.14, and 06.18/06.22 for live delivery. 09.14/09.17 and 10.14 own durable-resource serialization/restore; G09/G10/G12 verify those later cases. Universal new protocol support is not implied.
  7. Coordinate 06.62’s text-attribute, underline-color and cursor controls with this extension inventory. Shared producer palette/query and reply authority remains distinct from per-client drawing capability; cursor color/shape/reset requests are retained producer intent and reach the physical cursor only when that producer is the view’s active cursor owner.


<a id="todo-06-30"></a>

- [x] **06.30 — Ship the terminal command and target-selection interface**


<!-- task: {"requires": ["G05", "06.08", "06.33", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#interaction); [Client protocol](doc/CLIENT-PROTOCOL.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10).
  2. Implement the first-party way to enter a registered command, inspect its arguments/help, identify the relevant workspace/object/view target, submit it, and cancel input. Use public command/catalog services, not a terminal-only command table.
  3. Support interactive selection/disambiguation from actual hierarchy/profile identities where needed, preserving explicit IDs behind displayed names/paths. A stale selection reports/revalidates its bound target rather than choosing a replacement.
  4. Present validation, pending/completed operation, unavailable capability, and launch/restore errors with a usable way to return to ordinary input. Implement the live accepted-command history service here with context/results at the shared dispatch boundary; 09.22 adds durable retention/restoration over the same records.
  5. Preserve rapid typed input, edit/cancel behavior, tiny-screen layout, and independent prompts in multiple views/connections without sending command text to the application.
     - **Done when:** a user can create, inspect, select, move, lay out, close/detach, and explicitly remove content, plus invoke plugin commands, through the shipped terminal interface with the same results as the CLI/reference client.
  6. Expose ordinary entry into default Normal or a specified Vim mode, ordinary leave restoring the current per-view active input behavior and an explicit forward/draft toggle, review-document list/reopen/share/save/export/discard and per-view raw/effective selection through 08.32/08.36. Distinguish returning from Insert to Normal from leaving Vim; show dirty state, admission pressure and inserted-only unmapped raw locations with actionable results rather than discarding work.
  7. Expose ordinary discoverable commands for [06.55/06.56](doc/SHELL-INPUT.md#handoff) contextual routing overrides, pending-draft edit/inspect/cancel and explicit verified handoff, plus [06.57](#todo-06-57) visit back/forward/branch selection and node/branch pruning. Draft text is data in a separate editor, not command-prompt syntax or application input; editing and submitting remain explicit distinct actions.
  8. Expose the command prompt as a revisioned editable context with independent data, cursor/selection and undo, distinct from drafts and captured review. Group 06 supplies the usable prompt and shared input/editor interfaces; 08.31–08.41 must integrate the profile's inherited default engine or explicitly selected context override, using the same shared definitions for that engine as all other Plymux text editors before G08 closes. With Vim selected, the prompt starts in Insert and Escape enters Normal without submission/forwarding. Actual document/view capabilities, declared accept/cancel actions and configurable eligible binding precedence support Emacs/nano; the selected engine and configuration determine initial editor state without a generic entry-intent enum. This required later consumer does not make full G06 depend on full G08.

<a id="todo-06-31"></a>

- [ ] **06.31 — Ship default bindings and configurable keymaps for the supported product**


<!-- task: {"requires": ["G05", "06.13", "06.14", "06.20", "06.30", "06.36", "06.55", "06.56", "06.57", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#configuration); [Default-binding policy](doc/PREFIX-ROUTING.md#default-bindings); [Pinned dotfiles source](doc/SOURCES.md#l-06); [Prefix routing](doc/PREFIX-ROUTING.md); [Vim interaction](doc/VIM-INTERACTION.md); [E-10](doc/EPICS.md#e-10); [E-25](doc/EPICS.md#e-25).
  2. Derive the general default multiplexer bindings from the inspected `~/dotfiles/tmux/` configuration rather than upstream tmux defaults. Record an effective inventory with source revision/path/line, layered include/override order, active key table/context, complete key sequence, case/modifiers, intended workflow and native Plymux command/target. Cover navigation, creation/layout, close/detach, command entry, review and explicit application-input actions; document justified adaptations or absent counterparts. Preserve the workflow through discoverable registered commands and actual shared-versus-view scope rather than retaining shell wrappers or old tmux state authority.
  3. Provide both per-workspace-level Prefix bindings and one-prefix up/down traversal, including target feedback and literal Prefix forwarding. Configuration can select either supported strategy; tests must execute both. Ship `PREFIX+s` to toggle between the current and previously selected session in the initiating client/view navigation context and selected workspace scope, and `PREFIX+S` to open 06.36's private session picker. Repeated lowercase activation alternates A/B; it is neither numbered previous-session traversal nor structural swapping. Define visible unavailable/stale previous-target behavior without silently selecting another session or changing other clients.
  4. Connect live configuration to mode-aware binding add/replace/remove, supported key sequences, conflict diagnostics, and deterministic precedence. Provide registration hooks through which each later Vim/fuzzback/easy-motion module ships its own activation defaults in Group 08.
  5. Expose effective bindings and their configuration provenance so users can recover from collisions or disabled modules. Preserve user remapping and D-32/D-34's effective-engine semantics, explicit context overrides and context-action precedence; the dotfiles are a default workflow source, not a universal Vim keymap. Ship the reviewed declarations and help without requiring the author's checkout, shell wrappers or home paths at runtime. Do not require compatibility with every tmux command/key table or choose undocumented key defaults in tests alone.
     - **Done when:** a fresh supported configuration operates the basic multiplexer by keyboard and users inspect/change its bindings with unambiguous Prefix/command/application routing; G08 adds and verifies full Vim/finder/hint modes through the same hooks.
  6. Use 08.34's shared sequence-mapping mechanism for both general multiplexer bindings and Vim mappings: whole sequences such as `gg` and `<C-w>h` are retained declarations, with scoped prefix ambiguity, timeout, cancellation and recursive/nonrecursive behavior. Supply early single-key/Prefix/configuration interfaces through 06.49 and complete the later Vim/general mapping intersection at G08; no manually authored intermediate planes or duplicate key recognizer are required.
  7. Ship bindings for contextual shell routing overrides and pending-draft editing/handoff (06.55/06.56), and navigation-history back/forward/tree/bookmarks (06.57), with normal command help and configuration. Keep interrupt controls reachable and distinguish pending command editing from Vim review Insert. These Group 06 bindings work before full Group 08 mappings/Vim support.
  8. Expose 08.37/08.41's user/logical-client editing profile and the shared rich mapping definitions through ordinary controls. Its review, draft, prompt, search and picker-query contexts inherit the profile default engine unless explicitly overridden by context kind or addressed context. Mapping definitions are shared per engine; context predicates/action precedence and declared engine overrides are inspectable profile policy rather than separately degraded editor keymaps. Preserve independent profiles for other logical clients and report whether live rebind or engine-switch commands were compiled out.
  9. Provide discoverable source-derived bindings/help for 06.63 buffer editing/rename/sort/tag/reorder and 06.68 chooser/menu/customizer actions through ordinary registered commands. All editable names, queries and buffer drafts use their inherited or explicitly overridden engine with shared mappings; completing basic Group 06 controls does not wait for full G08. 06.64 records functional upstream equivalents separately from exact old keys or syntax.


<a id="todo-06-32"></a>

- [x] **06.32 — Present hierarchy, modes, and lifecycle state in the ordinary client**


<!-- task: {"requires": ["G05", "06.42", "06.43", "06.49", "06.60", "06.61"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#interaction); [Client protocol](doc/CLIENT-PROTOCOL.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-10](doc/EPICS.md#e-10).
  2. Implement the chosen first-party presentation of selected workspace/session/window/content, view-versus-home context, focus/mode, Prefix target, and available command feedback using ordinary semantic state and composition.
  3. Render actionable empty-container, unresolved-reference, disconnected/recovering-provider, exited-process, and partial-operation states. A blank surface or a debug log cannot be the only indication that a user action failed.
  4. Integrate ordinary first-party annotation/theme roles and preserve source provenance, explicit application styles, and independent view overlays. UI labels are not PTY output or durable source.
  5. Keep the interface usable under resize, clipping, repeated targets, hidden descendants, and direct interior entry without changing ownership or another client's selected workspace.
     - **Done when:** a user can determine the active target and recover from the documented lifecycle/error cases from the terminal client, while the non-TUI client reads equivalent structured state through public subscriptions.

  6. Consume 06.42 structured status and 06.43 collapse state at workspace, session, window and pane levels, including repeated occurrences and directly entered roots. Presentation belongs to the addressed view; derive visible feedback through shared composition and ordinary semantic state rather than an independent terminal-only status model.
  7. Ship [06.60](doc/THEMES-AND-WORKFLOWS.md#default-presentation) source-derived styling/status and a top window-list bar for each represented workspace depth under the relevant schema/drawing plugin. Keep clipping and placement configurable and view-local, render declared unavailable provider state, and consume 06.61’s ordinary theme roles without terminal-private policy or an external Git-daemon dependency.


<a id="todo-06-33"></a>

- [x] **06.33 — Implement shared per-view ownership of interactive input sessions**


<!-- task: {"requires": ["G05", "04.15", "04.16", "04.17", "06.04", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Prefix routing](doc/PREFIX-ROUTING.md); [Vim interaction](doc/VIM-INTERACTION.md); [Fuzzback](doc/FUZZBACK.md); [Easy-motion](doc/EASY-MOTION.md); [E-10](doc/EPICS.md#e-10); [E-25](doc/EPICS.md#e-25).
  2. Implement one server-owned public interaction-session facility under [D-21](doc/DECISIONS.md#d-21), sharing runtime scheduling, consumption and dispatch authority with invoking view/request identity, bound source/focus revisions, input destination, pending owned input, and explicit completion/cancel/error/cleanup states. Use 04.15–04.17's native event/query facilities for plugin interaction hooks, preserving the view/session scope and causal chain through overrides and deferred actions.
  3. Apply ordinary plugin policies for conflicts and precedence among command prompts, Prefix targeting, Vim pending commands, fuzzy queries, and easy-motion arguments/labels. Physical clients decode events; authoritative recognition/consumption stays in the server, followed by centrally ordered provider input. Same-view replacement or rejection follows the selected policy; independent views of one resource remain independently interactive.
  4. Handle fast typeahead, sequence/decoder deadlines, reentry, delayed results, duplicate delivery, view closure, focus changes, and owner-module failure. Never queue stale target/query input for later replay into an application or a different invocation.
  5. Restore prior cursor/selection/focus only while the invocation still owns that state; newer user edits win. Expose public status and exclude pending input/temporary ownership from restored profiles and checkpoints.
     - **Done when:** Prefix/command-entry and representative registered test modes account for every input event exactly once, preserve newer state during cleanup, and release ownership after cancel/detach/delete/failure. G08.6 reruns the facility with full Vim/fuzzback/easy-motion implementations.
  6. Own 08.32's captured-review Vim interaction across Normal/Insert/Replace/Visual/Select/Command-line/operator-pending transitions, including 08.34 mapping waits, with one protected-review retention interest from 08.35 until explicit interaction exit. Restoring a submode never releases the baseline or forwards its pending keys. Dirty edit-document ownership from 08.36 outlives transient mode/input ownership; raw/effective toggling is a per-view presentation action over that same document.
  7. Integrate [shell classification and active routing](doc/SHELL-INPUT.md#routing) as continuously maintained state: producer-scoped tri-state classification and per-view active forward/draft behavior, default/manual provenance and process-launch generation. Review/Prefix/picker/command-prompt owners temporarily mask that active behavior while it continues updating; leaving restores its current value without recomputing or overriding a manual choice. Draft-editor modal state does not become a higher-priority owner that prevents process-generation resets. Bind each accepted event to its admitted destination and identities, cancel stale pending sequences, preserve draft data and keep interrupts reachable. Group 06 supplies the usable runtime/editor interfaces; required selected-engine consumers across every Plymux text editor are completed in 08.31–08.41 before G08, without a full-G08 prerequisite for G06.
  8. Use 08.37's concrete context/document/view/profile identities, capabilities and context actions at the shared host boundary; modes, prefixes, repeat and editor state belong to the selected engine. Resolve that logical-client profile's default and explicit kind/instance engine overrides through 08.37; contexts using the same engine share its configured mapping definitions while each editor retains independent cursor/selection/undo and invocation state. Route eligible accept/leave/toggle actions through declared, configurable precedence rather than blindly forwarding an engine result. Macro expansion, paste, IME commitment and embedded newline text cannot implicitly become an outer submit/handoff/execution action.
  9. Publish the active [06.62 cursor owner](doc/TEXT-STYLES-AND-CURSORS.md#cursor-ownership) with the same input-session/context identities and focus revision. Prompt, draft, review and application transitions select the current context’s configured cursor; late background updates cannot seize it. Releasing an interaction restores the current underlying owner and intent, not a stale saved cursor from entry.


<a id="todo-06-34"></a>

- [x] **06.34 — Implement simultaneous session subscriptions and independent view choices**


<!-- task: {"requires": ["G05", "06.02", "06.07", "06.49", "06.76"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client protocol](doc/CLIENT-PROTOCOL.md); [Client surfaces](doc/CLIENT-SURFACES.md); [E-29](doc/EPICS.md#e-29); [R-08](doc/REQUIREMENTS.md#r-08); [R-09](doc/REQUIREMENTS.md#r-09).
  2. Build the production server-managed subscription registry over 06.02/06.18, with explicit connection/subscription/target/view IDs and multiple concurrent semantic and requested frame streams for different sessions on one connection.
  3. Implement subscribe, pause where supported, resnapshot/resync, unsubscribe, and temporary-interest ownership with bounded per-stream and aggregate queues. Release only the affected interest; subscribing never duplicates a producer or canonical history.
  4. Route selected-window, zoom, layout, wrapping, focus and input changes through addressed occurrences. Two clients of one session select different windows, while views of one window can use different zoom/layout/flow without a shared winning geometry.
  5. Keep request/frame/model revisions and late-message rejection explicit; a slow or removed subscription must not silently retarget actions, corrupt another stream, or stop unrelated owned content.
  6. **Done when:** an ordinary reference client consumes two different sessions simultaneously over one real connection and changes views independently using public services. The terminal client can remain single-session by default; G06.7 proves both workflows after this group finishes.

<a id="todo-06-35"></a>

- [x] **06.35 — Implement separately presented auxiliary surfaces and size negotiation**


<!-- task: {"requires": ["G05", "03.21", "06.18", "06.33", "06.34", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [E-28](doc/EPICS.md#e-28); [Q-18](doc/OPEN-QUESTIONS.md#q-18).
  2. Implement ordinary server-side surface open/describe/subscribe/update/resize/close services, retaining authoritative per-client query/selection/lifecycle state with private invocation identity, model/actions, optional originating view, and optional separately framed presentation. Require a destination view/provider only for actions that affect one. Keep the underlying session stream available alongside the surface.
  3. Negotiate supported presentation and geometry: a default may match the originating view, but an explicit independent size returns effective dimensions and clear invalid/unsupported outcomes. Specify whether a default follows later origin-view resize.
  4. Let clients choose supported popup/panel/native semantic presentation rather than requiring a picker baked into session frames. An explicitly composed client scene must still preserve independently addressable surfaces and source provenance.
  5. Implement surface-only layout/damage/input coordinate revisions and lifecycle, including tiny dimensions, clipping/fallback, rapid resizes, and unsupported client capabilities. Surface resize never implicitly resizes the session view or PTY.
  6. **Done when:** terminal and semantic clients display the same feature differently with independent sizes through public services, while other clients of the session continue seeing unchanged content. Depends on 03.21 and 06.18/06.33/06.34; focused cases precede G06.7.

<a id="todo-06-36"></a>

- [x] **06.36 — Ship private workspace and session context switchers**


<!-- task: {"requires": ["G05", "06.09", "06.30", "06.34", "06.35", "06.38"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Named entry](doc/WORKSPACE-ENTRY.md); [Prefix routing](doc/PREFIX-ROUTING.md); [E-28](doc/EPICS.md#e-28); [S-28](doc/SCENARIOS.md#s-28).
  2. Implement the real hierarchy candidate provider and first-party switcher controls, including filtering, expansion, highlighted/selected stable IDs, status, and optional preview. Keep those interaction fields private to the invoking client/surface.
  3. Use ordinary selectors and commands to distinguish retargeting a specific view from adding a subscription, opening another view, or moving owned content. Capture the destination and Prefix origin before the user interacts with the picker. Provide the native session-selection services behind [06.31](#todo-06-31)'s defaults: `PREFIX+S` opens this client-local picker; `PREFIX+s` toggles the current/previous selected session in that initiating navigation context and selected workspace scope. Remember stable previous-session identity per context, update it only after successful selection, and handle unavailable/deleted targets explicitly. No server-global current session, structural swap, or numbered predecessor substitutes for this behavior.
  4. Apply model revisions during rename/move/delete and reject or explicitly revalidate stale candidates. Display names, list row numbers, or a newly focused session cannot substitute for the selected identity.
  5. Keep session output and unrelated subscriptions active; close/cancel temporary preview interests without destroying pre-existing interest, moving resources, restoring obsolete focus, or leaking consumed input.
  6. **Done when:** installed ordinary clients can switch or open the intended context through private independently sized UI while another client and other subscribed sessions continue normally. Depends on 06.09/06.30/06.34/06.35/06.38; G06.7 owns extended integration.

<a id="todo-06-37"></a>

- [x] **06.37 — Ship scope-aware buffer pickers and migrate auxiliary UI providers**


<!-- task: {"requires": ["G05", "06.22", "06.35", "06.38", "06.39", "06.40", "06.75", "06.77"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Runtime UI](doc/RUNTIME-AND-COMMANDS.md#interaction); [E-28](doc/EPICS.md#e-28); [E-30](doc/EPICS.md#e-30).
  2. Implement a real buffer-list model over 06.22/06.39 with common buffers plus the invoking owner's private buffers. Keep query/highlight/preview/selection private independently of the underlying buffer scope.
  3. Expose fetch, explicit destination paste, supported deletion, and make-common actions through stable buffer IDs/revisions and the ordinary scope-aware commands. A model update may change visible data but cannot silently select a different row for acceptance.
  4. Implement buffer picker controls through 06.35, then route existing command prompts/target selectors and other shipped auxiliary menus through the same ordinary surface registration and lifecycle contract.
  5. Inventory chosen tmux choose-mode compatibility behavior and replace shared-pane presentation assumptions. Keep source-anchored annotation overlays distinct from independent interactive surfaces; migrate first-party consumers rather than adding a terminal-private registry.
  6. **Done when:** installed buffer pickers expose only authorized data, support individually publishing a buffer, and preserve content and other clients' UI. Depends on 06.22/06.35/06.39/06.40; G06.7/G06.8 verify complete scope and presentation behavior.
  7. Complete [06.63](doc/BUFFER-MANAGEMENT.md#operations) in this actual picker: edit/commit/cancel, rename, load/save, append, search/preview, creation/name/size and reverse sorts, stable-ID tags, selected/tagged paste/delete and manual reorder. Keep sorting/highlights private while publishing real payload/name/manual-collection changes through 06.39. A generic update command does not establish an editor UI, and full selected-engine integration follows through 08.31/08.37 before G08 closes.


<a id="todo-06-38"></a>

- [x] **06.38 — Integrate surface input, focus, stale actions, and disconnect cleanup**


<!-- task: {"requires": ["G05", "06.33", "06.34", "06.35"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Prefix routing](doc/PREFIX-ROUTING.md); [E-28](doc/EPICS.md#e-28); [E-29](doc/EPICS.md#e-29).
  2. Extend 06.33 with surface/invocation-aware input ownership, captured origin/return view and focus revisions where applicable, and explicit destination commands. Viewless semantic surfaces address their invocation; view/application effects require a bound destination. Define surface focus independently from subscription existence and each view's focused workspace chain.
  3. Implement accept/cancel/error transitions, rapid typeahead, duplicate or delayed results, client/surface/view closure, target deletion, and model changes without double-delivery or forwarding picker input into an application.
  4. Restore prior focus only if the invocation still owns the relevant state; a newer user choice wins. Bound action/preview work and cancel/release only owned resources, preserving other active surfaces and session subscriptions.
  5. Expose lifecycle events to ordinary clients/plugins and declare ephemeral versus saveable preference metadata; after reconnect, create fresh invocation/subscription IDs instead of replaying old pending actions.
  6. **Done when:** focused surface-protocol participants exercise complete input/lifetime transitions over 06.34/06.35. Real switcher/buffer providers plug into this facility through 06.36/06.37; full Vim/fuzzback/easy-motion intersections rerun at G08 and durable exclusions at G09.

<a id="todo-06-39"></a>

- [x] **06.39 — Implement common-by-default and client-private buffer services**


<!-- task: {"requires": ["G05", "06.07", "06.22"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [E-30](doc/EPICS.md#e-30); [R-30](doc/REQUIREMENTS.md#r-30); [Q-18](doc/OPEN-QUESTIONS.md#q-18); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Extend the real server-managed buffer store and public operations from 06.22 with explicit common/private scope, logical owner, identity/name/version, payload lifetime, and an inspectable per-client private-creation setting that defaults to false.
  3. Create server-wide common buffers normally and logical-client-private buffers when that client opts in. Changing the default affects future creation only; distinguish these multiplexer buffers from editor documents, canonical terminal source, and picker UI state.
  4. Apply scope checks consistently to list/filter/completion, ID lookup/fetch, updates/deletion, events/subscriptions, clipboard/paste, exported metadata, and command history/inspection carrying buffer payload or private metadata. Another ordinary client cannot obtain private data by guessing an ID or name.
  5. Implement fresh independent attachment and explicit logical-client resume of retained preferences/private buffers, plus remaining name lookup/conflict and connection-loss/rebind mechanics under Q-18, preserving common-data access and explicit private ownership. Native plugins retain trusted borrowed access; wire privacy is not a native sandbox.
  6. **Done when:** two real clients create/use common and private buffers through public services with the required default and visibility rules. 08.22 integrates Vim/register consumers, 09.24 implements durable owner semantics, and G06.8 verifies live behavior.
  7. Supply 06.63’s coherent payload replacement/append, rename, collection revision/manual-rank and default-selection services through this same scope-aware store. Preserve exact empty/NUL/binary data and stable identities; private drafts, transfer metadata, tags and history cannot bypass visibility. Manual order belongs to the actual collection, while presentation sort/filter and default-paste selection retain separate policies.


<a id="todo-06-40"></a>

- [x] **06.40 — Implement explicit publication of individual private buffers**


<!-- task: {"requires": ["G05", "06.39"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Native publication](doc/NATIVE-PLUGINS.md); [E-30](doc/EPICS.md#e-30); [S-30](doc/SCENARIOS.md#s-30).
  2. Implement an owner-authorized make-common command for one addressed private buffer, with expected revision and explicit name/conflict resolution. Preserve its stable identity, bytes, and references through the scope change; resolve naming conflicts without replacing an unrelated common buffer.
  3. Publish the selected buffer's common visibility and relevant events coherently. Other private buffers remain private, and cancel/conflict/failure leaves the prior scope intact without partial payload leakage.
  4. Handle already-common, deleted, modified, same-name, and repeated requests explicitly. Scope is not inferred from a picker's highlight, a default-mode toggle, or an unrelated common buffer with the same name.
  5. Expose the operation through CLI, semantic clients, and ordinary native services, registering the action consumed by the buffer picker in 06.37; keep application paste a separate explicit action targeting its intended view/provider.
  6. **Done when:** publishing exactly one buffer makes it usable by another client while every other private buffer remains inaccessible through all public buffer paths. Depends on 06.39 and normal publication; G06.8 supplies the full paired-client scenario.
  7. When 06.63’s manual ranks and edit drafts are present, publication coherently removes the selected buffer from its old private collection and assigns the declared common insertion rank without changing other collections or silently changing default-paste selection. Existing edit drafts must revalidate changed scope before committing, so a formerly private draft cannot accidentally publish its unfinished text.


<a id="todo-06-41"></a>

- [x] **06.41 — Deliver native application ownership and asynchronous completions**


<!-- task: {"requires": ["G05", "02.05", "02.11", "03.20", "04.15", "04.16", "04.17", "04.18", "06.18", "06.33", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [Native events](doc/NATIVE-EVENTS.md); [Architecture](doc/ARCHITECTURE.md); [E-03](doc/EPICS.md#e-03); [E-09](doc/EPICS.md#e-09); [E-19](doc/EPICS.md#e-19).
  2. Provide ordinary SDK facilities for plugin-owned application/model state, separate view instances, pane/provider presentation and lifetime. A native application can run as code in the server without a subprocess or PTY; external application clients/adapters retain a separately owned process and transport. Multiple views share the application model while owning their own geometry, navigation and input targets.
  3. Connect background work to explicit module/application/invocation owners, stable target IDs and revisions. Workers retain only owned data/snapshots across waits; the scheduler delivers results through fresh scoped access and normal publication. Specify which owner outlives a view and how completion is delivered when that view closes.
  4. Provide cancellation, stale-result rejection, error/partial/completed outcomes, bounded result queues and teardown/code-lifetime rules through the same static/dynamic facilities. Preserve causal attribution across 04.17 work; a worker finishing or a dispatch quantum yielding does not by itself prove the application's requested operation completed.
  5. Exercise an ordinary native model with two views and owned work completing after resize, newer edits, view closure, application removal and module failure. Keep slow I/O and waits outside borrowed state; use the public provider/input/status facilities without privileged first-party access.
  6. **Done when:** installed ordinary services can create, operate and close a native application and its independent views with correct completion ownership. Depends on 02.05/02.11, 03.20, 04.15–04.18 and 06.18/06.33. 06.44 is the first-party tree consumer; 07.12 demonstrates separate embedded application code, and G11.3 verifies external authoring.
  7. Any ordinary CLI/control integration consumes the usable production parser/dispatcher supplied through 06.49. It does not require final closure of 06.19's later feature-command inventory.
  8. Define host-managed memory admission across queued jobs, running retained inputs and completed results awaiting delivery, not only completion-queue length. Give shared pins and per-owner interests one accounting/lifetime authority, and preserve backpressure, cancellation and teardown while results are blocked. Providers declare bounded admitted work/result ownership; arbitrary trusted native allocations are not magically bounded by the host. Resolve the contract with 04.17/05.04/05.15 before freezing the application work API.
  9. Implement the lifetime allowance as an admitted job ownership record covering queued/running retained inputs and bounded result capacity until actual release. Reserve results before dispatch; oversized results use bounded streaming or explicitly owned spill. Coalesce obsolete refreshes before execution with separate consumer interests, separate CPU and blocking-I/O capacity in the existing scheduler, and distinguish cancellation of interest from submitted/acknowledged/uncertain external effects. A cancelled job remains charged while native work retains its data; check blocked results, one-of-many consumer closure and cancellation after external submission without retrying the effect.
  10. Own real process/job and completion lifetimes used by 06.65 output/input pipes, 06.66 asynchronous/conditional command jobs, 06.67 lock actions, 06.68 command popups and 06.70 format jobs. These consumers reuse admitted work, cancellation and stale-result validation; none installs a second shell executor or waits inside live mutation borrows.


<a id="todo-06-42"></a>

- [x] **06.42 — Compose structured status at every hierarchy level**


<!-- task: {"requires": ["G05", "05.09", "05.10", "05.11", "06.41", "06.49"], "after": [], "priority": 60, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [Themes](doc/THEMES-AND-WORKFLOWS.md); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10); [E-12](doc/EPICS.md#e-12); [E-23](doc/EPICS.md#e-23).
  2. Define structured, composable status content and ordinary contribution facilities for workspace, session, window and pane levels. Preserve stable contribution/owner identities, text/style roles, composition order and declared actions; status is not an opaque global format string or terminal-source bytes.
  3. Keep placement, visibility, geometry and interaction presentation view-local while permitting shared model-derived status contributions. Support nested and repeated occurrences, different client presentations, expanded and collapsed nodes, and theme inheritance without a fixed hierarchy-depth limit.
  4. Reuse source/annotation and surface composition where their contracts apply, preserving source/status provenance, precise hit mapping and explicit action targets. Implement bounded contribution lifetime, removal, stale asynchronous results and partial/unavailable provider state.
  5. Evaluate and render only visible or otherwise explicitly requested changed status content. Reuse clean contributions and unaffected layouts; hidden updates may mark dependencies dirty without eagerly composing every descendant. Demonstrate that rendering overhead does not dominate a short representative nested scene with a few active levels and a deeper structural fixture.
  6. **Done when:** terminal and semantic clients consume structured status at all four levels with independent presentation, accurate actions and measured lazy invalidation. Depends on 05.09–05.11 and 06.18/06.41; 06.32 consumes the status contract and G06.5/G06.7 exercise live behavior and G07.2 adds final theme policies.
  7. Before freezing structured-node APIs, define ownership and revision invalidation of retained hidden-branch summaries and distinguish geometry-independent summary data from view-width-dependent extents. Permit lazy/estimated extents where the interaction contract allows them; demand exact work only for actual consumers, with clear corrections when resolved. Do not require eagerly walking every hidden descendant merely to answer an unused size query. Coordinate bounds and invalidation with 05.15; preserve independent view geometry and correct hit testing.
  8. Select a small retained-node representation containing text-range references, arrangement/style and explicit action identities. Coalesce descendant changes before updating ancestor summaries, separating geometry-independent counts from width-dependent extents. Use cheap default row extents; variable-height content declares revisioned exact or estimated extents, preserving node/source viewport anchors when corrected. Exact hit geometry is required before coordinate actions. This is a compositor vocabulary with demanded layout, not an unrestricted intrinsic-size query that renders every hidden descendant.
  9. 06.60 supplies the source-derived default fields and top bar placement policy; 06.61 supplies fixed/scheduled/gradual theme roles. Expose 06.58 metadata as explicit revisioned status dependencies with producer/freshness provenance, without copying it into canonical terminal text or repeatedly polling unchanged values. 11.17’s external Git provider consumes this usable status service later and is not a prerequisite for its implementation.
  10. Use [06.93 configured visual captures](doc/VISUAL-PARITY.md) during this implementation to verify newly delivered status geometry, clipping, contribution updates and independent occurrences through real attached output. Keep missing source palette/default fields explicitly assigned to 06.60; the complete appearance and later Group 07 policy matrix are not prerequisites for the status foundation.


<a id="todo-06-43"></a>

- [x] **06.43 — Implement view-local hierarchy collapse and expansion**


<!-- task: {"requires": ["G05", "03.17", "06.33", "06.42"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11).
  2. Register collapse, expand and inspection operations for addressed workspace/session/window/pane occurrences, exposing a compact structured status presentation through 06.42. Keep state in the view/occurrence; collapsing one appearance cannot collapse another view of the same content.
  3. Preserve actual containment, live producers, retained content and reusable local navigation/layout state while descendants are hidden. Define focus/Prefix/input reconciliation and deliberate navigation into or expansion of collapsed nodes without silently routing stale input to a different object.
  4. Integrate lazy layout/damage, resize, repeated references, named interior entry, moves/deletion and restoration of an expanded view. Only visible or explicitly requested presentation is composed; collapse is not a process lifetime or terminal producer sizing decision outside 05.07's explicit eligibility policy.
  5. **Done when:** ordinary terminal and non-TUI clients collapse and expand nested occurrences independently, see correct status and regain the declared local state without resource churn. Depends on 03's existing layout/navigation services, 06.42 and 06.33; 06.32 consumes the collapse contract and G06.7 supplies paired-client evidence. 09.23 owns any selected durable preference schema.

<a id="todo-06-44"></a>

- [ ] **06.44 — Ship an ordinary hierarchy-tree application**


<!-- task: {"requires": ["G05", "06.33", "06.35", "06.41", "06.42", "06.43", "06.45"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Client surfaces](doc/CLIENT-SURFACES.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11); [E-19](doc/EPICS.md#e-19); [E-28](doc/EPICS.md#e-28).
  2. Implement the first-party tree as an ordinary native application/plugin over 06.41, using public hierarchy queries, status contributions and commands. Present actual homes and explicit references distinctly, with stable object/occurrence IDs, selection, expansion and actionable unavailable/exited/orphan states.
  3. Support pane/view and supported auxiliary-surface presentation through ordinary facilities, preserving each view's navigation, dimensions and input ownership. Keep tree browsing expansion distinct from 06.43's collapse of a target occurrence in another view; commands name their actual target and effect.
  4. Offer discovery/navigation and the declared structural actions through existing handlers, including 06.45 history inspection/undo where applicable. Validate selection and hierarchy revisions before actions; cancel stale background work and never infer targets from rendered labels or copied tree state.
  5. Use lazy visible-node/status updates with bounded subscriptions and cached results; large hidden subtrees do not force full-tree rerendering on each unrelated event. Package the plugin, bindings and configuration and make equivalent structured operations available to non-TUI clients.
  6. **Done when:** an installed user opens and operates independent tree views during live output, moves, collapse, undo and deletion through public APIs. Depends on 06.18/06.33/06.35/06.41–06.43, 06.45's usable history/undo service and the invoked structural commands; G06.5/G06.7 verify integration and G11.3 checks external parity.
  7. Use one display row per ordinary tree node by default, with explicitly expanded details and retained subtree counts for lazy scrolling/collapse. Variable-height presentations use 06.42's extent contract; resizing or correcting an estimate preserves the selected/node viewport anchor and cannot authorize an action against unresolved geometry. Check a changed visible branch without formatting unrelated hidden subtrees.
  8. Reuse the public tree presentation and safe generic branch traversal for [06.57's navigation visit tree](doc/NAVIGATION-HISTORY.md#history-model), with clearly identified history nodes, current visit, forward branches and bookmarks. Keep that history separate from the ownership tree and 06.45 structural undo: selecting a visit navigates, deletion contraction is not subtree pruning, and history has no inverse structural operations or lifecycle pins.

<a id="todo-06-45"></a>

- [ ] **06.45 — Implement branching structural undo and redo**


<!-- task: {"requires": ["G05", "05.18", "06.49", "06.87"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Containment](doc/CONTAINMENT-AND-VIEWS.md); [Publication](doc/NATIVE-PLUGINS.md); [E-04](doc/EPICS.md#e-04); [E-11](doc/EPICS.md#e-11).
  2. Record structural operations as a navigable branching undo tree with stable history identities, operation boundaries and explicit scope. Cover supported creation/removal, moves/membership, names/references and structural layout changes through their real handlers; distinguish shared structure from view-local edits and from provider text undo in 08.26.
  3. Implement undo, redo, branch selection, history inspection and bounded pruning with validation against current identities/revisions. Define how concurrent client/plugin edits and direct published structural writes enter or invalidate history; never silently overwrite a newer unrelated edit or reuse an ID for different content.
  4. Reattach removed resources from 05.18's orphan owner while they remain available, preserving resource/process identities and any output accumulated during grace. After expiry or process exit, report the real partial/unavailable outcome and require an explicit launch policy for reconstruction. Undo must not pretend to reverse external application effects, input bytes or elapsed work.
  5. Define retention and visible failure/conflict outcomes for branches, stale references, edited parents, moved subtrees and deadline races. Keep history metadata/payload pins bounded independently from live orphan resources. The persistence plugin serializes/deserializes the structural undo tree and retains it across planned executable replacement through 09.28; 09.25 reuses that same contribution format. Persisted history does not promise resurrection of terminated processes or reverse provider text edits.
  6. **Done when:** ordinary commands and a usable public history/undo service traverse competing history branches, remove/restore a running subtree within grace and handle expiry/conflicts without duplicate producers or corrupt homes. 06.44 consumes that completed service for the tree UI, and G06 verifies the combined presentation. Depends on Group 03 handlers, 05.18 and normal publication; G06.5/G06.6 use bounded real-process cases. 09.28 owns durable history/branch serialization and restore, with crash recovery distinguished from preserving live children across planned replacement.
  7. Register structural history controls through the usable production parser/dispatcher interface supplied by 06.49. These handlers contribute to 06.19's eventual full inventory; completing that aggregate parent is not a prerequisite for this service or its persistence consumer.
  8. Represent branch edges with affected-object identities, forward/inverse structural deltas and scoped revision preconditions, sharing large retained payloads. Introduce materialized structural bases when accumulated replay work warrants them, without copying live history per branch. An unrelated global revision advance alone must not reject an otherwise valid scoped undo. Keep branch retention independent of process escrow; verify unrelated-client edits, shared payload reclamation and unchanged promised grace deadlines.

<a id="todo-06-46"></a>

- [ ] **06.46 — Compile configuration and select reachable static plugins**


<!-- task: {"requires": ["G05", "02.12", "04.18", "06.16", "06.20", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Native plugins](doc/NATIVE-PLUGINS.md#static-and-dynamic); [Runtime configuration](doc/RUNTIME-AND-COMMANDS.md#configuration); [E-03](doc/EPICS.md#e-03); [E-19](doc/EPICS.md#e-19).
  2. Deliver a compiled native configuration path for the executable and ordinary static plugins, with reproducible inputs/build identity, source-located diagnostics and installed build/use instructions. Consume the same reviewed 06.31 default-binding declarations and explicit user overrides as runtime configuration; preserve the `PREFIX+s`/`PREFIX+S` distinction and provenance without loading local dotfiles at runtime. Reuse 06.16's typed settings and 06.20's standard inspection/live-change facility instead of a second configuration authority. This task owns integrating compiled declaration/build provenance, selected plugin closure, startup-only constraints and accurate rebuild requirements into those ordinary controls; neither foundation depends on this extension.
  3. Resolve explicitly selected configuration roots and their declared plugin/service/provider dependencies into the required static closure. Make configured plugin code and dependency edges visible to the build, exclude unreachable optional plugin implementations and diagnose missing or conflicting required dependencies. Linking and activation remain distinct; do not infer reachability from an unobserved runtime action or merely disable already-linked plugins.
  4. Preserve 04.18's static/hybrid parity, compiler-visible dispatch and coherent artifact identities. Define supported dynamic selection separately, including unavailable runtime choices in a reduced static-only build; compilation must not silently discard required feature declarations or conceal rebuild requirements.
  5. Build two focused configurations with a differing reachable plugin, inspect emitted catalogs/artifacts and optimized code/dependencies, and operate the required selected features after relocation. Check an external static plugin, invalid configuration and a transitive dependency; measure a short representative build/code-size result without prescribing a broad benchmark campaign.
  6. **Done when:** installed users can reproducibly compile a reviewable configuration into a functioning selected plugin build and inspect its effective configuration/catalog. Depends on 04.18, the usable 06.16/06.20 foundations and 02.12; G06.5 verifies the product path, 11.07/G11.3 external authoring, and 12.09/G12.5 the final distribution. Completed 04.18 evidence remains unchanged in scope.
  7. Register compiled configuration and provenance controls through 06.49's usable production parser/dispatcher and 06.20's standard UI foundation. Do not depend on full 06.19 closure, which includes these new handlers and the later shell/adoption families.
  8. Before freezing code generation, enumerate reachable command/provider factories, startup/default/template entrypoints, callback declarations and required serializers/migrations as well as bindings. Separate inspection/schema metadata from executable roots so listing a capability does not inherently keep its implementation alive. Preserve dynamically reachable and persisted-live-state requirements; inspect the chosen sealed build to verify actual elimination rather than infer it from configuration syntax. This planned-architecture decision refines the reachability proof without requiring a new compiler framework.
  9. Keep persistence contribution codecs independently linkable from store opening, autosave scheduling, journal queues and compaction workers. A replacement-enabled build roots the codecs/compatible owners needed by its live-state contract without activating continuous persistence; 09.29–09.31's required live-recovery path also roots its codecs and capture even when disk persistence is disabled. Only a reduced build explicitly excluding disk persistence, planned replacement and live recovery may eliminate those roots, and it cannot claim complete required product delivery. Descriptive inspection metadata must not implicitly root executable factories. Coordinate 09.25/09.28 destination preflight: missing active owners require compatible migration or rejection, while preserved opaque durable payloads have a distinct inspect/retain policy.
  10. Make configuration source, included editing engines, live configuration/binding mutators and live engine switching separate declared build choices. Root the selected engines, mapping expressions/native functions, context actions and contribution codecs that are actually executable; read-only metadata does not require omitted mutation handlers. 08.41 consumes these usable build/provenance services, with no reverse prerequisite to full Group 08. A custom compiled/static profile can exclude engines or mutators with accurate diagnostics; the normal distribution still ships Vim, Emacs, nano, runtime configuration and switching. Rich native functions use the existing Rust ahead-of-time plugin facilities; no new script compiler, JIT or hot unload is implied. Compile explicit context-kind/instance engine selections as well as the profile default, with shared per-engine definitions. A switching-disabled artifact can start with that mixed configuration, but live overrides/reload cannot bypass its engine-change restriction.
  11. Include 06.60’s installed theme/status defaults and 06.61’s selectable theme-policy plugins, palettes, scheduling/location-provider dependencies and contribution codecs in the actual configured closure. Fixed-only custom configurations must not incidentally require geolocation or solar computation; declared automatic policies remain reproducible and inspectable.


<a id="todo-06-47"></a>

- [ ] **06.47 — Launch applications from shell context and cooperating shells**


<!-- task: {"requires": ["G05", "04.14", "05.17", "06.33", "06.41", "06.49", "06.76", "06.78", "06.82"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Runtime launch](doc/RUNTIME-AND-COMMANDS.md#runtime); [Terminal semantics](doc/TERMINAL-AND-REFLOW.md); [E-08](doc/EPICS.md#e-08); [E-09](doc/EPICS.md#e-09); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19).
  2. Deliver direct application launch using the invoking shell's actual current working directory and exported environment, explicit arguments, target workspace/view and application kind. Define native embedded application, external application client and ordinary PTY launch selection without flattening arguments into ambiguous shell text or inferring live context from old transcript output.
  3. Package cooperating-shell integration for Bash, Zsh and fish that promotes an admitted new launch into the selected Plymux application/pane path. Preserve the declared foreground/background, completion/status, signal and return-to-prompt behavior with one owner for each input and launch effect. This initial path acquires context and cooperates before launching; it does not claim to adopt arbitrary already-running jobs.
  4. Survey other mainstream shells for concrete cooperation hooks, and implement/package additional mainstream integrations wherever suitable cooperation is demonstrated. Publish shipped, candidate and unsupported capabilities with their mechanisms and focused evidence; the survey alone does not deliver a shell with demonstrated suitable hooks. Keep aliases/functions/builtins, pipelines/redirections, nested shells, nonexported state and disabled integration explicit; unsupported semantics must not silently run a different command or lose the original shell's context.
  5. Bind promotion to trusted shell/invocation/resource identities, account for cancellation/retries exactly once, and handle vanished origins or failed application setup without duplicate launch or stolen terminal input. Integrate with 05.17 metadata where available while keeping this launch capability distinct from full shell-history recovery.
  6. **Done when:** installed Bash/Zsh/fish integrations, plus other surveyed mainstream shells with demonstrated suitable cooperation, launch real external content and an ordinary native application with current cwd/environment through both direct commands and cooperating-shell entry, with bounded signal/failure/retry cases. Depends on 04.14, 05.17, 06.33/06.41, public launch services and the usable production parser/dispatcher interface from 06.49; full 06.19 inventory completion is not a prerequisite; G06.5/G06.6 verify it. 06.48 separately owns already-running-job adoption.
  7. Extend the cooperating-shell capability handshake and packaged hooks for [06.55/06.56](doc/SHELL-INPUT.md): explicit keyboard-input classification and verified command-editor readiness/handoff, each with source/provenance and shell/resource/job/context freshness. Advertise per-shell supported and absent capabilities honestly; unsupported classification forwards by default and unsupported handoff retains the draft. Launch cooperation alone cannot establish that a foreground job accepts no keyboard input.

<a id="todo-06-48"></a>

- [ ] **06.48 — Deliver explicitly supported running-job adoption**


<!-- task: {"requires": ["G05", "06.47", "06.49"], "after": ["G09.6"], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [E-05](doc/EPICS.md#e-05); [E-08](doc/EPICS.md#e-08); [E-10](doc/EPICS.md#e-10).
  2. Investigate and select a concrete cooperating-shell and operating-system path for adoption of an already-running supported job, separately from 06.47's new launch. Record required process relationships, descriptor/PTY access, controlling terminal, session/process-group/job-control and wait/reaping authority before implementing the handoff.
  3. Implement the supported adoption transaction with unchanged process identity, explicit old/new owners, serialized input/output and a defined commit point. Account for buffered output, in-flight input, signals, stopped jobs, process exit and source-shell bookkeeping; one operation must not leave two writers/reapers or drop terminal ownership between them.
  4. Expose precise support and failure diagnostics for each selected shell/OS/job shape, including unsupported arbitrary jobs. Use rollback only where ownership can actually return, and retain actionable partial-state recovery otherwise. A PID lookup, a new launch recipe, a moved view or reconnecting an already-owned producer does not establish adoption of a previously unowned job.
  5. **Done when:** a reproducible supported real-job handoff works through ordinary controls with stable identity and correct terminal/lifecycle ownership, and bounded failure cases establish its limits. Deliver after 06.47 and the selected OS/cooperation proof; G06.6 and G12.5 verify only the declared supported path. If no sound supported path exists, retain the evidence and explicit unresolved requirement for owner resolution rather than closing this item with a blanket adoption claim.
  6. **Scheduling prerequisite:** begin this work after G09.6 and 06.47 under the installed-path priority sequence. This product-priority dependency lets installed application and persistence branches progress first; it is not a technical OS dependency on Group 09. Every preceding paragraph retains its full required scope. G06 remains pending until this and every other Group 06 implementation item are complete.
  7. Adoption controls use the production parser/dispatcher interface already supplied by 06.49. Full 06.19 command-inventory closure follows this feature's delivery, so it is not a prerequisite to adoption; the explicit G09.6/06.47 scheduling prerequisite remains unchanged.


<a id="todo-06-49"></a>

- [x] **06.49 — Deliver the first installed server and ordinary-client path**


<!-- task: {"requires": ["G05", "02.12", "06.01", "06.08", "06.16", "06.17"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [Roadmap](doc/ROADMAP.md); [E-03](doc/EPICS.md#e-03); [E-08](doc/EPICS.md#e-08); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11); [E-19](doc/EPICS.md#e-19).
  2. Prioritize a genuine installed vertical path immediately after G05, using 02.12's packaging, 03's production registries/structural handlers, 04's process/terminal facilities and 05's canonical provider. Resolve 06.01/06.08 protocol and selector decisions, and implement the necessary 06.16 typed startup defaults. Complete configuration, every registered command and later application conveniences are not prerequisites for this first usable path.
  3. Implement the minimum real listener, framing/version handshake, dispatcher, request/result/error correlation and bounded semantic/frame/input streams in the production modules owned by 06.17/06.18. Add executable startup, explicit empty-server/first-workspace/shell creation, readiness and orderly/failed-start cleanup through 06.23/06.24. Keep one scheduler and process/endpoint authority; no private demo server, alternate transport or synthetic provider may supply the result.
  4. Implement ordinary CLI operations to start/status/stop, explicitly create/inspect/select an outer workspace and a child workspace actually owned in one of its slots, open/close/detach/reconnect an addressed view, resize it, send input and invoke the existing structural move handler. Use 06.19's production parser/command registry and installed entrypoints; its remaining full inventory stays open. Deliver a minimal usable terminal command/detach binding and actionable target/launch/connection feedback through the same public input/command/presentation services later extended by 06.30–06.33.
  5. Install and operate the ordinary terminal client and an independently usable non-TUI client through 06.05/06.06/06.07/06.21's production paths. Show the same real terminal content inside the owned child workspace through two recursively realized nested views with distinct descendant geometry and navigation. View creation, resize, navigation, close and reconnect leave actual homes and resource identities unchanged; an explicit structural move changes the home while preserving its object/process identity. Retain ordered input, one ingestion path and physical terminal restoration. Detaching every client leaves the owned shell and output collection running; reconnect opens a view without duplicate launch.
  6. Record a short reproducible installed run from clean runtime/configuration directories outside the checkout: startup/create of outer and actually owned child workspaces, real input/output in the child, two nested views with different descendant widths/layout/navigation, one live child-subtree move, detach/reattach, failed launch and orderly stop. Inspect home edges and process/resource IDs before/after view-only changes and the explicit move; verify unchanged opposite-view navigation and independently reflowed real text. Check child/resource/endpoint ownership, terminal restoration, bounded frame/input queues and no duplicate effects. Record build/assets and representative input-to-visible-output/composition measurements to expose concrete early latency/copying problems; this is focused implementation evidence, not a broad conformance or platform campaign.
  7. **Done when:** a user runs this documented installed path through working ordinary CLI/terminal/non-TUI entrypoints with real content and shared production code that later tasks extend. This item owns completing the necessary implementation across those modules; it does not depend on completed 06.19/06.32/06.46/06.47/06.48 or all remaining scope in runtime/client parents. Keep unfinished parents open and identify the supplied contracts/evidence usable by Group 07/09.
  8. This implementation unblocks specified application/persistence consumers; it is not G06, a passed M-2 combined-delivery gate, or final capability acceptance. Full G06 still requires every Group 06 implementation item and its bounded gate evidence, including 06.48 after G09.6. Later full client/command/configuration and feature tasks retain their complete scope.

  9. The initial tiled client supplies the production path extended by 06.50/06.51; their complete inventory and exact pane-behavior contracts, floating panes in 06.52, and local rendering/sharing in 06.53/06.54 remain separate required work. Choose the process-facility boundary with 09.29's surviving-owner design in mind, but do not wait for completed crash recovery to deliver this installed path.
  10. Keep the supplied production registry/runtime/client services extensible by 06.63–06.71 without waiting for their final closure before delivering this early installed path. Those required full buffer and upstream-equivalent feature consumers retain explicit live implementations and their own focused evidence before full G06.


<a id="todo-06-50"></a>

- [x] **06.50 — Ship flat content discovery and a maintained single-pane interface**


<!-- task: {"requires": ["G05", "06.49"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary protocol](doc/CLIENT-PROTOCOL.md); [D-29](doc/DECISIONS.md#d-29); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11).
  2. Expose a bounded, revisioned inventory of accessible content resources through ordinary enumerate/query/subscribe services, with stable identities, actual homes, names, lifecycle and provider capabilities. Distinguish resources from copy/paste buffers; filter every access path by its declared visibility. Flat discovery neither reparents content nor creates a second ownership model.
  3. Deliver a maintained single-pane client or client mode with an ordinary server-managed resource selector. Display one resource, send input to its addressed view, switch to another and return while the original producer continues. Reuse shared discovery, picker, rendering and input services; no private protocol or separate feature engine.
  4. Integrate creation/deletion/rename updates, unavailable and exited resources, stable selection, cancel, stale targets and disconnect cleanup. Opening, hiding, switching or closing a view must not launch, move or destroy its resource implicitly.
  5. **Done when:** the installed interface browses real resources in different actual homes and switches between them with unchanged producer identities and ongoing output, including a bounded stale/deleted selection case. Extend 06.02/06.05/06.06/06.30's production owners after 06.49; implement the minimum ordinary selector/input contract needed here without waiting for unrelated full UI inventories. G06.5/G06.7 and G12.5 own integrated acceptance.

<a id="todo-06-51"></a>

- [x] **06.51 — Deliver the concrete tmux-style pane layout contract**


<!-- task: {"requires": ["G05", "03.16", "03.17", "06.49"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [D-29](doc/DECISIONS.md#d-29); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11).
  2. Ship a first-party interface/layout policy exposing sessions, windows and tiled panes within an implicit workspace. Use the ordinary structural and layout services; the UI may hide nesting levels while preserving actual homes, independent view geometry and interoperability with other plugins.
  3. Specify and implement exact expected split topology, integer dimension allocation/rounding, minimum sizes, borders, resize, pane ordering/swapping, zoom/restore and mouse targeting against the pinned tmux reference. Record concrete representative arrangements, operation sequences and deliberate differences required by independent views. This pane contract does not silently promise all tmux configuration or script compatibility.
  4. Adapt proven layout mechanisms where they fit; share geometry, focus, clipping, source mapping and input primitives with other layouts. Keep producer sizing at the leaf-provider boundary and distinguish splitting an existing view from launching new content.
  5. **Done when:** ordinary installed commands and bindings produce the declared arrangements and small-terminal outcomes over real content, with independent second-view layout/zoom and no duplicate producer. Depends on 03.16/03.17 and the usable tiled/input path in 06.49; this extends its initial presentation rather than delaying it. Focused reference cases protect the concrete contract; G06.5/G06.7 and G12.5 reuse them for installed acceptance.

<a id="todo-06-52"></a>

- [x] **06.52 — Ship independent floating-pane layouts and mouse interaction**


<!-- task: {"requires": ["G05", "06.49", "06.51"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Virtual text](doc/VIRTUAL-TEXT.md); [D-29](doc/DECISIONS.md#d-29); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10).
  2. Deliver an ordinary first-party floating layout plugin with move, resize, overlap, explicit z-order and focus-to-front. Keep stacking depth distinct from cell height, and supply discoverable keyboard/command equivalents to pointer operations. Two views may arrange the same content independently.
  3. Reuse shared surface composition, clipping, damage and input facilities. Handle obscured/exposed regions, borders, wide glyphs, drag ownership/cancellation and focus transitions; hit testing uses the displayed frame and topmost eligible occurrence, rejecting or explicitly remapping stale coordinates.
  4. Publish and save the meaningful view-local arrangement through ordinary profiles; persist it through 09.23's extensible profile contribution. Moving a pane presentation does not change actual containment, resource identity, canonical output or another view. Close-view and remove-content remain distinct commands.
  5. **Done when:** the installed tiled and floating interfaces operate the same real resources in two independent views, with working drag/resize/focus-to-front and correct repaint/input after overlap or cancellation. Depends on 06.51 and the concrete 06.04/06.33/06.38 input/lifecycle interfaces used; 06.53's local renderer is not a prerequisite. G06.7 verifies interaction and G09.5 verifies persisted profiles after this feature is available; G12.5 requires the complete path.

<a id="todo-06-53"></a>

- [x] **06.53 — Deliver reusable client rendering and coherent subscription changes**


<!-- task: {"requires": ["G05", "05.11", "06.49"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Client protocol](doc/CLIENT-PROTOCOL.md); [Client surfaces](doc/CLIENT-SURFACES.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Native plugins](doc/NATIVE-PLUGINS.md); [D-29](doc/DECISIONS.md#d-29); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19).
  2. Implement ordinary capability-negotiated subscriptions for canonical source, semantic structure, projected leaf surfaces and composed frames. Distinguish source from original terminal bytes and decorated output; expose supported combinations and explicit provider limitations. Support several simultaneous streams and changes while attached without duplicate ingestion or new content/view identities.
  3. Establish each replacement snapshot and revision/delta baseline coherently before retiring the old delivery, with bounded overlap, cancellation and failure outcomes. Preserve unrelated streams, view state and input/frame mappings; no lost updates, duplicate annotations or implicit replay of accepted input. A failed transition leaves an explicit usable old mode or resynchronization outcome.
  4. Factor reusable pure projection/composition components around immutable, versioned public inputs and explicit view parameters, and package them for clients through the ordinary SDK. Server services retain authoritative per-view model/interaction state. Physical output remains client-owned; provider-specific behavior can supply server-produced surfaces without requiring every native plugin or borrowed server pointer in a remote client.
  5. Ship a client path demonstrating local presentation through that shared code and ordinary semantic/surface data as well as server-composed delivery. Extend 06.50's single-pane mode or another maintained client; a library with no working consumer does not close this task. Preserve source/annotation provenance, geometry, focus and rendering capability differences across the supported modes.
  6. **Done when:** an installed client changes supported modes while real output continues, obtains coherent equivalent source/presentation semantics, and recovers from a bounded interrupted transition without disturbing another subscription. Depends on 06.49, 05.11 and the concrete 06.01–06.04/06.18 interfaces extended here; 11.07 packages the final reusable SDK. G06.2/G06.3 and G12.5 own combined evidence. Automatic computation migration and client-side execution of arbitrary native providers are not required.
  7. Carry 08.33 review-document and effective-text revisions/provenance alongside explicit original-raw subscriptions. 08.36 raw/effective switching selects data from the same admitted basis before the normal virtual-text/render pipeline, with coherent representation stamps and stale-action rejection. A client-rendered effective document must not be reported as unchanged canonical producer bytes; the Group 08 integration owns these actual consumers once their live providers exist.
  8. Keep the reusable client library and revisioned data contracts consumable by the later [native application clients](doc/NATIVE-CLIENTS.md#platform-shells) and SSH transport. 12.12 selects the shared rendering implementation against actual requirements, while platform shells retain native event/window/accessibility integration; completing those late clients is not a prerequisite to this Group 06 library and ordinary-client proof.

<a id="todo-06-54"></a>

- [x] **06.54 — Share compatible render work with bounded copy and retention costs**


<!-- task: {"requires": ["G05", "05.15", "06.49", "06.53"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Architecture](doc/ARCHITECTURE.md#performance-work-boundaries); [Client protocol](doc/CLIENT-PROTOCOL.md); [Virtual text](doc/VIRTUAL-TEXT.md); [D-29](doc/DECISIONS.md#d-29); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10).
  2. Extend production projection/composition delivery to share immutable source-derived, leaf and composite results when their declared dependencies match. Account for source/contribution versions, geometry, scroll, style, provider capabilities and local contributions. Share compatible leaf work between differing composites; keep view identities, private interaction state and occurrence-specific hit maps separate even when painted data is reusable.
  3. Retain demanded unchanged results and invalidate affected work. Compose from compact retained runs/surfaces where appropriate; do not require a full raster for every intermediate pane, a full source copy per view, or mandatory rematerialization between stages. Reuse suitable buffers and measure copied/encoded bytes as well as retained source and mapping interests.
  4. Integrate 05.15 and 06.03/06.18's aggregate admission, cache/pin accounting, slow-subscriber policy and release of superseded frames. Joining, diverging, hiding or disconnecting a consumer cannot merge view authority, expose private data, discard authoritative source or leave unbounded caches. A changed arrangement need not immediately discard otherwise reusable leaf results.
  5. **Done when:** focused production cases show reuse for compatible consumers, isolation when one view changes selection/geometry/annotations, bounded release under pressure and no unnecessary work for an undemanded frame. Depends on 05.15, 06.49 and the delivery contracts used by 06.53; integrate with its public renderer components without introducing a second compositor. G06.3 uses short representative copy/work/latency measurements and G12 reuses valid evidence. A strict one-client/two-client migration rule, mandatory zero-copy/shared memory or a separate rendering relay is not a completion requirement.
  6. Include effective edit-document revision, admitted source cut and raw/effective representation in dependency identities when 08.33–08.36 consume shared rendering. Two views may share immutable bases or eligible derived work while keeping edits, cuts, annotations and modes appropriately scoped; toggling or shared edit publication cannot reuse a cache for the wrong data representation. Verify this consumer intersection at G08 without reopening completed source/annotation component evidence.

<a id="todo-06-55"></a>

- [ ] **06.55 — Implement cooperative shell input classification and contextual routing**


<!-- task: {"requires": ["G05", "05.17", "06.30", "06.33", "06.47"], "after": [], "priority": 100, "unit": "shell-input"} -->
  1. **References:** [Classification](doc/SHELL-INPUT.md#classification); [Routing](doc/SHELL-INPUT.md#routing); [Input ownership](#todo-06-33); [E-10](doc/EPICS.md#e-10).
  2. Continuously track the trusted producer/pane tri-state classification (known keyboard-input, known no-keyboard-input, unknown) independently of Vim or other active UI. Bind reports to the shell/resource epoch, foreground execution context and process-launch generation, with provenance and phase validity/expiry. Revoke reports when the effective reader changes; wrappers, pipelines, nested shells and later-reading programs remain unknown unless the actual foreground phase is covered. Printed output cannot establish classification; absent, stale, disabled, conflicting or ambiguous information is unknown.
  3. Maintain each view's active ordinary behavior (forward to the current tool or edit its pending draft), provenance (classification default or manual choice), and process-launch generation separately from that shared classification. A new process generation initializes every affected view from the current default: known input and unknown forward; known no-input drafts. This reset replaces earlier manual choices even while review Vim or a prompt owns input. Busy state, output volume, terminal flags and basenames cannot choose a classification. Verified prompt-ready shell input uses its ordinary editor; pending drafts still require the separate explicit handoff.
  4. Ship visible per-view automatic/forward/draft controls. A user toggle changes only that view's active behavior and marks it manual for the current process generation; sibling views of the same pane remain independent. Default-following views refine their active behavior as classification changes or expires, while a manual choice survives same-process report changes/expiry until the next process launch or explicit return to automatic. Serialize these updates with input admission using a sequence cut; accepted paste destinations remain intact and stale pending key sequences cannot replay. Review/prompt owners mask the base behavior while it updates; ordinary exit restores the current active behavior without recomputing from classification. A draft editor selected by that behavior, including its modal state, cannot block a new-process reset or default-following change; retain its data without flushing it, and keep process interrupt controls reachable.
  5. **Done when:** installed cooperating-shell paths and disabled-hook paths exercise all three shared classifications, independent per-view manual/default behavior, same-process report expiry, new-process resets even under a temporary interaction, and stale reports through ordinary controls. Depends on usable 05.17, 06.30/06.33/06.47 and runtime provider input, not Group 08 or 06.48. Implement jointly with 06.56: final three-outcome routing uses its real draft editor, while that editor consumes this item's usable classification/input-cut service. Neither item's final checkbox is a prerequisite to implementing the other. Prepare focused routing/input-counter checks; G06.5/G06.6 share installed integration evidence.

<a id="todo-06-56"></a>

- [ ] **06.56 — Implement pending command drafts and verified shell handoff**


<!-- task: {"requires": ["G05", "05.17", "06.30", "06.33", "06.47"], "after": [], "priority": 100, "unit": "shell-input"} -->
  1. **References:** [Pending command handoff](doc/SHELL-INPUT.md#handoff); [Routing](doc/SHELL-INPUT.md#routing); [Interactive input](#todo-06-33); [E-10](doc/EPICS.md#e-10).
  2. Implement a real pending-command editor and revisioned draft data outside the PTY, independently owned by the initiating logical client/view context and bound to its intended shell. Group 06 supplies usable editing and shared revision/input services; 08.31–08.41 must integrate the inherited profile engine or an explicit kind/instance override, with shared per-engine mapping definitions as in every other Plymux editor before G08 closes. Vim starts command editing in Insert and retains its complete modes; Emacs/nano enter text using their own semantics. Draft, captured-review and command-prompt data/cursor/undo remain separate while sharing real editing services. This required later integration does not make full G06 depend on full G08.
  3. Use 06.55's active per-view behavior to direct ordinary typing into this editor. Preserve entered text and resume state on failed handoff, disconnect, original-view loss or destination changes; draft data is not a pending PTY-input queue. New-process reset, or a classification refinement in a default-following view, can redirect future typing without flushing or discarding the draft. Its Insert/Normal or other editing mode is not a manual routing override. A manual forward/draft toggle persists for the current process until an explicit reset or new launch, and temporary review/prompt exit restores the active behavior without recomputing it. A changed shell/job never implicitly retargets already captured draft data or pending effects.
  4. Handoff only to a verified ready cooperating shell command editor with fresh shell/resource/job/context and prompt/editor-generation identity. Use the cooperative editor operation with stable transfer ID and draft revision, preserving multiline/quoted/control text as editor data rather than injecting unverified PTY keystrokes. Arbitrate competing clients through one explicit shell-editor claim. Populate that editor unsubmitted by default; execution requires a separate explicit user action. Define acknowledgment/revision and partial/uncertain outcomes so retry cannot duplicate inserted text or execute a command, and retain a recoverable draft when readiness, capability, acknowledgment or destination is unavailable.
  5. Expose ordinary explicit handoff, retarget/discard and conflict/recovery controls, preserving unrelated existing shell-editor text through a declared merge/replace decision instead of silent overwrite. Interrupt controls stay reachable during draft editing. Never auto-submit when a job finishes, a prompt appears or the connection returns.
  6. **Done when:** an installed user drafts during a positively classified noninteractive job, keeps interruption available, and transfers the draft unsubmitted to the verified shell editor; interactive/unknown defaults and explicit overrides work. Cover job-switch races, two-client prompt claims, unsupported handoff, existing editor text, failure/reconnect and uncertain acknowledgment with focused checks, then reuse at G06.5/G06.6. Implement jointly with 06.55, consuming its usable classification/input-cut service and usable 06.30/06.33/06.47, with the basic Group 06 service complete independently of full Group 08. Required editing-engine integration is owned by 08.31–08.41 and checked before G08 closes. Neither 06.55's completed checkbox nor this item's final closure is a prerequisite to implementing the other; finish their combined real routing/draft path before G06.
  7. Bound draft storage and expose size/admission failures without losing accepted text. Provide versioned recoverable draft-data contributions for 09.23 and package/restore consumers, with explicit logical ownership and destination provenance. Live editing and reconnect retention work before G09; ordinary durable publication/recovery is the later consumer's task, and never restores pending handoff/execution authority.

<a id="todo-06-57"></a>

- [ ] **06.57 — Implement branching navigation visit history**


<!-- task: {"requires": ["G05", "03.17", "06.30", "06.33", "06.44"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Visit history](doc/NAVIGATION-HISTORY.md#history-model); [Deletion and pruning](doc/NAVIGATION-HISTORY.md#deletion-and-pruning); [Persistence](doc/NAVIGATION-HISTORY.md#persistence); [Tree application](#todo-06-44); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11).
  2. Maintain a visit tree and current-history cursor per declared navigation context, separate from actual containment, 06.45 structural undo and other clients' navigation. A new navigation after going back creates a branch; back/forward and selecting an existing history node move the cursor without recording another visit. Preserve forward alternatives, stable visit/target and occurrence-intent identities, selected-future state and deterministic chronological branch ordering. Forward normally follows the most recently selected/used future, with explicit branch choice. Record successful deliberate location changes; previews, failed/canceled actions, output/resize and no-op focus do not manufacture visits.
  3. Expose ordinary back/forward, branch selection, visit-tree inspection and bookmark operations through commands, bindings and 06.44's reusable tree presentation. Share safe generic branching/display mechanisms while keeping navigation records free of inverse structural operations and producer/resource lifecycle pins.
  4. Resolve visits by stable target identity across rename/move. When a pane target is deleted, remove/contract its affected visit nodes and reconnect surviving descendants in chronological order, with deterministic current-cursor fallback. Repairing the history cursor does not implicitly retarget an already displayed view of a deleted target. Distinguish this contraction from explicit pruning of a selected branch: deleting a target must not erase every later visit. A closed presentation can explicitly reopen a view of a still-live target; history navigation never recreates a producer or substitutes a same-named replacement.
  5. Implement bounded automatic retention plus explicit node-only and branch pruning, with visible bookmark/limit behavior and deterministic cursor fallback. Bookmarks retain navigation records under the declared bounds without pinning live processes; unavailable targets remain actionable or are contracted according to the documented lifecycle policy.
  6. Provide the versioned ordinary contribution consumed by 09.23 and 10.13/10.15: tree edges/order, current cursor, durable target references, bookmarks and retention preferences, with per-context ownership and clone/remap semantics. Restoration opens no old tree UI, replays no navigation command and creates no producer. G09 requires the usable contribution for its history round trip, not full G06.
  7. **Done when:** installed independent clients navigate a branch, go back/forward without visit inflation, rename/move/close/delete targets, contract an ancestor without losing later surviving visits, and use bookmarks and both pruning commands. Depends on usable 03.17 and 06.30/06.33/06.44 services; reuse generic tree display without a dependency on full Group 08. Focused cases establish the live feature, G06.5/G06.7 integrate it, and G09.5/G10.5 verify persistence/package consumers.

<a id="todo-06-58"></a>

- [ ] **06.58 — Implement scoped entity metadata and ordinary commands**


<!-- task: {"requires": ["G05", "06.16", "06.20", "06.49"], "after": [], "priority": 100, "unit": "entity-metadata"} -->
  1. **References:** [Entity metadata scopes](doc/ENTITY-METADATA.md#scopes); [Publication and freshness](doc/ENTITY-METADATA.md#updates); [Command contract](doc/ENTITY-METADATA.md#commands); [Native plugins](doc/NATIVE-PLUGINS.md); [E-04](doc/EPICS.md#e-04); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19); [E-23](doc/EPICS.md#e-23).
  2. Deliver namespaced key-value data on the selected server's global scope and on workspace, session, window and pane entities. Use stable typed identities and actual ownership, distinguishing a shared entity from its view occurrences and client-local configuration. A scope kind and entity identity are separate concepts; never infer a target from a mutable display index, overloaded string or ambient focused client. Names/path selectors resolve with explicit stale/ambiguous outcomes before mutation.
  3. Implement ordinary set/get/unset/list/watch operations through the shared command registry and actual native state/publication facilities. Select and document one coherent server-selector, target-selector and key/value grammar for one-shot CLI and persistent clients. Values preserve case, spaces, Unicode and literal special characters; distinguish absent, empty and invalid values and any explicitly supported typed encoding. Do not evaluate values as shell commands or terminal controls, and do not introduce a shadow reflection/serialization authority for native callers.
  4. Publish coherent revisioned per-entity updates, supporting an atomic related-key batch and conditional writes against the relevant metadata/context revision. Readers and status providers see committed results. Expose conflict, deleted-target, denied and unavailable outcomes; resource identity plus process/cwd generation guards must let 11.17 reject late Git results before publication. Model inheritance or theme fallback is an explicit consumer policy, not implicit cross-entity metadata copying.
  5. Define registered/reserved namespaces, normal read/write access, bounded key/value sizes, per-entity/producer retention and watcher admission, set/unset and entity-deletion cleanup, and transient producer ownership/expiry. Distinguish stored user/plugin metadata from expiring daemon results. Ordinary protocol clients receive the same authorized values/results as native callers; a key cannot mutate core identity/ownership or become private first-party state.
  6. Classify supported persistent metadata and transient leases, connection/watch IDs, cached Git results and pending conditional writes in the ordinary contribution contract. 09.14 and 10.01 consume those declarations later; no live metadata completion or Group 06 gate waits for disk persistence. Restore can retain declared data but cannot revive a producer lease, authority to write or a stale result as freshly computed.
  7. **Done when:** installed one-shot and persistent ordinary clients address every supported scope, preserve literal values, observe coherent updates and explicit conflicts/deletion, and a native external caller uses the same state/service without private hooks. Depends on usable Group 03 identities/publication, 06.16/06.20 configuration declarations and 06.49's production command/transport foundation; 06.59 completes connection/watch behavior alongside this service. G06.2/G06.5 reuse focused cases, and 11.17 proves the real daemon consumer.

<a id="todo-06-59"></a>

- [ ] **06.59 — Deliver persistent nonvisual command and metadata connections**


<!-- task: {"requires": ["G05", "06.16", "06.20", "06.49", "06.76", "06.85"], "after": [], "priority": 100, "unit": "entity-metadata"} -->
  1. **References:** [Nonvisual connections](doc/ENTITY-METADATA.md#connections); [Commands](doc/ENTITY-METADATA.md#commands); [Client protocol](doc/CLIENT-PROTOCOL.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19); [E-29](doc/EPICS.md#e-29).
  2. Let an ordinary external process negotiate and retain a command/query/watch connection to an explicitly selected server without visual attachment, a view, terminal mode, PTY, frame subscription or interactive logical-client profile. A live connection supports repeated correlated commands and authorized semantic/metadata watches; connecting or inspecting alone must not create visual resources or producers.
  3. Reuse 06.17/06.18 listener, access, codec, command registry and scheduling services. One-shot CLI and nonvisual persistent requests have matching target/value/effect semantics; no daemon-specific endpoint, first-party bypass or screen scraping is required. Document server restart/identity and normal denial/incompatibility/cancellation outcomes, independently of the later SSH adapter.
  4. Implement revisioned initial snapshots followed by updates, subscription cancellation, bounded producer/subscriber queues and a declared overflow/resync policy. Coalesce derived latest-value status only where its stream contract allows it; never silently drop committed effects. A stalled daemon/watcher cannot pin unbounded history or delay unrelated visual input/output. Do not close and reopen the endpoint for every update on the retained path.
  5. On disconnect/reconnect, release transient connection/watch ownership, obtain a fresh baseline and revalidate stable targets, context generations and producer authority. Reconcile an uncertain write acknowledgment using request/revision semantics rather than blindly replaying effects or reviving an expired lease. Preserve unrelated viewers and expose partial/unavailable service state.
  6. **Done when:** an installed public nonvisual client issues several metadata/ordinary commands and watches changes over one real connection while two visual clients continue independently; a bounded slow/disconnect/reconnect case recovers coherently and creates no view or PTY. Implement with usable 06.18/06.49 services and 06.58, with neither item's final checkbox a prerequisite to implementing the other. G06.2/G06.5 own integrated evidence; 11.07 publishes the reusable client example and 11.17 consumes it.

<a id="todo-06-60"></a>

- [x] **06.60 — Ship dotfiles-derived default theming and status presentation**


<!-- task: {"requires": ["G05", "06.16", "06.20", "06.42", "06.49", "06.62"], "after": [], "priority": 60, "unit": null} -->
  1. **References:** [Default presentation](doc/THEMES-AND-WORKFLOWS.md#default-presentation); [Pinned source](doc/SOURCES.md#l-07); [Structured status](doc/PLUGIN-APPLICATIONS.md); [Client surfaces](doc/CLIENT-SURFACES.md); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10); [E-12](doc/EPICS.md#e-12); [E-23](doc/EPICS.md#e-23).
  2. Inspect the effective `~/dotfiles/tmux/` theme/status configuration and its layered includes, roles, palette values, styles, separators, active/inactive/alert states, ordering and status fields. Record source revision/path/line, native role/provider translation and any justified adaptation alongside 06.31's binding inventory. Ship reviewed native defaults and help without requiring the checkout, shell wrappers or an external status daemon at runtime.
  3. For the selected workspace-aware schema and drawing plugins, put each workspace's window-list bar at the top of its own presentation at every supported depth. The source's hidden outer tmux shim is not a rule to hide real outer workspaces in Plymux. Do not hard-code a two- or three-level hierarchy, infer ownership from bar placement or impose recursive workspace chrome on a schema that has no such model. Keep top placement a configurable default, with independent view overrides and usable clipping/collapse/direct-entry behavior.
  4. Reproduce the source's supported non-Git status contents using ordinary semantic/status providers: session identity/persistence marker, user/short host, window identity/selection, restoration and interaction/key-plane state, date/time and pane command/cwd as the effective source inventory establishes. Define missing/unsupported provider outcomes and widths/refresh needs. Exclude the external Git segment from default activation; a fresh install remains complete and responsive without that daemon or a repository. 11.17 separately demonstrates its optional configured status contribution end to end.
  5. Map the source palettes into configurable semantic roles and preserve theme provenance, explicit application colors and independent occurrences. Palette choice and decoration layout are separate controls. Use 06.42 lazy status composition and owned async providers, not per-frame external shell commands or duplicated terminal-only strings. Repaint only affected visible consumers and preserve correct input/hit targets after status geometry changes.
  6. **Done when:** an installed terminal client visibly follows the reviewed source theme/status inventory with top window-list bars at multiple real workspace depths, a deeper fixture with no fixed cap, independent customized views and useful missing-provider behavior; no source checkout or Git daemon is needed. Depends on usable Group 03 theme declarations and 06.16/06.20/06.42/06.49/06.62, not completed G07. 06.32 consumes this delivered default presentation and is not its prerequisite. Existing 07.04–07.06 complete the full property-wise/application theme intersections. G06.5/G06.7 establish the installed default; G07.2 reuses it with the final cascade.
  7. Express source-derived text attributes, decoration colors and cursor policies through [06.62’s shared style vocabulary](doc/TEXT-STYLES-AND-CURSORS.md#style-model), including combined bold/italic and independent underline styles/color where declared. Preserve explicit application styling and user overrides; a client’s fallback must not rewrite the shipped theme or shared source values.
  8. Use [06.93](doc/VISUAL-PARITY.md) to compare actual attached Plymux output with the pinned effective main/inner tmux configuration in both light and dark. Verify required status fields, colors/attributes, separators, pane/window focus, top placement and representative narrow/wide boundaries, saving cell/style/cursor differences and visual artifacts. Exercise split/focus/resize/zoom, applicable nested/direct-entry views and explicit adaptations such as the hidden outer shim. Resolve differences within this task's default-appearance scope; no blanket expected failure or masked status region closes it. Run focused comparisons as each path becomes usable and reuse them at G06, rather than waiting for Group 07 or final acceptance.
  9. Prioritize delivery within this task in this order: correct top window bars, bottom pane labels and their reserved rows; fixed light/dark palettes including pane backgrounds, active/inactive borders and selected windows; actual non-Git status contents; then width adaptation, deeper/direct-entry presentation and independent configured views. The first reviewable milestone is a familiar-looking main workspace in both palettes through split, focus, resize and zoom. That milestone does not close this task's wider source inventory or hierarchy/view obligations. Automatic transitions follow these static defaults under 06.61.
  10. Use [06.94's cumulative reference stages](doc/VISUAL-PARITY.md#incremental-reference) to close the simplest representative presentation first, then enable additional source-derived configuration in coherent groups. Keep each established passing stage and its exact native/reference configuration as a strict cell/style/cursor regression command while later unmatched stages remain explicitly diagnostic. The full configured reference remains the final default-appearance target; commenting out required fields or weakening comparisons cannot close this task.


<a id="todo-06-61"></a>

- [x] **06.61 — Ship fixed, scheduled and gradual first-party theme policies**


<!-- task: {"requires": ["G05", "06.16", "06.20", "06.42", "06.60"], "after": [], "priority": 70, "unit": null} -->
  1. **References:** [Theme-policy plugins](doc/THEMES-AND-WORKFLOWS.md#theme-policy-plugins); [Theme defaults](doc/THEMES-AND-WORKFLOWS.md#default-presentation); [Native plugins](doc/NATIVE-PLUGINS.md); [E-03](doc/EPICS.md#e-03); [E-12](doc/EPICS.md#e-12); [E-19](doc/EPICS.md#e-19).
  2. Ship three ordinary first-party theme plugins with usable configurations/examples: a constant configured theme; discrete light/dark selection at configured local clock times or local sunrise/sunset; and gradual light/dark palette transition from geolocation-derived solar timing. All use the public theme declarations, scheduling, settings and publication facilities and remain available to external authors under the same contracts. The fixed plugin provides the default source-derived theme from 06.60; users select the other policies explicitly.
  3. Make policy scope, palette endpoints, configured time/location source, timezone and override precedence inspectable. A remote client profile's local schedule must not silently use the server host's location or timezone; support explicit configuration and clearly identified client-provided data. Do not require automatic location discovery or a network service. Handle missing location, denied/unavailable providers, timezone/DST transitions, clock jumps, suspend/resume and polar no-sunrise/no-sunset cases with documented deterministic fallback and actionable state.
  4. Specify gradual interpolation and bounds for supported semantic color roles, cadence and transition windows while keeping explicit application colors intact unless the user requested their transformation. Preserve discrete properties and distinguish layout changes from paint-only updates. Evaluate timers and shared pure solar inputs only as demanded, coalesce bounded updates and reuse unchanged results; do not redraw an entire hidden hierarchy every timer tick.
  5. Integrate configuration changes, manual override and return to automatic policy, plugin disable/replacement and independent profiles/occurrences through ordinary controls. State whether a policy contributes an ownership declaration or a view/profile overlay. A change in one view cannot rewrite shared base declarations or another client's manual choice; use the same cascade and provenance as static themes.
  6. **Done when:** installed users select all three policies, inspect effective roles and sources, override/reconfigure them, and see correct status/pane colors under independent local/remote profile inputs. Focused deterministic time/location cases cover transitions and fallback without wall-clock waiting or an exhaustive geographic campaign. Depends on usable Group 03 theme declarations, 06.16/06.20/06.42 and 06.60's palette roles; complete this path without waiting for G07. G06.5/G06.7 reuse live policy evidence and G07.2 checks the later complete cascade/application intersections.
  7. Treat 06.62’s text attributes, underline color and cursor policy as ordinary scoped theme inputs. Gradual policy interpolates only supported color roles under the selected rule; discrete shape/attribute/visibility/blink choices retain explicit policy and provenance rather than becoming accidental color-interpolation results. Preserve focused-context cursor authority and other clients’ effective state.
  8. Reuse [configured visual comparison](doc/VISUAL-PARITY.md) for representative fixed, scheduled and intermediate gradual palette states using injected clock/location. Preserve source-derived role expectations and independent views; repeat only comparisons changed by the policy implementation, with later full cascade intersections retained at G07.


<a id="todo-06-62"></a>

- [x] **06.62 — Deliver terminal text styles and cursor presentation end to end**


<!-- task: {"requires": ["G05", "06.49", "06.53"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Required inventory](doc/TEXT-STYLES-AND-CURSORS.md#inventory); [Semantic style model](doc/TEXT-STYLES-AND-CURSORS.md#style-model); [Capabilities and fallback](doc/TEXT-STYLES-AND-CURSORS.md#capabilities); [Cursor ownership](doc/TEXT-STYLES-AND-CURSORS.md#cursor-ownership); [Lifecycle](doc/TEXT-STYLES-AND-CURSORS.md#lifecycle); [Delivery](doc/TEXT-STYLES-AND-CURSORS.md#delivery); [E-05](doc/EPICS.md#e-05); [E-08](doc/EPICS.md#e-08); [E-10](doc/EPICS.md#e-10); [E-12](doc/EPICS.md#e-12); [E-19](doc/EPICS.md#e-19).
  2. Build a complete pinned-tmux-compatible inventory of text attributes, combinations, color roles and cursor controls with explicit set/reset/default semantics. Include bold, faint/dim, italic and bold-italic combinations, reverse, blink, conceal, strike and overline as applicable to the reference, plus single/double/curly/dotted/dashed underline and independent underline color. Cover block, bar and underline cursor shape, blink/steady choice, color, visibility and default/reset. Distinguish retained semantic intent, supported reference behavior, client rendering support and declared fallbacks; omitted attributes cannot disappear behind a generic “SGR supported” claim.
  3. Implement the full semantic style and cursor descriptors in the ordinary public provider, annotation/theme, composed-frame and client contracts, preserving combinable attributes and explicit default/indexed/RGB color identities with provenance. Reuse actual producer/canonical rendition state rather than a second ANSI archive or shadow style authority. Preserve styles through source history, wrapping/reflow, grapheme/wide-cell mapping, clipping, semantic/source subscriptions and local/server composition; annotations and Plymux UI use the same vocabulary. Store declared durable styles and producer cursor state through the later 09.14/10.14 contribution owners rather than holding live delivery open for disk persistence.
  4. Carry style-bearing runs and complete revisioned cursor intent through 06.03/06.18 frame snapshots/deltas, resynchronization and 06.53 reusable rendering inputs. The current physical cursor position-only descriptor is a foundation to extend, not evidence of shape/color/blink delivery. Apply final output encoding using each presenting client's actual capabilities, with documented underline/font/cursor/color fallback and accurate diagnostics. A limited client never rewrites shared semantic style, changes another client's output profile or dynamically weakens the producer's stable TERM/interpretation contract.
  5. Determine each view's presented cursor from its current focused input owner and context: application forwarding, pending-command editor, Plymux prompt, pane review or another active editor. Retain background producer cursor updates as application state without letting them change the active prompt/editor cursor. Support configurable per-engine/context cursor policy for Vim, Emacs, nano and extensions without requiring a universal Vim mode enum; 08.32/08.37 complete their actual mode/engine intersections later. Independent views can select different cursor intents over one producer. Unfocused/clipped/hidden contexts do not claim the physical cursor; inactive markers are ordinary decorations, distinct from active input authority.
  6. Implement descriptor invalidation and exact output-state ownership through focus changes, theme/policy edits, screen switches, reset, view teardown, detach, startup failure, suspend/resume and reconnect. Preserve complete escape-sequence boundaries under fragmented/partial writes and superseded frames; cursor/attribute caches describe what actually reached the terminal, not only intended output. On supported cleanup paths restore the terminal's attributes and cursor visibility/shape/blink/color/default state according to the backend restoration contract. Do not replay input/effects or duplicate producer replies during style resynchronization.
  7. **Done when:** an installed ordinary terminal client visibly delivers the inventoried styles and cursor controls over real application content and ordinary UI/status/annotation contexts, while a semantic client reads their unreduced values. Focused cases cover attribute combinations and resets, underline styles/color, independent rich/limited client profiles, reflow/history, focus ownership with a background cursor-changing producer, and bounded partial-write/lifecycle cleanup. Inspect actual output/drawing and reference behavior rather than treating stored flags or a build as visible delivery. Depends on usable retained 04/05 rendition/producer foundations and 06.03/06.06/06.18/06.21/06.25/06.33 services supplied through 06.49; implement the necessary shared contracts together. G06.2/G06.5/G06.6 reuse its integrated evidence, G07/G08 add full feature intersections, and 12.12–12.14 add native GUI drawing late in required delivery. Full G08/G12 is not a prerequisite for Group 06 closure.

<a id="todo-06-63"></a>

- [ ] **06.63 — Deliver complete copy/paste buffer management**


<!-- task: {"requires": ["G05", "06.22", "06.33", "06.35", "06.37", "06.39", "06.40", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Buffer operations](doc/BUFFER-MANAGEMENT.md#operations); [Editing](doc/BUFFER-MANAGEMENT.md#editing); [Ordering](doc/BUFFER-MANAGEMENT.md#ordering); [Lifecycle](doc/BUFFER-MANAGEMENT.md#lifecycle); [Delivery](doc/BUFFER-MANAGEMENT.md#delivery); [Tmux parity](doc/TMUX-FEATURE-PARITY.md#delivery); [E-10](doc/EPICS.md#e-10); [E-13](doc/EPICS.md#e-13); [E-28](doc/EPICS.md#e-28); [E-30](doc/EPICS.md#e-30).
  2. Extend the same real store and ordinary commands supplied by 06.22/06.37/06.39/06.40 with complete create/list/show/fetch/replace/append/rename/edit/delete, load/save, sorting/search/preview, tagged batch paste/delete and manual reorder. Distinguish copy/paste payloads from live producer resources, captured review documents, editor registers and transient picker state. Every operation carries stable buffer/collection identity, scope, revision and explicit effect destination; exact command names and defaults belong to the shared command registry and reviewed upstream crosswalk.
  3. Implement a real independently owned edit draft over an addressed buffer revision, with ordinary open/reopen/inspect, undo, explicit commit/cancel/discard and save-as-new. Commit conditionally replaces the actual payload and publishes once; it never sends PTY input or mutates captured terminal history. Concurrent replace/append/edit/delete, rename/name reuse or private-to-common publication cannot silently overwrite newer data or leak unfinished private text. Retain dirty draft/base provenance and expose actionable conflict/recovery. Deliver usable basic draft editing in Group 06; 08.31/08.37–08.41 integrate full Vim/Emacs/nano, inherited context selection and shared per-engine mappings before G08 closes.
  4. Preserve exact payload bytes, including empty data, embedded NUL, non-UTF-8 and trailing newlines, through fetch/replace/append, file/stdin load, file/stdout save and supported paste. Text editing and escaped previews declare their representation/encoding capability; unsupported lossless editing retains exact byte access and never normalizes the original silently. File/path/stream endpoint context is explicit for local or remote clients, values are literal, failed loads do not partially publish, replacement saves preserve original files under the supported atomic-write contract, and append/stdout partial writes report actual outcomes without blind retry.
  5. Deliver creation-order, name and byte-size sorts with reverse order, deterministic tie-breaks, filter/search, preview and stable-ID tags. These are private picker presentation. Separately store collection-owned manual ranks: shared for common buffers and owner-scoped for each private collection. Move-before/after validates collection revisions and cannot silently transfer scope; combined views declare grouping. Default-paste selection follows its separately documented stable-target/recency policy and is unchanged by manual reorder, sorting, filtering or highlighting unless an explicit default-selection action or its declared lifecycle rule applies.
  6. Validate selected/tagged batch IDs, revisions, order and permissions before effects. Batch delete applies a coherent prevalidated store change; batch paste captures exact admitted payloads and separators into one bounded destination-bound input operation. Prevalidation failure sends nothing, partial/uncertain delivery never replays the whole batch, and requested delete-after-paste cannot remove a replacement or an unacknowledged delivery. Implement the pinned automatic/named distinction: implicit default paste selects the newest accessible automatic buffer, the automatic limit evicts the oldest automatic entries while preserving named ones, and rename converts an automatic buffer to named without changing identity/bytes. Explicit user default overrides remain separately identified; manual rank or presentation sorting never changes automatic eligibility, recency or eviction.
  7. Apply privacy to queries, previews, name edits, drafts, transfer endpoints, batch commands, reorders, histories and subscriptions. Bound payloads, transfers, drafts/bases and preview queues; perform file/application waits outside mutation borrows. Prepare versioned contributions for admitted buffer data, creation/default-selection metadata, manual ranks and recoverable edit drafts; 09.24/10.14/10.15 own real durable/package recovery without restoring tags, pending paste/delete/commit or file-write requests.
  8. **Done when:** installed CLI/TUI/non-TUI clients perform the complete management workflow on real common/private buffers, including two independent pickers, a conflicting edit, reorder versus sort/default selection, exact empty/NUL transfers, tagged actions and one failed file transfer/reconnect with recoverable data. Depends on usable 06.22/06.33/06.35/06.37/06.39/06.40 and 06.49 production interfaces; implement their extensions together without waiting for full G08 or aggregate 06.19 closure. G06.5/G06.7/G06.8 reuse focused integration cases, G08 adds complete engines and G09–G12 their owned consumers. A generic update handler or picker screenshot cannot close the task.
  9. Repair the [buffer foundation mismatches](doc/RESOURCE-LIMITS.md#buffer-transfer): metadata-only publication and replacing a large buffer with small text must not require encoding its old payload inline. Replace fixed 1-MiB native/16-MiB core total-transfer assumptions with coherent bounded read/write lifetimes and metadata-sized mutation receipts; support valid larger admitted buffers through the ordinary path. Preserve one buffer revision across multi-request reads or reject changed state explicitly. Named-buffer capacity follows actual resource policy, separately from selected automatic pruning. Verify large private-to-common publication, shrinking, concurrent range reads, exact complete bytes and cancellation without mixed revisions or data loss.
  10. Reuse the [third-audit shrinking repair](doc/RESOURCE-LIMITS.md#third-audit-repairs): replacement admission uses the new payload/result while preserving scope, exact binary bytes, revision and retained old snapshots. This does not complete large private-to-common publication, full chunked transfers, collection admission or the remaining editing workflows.

<a id="todo-06-64"></a>

- [ ] **06.64 — Close tmux user-feature parity through ordinary interfaces**


<!-- task: {"requires": ["G05", "06.01", "06.02", "06.03", "06.04", "06.05", "06.06", "06.07", "06.08", "06.09", "06.10", "06.11", "06.12", "06.13", "06.14", "06.15", "06.16", "06.17", "06.18", "06.19", "06.20", "06.21", "06.22", "06.23", "06.24", "06.25", "06.30", "06.31", "06.32", "06.33", "06.34", "06.35", "06.36", "06.37", "06.38", "06.39", "06.40", "06.41", "06.42", "06.43", "06.44", "06.45", "06.46", "06.47", "06.48", "06.49", "06.50", "06.51", "06.52", "06.53", "06.54", "06.55", "06.56", "06.57", "06.58", "06.59", "06.60", "06.61", "06.62", "06.63", "06.65", "06.66", "06.67", "06.68", "06.69", "06.70", "06.71", "06.72", "06.73", "06.74", "06.75", "06.76", "06.77", "06.78", "06.79", "06.80", "06.81", "06.82", "06.83", "06.84", "06.85", "06.86", "06.87"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Tmux feature crosswalk](doc/TMUX-FEATURE-PARITY.md); [Delivery classification](doc/TMUX-FEATURE-PARITY.md#delivery); [Machine-readable inventory](doc/tmux-features.json); [Capability ledger](doc/CAPABILITY-LEDGER.md); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19); [E-21](doc/EPICS.md#e-21).
  2. Maintain the source-pinned complete user-feature inventory and crosswalk begun under D-37, covering commands and variants, options, formats/hooks, key tables, choose modes and control-client behavior. Each entry records source provenance, user-visible outcome, native equivalent or accepted semantic departure, concrete feature task and capability row, and actual implementation/installed evidence when available. A missing earlier mention is not evidence of a deliberate replacement or permission to drop the capability.
  3. Close every Group 06-owned required behavior through real ordinary public services and installed controls, including 06.63 and 06.65–06.71 plus existing owned feature families. Give newly discovered implementation gaps a stable owning task before closing the affected group; do not hide unimplemented behavior under this umbrella, an inventory-only checkbox, a generic command dispatcher or a broad future audit. Source enumeration performed during planning does not satisfy this implementation item.
  4. Preserve accepted actual ownership, independent view/selection/geometry, configurable dotfiles defaults, pluggable editing, privacy and native/protocol boundaries when translating tmux behavior. An exact legacy command/key/format/wire spelling is a separate declared compatibility choice; a documented native equivalent must expose the corresponding useful capability. Record both the preserved workflow and any precise incompatibility with its accepted decision, rather than claiming parity from a similar screenshot or disabling an inconvenient case.
  5. Keep later Group 08 editing, Groups 09/10 recovery, Group 11 external SDK and Group 12 native/final acceptance rows explicitly owned and open in the crosswalk until their actual evidence exists. Their usable interface contracts guide Group 06 without making full G08/G12 a reverse prerequisite. 12.08/12.10 close final product-wide equivalence and remaining installed intersections; a completed Group 06 task is not complete all-group parity.
  6. **Done when:** the inventory is source-complete at its declared pin, every required Group 06 row has its actual native handler/invocation and focused installed behavior, and later rows retain concrete tasks, acceptance and honest stage. Reuse 01.12 and the owning G06 checks; new code gets focused defect/behavior checks and required gate intersections, not a duplicate exhaustive upstream campaign. Require working features before claiming this closure; continued inventory maintenance follows the corresponding owners through final G12.

<a id="todo-06-65"></a>

- [ ] **06.65 — Deliver pane capture, streaming and pipe workflows**


<!-- task: {"requires": ["G05", "06.22", "06.33", "06.41", "06.49", "06.77", "06.81", "06.73"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Tmux feature parity](doc/TMUX-FEATURE-PARITY.md#delivery); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [Buffer operations](doc/BUFFER-MANAGEMENT.md#operations); [E-08](doc/EPICS.md#e-08); [E-10](doc/EPICS.md#e-10); [E-23](doc/EPICS.md#e-23).
  2. Deliver the inventoried capture-pane equivalents through canonical/provider source services: explicit live/history/alternate representation, start/end and retained-range selection, wrapped-line joining/newline behavior, selected escaped/style-preserving output and raw versus decorated export. Carry source/revision/provenance and unsupported/unretained outcomes; capture to a buffer and capture to an output stream share the same selection logic without reconstructing source from rendered rows.
  3. Implement pane/resource output piping to an explicitly launched job and supported input piping back through the ordinary input owner. Choose existing-only versus replacement/append/start/stop semantics with exact target/job identity and source-derived behavior. Pipe commands execute only as explicit configured/user actions, with argument/shell interpretation declared; pane output itself is data, not executable instruction.
  4. Keep source ingestion, stream delivery and pipe process ownership separate. Define buffering/backpressure, exit/EOF, target deletion/restart, source generation changes, detach/reconnect and explicit stop/cancel. Prevent output-to-input feedback loops, duplicate launch/input, orphaned jobs and unbounded transcript pins; waits occur outside live mutation borrows. A view closing must not silently retarget a resource-bound pipe.
  5. **Done when:** installed ordinary clients capture the specified history/escape/wrap variants to buffers/stdout, stream continuing real output to a managed job and exercise the supported input-pipe path with explicit authorization, then handle bounded cancellation/EOF/stale target cases. Depends on usable 05 source/provider state, 06.18/06.22/06.33/06.41 and 06.49; 06.63 integrates buffer destinations without a second store. G06.5/G06.6 reuse focused source/effect cases; later persistence remains with its actual consumers.
  6. Deliver complete finite capture/export against an identified retained source cut while the producer continues publishing, using bounded records/chunks and explicit lifetime/continuation. Current addressed source.export can read stable ranges and labelled tails remain useful; neither supplies a complete changing-source export by itself. Add presentation-record/region continuation through 06.73 rather than treating the current 256-KiB response maximum as the capture limit. Verify exact full output across updates, cancellation, retained-cut expiry/pressure and pin release; do not silently restart or combine unrelated revisions. See [capture findings](doc/RESOURCE-LIMITS.md#capture-export).


<a id="todo-06-66"></a>

- [ ] **06.66 — Deliver command sequencing, asynchronous jobs and synchronization**


<!-- task: {"requires": ["G05", "06.33", "06.41", "06.49", "06.86"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Tmux feature parity](doc/TMUX-FEATURE-PARITY.md#delivery); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-03](doc/EPICS.md#e-03); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19).
  2. Deliver native equivalents of command sequences, conditional commands and asynchronous run-shell/if-shell jobs, with explicit command versus shell argument boundaries, source context, result/error status and queue continuation policy. A caller can choose the documented wait/background behavior and observe completion without blocking unrelated clients; one queue preserves its declared ordering and conditional result dependencies.
  3. Deliver user-facing hook command-array inspect/set/unset/run controls and actual automatic triggers through ordinary configuration/commands. Preserve source-scoped context, indexed command order, queue insertion/timing, before/after behavior, errors and cancellation; manual invocation and triggered invocation use the same declared semantics. Native callback registration in 04.15–04.17 alone does not implement these user hook workflows. Implement public named wait/signal and lock/unlock synchronization services corresponding to wait-for workflows. Define server/channel identity, held ownership, waiter order, cancellation, unlock/error and disappearance behavior. Synchronization waits own bounded runtime records, never live Rust mutation borrows or an accidentally held engine-global lock; asynchronous callbacks reacquire valid scoped state.
  4. Integrate jobs with 06.41 scheduling/process lifetime, the ordinary command registry, per-request cancellation and exactly-once effect accounting. Capture immutable inputs before external waits; stale callbacks, reconnect or uncertain acknowledgment cannot rerun a launched command or apply a completion to a replacement target. Provide bounded output/results, failure and cleanup, including shell/format job consumers in 06.70.
  5. **Done when:** installed command users sequence dependent and background operations, inspect/set/run ordered user hooks, branch on actual command/job outcomes and coordinate wait/signal/lock/unlock across two clients while normal output/input continues. Focused cases cover error, cancel, stale target, wakeup race and dropped requester without duplicate effects or leaked waiters. Depends on usable 06.18/06.33/06.41/06.49 services, not completed aggregate 06.19 or Group 11 templates. G06.5/G06.6 reuse these bounded cases; 11.12 consumes the same real executor.
  6. Long command sequences, jobs and their complete results obey [resource-limit semantics](doc/RESOURCE-LIMITS.md): finite per-turn work, queue capacity and response size do not cap total sequence/result size. Preserve ordered effects and explicit continuation/cancellation; 06.78 supplies complete OS-admissible launch inputs. Actual caller deadlines and resource rejection report accepted/delivered work without silent truncation or effect replay.


<a id="todo-06-67"></a>

- [ ] **06.67 — Deliver client access, locking and activity policies**


<!-- task: {"requires": ["G05", "06.16", "06.17", "06.25", "06.33", "06.41", "06.42", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Tmux feature parity](doc/TMUX-FEATURE-PARITY.md#delivery); [Client protocol](doc/CLIENT-PROTOCOL.md); [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [Client surfaces](doc/CLIENT-SURFACES.md); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19).
  2. Extend the existing authenticated endpoint/connection grants and ordinary dispatcher with user-facing policy inspection/change controls. Reuse 06.17/06.18 admission and current identity/scope checks; this task does not establish another client class, authentication system or command path. Distinguish shared data/application effects from authorized private presentation: read-only access may still navigate, resize and interact with the caller’s own views/auxiliary invocations, while denying shared mutations, producer input and launches. Capability negotiation is service availability, not permission. Preserve scoped buffer/data visibility and the trusted native-plugin boundary. [Policy and observation extensions](doc/CLIENT-PROTOCOL.md#policy-and-observation-extensions) owns these distinctions.
  3. Implement client/session/server lock and idle policies through those same services, with explicit affected logical clients, physical connections, views or interaction contexts and an inspectable unlock authority. Session/server controls select or govern a declared set of client/view contexts; they do not create a session-global focus/input owner. Define whether a lock suspends interaction, suppresses presentation or also changes read grants: hiding a widget alone does not revoke source access, and a client-local interaction lock does not revoke another authorized viewer’s data access. Preserve producers, independent lock records, current access checks and terminal restoration; reconnect/retarget/new contexts must follow the declared policy without bypassing it. External unlock commands use the ordinary managed runtime with visible failure/recovery and bounded lifetime.
  4. Extend provider event subscriptions and status services with configurable activity, silence and bell reactions. Observe the shared producer once where appropriate, while subscriptions, timers, suppression/reset and visible actions follow the addressed client/view policy, including hidden/no-client cases. Intentional delivery to two interested clients is not a duplicate effect; repeated occurrences must follow their declared aggregation policy. Bind timers and async results to current resource/subscription generations and clean them up on removal or policy changes.
  5. **Done when:** installed clients inspect/change supported access, demonstrate read-only enforcement, lock/unlock each declared scope and idle policy, and observe activity/silence/bell behavior under independent view choices and a bounded stale/disconnect case. Depends on usable 06.16/06.17/06.18/06.21/06.25/06.33/06.41/06.42 and 06.49; reuse concrete authentication/runtime foundations. G06.5/G06.6/G06.7 verify live behavior without delaying it for durable policy restoration.

<a id="todo-06-68"></a>

- [ ] **06.68 — Deliver complete hierarchy choosers, menus and utility surfaces**


<!-- task: {"requires": ["G05", "06.20", "06.30", "06.33", "06.35", "06.36", "06.37", "06.38", "06.41", "06.44", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Tmux feature parity](doc/TMUX-FEATURE-PARITY.md#delivery); [Client surfaces](doc/CLIENT-SURFACES.md); [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Editing engines](doc/EDITING-ENGINES.md#contexts); [E-10](doc/EPICS.md#e-10); [E-28](doc/EPICS.md#e-28).
  2. Complete the source-inventoried hierarchy chooser behaviors through the actual 06.35–06.38/06.44 models: search/filter/sort, stable-ID tags, previews, navigation and selected/tagged context actions including kill/remove, move and swap. Distinguish actual structural actions from opening or retargeting a view; choices, tags and geometry stay private to the invocation.
  3. Prevalidate batch selection, current identities/revisions and destinations, show actionable stale/partial outcomes and prevent changed row order from substituting a new target. Preserve exactly-once structural/effect semantics and explicit user action; a preview or focus change does not execute tagged commands. Reuse underlying ownership/undo/launch services rather than a terminal-private chooser command engine.
  4. Extend 06.35’s semantic auxiliary models with configurable menus, command-running popups, clock and option/key customization utility behavior. Every invocation is client-scoped, with an explicit originating view when applicable; two views of one object, including within one connection, can have different menus, queries, tags, selections and focus. Supply structured items, labels, enabled/checked state, groups/submenus where applicable and stable action/target identities through registered services. A terminal client can request separately composed cells, while a GUI client must be able to present native menus/dialogs/widgets without receiving or scraping a flattened text buffer for that UI. Neither pane source nor a shared session frame is the authoritative menu model. Native rendering uses the same validated actions and server-owned invocation state.
  5. Popup processes use the existing application/runtime lifetime separately from the enclosing invocation and its input/cursor owner. Native menu chrome does not require a PTY; a command popup may display a separately owned process view. The customizer calls real configuration/keymap services with scope/provenance and disabled/rebuild outcomes. Use shared editing contexts for actual text fields, with usable Group 06 editing and complete engines in Group 08; noneditable menu navigation remains a host action. Handle independent sizes, tiny-screen fallback, cancel, stale native callbacks, failed launch, disconnect and continuing underlying streams without deleting unrelated producers.
  6. **Done when:** installed terminal and semantic clients perform the complete chooser/tagged-action and menu/popup/clock/customizer workflows, including two independent invocations on two views in one connection and another client. Verify semantic-only menu operation without an auxiliary frame subscription and unchanged producer text; native AppKit/SwiftUI and GTK4 presentation is required at 12.13/12.14, using those same models/actions, and is not a Group 06 prerequisite. Depends on usable 06.20/06.30/06.33/06.35–06.38/06.41/06.44 and 06.49, not full G08. G06.5/G06.7 reuse bounded UI/effect cases.
  7. Remove the unrelated 1,024-byte highlight-identity cutoff in Model::update_surface from the complete provider selection path under the [model-limit census](doc/RESOURCE-LIMITS.md#model-limit-census). Preserve exact provider identities or typed references, per-client scope and stale-selection checks, including native GUI utility clients. Report zero/invalid geometry as invalid geometry, separately from real resource policy; never truncate a selected item identity.

<a id="todo-06-69"></a>

- [ ] **06.69 — Deliver environment and linked-session workflows**


<!-- task: {"requires": ["G05", "03.18", "06.07", "06.09", "06.16", "06.41", "06.49", "06.78"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Tmux feature parity](doc/TMUX-FEATURE-PARITY.md#delivery); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11); [E-14](doc/EPICS.md#e-14).
  2. Deliver scoped environment set/show/unset and attach/update behavior with explicit server/session and supported native scope precedence, literal values, absent/unset distinctions and source provenance. Implement the inventoried hidden-variable semantics and launch inheritance; hidden-from-child-environment behavior is not automatically a secrecy/access-control promise. Client attachment or a shell report cannot silently overwrite a different scope or replace a newer explicit declaration.
  3. Feed selected launch environments into ordinary PTY/application/job creation and expose the actual resulting context. Name/value quoting, empty values, encoding limits and unsupported fields have explicit results; changing a declaration does not pretend to mutate an already-running process environment. Capture declared durable environment state through existing contribution owners, with no persistence prerequisite for live commands.
  4. Build linked-window and grouped-session convenience workflows on the general reference/occurrence services implemented by 03.18 and exposed by 06.07/06.19. The general requirement is to display the same workspace, session, window or pane in multiple slots/occurrences, within one client/view tree or across clients. Each reference slot owns its binding; the addressed element keeps one actual home and producer/resource identity. Distinct appearances keep independent geometry, selected descendants, focus, navigation and per-view editing state. Verify ordinary controls for every target kind rather than narrowing this ability to windows or adding a second linking model. [General reference placements](doc/CONTAINMENT-AND-VIEWS.md#reference-placements) owns the common contract.
  5. The additional grouped-session policy deliberately shares a membership declaration so an explicit membership edit updates the participating sessions’ reference placements. Merely placing the same element in two slots does not join a group or synchronize those placements. Reuse actual structural/reference/blueprint services for list/inspect/link/unlink, group join/leave, membership edits, collisions and deletion/rehome, with stable targets and transactional stale/conflict outcomes. Group membership never assigns multiple actual parents, merges view geometry/focus or creates a new environment owner merely because content is displayed elsewhere. Distinguish closing an occurrence, removing a reference/group membership and deleting owned content; deleted targets remain explicitly unresolved unless deliberately rehomed or rebound.
  6. **Done when:** installed clients verify real child environment values; display each of workspace, session, window and pane targets in multiple independent slots through the existing general reference commands; and exercise the additional grouped membership join/leave/edit and unlink/home-lifecycle policies without duplicate processes or merged view state. Reuse valid 03.18 and 06.07/06.19 evidence for the general mechanism; implement only missing ordinary exposure/target cases and grouping policy here. Depends on usable Group 03 structural/reference services and 06.07/06.09/06.16/06.18/06.41/06.49; G06.5/G06.7 reuse focused environment/identity cases, and Groups 09/10 own durable restoration.

<a id="todo-06-70"></a>

- [ ] **06.70 — Deliver format expressions and live introspection**


<!-- task: {"requires": ["G05", "06.16", "06.20", "06.41", "06.42", "06.46", "06.49", "06.58", "06.66"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Tmux feature parity](doc/TMUX-FEATURE-PARITY.md#delivery); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [Themes and status](doc/THEMES-AND-WORKFLOWS.md); [Entity metadata](doc/ENTITY-METADATA.md); [E-10](doc/EPICS.md#e-10); [E-12](doc/EPICS.md#e-12); [E-19](doc/EPICS.md#e-19).
  2. Deliver a documented native format/expression and introspection facility covering the inventoried variables, operators/modifiers, conditions, loops, string/time/value transformations, style references and context-sensitive results. Exact tmux format spelling is a separate compatibility choice; equivalent expressive power and discoverable values must have real public APIs, command invocation and configured status/UI consumers.
  3. Bind evaluation to explicit server/workspace/session/window/pane/client/view/source contexts with stable IDs and revisions. Specify missing values, types, escaping and literal-versus-expression boundaries; untrusted buffer/metadata/path values do not become executable format or shell source. Native authors use actual scoped state/query facilities rather than a second reflective model.
  4. Implement asynchronous external-command/format-job equivalents to the inventoried #() workflows through 06.41/06.66’s owned scheduler. Cache/deduplicate by actual context/dependencies and declared refresh policy, bound queues/output, show pending/error/unavailable results and reject stale completion. No external wait or shell execution occurs inside a renderer mutation borrow or once per rendered cell/frame; hidden unchanged consumers do not force needless evaluation.
  5. Deliver ordinary list/inspect/display/help controls for available format variables, effective options/styles and supported live runtime entities. Integrate callbacks/expressions into runtime/compiled configuration with accurate dependency roots and enabled capabilities; this facility does not require optional JIT or editor-language compilation.
  6. **Done when:** installed users evaluate representative nested conditions/loops/modifiers and context variables, display results in real status/chooser consumers, and observe an asynchronous job’s pending/success/failure while unrelated input continues. Focused cases cover escaping, missing context, stale jobs, cache invalidation and scoped data visibility. Depends on usable 06.16/06.18/06.20/06.41/06.42/06.49 and 06.66; metadata 06.58 is one ordinary variable source. G06.5/G06.7 reuse the consumer cases; full later theme/SDK integrations retain their owners.

<a id="todo-06-71"></a>

- [ ] **06.71 — Deliver control-client subscriptions and flow control**


<!-- task: {"requires": ["G05", "06.34", "06.49", "06.59", "06.67", "06.85"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Tmux feature parity](doc/TMUX-FEATURE-PARITY.md#delivery); [Client protocol](doc/CLIENT-PROTOCOL.md); [Nonvisual connections](doc/ENTITY-METADATA.md#connections); [Client surfaces](doc/CLIENT-SURFACES.md); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19); [E-29](doc/EPICS.md#e-29).
  2. Close the source-inventoried observation and output-flow gaps by adding or extending registered requests, schemas and selected subscription events on the existing ordinary protocol. The name “control client” describes an ordinary consumer, not a separate class, privilege tier, transport or tmux-style wire mode. Visual clients may use the same capabilities alongside their frames. Reuse 06.18 request/reply/error and operation receipts, 06.02/06.03 stream bodies, 06.34 independent subscriptions, 06.49’s existing control consumer, 06.59 retained nonvisual connections and 06.67 access policy; do not reimplement or re-certify them as newly introduced mechanisms.
  3. Inventory the still-missing lifecycle/layout/selection notifications, authorized source/output observation, subscription filtering, no-output and pause/resume controls against those existing facilities. Extend 03.21/06.34’s subscription state and loss/resnapshot policy for the concrete consumer semantics, including explicit view/source context and capability limits. The current 06.53 demand snapshots do not promise a delta/history journal. Pausing one observer does not pause another client or silently stop the producer/discard canonical history; bounded retained data, gap/resync or appropriate backpressure remain explicit.
  4. Expose supported extensions through ordinary registry/schema discovery, explicit capability versions and authorized typed targets. Follow the selected wire contract’s compatibility and negotiation rules; this task does not introduce another framing parser or feature registry. A nonvisual connection needs no logical-client attach, PTY, dimensions or view merely to command/watch; view-dependent operations explicitly bind the existing view lifecycle. Do not make protocol extensions conditional on a “nonvisual” role, assign authority because a client can render, or introduce an ambient current-session/size authority.
  5. Apply the existing operation/subscription identities and lifecycle to the new observation controls: partial I/O, cancellation, target changes, disconnect/reconnect, read-only policies and clean exit retain their current ownership and error/effect meanings. Reuse established receipts and initial snapshots; verify only the new boundaries and affected integration, with no command/input replay or implicit replacement targets. Exact legacy tmux control-wire compatibility remains a separate adapter commitment.
  6. **Done when:** a separately built installed ordinary consumer exercises the remaining registered observation/notification/source-flow capabilities, pauses/resumes or filters one stream while another continues, and uses explicit view sizing/read-only/exit facilities already supplied by their owners. Exercise the same observation extension on a visual connection to establish that there is one protocol. Record existing handlers/evidence reused and actual extensions delivered; a duplicate codec, transport, client identity or subscription registry is not completion. Depends on usable 06.18/06.34/06.49/06.59/06.67; G06.2/G06.5/G06.6 reuse bounded cases and 11.07/11.08 prove public authoring.

<a id="todo-06-72"></a>

- [x] **06.72 — Fix zoom frame-budget failure and recoverable presentation rejection**


<!-- task: {"requires": ["G05", "06.51", "06.53", "06.54"], "after": [], "priority": 10, "unit": null} -->
  1. **References:** [Observed defect and reproducer](doc/KNOWN-ISSUES.md#todo-06-72); [Client protocol](doc/CLIENT-PROTOCOL.md); [Ordinary client](crates/plymux-native/ORDINARY-CLIENTS.md); [E-10](doc/EPICS.md#e-10); [E-07](doc/EPICS.md#e-07). Repair existing T66/T68/T69 capabilities; do not create a second renderer, protocol or bug-status authority.
  2. Reproduce the reported installed 06.53 failure at a 210×61 physical client (210×60 content): create two real shell panes, focus the split pane and zoom. The client exits 1 with `frame backing exceeds four MiB`, while the server and both shells survive. Establish the result on the implementation build before selecting the repair; source inspection of 06.54 retaining the same limit is not an installed reproduction of that later build.
  3. Reconcile supported geometry with retained scene, mapping/provenance, encoded-frame and per-connection memory admission. Account for actual owned capacity and shared backing without duplicate charges or unbounded retention; inspect unnecessary allocation/copies before choosing representation or budget changes. The ordinary 210×61 split/zoom/unzoom path must work in both local and server presentation. Reducing the advertised geometry or resizing the demo alone does not repair this accepted path. A larger fixed budget can be an interim repair, but cannot establish the accepted view-size contract: [06.73](#todo-06-73) separately requires arbitrarily large finite views through bounded incremental work. Preserve that pending scope in repair documentation and completion evidence.
  4. Handle a real presentation-budget rejection as a recoverable client state. Keep the client connected with an actionable diagnostic and a usable resize/detach/recovery path; retain the last valid presentation or an explicit unavailable state. Do not route application input using stale frame/hit identities after a rejected update or silently repeat an admitted action. Retry only when relevant state/capacity changes, with bounded retention and no busy loop. Preserve producer identities/output and independent clients.
  5. Add a focused regression case for split→zoom→unzoom at the reported size with real shell input/output, and one bounded case that deliberately exhausts the actual frame budget then recovers. Exercise resize across that boundary, current input ownership, exactly-once effects, a second unaffected client and release of rejected/superseded frame storage. Run the affected checks on an identified installed repair build; reuse valid evidence at G06.2/G06.6/G06.7 and G12.5 rather than adding another gate or a broad campaign.
  6. **Done when:** both the original large-window workflow and genuine limit-rejection recovery pass, the client remains usable, and the known-issue record links the fix/build and focused evidence. Depends on the delivered 06.51/06.53 rendering path and the current 06.54 retention implementation; use their concrete services without waiting for full 06.03/06.18/06.21 aggregate closure. Keep earlier passing evidence intact and qualify its scope with this defect; mark this task complete only after the repair is verified.

<a id="todo-06-73"></a>

- [x] **06.73 — Support arbitrarily large views with bounded incremental presentation**


<!-- task: {"requires": ["G05", "06.53", "06.54", "06.62", "06.72"], "after": [], "priority": 20, "unit": null} -->
  1. **References:** [View scaling](doc/VIEW-SCALING.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [Wire protocol](doc/WIRE-PROTOCOL.md); [Architecture](doc/ARCHITECTURE.md#performance-work-boundaries); [Known zoom defect](doc/KNOWN-ISSUES.md#todo-06-72); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10). Extend the existing native/protocol/rendering services and T66/T67/T68/T69 capabilities; this is required Group 06 delivery beyond 06.72's immediate regression repair.
  2. Make logical view dimensions and area independent of fixed cell-count, dense-scene, frame-byte and snapshot-page ceilings. Audit geometry validation, coordinate arithmetic, source projection, provider surfaces, composition, mapping/provenance, snapshots, physical output and local/shared rendering as one end-to-end path. Support arbitrarily large finite views within the declared coordinate representation using checked arithmetic and demand-driven work; expose actual provider/device/OS limits at their own adapters without imposing them on every Plymux view. A larger constant, configurable monolithic maximum, smaller reported size, or a permanent unavailable state solely because the viewport exceeds a work/packet budget does not satisfy this task.
  3. Remove the requirement to allocate, copy, encode or retain the complete logical view as one dense object. Use appropriate compact runs, sparse/demanded regions, bounded tiles/chunks, resumable projection/composition and reusable buffers. Bound resident work and retention independently of the total logical extent; charge actual owned/shared capacities and necessary source/map pins. Support dense large visible regions as well as sparse large extents: every requested visible region must eventually be rendered on a stable scene with a progressing consumer, even when its aggregate data exceeds any one working or transport chunk. Tiling only the wire after fully materializing a capped scene is insufficient. No exact tile size, cache policy or speedup is assumed in advance.
  4. Extend the ordinary versioned protocol and reusable renderer with bounded region/run/chunk snapshots, updates and resynchronization as needed, preserving explicit view/occurrence/layout/content/annotation/style/cursor identities. No logical frame must fit one packet, bounded page count or fully assembled client buffer. Keep committed scene/layout metadata coherent and define presentation/input ownership for received, missing, superseded and partially written regions; reject stale or unavailable hit targets instead of mixing revisions or replaying effects. Negotiate actual capabilities and legacy adapter limits explicitly; do not silently reinterpret the existing wire schema.
  5. Apply pressure before expensive work and schedule it fairly across independent views, streams and control/input traffic. Resume useful bounded work without starvation, release cancelled/superseded interests, and track actual partial physical output before replacing it. Coalesce obsolete work while ensuring a stable requested view can finish. Preserve 06.72's connected, actionable recovery for actual exhausted resources; memory/queue/work admission limits govern progress and retained work, not an arbitrary maximum view size. Source ingestion, producer identity and unrelated clients continue under the existing ownership policies.
  6. Deliver the same geometry, source/hit mapping, styles/cursors and progress contract through server composition, local presentation and compatible shared rendering, for tiled, floating and auxiliary views. Preserve independent layouts and leaf-local PTY sizing. Publish the reusable API/schema so the later native clients and external SDK consume this path rather than adding separate platform size caps or a second renderer. Extend the services already supplied by 06.49/06.53/06.54/06.62 and repaired by 06.72; do not wait for full 06.03/06.18/06.21 aggregate closure.
  7. **Done when:** installed ordinary server/local clients successfully render and operate representative dense views beyond the former cell/backing/assembly limits, plus a sparse very large logical extent, with correct distant content and input. Use small configurable work/packet budgets to force multiple chunks while still completing the full requested view; vary dimensions, aspect ratio, content/style/map density and resize/zoom without changing a compiled size limit. Focused cases cover chunk/region boundaries, wide/combining glyphs, overlays, cursor/focus/hit revisions, slow/partial delivery, supersession/cancellation/resync, exactly-once input, an unaffected second client and measured bounded working storage/pin release. Exercise genuine resource exhaustion and recovery separately. Record exact build, commands, workload sizes and outcomes; share applicable evidence at G06.2/G06.3/G06.6/G06.7 and G12.5. No long stress campaign, infinite-size test or throughput target is required to establish this architectural contract.
  8. Apply the [progress/lifetime contract](doc/RESOURCE-LIMITS.md#capture-export) to complete view delivery: reconcile fixed two-second frame leases and four/five-second client/server assembly deadlines with large progressing transfers. Separate idle expiry, per-request deadlines, renewable snapshot ownership and an explicit caller total deadline. A stable view must not restart forever while a healthy slow consumer makes bounded progress. Reuse the same contract for remote native clients; actual stalled retention and cancellation remain bounded.


<a id="todo-06-74"></a>

- [x] **06.74 — Remove fixed hierarchy and pane topology cutoffs**


<!-- task: {"requires": ["G05", "06.49", "06.51", "06.52"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Hierarchy restriction findings](doc/RESOURCE-LIMITS.md#hierarchy); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Prefix routing](doc/PREFIX-ROUTING.md); [E-07](doc/EPICS.md#e-07); [E-11](doc/EPICS.md#e-11). Repair delivered traversal/layout services; 06.73 separately owns logical view area and regional painting.
  2. Reconcile the inspected 128-depth/4,096-node realization, reference, focus and profile guards; 128-ancestor input and pane-membership helpers; 128-pane tiled/floating counts; and eager 256-window pane synchronization. Establish focused failures on the implementation build. Valid finite acyclic topology must remain navigable and addressable beyond these values; returning false/unavailable/InvalidState at a traversal budget is not a correct cycle or membership result.
  3. Use iterative traversal, explicit visited/identity checks, coherent bounded preparation and resumable demanded realization where appropriate. Preserve actual ownership cycles, finite reference appearances, split minimum geometry, checked coordinates, stable occurrence identity and current input binding. Avoid eagerly initializing hidden unrelated windows. Scheduling budgets govern progress, not total topology depth or width.
  4. Apply the shared path to open/enter/reference/move, focus/Prefix targeting, pane navigation, zoom/layout controls, profiles and their later capture/restore consumers. Cancellation or failed admission preserves the declared coherent state and must not publish a partial structure as complete or repeatedly launch producers. Coordinate common renderer changes with 06.73 without requiring a second hierarchy engine.
  5. **Done when:** focused installed/native cases enter, traverse, focus, operate and profile a deep acyclic tree and a broad tree beyond the former cutoffs; exercise more than 128 pane occurrences and many hidden windows using reasonable geometry/virtualized demand. Small traversal quanta still complete, genuine cycles still fail, and current input/source identity plus independent clients survive. Record complete counts, cancellation/pressure and release; reuse evidence at G06.2/G06.7 and the owning persistence gates. No giant dense viewport or broad benchmark is needed to test topology.

<a id="todo-06-75"></a>

- [x] **06.75 — Deliver complete resumable discovery and inspection**


<!-- task: {"requires": ["G05", "06.16", "06.49", "06.50", "06.53"], "after": [], "priority": 25, "unit": null} -->
  1. **References:** [Discovery findings](doc/RESOURCE-LIMITS.md#discovery); [Client protocol](doc/CLIENT-PROTOCOL.md); [Runtime commands](doc/RUNTIME-AND-COMMANDS.md); [Client surfaces](doc/CLIENT-SURFACES.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24). Extend the existing registries, semantic snapshots and content discovery rather than inventing another client class or catalogue.
  2. Reproduce or reconcile the globally capped refresh behind content.list/content.get, 1,024-object/view model snapshots, 16,384-object discovery scan, CLI list/implicit-root create dependency on full snapshots, and whole-result configuration inspection. A one-match query or known-ID operation cannot fail because unrelated content exceeds an eager inventory bound. Root/target resolution uses direct scoped services.
  3. Provide complete revisioned pagination/streaming over every authorized match, with bounded page/working state, stable continuation, explicit completion and a documented concurrent-change/retained-snapshot policy. Apply filters without first materializing a capped complete world. Native and wire consumers can request all results without knowing names/scopes in advance; optional filters and previews remain useful.
  4. Handle cancellation, removal/move/visibility changes, reconnect and unavailable baselines explicitly. Preserve authorization and actual stable IDs; do not silently skip results, restart indefinitely under unrelated mutations or turn an incomplete/empty page into end-of-set. Complete structured model/semantic exports may span bounded records under one coherent cut; updates keep their declared loss/resnapshot policy.
  5. **Done when:** installed ordinary CLI, reference and picker consumers enumerate beyond prior object/resource/record limits with small page budgets, find a late single match, fetch a known ID and create under the root while unrelated state grows. Inspect all effective options without manual partitioning. Verify exact membership/completion, revision/visibility transitions, bounded pins, cancellation and another responsive client; reuse G06.2/G06.5/G06.7 evidence. Large capture data uses the retained export owner 06.65 and view frames use 06.73.

<a id="todo-06-76"></a>

- [x] **06.76 — Replace fixed runtime populations with resource-based admission**


<!-- task: {"requires": ["G05", "06.49", "06.54", "06.87"], "after": [], "priority": 40, "unit": null} -->
  1. **References:** [Runtime capacity findings](doc/RESOURCE-LIMITS.md#runtime-capacity); [Runtime contract](doc/RUNTIME-AND-COMMANDS.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [Process facility](crates/plymux-native/PROCESS.md); [E-10](doc/EPICS.md#e-10). Extend actual process, I/O, endpoint and view owners.
  2. Reconcile fixed 64-entry process/launch-record/I/O/connection populations and 16 roots per connection, including extra descriptors used by cooperative shell metadata and finite receipt retirement. Live capacity must follow available OS resources and explicit coherent operator policy rather than an immutable table maximum or a concurrent-worker limit.
  3. Use appropriately sized live storage with accounted memory/descriptors, bounded work/accept quanta, safe pre-spawn reservations, per-client queues and independent scheduling. Expose effective resource policy, source, use and recoverable admission outcomes through ordinary controls. Raising a quota must not require recompilation; a larger default constant alone is insufficient. Preserve stable identities, exactly-once launches and safe receipt retention/cleanup.
  4. Maintain a usable authenticated management/recovery route when ordinary connections, roots or process resources are saturated. Use the existing protocol/grants with bounded admission, reserved capacity or explicit reclamation policy; do not introduce a privileged rendering-client class. Avoid leaving status/stop/free-capacity calls indefinitely in an unserviced socket backlog or silently stealing a live client/producer.
  5. **Done when:** focused cases exceed the former live population/root thresholds where OS capacity permits, then use a deliberately small configured quota to exercise prompt admission denial and inspect/detach/stop/release/retry. Verify shared descriptor accounting for shell metadata, independent active input/output, no duplicate launches and reclaimed resources/receipts. Record actual platform failures separately; reuse G06.5/G06.6 and 09.29 process-owner integration evidence.
  6. Also repair the [creation receipt ledger](doc/RESOURCE-LIMITS.md#creation-receipts): workspace.create retains every completed/failed request up to 256, while the ordinary CLI generates tokens without retiring them. Repeated create/remove with almost no live state must continue beyond that lifetime count. Supply bounded inspectable acknowledgement/retirement and reconcile one-shot/pane consumers, preserving pending or uncertain retry fences; arbitrary eviction must not permit duplicate effects. Verify more than 256 cumulative creations under small live-resource use, safe retirement, failed/uncertain outcomes and explicit policy pressure.
  7. Include the [model-limit census](doc/RESOURCE-LIMITS.md#model-limit-census) 256-subscription and 64-auxiliary-surface per-connection populations in live admission, inspection and release. The third audit repairs successful private-token ordinary object/workspace creation receipt retirement; preserve that evidence and finish pending/native/launch receipt policy instead of treating this narrow repair as completion of the whole runtime task.

<a id="todo-06-77"></a>

- [x] **06.77 — Preserve long editor input and complete large paste operations**


<!-- task: {"requires": ["G05", "06.49", "06.62", "06.72"], "after": [], "priority": 5, "unit": null} -->
  1. **References:** [Input-integrity findings](doc/RESOURCE-LIMITS.md#input); [Buffer management](doc/BUFFER-MANAGEMENT.md); [Editing contexts](doc/EDITING-ENGINES.md); [Terminal input](crates/plymux-native/TERMINAL-INPUT.md); [E-10](doc/EPICS.md#e-10); [E-13](doc/EPICS.md#e-13). This high-priority repair addresses possible incomplete application input and silent typed-character loss in delivered services.
  2. Reproduce the native PasteStart/Data/End accumulator over its default 64-KiB event reservation and the TTY handling of a rejected chunk followed by PasteEnd. Verify exact beginning/middle/end payload bytes; source inspection predicts that the retained subset can be submitted after rejected chunks are consumed. Also reproduce typed command text beyond 4,096 bytes and picker queries beyond 256 bytes being silently ignored. Preserve the original and 06.72 evidence scopes; do not claim an installed reproduction from this audit alone.
  3. Represent a logical paste independently of one message, queue entry or contiguous buffer. Stream ordered destination/mode-bound chunks or spool an intact admitted operation, with explicit backpressure and exactly-once chunk/operation identities. Do not consume rejected data then finalize a shortened successful paste. Choose and document pre-delivery admission versus streamed partial-delivery semantics; cancellation can stop unsent work but cannot undo application-consumed bytes.
  4. Keep bracketed-paste boundaries, reply/key ordering, focus/process/input-session revisions and interrupt/disconnect cleanup correct. On a failed paste either preserve/retry the owned remaining data safely or abort with accurate accepted/delivered state and drain the physical paste remainder without forwarding it as unrelated keys. No automatic retarget, blind replay, hidden submission or inconsistent success receipt is permitted.
  5. Remove widget/request-size ceilings from finite editable documents across prompt, query/picker, pending command and buffer contexts. Share the normal document/engine path as its owners arrive; typed and pasted edits obey the same admission/error rules. Actual resource failure visibly rejects the edit while preserving accepted text, cursor/undo/draft recovery. Extend parser/value/command transfer boundaries as needed so a longer accepted draft remains usable through ordinary commands.
  6. **Done when:** focused installed cases preserve exact payloads beyond the former paste bound using small chunks/queues, including a rejection in the middle, cancellation, partial PTY writes, focus change and a second client. Valid long multibyte typed and pasted prompt/query edits beyond the former ceilings succeed with sufficient admitted resources and remain usable on acceptance. Separately exercise deliberate resource-policy rejection while preserving prior text; adding an error at the old widget ceiling is not this repair. Verify complete success versus accurately reported failure/partial effect and release of retained data. Existing 06.22/06.33/06.56/06.63 and Group 08 consumers reuse the repair; G06.4/G06.6/G06.7 reuse valid focused evidence.

<a id="todo-06-78"></a>

- [x] **06.78 — Support OS-admissible launch arguments and environment**


<!-- task: {"requires": ["G05", "04.14", "06.49", "06.77"], "after": [], "priority": 35, "unit": null} -->
  1. **References:** [Launch restriction](doc/RESOURCE-LIMITS.md#launch); [Launch recipes](crates/plymux-native/LAUNCH.md); [Runtime](doc/RUNTIME-AND-COMMANDS.md); [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [E-10](doc/EPICS.md#e-10). Repair the native launch/context foundation used by ordinary launch commands.
  2. Reproduce or reconcile the 64-KiB/4,096-item complete argv/environment guards and rejection of oversized captured context before environment filtering. Accept otherwise valid finite literal launch data within real platform and resource policy; a large unused captured variable must not invalidate a small selected launch payload.
  3. Apply policy selection before final payload accounting and transfer/prepare complete arguments/environment in bounded pieces without truncating, dropping, reparsing or executing values. Account for retained inputs and cancellation before effects; where an OS exec ultimately needs a contiguous/admitted vector, use actual platform limits and honest allocation failure rather than a transport/scratch constant.
  4. Preserve executable/cwd/argv/environment identities, NUL and key validation, secret handling, exactly-once launch receipts and actual OS error reporting including `E2BIG`. Do not claim every byte count below ARG_MAX is necessarily admissible: platform per-string, environment, pointer and process limits remain real. Configuration and direct/native/ordinary launch routes use the same complete effective values.
  5. **Done when:** focused native/installed cases launch with selected context and many small arguments beyond the former Plymux bounds on a supporting OS, omit an oversized unselected variable by policy, and accurately reject an actual OS/resource-invalid request without a child leak or repeat. Record literal received argv/environment, cancellation and failure results; 06.47/06.66 and G06.5/G06.6 reuse this foundation.
  6. Preserve native OS byte values in the selected environment too. The inspected ordinary adapter decodes environment values only as JSON text, although executable/cwd/argv already accept byte encodings. Add an advertised binary-safe representation for supported non-UTF-8 environment keys/values on Unix, retaining platform-valid key/NUL rules, filtering, literal transfer and secret handling. Verify exact child-received bytes through ordinary and native routes; terminal UTF-8 rendering policy does not restrict unrelated exported environment values.


<a id="todo-06-79"></a>

- [x] **06.79 — Scale configuration and plugin catalogs beyond fixed startup quotas**


<!-- task: {"requires": ["G05", "04.18", "06.16", "06.49", "06.89"], "after": [], "priority": 45, "unit": null} -->
  1. **References:** [Customization findings](doc/RESOURCE-LIMITS.md#customization); [Native plugins](doc/NATIVE-PLUGINS.md); [Native events](doc/NATIVE-EVENTS.md); [Configuration](crates/plymux-native/CONFIGURATION.md); [Editing configuration](doc/EDITING-ENGINES.md#configuration); [E-03](doc/EPICS.md#e-03); [E-19](doc/EPICS.md#e-19). Extend the existing typed configuration/catalog and concrete dispatch path.
  2. Reconcile generic 1-MiB/64-file/depth 8/4,096-declaration/256-list-item limits, schema/value admission preventing larger meaningful options, 64 compiled/active module totals and service/provider/kind/callback/constraint count ceilings. Distinguish semantic per-option or actual artifact/resource limits from incidental storage totals; valid acyclic include organization and generated rich bindings/themes are not invalid solely because these constants are exceeded.
  3. Parse/validate incrementally and traverse includes iteratively with actual canonical-path cycle detection, deterministic precedence, complete type/conflict checking and provenance. Publish only a fully validated effective configuration, preserving the previous one on failed reload. Scalable configuration uses coherent operator resource policy where needed; simply compiling it in or increasing all constants cannot evade shared logical limits.
  4. Build appropriately sized cold catalog, ordering and provider/schema structures from the actual declarations/selected closure. Inactive compiled declarations do not consume active instance capacity merely by existing. Preserve compiled reachability, compiler-visible static gateways, persistent dynamic dispatch, complete static-then-dynamic fan-out and fatal genuine ordering conflicts; no silent plugin omission or slower universal reflective dispatcher is required.
  5. **Done when:** focused cases load valid small-file include trees beyond old file/depth limits, meaningful lists/declaration sets beyond old parser totals and a catalog beyond 64 modules with a small selected active closure. Exercise both runtime and compiled configuration consumers as available, complete validation/inspection, a real cycle/conflict and failure rollback. Record input/active counts and bounded preparation/runtime cost; 06.20/06.46/08.41/11.07 consume the result, and G06/G08/G11 reuse valid evidence. Complete configuration inspection is 06.75.
  6. Include CursorPolicy::bind's fixed 128 engine/context appearance entries from the [model-limit census](doc/RESOURCE-LIMITS.md#model-limit-census). Complete admitted rich first-party/third-party profiles and replacement/reset retain every configured binding; distinguish valid names and actual policy pressure from map-entry implementation ceilings, with accurate provenance and recovery.

<a id="todo-06-80"></a>

- [x] **06.80 — Render long valid graphemes without rejecting the view**


<!-- task: {"requires": ["G05", "06.49", "06.53", "06.62"], "after": [], "priority": 15, "unit": null} -->
  1. **References:** [Unicode restriction](doc/RESOURCE-LIMITS.md#unicode); [Text styles](doc/TEXT-STYLES-AND-CURSORS.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [View scaling](doc/VIEW-SCALING.md); [E-06](doc/EPICS.md#e-06); [E-10](doc/EPICS.md#e-10). Coordinate with 06.73 while preserving producer compatibility boundaries.
  2. Reproduce a native/logical-source grapheme such as a plus 32 combining acute marks (65 UTF-8 bytes) against the ordinary TTY decode/backend 64-byte cell guard, and reconcile the projector's larger indivisible-cluster allowance. Source inspection establishes a rendering rejection path, not canonical-byte loss; independently record actual physical-terminal support and pinned producer combining-cell semantics.
  3. Represent complete grapheme/source/provenance across bounded chunks or retained spans, with checked coordinate and byte arithmetic and bounded resumable analysis/emission. Do not split logical grapheme identity or reject an otherwise small view merely because one cell's text exceeds a fixed String/scratch allowance. Preserve full source/copy/export and mappings during wrapping, clipping, style/overlay composition and interrupted output.
  4. When a physical device cannot display the sequence faithfully, use an explicit capability-specific glyph fallback while retaining exact underlying text and source anchors. A device fallback cannot erase source, impose a universal logical-text cap or silently change another client's output. Actual input controls/invalid encoding remain validated separately from valid long Unicode data.
  5. **Done when:** focused local/server/physical cases display or explicitly fall back for long valid clusters across the old 64-byte boundary, including a cluster spanning source/work chunks. Verify complete original export, coherent selection/hit/cursor mapping, safe output and no whole-view termination. Extend to larger clusters with small work budgets without a giant fixture. Reuse G06 and later native-font evidence; source-backed view scaling remains 06.73.

<a id="todo-06-81"></a>

- [x] **06.81 — Retain large logical source and annotation ranges across bounded chunks**


<!-- task: {"requires": ["G05", "05.11", "05.15", "06.49", "06.88"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Retained range finding](doc/RESOURCE-LIMITS.md#retained-ranges); [Virtual text](doc/VIRTUAL-TEXT.md); [Source interaction](crates/plymux-native/SOURCE-INTERACTION.md); [E-06](doc/EPICS.md#e-06); [E-23](doc/EPICS.md#e-23). Extend existing immutable source, pin, annotation and owned-worker facilities.
  2. Reproduce or reconcile Model::pin_source rejecting ranges over 256 KiB before consulting chunk-capable backing, annotation.buffer binding one capped ContributionRange and source-event ticket/result caps. A finite logical annotation/range/document selection must not require unrelated identities or contiguous text solely because one capture helper has a small byte limit.
  3. Preserve one range, source revision and annotation/operation identity across bounded shared backing pieces and resumable worker results. Account for actual retained chunks, contributions and pending consumers under aggregate resource policy; support cancellation, release-driven progress and coherent replacement without retaining unlimited history. Keep fast small contiguous helpers as optional conveniences beside the complete chunk path.
  4. Integrate native and ordinary authoring/read/export consumers without a private first-party bypass. Source previews remain explicitly partial; protected review selections, dirty drafts and annotation spans use complete retention appropriate to their promised lifetime. Actual exhaustion leaves the previous valid contribution/data available and never silently shortens a requested range or turns partial results into a complete annotation.
  5. **Done when:** focused native/ordinary cases create/read/update one annotation/range beyond 256 KiB over bounded source chunks, preserve exact identity/revision/content across overwrite or retirement, cancel a worker and release pins while another consumer proceeds. Exercise real aggregate-pressure failure separately and keep prior state intact. 07.07/07.08, 08.35, 06.63 and 09.19 reuse the supplied range facilities; full rendering/export delivery follows 06.73/06.65 without adding a second text store.
  6. Also reconcile Model::apply_annotation_batch's 4,096 update/dependency whole-call ceiling and aggregate contribution/pin policies from the [model-limit census](doc/RESOURCE-LIMITS.md#model-limit-census). Incrementally prepare one coherent logical authoring batch without forcing separate visible commits or weakening stale-source/dependency checks; preserve previous bindings on rejection. Carry actual stale/range/resource causes through canonical-provider and source-interaction adapters instead of flattening all failures to retryable capacity. 06.88 owns source construction and 06.91 source/anchor fan-out ordering.

<a id="todo-06-82"></a>

- [x] **06.82 — Make producer geometry and history capacity follow effective resource policy**


<!-- task: {"requires": ["G05", "06.16", "06.49", "06.62"], "after": [], "priority": 18, "unit": null} -->
  1. **References:** [Producer policy findings](doc/RESOURCE-LIMITS.md#producer-policy); [Terminal semantics](doc/TERMINAL-AND-REFLOW.md); [Configuration](crates/plymux-native/CONFIGURATION.md); [E-08](doc/EPICS.md#e-08); [E-10](doc/EPICS.md#e-10). Extend the actual first-party terminal profile and ordinary configuration, independently of 06.73 logical-view rendering.
  2. Reconcile the shipped interpreter profile's 512-column/256-row defaults and its early producer admission check. A 650-column PTY is representable by the OS adapter but cannot be launched through this fixed profile; classifying that as an unsupported device does not establish a device constraint. Permit supported positive producer dimensions through actual checked OS/representation and accounted state allocation, with an explicit operator policy. Preserve independent view geometry and the selected principal/envelope producer-sizing policy; no unlimited dense-grid allocation is required.
  3. Reconcile terminal.history-bytes, which currently changes and reports only history record_bytes while canonical source admission remains at its separate 64-MiB default. Expose coherent ordinary settings and effective controlling limits for retained source, operation metadata, pins and producer state. A requested history allowance must have its documented effect or explain the actual binding policy; changing a secondary budget cannot imply that canonical retention grew. Remove unjustified setting ceilings while preserving actual platform/resource constraints.
  4. Apply complete configuration validation before launch, accurate provenance/charged-use inspection and safe live changes where the option is declared mutable. Preserve rolling versus preserve policy, protected interests, pressure recovery and previous valid producer/source state on failed resize or admission. Application-facing size reports must agree with the successfully installed producer size.
  5. **Done when:** focused installed/native cases launch and resize a producer beyond the former profile dimensions on a supporting PTY, retain accurate query/input geometry, and exercise deliberate resource denial without losing the prior producer. With controllably small independent budgets, prove which limit controls retention and that ordinary configuration changes it as documented. Record an actual above-old-size success and coherent option/retention inspection; reuse G06 and later durability cases without a large-memory benchmark.

<a id="todo-06-83"></a>

- [x] **06.83 — Recover terminal resource pressure without permanently faulting interpretation**


<!-- task: {"requires": ["G05", "06.49", "06.62"], "after": [], "priority": 7, "unit": null} -->
  1. **References:** [Terminal resource-pressure finding](doc/RESOURCE-LIMITS.md#terminal-pressure); [Terminal state](doc/TERMINAL-STATE.md); [Resources](crates/plymux-terminal/RESOURCES.md); [E-08](doc/EPICS.md#e-08); [E-10](doc/EPICS.md#e-10). Repair the live interpreter and provider pressure/retry boundary.
  2. Reproduce or reconcile OSC 8 hyperlink allocation failing at live asset or per-link limits, propagating through the Hyperlink operation into Terminal::stop and a persistent fault. Unlike output/effect queue pressure, releasing assets does not clear this state; later ordinary text and protocol replies cannot progress. Source inspection predicts a lasting pane-output failure, not a demonstrated installed reproduction.
  3. Distinguish recoverable admitted-work pressure, explicit per-sequence policy rejection and a genuinely corrupt interpreter. Retain the exact pending operation/input suffix for safe retry when resources can become available, with bounded ownership and a usable inspection/release route. If policy rejects a particular optional terminal resource, report that outcome and resynchronize that sequence without permanently disabling subsequent unrelated text or replies. Never silently apply a different hyperlink or erase protected referenced assets.
  4. Keep source/history, hyperlink identity, output/effect ordering and exactly-once replies coherent during suspension/resume. A single over-policy payload cannot be retried forever waiting for capacity it can never fit; offer an explicit rejection or applicable policy change. Coordinate control-string admission with 06.84, but do not wait for broad terminal-effects delivery before fixing resource-fault handling.
  5. **Done when:** focused real parser/provider cases exhaust a small live hyperlink budget, release an eligible interest, resume the pending valid operation and process subsequent plain output and a query exactly once. Separately reject an individually over-policy link and demonstrate continued valid interpretation with visible policy outcome and intact prior state. Record pin/queue cleanup and a competing view; reuse G06.6/06.25 integration evidence.

<a id="todo-06-84"></a>

- [x] **06.84 — Preserve terminal control-string framing across bounded slow and large input**


<!-- task: {"requires": ["G05", "06.49"], "after": [], "priority": 10, "unit": null} -->
  1. **References:** [Control-string finding](doc/RESOURCE-LIMITS.md#control-strings); [Parser contract](doc/TERMINAL-PARSER.md); [Terminal semantics](doc/TERMINAL-AND-REFLOW.md); [E-05](doc/EPICS.md#e-05); [E-08](doc/EPICS.md#e-08). Extend the retained parser/semantic boundary, preserving useful pinned behavior and explicit departures.
  2. Reconcile OSC/DCS string size and lifetime admission: the default five-second total timer is set at string start and resets parsing to Ground on expiry even when valid bytes continue arriving. A delayed terminator can therefore expose the remaining payload as normal screen text. Trace byte-limit rejection and effects/clipboard/hyperlink consumers too, including the separate 4-KiB title/path metadata guard that currently returns no operation for an otherwise recognized oversized payload; one bounded parser scratch buffer must not silently redefine a complete supported payload.
  3. For admitted supported strings, allow bounded continued intake or spooling with explicit sequence ownership and progress-aware lifetime policy. Separate idle/abandoned input policy from an unconditional short total lifetime. Retain payload and interpretation boundaries across chunks; actual sequence-specific limits, parser defenses and policy-disabled actions remain explicit.
  4. On genuine size/policy rejection or chosen abandonment, preserve framing through the protocol terminator or an explicitly valid cancellation/reset boundary. Do not reinterpret an unconsumed string tail as text, a new escape command or application reply merely because storage/deadline budget ran out. Define incomplete final EOF behavior and reconnect/resume capture state; cancellation cannot execute a previously rejected payload.
  5. **Done when:** focused parser/provider cases use synthetic time and fragmented input to complete a valid supported string beyond the old total lifetime, exercise a payload spanning small working chunks, and reject oversized/idle/incomplete strings while subsequent valid text and controls remain correctly framed. Assert exact effects, no leaked payload/replies and bounded retained state. Use controlled clock/input steps rather than wall-clock waits or a broad fuzz campaign; later clipboard/effects owners reuse the mechanism.

<a id="todo-06-85"></a>

- [x] **06.85 — Service ordinary subscription events while commands and stdin are waiting**


<!-- task: {"requires": ["G05", "06.17", "06.49"], "after": [], "priority": 20, "unit": null} -->
  1. **References:** [Duplex client finding](doc/RESOURCE-LIMITS.md#duplex-clients); [Client protocol](doc/CLIENT-PROTOCOL.md); [Ordinary clients](crates/plymux-native/ORDINARY-CLIENTS.md); [E-10](doc/EPICS.md#e-10); [E-29](doc/EPICS.md#e-29). Repair the shared ordinary transport client and installed control consumer.
  2. Reproduce or reconcile WireClient::request_before retaining every intervening event until its reply, failing at 64 events/one MiB with advice to drain between requests when the caller cannot drain during the blocked request. The installed control loop also blocks on stdin and never consumes/emits next_event. Valid watches and long multipart snapshots cannot require extra input commands to make progress or poison a concurrent command solely because that private buffer fills.
  3. Provide coherent duplex read/dispatch through shared ordinary machinery: correlate replies and deliver admitted events while awaiting a command or additional stdin, with bounded queues, scheduling and actual consumer backpressure. A usable callback/poll/stream interface must let consumers make progress without accumulating a complete event sequence inside a synchronous request. Preserve ordering, negotiated schemas and no private first-party transport.
  4. Keep finite per-message, queue and stalled-output limits; enforce a stated loss/resync policy only for streams that allow it. Preserve command/effect receipts, cancellation, partial framing and stop controls under pressure. Do not replay an uncertain mutation merely because unrelated event handling failed; recover or report the exact connection/stream outcome.
  5. **Done when:** a real installed control client subscribes, receives events with stdin idle and completes an ordinary command amid more than the former event-count/byte allowance using small queues. Include a multipart snapshot, slow output, unsubscribe/cancel and another responsive client. The healthy-consumer case must deliver the complete coherent finite snapshot/event sequence and correlated reply beyond the former limits with bounded ownership and exactly-once effects. Separately exercise permitted loss/resync under deliberate saturation or invalidation, requiring eventual usable baseline recovery; repeated resync of unchanged state is not successful primary delivery. 06.18/06.59/06.71 and native/SSH consumers reuse this foundation.

<a id="todo-06-86"></a>

- [x] **06.86 — Retain complete asynchronous command results until delivered or released**


<!-- task: {"requires": ["G05", "06.17", "06.49"], "after": [], "priority": 8, "unit": null} -->
  1. **References:** [Asynchronous result finding](doc/RESOURCE-LIMITS.md#async-results); [Wire results](doc/WIRE-PROTOCOL.md#requests); [Runtime commands](doc/RUNTIME-AND-COMMANDS.md); [E-10](doc/EPICS.md#e-10); [E-19](doc/EPICS.md#e-19). Repair native-job to ordinary-client completion ownership before broader job/UI delivery.
  2. Reproduce or reconcile native.job consuming Host::job(..., true) and removing its observation before the wire encoder checks result admission. A valid native result larger than the negotiated packet/collection limit is replaced with a limit reply after its only retrieval path is gone. Also reconcile the one-shot CLI's fixed 35-second completion wait and connection-close abandonment, which leave valid slower work without a usable observation result.
  3. Keep an identified completed result retained until successful declared delivery/acknowledgement, explicit release, or inspectable resource/expiry policy. Stream bounded result records/bytes with complete type/schema and revision identity; small mutation receipts need not inline a large value. Preflight publication/admission before destructive consumption. Encoding/queue failure preserves the result and reports effect status; retrying retrieval never re-executes the operation.
  4. Separate operation lifetime, request timeout and caller-selected wait/cancel policy. Permit continued waiting or explicit live receipt-based observation of valid long-running work without a fixed short total success window. Define disconnect/release and actual retention exhaustion honestly, retaining uncertain-effect identity and cancellation semantics. This is live result ownership, not a promise of cross-restart durability before its later owner.
  5. **Done when:** focused native/ordinary cases retrieve exact results beyond one packet and decoded collection budget across bounded reads, survive a rejected/failed delivery without losing the result, and release retained storage. A controlled delayed completion beyond the former wait is observable under a chosen wait policy; explicit cancellation/expiry has accurate effect/result status. Verify no duplicate side effects, distinct job ownership and another client's progress. 06.18/06.19/06.66 consume this foundation and reuse G06.5/G06.6 evidence.

<a id="todo-06-87"></a>

- [x] **06.87 — Complete large-subtree removal through bounded cleanup without orphan-size ceilings**


<!-- task: {"requires": ["G05", "03.15", "05.18", "06.49"], "after": [], "priority": 20, "unit": null} -->
  1. **References:** [Removal finding](doc/RESOURCE-LIMITS.md#large-removal); [Containment](doc/CONTAINMENT-AND-VIEWS.md); [Workspace command gate](doc/WORKSPACE-COMMAND-GATE.md); [E-11](doc/EPICS.md#e-11); [E-10](doc/EPICS.md#e-10). Repair the existing model removal/provider cleanup path.
  2. Reproduce or reconcile final recursive workspace.remove with zero grace still requiring the complete resource closure plus pending cleanup to fit the fixed 256-resource/64-receipt allowance. A valid subtree owning 257 resources cannot be removed even though no reversible orphan retention was requested. This preflight rejection preserves the subtree; source inspection does not establish partial deletion.
  3. Prepare one coherent validated logical removal and schedule its actual cleanup through bounded batches/continuations. Final destruction must not reserve the whole closure against reversible orphan-grace capacity. Preserve actual ownership/reference closure, stable identities, connection interests and resource discovery while preventing duplicate provider cleanup or producer launch.
  4. Keep explicit reversible-grace quotas, previous expiry promises and irreversible-effect semantics. Admission failures before publication preserve the original subtree; after publication, expose owned pending/failed cleanup and an ordinary reconciliation path without claiming removed objects or killed processes were restored by cancellation. Large removal and saturated pending work must retain a way to inspect, continue or release capacity rather than demand manual child-by-child reconstruction of the operation.
  5. **Done when:** focused native/ordinary cases finally remove more than 256 distinct resources as one logical request with small cleanup batches, another pending cleanup and an independent client. Verify complete model/resource membership, exact provider effects, cancellation/failure accounting and release. Separately exercise genuine reversible-grace denial with intact prior state; reuse 06.24/06.45 and G06.5/G06.6 lifecycle evidence without a mass-process soak.

<a id="todo-06-88"></a>

- [x] **06.88 — Construct complete canonical source edits across bounded preparation**


<!-- task: {"requires": ["G05", "06.49"], "after": [], "priority": 30, "unit": null} -->
  1. **References:** [Construction finding](doc/RESOURCE-LIMITS.md#source-construction); [Canonical source](crates/plymux-core/SOURCE.md); [E-06](doc/EPICS.md#e-06). Repair source::Content/Builder consumers, independently of the 06.81 pin-range path.
  2. Reproduce or reconcile fixed cumulative 64-MiB input, 65,536-run and 1,048,576-measured-unit builder ceilings with the same complete input admitted through smaller internal pieces under an adequate source budget. Preserve exact UTF-8, authored run/asset metadata, grapheme semantics and one logical append/replace/batch identity.
  3. Prepare and admit chunks incrementally under real source, retained-root and scratch budgets. Keep the previous visible revision until the promised logical edit is ready; bound work, support cancellation and release on rejection. A caller should not need to invent separate visible edits or repartition source identity to bypass an internal helper.
  4. Integrate ordinary/native source and annotation authors through the shared mechanism. Document effective resource policy separately from preparation quanta, and retain checked arithmetic and actual memory/representation constraints.
  5. **Done when:** focused cases cross the old byte/run/Unicode-work boundaries through small chunks with exact complete content/metadata and one intended publication; compare a progressing path with deliberate resource rejection/cancellation that preserves prior state. Existing source/annotation/review/capture consumers and G06/G07 reuse the evidence; no giant-allocation soak is required.


<a id="todo-06-89"></a>

- [x] **06.89 — Keep lifecycle publication and queued-command pressure local to the operation**


<!-- task: {"requires": ["G05", "06.49"], "after": [], "priority": 15, "unit": null} -->
  1. **References:** [Lifecycle and scheduler finding](doc/RESOURCE-LIMITS.md#lifecycle-publication-pressure); [Native plugins](doc/NATIVE-PLUGINS.md); [Runtime contract](doc/RUNTIME-AND-COMMANDS.md); [E-04](doc/EPICS.md#e-04); [E-10](doc/EPICS.md#e-10).
  2. Reproduce disable_module/unregister_operation with undrained publication records, including a dependent closure requiring more than one record. Current teardown can revoke/mutate before admission then stop the host; ordinary queue saturation must not disable unrelated modules/producers.
  3. Admit before irreversible lifecycle work or retain explicit ordered resumable teardown/publication ownership. Preserve exact catalog withdrawals, callbacks, cleanup and receipts across bounded steps; never replay effects or impose a whole-closure ceiling by reserving every record in one fixed queue. Final stop remains able to release resources and reports incomplete observation honestly.
  4. Trace queued command rejection/cancellation through Host::tick and endpoint_runtime::serve. Retain an observable per-command failure and continue sibling work for expected refusal; keep fatal panic, invalid-state and publication-invariant outcomes explicit. The narrow 06.90 owned-completion fix is reusable evidence, not a blanket instruction to swallow errors.
  5. **Done when:** focused native and ordinary-loop cases saturate a small publication budget and then drain/retry lifecycle work with exact effects, coherent publications and an independent surviving producer. Verify dependent-closure progress, partial cleanup status and a denied/cancelled queued command; separately preserve fatal-invariant behavior. 06.20/06.24 and G06.6 consume the repaired boundary.


<a id="todo-06-90"></a>

- [x] **06.90 — Contain stale and cancelled owned completions to their job**


<!-- task: {"requires": ["G05", "06.49"], "after": [], "priority": 10, "unit": null} -->
  1. **References:** [Worker-outcome finding](doc/RESOURCE-LIMITS.md#worker-outcomes); [Causal delivery](crates/plymux-native/CAUSAL.md); [E-04](doc/EPICS.md#e-04); [E-19](doc/EPICS.md#e-19). This is the narrow representative repair, separate from 06.89 general lifecycle/queued-command outcomes.
  2. Consume a stale source-worker completion before callback effects, retaining Failed on an observed job and releasing its owned snapshot/causal state. Consume cancelled owned scheduled/worker/source-worker/child completions with Cancelled status. These expected outcomes must not become tick errors that cause the ordinary endpoint loop to stop the server.
  3. Preserve direct command rejection, genuine scheduler/publication faults and panic handling. Independent already-owned process observations remain deliverable even when an ambient causal command is cancelled; never invoke or retry a stale/cancelled callback.
  4. **Done when:** focused regressions show successful scheduler consumption, retained Failed/Cancelled job receipts where applicable, zero rejected-callback effects, released ownership and continuing sibling/later work. Check observed and unobserved stale-source workers and cancellation, reusing actual installed-loop error propagation rather than requiring an unrelated full suite. G06.6 retains combined installed acceptance.


<a id="todo-06-91"></a>

- [x] **06.91 — Publish complete source-anchor rebasing across large fan-out**


<!-- task: {"requires": ["G05", "06.49"], "after": [], "priority": 20, "unit": null} -->
  1. **References:** [Anchor fan-out finding](doc/RESOURCE-LIMITS.md#anchor-fanout); [Virtual text](doc/VIRTUAL-TEXT.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-06](doc/EPICS.md#e-06); [E-23](doc/EPICS.md#e-23).
  2. Reproduce more than 4,096 addressed views or annotation members, including irrelevant viewport annotations, causing rebase_external_source_anchors to fail after the terminal provider binds a new source revision. Retained live scroll/annotation anchors must not become stale solely from that population count.
  3. Prepare or continue complete affected-member traversal under bounded work/retention and publish a coherent source/anchor cut. Preserve relevant source identity and absolute offsets, independent view scroll/follow and both annotation seams; filter unrelated members without omitting eligible ones. A manual jump to current output or separate unrelated rebase calls cannot stand in for the logical update.
  4. On pressure/cancellation retain or recover the previous usable boundary; genuine prefix retirement exposes only the actually unavailable ranges. Maintain stale revision/foreign view/duplicate validation before effects and preserve successful independent consumers.
  5. **Done when:** focused producer/model cases exceed former view/member thresholds, including many irrelevant annotations, and preserve exact live anchors across append and explicit prefix retirement under small work budgets. Validate coherent publication, cancellation/release and unrelated-view independence. 07.07/07.08, 08.35 and G06.6/G07/G08 consume this foundation without waiting for a mass-client soak.


<a id="todo-06-92"></a>

- [x] **06.92 — Account live producer growth during reversible orphan retention**

<!-- task: {"requires": ["G05", "06.83", "06.84"], "after": [], "priority": 15, "unit": null} -->
  1. **References:** [Orphan growth finding](doc/RESOURCE-LIMITS.md#orphan-growth); [Terminal lifecycle](modules/TERMINAL-LIFECYCLE.md); [E-08](doc/EPICS.md#e-08); [E-11](doc/EPICS.md#e-11).
  2. Reconcile `Module::content_retention_bound`'s promised growth bound with live terminal ownership. `terminal-lifecycle.rs` reserves a fixed extra GiB, but admitted parser/metadata payloads and configurable hyperlink assets can grow beyond that allowance. Measuring current bytes alone does not reserve future growth while a producer remains alive in escrow.
  3. Supply coherent admission and accounting across the provider, removal/grace owner and live input/effect/capture storage. Preserve complete operations with continuation or storage management; a small queue or the historical fixed reserve cannot silently become the logical payload limit. Any explicit retention policy refusal remains local, inspectable and recoverable, preserving already accepted bytes/effects and unrelated producers.
  4. Keep reversible removal/reattachment, final cleanup and unchanged deadlines usable. Include current retained parser capacity, sanitized metadata, owned pending/visible effects, retained hyperlinks and source interests without double counting shared ownership or falsely claiming an unlimited future reserve.
  5. **Done when:** focused tests use a small real grace/admission budget, grow a live orphan through fragmented metadata/asset input, observe exact retained charges and recovery, reattach without data loss or duplicate effects, and release all reservation on cleanup. G06.5/G06.6 and 09.28 consume the repaired ownership boundary.

<a id="todo-06-93"></a>

- [x] **06.93 — Capture configured tmux and compare ordinary-client presentation**

<!-- task: {"requires": ["06.49", "06.51", "06.62", "06.06"], "after": [], "priority": 50, "unit": null} -->
  1. **References:** [Configured visual comparison](doc/VISUAL-PARITY.md); [Default appearance](doc/THEMES-AND-WORKFLOWS.md#default-presentation); [Source inventory](doc/DOTFILES-INVENTORY.md); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10); [E-12](doc/EPICS.md#e-12).
  2. Reuse the existing pane-layout, physical-output and style fixtures to launch isolated real attached tmux and installed Plymux clients at the same declared geometry/terminal profile. Pin the tmux executable and effective author configuration/includes, capture light and dark variants, and record every deterministic fixture adaptation, including fixed clock, identities, content, font and palette. Exclude the separately enabled Git daemon from default comparison without erasing other required status fields; do not execute unrelated source hooks or mutate the author's running servers.
  3. Capture the entire attached-client presentation, including status/window bars, separators, panes and cursor. A producer capture-pane, plain text dump, model rectangle comparison or comparison of Plymux's own renderers is insufficient. Observe real output through one shared terminal observer/renderer, compare complete cells/styles/cursor, and save readable side-by-side and difference images with machine-readable mismatch details and exact source/artifact identities. Different ANSI encodings of the same final presentation are equivalent.
  4. Supply a short initial scene plus reusable split/focus/resize/zoom cases and main/inner source-role, light/dark, local/server and selected width controls. Run representative real captures now against the current client; the later 06.60 owner covers the full applicable source inventory and narrow/wide boundaries. Keep the initial fixture finite and deterministic without making its sizes or glyph set product limits. Undecoded controls or missing fonts produce explicit capture limitations/errors, never silent equality.
  5. Keep harness execution and product parity separate. Valid unequal captures report actual differences and pending owners such as 06.42/06.60; an explicit require-parity mode fails on those differences. Preserve images and mismatch data without blanket expected failures, masks or rewritten reference outputs hiding required behavior. Explicit accepted adaptations and optional missing-provider policy remain reviewable.
  6. **Done when:** the maintained harness produces real configured tmux and installed Plymux captures for both source palettes, validates its comparison mechanism with focused positive/negative cases, and records useful visual differences with reproduction commands and retained artifacts. Missing top bars, native status fields or source-derived defaults remain pending in 06.42/06.60 and do not become a passing parity claim. Reuse this mechanism during those implementations, then G06.5/G06.7 and later applicable gates; it does not wait for Group 07 themes or Group 12 final acceptance.

<a id="todo-06-94"></a>

- [x] **06.94 — Add cumulative configured-reference stages and strict visual regression checks**

<!-- task: {"requires": ["06.93"], "after": [], "priority": 50, "unit": null} -->
  1. **References:** [Incremental configured comparison](doc/VISUAL-PARITY.md#incremental-reference); [Default appearance](doc/THEMES-AND-WORKFLOWS.md#default-presentation); [Source inventory](doc/DOTFILES-INVENTORY.md); [E-07](doc/EPICS.md#e-07); [E-10](doc/EPICS.md#e-10); [E-12](doc/EPICS.md#e-12).
  2. Extend 06.93's real attached-client harness with a simplified but visually representative tmux configuration extracted from the pinned author source. Provide cumulative baseline, geometry, palette and full stages, with source lines and deterministic adaptations identified and not-yet-enabled presentation lines visible as comments. Enable dependency-coherent groups rather than assuming arbitrary individual lines can be uncommented independently. Preserve the complete configured target alongside simpler diagnostic stages.
  3. Export a normal inspectable tmux configuration for deliberate editing and accept that exact edited configuration in an actual test. Retain its bytes, hash and effective options with the selected stage, native configuration and runtime identities. Run only isolated fixture servers; the exported configuration must not introduce the author's unrelated hooks or daemons. Native Plymux configuration uses public installed facilities, never reference-side paint injected into captured Plymux output.
  4. Supply a short initial-scene case for a focused iteration and retain the existing split/focus/input/resize/zoom and width cases. Select source stage independently of light/dark, main/inner and local/server controls; support the same stage identity in explicit native configuration paths. Compare complete terminal cells, resolved visual styles and cursor state without pixel masks, source text rewriting or ANSI-byte equality.
  5. Preserve strict require-parity failure on any covered mismatch or incomplete observation. Record exact commands/configurations for a stage only after a real passing run establishes it, then keep those commands as regression checks while later stages remain diagnostic. Do not automatically promote a passing baseline, bless current product output, suppress required differences or claim all stages already match. The first established passing product stage remains work for the matching presentation owner if this harness lands earlier.
  6. **Done when:** focused fixture/comparator checks and actual configured-client runs prove stage selection, an exported/edited reference and the short strict comparison path with retained identities and truthful equal/different/incomplete outcomes. Harness delivery leaves source-derived product appearance under 06.42/06.60; their owners establish and maintain passing stage commands and close the full required default presentation before G06 acceptance. No new language framework or broad visual matrix is required.

### G06 — First substantial architecture demonstration and public-client gate

<a id="todo-06-95"></a>

- [x] **06.95 — Preserve incremental display state during Prefix, prompt and focus updates**

<!-- task: {"requires": ["06.03", "06.06", "06.13", "06.37"], "after": [], "priority": 10, "unit": null} -->
  1. **References:** [Observed redraw defect](doc/CLIENT-REDRAW-DIAGNOSIS.md); [Incremental interaction contract](doc/CLIENT-PROTOCOL.md#interactive-redraw-progress); [Known issues](doc/KNOWN-ISSUES.md#interactive-redraw); [E-10](doc/EPICS.md#e-10).
  2. Reproduce the ordinary installed client's Prefix indicator, prompt open/type/edit/cancel, keyboard/mouse pane focus and cursor/status changes over unchanged producer content. The inspected client turns a generic dirty flag into regional stream replacement and a physical clear. Preserve the observed 120×36 roughly 550-ms/all-row repaint as a defect baseline, not acceptable latency or evidence that the whole core needs replacement.
  3. Separate local chrome damage, content/geometry changes, presentation ownership changes and genuine resynchronization. Retain valid regional baselines and use metadata-only or precise changed-region updates where applicable; preserve and restore the content under changed/removed chrome. Small UI changes must not clear/repaint unrelated rows, recollect unchanged source or rebuild otherwise reusable layouts solely to update the indicator, command text, focus decoration or cursor.
  4. Keep view/frame/input identities coherent, including partial writes, queued input, stale mouse coordinates, focus-triggered application output, resize/zoom, renderer transitions and real replacement. Preserve exactly-once input and valid physical acknowledgements; do not remove safety checks to make input appear responsive. Synchronized terminal output may supplement correct damage delivery but cannot substitute for eliminating unnecessary work or latency.
  5. **Done when:** focused ordinary attached-client cases show correct complete cells/styles/cursor and prompt restoration with no unrelated full-screen clear/repaint for unchanged-source interactions. Record action-to-feedback and settled-output timing, terminal/protocol bytes, touched regions and relevant provider/layout work on an identified installed build; compare with the recorded defect. Exercise server and local rendering through shared mechanisms and retain complete large-view semantics. Reuse existing fixtures and prepare a small regression case for these actual interactions; G06.3 reuses it. Keep completed 06.03/06.06 evidence as historical scoped results and update the known issue only after verified repair.

<a id="todo-06-96"></a>

- [x] **06.96 — Remove artificial waits from ready regional rendering and continuation delivery**

<!-- task: {"requires": ["06.03", "06.21", "06.73"], "after": [], "priority": 10, "unit": null} -->
  1. **References:** [Redraw and width-dependent latency diagnosis](doc/CLIENT-REDRAW-DIAGNOSIS.md); [Incremental interaction contract](doc/CLIENT-PROTOCOL.md#interactive-redraw-progress); [Resource semantics](doc/RESOURCE-LIMITS.md#interactive-progress); [E-10](doc/EPICS.md#e-10); [E-21](doc/EPICS.md#e-21).
  2. Repair the ordinary loop's idle poll timeout between already-ready physical rows, protocol continuations and acknowledgement/control steps. Use bounded ready-work quanta and actual readiness/deadlines, servicing input, cancellation, other clients and control between quanta. Do not busy-spin when I/O is blocked or monopolize the loop until an arbitrarily large viewport is complete. Yielding for fairness must not automatically sleep for every unit of available work.
  3. Cover the observed width-dependent path: a complete row can exceed the 49,152-byte/4,096-entry packet budgets, become a continued document, and incur a wait for each 4,096-byte read. Preserve complete glyph/style/map/metadata delivery across packet boundaries without a per-piece timer. Review row partitioning, repeated per-cell rendition encoding and continuation/acknowledgement overhead; improve batching or compact reuse where the focused measurements justify it, while preserving negotiated compatibility and bounded live storage.
  4. Keep input progressing against a valid displayed binding while rendering continues. Ensure held input resumes after actual completion, an unchanged/no-op reply, cancellation or successful resynchronization; preserve safe pointer targeting, emergency detach, exact accepted/unaccepted input accounting and an unaffected second consumer. No complete-view barrier is required merely to finish unrelated already-ready display work.
  5. **Done when:** a focused installed reproduction covers 120×36 and 210×66, dimensions on both sides of the real packet boundary, and forced small work/transport budgets. Demonstrate complete output and responsive interaction without idle-timeout delay multiplied by rows or continuation count. Record first/useful-feedback and full-update latency, completion versus timeout, CPU time, waits, bytes and bounded storage, with correct source/hit/cursor identities under short partial-write/stall/cancel/resize cases. The fixture dimensions and timing observations are not product limits; shrinking the demo, raising a fixed viewport/packet ceiling or allocating an unbounded full-view cache does not close the task. Implement independently of 06.95 where useful, then reuse the combined interaction result at G06.3/G06.6 without a broad campaign.

<a id="todo-06-97"></a>

- [x] **06.97 — Use coherent optimized Rust and C profiles in installed product builds**

<!-- task: {"requires": ["04.18", "06.49"], "after": [], "priority": 10, "unit": null} -->
  1. **References:** [Observed mixed optimization](doc/CLIENT-REDRAW-DIAGNOSIS.md); [Installed build profile repair](doc/BUILD-BASELINE.md#installed-optimization); [Native plugins](doc/NATIVE-PLUGINS.md); [E-21](doc/EPICS.md#e-21).
  2. Correct the product packaging path that sets Rust opt-level=3 while using Cargo's development profile, leaving OPT_LEVEL=0 for C terminal adapters and process helpers. Select a coherent optimized distribution profile across Cargo dependencies, C compilation, host/client and first-party modules. Keep intentional development/instrumented profiles explicit and distinct; debug symbols and a directory named debug are not evidence of actual optimization settings.
  3. Preserve required overflow checks, error/panic/FFI boundaries, target/link/runtime policies and native host/module/SDK compatibility. Regenerate build identities, SDK/compiler flags and manifests from actual inputs so old and new artifacts cannot be silently mixed. Apply the policy consistently to shipped hybrid and static-only packaging without disabling runtime configuration or editing engines as an unrelated speed shortcut.
  4. **Done when:** build receipts and compiler/object evidence establish the intended Rust and C optimization for an installed package, and focused startup/PTY/input/renderer checks run against that coherent installation. Record the exact commands/build/configuration and inspect generated flags for supported package modes. Reuse the redraw fixture to distinguish any measured CPU improvement from the separate invalidation/wait defects; rebuilding alone cannot claim 06.95/06.96 fixed. G06.3 and G12 reuse the package identity and applicable evidence; no new whole-platform matrix or long benchmark campaign is required here.

<a id="todo-06-98"></a>

- [x] **06.98 — Identify and fix excessive long-running demo-server memory growth**

<!-- task: {"requires": ["06.49", "06.54", "06.73"], "after": [], "priority": 5, "unit": null} -->
  1. **References:** [Reported demo memory incident](doc/KNOWN-ISSUES.md#demo-server-memory); [Resource ownership and limits](doc/RESOURCE-LIMITS.md); [Compatible rendering retention](doc/CLIENT-PROTOCOL.md#presentation-subscriptions); [E-10](doc/EPICS.md#e-10). The operator reported PID 653068 inside jail2 at about nine hours uptime using 11.2 GiB RAM plus 1 GiB swap; demo files are under `/tmp/plymux-demo-xf59ioqc`. This is reported evidence, not a measured leak diagnosis or a requirement for a nine-hour test.
  2. Preserve available build/configuration/workload metadata and identify the actual retained owners. The incident used the copied installed 06.41 package, native identity `b98390e8e937073b7763962e39530e4af110a6b933f898a9c90b491445bb6f36`; compare that incident path with the current implementation before attributing the growth to any subsystem. Completed 06.95–06.97 redraw/scheduling/build fixes do not establish that this memory incident is repaired. Verify process namespace/start identity before inspecting a still-running instance; PID reuse or missing temporary artifacts must not prevent a fresh isolated reproduction.
  3. Reconstruct the contributing workload with a small controlled idle/output/interaction/attach-detach case or an accelerated reproducer tied to the diagnosed cause. Measure memory over time and across completed cycles, separating server from child processes, live/admitted state from retained capacity, and anonymous/shared/file-backed memory where relevant. Pair RSS/PSS/swap with allocation/ownership accounting to distinguish leaked or indefinitely retained objects, pins/receipts/queues, cache growth, legitimate source/history retention and allocator high-water retention or fragmentation. Do not infer the cause from RSS or elapsed uptime alone.
  4. Trace and repair the responsible allocation/retention/release path, including steady operation, supersession, cancellation and view/client retirement where implicated. Memory must be explained by current admitted data/resources and explicit retention policy, with temporary/derived work reclaimed or reused at its actual lifecycle boundary. Preserve canonical text, accepted input/effects, producer ownership, independent consumers and complete large-view behavior; shrinking views/history, silently truncating results, periodic restart or a larger memory allowance does not fix unexplained growth.
  5. **Done when:** root-cause evidence connects the reported class of growth to a concrete implementation path; a focused regression reproduces the defect or otherwise demonstrates the incident path was already repaired, and an identified current installed build shows the expected bounded/reclaimable behavior under repeated equivalent work and relevant cleanup. Record baseline/peak/post-quiescence memory, growth per completed cycle, retained-owner/live-allocation evidence, commands/build/configuration and any unmeasured limits. Legitimately growing source data is accounted separately; allocator caching is not required to return every byte to the OS. If the old installation cannot run, retain that limitation and verify the corresponding faulty path with a focused controlled case. Update the known issue with actual repair evidence and reuse it at G06.3/G06.6; no broad audit, mandatory nine-hour soak or final Group 12 tuning dependency is required.

<a id="todo-06-99"></a>

- [ ] **06.99 — Make complete themed pane-focus recoloring responsive**

<!-- task: {"requires": ["06.60", "06.95", "06.96", "06.97"], "after": [], "priority": 5, "unit": null} -->
  1. **References:** [Current demo report and acceptance gap](doc/KNOWN-ISSUES.md#themed-focus-repaint); [Incremental interaction contract](doc/CLIENT-PROTOCOL.md#interactive-redraw-progress); [Configured visual comparison](doc/VISUAL-PARITY.md); [E-10](doc/EPICS.md#e-10); [E-21](doc/EPICS.md#e-21). The user reports visible row-by-row repaint when pane focus changes the actual active/inactive backgrounds in the copied 06.98 demo at 210×66, while tmux with the owner's theme redraws very quickly. Preserve the reported behavior and installed identity; this is not a measured attribution to a particular subsystem.
  2. Reproduce the required full-pane recoloring with unchanged producer text, the source-derived light and dark palettes, keyboard and mouse focus, and representative ordinary/wide geometry including the reported size. Compare real attached Plymux and configured tmux under equivalent content, terminal capabilities, geometry and machine conditions. Keep active/inactive dimming, literal application colors, styled text, blank-cell backgrounds and complete cursor/border/status behavior; equal-body-color focus only covers a separate decoration-only case.
  3. Measure first useful focus feedback, complete recoloring, spread of physical row arrival and immediate following-key delivery in a short repeated paired comparison. Attribute time and work through invalidation, provider/source/layout/composition, style encoding, transport requests/continuations/ACKs, client decoding and physical writes; distinguish CPU, readiness/blocking and observer cost before choosing repairs. Preserve exact commands, package/configuration identities, bytes, calls, timings and completed versus timed-out outcomes. Historical pre-06.96/06.97 measurements are not current-build measurements.
  4. Repair the measured bottlenecks through shared server/local rendering and physical-output mechanisms. Reuse unchanged content and derived state where valid, batch useful ready work and avoid redundant per-cell/row encoding, round trips or resource scans where implicated. Preserve bounded live work, continuation for arbitrarily large finite views, independent-consumer/input progress, current focus/hit/cursor authority and exactly-once following input under partial writes or queued updates. Do not disable dimming, erase literal colors, shrink supported views, drop input or weaken safety checks. Synchronized output may improve presentation but cannot substitute for timely completion of the work.
  5. Extend the existing focused interaction fixture with genuine unequal-body-style keyboard/mouse focus and immediate following input in both rendering modes. Keep exact complete cell/style/cursor parity as one assertion and responsiveness as another. Establish and enforce a documented latency criterion from the paired configured-tmux observations on the recorded machine, including full repaint and input response; an eventual-correctness timeout or a faster first row alone is insufficient. Reuse representative packet/partial-write coverage without an exhaustive matrix or long benchmark campaign.
  6. **Done when:** an identified optimized installation preserves the complete configured appearance and delivers prompt whole-pane recoloring comparable to the measured tmux interaction, eliminating the reported prolonged visible sweep. Root-cause and before/after measurements explain the improvement; focused regressions enforce the agreed responsiveness criterion and preserve full style and input correctness. Update the known issue only with verified repair evidence and reuse it at G06.3/G06.6. Completed 06.95–06.98 results retain their scoped meaning; this remaining user-visible defect does not wait for final Group 12 tuning.

<a id="todo-06-100"></a>

- [ ] **06.100 — Deliver configurable rolling retention for live command history**

<!-- task: {"requires": ["06.30", "06.49", "06.98"], "after": [], "priority": 20, "unit": null} -->
  1. **References:** [Live retention contract](doc/COMMAND-HISTORY-RETENTION.md); [Existing accepted-command service](crates/plymux-native/COMMAND-HISTORY.md); [Measured ordinary interaction](doc/DEMO-MEMORY-FOLLOWUP.md); [Resource semantics](doc/RESOURCE-LIMITS.md); [E-10](doc/EPICS.md#e-10); [E-14](doc/EPICS.md#e-14). The current live service intentionally retains ordinary command arguments/results, defaults to no record-count ceiling and rejects new history-bearing commands at an explicit finite quota. Twenty measured focus switches retained twenty ordinary records despite flat RSS. This is an intentional-data retention gap, not a new leak diagnosis or a reason to repeat 06.98's investigation.
  2. Extend the existing public history service with user-configurable retained-byte and record budgets, explicit rolling and preservation policies, finite documented first-party rolling defaults and supported explicit release/pruning. Define scope, ownership and precedence across ordinary logical clients and the trusted server; account for arguments, results, metadata and retained dependencies without double-charging shared payloads or mistaking process RSS for owned bytes. Preserve deliberate existing unlimited/preserve configuration through migration; zero, omitted and disabled values must have documented distinct semantics where they differ. Optional age expiry may complement these budgets, but is not a prerequisite for the usable live path.
  3. Reclaim eligible completed records incrementally under rolling policy, with stable identities and explicit retired/gap observations. A full rolling-history budget must not disable ordinary navigation merely because reclaimable old records remain; preserve exactly-once command effects and required input/control progress. Pending operations, active readers/result transfers and explicitly protected records retain their complete data and independent lifetimes. Keep explicit preservation-mode pressure/admission behavior, with inspection, release, policy adjustment, detach and stop usable under pressure; privacy boundaries must survive pruning and reconnect.
  4. Account for policy reduction, all-protected history, an individual argument/result larger than the retained budget, completion growth after admission and reader release during pruning. Specify truthful admission/retention/pressure outcomes before relying on the budget: never truncate an accepted argument/result, replay effects, revoke another owner's live result or replace a completed command's outcome with an unexplained quota failure. Retained history budgets are explicit data policy; per-turn reclamation and transport quanta are not total command/result size limits. Reclaim or retry when protection is released, and avoid unbounded whole-history scans or repeated full-payload copying on each navigation.
  5. Expose effective policy, retained/protected/pending usage, logical retained bytes versus shared ownership charges, retirement/gap position and actionable pressure through ordinary commands/native access with appropriate owner visibility. Make safe policy updates and configuration reload observable and atomic or explicitly pending, with the previous valid state preserved on refusal. Keep automatic rendering/effect polling outside user command history as established by 06.98, and keep this record stream distinct from 06.57's branching visits and 06.45's structural undo.
  6. Deliver this live policy without a disk store or Group 09 prerequisite. Let 09.22 serialize/restore the same records, ownership and policy rather than inventing a second retention mechanism; 09.19 continues to own durable source/chunk spill and generation reclamation. Existing completed 06.30/06.98 evidence keeps its original scope.
  7. **Done when:** an identified installed build performs repeated ordinary focus/command work beyond a small configured rolling byte/count budget while reclaiming eligible records, retaining complete protected results, reporting retired history and preserving useful commands and unrelated clients. Focused cases cover variable-size results, pending/in-use records, private ownership, policy reduction, explicit preserve mode and release/recovery. Record retained-owner counts/bytes and process memory across equivalent completed cycles, separating real source growth and allocator capacity; flat RSS alone does not prove bounded retained data. Reuse the cases at G06.3/G06.6 and the contribution at 09.22. No broad audit, generic quota framework, long soak or Group 12 tuning dependency is required.

<a id="todo-g06-1"></a>


- [ ] **G06.1 — Run the combined demonstration from a fresh server**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Execute 06.12 and assert S-01/S-02/S-03/S-04's live ownership/move behavior, S-08/S-16 native publication, S-12 client parity, S-20 both annotation modes, and S-22/live S-23 entry.
  3. Verify enough inline text changes real-source line breaks, overlays do not, source-only export is unchanged, and PIDs/resource IDs survive entry/view creation/moves.
<a id="todo-g06-2"></a>

- [ ] **G06.2 — Stress clients and protocol synchronization**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Run a short, reproducible integration workload covering two clients, two views on one connection, a slow/stalled subscriber, partial I/O, independent resizes, stale mouse frames, capability differences, disconnect/reconnect, and zero-client intervals.
  3. Assert bounded queues, consistent snapshots/revisions, no repeated effects, and complete authoritative output despite skipped presentation frames.

  4. Exercise 06.53's supported source/semantic/leaf-surface/composite subscription changes during real output, including cancellation or disconnect during replacement snapshot assembly. Verify coherent baselines, source/annotation equivalence, no duplicated effects and continued service for unrelated subscriptions. Use the maintained local-rendering path as well as server-composed delivery; reuse this result at G06.3.
  5. Reuse 06.58/06.59’s bounded installed case: a retained nonvisual connection exchanges several commands and metadata watches while visual clients continue, then stalls or reconnects. Verify no implicit view/PTY/frame subscription, fresh coherent snapshots, explicit overflow/conflict outcomes and no stale or repeated write effects.
  6. Reuse 06.62’s rich/limited-client style and cursor cases through real frame streams, including style-only deltas, source/history reflow, cursor-owner changes and bounded slow/resync transitions. Shared semantic attributes/underline colors remain complete, producer TERM/query authority is stable and no client’s fallback changes another client’s result.
  7. Reuse 06.71’s real nonvisual control-client framing/notifications and per-stream pause/resume, including an independently addressed view size, read-only case, bounded stalled stream and fresh reconnect baseline. Other viewers and canonical capture continue; no paused consumer silently changes the producer or forces unlimited retention.
  8. Reuse [06.72](#todo-06-72)'s installed 210×61 split/zoom/unzoom and deliberate frame-limit recovery cases. Confirm the client remains connected, rejected/superseded storage is released, input uses a current mapping exactly once, and another client and both producers continue. Re-run only where intervening integration changes invalidate the focused evidence.
  9. Reuse [06.73](#todo-06-73)'s large-view delivery cases under small work/packet budgets: complete the requested dense viewport across multiple regions/chunks, preserve large sparse extents and current source/hit/cursor identities, and exercise partial delivery, resync and a second independent client. Successful rejection at a larger fixed size is not large-view acceptance; actual exhaustion/recovery remains a distinct case.
  10. Reuse [06.74–06.81](#todo-06-74) cases for complete topology/discovery, explicit runtime admission, lossless input, full literal launch/configuration values and long grapheme/range handling. Use small work/page budgets with finite logical workloads beyond former caps. Assert full membership/output/effect counts, current identities, cancellation and independent service; a graceful rejection of an ordinary supported workload is not successful delivery. Reuse 06.65 retained-export and 06.73 progressing-transfer evidence; no extra broad campaign is prescribed.


<a id="todo-g06-3"></a>

- [ ] **G06.3 — Audit ordinary access and performance**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24).
  2. Compare both clients' public operations and inspect production dependencies for private rendering/entry/annotation paths.
  3. Measure input-to-frame latency, protocol output volume, full repaint frequency, source/copy counts, and per-view costs against prior gates.

  4. Use 06.53/06.54's installed client/library path to measure short representative compatible-consumer, differing-composite/shared-leaf and private-overlay cases. Record provider/layout work, copied/encoded bytes, retained source/frame/map memory and bounded release after divergence or a stalled consumer. Verify separate per-view identities and hit maps; do not infer sharing from equal screenshots or require a client-count migration rule, shared-memory transport or a separate renderer process.
  5. Reuse 06.73's bounded working-storage and progress measurements while increasing logical extent and varying dense/sparse demanded regions. Inspect the entire projection/composition/encoding/client path for hidden whole-view allocations or page/cell ceilings; verify local/server/shared parity without repeating valid installed cases or requiring constant total repaint time.

  6. Reuse [06.95–06.97](#todo-06-95)'s identified installed-build evidence for Prefix/prompt/focus damage, useful-feedback/full-update latency, packet-boundary continuations and coherent Rust/C optimization. Confirm that unchanged-source UI edits preserve the physical baseline, ready work incurs no per-row/per-piece idle sleep, input/control remain usable and supported view sizes remain unrestricted by fixture dimensions. These known defects are repaired in their implementation tasks before this gate; later 12.11 tuning does not defer them. Distinguish elapsed waiting from CPU work and timed-out observations from completed updates.

  7. Reuse [06.98](#todo-06-98)'s focused memory-growth attribution and repair evidence for the reported long-running demo incident. Check retained ownership, memory growth across equivalent completed cycles and lifecycle reclamation alongside process memory, separating legitimate data retention from unexplained accumulation. Do not substitute a restart, arbitrary truncation or a repeated nine-hour campaign for the concrete repair.

  8. Reuse [06.99](#todo-06-99)'s paired configured-tmux evidence for required whole-pane active/inactive recoloring. Check actual unequal light/dark body styles, full-update and following-input responsiveness, complete cell/style/cursor equality and the recorded latency regression criterion. Decoration-only focus or eventual completion does not stand in for this interaction; preserve large-view and independent-consumer progress.

  9. Require the [full-stage visual ratchet](doc/VISUAL-PARITY.md#required-ratchet) through `scripts/visual-parity-check.py --ratchet` on the applicable coherent installation, reusing current passing focused evidence. Its full native initial scene covers both palettes/main/server at 96×26 with complete cell/style/cursor equality; a weaker stage, custom configuration or diagnostic successful exit cannot substitute. Add affected transition/width/local-renderer cases where needed and keep 06.99 responsiveness evidence separate. The fixture dimensions do not limit supported views, and adjacent gates do not require duplicate runs.

  10. Reuse [06.100](#todo-06-100)'s focused live-history evidence: repeated ordinary commands across configured byte/count budgets keep eligible rolling history reclaimed and navigation usable, preserve pending/read/protected results and owner privacy, and report explicit retirement/pressure. Distinguish bounded retained data from an allocator RSS plateau; persistence integration stays with 09.22.


<a id="todo-g06-4"></a>

- [ ] **G06.4 — Verify real Prefix dispatch and byte ownership**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [E-25](doc/EPICS.md#e-25).
  2. Run the live-routing subsets of both S-24/S-25 modes with real applications in nested workspaces, two clients, and an interior root entered by name.
  3. Assert every command reaches the displayed workspace/occurrence and up/down follows the focused branch only. Under both Prefix strategies, verify default `PREFIX+s` toggles sessions A/B repeatedly and `PREFIX+S` opens the initiating context's session picker; preserve case and other-client navigation. Cover a missing/deleted previous target without structural mutation or input leakage.
  4. Use controlled timing, rapid typeahead, cancellation, literal forwarding, focused-child replacement, and move/delete races; compare application byte counts and unrelated-view state.
  5. Repeat during G08 plugin interactions and G10 restore.
     - **Exit:** M-2's real architecture proof includes both Prefix strategies through public clients; application-view, full Vim/plugin interaction, and durable restoration requirements remain open.

<a id="todo-g06-5"></a>

- [ ] **G06.5 — Exercise empty-install startup and the complete ordinary command path**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime/command contract](doc/RUNTIME-AND-COMMANDS.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [E-10](doc/EPICS.md#e-10); [E-11](doc/EPICS.md#e-11); [E-24](doc/EPICS.md#e-24).
  2. Start from empty configuration/state directories and real executable entrypoints; explicitly start/create the first workspace/shell, attach, create/select/move supported containers/content, split another view, and detach/reconnect without fixture-only graph mutation.
  3. Load custom configuration, inspect effective options/bindings, invoke ordinary CLI queries/mutations/plugin commands, and verify error/exit-status contracts for invalid configuration, wrong targets, unavailable servers, and failed launches. Compare the shipped defaults/help with 06.31's effective source inventory, exercise representative native workflow translations including `PREFIX+s`/`PREFIX+S`, and verify override/reset provenance from installed assets without the dotfiles checkout. Reuse applicable G06.4/G06.7 results.
  4. Compare equivalent CLI, terminal, and non-TUI operations against the capability ledger; include two endpoints, an interior target, and repeated occurrences of one resource.
  5. **Done when:** all currently delivered production commands are reachable through normal interfaces, required not-yet-delivered commands remain explicit, and the installed-product path can replace the fixture setup in later gates.

  6. Exercise structured status at all four hierarchy levels, collapse/expand, the ordinary tree application, and branching structural undo through public controls. Select each leaf sizing policy. Compile and relocate two configurations with different static plugin closures, and launch applications from actual cwd/environment through direct and cooperating Bash/Zsh/fish paths; inspect catalogs, targets and exactly-once launch outcomes.

  7. Exercise 06.50's maintained single-pane resource browser across actual homes, preserving running producers through switching and stale/deleted selections. Run 06.51's concrete tmux-style split/rounding/minimum/border/resize/zoom/order/mouse cases on the installed tiled interface, reusing focused reference evidence rather than launching an unchanged-tmux campaign.
  8. Use installed [06.55/06.56](doc/SHELL-INPUT.md) paths to draft during a positively classified no-keyboard-input job, forward interactive/TUI and unknown defaults, maintain independent per-view manual choices through same-process report expiry, reset them on a new process launch, change active routing and hand off only to a verified shell editor without submitting. Exercise [06.57](doc/NAVIGATION-HISTORY.md) back/forward/branch and bookmark controls with no duplicate visit recording. Reuse focused task evidence and ordinary shell/tree/client entrypoints.
  9. Exercise 06.58 scoped set/get/unset/list/watch through one-shot CLI and 06.59’s retained nonvisual connection with explicit server and typed targets. Verify literal mixed-case/space values and stale/deleted targets. Select 06.60/06.61’s installed source-derived defaults and all three theme policies; inspect configuration/source/fallback and prove useful startup without dotfiles, a repository or the Git daemon. Reuse focused task cases; 11.17’s complete daemon example belongs to G11.
  10. Exercise 06.62’s installed attribute/decoration inventory and cursor shape/blink/color/visibility/default controls through real application output and ordinary UI/status providers. Inspect semantic values and actual client output for representative combinations, resets, focus changes and a background producer attempting cursor updates; reuse the focused reference cases rather than running an unrelated terminal conformance campaign.
  11. Exercise [06.63](doc/BUFFER-MANAGEMENT.md#delivery) create/show/replace/append/rename/edit/cancel/commit, byte-exact load/save, sorting/manual reorder and selected/tagged paste/delete through installed ordinary controls. Use 06.64’s crosswalk to exercise the actual Group 06-owned capture/pipe, sequence/job/wait, access/lock/activity, chooser/utility, environment/linking, format and control-client workflows from 06.65–06.71. Reuse each owner’s focused cases and report later engine/durable/native rows as pending until their real gates.
  12. Reuse [06.93](doc/VISUAL-PARITY.md) and the executed 06.42/06.60 focused captures for actual installed light/dark default appearance. Check required source fields, top bars, configured separators/styles and a representative width boundary using the recorded baseline and accepted adaptations. A successful diagnostic harness with unresolved required differences is not passing default-appearance evidence; rerun only when installed inputs or affected behavior invalidate the earlier result.


<a id="todo-g06-6"></a>

- [ ] **G06.6 — Exercise runtime, transport, and physical terminal interruption**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime/terminal contract](doc/RUNTIME-AND-COMMANDS.md); [Ordinary clients](doc/CLIENT-PROTOCOL.md); [E-10](doc/EPICS.md#e-10); [E-21](doc/EPICS.md#e-21).
  2. Run production codec tests for fragmentation, malformed messages, unsupported versions, cancellation, disconnect, partial writes, resync, and duplicate/retried side-effecting requests over real sockets/processes.
  3. Combine sustained producers, slow clients, configuration changes, child exits, empty/no-client server state, concurrent startup, stale endpoints, and orderly/forced-stop policy; check queue, resource, and endpoint ownership.
  4. Exercise physical suspend/resume, signals, server disappearance, no-TTY commands, and attach initialization failure; inspect terminal restoration and application byte/effect counters, including clipboard/paste where supported.
  5. **Done when:** ordinary operation survives supported interruptions with bounded state, accurate diagnostics, no duplicate application effects, and restored physical-terminal settings. Durability-specific stop/restart assertions close with 09/10.

  6. Use bounded cases for owned native work completing after view/application deletion, orphan grace/undo deadline races, and shell-promotion cancellation/signals/failure. Exercise 06.48's explicitly supported existing-job handoff separately, recording process, PTY, process-group, input and reaping owners; unsupported jobs are explicit outcomes, not a passed adoption case.
  7. Exercise shared classification changes independently of active review/prompts, default-following versus manual behavior in two views, same-process report expiry and new-process reset overriding an earlier manual choice even while input is masked. Returning from a temporary interaction restores the current per-view behavior without recomputing it. A default-selected draft editor cannot block reset; future typing follows the new active behavior while its old text stays recoverable. Keep interrupts reachable and race handoff against job change, existing shell text, disconnect and uncertain acknowledgment; no duplicate insertion, auto-execution or retargeted old input. Use 06.55/06.56 focused counters and real shell adapters; G08.6 adds all selected-engine editor intersections, including full Vim modes.
  8. Include 06.62’s cursor and attribute state in partial-write/superseded-frame, interrupted attach, detach, suspend/resume and reconnect cases. Verify complete encoder boundaries, actual-state caches, restored cursor/color/defaults and no replayed input or duplicate replies. Reuse the same bounded lifecycle cases used by 06.21 and the earlier paragraphs.
  9. Reuse bounded 06.65–06.71 failure cases for pipe/job EOF and cancellation, synchronization wake/lock ownership, lock-command failure, stale timer/format completion, nonvisual stream pause/disconnect and uncertain effects. Inspect real input/process/queue ownership without duplicate launches or blind command/paste retries; no separate broad upstream campaign is required.
  10. Reuse 06.76 saturated-admission management and 06.77 rejected-middle-paste/partial-write cases. Inspect/stop/detach/release remains usable under explicit quota, and paste outcomes distinguish intact completion, rejected admission and already-delivered prefixes without replay or silent missing chunks. Record actual accepted/delivered bytes and producer identities.
  11. Reuse 06.82–06.87 focused cases for producer policy, resumable terminal asset pressure, preserved rejected-string framing, duplex control progress, retained large/slow job results and complete final removal. Include 06.76 cumulative receipt retirement and 06.63 metadata-only large-buffer operations at their applicable gates; real policy denial stays distinct from successful beyond-old-boundary operation. Do not rerun unchanged broad suites for each repair.
  12. Reuse [06.88–06.91](#todo-06-88) focused complete source construction, lifecycle/publication pressure, stale/cancelled completion and source-anchor fan-out evidence in the ordinary integration path. Assert full bytes/membership/revisions, accurate per-operation effects and unrelated producer progress, including release/retry under small budgets. Keep genuine corruption/panic outcomes distinct; no repeated global audit or additional broad campaign is required.
  13. Reconcile the [06.93 wide configured-capture shutdown observation](doc/06-93-EVIDENCE.md): 18 inner-role captures finished, but the installed helper reported `shutdown_outcome_unknown` with phase `cleaning` before fallback cleanup. Distinguish the helper's five-second observation window from an actual product cleanup stall; retain the uncertain receipt and inspect the same owned server/process/endpoint identities through a declared wait policy. Verify ordinary shutdown and accurate final outcome without treating forced fallback as graceful success or rerunning a broad visual matrix. Also retain the [full-ratchet cleanup observation](doc/VISUAL-RATCHET-EVIDENCE.md): both initial scenes matched, but the light fixture's server-stop subprocess exceeded its five-second helper deadline; one unchanged retry passed in 8.675 seconds. The initial receipt remains a failed observation with an undiagnosed cause. Reconcile it through this same bounded shutdown/owned-identity check; the retry does not retroactively establish graceful success for the failed run.

<a id="todo-g06-7"></a>

- [ ] **G06.7 — Verify private auxiliary presentation and multi-session client views**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [S-28](doc/SCENARIOS.md#s-28); [S-29](doc/SCENARIOS.md#s-29); [E-28](doc/EPICS.md#e-28); [E-29](doc/EPICS.md#e-29).
  2. After all Group 06 implementation and focused checks finish, exercise two ordinary clients of one session/pane with independent switchers/buffer surfaces. Change default/mismatched sizes and client presentation while underlying output and other views continue. Inspect the corresponding per-client server state through ordinary services to prove the server manages each interaction regardless of client rendering choice.
  3. Use one real connection subscribed to two distinct sessions, plus repeated views; verify different windows selected in one session and different zoom/layout/text flows over the same window without duplicate resources.
  4. Exercise explicit switch/open/subscribe/paste targets, stale candidate/model/geometry revisions, focus changes, temporary preview ownership, slow streams, resync/unsubscribe, cancel, and disconnect using public services. Include default `PREFIX+s` previous-session alternation and `PREFIX+S` private picker entry with two independent initiating contexts, retaining unrelated subscriptions and actual homes. Reuse G06.4's relevant case/target evidence.
  5. **Exit:** S-28/S-29 live assertions pass with independently addressed content/UI and no private input-state leakage or shared geometry. Reuse applicable G06.2/G06.6 evidence; durable cases belong to G09.5 and final installed acceptance to G12.

  6. Show different status placement and collapse state for the same workspace/session/window/pane content in two clients, plus independent tree application views. Inspect unchanged opposite-view state and lazy contribution/layout counts under hidden and visible edits, including a deep hierarchy without a hard depth restriction. Use a short representative measurement to show status/tree rendering does not dominate normal composition.

  7. Operate tiled and floating views over the same real resources through 06.51/06.52, with independent stacking/focus and geometry. Drag/resize/raise a partly obscured pane, expose old regions and cancel a drag or send a stale coordinate; verify repaint, topmost input routing, other-view isolation and unchanged actual homes/producers. Include an independently presented resource selector and the local-rendering mode from 06.53.
  8. Exercise 06.57 visit trees in two independent navigation contexts: branch after back, choose retained forward history, rename/move targets, close a view and explicitly reopen its still-live target, then delete an ancestor target. Verify node contraction preserves surviving descendants/order and a valid current cursor, node pruning differs from branch pruning, retention/bookmarks obey bounds, and history never pins or recreates a producer.
  9. Inspect 06.60 top window-list bars at every represented workspace depth, including a deeper fixture, interior entry and independent configured placement. Exercise 06.61 fixed, scheduled/solar and gradual policies with controlled time/location inputs, a profile representing a remote locale, manual override and missing-location fallback. Reuse focused timing cases and lazy-composition counters; do not require wall-clock waits or impose a hard depth limit.
  10. Operate 06.63’s two independent buffer pickers with different sorts/filters/tags, a shared manual reorder and a conflicting edit; only explicit collection/payload mutations affect authorized shared data. Exercise 06.68’s chooser/batch/menu/popup/customizer surfaces and 06.69 linked/grouped-session memberships with independent selected windows, geometry and focus over unchanged producers.
  11. Reuse the [configured visual fixture](doc/VISUAL-PARITY.md) for the new two-client, nested/direct-entry and independent-placement intersections. Observe complete attached composition, relevant status fields/styles, clipping and focused cursor, retaining the other view's expected presentation. Source tmux layouts provide comparable flat/main/inner baselines; deeper Plymux hierarchy behavior uses explicit expected values, not a fabricated tmux equivalent or repeated full matrix.


<a id="todo-g06-8"></a>

- [ ] **G06.8 — Verify private buffers and individual common publication**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [S-30](doc/SCENARIOS.md#s-30); [E-30](doc/EPICS.md#e-30); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. After Group 06 implementation finishes, verify common creation with private mode false, opt-in private buffers for each of two clients, common-plus-own-private listings, and rejected cross-client private ID/name fetch/events/completion/paste. Include generic command history/inspection so recorded buffer arguments/results do not bypass live scope rules; G09.5 covers their durable records.
  3. Publish one private buffer through ordinary commands/picker UI, test common-name collision, stale revision and retry, and prove all other private buffers remain private. Changing the default must not reclassify existing data.
  4. Close a picker, switch windows, resize/zoom views, and disconnect, fresh attach, and explicit logical-client resume; buffer lifetime and privacy must not follow transient surface lifetime accidentally. Fresh clients cannot claim retained private buffers through a profile alone; common buffers are available server-wide across subscribed sessions.
  5. **Exit:** S-30 live behavior passes through real terminal and semantic clients with shared service semantics. Reuse focused service evidence; G08 adds register integration and G09.5/G10/G12 add durable cases.
  6. Apply the complete 06.63 buffer workflow to common and each client’s private collections: name queries, exact byte transfers, edit drafts, rename, manual order, filtered/tagged actions and default-paste selection all retain owner checks. Include a draft whose private target becomes common before commit and a deleted/renamed tagged target; stale effects cannot publish draft text or substitute another row.


<a id="todo-g06-9"></a>

- [ ] **G06.9 — Delivery completion: usable installed multiplexer through ordinary clients**


<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [Client surfaces](doc/CLIENT-SURFACES.md); [Prefix routing](doc/PREFIX-ROUTING.md); [E-10](doc/EPICS.md#e-10); [E-24](doc/EPICS.md#e-24); [E-25](doc/EPICS.md#e-25); [E-28](doc/EPICS.md#e-28); [E-29](doc/EPICS.md#e-29); [E-30](doc/EPICS.md#e-30).
  2. **Delivered result:** a user can install Plymux, start an empty server, create shell content, operate nested workspaces, configure commands/bindings, attach/detach/reconnect, and stop through normal executable entrypoints. Terminal and independently built non-TUI clients use the same public services.
  3. The installed path includes named interior entry, both Prefix strategies, independent windows/zooms/layouts/flows, and multiple session subscriptions on one connection. A client presents its server-managed switcher/buffer UI at its chosen size while other clients continue their own interactions.
  4. Common-by-default buffers, opt-in private creation, and individual publication work through ordinary commands/UI. Runtime interruption, slow subscribers, stale input, failed launches, and terminal restoration have bounded, explicit outcomes without duplicate application effects.
  5. **Close when:** all Group 06 implementation items and G06.1–G06.8 establish this usable installed multiplexer and close its currently owned capability rows. Full cooperative application views, Vim/tools, durability, and templates retain their required Group 07–11 deliveries.

  6. The delivered path also includes native application/work ownership, structured status at every hierarchy level, view-local collapse, an ordinary tree application, structural undo with bounded orphan grace, compiled configuration/static reachability and Bash/Zsh/fish launch promotion. Record 06.48's separately supported adoption behavior and limits; none of these additions reclassifies completed native component evidence as installed product acceptance.
  7. 06.49 provides earlier focused installed-path evidence while this full combined-delivery gate remains open. Application/persistence consumers may proceed under explicit interface dependencies; 06.48 is scheduled after G09.6. Every Group 06 implementation item still finishes before any G06 gate closes.

  8. The combined delivery includes 06.50–06.54: flat accessible content discovery and a maintained single-pane interface, the concrete tmux-style pane contract, ordinary independent floating layouts, working local/server presentation choices and compatible render reuse with bounded copy/retention costs. All are pending required additions under D-29; completed Group 03/05 component evidence remains supporting evidence only.
  9. Required Group 06 delivery includes 06.55/06.56's cooperative contextual routing and independently usable pending-command editor with safe unsubmitted handoff, plus 06.57's branching visit history and ordinary controls. Their live implementation and G06 evidence precede closure; 08.31–08.41 subsequently complete required profile-selected Vim/Emacs/nano editing across all Plymux text editors before G08 closes; Vim retains its full initially-Insert command editors. These named consumers use the working Group 06 services; full G06 does not depend on full G08, and the later engine integrations remain required delivery obligations.
  10. D-35 required delivery includes 06.58–06.61: scoped metadata and coherent public commands, retained nonvisual command/watch connections, installed dotfiles-derived palettes/status with top bars at each applicable workspace depth, and three ordinary fixed/scheduled/gradual theme plugins. Group 07 completes final cascade/application intersections and 11.17 later supplies the installed Git-daemon example; neither is a reverse prerequisite for these live Group 06 services.
  11. D-36 requires [06.62](#todo-06-62)’s actual text-style and cursor presentation path through ordinary terminal and semantic clients. Stored parser/rendition state or position-only cursor support does not close the installed capability; later G07/G08/G09/G10/G11/G12 consumers retain their complete feature-specific intersections without becoming reverse prerequisites for Group 06.
  12. D-37 requires 06.63 complete buffer management, 06.64 live Group 06 parity closure and 06.65–06.71’s concrete upstream-equivalent workflows. Source inventory production alone closes none of them. Later engine, persistence/package, SDK and native-client rows remain explicitly required at their owning gates; final all-group parity is certified at G12, not by this earlier installed delivery.


## 07 — Real application views, themes, and complete live annotation policies

**Scope:** E-09, E-12; complete E-23/E-24 live intersections and 07.12's separate embedded-application proof. Start from completed 06.49 and usable 06.41/06.33 application/input contracts, not the whole G06 gate; complete each named entry/status/tree/configuration consumer before its G07 integration. [Plugin applications](doc/PLUGIN-APPLICATIONS.md) distinguishes the external Neovim client from application code embedded in the server. Read [themes/workflows](doc/THEMES-AND-WORKFLOWS.md). Resolve Q-06, Q-10, and remaining live Q-14/Q-15 policy. The real-tool spike starts in 05/06.

<a id="todo-07-01"></a>

- [ ] **07.01 — Specify cooperative application-model and view capabilities**


<!-- task: {"requires": ["06.49", "06.41", "06.33"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Architecture](doc/ARCHITECTURE.md); [E-09](doc/EPICS.md#e-09). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Distinguish one shared application/model identity from independent application-view contexts, windows, dimensions, cursor/scroll/focus, and input targets.
  3. Define lifecycle, shared edits, stale-frame handling, errors, and reconnect behavior through ordinary providers.
  4. Reuse the synthetic provider to exercise the contract, then state exactly what must be proved by a real tool.
  5. Extend the shared application/model/view identity, ownership and completion foundation supplied by 06.41 with the selected external cooperative application's capabilities/transport. Do not make the earlier native foundation depend on this later real-tool contract or create a second model/view authority. 06.49 supplies initial installed clients; consume later Group 06 features when their concrete integrations need them.
  6. Specify simultaneous distinct external Neovim instances under one server/plugin, each with its own shared model and multiple views. Scope connection/request state, capabilities, editor-local handles and process/connection generations by application instance; identical paths or local IDs never merge separate editors. Define explicit instance selection and process ownership, with input/focus coordination contained within each instance.


<a id="todo-07-02"></a>

- [ ] **07.02 — Prove a pinned real-tool integration, starting with Neovim**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Architecture](doc/ARCHITECTURE.md); [E-09](doc/EPICS.md#e-09); [Accepted defaults](doc/DECISIONS.md#d-18). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Select a concrete application build/configuration and demonstrate simultaneously independent application windows/view contexts over shared buffers, distinct dimensions, focus, and input.
  3. Determine whether existing APIs suffice and implement/document necessary adapter changes or permitted small third-party patches. Record their pinned baseline, patch purpose/provenance, reproducible build, focused behavior proof, and update/removal procedure.
  4. Multiple attached UI connections alone are insufficient.
  5. If the candidate fails, retain the evidence and implement another supported path without closing E-09 early.

  6. The required Neovim plugin is a client of an external Neovim instance and presents its application views as native Plymux panes. Candidate failure means adapting the client/API path or using an admitted patch; another editor cannot replace the required Neovim delivery. Prove the actual shared-model/independent-view semantics over that process's supported API; linking the client into the server does not embed Neovim itself. 07.12 owns the separate native embedding proof.
  7. Extend the pinned proof to two concurrently connected Neovim processes with multiple views each, overlapping local handles and the same filename containing different dirty text. Prove independent instance mode/configuration, correctly addressed input/redraw and one-instance disconnect/restart while the other remains usable. Two is a representative fixture, not an instance limit; preserve 05.13 as historical one-process evidence and retain the independent-view proof within each process.
  8. Prepare the pinned fixture for the installed same-Plymux-window case in S-06/G07.4: two views of each of two Neovim instances. The early RPC proof alone does not verify native Plymux pane composition; 07.09/07.10 supply that path. See [same-window coverage](doc/PLUGIN-APPLICATIONS.md#neovim-panes-in-one-window).


<a id="todo-07-03"></a>

- [ ] **07.03 — Deliver the real application-view provider**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.09", "07.10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Architecture](doc/ARCHITECTURE.md); [E-09](doc/EPICS.md#e-09); [Accepted defaults](doc/DECISIONS.md#d-18). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Package the successful adapter/configuration and any required patched application build or reproducible dependency recipe with public capability reporting, shared edit propagation, independent view state, and reconnect/close/error handling.
  3. Assert one logical model per external application instance and no duplicate application launch when opening views of that instance; distinct concurrent instances retain distinct models.
  4. Distinguish this provider from the later Neovim checkpoint participant: independent viewing and dirty-buffer restoration are separate deliverables.
  5. Package simultaneous multiple-instance use, including attach to existing editors, explicit new-instance launch and multiple native pane views of each. Expose instance selection and lifecycle diagnostics through ordinary controls; the installed plugin cannot rely on a singleton connection or a one-editor-only configuration.


<a id="todo-07-04"></a>

- [ ] **07.04 — Decide property-wise theme selectors and precedence**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "06.60", "06.61"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-09](doc/EPICS.md#e-09); [E-12](doc/EPICS.md#e-12).
  2. Resolve Q-10 with expected-value examples for hierarchy levels, any supported depth/kind selectors, ancestor/node-ID declarations, partial descendant overrides, and view overlays.
  3. Distinguish unspecified, explicit assignment, and reset.
  4. Decide which properties affect only paint versus layout.
  5. Preserve required hierarchy and node-ID scope without accidentally adopting every proposed selector convenience.
  6. Apply [D-35 theme policies](doc/THEMES-AND-WORKFLOWS.md#theme-policy-plugins) from 06.60/06.61 to the final selector/provenance contract: source-derived roles and top placement are defaults, clock/location policy has a declared ownership or view/profile scope, and per-view automatic/manual choices do not overwrite another occurrence.


<a id="todo-07-05"></a>

- [ ] **07.05 — Implement the ownership theme cascade and provenance**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.04"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-09](doc/EPICS.md#e-09); [E-12](doc/EPICS.md#e-12).
  2. Resolve each property along the actual ancestry chain and expose the declaration that supplied its effective value.
  3. Reparenting updates inherited defaults but preserves explicit local declarations.
  4. A directly entered interior workspace or reference occurrence retains its real ancestor-derived base theme even when those ancestors are outside the visible view root.

<a id="todo-07-06"></a>

- [ ] **07.06 — Implement view overlays and late style resolution**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.05", "06.62"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-09](doc/EPICS.md#e-09); [E-12](doc/EPICS.md#e-12).
  2. Resolve view overlay inheritance and semantic roles independently for each occurrence, including shared annotation styles.
  3. Preserve explicit application colors unless an explicit transformation is selected, and keep producer palette/query answers coherent.
  4. Support direct declaration writes plus publication and managed edits over the same state.
  5. Scope repaint/layout invalidation accurately during combined moves/theme edits.
  6. Integrate all three 06.61 policies with independent view overlays and final role resolution. Gradual color updates remain paint-only unless an explicitly changed property affects geometry; explicit application colors retain their declared treatment and local/remote profiles retain their own effective clock/location and override state.
  7. Apply the final cascade to [06.62](doc/TEXT-STYLES-AND-CURSORS.md#style-model) complete combinable attributes, underline styles/color and configured cursor roles without losing explicit default/reset or application provenance. View-specific capability fallback follows semantic resolution; hidden or background providers cannot override the focused context’s cursor merely by publishing style changes.


<a id="todo-07-07"></a>

- [ ] **07.07 — Finalize annotation interaction and namespace lifecycle**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "05.14", "06.34", "06.81", "06.91"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Virtual text](doc/VIRTUAL-TEXT.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-23](doc/EPICS.md#e-23); [E-24](doc/EPICS.md#e-24); [E-12](doc/EPICS.md#e-12).
  2. Resolve Q-14's supported placement/priority/clipping, anchor affinity, annotation-only hit outcomes, explicit activation, source versus decorated export, and durable/derived/ephemeral defaults.
  3. Implement namespace disable/removal, stale async result rejection, and bounded anchor pins.
  4. Keep saved user contributions distinguishable from recomputable diagnostics.
  5. Publish precise contracts to 08/09/10 rather than making those consumers infer behavior from cells.
  6. Keep source-scoped and per-view annotation policies composable with 08.33's effective edit-document layer: raw-backed anchors map through edits, inserted spans retain distinct provenance, and deleted anchors never silently retarget. Establish the public mapping/lifecycle contract here; actual edit-layer/raw-effective rendering and tool integration belongs to 08.09/08.33/08.36 after Group 07, so G07 does not depend on completing Vim.

<a id="todo-07-08"></a>

- [ ] **07.08 — Complete cross-client annotation and entry behavior**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.06", "07.07", "06.07", "06.09", "06.10", "06.11", "06.91"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Virtual text](doc/VIRTUAL-TEXT.md); [Named workspace entry](doc/WORKSPACE-ENTRY.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-23](doc/EPICS.md#e-23); [E-24](doc/EPICS.md#e-24); [E-12](doc/EPICS.md#e-12).
  2. Verify source-anchored overlays follow inline shifts, view-local visibility/styles remain independent, and shared namespace edits fan out once.
  3. Declare provenance for application-originated versus Plymux annotations to prevent duplication.
  4. Finish live entry/profile handling under themed moves/renames, simultaneous resume, and deletion/name reuse.
  5. Live entry must work with persistence disabled.

<a id="todo-07-09"></a>

- [ ] **07.09 — Complete the production application model and view lifecycle**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.01", "07.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-09](doc/EPICS.md#e-09); [Q-06](doc/OPEN-QUESTIONS.md#q-06). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Turn the successful pinned real-tool path into shipped native provider and application-side adapter code, including the required Neovim client plugin connecting to an external Neovim process and composing its API-provided views into native Plymux panes. Implement installation/bootstrap, compatible application-version checks, registration, model/shared-document identity, application-native view/context identities, and capability reporting.
  3. Implement creating, sizing, focusing, hiding, closing, and reopening multiple application views over the same model, including repeated occurrences in one client. Destroying a view must not destroy shared buffers or launch a replacement application implicitly.
  4. Connect actual application window/document mappings and input contexts to Plymux source anchors and view occurrences; provide complete lifecycle/error cleanup rather than relying on demonstration-specific setup.
  5. Publish startup prerequisites, required adapter/upstream changes, and a supported configuration that users can launch through normal content/template commands.
     - **Done when:** an installed client opens and independently operates two actual application views without test harness construction, and close/reopen/hidden operation preserve their declared model and resource identities.

  6. For the Neovim path, ship the ordinary Plymux client/plugin for the external Neovim process and identify each pane/view binding to its actual application-native context. Preserve the external process/model across view closure; embedded server application code remains the separate 07.12 capability.
  7. Implement concurrent distinct Neovim instance registration, launch/attach, enumeration/inspection, explicit instance selection, independent view binding, detach and ownership-aware stop. A shared model belongs to one external instance, not the plugin globally. Closing a view or connection does not implicitly terminate its editor, and attaching an existing process does not acquire termination ownership. Instance count follows actual resource/admission policy, without a fixed one- or two-instance maximum.
  8. Add focused lifecycle coverage for simultaneously visible sibling Neovim panes in one Plymux window, both multiple views of one instance and views of distinct instances. Close/reopen a pane without destroying the other views or their editors; prepare the ordinary installed fixture for G07.4. See [same-window coverage](doc/PLUGIN-APPLICATIONS.md#neovim-panes-in-one-window).


<a id="todo-07-10"></a>

- [ ] **07.10 — Complete cooperative application updates, input, and recovery**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.09", "06.34"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client protocol](doc/CLIENT-PROTOCOL.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-09](doc/EPICS.md#e-09); [S-06](doc/SCENARIOS.md#s-06). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Implement the actual selected application transport, connection/bootstrap/capability negotiation, initial model/view snapshot, event/scene ingestion, shared-document changes, and per-view cursor/selection/focus/scroll revisions. Distinguish this adapter transport from ordinary client wire services and from a second ANSI ingestion stream.
  3. Route text/key/paste/mouse/edit commands through the correct application-native context with explicit stale-view/error behavior. Shared edits update all eligible views while local presentation remains independent.
  4. Handle transport loss, application exit, invalid/late events, view deletion, and reconnection/resynchronization without silently binding stale app handles or issuing commands twice.
  5. Propagate supported application annotations with declared provenance, and report unsupported independent presentation or recovery honestly. Keep cooperative views separate from the later checkpoint participant's captured-state support.
     - **Done when:** real application edits and view-local actions work through both clients under resize/reconnect/error injection, with coherent state, correct input targets, and no duplicate document/application creation.
  6. Maintain separate instance-qualified transports, request/reply tracking, revisions and process/connection generations. Route all input, resize and updates to the addressed instance/view. A stalled, disconnected or restarted Neovim must not block, reset or corrupt another; endpoint/handle reuse cannot admit stale events or replay uncertain input into a replacement process. Preserve editor-wide focus/mode ordering within each instance without introducing a cross-instance editor lock.
  7. Add focused input/update coverage for the same-window fixture: interleaved redraws, pane clipping, focused cursor, independent cursor/scroll, keyboard/paste/mouse destinations and resulting grid geometry after split resize or zoom/unzoom. Preserve legitimate shared-buffer redraws and layout changes to adjacent panes while preventing cross-instance routing or painting outside pane regions. See [same-window coverage](doc/PLUGIN-APPLICATIONS.md#neovim-panes-in-one-window).


<a id="todo-07-11"></a>

- [ ] **07.11 — Ship complete theme declaration and inspection controls**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.04", "07.05", "07.06", "07.07", "06.15", "06.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#configuration); [E-12](doc/EPICS.md#e-12); [Q-10](doc/OPEN-QUESTIONS.md#q-10).
  2. Implement the chosen declaration/selector/value syntax and semantic style roles for hierarchy-level defaults, ancestor/node-ID overrides, and view overlays. Validate unknown properties, invalid values, and unsupported selectors explicitly.
  3. Register public commands/configuration support to add/update/remove/reset declarations and inspect each effective property's originating declaration. Ordinary plugins can still edit actual declarations and publish directly.
  4. Apply changes through the live cascade with paint/layout invalidation according to the property, including annotations, Prefix feedback, and directly entered interior roots. Register semantic roles for later finder/hint UI and verify their values with ordinary synthetic annotation contributions now; full tool rendering reruns in G08.
  5. Preserve explicit application colors and coherent producer palette/query semantics under the chosen policy; removing an override reveals the correct inherited value rather than clearing unspecified properties.
     - **Done when:** users configure and inspect the complete declared theme model from shipped interfaces, and expected-value tests verify move/reset/multiple-view behavior without private style tables or stale caches.

<a id="todo-07-12"></a>

- [ ] **07.12 — Prove embedded application code and publish the application capability matrix**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "07.01", "07.03", "06.46"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-09](doc/EPICS.md#e-09); [E-19](doc/EPICS.md#e-19).
  2. Build a bounded working proof of application code embedded as an ordinary native plugin in the server binary, using 06.41 model/view/work ownership and normal pane/input/status facilities. A file-browser application like ranger is a motivating example or test subject, not a commitment to port or ship ranger.
  3. Show a shared application model through independently sized/navigation-capable views, asynchronous work and source-preserving presentation with actual cancellation/teardown behavior. Keep substantial work outside mutation borrows and show that opening a view creates neither an external process nor a duplicate model for this native path.
  4. Publish a capability matrix distinguishing native embedded applications, the client of external Neovim, other cooperative external adapters and ordinary noncooperative PTY applications. Report what is actually demonstrated: shared model, independent dimensions/navigation/input, process ownership, annotation/source access, checkpoint and live-replacement readiness.
  5. Include reproducible build/install/run instructions for the selected proof, any third-party code's pin/license/required adaptation, and explicit unimplemented or incompatible capabilities. Reuse ordinary APIs; the example must not introduce private SDK access or establish a blanket claim that arbitrary existing applications can be linked unchanged.
  6. **Done when:** G07.4 can operate the embedded proof alongside the external Neovim client and distinguish their real ownership/lifecycle behavior through installed interfaces. Depends on 06.41/06.46 and Group 07 live provider contracts; G11.3 proves external authoring. This bounded proof does not replace the required shipped external application-view path or promise a ranger distribution.

### G07 — Real application, theme, and annotation integration gate

<a id="todo-g07-1"></a>

- [ ] **G07.1 — Demonstrate actual independent application views**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "06.07", "06.09", "06.10", "06.11", "06.15", "06.42", "06.43", "06.44", "06.46", "06.60", "06.61", "06.62"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-09](doc/EPICS.md#e-09); [E-12](doc/EPICS.md#e-12).
  2. Run S-02/S-06 with the pinned cooperative tool and a separate noncooperative terminal application.
  3. Check shared edits, view-local cursor/focus/scroll/size, input routing, repeated occurrences, reconnection, and stable process/model identities.
  4. Publish the supported application capability matrix and all required adapter changes.
<a id="todo-g07-2"></a>

- [ ] **G07.2 — Verify theme values and annotation contracts**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "06.07", "06.09", "06.10", "06.11", "06.15", "06.42", "06.43", "06.44", "06.46", "06.60", "06.61", "06.62"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-09](doc/EPICS.md#e-09); [E-12](doc/EPICS.md#e-12).
  2. Execute S-04/S-05/S-20/S-22 with expected property/provenance tables before/after moves, resets, direct entry, and per-view overlays.
  3. Cover Unicode, clipping, overlapping namespaces, hidden annotations, source/decorated exports, and unchanged producer effects.
  4. Confirm annotation contract availability for Vim/persistence integration.

  5. Apply final ownership/view theme rules to structured status at workspace/session/window/pane levels, expanded and collapsed nodes, and tree application views. Check source provenance, independent presentation and invalidation reuse rather than rerunning the unchanged Group 06 command matrix.
  6. Use 06.60’s source-derived default and 06.61’s fixed/scheduled/gradual plugins in these final cascade/application cases. Reuse their valid time/location and default-status evidence; add the actual reparent/direct-entry/reset/independent-view intersections, including one explicit application-color case, without repeating unchanged Group 06 command coverage.
  7. Apply final themes/annotations to 06.62’s complete semantic style and cursor vocabulary, including a combined-attribute/underline-color case and independent view overlays. Check preserved application intent, default/reset provenance and focused cursor ownership; reuse Group 06 output/fallback evidence where unchanged.


<a id="todo-g07-3"></a>

- [ ] **G07.3 — Run sustained cross-feature churn**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "06.07", "06.09", "06.10", "06.11", "06.15", "06.42", "06.43", "06.44", "06.46", "06.60", "06.61", "06.62"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-09](doc/EPICS.md#e-09); [E-12](doc/EPICS.md#e-12).
  2. Run a short, reproducible integration workload covering application edit/resize/focus/move/theme/annotation/entry.
  3. Record input traces, invalidation scope, cache/pin growth, source hashes, and application IDs.
     - **Exit:** a real E-09 path, E-12 theme behavior, and complete live annotation/entry policies; full Vim and durability integration still need their gates.

<a id="todo-g07-4"></a>

- [ ] **G07.4 — Verify shipped application-provider and theme controls**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "06.07", "06.09", "06.10", "06.11", "06.15", "06.42", "06.43", "06.44", "06.46", "06.60", "06.61", "06.62"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [E-09](doc/EPICS.md#e-09); [E-12](doc/EPICS.md#e-12); [Client protocol](doc/CLIENT-PROTOCOL.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Launch the supported real-tool adapter through public content commands, create differently sized application views, edit shared documents, close/reopen occurrences, and inject provider reconnect/error events.
  3. Configure hierarchy/node/view/annotation themes through shipped commands, inspect effective property provenance, reset overrides, and move an interior entered workspace while both clients observe it.
  4. Compare actual application model/view IDs, source state, input destinations, theme values, and coherent frame revisions against the declared support matrices.
     - **Exit:** application and theme features work from the installed user interfaces without demonstration-only setup, private controls, or overclaimed capabilities.

  5. Run 07.12's embedded native application proof and the external Neovim client side by side. Inspect model/view/process identities, asynchronous completion ownership, close/reopen behavior and the supported capability matrix; a ranger-like motivation does not require a ranger port.
  6. Run S-06 with two simultaneous external Neovim processes and multiple views of each through installed public controls. Use overlapping local IDs, the same path with distinct dirty text, independent modes/configurations and input/redraw/resize. Exercise attach/new-instance selection, view closure and one-instance stall/disconnect/restart while the other continues. Reuse this representative case for both instance isolation and within-instance sharing; it is not a supported-count ceiling.
  7. Explicitly render A1/A2 and B1/B2 as four simultaneously visible sibling panes in one Plymux window, through the actual installed client and Neovim plugin. Verify the composed frame, input targets, split resizing, zoom/unzoom and close/reopen, then fail/restart A while B's panes continue. Retain cross-client cases; separate Plymux windows or Neovim-only RPC windows cannot substitute. Reuse 07.09/07.10 focused evidence and S-06. See [same-window coverage](doc/PLUGIN-APPLICATIONS.md#neovim-panes-in-one-window).


<a id="todo-g07-5"></a>

- [ ] **G07.5 — Delivery completion: real shared-application views and live presentation policies**


<!-- task: {"requires": ["06.49", "06.41", "06.33", "06.07", "06.09", "06.10", "06.11", "06.15", "06.42", "06.43", "06.44", "06.46", "06.60", "06.61", "06.62"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [E-09](doc/EPICS.md#e-09); [E-12](doc/EPICS.md#e-12); [E-23](doc/EPICS.md#e-23). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. **Delivered result:** an installed user can open independently sized views of one real cooperative application's live model, with per-view navigation and coherent shared edits, alongside ordinary terminal content. Workspace and view theme cascades and live annotation policies apply through public facilities.
  3. Launch the actual integrated tool, open two views, edit shared data, change one view's geometry/navigation, move its workspace, and close/reopen or reconnect. Demonstrate the supported application input/lifecycle behavior and visible capability limits.
  4. Theme inheritance/reset and shared/view-scoped inline/overlay changes preserve canonical source and correct input mapping through named interior entry. Deliver installed adapters/assets and finalized live lifecycle/theme/profile contracts for interaction and persistence consumers.
  5. **Close when:** all Group 07 implementation items and G07.1–G07.4 evidence this real application and presentation path. Full Vim interaction remains Group 08; crash durability and cooperative dirty-editor reconstruction remain Groups 09/10.

  6. Include the separate 07.12 embedded-application proof and explicit native/external/PTY capability matrix. The external Neovim client remains a client of its real application process; the embedded proof and the shipped application adapter have distinct completion claims.
  7. Require 06.49 and actual Group 06 services exercised here: 06.41/06.33 application/input ownership, 06.07/06.09–06.11 view/profile/entry, 06.15 Prefix feedback, 06.42–06.44 status/collapse/tree and 06.46 compiled configuration for 07.12. Reuse valid focused evidence and check Group 07 intersections; G06 and 06.48 are not prerequisites.
  8. The delivered Neovim plugin connects to multiple distinct external processes simultaneously, with multiple independently operated native pane views of each. Reuse G07.4 instance-identity/input/failure evidence; one process with several windows alone does not close this requirement. Durable per-instance checkpoint/restore remains Group 10.
  9. The reused G07.4 evidence must include simultaneous sibling Neovim panes in one Plymux window, covering both same-instance views and distinct concurrent instances through actual composition/input. See [same-window coverage](doc/PLUGIN-APPLICATIONS.md#neovim-panes-in-one-window).


## 08 — Vim interaction and first-party fuzzback/easy-motion

**Scope:** E-13/E-26/E-27; E-19 interaction SDK. Read [editing engines](doc/EDITING-ENGINES.md) and [Vim interaction](doc/VIM-INTERACTION.md). D-32, as refined by [D-34](doc/DECISIONS.md#d-34), requires 08.37–08.41's shared contexts, inherited defaults/explicit engine overrides and complete Vim/Emacs/nano profiles before G08, preserving full Vim applicability and its concrete modes. Resolve Q-07 from the early reference/core spike; use E-23's source/display contract. A successful `gv` demonstration is one test, not epic completion. [D-30](doc/DECISIONS.md#d-30) requires 08.32–08.36 before G08: complete modes, lazy effective edit documents and raw inspection, sequence mappings, independent admission/follow and protected retention. Shared provider/input foundations may be implemented together with their consumers; durable review-document delivery is 10.21/G10, not a G08 dependency.

<a id="todo-08-01"></a>

- [ ] **08.01 — Establish the versioned applicability/conformance matrix**


<!-- task: {"requires": ["G05", "05.13"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Pin a reference Vim build and enumerate command grammar, features/options, provider applicability, adaptations, reference cases, implementation status, and deliberate differences.
  3. Cover every applicable feature category described in the source document.
  4. Require a semantic reason for inapplicability; cost or absent tmux support is not sufficient.
  5. Associate each applicable row with executable reference and Plymux evidence.
  6. Under [D-30](doc/DECISIONS.md#d-30), enumerate complete mode entry/exit and every applicable mode variant, real review-layer edits and undo, general/Vim sequence mappings, per-view raw/effective toggling, and orthogonal live/frozen admission/follow/retention. Allocate these explicit obligations to 08.32–08.36; terminal source immutability is not a reason to omit editing the effective review document.

<a id="todo-08-02"></a>

- [ ] **08.02 — Evaluate and choose the interaction engine**


<!-- task: {"requires": ["08.01", "05.13"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Audit pinned native-core candidates, including any libvim investigation, for licensing, maintenance, globals/reentrancy, exported APIs, independent contexts, provider storage coupling, and large-history performance.
  3. Run useful native integration examples before commitment.
  4. Choose reuse/adaptation/implementation based on the matrix and measurements; retained tmux copy-mode algorithms/tests may help without establishing Vim equivalence.
  5. Evaluate complete per-occurrence mode/context isolation, key-plane integration and lazy source-plus-edit-layer access against 08.32–08.36 before engine commitment. The recorded 05.13 libvim globals/copy limitations are inputs to this choice, not a selected engine or permission for per-view full-history imports. Required behavior survives an unsuccessful candidate.

<a id="todo-08-03"></a>

- [ ] **08.03 — Implement per-occurrence interaction state and explicit sharing**


<!-- task: {"requires": ["G07", "08.37.1", "08.32.1", "08.36", "08.40", "08.41"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Store modes, review cursors, selections, previous selections, and display mappings per view.
  3. Decide scopes for registers, marks, search histories, mappings, macros, and navigation histories.
  4. Demonstrate two simultaneous review contexts over one shared resource without accidental global editor-state coupling.
  5. Use the public text-provider API so third-party content can support interaction equally.
  6. Separate interaction identity and mode/navigation from review-document identity and sharing. New review edit documents belong to the initiating view by default; explicit sharing exposes the same edits/undo to other views without sharing mode, cursor, selection, raw/effective presentation, stream-admission or viewport-follow state. Bind the view to stable document and representation revisions through 08.33/08.36.
  7. Keep captured-review state, pending-command draft state and the Plymux command prompt as distinct editing targets with independent cursor/selection/undo and input ownership. Review and prompt ownership can mask 06.55's per-view active ordinary behavior while shared classification and process-generation resets continue. Leaving restores that current behavior without recomputing or overriding a current-launch manual choice. Draft modal state cannot block a new-process reset. Review navigation and 06.57's multiplexer visit history retain distinct scopes.
  8. Bind every editing context to 08.37's authoritative user/logical-client interaction profile: an inherited engine default and explicit kind/instance overrides, with mapping definitions configured once per engine, independent per-editor state and independent other-client profiles. Explicit shared document edits do not force shared engine selection or cursors across owners. Engine-specific mode names stay inside that engine; the common API supplies actual document/view capabilities and available context actions, and the selected engine/configuration initializes its own editor state.

<a id="todo-08-04"></a>

- [ ] **08.04 — Implement grammar, counts, motions, text objects, and operators**


<!-- task: {"requires": ["G07", "08.19", "08.20", "08.26", "08.32", "08.34"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Support composition, repeated counts, cancellation, error recovery, logical versus display-line motions, and provider-appropriate operations.
  3. Drive the pinned reference with literal command streams and compare source positions and results.
  4. Keep decorated geometry mapping distinct from underlying source positions; do not derive logical line identity from physical terminal rows.
  5. Drive the same grammar against 08.33's effective text, including inserted/deleted spans, with 08.32 full mode transitions and 08.34 mapped sequences. Range/position results identify effective document revisions and provenance rather than pretending every editable position exists in the raw producer.

<a id="todo-08-05"></a>

- [ ] **08.05 — Implement visual modes and stable previous selections**


<!-- task: {"requires": ["G07", "08.25", "08.35", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Virtual text](doc/VIRTUAL-TEXT.md); [E-13](doc/EPICS.md#e-13).
  2. Cover characterwise, linewise, and blockwise selection with declared virtual-column behavior for tabs, wide/combining characters, empty lines, and hard/soft breaks.
  3. Preserve anchors through append, reflow, annotation changes, and retained overwrites.
  4. `gv` reselects the intended retained source or explicitly reports unavailable data, never new text in recycled storage.
  5. Retain source-backed and inserted-text selection anchors through edit-layer changes, undo/redo, raw/effective switches and live/frozen admission. 08.35 protects the interaction baseline and admitted text; expiry of protected data is a defect, while pre-entry unavailable data and explicitly discarded documents remain honest errors.

<a id="todo-08-06"></a>

- [ ] **08.06 — Implement search, marks, registers, and navigation history**


<!-- task: {"requires": ["G07", "08.21", "08.22", "08.23", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Cover search direction/count/repeat, yanks and supported paste/clipboard operations, marks, jumps/changes, and previous navigation according to the applicability matrix.
  3. Test deliberate shared scope versus view-local state with multiple active views.
  4. Search and path extraction use the active review document's effective edited text by default, including text visually covered by virtual overlays; original captured source remains explicitly accessible through 08.33/08.36.

<a id="todo-08-07"></a>

- [ ] **08.07 — Implement mappings, macros, repetition, and applicable editing**


<!-- task: {"requires": ["G07", "08.24", "08.26", "08.32", "08.34"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Exercise operator/count/register/macro combinations, mapping expansion/cancellation, repeat semantics, and all applicable state transitions.
  3. Native editable providers support their declared edits; immutable terminal observations remain observations.
  4. Editing reviewed terminal content uses 08.33's lazy revisioned review document; an explicitly created scratch document or declared native/cooperative edit transaction remains available. Sending text to a running process is a separate explicit action.

<a id="todo-08-08"></a>

- [ ] **08.08 — Implement applicable Ex, fold, path, filter, and export workflows**


<!-- task: {"requires": ["G07", "08.27", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Complete applicable commands/ranges, folds/view navigation, `gf`, filters, and exports identified by the matrix.
  3. Resolve historical relative paths from command-region working-directory metadata where available, and report missing context.
  4. Keep external effects explicit and distinguish source export from deliberately annotated capture.
     - Do not advertise unsupported editor/provider semantics as silently successful.
  5. Run substitution, global/filter, folds and path operations against effective edited text; original raw and decorated export remain explicit alternatives. 08.36 supplies dirty-document lifecycle and ordinary write/export controls, and 10.21 owns their actual durable recovery rather than requiring storage completion at G08.

<a id="todo-08-09"></a>

- [ ] **08.09 — Integrate virtual text across interaction modes**


<!-- task: {"requires": ["G07", "07.07", "08.25", "08.33", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Virtual text](doc/VIRTUAL-TEXT.md); [E-13](doc/EPICS.md#e-13).
  2. Define display-line/block motions through inline runs, overlays, and annotation-only cells without inventing source offsets.
  3. Verify yanks, searches, `gf`, selections, and `gv` operate on the selected real-text representation: the effective edited document for ordinary editing, or explicit raw inspection. Virtual text stays excluded from these data operations; annotation inspection/export is separate.
  4. Ensure no mapped command or mouse action fabricates application coordinates from decorated cells.
  5. Include namespace removal and annotation retention expiry.
  6. Compose captured raw plus revisioned edits into effective editable text before source-scoped virtual text, per-view contributions/wrapping and post-geometry overlays. Map original-source annotations through edits; deleted targets remain explicitly orphaned/hidden/conflicted rather than attaching to adjacent inserted text. 08.33 maps edit provenance and 08.36 selects raw/effective data before these virtual stages; annotation visibility remains independent.

<a id="todo-08-10"></a>

- [ ] **08.10 — Close the full applicable matrix and retire old readers**


<!-- task: {"requires": ["G07", "08.03", "08.04", "08.05", "08.06", "08.07", "08.08", "08.09", "08.18", "08.31", "08.32", "08.33", "08.34", "08.35", "08.36", "08.37", "08.38", "08.39", "08.40", "08.41"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Finish every applicable row with reproducible evidence and review provider differences.
  3. Retain useful upstream copy-mode behavioral cases alongside literal Vim tests.
  4. Replace migration-only grid readers with canonical source/anchor APIs and measure large-history copies and per-view state.
  5. Add persistence and post-cutover reruns to G10/G12 before claiming S-18/S-21 complete; visibly retain any unmet required row.
  6. Close every 08.32–08.36 mode, edit-document, mapping and retention row as part of the live applicable matrix. Preserve raw source separately while replacing old readers with lazy effective-document/provider access. Prepare 10.21's restored dirty-document/raw-toggle/retention intersection without making G08 depend on G09 durability.
  7. Keep the complete pinned Vim applicability obligation unchanged while closing 08.37–08.41's neutral engine/context, Emacs/nano, rich mapping, switching and configuration rows. Distinguish engine-specific reference behavior from shared source/edit/retention assertions and reuse valid component evidence; no reduced nano interaction path may substitute for the common mapping capabilities.

<a id="todo-08-11"></a>

- [ ] **08.11 — Inventory the maintained fuzzback reference and choose native adaptation**


<!-- task: {"requires": ["G05", "01.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Fuzzback](doc/FUZZBACK.md); [Vim interaction](doc/VIM-INTERACTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-26](doc/EPICS.md#e-26).
  2. Read the absorbed binding/runtime/behavior-contract/tests under `~/dotfiles/tmux`, recording source commit, local modifications, attribution, and actual test prerequisites/results.
  3. Preserve empty and cursor-word-seeded fuzzy search, preview/ranking semantics, selection behavior, and explicit target identity.
  4. Decide Q-17's fzf/skim/options compatibility and native or external finder presentation with measured evidence.
  5. Current split-pane Python machinery is reference implementation, not a required private native pathway.

<a id="todo-08-12"></a>

- [ ] **08.12 — Implement fuzzback snapshots, candidates, and source landing**


<!-- task: {"requires": ["G07", "08.11", "08.33", "08.35.1", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Fuzzback](doc/FUZZBACK.md); [Vim interaction](doc/VIM-INTERACTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-26](doc/EPICS.md#e-26).
  2. Capture the invoking view's source/review revision and immutable searchable region for primary history, existing review, alternate screen, and supported native providers.
  3. Give duplicate rows/results stable source identities independent of text and hidden ranking fields.
  4. Implement blank/literal cursor-word query, previews, deterministic order/landing/viewport, and Unicode/tab/long-line handling.
  5. Pin or report expired targets; streaming, overwrite, inline text, and overlays must not change which source candidate was accepted.
  6. Capture the invoking edit-document and selected raw/effective representation from 08.33/08.36, with stable inserted/source-backed anchors and the same admitted or frozen basis. A finder snapshot freezes its query without changing the invoking review's admission/follow preference; accepted effective edits remain searchable and original raw data remains explicitly inspectable.

<a id="todo-08-13"></a>

- [ ] **08.13 — Implement fuzzback accept/cancel and ephemeral finder UI**


<!-- task: {"requires": ["G07", "08.12", "08.25", "08.32.1", "08.37.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Fuzzback](doc/FUZZBACK.md); [Vim interaction](doc/VIM-INTERACTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-26](doc/EPICS.md#e-26).
  2. Accept by entering/remaining in review or moving the existing character/word/line/block selection's active endpoint/corner through the shared selection model.
  3. Restore still-owned prior mode/viewport/focus on cancel/no-match/error without overwriting newer changes.
  4. Own temporary UI/finder resources per invocation/view, handle typeahead and same-view easy-motion conflicts, and clean up on detach/delete/failure.
  5. Finder sessions are not durable user panes and never send query/result text to the producer implicitly.
  6. Return to the still-owned originating Vim mode/document/representation and protected review baseline, not an assumed generic copy mode. Cancellation neither discards dirty edits nor changes live/frozen admission or follow settings; finder transient cleanup cannot release the interaction's or dirty document's independent retention.

<a id="todo-08-14"></a>

- [ ] **08.14 — Integrate fuzzback as an ordinary first-party plugin**


<!-- task: {"requires": ["G07", "08.13", "08.28", "06.13", "06.14", "06.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Fuzzback](doc/FUZZBACK.md); [Vim interaction](doc/VIM-INTERACTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-26](doc/EPICS.md#e-26).
  2. Expose commands and actual borrowed source/view/selection state, snapshots and publication through the SDK; support both Prefix routing strategies and ordinary clients.
  3. Match the invoking review document's selected real-text representation, including its effective edits when selected, separately from optional annotation inspection; preserve the document/revision and raw-versus-edited identity in every result.
  4. Validate retained external-finder option/field/data transport if chosen and neutralize terminal control data in external display.
  5. Measure readiness, search/preview, history copies/pins, accept, and cleanup against the inspected reference; preserve useful test cases with provenance.

<a id="todo-08-15"></a>

- [ ] **08.15 — Inventory easy-motion motions, target grouping, and native adaptation**


<!-- task: {"requires": ["G05", "01.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Easy-motion](doc/EASY-MOTION.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Fuzzback](doc/FUZZBACK.md); [E-27](doc/EPICS.md#e-27); [E-26](doc/EPICS.md#e-26).
  2. Read the absorbed runtime/core, binding/options, pool/control contracts, and tests under `~/dotfiles/tmux`.
  3. Cover b/B/w/W/e/E/ge/gE/j/k/f/F/t/T, J/K, bidirectional w/W/e/E/j/J/f/f2/t/T variants, and camelCase/underscore targets, checking actual supported differences.
  4. Record target alphabet/grouping, styles, mode/selection defaults, and lifecycle behavior.
  5. Replace old daemon/control-mode/pooled PTY pane-swap mechanics with public native services unless a component has a demonstrated role.

<a id="todo-08-16"></a>

- [ ] **08.16 — Implement easy-motion candidates and non-displacing hint overlays**


<!-- task: {"requires": ["G07", "08.29", "07.07", "08.35.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Easy-motion](doc/EASY-MOTION.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Fuzzback](doc/FUZZBACK.md); [E-27](doc/EPICS.md#e-27); [E-26](doc/EPICS.md#e-26).
  2. Capture source/view revisions and derive motion targets from the shared provider/Vim semantics, then assign deterministic labels/groups for configurable alphabets including dense multi-key sets.
  3. Draw dimming and labels as view-local ephemeral overlays with source provenance; do not replace the producer screen or alter wrapping/source history.
  4. Handle Unicode, clipping, tiny views, disabled/no targets, character seeks, grouped refinement, and annotation overlap without inventing source offsets.
  5. Generate targets from the selected raw/effective document before hint decorations, preserving inserted-span identities and original-source provenance through 08.33 mappings. Hide/unmap hints for deleted targets explicitly; labels never enter the edit history or raw text.

<a id="todo-08-17"></a>

- [ ] **08.17 — Integrate easy-motion selection, input ownership, and cancellation**


<!-- task: {"requires": ["G07", "08.16", "08.25", "08.32.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Easy-motion](doc/EASY-MOTION.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Fuzzback](doc/FUZZBACK.md); [E-27](doc/EPICS.md#e-27); [E-26](doc/EPICS.md#e-26).
  2. Accept a label into the intended retained source position, preserving review/character/word/line/block flavor and active endpoints/corners; implement declared auto-selection settings.
  3. Coordinate fast input, partial labels, cancel/error, stale frame/source/focus revisions, reentry, and fuzzback conflicts through the same per-view interaction state.
  4. Expose ordinary native/protocol commands and both Prefix routes; remove transient hints/pending input on teardown and exclude them from checkpoints.
  5. Measure cold/warm readiness and dense-target refinement with bounded resources.
  6. Integrate all applicable 08.32 mode transitions with 08.33 edited-text anchors and 08.35 protected admission. A hint submode owns only its temporary input/overlays and does not end Vim retention, discard edits, toggle raw/effective data or silently restore follow-bottom.

<a id="todo-08-18"></a>

- [ ] **08.18 — Implement the complete text-provider interaction adapter**


<!-- task: {"requires": ["G07", "08.31.1", "08.32.1", "08.26", "08.33"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-13](doc/EPICS.md#e-13).
  2. Implement the selected interaction engine's bindings to the shared provider services for logical lines/spans, source revisions/anchors, retained reads, grapheme/word boundaries, source-to-display mapping, and supported editing/external actions. Reuse the general text/read/edit implementation rather than introducing another source store or parallel provider authority.
  3. Adapt the selected Vim core or native engine to those real providers without duplicating full history into one fake editable buffer per view. Expose independent per-occurrence contexts and direct native access at the ordinary SDK boundary.
  4. Distinguish immutable terminal observations, retained historical revisions, editable native content, scratch documents, and cooperative application edit contexts. Unsupported operations return precise capability results rather than silently mutating history.
  5. Turn every applicable row of 08.01's matrix into a concrete implementation owner/test case under 08.19–08.27 or a new stable child item; no applicable family may remain only an unallocated matrix promise.
     - **Done when:** a separately implemented provider supports the same declared interaction features as first-party content, and the engine runs on large retained history with bounded incremental reads and explicit lifetime/error behavior.
  6. Bind the lazy revisioned edit-document provider from 08.33 to the same native read/range/edit/map interfaces as 08.31; native/cooperative direct edits retain explicit target capabilities. Raw observations, effective editable text and virtual presentation are three distinct authorities. Establish the shared provider interface first and complete these related implementation items together; broad interaction parents remain open until every required consumer works.

<a id="todo-08-19"></a>

- [ ] **08.19 — Implement complete normal-mode cursor and motion families**


<!-- task: {"requires": ["G07", "08.01", "08.32.1", "08.35.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [E-13](doc/EPICS.md#e-13); [S-07](doc/SCENARIOS.md#s-07); [08.01 applicability matrix](#todo-08-01).
  2. Implement applicable character, word/WORD, word-end/backward-end, line-start/first-nonblank/end, buffer-boundary/line-number, paragraph/sentence, matching-delimiter, and find/till/repeat motions with counts and correct boundary behavior.
  3. Implement distinct logical-line and display-line variants, including movement through wrapped/decorated geometry and retained source. Preserve preferred columns and provider-appropriate character/cell semantics.
  4. Specify the exact supported command sequences/options from the pinned reference for each family and integrate them into the shipped dispatch engine; a broad family label is not an implementation result.
  5. Verify empty lines/history, hard/soft breaks, tabs/graphemes, unavailable retained targets, and independent review views without advancing the producer cursor or fabricating source positions.
     - **Done when:** every applicable normal-motion row executes against first-party and external providers with matching source positions/modes or a documented provider adaptation.
  6. Preserve motion targets and preferred columns in both raw inspection and effective editing, including inserted-only spans. Mode entry and toggles never auto-scroll a view away from its retained position; only an explicitly enabled follow operation while at the bottom can advance the viewport on admitted output under 08.35.

<a id="todo-08-20"></a>

- [ ] **08.20 — Implement operators, text objects, and pending-command composition**


<!-- task: {"requires": ["G07", "08.19", "08.22", "08.32.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [E-13](doc/EPICS.md#e-13); [08.01 applicability matrix](#todo-08-01).
  2. Implement operator-pending state, counts before/after operators, register prefixes, doubled operators, motion inclusivity/exclusivity, and cancellation/error transitions using the pinned command grammar.
  3. Implement applicable inner/around word/WORD, sentence/paragraph, paired delimiter, quote, and other matrix-listed text objects with exact range semantics. Distinguish linewise, characterwise, and blockwise operator results.
  4. Apply yank and supported editing/filter operators through provider operations and the shared register/history model. Raw observations remain immutable; ordinary review edits target 08.33's editable layer, while an explicitly selected read-only raw representation rejects edits with an actionable return-to-edited result.
  5. Reconcile pending operators with source revisions, Prefix changes, mapping expansion, and lost/hidden/deleted views through the public interaction-session facility.
     - **Done when:** reference operator/count/register/text-object sequences produce the intended source ranges and effects, with no half-applied operation or leaked application input on cancellation/failure.

<a id="todo-08-21"></a>

- [ ] **08.21 — Implement interactive search and repeat semantics**


<!-- task: {"requires": ["G07", "08.19", "08.37.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [E-13](doc/EPICS.md#e-13); [Virtual text](doc/VIRTUAL-TEXT.md); [08.01 applicability matrix](#todo-08-01).
  2. Implement forward/backward search entry, query editing/accept/cancel, match navigation/repeat, counts, and applicable cursor-word searches through the selected reference engine and declared search-state scope.
  3. Implement applicable case, pattern, wrap, offset, incremental-search, and highlight options with explicit invalid-pattern/no-match results. Define provider/source boundaries and retained-revision behavior.
  4. Keep matches and search overlays separate from source; hiding or changing decorations cannot change the effective edited text (or explicitly selected raw text) the query searches. Search history and previous-query state use the declared view/shared/persistence scope.
  5. Preserve pre-search cursor/selection when cancellation still owns that state, and handle streaming output or unavailable targets without overwriting newer user changes.
     - **Done when:** applicable search-option/command cases match the pinned reference over large live and historical content, including two independently searching views and decorated source.

<a id="todo-08-22"></a>

- [ ] **08.22 — Implement register values, yanks, and supported paste semantics**


<!-- task: {"requires": ["G07", "08.32.1", "06.39", "06.40", "08.35.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#interaction); [E-13](doc/EPICS.md#e-13); [08.01 applicability matrix](#todo-08-01).
  2. Implement the applicable unnamed/named/numbered/small-delete/black-hole/special register classes, explicit register selection, append/read/write behavior, and the chosen sharing scope; assign every remaining matrix-listed register class an implementation or justified applicability result.
  3. Preserve characterwise/linewise/blockwise payload type, exact source bytes/text, hard breaks, and block dimensions. Yanks exclude annotation text unless a separate explicit presentation export requests it.
  4. Implement supported put/paste/count semantics for editable/scratch/application providers through their edit contract and connect explicit clipboard transfers to the shared client clipboard service. Sending register text to a live PTY is a separate explicit action.
  5. Connect meaningful register persistence to the chosen policy, avoiding indefinite history pins where owning the copied payload suffices. Use 06.39/06.40 for scope-aware multiplexer buffer exchange: common remains the default, private data stays owner-scoped, and publication is an explicit per-buffer action.
     - **Done when:** reference register/yank/paste cases preserve text and type, source remains unchanged on read-only providers, and client/clipboard/provider boundaries do not double-apply text.
  6. Preserve effective edit-document text and inserted-span provenance in yanks/puts without modifying raw observations. Raw inspection can yank/export original bytes; edits there require explicit return to the effective document. 08.35 protects source interests while copying, and 08.36 gives saved/exported edited text a lifecycle independent of transient registers.

<a id="todo-08-23"></a>

- [ ] **08.23 — Implement marks, jump/change history, and source-aware navigation records**


<!-- task: {"requires": ["G07", "08.19", "08.33", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-13](doc/EPICS.md#e-13); [S-07](doc/SCENARIOS.md#s-07).
  2. Implement applicable mark creation/query/jumps, exact-position versus linewise jumps, jump-list traversal, change-list traversal, and command-history integration under the chosen local/shared scopes.
  3. Store stable object/source/revision anchors and view intent rather than screen row numbers or current ownership paths. Rename/move/reflow must not change the referenced text's identity.
  4. Bound and maintain histories according to policy, including unavailable/deleted/expired targets, explicit retained historical access, and native provider capability differences.
  5. Expose meaningful records to existing profile/persistence contribution services and remap included references during clone/import, without inventing another private navigation database.
     - **Done when:** marks and backward/forward history navigation survive streaming, hierarchy moves, and independent views, with explicit unavailable-target results. Export/remap hooks are exercised here; 10.13/10.15 and G10.5 own actual restore/clone verification.
  6. Reference review-document identity/revision and source-backed or inserted anchors alongside representation intent. Raw/effective navigation restores a corresponding anchor when one exists and reports inserted-only/deleted targets with an explicit fallback; it never silently rebinds a raw position to unrelated text. 10.21 owns persisted edit-document/undo/source-closure remapping.

<a id="todo-08-24"></a>

- [ ] **08.24 — Implement mappings, macro recording, and repeat execution**


<!-- task: {"requires": ["G07", "08.37.1", "08.32.1", "08.20", "08.22", "08.26"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Prefix routing](doc/PREFIX-ROUTING.md); [E-13](doc/EPICS.md#e-13); [08.01 applicability matrix](#todo-08-01).
  2. Implement applicable mode-specific mappings, recursive/nonrecursive expansion, prefixes/ambiguity/timeouts, map inspection/removal, and deterministic error/cancel behavior. Use the normal configuration/command facilities.
  3. Implement macro recording into applicable registers, replay and counted replay, repeat-last-macro, and repeat-change semantics where the provider supports the corresponding operation.
  4. Preserve operator/count/register semantics during expansion and record/replay at the selected semantic input layer. Do not route a recorded key through Prefix or a transient finder twice accidentally.
  5. Bound runaway recursive expansion/replay through explicit errors and cancellation while allowing unrelated views and producer ingestion to progress; no live engine borrow may span external input waits.
     - **Done when:** composed mapping/macro/repeat cases match the applicable pinned-reference behavior and cancel safely under streaming, module/view teardown, and competing interaction sessions.
  6. Use 08.34's common key-plane sequence storage/dispatch for general multiplexer mappings and each Vim mode, retaining declarative whole sequences and recursive/nonrecursive rules. Macro/repeat commands operate on 08.33's effective edits with 08.32 mode transitions; recording or replay cannot infer permission to send edited text to an application.
  7. Share mapping functions, conditional/expression actions, native command invocation, macro/repeat infrastructure and inspection across all 08.37 editing contexts. Preserve engine-defined recording/repeat and mode/prefix semantics for Vim, Emacs and nano through explicit policies, including capabilities/adaptations recorded by 08.38/08.39. Never degrade rich configured actions because the selected engine has simpler default bindings. Keep macro-origin text/actions distinct from explicit context accept/submit/handoff authority; runtime language compatibility with Vimscript, Lua or Emacs Lisp is a separate choice, not implied by these bindings.

<a id="todo-08-25"></a>

- [ ] **08.25 — Implement full visual-selection transitions and endpoint operations**


<!-- task: {"requires": ["G07", "08.19", "08.20", "08.33", "08.35.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Easy-motion](doc/EASY-MOTION.md); [Fuzzback](doc/FUZZBACK.md); [E-13](doc/EPICS.md#e-13); [S-21](doc/SCENARIOS.md#s-21).
  2. Implement entry/exit/toggle transitions among applicable characterwise, linewise, and blockwise visual modes, visual operators, active-end switching, rectangle-corner operations, and previous-selection `gv` state.
  3. Represent fixed/active endpoints, flavor, orientation/corners, virtual columns, and retained revision explicitly; preserve word-selection behavior required by fuzzback/easy-motion without inferring it from painted rectangles.
  4. Map display-line/block operations through inline/overlay geometry under the declared source policy, covering tabs, wide/combining text, empty/EOL and zero-length selections, hard/soft breaks, and overwritten retained text.
  5. Use this same actual state for manual Vim input and accepted fuzzback/easy-motion results; canceled or stale invocations cannot restore captured state over a newer selection.
     - **Done when:** reference visual transitions and local plugin endpoint/corner regressions pass across repeated jumps, view resize, streaming, and namespace removal at G08. 10.13 and G10.5 own the real persisted/restored-selection intersection.
  6. Include Select-mode entry/exit and its applicable variants through 08.32, sharing real character/line/block selection state without conflating Select, Visual, Insert or application-forwarding input. Raw/effective switches preserve meaningful per-representation anchors and report inserted-only positions; overlays do not become data.

<a id="todo-08-26"></a>

- [ ] **08.26 — Implement provider-backed edits and undo/redo where applicable**


<!-- task: {"requires": ["G07", "08.31.1", "08.32.1", "08.35.1", "08.20", "08.22"], "after": [], "priority": 100, "unit": "review-edits"} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-13](doc/EPICS.md#e-13); [08.01 applicability matrix](#todo-08-01).
  2. Implement the applicable insert/replace/change/delete/open/join/indent and other editing families for providers declaring editable content, with exact counts/ranges/register effects and modified-state semantics.
  3. Route edits through actual provider mutation/publication or an explicit cooperative application transaction. Use 08.33's revisioned review edit layer for ordinary edits over observations; explicit scratch documents remain supported. Never rewrite observed terminal history or treat application keystrokes as successful model edits.
  4. Implement applicable undo/redo and edit grouping through the selected engine/provider history, including repeat/macro boundaries and shared-content updates observed by independently positioned views.
  5. Report read-only/stale/rejected operations without partial successful publication; coordinate external provider errors and recovery without pretending arbitrary external effects roll back automatically.
     - **Done when:** applicable edit/undo/redo reference cases work on shipped editable provider paths while read-only histories remain byte-faithful and other views retain independent navigation.
  6. Complete edits and undo against 08.33's lazy effective review document, including Insert/Replace/change/operator/substitution/filter/macro paths over captured terminal content. Raw data stays byte-faithful. Undo grouping and shared-document publication use stable document identity while navigation/mode remain per view; leaving Vim preserves dirty edits through 08.36.

<a id="todo-08-27"></a>

- [ ] **08.27 — Implement applicable Ex commands, folds, viewport, and path workflows**


<!-- task: {"requires": ["G07", "08.21", "08.26", "08.36", "05.17"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#interaction); [E-13](doc/EPICS.md#e-13); [08.01 applicability matrix](#todo-08-01).
  2. Implement applicable Ex command entry/parsing, addresses/ranges, command modifiers, substitution/global/filter operations, and explicit provider/export/write actions selected by the matrix. Invalid/inapplicable commands return honest results.
  3. Implement applicable fold creation/open/close/navigation and viewport/page/half-page/line positioning semantics over source anchors; collapsed presentation must not stop ingestion or delete retained content.
  4. Implement `gf` and supported path/location navigation with command-region working-directory context, explicit target/provider opening, and missing/ambiguous path results. Source paths exclude decoration-only labels.
  5. Route filters and other external actions through the supported job/argument/result contract, with explicit user command intent, cancellation, and no implicit shell evaluation of captured source. Assign all remaining applicable Ex/fold/navigation families concrete child work before closure.
     - **Done when:** the applicable Ex/fold/viewport/path rows have executable outcomes through the shipped input UI and provider services, including live retained command context and independent folded views. 09.22 implements durable historical-context access; G10.5/G12 repeat these operations over restored source.
  6. Treat search/Ex as 08.32 Command-line mode with normal transition/cancellation semantics. Follow-bottom is independent of live/frozen admission and every Vim mode; append cannot move a viewport that is away from the bottom. Write/export commands identify raw, effective or decorated payloads and never rewrite original captured history.

<a id="todo-08-28"></a>

- [ ] **08.28 — Implement the selected fuzzback query engine and finder frontend**


<!-- task: {"requires": ["G07", "08.12", "08.13", "08.37.1", "08.38", "08.39"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Fuzzback](doc/FUZZBACK.md); [Q-17](doc/OPEN-QUESTIONS.md#q-17); [E-26](doc/EPICS.md#e-26); [S-26](doc/SCENARIOS.md#s-26).
  2. Complete the chosen native or external finder path beyond candidate generation: query editing/updates, selected-result navigation, ranking/tie order, match display, preview changes, accept/cancel, and actionable no-match/error states.
  3. For a native finder, implement and measure the selected matching/query semantics and explain compatibility with supported local options. For a retained fzf/skim path, implement executable/configuration selection, owned process I/O, required hidden-identity transport, option composition, exit/cancel/error cleanup, and a supported first-party presentation.
  4. Connect fast query typeahead, stable candidate IDs, captured revision/preview data, source landing, and selection preservation to 08.12/08.13 and the shared interaction-session authority. Stale query responses cannot replace newer results or land twice.
  5. Expose effective finder preferences/bindings and result status through ordinary native/configuration/client services; keep transient finder UI/resources outside durable owned workspace content.
     - **Done when:** installed users perform blank and cursor-word fuzzy search, navigate live previews, and accept/cancel using the shipped frontend at scale; this cannot close with only a backend decision or static candidate list.
  6. Show and search the explicit effective/raw review representation with stable source/inserted identities, preserving mode/retention ownership through 08.32–08.36. Keep query bytes, previews and match decorations separate from actual edit-document changes.
  7. Make the Plymux-owned query editor an 08.37 context inheriting the profile engine default used by review/drafts/prompts unless explicitly overridden by kind or instance, with shared mapping definitions for its effective engine, with its own data, cursor/selection and undo. Preserve full mappings/functions/conditions and engine policies; finder matching/presentation choices do not authorize a private reduced query keymap. A retained external matcher/frontend must expose the required shared query-editing path or be adapted accordingly; selection/accept/cancel remain context actions with declared precedence.

<a id="todo-08-29"></a>

- [ ] **08.29 — Implement every maintained easy-motion target algorithm and grouping state**


<!-- task: {"requires": ["G07", "08.15", "08.19", "08.33", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Easy-motion](doc/EASY-MOTION.md); [Q-17](doc/OPEN-QUESTIONS.md#q-17); [E-27](doc/EPICS.md#e-27); [S-27](doc/SCENARIOS.md#s-27).
  2. Implement concrete candidate generation/order for all 27 named motions, including uppercase word/line variants, backward ends, character find/till offsets, every bidirectional family, two-character search, and camelCase/underscore boundaries.
  3. Preserve the inspected source's behavior through per-motion fixtures or record each deliberate native adaptation; do not silently substitute generic Vim motions for distinct easy-motion target ordering/boundaries.
  4. Implement validated configurable alphabets, deterministic direct labels, recursive grouping and next-key previews, zero/single-target outcomes, invalid-label results, and reachability of every offered target for dense sets.
  5. Bind plan/group states to source/view/invocation revisions and expose actual native records needed by 08.16's non-displacing overlay renderer; grouping must not allocate a file, PTY, or copied history for every state.
     - **Done when:** each named motion and recursive-group path selects the expected stable source anchor under real providers, with bounded resources and unchanged source/producer effects.
  6. Apply the maintained motion algorithms to effective edited text or explicit raw inspection using shared revision/provenance maps. Candidate coordinates on inserted text remain edit-document anchors; no hint acceptance invents an original raw or application coordinate.

<a id="todo-08-30"></a>

- [ ] **08.30 — Ship easy-motion configuration, activation, and rapid-input behavior**


<!-- task: {"requires": ["G07", "08.17", "08.29", "08.34"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Easy-motion](doc/EASY-MOTION.md); [Prefix routing](doc/PREFIX-ROUTING.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md#configuration); [E-27](doc/EPICS.md#e-27).
  2. Register the native configuration and commands for normal/review activation, optional default motion, per-motion bindings, target alphabet, styles, and automatic selection. Distinguish the easy-motion invocation binding from hierarchy Prefix targeting.
  3. Implement motion-key and one/two-character argument collection, planning-to-label transitions, recursive label input, Escape/cancel, invalid keys, and return to the prior valid mode through the shared per-view input facility.
  4. Preserve rapid full key sequences across activation/planning/render transitions without dropping arguments, applying keys twice, or replaying surplus input into a shell or later invocation. Test same-view conflicts and simultaneous independent views.
  5. Connect real selection flavor/endpoints/corners, stale target validation, module disable/detach/delete cleanup, and ephemeral overlay lifetime to the public SDK and both clients.
     - **Done when:** an installed client uses the full feature with configurable defaults and fast typed sequences, including repeated selection jumps and cancellation, without the old Python daemon/control-mode/pane-swap runtime.
  6. Ship whole activation/motion sequences through 08.34's ordinary mapping mechanism and preserve the originating 08.32 mode plus 08.36 document/representation on accept/cancel. Fast partial hints cannot bypass 08.35 admission/retention or forward stale surplus keys into a process.

<a id="todo-08-31"></a>

- [ ] **08.31 — Deliver the real editable and scratch text provider used by Vim**


<!-- task: {"requires": ["G07", "08.31.1", "08.18", "08.26", "08.32", "08.34", "08.37", "08.38", "08.39", "08.40", "08.41"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim applicability and editing](doc/VIM-INTERACTION.md); [Native provider access](doc/NATIVE-PLUGINS.md); [Product interaction contract](doc/RUNTIME-AND-COMMANDS.md#interaction); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Implement the ordinary editable/scratch provider consumed by 08.18/08.26, or integrate a concrete supported production provider with these capabilities. Supply actual backing storage, create/open/close lifecycle, document/resource identity, and independent views; the Group 03 synthetic provider is not the shipped implementation.
  3. Implement source reads, revisioned range edits, stable anchor rebasing, modified state, shared publication, undo/redo history, and supported encoding/newline behavior. Review documents over terminal history use shared immutable base references and sparse edits through 08.33; deliberate materialized scratch copies remain explicit separate documents. Neither path rewrites canonical observed output.
  4. Register ordinary create/open/inspect/export and explicitly requested write operations, their configuration/capability metadata, and provider error results. Preserve external files on canceled or failed operations under the chosen write contract.
  5. Run applicable insert/replace/operators/substitution/filter/undo/register cases against real documents through the installed interaction UI, including two views, large excerpts, stale edits, provider errors, and closure with retained readers.
     - **Done when:** every applicable editable-provider matrix row has a real supported production path and public invocation. This task is a prerequisite for closing 08.18/08.26 and G08.6; missing a production provider cannot be used to declare all editing inapplicable. Durable contributions, where supported by policy, are implemented with 09.14 and verified at G10/G12.
  6. Supply the ordinary storage/publication/undo primitives for 08.33's lazy base-plus-edit provider and 08.36's dirty document controls. Shared native source is retained by immutable references rather than copied once per reviewing view. Expose versioned owned contribution inputs here; 10.21 implements required dirty review-document durability after Group 09 and G08 are available.
  7. Provide real editable target adapters for 06.56's pending-command editor and 06.30's Plymux command prompt, with independent revisions, cursors/selections, edit/undo history and lifecycle. Reuse storage/editing primitives without treating a draft or command line as captured producer output or giving one target another's undo. These required adapters and the selected-engine integration through 08.32/08.34/08.37–08.41 complete before G08.1/G08.6; they consume the usable Group 06 services and do not hold G06 behind full G08.
  8. Make the revisioned editable-provider/context adapters usable by all first-party engines through 08.37, including search and picker-query text as well as review, draft and command prompts. Provider data/undo and source anchors stay authoritative across engine switches; do not rebuild a separate document or fabricate a raw basis for each engine. Resolve the logical-client profile default and explicit context-kind/instance engine overrides uniformly through 08.37, sharing mapping definitions per engine while retaining engine-specific per-editor state.
  9. Provide the real editable adapter for [06.63 copy/paste buffer drafts](doc/BUFFER-MANAGEMENT.md#editing), including independent base/draft revision, undo, dirty lifetime and conditional commit to the actual buffer store. Do not reuse the canonical terminal review overlay as that payload’s identity or send application input on commit; unsupported lossless text representations preserve exact byte access and recoverable data.


<a id="todo-08-31-1"></a>

- [ ] **08.31.1 — Publish usable revisioned editable-provider foundations**


<!-- task: {"requires": ["G07", "05.11", "05.14", "05.15", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [08.31 editable providers](#todo-08-31); [08.18 provider adapter](#todo-08-18); [Editing contexts](doc/EDITING-ENGINES.md#contexts); [Vim interaction](doc/VIM-INTERACTION.md); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Deliver the production storage and public provider interfaces needed to implement the later editing families: stable document/resource identity, bounded incremental revisioned reads, range edits, source/inserted anchor rebasing, modified state, grouped undo/redo and shared publication with independent views. Use 05.11/05.14/05.15's existing source, mapping and retention mechanisms; do not create another authoritative history or per-engine document store.
  3. Expose usable ordinary editable/scratch document creation, inspection, closure and explicit export through the installed services. Preserve immutable terminal observations; make the base-reference and sparse-edit primitives available to 08.26/08.33 without claiming that their complete review-document implementation is finished. Failed or stale edits preserve the previous coherent document and external files.
  4. Supply reusable target adapters for the real pending-draft, command-prompt and buffer-edit/query owners, with explicit document/cursor/undo identity and commit/handoff capability boundaries. The later engine/context owners complete their respective adapter and applicable-family matrices; this milestone certifies the actual usable provider interfaces, not full 08.31 or an editor-widget demonstration.
  5. **Done when:** a separately implemented ordinary provider consumer and an installed editable-document path exercise revisioned reads/edits/undo, independent shared views, stale rejection and teardown on bounded representative content. Record actual handlers, artifacts and focused evidence. Full 08.31 remains pending until its complete installed engine/context integrations and applicable editing rows work; G08 automatically includes this child and retains all existing obligations.

<!-- Insert immediately after the complete 08.32 block. -->

<a id="todo-08-32"></a>

- [ ] **08.32 — Implement complete Vim mode entry, transitions, and exit**


<!-- task: {"requires": ["G07", "08.32.1", "08.25", "08.26", "08.33", "08.34", "08.35.1", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim mode lifecycle](doc/VIM-INTERACTION.md#modes-and-entry); [D-30](doc/DECISIONS.md#d-30); [Shared input](#todo-06-33); [E-13](doc/EPICS.md#e-13).
  2. Implement Normal as the default entry into captured-content Vim review, with ordinary commands and bindings that explicitly enter a specified supported mode. Support Insert, Replace, characterwise/linewise/blockwise Visual, Select, Command-line for search/Ex, operator-pending and every applicable pinned-reference variant.
  3. Keep a mode state machine scoped to the addressed review, draft or command-prompt editing target; preserve counts, pending operators, selections, registers and undo grouping across its defined transitions. Escape from Insert/Replace returns to Normal and never leaves to application input or submits text. Ordinary review/prompt exit restores [06.55's current active per-view behavior](doc/SHELL-INPUT.md#routing), without recomputing a default or undoing a manual choice. Classification/process updates continue while review/prompt input is masked; draft modal state itself cannot block active-routing changes or a new-process reset.
  4. Route Insert/Replace and editing commands into 08.33's effective document or another explicitly targeted editable provider. Neither a mode transition, raw inspection nor the user's ordinary edit text implicitly writes to a PTY or external file. Raw inspection rejects edits with an explicit return-to-edited action.
  5. For captured review, keep 08.35's protected baseline/admission and 08.36's edit-document ownership independent from temporary modes, prompts, mapping waits and tool submodes. Direct mode entry has the same preparation and error/retention guarantees as default Normal entry.
  6. **Done when:** ordinary clients demonstrate default/direct entry, complete applicable transitions, Escape versus leave, stale/cancel/error handling and independent simultaneous modes with no leaked application input. Implement with usable 06.33 and 08.18/08.31 interfaces after 08.01/08.02 decisions, completing related 08.33–08.36 work before G08.1/G08.6. Actual durable restoration belongs to 10.21.
  7. When Vim is selected, deliver full modal Vim editing for 06.56 pending drafts, 06.30 command prompts and the other Plymux text-editing contexts, with command editors initially Insert, using 08.31/08.33's distinct editable adapters. Support every applicable mode and editing family through the same engine, including Normal, Insert/Replace, Visual/Select, search/Ex, operators, motions, registers, macros, mappings and undo; declared prompt/draft submit, handoff and cancel remain explicit target-specific actions. Their initial Insert differs from captured-review default Normal. Complete these mandatory adapters and focused installed cases before G08.1/G08.6, independent of Group 09 durability.
  8. Implement this complete Vim engine behind 08.37's neutral editing-context interface, initializing captured review in Normal and command editors in Insert from their concrete contexts and Vim configuration. Full Vim applicability remains required; other engines need no artificial Insert/Normal enum. Use the shared profile/mapping system in 08.34/08.41 everywhere, including query editors, while keeping Vim modes/operators/register semantics and target-specific acceptance distinct.
  9. Contribute Vim mode/context cursor intent through 06.62’s ordinary public descriptor and configurable policy, including the user’s selected shape/blink/color/visibility behavior in Normal, Insert, Replace, Visual and command-line/subprompt contexts. A mode transition changes only the addressed active presentation; background producer controls cannot hijack it, and leaving Vim restores the current active forward/draft context’s cursor rather than stale entry state.


<a id="todo-08-32-1"></a>

- [ ] **08.32.1 — Publish usable per-context Vim mode and dispatch foundations**


<!-- task: {"requires": ["G07", "08.01", "08.02", "08.31.1", "08.37.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [08.32 complete mode delivery](#todo-08-32); [08.01 applicability decisions](#todo-08-01); [08.02 engine choice](#todo-08-02); [08.37.1 shared contexts](#todo-08-37-1); [Vim modes and entry](doc/VIM-INTERACTION.md#modes-and-entry); [E-13](doc/EPICS.md#e-13).
  2. Implement the chosen Vim engine's real per-editor context and mode/dispatch adapter over 08.31.1's public providers and 08.37.1's shared input/context services. Expose the pinned matrix's mode states, command grammar extension points, cursor/selection state and provider-operation interfaces so concrete motion/operator/edit families can be implemented without waiting for their aggregate mode-delivery parent.
  3. Exercise actual Normal and explicit mode entry, initial Insert for command editors, Escape versus outer leave/cancel, and cancellation of partial command dispatch on independently owned editable targets. Transitions never submit, hand off or forward text implicitly. Share mapping dispatch and input provenance with the ordinary key-plane owner rather than adding a private Vim input loop.
  4. Declare the review preparation/admission and document-lifecycle hooks consumed from 08.35.1/08.33/08.36; an unavailable review basis gives an explicit not-ready result. Do not certify complete captured-review modes, all applicable mode variants or full command-editor behavior before those real consumers exist.
  5. **Done when:** the selected engine and its installed ordinary adapter execute bounded literal transition/cancellation cases on real editable targets and preserve independent contexts without leaked application input. Record actual interfaces and focused evidence. Full 08.32 stays pending until its complete applicable mode transitions, edit/retention and all required editor-target integrations are delivered; this child is an early interface prerequisite, not a reduction of that scope.

<!-- Insert immediately after the complete 08.35 block. -->

<a id="todo-08-33"></a>

- [ ] **08.33 — Implement lazy revisioned review edit documents**


<!-- task: {"requires": ["G07", "08.31.1", "08.32.1", "08.35.1", "08.20", "08.22"], "after": [], "priority": 100, "unit": "review-edits"} -->
  1. **References:** [Review edit documents](doc/VIM-INTERACTION.md#review-documents); [Virtual text](doc/VIRTUAL-TEXT.md); [Native contexts](doc/NATIVE-PLUGINS.md); [D-30](doc/DECISIONS.md#d-30); [E-13](doc/EPICS.md#e-13).
  2. Represent a review edit document as actual revisioned data over retained original source: shared immutable base/chunk references plus lazy insert/delete/replace records, stable document identity, inserted-text anchors, modified state and edit/undo provenance. Creating a document or opening another view must not materialize a complete history copy or mutate raw terminal observations.
  3. Expose the effective edited document through ordinary provider read/range/edit/revision/anchor interfaces. Motions, search, yanks/puts, substitutions, macros, filters and undo operate on its effective text; explicit raw reads and source identity remain available. Use the selected engine's real edit transactions and defined undo groups, with stale/conflicting edits reported before unsafe mutation.
  4. Compose raw plus edits into effective editable text first, then source-scoped virtual text, per-view contributions and wrapping, and post-geometry overlays. Original-source annotations map through edits; deleted targets get an explicit orphan/hidden/conflict outcome rather than silently adopting nearby inserted text. Decorations never become the editable data or raw history.
  5. Implement revisioned mappings among raw source, effective source and display, retaining source-backed versus inserted provenance. 08.36's raw/effective toggle preserves a valid anchor where possible; inserted-only text has no raw coordinate and needs an explicit provenance fallback/unavailable result. Neither representation fabricates application-input coordinates.
  6. Reconcile admitted append and producer overwrites/epochs through 08.35's explicit stable-identity policy. Keep dirty edits and their retained basis inspectable on conflict, source deletion or owner teardown; never overwrite edits by blindly attaching a newer producer snapshot.
  7. **Done when:** ordinary native/terminal/semantic paths edit and undo large retained content lazily while raw bytes remain unchanged, annotations preserve provenance and private or explicitly shared documents behave correctly. Establish the 08.18/08.31 provider foundation and implement 08.26/08.33 together using 05.11/05.14/05.15 source/mapping/retention services; 08.36 owns controls/lifetime and 10.21 owns durable publication. Focused cases cover insertion/deletion, undo, source overwrite, anchors, raw/effective switches and bounded copies before G08.
  8. Share revisioned edit/anchor/undo and engine-adapter mechanisms with 08.31's pending-command and Plymux command-prompt targets. Keep the lazy raw-plus-edit overlay specific to captured review; drafts and prompts edit their own real data with separate document identity, cursor/selection, undo and submit/handoff lifecycle. Do not require a fabricated raw-source basis or merge command text into review edits. Integrate both required selected-engine editors through 08.32/08.37 before G08 closes; Vim initializes their command-editing state in Insert.
  9. Keep lazy effective/raw review data, provenance and edit/undo transactions engine-neutral under 08.37. Vim, Emacs and nano operate on the same selected effective document and source/inserted anchors; switching engines preserves dirty text, original raw data, shared-document relations and undo history instead of replacing the review with a materialized scratch copy.

<a id="todo-08-34"></a>

- [ ] **08.34 — Implement shared key-plane sequence mappings**


<!-- task: {"requires": ["G07", "08.37.1", "08.24", "08.38", "08.39", "08.40", "08.41"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim mappings](doc/VIM-INTERACTION.md); [Key-plane sequences](doc/PREFIX-ROUTING.md#key-plane-sequences); [Bindings](#todo-06-31); [Shared input](#todo-06-33); [D-30](doc/DECISIONS.md#d-30); [E-13](doc/EPICS.md#e-13).
  2. Implement key-plane dispatch with retained whole-sequence mapping definitions for ordinary multiplexer bindings and every selected editing engine/context, preserving each engine's mode/prefix policies. Users declare sequences such as `gg` and `<C-w>h`; the shared recognizer manages internal prefix states without requiring manually authored intermediate planes.
  3. Define mode/scope/precedence, key notation, exact and prefix matches, ambiguous-prefix resolution, configurable deadlines, cancellation and recursive/nonrecursive expansion through typed configuration, inspection and enabled add/replace/remove commands. Builds omitting live mutators retain inspection and runtime execution of configured definitions. Keep physical event decoding separate from authoritative server recognition and semantic command dispatch.
  4. Preserve invocation/view/target identity, counts/register/operator grammar and mapped-sequence provenance across deferred input. Integrate Prefix, command prompts, Vim modes and finder/hint ownership through 06.33 so each key is consumed or deliberately forwarded once; stale mappings or pending prefixes cannot replay into another invocation/application.
  5. Bound recursive expansion and pending work with explicit errors, cancellation and fair progress for unrelated views. Macros/repeat in 08.24 use the same semantic layer and lifetime rules; no live mutation borrow spans a key wait.
  6. **Done when:** installed general and Vim mappings accept whole sequences through the same public mechanism, including overlapping prefixes, timeout/cancel, recursive/nonrecursive expansion, rapid input and teardown. Build on usable 06.16/06.31/06.33 interfaces; their early foundation does not wait for all Vim behavior. 08.24 and G08.1/G08.6 complete actual Vim combinations while G12 reuses valid evidence.
  7. Apply full sequence mappings and mode grammar to the pending-command and Plymux command-prompt editors as well as captured review. Preserve the addressed target and current mode through prefixes, macros, timeout and cancellation. For Vim, Escape from initial Insert enters Normal without submission/forwarding; other engines keep their declared entry/state semantics. A process-generation active-routing reset cancels or reconciles pending draft-editor input at the ordinary cut rather than replaying it into a new process. Review/prompt masking continues while base routing updates.
  8. Implement the rich common binding interface from [08.37](#todo-08-37): user commands, existing ahead-of-time native functions, conditional/expression actions, engine-defined macros/repeat, complete prefixes and inspectable resolution/provenance. Each logical-client interaction profile shares one configured definition set per engine across every context using that engine, including contexts with an explicit kind/instance engine override. Use explicit context predicates and eligible action precedence rather than copying or reducing mappings per widget. nano's default simplicity cannot constrain configured capabilities. Context accept/leave/toggle actions, macro-generated events, paste and IME use explicit provenance and eligibility; text or embedded newlines never automatically gain outer execution authority.

<a id="todo-08-35"></a>

- [ ] **08.35 — Implement independent live/frozen review admission and protected retention**


<!-- task: {"requires": ["G07", "08.35.1", "08.32", "08.36", "08.38", "08.39", "08.40", "06.91"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Protected review admission](doc/VIM-INTERACTION.md#streaming-and-retention); [Source retention](#todo-05-15); [Persistence retention](doc/PERSISTENCE-AND-CHECKPOINTS.md); [D-30](doc/DECISIONS.md#d-30); [E-13](doc/EPICS.md#e-13).
  2. Establish a coherent retained review baseline before entering review with any selected engine. Each interaction independently chooses whether new producer content is admitted or its review content is frozen, separately from whether the viewport follows the bottom. This plan does not select live or frozen as the default; expose both policies explicitly and preserve their independent state.
  3. Guarantee access to the entire admitted baseline plus every piece subsequently admitted for the full review interaction under Vim, Emacs or nano, across engine states and tool submodes. Mode switches, scrolling, source rolling retention and raw/effective toggles cannot silently truncate that promised data. Leaving review releases only transient review interests; 08.36 dirty documents retain every base/delta/undo dependency they still need.
  4. Freeze only the invoking review's admission, not the producer, another view or shared source publication. At any position away from the bottom, new output must never automatically move the viewport in any mode. Following is an explicit independent choice and can advance only an eligible view already at the bottom; mode/representation switches do not silently enable it.
  5. Admit append incrementally and treat overwrite/deletion/producer-epoch changes explicitly: preserve the reviewed source revision or reconcile through validated stable identities, retaining edits and conflict status. Raw/effective presentation uses the same admitted or frozen basis; toggling cannot catch up/unfreeze, discard mutations or substitute a new producer epoch. An explicitly shared edit document may publish edits over a larger future extent while each view retains its admitted source cut. A frozen view sees deliberate shared user edits applicable to its admitted basis; edits requiring later output remain outside that projection until admission. Incompatible cuts or edit bases report stale/conflict state rather than silently substituting the newest head.
  6. Bound resident memory through shared immutable backing, incremental reads and supported spill. Reserve capacity before baseline capture, new admission or edits; exhausted memory/storage visibly pauses admission or applies appropriate producer backpressure before losing promised content. Report pending boundaries and recovery choices; a truncation cap or silent discontinuity is not an implementation of the guarantee.
  7. **Done when:** bounded focused cases under every first-party engine, including every applicable Vim mode, retain baseline/admitted text across scrolling, freezing/live admission, raw/effective switches, overwrites and resource pressure, with independent views and no unwanted following. Use 05.15's shared pin/admission mechanisms and supported live backing without requiring a completed Group 09 store; 09.19 integrates durable spill and 10.21 durable review closure. Reuse those cases at G08.2/G08.3/G08.6.
  8. Treat 08.40 engine switching as a change of interaction implementation, not review exit/admission/follow or source ownership. Keep the entire protected baseline/admitted cut, dirty basis and raw/effective representation intact across a successful switch or a rejected switch; no engine can silently truncate, unfreeze or advance the viewport.

<a id="todo-08-35-1"></a>

- [ ] **08.35.1 — Publish protected review admission and lifetime services**


<!-- task: {"requires": ["G07", "05.15", "08.31.1", "08.37.1", "06.81"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [08.35 complete protected review delivery](#todo-08-35); [05.15 retention services](#todo-05-15); [Streaming and retention](doc/VIM-INTERACTION.md#streaming-and-retention); [Editing contexts](doc/EDITING-ENGINES.md#contexts); [E-13](doc/EPICS.md#e-13).
  2. Deliver the engine-neutral live service for coherent review baseline capture, independent live/frozen admission, explicit follow eligibility and retention of the baseline plus every admitted piece. Use the ordinary shared source/provider and pin/backing mechanisms; another view or a continuing producer has independent ownership and progress.
  3. Reserve bounded capacity before admitting a baseline, additional source or edits; use shared immutable backing and the supported live spill path, expose pressure before losing promised data, and preserve dirty-document base/undo interests independently of an interaction's lifetime. A live store does not require completed Group 09 disk durability.
  4. Expose stable revision/epoch cuts, lease ownership and explicit stale/conflict outcomes to the actual editable/review adapters. Raw/effective selection, temporary input ownership and engine changes do not release these leases or silently follow new output; append cannot scroll a viewport away from its retained position.
  5. **Done when:** focused service and installed adapter cases capture a baseline, admit/freeze output, remain away from the bottom, encounter a bounded pressure/overwrite case and release independent owners without truncation, source substitution or dirty-basis loss. Record real handlers and evidence. Full 08.35 remains pending until these guarantees are exercised through every required first-party engine, applicable Vim mode and switching integration; the child supplies their usable common prerequisite.

  6. Use [06.81](#todo-06-81)'s one-identity retained range over bounded backing chunks so protected logical review documents/selections can exceed a contiguous pin helper's former 256-KiB bound. Actual retention admission may pause/fail explicitly while preserving accepted text; it cannot silently shorten protected review state. Consume the usable range foundation without waiting for full Group 06 closure.

<!-- Insert immediately after the complete 08.37 block. -->


<a id="todo-08-36"></a>

- [ ] **08.36 — Ship review-document sharing, dirty lifecycle, and ordinary controls**


<!-- task: {"requires": ["G07", "08.33", "08.35.1", "08.37.1", "06.22", "06.30", "06.33", "06.55"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Raw and edited review](doc/VIM-INTERACTION.md#raw-and-edited); [Ordinary clients](doc/CLIENT-PROTOCOL.md); [Persistence](doc/PERSISTENCE-AND-CHECKPOINTS.md); [D-30](doc/DECISIONS.md#d-30); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Create an independent edit document for the initiating view by default, with explicit commands to share/rebind the same document. Shared edits and undo are document state; each view retains independent mode, cursor/selection, navigation, admission/follow and representation preferences. Apply the shared-document/per-view-cut rule in 08.35: shared user edits do not implicitly admit future producer output into a frozen view, and incompatible bases remain explicit conflicts. Closing a view or leaving Vim does not implicitly discard dirty document data.
  3. Ship ordinary list/inspect/reopen/save/export/discard controls with stable document IDs, modified/conflict state, owner/access scope and visible retained-source dependencies. Saving/exporting edited data names its intended destination and preserves original files on canceled/failed writes. Discard is explicit and releases only data no longer retained by another view/history/export; it does not remove or restart the producer.
  4. Provide a per-view toggle between original captured raw data and the combined raw-plus-review-edits effective text under the selected engine. Preserve the same document, undo/dirty state and other views. Raw presentation is read-only inspection; an edit attempt returns an explicit action to resume the effective edited representation, never implicit PTY forwarding.
  5. Keep meaningful anchors per representation and use 08.33's revision/provenance maps when crossing representations. Inserted-only text has no raw counterpart and gets an explicit fallback/unavailable result. Both representations use 08.35's same admitted/frozen basis, without changing follow/admission. Select the real data before ordinary virtual-text stages, with annotation visibility independent from this toggle.
  6. Distinguish explicit raw export, effective edited export and decorated capture in 06.22's services. Expose the same lifecycle and representation operations through native plugins, terminal/semantic clients and mapped sequences. Source deletion, detach, hidden views and failed operations leave dirty edits recoverable under their document ownership rather than stale implicit client IDs.
  7. Expose bounded owned versioned contribution inputs and source/edit/undo closure for persistence and replacement consumers; exclude pending modes/typeahead/mapping waits from replay. This live task owns in-memory dirty retention and ordinary explicit writes, while 10.21 owns actual durable generation publication, restore/clone and saved meaningful preferences.
  8. **Done when:** installed users edit, leave/reopen, explicitly share, toggle raw/effective, inspect/export/save/discard and recover live dirty documents through ordinary controls without losing their basis or affecting unrelated views. Complete with 08.32/08.33/08.35 and usable 06.22/06.30/06.33 services; G08.6/G08.7 verify live delivery, with actual durable intersections at G10/G12.
  9. Leaving captured review restores 06.55's current active per-view behavior, including any still-valid manual choice; it does not recompute the classification default. Shared classification and new-process reset may update that behavior while review is active. No leave/toggle operation converts review edits into a command draft or sends either to the PTY; raw/effective sharing and mode changes preserve the independent draft data and its explicitly bound target.
  10. Expose review-document controls through all 08.37 engines and the one shared mapping profile. Switching engine/profile selection changes neither document identity/undo nor raw/effective preference, source retention, explicit sharing or 06.55's active forward/draft behavior. The selected engine may reconcile its own cursor/selection/mode state explicitly, without changing another logical client's profile.

<a id="todo-08-37"></a>

- [ ] **08.37 — Implement pluggable editing engines and shared editing contexts**


<!-- task: {"requires": ["G07", "08.37.1", "08.32", "08.34", "08.38", "08.39", "08.40", "08.41"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Shared contexts](doc/EDITING-ENGINES.md#contexts); [Rich bindings](doc/EDITING-ENGINES.md#bindings); [Engine delivery](doc/EDITING-ENGINES.md#delivery); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Define and implement the ordinary public engine interface around actual editing-context/document/view identities, capabilities, revisioned reads/edits/undo, selections, input/event provenance and explicit context actions. The selected engine and configuration initialize engine-specific state from that concrete document/view context, its capabilities and available actions; do not add generic entry intents, a universal Vim mode enum or a private text widget as the host contract. Use existing scoped native services and ownership/lifetime rules.
  3. Select a default engine per user/logical-client interaction profile, inherited by all its Plymux-owned text editing: captured review, pending commands, Plymux command prompts, search and picker/finder queries and other editable surfaces. Support explicit context-kind rules and addressed-context overrides, resolving instance over kind over default with inspectable provenance. Configure rich mapping definitions once per engine and reuse them in every context selecting that engine, with eligible context-action exceptions. Keep each context's text, cursor/selection, undo and engine state distinct; other clients' profiles remain independent, including when their documents are explicitly shared. Do not silently select different engines or reduced mappings per prompt; mixed-engine use is an explicit user choice, not an implicit tmux-style split.
  4. Expose the rich common binding services from 08.24/08.34 in every context: native functions and commands, expression/conditional actions, inspectable definitions/resolution, prefixes and engine-specific macro/repeat policy. Context eligibility and user-configurable precedence distinguish accept/leave/toggle from editing, while macro expansion, paste and IME cannot accidentally submit a command or hand off draft data.
  5. Integrate Vim's complete 08.32 behavior, 08.38 Emacs and 08.39 nano through the same public facilities and provider data/undo authority. Share source mappings, protected retention, raw/effective views and publication instead of adding per-engine content copies, private input loops or a lowest-common-denominator nano path. Existing Vim feasibility evidence supports its engine choice only, not completion of these other engines.
  6. **Done when:** inherited defaults and explicit kind/instance engine overrides resolve correctly across every real editing context through ordinary terminal/semantic/native services, with rich mappings shared per engine and independent editor/client state. Implement alongside 08.31–08.34/08.38–08.41, consuming usable 06.30/06.33/06.56 and provider interfaces without waiting for full G06. Focused ownership/input/edit cases feed G08.1/G08.6; external parity and final installed combinations close at G11/G12.
  7. Expose [06.62’s cursor intent and shared semantic styles](doc/TEXT-STYLES-AND-CURSORS.md#cursor-ownership) through the neutral engine/context contract. Vim, Emacs, nano and external engines use configurable per-context/state cursor policies without a host-wide Vim mode vocabulary; default/kind/instance engine selection and runtime switching publish the correct current cursor while preserving unaffected contexts. Styling and physical fallback are separate from document/source authority.
  8. Integrate 06.63 buffer payload drafts and editable name/query fields, plus 06.68 chooser/customizer text fields, into the same inherited/context-overridden engine system. Vim, Emacs and nano each use shared per-engine mappings, configurable eligible commit/cancel actions and independent drafts; engine subprompts cannot accidentally commit or paste the selected buffer.


<a id="todo-08-37-1"></a>

- [ ] **08.37.1 — Publish usable shared editing-context and binding services**


<!-- task: {"requires": ["G07", "08.31.1", "06.16", "06.30", "06.31", "06.33", "06.55", "06.56", "06.62", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [08.37 complete engine/context delivery](#todo-08-37); [08.34 shared mappings](#todo-08-34); [08.41 profiles](#todo-08-41); [Shared editing contexts](doc/EDITING-ENGINES.md#contexts); [Rich bindings](doc/EDITING-ENGINES.md#bindings); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Implement the ordinary native engine/context contract around actual document/view/context identities, 08.31.1 revisioned provider data, independent editor state, declared capabilities and explicit context actions. Provide registration, creation, event dispatch, cancellation and teardown with ordinary scoped ownership and publication. Keep engine modes inside their engine and retain one data/undo authority.
  3. Expose the reusable binding-definition, whole-sequence recognizer and native command/function/conditional-action facilities owned by 08.24/08.34, with explicit event provenance, prefix/ambiguity/timeout cancellation and context-action eligibility. Deliver usable registered interfaces and bounded real consumers; the later engine owners implement and prove their complete grammar, macro/repeat and customization matrices.
  4. Supply stable profile/context identities and startup instance-over-kind-over-default engine resolution with inspectable shared per-engine definition provenance. Make actual pending-command, Plymux-command-prompt, buffer-edit and editable utility owners use these adapters, preserving independent text/undo and current shell routing. Versioned contribution/publication interfaces let 08.40/08.41 implement complete live profile switching and compiled/runtime policy without requiring their aggregate closure to define the initial interface.
  5. **Done when:** a separately built ordinary engine adapter and installed real editing-context consumers exercise shared mapping/context resolution, an eligible accept/cancel boundary, independent editors and stale/teardown cancellation without leaked or repeated effects. Record real handlers, artifacts and focused evidence. This milestone does not substitute for any first-party engine; full 08.37/08.34/08.41 retain all complete engine, rich-binding, switching/configuration and cross-context integration requirements.

<!-- Insert immediately after the complete 09.13 block. -->

<a id="todo-08-38"></a>

- [ ] **08.38 — Ship the first-party Emacs editing engine**


<!-- task: {"requires": ["G07", "08.31.1", "08.37.1", "08.33", "08.35.1", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [First-party engines](doc/EDITING-ENGINES.md#first-party-engines); [Editing contexts](doc/EDITING-ENGINES.md#contexts); [Bindings](doc/EDITING-ENGINES.md#bindings); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Pin an authoritative Emacs behavior reference and record the applicable editing-family matrix, concrete implementation choice, source/license attribution and actual baseline commands/results. Assign every row to the engine, common provider/binding/context owner or a documented adaptation; an inventory or a few familiar shortcuts cannot close the engine. Preserve the complete Vim matrix independently.
  3. Implement every applicable Emacs editing family through 08.37: text entry, motions, mark/region and selection behavior, kill/yank and related histories, search, arguments/prefixes, undo, configured commands, keyboard macros/repeat and error/cancel behavior as established by the pinned matrix. Keep editor state per context and the shared Emacs mapping definitions consistent across every context that explicitly selects or inherits Emacs, with honest capabilities where a reference operation needs a different host context.
  4. Integrate the engine across every Plymux text-editing context, including review over effective/raw retained source, pending drafts, command prompts and search/picker queries. Use the same rich mapping/native-function/conditional machinery as Vim and nano; context actions have declared eligibility/precedence and no edit or macro text implicitly gains PTY or submit authority.
  5. Package the ordinary first-party engine, default mapping/profile declarations, help/inspection and exact supported behavior. Emacs Lisp compatibility or a new interpreter/compiler is not implied; rich configured functions use existing native ahead-of-time facilities unless a separate language decision is explicitly made.
  6. **Done when:** installed users select Emacs as their profile default or for an explicit context-kind/instance override and use all applicable editing families coherently in every supported context, with independent client/context state, retained source and safe cancellation. Depends on usable 08.37/08.31/08.34 services; implement jointly rather than waiting for their final aggregate closure. Focused reference/provider checks prepare the owned matrix, G08.1/G08.6 run necessary integration, and G11/G12 verify packaged parity.

<a id="todo-08-39"></a>

- [ ] **08.39 — Ship the first-party nano editing engine**


<!-- task: {"requires": ["G07", "08.31.1", "08.37.1", "08.33", "08.35.1", "08.36"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [First-party engines](doc/EDITING-ENGINES.md#first-party-engines); [Editing contexts](doc/EDITING-ENGINES.md#contexts); [Bindings](doc/EDITING-ENGINES.md#bindings); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Pin an authoritative nano behavior reference and record the applicable editing-family matrix, implementation choice, attribution and actual baseline commands/results. Allocate native engine behavior, shared services and explicit context adaptations with reproducible evidence; a text-entry widget or small keybinding demonstration is not this required engine.
  3. Implement all applicable nano editing families from that reference, including text entry, navigation, selection, cut/copy/paste, search/replace, undo/redo, prefix/shortcut behavior and context-safe command/error handling. Expose useful status/help through ordinary services without forcing Vim modes onto nano or weakening the required Vim/Emacs semantics.
  4. Make nano available through 08.37 as an inherited profile default or explicit context-kind/instance override in review, pending commands, command prompts, search/picker queries and all other Plymux text editors. Share the configured nano mapping definitions across every context selecting it. nano retains its default interaction style while supporting the full shared configured commands/native functions, expressions/conditions, prefixes and declared macro/repeat policies; simpler defaults cannot become a limited alternative mapping API.
  5. Operate on common authoritative text/undo/source anchors, protected review admission and raw/effective representation. Keep editor/client state independent, context acceptance explicit and failed/canceled edits recoverable without injecting input, losing retained text or submitting a command.
  6. **Done when:** installed users select nano as their profile default or explicit context-kind/instance override and exercise its complete applicable matrix plus shared rich custom bindings in every supported editing context. Depends on usable 08.37/08.31/08.34, implemented together without circular completed-checkbox prerequisites. Package ordinary defaults/help/assets; focused checks feed G08.1/G08.6 and installed SDK/distribution evidence at G11/G12.

<a id="todo-08-40"></a>

- [ ] **08.40 — Implement optional runtime editing-engine switching**


<!-- task: {"requires": ["G07", "08.37.1", "08.38", "08.39", "06.16", "06.20", "06.46"], "after": [], "priority": 100, "unit": "editing-profile-switch"} -->
  1. **References:** [Engine switching](doc/EDITING-ENGINES.md#engine-switching); [Configuration](doc/EDITING-ENGINES.md#configuration); [Shared contexts](doc/EDITING-ENGINES.md#contexts); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Implement the separately selectable build capability for live engine switching; the normal distribution enables it and includes Vim, Emacs and nano. It is independent of compiled versus runtime configuration, binding mutation and static/dynamic plugin loading. A fixed-configuration build may switch among its included precompiled engines; a switch-disabled build may start with configured context-kind/instance overrides and rebind their engines if live mutators are enabled. All runtime effective-engine changes, including profile-default changes, override set/clear and config reload, obey this flag. No JIT or hot unload is needed.
  3. Expose ordinary inspect/preflight/select-default/set-override/clear-override operations on the authoritative interaction profile and addressed contexts. Default changes update inheriting contexts and preserve explicit overrides; targeted instance changes affect only the addressed contexts, while kind-rule changes affect that kind without displacing instance overrides. Clear resolves the next applicable kind/default rule. Validate included engines, build/capability identity, context compatibility and the entire affected set before publication. Other clients' profiles and unaffected editors remain unchanged.
  4. Quiesce/cancel or reconcile pending key sequences, operators, macros, repeats and IME composition only in contexts whose effective engine changes, with explicit input ownership and no leaked or replayed events. Preserve unaffected editors' pending input/state. Preserve document identities/data, undo, dirty/raw overlays, source/admission/follow, sharing and shell active-behavior state. Map cursor/selection and engine state under explicit reconciliation rules; never pretend that another engine has the same modes.
  5. Publish the selection/rule update and all affected context changes atomically after their adapters are ready. Failure/cancel/unavailable engine leaves the previous default, overrides, effective engines and documents usable, with actionable diagnostics; already canceled input remains canceled rather than being resurrected during rollback. Deferred work and callbacks cannot retain incompatible engine state or address a closed editor. A configuration reload uses this same transaction, never a second switch path.
  6. **Done when:** installed users change default and kind/instance selections among required engines with several mixed-engine editors open, clear overrides back to inheritance, and handle failure/pending input safely while unaffected editors and other profiles remain unchanged. Verify switch-disabled builds accept declared startup mixed-engine configuration yet reject runtime engine changes through commands and reload without disabling editing/configured bindings or permitted same-engine remapping. Depends on usable 08.37–08.39 and 08.41 profile publication interfaces, developed together; focused checks feed G08.6 and final build variants at G11/G12.

<a id="todo-08-41"></a>

- [ ] **08.41 — Deliver compiled and runtime-configurable editing profiles**


<!-- task: {"requires": ["G07", "08.37.1", "08.38", "08.39", "06.16", "06.20", "06.46"], "after": [], "priority": 100, "unit": "editing-profile-switch"} -->
  1. **References:** [Configuration](doc/EDITING-ENGINES.md#configuration); [Bindings](doc/EDITING-ENGINES.md#bindings); [Engine delivery](doc/EDITING-ENGINES.md#delivery); [Compiled configuration](#todo-06-46); [E-13](doc/EPICS.md#e-13); [E-19](doc/EPICS.md#e-19).
  2. Implement an authoritative user/logical-client interaction profile containing its inherited default engine, explicit context-kind rules, addressed-context overrides and rich mapping definitions configured once per engine. Provide ordinary inspect/select/set/clear/configure operations with stable profile/context/configuration identities, provenance, scope and revision; expose effective instance-over-kind-over-default resolution. Other clients remain independent. Common context predicates and eligible action precedence tailor bindings without implicit per-widget engine choices or duplicated/reduced mappings.
  3. Use the same typed 06.16/06.20/06.46 model for user-selected compiled configuration or runtime files plus live changes. Compiled defaults may accept runtime overrides when enabled; publish precedence and startup/live/rebuild outcomes with source-located errors. Rich definitions call existing native functions/commands and support expressions/conditions and engine macro/repeat policy; Vimscript/Lua/Emacs Lisp compatibility and a new compiler/interpreter are separate decisions.
  4. Make included engines, configuration source, live binding/configuration mutators and 08.40 runtime switching independently declared build capabilities. Omit disabled mutation/switch handlers from the authoritative server build with honest inspection and errors, retaining execution of configured bindings, context actions and engine states. A GUI-only restriction cannot enforce a remote server build policy.
  5. Ship the normal distribution with all three first-party engines, runtime configuration/rebinding and runtime switching. Support custom compiled/static profiles selecting included engines and optional mutators/switching, with coherent catalogs/artifact identities and missing-engine/rebuild diagnostics. Such reduced artifacts demonstrate their declared profile rather than claiming the normal distribution's entire feature coverage.
  6. Provide versioned supported profile/configuration identifiers, default and kind rules, supported durable context overrides and engine-specific persistent contribution boundaries to 09.23/10.13/10.15/10.21; keep actual document/undo data shared and pending input/macros/composition absent from replay. Invalid updates leave the prior coherent declarations/effective engines/mappings usable. Default or override changes, including clears and configuration reload, use 08.40's atomic affected-context boundary and independent runtime-switch flag. Switch-disabled builds may configure mixed engines at startup but cannot use live remapping/configuration to change effective engines; report the required restart/rebuild path. Changing only bindings for the same engines remains independently configurable.
  7. **Done when:** installed users choose compiled or runtime configuration, inspect the effective rich profile and exercise normal and selected reduced build capabilities across all editors. Depends on usable 06.16/06.20/06.46 and 08.34/08.37/08.40 interfaces, not full G06; implement reciprocal profile/switch services together. Focused configuration/build checks feed G08.6; G11.3/G11.4 and G12.4/G12.5 verify external authorship and the final distribution without unrelated broad campaigns.

### G08 — Vim conformance and streaming-review gate

<a id="todo-g08-1"></a>

- [ ] **G08.1 — Run the complete applicable reference matrix**


<!-- task: {"requires": ["G07", "06.30", "06.33", "06.55", "06.56", "06.62", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Compare command results, modes, source positions, selections, registers, and explicit external actions against the pinned Vim reference for the supported providers.
  3. Cover adapted/inapplicable rows with explanations and separate upstream compatibility-driver results.
     - Do not replace semantic assertions with screenshot comparison alone.
  4. Include 08.32–08.36's full mode/direct-entry/escape-versus-leave, effective edit/undo, raw/effective inspection, key-plane mapping and protected-admission rows in the existing applicable matrix on a recorded build. Reuse focused results and prepare the real durable intersections for 10.21/G10 rather than launching a second broad suite.
  5. Include the real pending-command and Plymux command-prompt editable targets in the applicable full Vim matrix: initial Insert, Escape to Normal, editing/motions/selection/search/Ex/operators/registers/macros/mappings/undo and explicit submit/handoff/cancel boundaries. Reuse the same engine/reference evidence and run target-specific adapters through 06.30/06.56; these are required editors, not optional examples.
  6. Close the pinned Emacs and nano applicability matrices from 08.38/08.39 alongside the unchanged complete Vim matrix. Reuse common document/source/undo/retention evidence and run bounded engine-specific semantic cases plus each engine in all real editing contexts. Rich custom bindings, eligible context actions and independent editor/client state require actual handlers and results; a simpler default keymap is not permission to omit shared facilities. Include explicit mixed-engine contexts using shared per-engine definitions, alongside the inherited-default case; verify kind/instance resolution without a private reduced query/prompt editor.

<a id="todo-g08-2"></a>

- [ ] **G08.2 — Stress live review under changing presentation**


<!-- task: {"requires": ["G07", "06.30", "06.33", "06.55", "06.56", "06.62", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Run a short, reproducible integration workload using a recorded seed, with one view following output and another reviewing retained history at a different width.
  3. Mix append, progress overwrite, reflow, macros/searches, block selection, inline/overlay add/remove/hide, protected-review retention pressure and loss only of unprotected history.
  4. Assert `gv` source identity and independent review state; preserve failing command streams and seeds.
  5. Use a short deterministic case in every supported Vim mode: capture a baseline, admit output or freeze independently from following, scroll away from bottom, switch modes/representations, append and overwrite, then exercise bounded memory/spill or exhausted-admission pressure. Baseline plus every admitted piece remains retrievable; no silent truncation, jump-to-bottom, annotation retarget or dirty-document loss is valid. Different views keep independent policies and mutations.

<a id="todo-g08-3"></a>

- [ ] **G08.3 — Check scale and extension parity**


<!-- task: {"requires": ["G07", "06.30", "06.33", "06.55", "06.56", "06.62", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [E-13](doc/EPICS.md#e-13).
  2. Exercise large histories and a separately implemented text provider; measure full-history copies, retained memory, pins, and command latency under output.
  3. Check lazy base-plus-edits with shared source storage, one explicit shared edit document and separate default documents, a long retained interaction and bounded pressure. Measure incremental read/copy/resident/retained costs and check pin release/dirty-base preservation. A small fixture or a truncation cap cannot stand in for the protected-content guarantee.

<a id="todo-g08-4"></a>

- [ ] **G08.4 — Exercise fuzzback's real-source behavior matrix**


<!-- task: {"requires": ["G07", "06.30", "06.33", "06.55", "06.56", "06.62", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Fuzzback](doc/FUZZBACK.md); [Vim interaction](doc/VIM-INTERACTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-26](doc/EPICS.md#e-26).
  2. Run S-26 for blank/seeded queries, preview, duplicate rows, primary history, frozen review, alternate screen, annotations, tabs/wide/combining text, and large history.
  3. Accept/cancel/no-match/error in normal/review and every supported selection flavor/corner; race resize/overwrite/newer selection/move/detach and verify stable source landing or explicit cancellation.
  4. Test both Prefix routes, ordinary clients, fast typeahead, and same-view easy-motion conflicts.
  5. Preserve actual reference versus native behavior differences and readiness/copy/pin metrics.
  6. Include effective edited text, inserted/deleted anchors, explicit raw inspection and live/frozen admission while finder snapshots stay fixed. Accept/cancel preserves the originating document/mode/representation and protected baseline, with no query text or labels becoming raw data or edit history.

<a id="todo-g08-5"></a>

- [ ] **G08.5 — Exercise easy-motion and cross-plugin isolation**


<!-- task: {"requires": ["G07", "06.30", "06.33", "06.55", "06.56", "06.62", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Easy-motion](doc/EASY-MOTION.md); [Virtual text](doc/VIRTUAL-TEXT.md); [Fuzzback](doc/FUZZBACK.md); [E-27](doc/EPICS.md#e-27); [E-26](doc/EPICS.md#e-26).
  2. Run S-27's complete supported motion matrix, configurable alphabets, dense grouped labels, Unicode, selection endpoints/corners, cancel/error/no-target, and stale revisions.
  3. Repeat with fuzzback active in another view of the same content, two clients, and independent Prefix targets.
  4. Run a short, reproducible integration workload covering mixed search/hint/stream/resize; assert unchanged source/effects, no leaked input, stable unrelated views, and bounded transient resources.
  5. Rerun persistence exclusion and post-restore source targeting in G10/G12.
     - **Exit:** the full applicable live Vim matrix and first-party fuzzback/easy-motion behavior have evidence; persisted selections, transient-UI exclusion, and final bridge removal rerun in G10/G12.
  6. Exercise labels over effective inserted text and mapped original anchors, then switch/cancel across Vim modes and independent raw/effective views. Preserve 08.35 retention and dirty document ownership independently from transient tool resources; reuse the same source/provider cases where applicable.

<a id="todo-g08-6"></a>

- [ ] **G08.6 — Close every interaction family through installed controls**


<!-- task: {"requires": ["G07", "06.30", "06.33", "06.55", "06.56", "06.62", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Fuzzback](doc/FUZZBACK.md); [Easy-motion](doc/EASY-MOTION.md); [E-13](doc/EPICS.md#e-13); [E-26](doc/EPICS.md#e-26); [E-27](doc/EPICS.md#e-27).
  2. Trace every applicable reference-matrix row and all local fuzzback/easy-motion behavior rows to a finished handler/provider path, shipped command/binding/configuration, and automated source/result assertion. Unallocated or unimplemented applicable rows keep the gate open.
  3. Exercise Normal, Insert, Replace, character/line/block Visual, Select, Command-line/search/Ex and applicable mode variants plus operator-pending input, search, registers, marks/history, mappings/macros/repeat, edit/undo/Ex/fold/path actions, fuzzy query/preview, and all easy-motion families through literal client input.
  4. Repeat representative mixed sequences across differently flowed repeated views, both Prefix strategies, rapid typeahead, source/graph revisions, cancel/failure, and owner teardown. Verify every consumed/forwarded key, selection payload, target identity, and transient-resource release.
  5. Rerun applicable durable-state portions at G10/G12 and confirm first-party/external providers share the same public capabilities.
     - **Exit:** interaction is fully implemented for the declared applicable scope, not an inventory, a chosen engine, or a small set of demonstration motions.
  6. Through ordinary terminal and semantic clients with Vim selected, enter default Normal and explicit other modes, edit a lazy review document, inspect raw/effective representations, undo, leave/reopen, explicitly share, export/save and discard. Run whole mapped sequences such as `gg` and `<C-w>h` in general/Vim planes, including ambiguity/timeout/cancel and recursive/nonrecursive behavior. Verify edited text never becomes implicit PTY input and every implementation item 08.32–08.36 has its real handler and focused evidence.
  7. Verify shared tri-state classification and per-view active routing through actual review, pending-draft and Plymux command-prompt modes. With Vim selected, both command editors start in Insert and provide full applicable modal editing with separate text/cursor/undo; Escape enters Normal without submitting or forwarding. Test two views with differing manual choices, same-process report expiry, a new process overriding those choices even under review/prompt masking, and exit restoring the current active behavior without recomputing it. Draft modal state cannot block reset or flush retained data. Reuse focused Group 06 routing cases and add only the required full-modal intersections.
  8. Exercise 08.37–08.41 through installed controls: inherited default plus explicit kind/instance engine overrides across review, drafts, command prompts and search/picker queries; complete Vim/Emacs/nano behavior; shared per-engine native-function/conditional bindings and engine-specific macro/repeat policies. Check instance-over-kind-over-default resolution, override clearing, default changes preserving overrides, and atomic switching only of affected contexts. Preserve unaffected pending prefixes/macros/IME and other profiles, reconcile affected state explicitly, and retain old selection/data on failure. Verify independent build choices for config source, rebinding and switching with focused variants: fixed-config/switch-enabled and startup mixed-engine/runtime-rebind/switch-disabled, including rejected engine-changing reloads. Reuse provider/reference checks rather than running another broad campaign.
  9. Exercise 06.62 cursor policy across the actual Vim modes and Emacs/nano editing contexts, including pending-command editors, command prompts and engine-specific subprompts. Change focused context or selected engine while a background application changes its own cursor; only the active context controls presentation, leaving restores current ordinary behavior, and other views retain their cursor choices.
  10. Exercise 06.63 buffer payload editing/rename/query and 06.68 editable utility fields with all three first-party engines, shared per-engine mappings and explicit context overrides. Verify commit/cancel, undo, subprompt priority and concurrent buffer/scope conflict without PTY input or loss of dirty drafts; reuse Group 06 store/transfer/privacy evidence.


<a id="todo-g08-7"></a>

- [ ] **G08.7 — Delivery completion: complete live Vim interaction and shipped navigation tools**


<!-- task: {"requires": ["G07", "06.30", "06.33", "06.55", "06.56", "06.62", "06.63", "06.68"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Fuzzback](doc/FUZZBACK.md); [Easy-motion](doc/EASY-MOTION.md); [Client surfaces](doc/CLIENT-SURFACES.md); [E-13](doc/EPICS.md#e-13); [E-26](doc/EPICS.md#e-26); [E-27](doc/EPICS.md#e-27); [E-19](doc/EPICS.md#e-19).
  2. **Delivered result:** installed users can review streaming/retained source and edit real editable providers through every applicable Vim behavior family, with first-party fuzzback and easy-motion available through ordinary bindings, commands, and plugin facilities.
  3. Combine search/motions, operators and selections, registers/macros/repeat, undo/redo where supported, retained selection reuse, fuzzy history search, and grouped motion hints. Copy/export and source/path navigation act on the intended effective edited document or explicitly selected raw representation; sending text to an application remains an explicit action.
  4. Two independent views preserve their own selection/navigation while content streams, wraps, or receives annotations. Both Prefix strategies, private buffers, typeahead, cancellation, unavailable source, and cross-tool transitions have the documented outcomes. Every required applicability row has real implementation and evidence.
  5. **Close when:** all Group 08 implementation items and G08.1–G08.6 establish the complete live interaction path and installed assets. Actual restored selections/registers and tool transient-state exclusion retain their Group 10/12 integration checks.
  6. The delivered live result includes complete mode lifecycle, lazy revisioned review edits and undo, independent-by-default document sharing, raw/effective toggles, sequence mappings, independent live/frozen admission/follow state and retention of baseline plus all admitted text in every Vim mode. Dirty documents retain their basis after leaving. All 08.32–08.36 implementation and preceding live gates are required; 10.21/G10 owns actual disk publication/recovery, avoiding a G08-to-G09 prerequisite.
  7. When Vim is selected, required live delivery includes full modal pending-command and Plymux command-prompt editors, initially Insert, through 08.31–08.34 and usable 06.30/06.33/06.56 services. Their target/cursor/undo state is independent from captured review and from each other; Escape and mode transitions never imply handoff, submission or PTY input. The working basic Group 06 path does not close these modal capabilities, and their required G08 completion does not impose a reverse dependency on full G06.
  8. All 08.37–08.41 work is required before closing live editing delivery: neutral contexts, complete first-party Vim/Emacs/nano integration, an inherited default with explicit kind/instance engine overrides and shared per-engine mappings across an owner's editors, safe runtime switching of affected contexts in the normal distribution and compiled/runtime profile choices. Custom variants may omit declared capabilities but do not substitute for normal-product evidence. Shared document/undo/raw retention and shell behavior survive switching; engine-specific state and transient-input exclusions remain explicit. Group 10 owns actual durable profile/document restoration over these live services, preserving the one-way dependency.

## 09 — Continuous persistence, bounded retention, and honest recovery

**Scope:** E-14; begin after 06.49 and usable public content/profile/annotation/publication/lifecycle contracts, in parallel with 07/08. Complete G07 and the named Group 06 feature consumers for their G09 integrations; do not wait for G06 or 06.48. Read [persistence/checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md). Replace the early observer with an ordinary persistence plugin. Resolve Q-08 and schema/retention portions of Q-13/Q-14/Q-15, plus Q-18 durable private-buffer ownership and client-state exclusions.

<a id="todo-09-01"></a>

- [ ] **09.01 — Select persistence and durability policy with evidence**


<!-- task: {"requires": ["06.49", "09.13.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Implement explicit-save acknowledgment after durable publication and observable bounded-loss autosave under D-18. Choose storage representation, journal/snapshot strategy, group commit/flush mechanics, maximum backlog, actual crash-loss window and retention limits, pinning/spill, and meaningful autosaved profile scope; no numeric values are already approved.
  3. Prototype the expensive/failure-sensitive path and record the tradeoffs before format commitment.
  4. Keep structural, content, profile, producer, and application generations distinct unless a stronger synchronization boundary is actually implemented.

<a id="todo-09-02"></a>

- [ ] **09.02 — Publish versioned schema and contribution services**


<!-- task: {"requires": ["06.49", "09.01", "02.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Provide ordinary plugin registration for serializers, schema versions, migrations, dependency declarations, retained snapshots, and unsupported payload handling.
  3. Keep wire/native/disk versioning separate and avoid Rust/C memory-layout dumps.
  4. Make first-party persistence use public mutation/output/schema facilities; a separately built plugin must be able to contribute real state without private callbacks or shadow records.

<a id="todo-09-03"></a>

- [ ] **09.03 — Capture immutable committed state without holding engine borrows**


<!-- task: {"requires": ["06.49", "09.02", "04.15", "04.16", "04.17", "09.32"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Copy small semantic records or retain immutable chunks during the scoped publication callback, then release live borrows before disk work. Consume 04.15–04.17's committed-change phase with read-only observation and explicit causal identity; intermediate synchronous events do not certify a durable revision.
  3. Include graph/content/profile/annotation/command revisions and relevant producer state.
  4. Apply backpressure and revision validation explicitly; observers must see complete declared commits.
  5. Test snapshots remaining valid while live content moves, overwrites, and is deleted.
  6. Reserve bounded capture capacity before admitting managed durable mutations or the next producer ingestion batch. Committed observers fill that reservation with owned records/chunk references after mutation; a full writer queue is not first discovered as an ordinary rejection after non-rollbackable edits. Raw trusted writers declare capture ownership/bounds, without pretending arbitrary allocations are host-bounded. Pause affected producer reads/durable admissions under pressure while keeping recovery/navigation/transport serviceable where they do not add blocked durable work; preserve complete commits and explicit partial failures.

<a id="todo-09-04"></a>

- [ ] **09.04 — Implement durable writes, recovery framing, and visible failure state**


<!-- task: {"requires": ["06.49", "09.16", "09.17", "09.18", "09.19"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Write versioned records/snapshots with the selected integrity and atomic-publication scheme.
  3. Recover interrupted/truncated tails according to the declared durable boundary, and expose stalled writer, disk-full, retry, and partial-failure state.
  4. Bound in-memory backlog without silently dropping required history or acknowledging undurable changes.
  5. Implement compaction/reclamation without invalidating retained snapshots or selections.
  6. Use segmented framed semantic journals, shared immutable chunks and small generation manifests. After a baseline, materialize checkpoints from prior generations plus complete committed records on the writer side; capture the cut and retained references briefly, then encode/check/write outside live borrows. Publish selectors only after referenced artifacts satisfy durability. Coordinate 09.16/09.19 incremental replay and compaction without losing required intermediate history or forcing each checkpoint to clone the whole live graph.

<a id="todo-09-05"></a>

- [ ] **09.05 — Persist the actual hierarchy and shared resources once**


<!-- task: {"requires": ["06.49", "09.14", "09.17", "09.18"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Store homes, membership, durable IDs/names, canonical content/history, attributes/assets, supported producer-state schemas, and meaningful view profiles.
  3. Preserve multiple references to one resource and independent profile preferences.
  4. Rebuild rectangles, flow/source maps, name/path indexes, and physical-client caches as derived state.
     - Never serialize each view as another copy of the producer or canonical history.

<a id="todo-09-06"></a>

- [ ] **09.06 — Persist invisible output and retained old source**


<!-- task: {"requires": ["06.49", "09.03", "09.19"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Consume append/overwrite/scroll/eviction observations before data disappears, even when no clients or visible frames exist.
  3. Integrate selection/checkpoint/annotation pins with spill, retention expiry, and compaction.
  4. Declare when historical data becomes unavailable and keep limits measurable.
  5. A durable annotation or saved selection must not invisibly pin unlimited history.

<a id="todo-09-07"></a>

- [ ] **09.07 — Capture command histories and launch context through supported integration**


<!-- task: {"requires": ["06.49", "05.17", "09.20", "09.22"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Implement shell-accepted command/region metadata and multiplexer command history, including working directory, argv or explicit shell recipe, relevant environment policy, status, and recovery capabilities.
  3. Distinguish unknown coverage from known empty history; raw keystrokes or echoed output are not authoritative shell history.
  4. Expose command-region context for historical path actions and workflow restoration.

<a id="todo-09-08"></a>

- [ ] **09.08 — Implement explicit recovery strengths and launch policy**


<!-- task: {"requires": ["06.49", "09.13.1", "09.18", "06.41"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Distinguish reattachment to an existing live resource, reconstruction from a recipe, cooperative restoration, and any separately proven process-memory capability.
  3. Recover stored data independently of program launch; automatically reconstruct only recipes covered by an explicit resume policy. Preserve unapproved/nonresumable active-command information without executing it.
  4. Separate an old recovered screen/producer epoch from a newly initialized application; do not start a fresh process in inherited half-initialized terminal state or claim relaunch universally resumes execution.

<a id="todo-09-09"></a>

- [ ] **09.09 — Persist annotations separately from canonical source**


<!-- task: {"requires": ["06.49", "07.07", "09.14", "09.17", "09.18"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Virtual text](doc/VIRTUAL-TEXT.md); [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14); [E-23](doc/EPICS.md#e-23).
  2. Save durable namespace records, target IDs, anchors/revision dependencies, styled runs, and lifecycle once; save view visibility/preferences with profiles.
  3. Expire ephemeral contributions and recompute derived ones or report stale/unavailable state.
  4. Preserve unresolved plugin payloads according to policy.
  5. Restore placement at the new width and keep native Plymux annotations distinct from separately supported Neovim extmarks.

<a id="todo-09-10"></a>

- [ ] **09.10 — Restore graph-bound names, profiles, and entry readiness**


<!-- task: {"requires": ["06.49", "09.18", "09.23", "06.09", "06.10", "06.11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Named workspace entry](doc/WORKSPACE-ENTRY.md); [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14); [E-24](doc/EPICS.md#e-24).
  2. Persist names as object metadata and profile targets as IDs, then rebuild/validate lookup indexes after graph publication.
  3. Entry before graph readiness waits under the documented contract or returns not-ready; a ready workspace with recovering applications reports that status.
  4. Bind restored profiles by identity through rename/move/name reuse.
  5. Entry is never a request to replay active commands or templates.

<a id="todo-09-11"></a>

- [ ] **09.11 — Apply the chosen data-retention and import trust policy**


<!-- task: {"requires": ["06.49", "09.01", "09.19"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Give stored histories, unsaved buffers, environment values, and participant payloads the configured permissions/exclusions and cleanup policy selected under Q-08.
  3. Distinguish imported data from authority to execute recipes or register participants.
  4. Document any supported portability/encryption choices without silently adding requirements.
  5. Verify retention actually removes unpinned expired data and respects still-live payload dependencies.

<a id="todo-09-12"></a>

- [ ] **09.12 — Build deterministic persistence fault injection**


<!-- task: {"requires": ["06.49", "09.16", "09.17", "09.18", "09.19"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Add controlled faults around write/flush/rename or the selected storage equivalents, commit acknowledgment, snapshot publication, compaction, and replay.
  3. Capture expected durable cuts, recovered semantic IDs, queues, and retained pins.
  4. Exercise zero-client changes, a slow writer, disk exhaustion, corrupt/truncated records, missing schemas, and repeated restart.
  5. The test harness must distinguish allowed loss from violated durability claims.

<a id="todo-09-13"></a>

- [ ] **09.13 — Implement persistence's explicit save and restore behavior**


<!-- task: {"requires": ["06.49", "09.01", "09.04", "09.08", "09.20", "09.21"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14); [E-15](doc/EPICS.md#e-15); [Q-08](doc/OPEN-QUESTIONS.md#q-08).
  2. Resolve the operator contract before completing 09.01: selected server/subtree/profile scope, continuous versus explicit save, named generation discovery/inspection, status, restore preview, and chosen-generation restore through ordinary native/client commands.
  3. Define snapshot completeness and last-known-good publication across graph/history/application/plugin assets. Keep the prior recoverable generation available when any required write, participant, or asset fails; cosmetic progress failure must not redefine save success.
     - Distinguish no data to save from unreachable targets, partial capture, timeout, and storage failure. Historical multi-server sweeps are source inspiration, not a new distributed atomic checkpoint requirement.
  4. Set collision and retry policy separately for owned content, live resources, profiles, command histories, and any supported saved registers/buffers. Offer explicit preview/merge/replace/clone choices where supported without treating legacy same-name/index skipping as native identity.
  5. Adapt supported shell-accepted history and lineage with explicit shell/epoch boundaries and missing-integration outcomes. Distinguish source pane captures/editor session recipes from canonical history and dirty-buffer checkpoints already required in 09/10.
  6. Verify transient search/hint UI is excluded while its real source remains saved; expose precise results and retained-generation identities through both clients. Measure capture, payload writing, publication, and restoration separately.

<a id="todo-09-13-1"></a>

- [ ] **09.13.1 — Resolve the persistence operator contract before storage policy commitment**


<!-- task: {"requires": ["06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [09.13 complete save/restore behavior](#todo-09-13); [09.01 durability policy](#todo-09-01); [Persistence behavior](doc/PERSISTENCE.md); [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14).
  2. Resolve the operator decisions explicitly required by 09.13 before 09.01 completes: addressed server/subtree/profile scope, continuous versus explicit save, named-generation discovery and inspection, save status, restore preview/selection, destination association and supported collision/retry choices. Distinguish no data from unreachable, partial, failed or unavailable outcomes.
  3. Specify required generation completeness, acknowledgment and last-known-good behavior for graph/history/application/plugin assets. Preserve the prior recoverable generation when required work fails; retained commands, imported data and entry operations never authorize execution by themselves.
  4. Record the coherent operator contract and expected-value examples in the authoritative persistence/runtime documents and assign its concrete controls to 09.21 and storage/restore behavior to the existing 09 owners. Leave backend representation and measured flush/loss/retention choices to 09.01 rather than pretending a documented operation already persists data.
  5. **Done when:** the decision and command/result contract are concrete and internally consistent with bounded-loss autosave and explicit durable acknowledgment, with a focused design/link review and named implementation consumers. Full 09.13 remains pending until the real backend and installed save/restore controls implement its complete behavior; this child records only the early operator decision already required there.

<!-- Insert immediately after the complete 11.10 block. -->

<a id="todo-09-14"></a>

- [ ] **09.14 — Implement every declared durable-state contribution**


<!-- task: {"requires": ["06.49", "09.02", "06.07", "06.09", "06.10", "06.11", "06.22", "06.39", "06.40", "06.42", "06.43", "06.44", "06.58", "06.62", "07.05", "07.06", "07.07"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14); [Q-08](doc/OPEN-QUESTIONS.md#q-08).
  2. Build a field/resource inventory for ownership, membership, names, layout defaults, node/view themes, profiles, canonical history, attributes/links/assets, producer epochs, command histories, annotations, meaningful Prefix/review state, and plugin contributions. Assign a serializer, version, restore owner, and migration rule to every durable row.
  3. Implement the serializers and restore constructors through the public contribution service, including reference edges and optional/unknown fields. Mark derived or transient rows explicitly instead of accidentally omitting them.
  4. Resolve and implement native register/buffer persistence scopes, if included by the accepted policy. Distinguish absent state, known-empty state, and explicit replacement; an imported snapshot must not silently clear unrelated registers or buffers.
  5. Implement default insertion and validation for supported older records, preserve feasible opaque missing-plugin data, and fail explicitly when a required contribution cannot be interpreted.
  6. **Done when:** an executable inventory round-trips every durable category and verifies each excluded category is regenerated or absent for its stated reason; adding a durable field requires updating this coverage. G09 covers the then-delivered categories and generic opaque contributions; 10.17–10.20 and 11.16 implement actual participant/template records and their round trips before G10/G11 close.
  7. Inventory revisioned review edit documents, retained raw/base closure, inserted anchors, edit/undo provenance, modified state, explicit sharing and meaningful raw/effective view preferences under [D-30](doc/DECISIONS.md#d-30). 08.36 supplies public contribution inputs and 10.21 implements their actual serializer/restore integration; G09 verifies the generic then-delivered contribution path without depending on completed G08 or silently treating future dirty documents as ephemeral UI.
  8. Register 06.58’s declared persistent entity-metadata contribution with stable target ownership and ordinary namespace schemas. Persist only admitted durable values; exclude transient daemon leases, watch/connection identities, pending writes and cached Git results from fresh authority. Restore metadata through normal publication with deleted/missing-target and unavailable-producer outcomes, not resumed daemon execution.
  9. Admit [06.62](doc/TEXT-STYLES-AND-CURSORS.md#style-model) complete durable text attributes, underline/color identities, explicit default/reset and supported producer cursor state through the ordinary versioned contribution inventory. Preserve semantic values regardless of the last connected client’s rendering limits; physical-output caches, currently focused UI cursor ownership and pending escape sequences are transient. Restore declared data without replaying cursor-control bytes as producer input or claiming a live interaction.


<a id="todo-09-15"></a>

- [ ] **09.15 — Implement store opening, startup recovery selection, and shutdown**


<!-- task: {"requires": ["06.49", "09.16", "09.17", "09.18"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14); [Q-08](doc/OPEN-QUESTIONS.md#q-08).
  2. Implement initialization and reopening for the selected backend, configured private storage paths, supported format metadata, and the single-writer ownership mechanism required by that backend.
  3. Discover and validate available committed generations at startup. Distinguish a new empty store, an explicitly selected recovery point, a recoverable interrupted write, and an unusable store; do not silently replace the last case with a fresh workspace.
  4. Connect startup recovery to plugin/schema initialization order and public readiness/status. Enable ordinary clients to inspect a failure and select a supported retry/recovery action before applications launch.
  5. Implement orderly writer drain/flush and shutdown reporting, together with explicit behavior when draining fails or the process terminates unexpectedly. Persistence-disabled operation remains a supported configuration with no false durability promise.
  6. **Done when:** real server start/restart/shutdown exercises new, valid, interrupted, unsupported, and unavailable stores through installed commands, with one authoritative writer and accurate readiness/durability results.

<a id="todo-09-16"></a>

- [ ] **09.16 — Implement journal encoding, batching, and durable acknowledgments**


<!-- task: {"requires": ["06.49", "09.01", "09.02", "09.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-04](doc/EPICS.md#e-04); [E-14](doc/EPICS.md#e-14).
  2. Encode the selected versioned record/transaction framing, lengths and integrity checks, semantic commit identities, and resource revisions. Preserve complete published mutations rather than treating each field notification as an independent structural commit.
  3. Implement the writer queue and batching/group-commit algorithm, including short writes, interrupted operations, flush ordering, and acknowledgment only after the selected durability condition is satisfied.
  4. Enforce configured backlog bounds and report backpressure or failure without dropping authoritative history. Retained data in queued records must stay valid while live resources mutate or disappear.
  5. Publish pending/written/durable/error boundaries through the public status service and measure acquisition, encoding, copy, queue, flush, and acknowledgment costs separately.
  6. **Done when:** journal bytes or backend equivalents recover complete semantic commits under controlled write interruptions, acknowledgments match the durable cut, and sustained hidden output respects the configured queue bound.
  7. Consume 09.03's pre-admitted capture reservations and charge queued/running/written-but-retained data to their actual owners. Sustained storage failure must eventually slow affected producers if both memory bounds and required lossless history are preserved; expose writer pressure and any missed durability window rather than acknowledging success. Verify a bounded stalled-writer case with continued control/recovery service, no silent history loss and no routine post-mutation queue rejection that forces a host stop.

<a id="todo-09-17"></a>

- [ ] **09.17 — Implement coherent snapshots and last-valid-generation publication**


<!-- task: {"requires": ["06.49", "09.03", "09.14", "09.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14); [E-16](doc/EPICS.md#e-16).
  2. Capture the declared graph/content/profile cut and materialize its required immutable chunks, assets, contributed state, and currently registered contribution payloads into staging under the selected backend. G09 proves generic contribution publication; 10.16/10.17 add the real application participant transport and payload gathering.
  3. Write a manifest that identifies the actual artifacts and their versions/generations. Distinguish unchanged layout from changed history, buffers, application payloads, or plugin state; equal structural text cannot select stale sidecars.
  4. Publish the recoverable generation and update latest/named selectors only under the chosen completeness/durability policy. A required artifact failure leaves the previous valid recovery point accessible and reports what failed.
  5. Implement explicit partial-checkpoint status for allowed missing/failed participants, and retain their failure records. Cleanup of uncommitted staging must not delete committed or still-pinned data.
  6. **Done when:** failures at every artifact/publication boundary preserve a usable prior generation, and each published generation restores the exact referenced collection without depending on a mutable global sidecar.

<a id="todo-09-18"></a>

- [ ] **09.18 — Implement recovery reading and semantic reconstruction**


<!-- task: {"requires": ["06.49", "09.02", "09.14", "09.16", "09.17"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14); [E-15](doc/EPICS.md#e-15).
  2. Read supported snapshot/manifests and journal segments, validate framing and artifact references, identify the last complete recoverable cut, and handle invalid/truncated tails according to the selected policy.
  3. Reconstruct canonical objects/resources and apply committed semantic changes into staged state; validate ownership/reference constraints before publishing the recovered graph.
  4. Rebuild indexes and independent view caches at requested dimensions. Historical terminal effects, command execution, and template evaluation must not occur during data reconstruction.
  5. Surface unsupported schemas, missing artifacts, unresolved plugins, allowed crash loss, and chosen recovery boundaries through inspectable results; preserve original recovery inputs while resolving failures.
  6. **Done when:** real saved fixtures recover through startup and explicit restore paths to the expected graph/content/profile identities, and corrupt or incomplete inputs produce precise actionable outcomes rather than silent data loss.

<a id="todo-09-19"></a>

- [ ] **09.19 — Implement history spill, retention, compaction, and generation deletion**


<!-- task: {"requires": ["06.49", "05.15", "05.18", "09.16", "09.17", "09.18", "09.28"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-06](doc/EPICS.md#e-06); [E-14](doc/EPICS.md#e-14).
  2. Implement storage and retrieval of retained history/chunks under the accepted pin/spill policy, including source attributes/assets and overwritten revisions needed by saved selections or annotations.
  3. Account for live review, queued writes, retained generations, active exports/imports, contributed state, and application payloads before reclaiming a chunk or asset. Release temporary tool pins when their invocation ends.
  4. Implement compaction and configured generation pruning as recoverable backend operations; preserve the current valid selector and all still-referenced data during interrupted compaction or deletion.
  5. Provide generation listing, retention/exclusion status, and supported explicit deletion operations through public commands, with clear pinned/unavailable outcomes and bounded metadata growth.
  6. **Done when:** long-running hidden output and repeated snapshot/export/delete cycles stay within declared bounds, expired unpinned data is actually reclaimed, and retained source remains readable after restart.
  7. Reclaim shared chunks only after the retention closure across live readers, journal/checkpoint generations, undo branches and prepared replacement releases them. Coordinate incremental checkpoint materialization with 09.04 and structural bases with 06.45/09.28; branch pruning must neither duplicate archived payloads nor end live-process escrow prematurely. Keep compaction outside live mutation borrows and preserve previous-valid-generation recovery through interrupted reference/selector updates.
  8. Honor 08.35 interaction baseline/admitted-text leases and 08.36 dirty-document base/delta/undo references in the shared retention closure; temporary finder cleanup and mode exit do not reclaim them prematurely. Supported spill bounds RAM while preserving protected text; exhausted storage reports pressure before admitting additional data or edits. 10.21 adds durable review-document generations without copying whole raw histories into every document or requiring G08 to wait for G09.

<a id="todo-09-20"></a>

- [ ] **09.20 — Complete durable integration of the supported shell history adapters**


<!-- task: {"requires": ["06.49", "05.17", "09.14", "09.16", "09.18"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Local persistence source](doc/SOURCES.md#l-03); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14); [R-16](doc/REQUIREMENTS.md#r-16).
  2. Extend the supported live shell adapters and matrix delivered in 05.17 with actual durable history/restore integration; use the maintained Bash/Zsh fixtures as the initial candidates. Supply install/enable/disable and capability-detection paths that preserve existing user prompt/hooks.
  3. Capture accepted command events and supported prompt/command boundaries, cwd at execution, start/completion/status, shell/resource/epoch identity, and declared history coverage. Keep typed recipes, observed process argv, and inferred information distinguishable.
  4. Preserve shell admission rules, repeated admitted commands, multiline records, shell-kind isolation, final-command flush, and nested-shell epoch transitions. Attach by explicit local resource identity and publish metadata through the chosen trusted integration path, not arbitrary terminal output.
  5. Restore supported shell history without executing it, deduplicate replay/import by stable event/generation identity, and report unsupported or missing integration. If layered Sherstory support is adopted, implement it as a declared adapter with bounded optional-daemon behavior rather than requiring the entire external subsystem.
  6. Run actual accepted-shell configurations with normal commands, errors, directory changes, multiline input, nested shells, process exit, reconnect, checkpoint, and restore; preserve unrelated user history and hooks.
  7. **Done when:** the packaged adapters deliver real shell-accepted command/history metadata end to end and restore it at the declared scope; a parser-only fixture or documentation of hooks is insufficient.

<a id="todo-09-21"></a>

- [ ] **09.21 — Ship save, generation inspection, and recovery controls**


<!-- task: {"requires": ["06.49", "09.13.1", "09.15", "09.17", "09.18", "09.19", "06.30", "06.32"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-14](doc/EPICS.md#e-14); [E-15](doc/EPICS.md#e-15).
  2. Implement the selected command names and terminal/non-TUI interactions for status, explicit save/checkpoint, destination association/detachment, generation discovery/inspection, chosen-generation restore planning, and live-state recovery actions. Subtree restore/clone planning and execution are implemented by 10.14/10.15; reserve and discover their capabilities without claiming them complete at G09.
  3. Resolve scope by server/object/view identity and preserve invoking-client prompt context. Distinguish whole-hierarchy snapshots, subtree packages, and selected profiles; selecting a restore source must not silently overwrite future-save associations elsewhere.
  4. Display durable/pending/partial/skipped/failed results, target and generation IDs, unresolved dependencies, retry actions, and observable application restoration stages. Progress cleanup is independent of whether publication succeeded.
  5. Implement the selected save-before-close operation, if included, using a verified save result and an explicit lifecycle action. Failure never destroys the live subtree; closing an ordinary view remains independent of persistence and content ownership.
  6. **Done when:** a user can save, locate, inspect, select, and recover real state entirely through shipped interfaces without editing a database, a `last` symlink, or invoking internal test helpers.

<a id="todo-09-22"></a>

- [ ] **09.22 — Implement multiplexer command history and historical context access**


<!-- task: {"requires": ["06.49", "09.14", "09.16", "09.18", "05.17", "06.39", "06.40", "06.100"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Vim interaction](doc/VIM-INTERACTION.md); [Ordinary client protocol](doc/CLIENT-PROTOCOL.md); [R-16](doc/REQUIREMENTS.md#r-16); [E-14](doc/EPICS.md#e-14).
  2. Record the accepted semantic multiplexer command, explicit target/view identity, origin, ordering, result/status, and relevant captured context at the command-dispatch boundary, under the selected retention/privacy policy. Preserve owner visibility for private buffer payloads/metadata in command history and inspection; common history must not reveal private data through captured arguments or results.
  3. Keep client-entered commands, plugin-issued operations, internal restore actions, and shell-accepted history distinguishable. A restore replay must not become a second set of user commands or trigger their external effects again.
  4. Implement public history listing/query/export and provider access to command-region cwd/launch context used by review, `gf`, filters, and recovery; report unavailable historical context explicitly.
  5. Integrate history serialization, migration, exclusion, and restore with one record stream per declared scope rather than copies for every view.
  6. **Done when:** accepted and failed commands retained by the selected policy survive supported restart from both ordinary clients with honest context/provenance and explicit retirement/gap state; historical source actions resolve the originating command's context correctly or report that its context was retired.
  7. Consume [06.100](#todo-06-100)'s existing live byte/record accounting, rolling/preserve policy, protected-reader/pending ownership and explicit retirement gaps. Serialize and restore that same authorized record stream and effective policy; restoration must not duplicate records, restart expired retention implicitly, reveal another owner's payloads or add a separate unbounded live history. Coordinate durable references with 09.19's retention closure without making 06.100 depend on disk persistence.

<a id="todo-09-23"></a>

- [ ] **09.23 — Persist presentation preferences while excluding live client UI and subscriptions**


<!-- task: {"requires": ["06.49", "09.14", "09.18", "06.07", "06.09", "06.10", "06.11", "06.35", "06.36", "06.37", "06.38", "06.52", "06.56", "06.57", "06.60", "06.61"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Persistence](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-14](doc/EPICS.md#e-14); [E-15](doc/EPICS.md#e-15); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Classify surface invocations, query/highlight/input state, pending accept/paste actions, live connection/subscription IDs, and temporary preview interests as transient. Keep real backing buffers, workspaces, and supported per-view preferences under their actual durable policies.
  3. Implement serialization of explicitly supported surface presentation defaults and independent selected-window/zoom/layout/flow preferences with durable target references. Derived dimensions and cached frames rebuild for the new client.
  4. Fresh attachment creates independent logical-client state. Explicit resume rebinds the retained logical client through fresh connection/view/subscription identities and compatibility checks, with no automatic surface reopening, replayed action, producer duplication, or alteration of another resumed view.
  5. Integrate the same exclusion/ownership metadata into subtree package contributions; 10.14/10.15 verify actual export/import/clone after their implementation lands.
  6. **Done when:** ordinary saves with active pickers and multiple subscribed sessions round-trip declared content/preferences while transient UI and subscriptions are absent. G09.5 owns the recovery gate and G10/G12 repeat package/final cases.

  7. Persist the meaningful floating arrangement from 06.52 (position, dimensions and stacking preferences) through the ordinary versioned view-profile contribution. Restore independent arrangements without moving content, reviving a pending drag or restoring live subscriptions. Its usable adapter is required for G09.5, not for starting unrelated Group 09 work.
  8. Keep transient Vim/mapping/typeahead invocations separate from durable edit-document data. Leaving or restoring a mode cannot discard dirty text, replay pending keys or silently unfreeze/re-enable following. 10.21 saves document binding and meaningful raw/effective representation preferences with correct logical-owner scope; pending input remains excluded.
  9. Persist [06.57's visit history](doc/NAVIGATION-HISTORY.md#persistence) as per-context data: stable visit/target references, chronological branch order, current cursor, bookmarks and selected retention policy. On explicit compatible resume, bind fresh connection/view/subscription identities to the retained authorized logical-client/navigation owner; create/remap new logical owners only for explicit clone/import. Then reconcile deleted targets by contraction and deterministic cursor fallback, without reopening UI, replaying visits or creating producers. Keep independent contexts separate. Its usable contribution is required before G09.5/G09.6 close, not before unrelated Group 09 implementation starts.
  10. Distinguish 06.56's retained pending-draft text from transient key queues and handoff requests. Reconnect can recover the existing draft through explicit logical-context rebinding while invalidating old readiness/classification and effect authority; no save/resume path may turn that data into shell execution. Implement the declared supported draft-data persistence contribution, including owner, draft revision/text and destination provenance, rather than serializing an in-flight handoff. Restore recoverable drafts with fresh validation and no automatic editor claim, insertion or submission; require 06.56's usable contribution before G09.5/G09.6 close.
  11. Admit the versioned engine/profile/configuration contribution from 08.37/08.41 when available: stable authorized profile owner, inherited engine default, explicit context-kind rules and durable addressed-context overrides, configuration identity and supported declared preferences, separate from actual document/undo state. Preserve this contribution through ordinary storage without serializing pending modes/sequences/macros/repeats/IME or context-accept authority. Group 09's basic store does not wait for full G08; 10.13/10.15/10.21 validate actual supported engine/profile restore after those live services exist. Missing engines or incompatible compiled profiles report explicit reconcile/unavailable outcomes, not silent data loss or execution. Retain a context override only where the context has a supported durable stable identity; ordinary kind rules and defaults survive without recreating transient editors. Preserve inherited versus explicit selection so a future default change does not accidentally overwrite an override.
  12. Persist the supported 06.60/06.61 view/profile theme preferences and their explicit policy, palette, time/location source and manual-override declarations. Recompute time-dependent colors and freshness on resume; do not serialize active timers, location-provider requests, status caches or metadata subscriptions as live work.


<a id="todo-09-24"></a>

- [ ] **09.24 — Implement private-buffer ownership across persistence and recovery**


<!-- task: {"requires": ["06.49", "09.14", "09.18", "06.39", "06.40", "06.63"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [Persistence](doc/PERSISTENCE.md); [E-14](doc/EPICS.md#e-14); [E-15](doc/EPICS.md#e-15); [E-30](doc/EPICS.md#e-30); [Q-18](doc/OPEN-QUESTIONS.md#q-18); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. Implement the accepted resumable logical-client owner and server-wide common scope. Resolve remaining Q-18 resume claims/concurrent-resume mechanics, disconnect retention, and durable private-buffer inclusion. Distinguish intentionally ephemeral buffer data from transient picker UI and report any configured loss/retention explicitly.
  3. Implement versioned payload/scope/owner records, creation-default preferences where supported, and promotion records in the normal store. Recovery cannot attach private data to a reused wire connection ID or silently convert it to common scope.
  4. Apply owner-aware inclusion and access to snapshots and public export/inspection commands; preserve restricted/unresolved data when the recorded owner cannot rebind. 10.14/10.15 apply the same rules to actual import/clone and collisions.
  5. Handle a save interrupted during individual publication and a later client reconnect without leaking unselected private buffers or confusing absent/private/common records. Preserve common buffers and canonical source according to their separate policies.
  6. **Done when:** live and recovered clients observe the declared private/common ownership, creation defaults, and per-buffer publication history through ordinary services; G09.5 checks actual recovery and G10/G12 cover package/final integration.
  7. Persist 06.63’s admitted common/private buffer names/bytes, creation/default-selection metadata, manual collection ranks and independently owned dirty edit drafts with target/base provenance. Restore privacy, deterministic order and explicit missing/deleted/conflicted targets without committing a draft, recreating an absent target or replaying a tagged paste/delete/file write. Live tags, pending effects and picker invocations remain excluded. Consume the feature’s versioned contribution inputs; this later durable path is not a prerequisite for its Group 06 implementation.


<a id="todo-09-25"></a>

- [ ] **09.25 — Define live executable transfer and plugin readiness**


<!-- task: {"requires": ["06.49", "G07", "06.17", "06.41", "06.45", "06.46", "09.02", "09.03", "09.28", "09.29"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Live server replacement](doc/LIVE-SERVER-REPLACEMENT.md); [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [Persistence](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-03](doc/EPICS.md#e-03); [E-10](doc/EPICS.md#e-10); [E-14](doc/EPICS.md#e-14); [E-19](doc/EPICS.md#e-19).
  2. Specify a planned live replacement boundary that reconstructs server/plugin state in a new compatible executable while retaining existing external child processes and their usable I/O. Separate this from crash recovery, relaunch recipes, application checkpoints and arbitrary native module hot unload.
  3. Define versioned transferable state, coherent source/history/graph/view identities, descriptor/process/endpoint authority and plugin-owned state readiness. Retained pointers, Rust layouts, live borrows, callback closures and native code addresses are not a portable transfer schema; declare drain/cancel/reconstruct handling for workers and pending effects.
  4. Require preflight of the candidate binary, compiled configuration/static closure, schemas and each active plugin's transfer capability before crossing the handoff boundary. Expose unsupported/incompatible contributors rather than silently dropping their state or relaunching their children. Reuse 09.28's persistence-plugin contribution serialization/deserialization for structural undo/redo branches and retention records; preserve the undo tree through planned replacement. Add explicit live descriptor/process handoff metadata without inventing a separate incompatible undo codec or resetting active orphan grace deadlines.
  5. Permit a bounded visible pause and client reconnect with a clear server-switching state, preserving logical identities and input/effect accounting. Decide the precise connection-transfer/resubscription mechanism with evidence; live wire connections need not remain uninterrupted. No blind replay of commands, application input or launch requests is allowed.
  6. **Done when:** a reviewable transfer contract and executable preflight/encode/decode/readiness mechanisms cover real host and ordinary plugin state with focused compatibility/invalid-state cases. Depends on 06.17/06.18/06.41/06.45/06.46, Group 07 lifecycle contracts, Group 09 schemas and 09.28's reusable undo contribution format; 09.26/09.27 implement the actual replacement/control path before G09. This new work does not reopen completed extraction or native-host evidence.
  7. Define bulk preparation while the old server serves, followed by a bounded final delta and essential authority restoration. Admit handoff only when retained changes, active contributor state and writer debt fit the declared pause/transfer budget; nonconvergence leaves the old server usable with an actionable result. Codecs are reusable without activating persistence workers, and live owners remain required independently of config bindings. Define pending-worker cancellation/reconciliation without waiting indefinitely or replaying submitted effects; full history serialization and hidden-cache reconstruction cannot be inside the switching pause.

  8. Under D-29, align transfer ownership with 09.29's surviving process service instead of treating same-process execve as the sufficient initial architecture. The selected mechanism may replace the main image while the process owner retains PTYs and accepted effects. Planned preflight and final-delta guarantees remain; 09.30's already retained checkpoint/tail supplies the distinct unplanned recovery boundary.


<a id="todo-09-26"></a>

- [ ] **09.26 — Replace the live server executable while preserving children**


<!-- task: {"requires": ["06.49", "09.25", "09.29", "09.30", "09.23"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Live server replacement](doc/LIVE-SERVER-REPLACEMENT.md); [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [E-03](doc/EPICS.md#e-03); [E-08](doc/EPICS.md#e-08); [E-10](doc/EPICS.md#e-10); [E-14](doc/EPICS.md#e-14).
  2. Implement the selected OS handoff/re-execution mechanism with one owner for each live process, PTY, descriptor, endpoint and reaping duty. Preserve actual child identity and job-control/I/O behavior across the new server image; unchanged names or newly launched equivalents are not evidence of preservation.
  3. Reach a safe mutation/publication boundary, bound admission and producer/client queues, capture the declared transfer state and resume ingestion/input under the new runtime without duplicated effects, lost authoritative output or stale callbacks. Keep external applications running through the bounded pause, including invisible output and an external Neovim instance.
  4. Reinitialize ordinary plugins from admitted state/configuration with compatible build identities and declared native-app reconstruction. Reconcile frames, logical clients/subscriptions and lifecycle outcomes under 09.25's chosen reconnect policy; present switching progress until the new server is genuinely ready.
  5. Implement failures before and after the handoff commit point with honest recovery guarantees. A failed preflight must leave the current server usable; later rollback/fallback claims require an actually implemented surviving authority or recoverable transfer path. Handle child exit, signals, PTY pressure and candidate startup failure without double-reaping or removing a surviving endpoint.
  6. **Done when:** two identified installed compatible builds replace one another through ordinary controls while real child PIDs/resources, source output and selected application state remain coherent. Depends on 09.25 and production runtime/persistence services; G09.2/G09.4 run bounded handoff/failure cases and G12.5 verifies the final supported distribution. This item establishes planned live replacement. D-29 separately requires scoped same-boot main-server crash survival through 09.29–09.31; that evidence cannot be inferred from this planned handoff.
  7. Implement bulk preparation and catch-up before quiescing admission; transfer the bounded final source/parser/descriptor/effect cut and rebuild process/input authority before lazily restoring historical indexes and hidden presentation. Use the accepted reconnect/resync option rather than requiring every presentation cache or client codec buffer to transfer. Focused cases vary retained history while holding essential live state fixed, reject nonconverging contributors before handoff, and distinguish destination authority readiness from completed cache warmup. Platform mechanism selection remains 09.25's compatibility obligation.

  8. Integrate the surviving process authority from 09.29 and its stable controller generations with the chosen replacement mechanism. Reuse 09.30's recovery representation; preserve the explicit planned handoff cut, while a failed destination can leave resources claimable through 09.31. Verify the actual surviving owner and endpoint cleanup rather than relying on descriptor inheritance alone.


<a id="todo-09-27"></a>

- [ ] **09.27 — Ship live replacement controls and recovery reporting**


<!-- task: {"requires": ["06.49", "09.25", "09.26", "06.32", "06.42"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Live server replacement](doc/LIVE-SERVER-REPLACEMENT.md); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [Client protocol](doc/CLIENT-PROTOCOL.md); [E-10](doc/EPICS.md#e-10); [E-14](doc/EPICS.md#e-14); [E-19](doc/EPICS.md#e-19).
  2. Register ordinary inspect/preflight/start/status operations for a selected candidate executable/configuration, with the current/candidate identities, incompatible plugin/schema diagnostics and an explicit transition/commit state machine. Define cancellation only at phases where the implementation can honor it.
  3. Publish a visible server-switching indicator and actionable progress/failure outcomes through terminal and semantic clients, allowing the accepted bounded pause/reconnect. Preserve logical target selection and clearly distinguish pending, ready, rejected and recovery-required outcomes from a successful durable save or completed application operation.
  4. Ship documented recovery/operator steps for failed preflight, interrupted handoff, unsupported plugin state, candidate initialization failure and client reconnect. Do not replay unresolved side-effecting requests; expose their accounted outcome or explicit uncertainty at the defined boundary.
  5. **Done when:** an installed user can preflight and replace a server from its ordinary interfaces, observe switching/reconnection and diagnose the bounded failure cases without private scripts. Depends on 09.25/09.26, 06.32/06.42 and the usable production parser/dispatcher interface from 06.49, not completed 06.19 inventory; G09.4 reuses actual handoff evidence, and final packaging/operator coverage belongs to 12.09/12.10/G12.5.

<a id="todo-09-28"></a>

- [ ] **09.28 — Persist structural undo branches and resource retention records**


<!-- task: {"requires": ["06.49", "05.18", "06.45", "09.02", "09.14", "09.17", "09.18"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Plugin applications](doc/PLUGIN-APPLICATIONS.md); [Live server replacement](doc/LIVE-SERVER-REPLACEMENT.md); [Persistence](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-11](doc/EPICS.md#e-11); [E-14](doc/EPICS.md#e-14); [E-19](doc/EPICS.md#e-19).
  2. Implement the persistence plugin's versioned serialization/deserialization of 06.45's structural undo tree: stable branch/history identities, current position, operation/scope records, inverse/forward structural state, reference bindings and retained payload ownership. Use ordinary contribution/publication facilities with a coherent graph/source cut; this is separate from provider text undo in 08.26.
  3. Persist 05.18's resource-retention/grace records and branch pins with explicit bounds, pruning and expiry metadata. Restore deadlines without starting a fresh grace period on save, restart or executable replacement; distinguish retained structural information from a live process that may no longer exist.
  4. Reconstruct a usable branching history with identity/revision validation, unavailable-resource outcomes and inspectable conflicts. A restored undo record cannot resurrect a dead process, silently adopt a reused PID or authorize duplicate launches. Planned executable replacement binds preserved live resources only through 09.25/09.26's validated process/descriptor handoff.
  5. Expose this same contribution codec to 09.25–09.27 so planned replacement preserves undo/redo branches through the persistence plugin rather than a special second undo-state implementation. Check version incompatibility, interrupted generation publication, pruned branches, expired grace and missing resources; retain the prior valid generation and actionable recovery state.
  6. **Done when:** an installed save/restore round-trips the structural undo tree and bounded retention metadata, and the ordinary contribution codec is reusable by the live-transfer path with focused encode/decode evidence. Actual planned replacement and preserved live child identities are 09.26/G09.4 integration obligations, not a prerequisite for closing this codec task. Depends on 05.18/06.45 and 09.02/09.14/09.17/09.18; deliver its reusable codec before 09.25 transfer integration. G09.1/G09.2 verify durability and G09.4 verifies replacement, sharing applicable evidence.
  7. Before choosing the undo codec and compaction layout, define shared revision/chunk references and the reachable retention closure across undo branches, checkpoints, active readers and live replacement. Avoid copying whole graph/history payloads into each branch when immutable data can be shared; keep branch-specific metadata and required inverse state explicit. Coordinate deduplication/reclamation with 09.19 and 05.15/05.18, preserving prior valid generations, live grace deadlines and honest unavailable-resource recovery.
  8. Serialize scoped structural deltas, shared payload references and materialized bases through one contribution codec reusable without opening the persistence store or starting its workers. Preserve same-boot grace deadlines; define conservative cross-boot expiry behavior rather than restarting the original duration. Round trips and pruning preserve branch identity, affected-object conflict checks, shared retention closure and previous-valid generations; live resource rebinding remains the validated transfer path's responsibility.

<a id="todo-09-29"></a>

- [ ] **09.29 — Implement a surviving process owner and exclusive terminal I/O authority**


<!-- task: {"requires": ["06.49", "09.02", "09.03", "06.76"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Server crash survival](doc/LIVE-SERVER-REPLACEMENT.md#server-crash-survival); [Runtime lifecycle](doc/RUNTIME-AND-COMMANDS.md#runtime); [D-29](doc/DECISIONS.md#d-29); [E-03](doc/EPICS.md#e-03); [E-08](doc/EPICS.md#e-08); [E-14](doc/EPICS.md#e-14).
  2. Define and implement a small separate trusted process owner for supervised external applications: launch/reaping, PTY masters, serialized reads/writes, resize/signals and child lifecycle. Keep arbitrary plugins, workspace policy and rendering in the replaceable main server. Use the ordinary runtime process facility as the common API; one logical owner remains authoritative across server generations. Before publishing launch readiness or delivering first output, retain a recoverable initial resource/binding/profile/epoch and content/parser base; an interrupted launch remains an explicitly claimable pending resource rather than an anonymous surviving child.
  3. Establish authenticated local attachment, stable resource/process identities and exclusive controller generations. Reject or fence stale/second controllers before I/O or lifecycle effects; distinguish accidental main-server loss from explicit destructive stop. Preserve applications and PTYs during a delayed restart while this owner and the OS remain alive, including child exit and no-client intervals.
  4. Retain accepted write request identities, outcomes and partial offsets in the surviving owner, with bounded retry/deduplication state and explicit expired or uncertain outcomes. Apply the same ordering to terminal replies, resize and signals; reconnect cannot resend a written prefix or leave competing readers/writers/reapers. This accounts for PTY effects, not exactly-once arbitrary application actions.
  5. Integrate bounded producer-event retention/backpressure with 09.30's checkpoint/tail protocol. Package owner launch, endpoint access, failure-domain separation and explicit cleanup through production services. Owner/reboot failure has separately reported durability/reconstruction strength.
  6. **Done when:** an installed main server can be killed without cleanup and restarted later while a real supervised process retains identity, I/O ownership and accounted writes, with focused stale-controller and child-exit cases. Define this boundary during early runtime planning; full implementation follows 06.49 and its usable process/lifecycle/transport APIs and integrates with 09.30. It is not a prerequisite to initial 06.49 delivery. G09.2/G09.4 verify the combined path; G12 packages and accepts it on declared targets.

<a id="todo-09-30"></a>

- [ ] **09.30 — Recover terminal state from a surviving checkpoint and ordered event tail**


<!-- task: {"requires": ["06.49", "09.29", "05.12", "05.14", "09.02", "09.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Server crash survival](doc/LIVE-SERVER-REPLACEMENT.md#server-crash-survival); [Persistence capture](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Terminal state](doc/TERMINAL-STATE.md); [D-29](doc/DECISIONS.md#d-29); [E-06](doc/EPICS.md#e-06); [E-08](doc/EPICS.md#e-08); [E-14](doc/EPICS.md#e-14).
  2. Retain a coherent versioned recovery checkpoint outside the main-server heap, pairing canonical content/history and stable resource bindings with producer parser/mode continuation and a precise event boundary. Use ordinary contribution codecs and bounded incremental capture; private surviving-owner memory can supply main-server-crash continuity without per-byte disk durability.
  3. Retain the ordered producer-event tail after that boundary, including output and interpretation-relevant resize/configuration/lifecycle events. Acknowledging server receipt alone cannot discard the only recoverable copy. Trim covered events only after a newer recoverable checkpoint is validated and published; interrupted checkpoint replacement retains the prior checkpoint and complete required tail.
  4. Restore compatible essential resource/content/parser state and consume each retained event from its recorded sequence. Rebuild derived presentation lazily. Reconstruction must derive stable effect identities from the resource/event sequence and compatible parser state, reconcile 09.29's receipts to skip completed writes or resume accepted partial writes, and admit a required protocol reply not previously accepted exactly once. Preserve reply order and receipt evidence until the checkpoint/tail no longer needs it. Do not replay unrelated historical launch requests or unresolved external actions; preserve source identities without duplicating history. Unsupported native application heaps use their explicit checkpoint/contribution recovery policy.
  5. Bound retained events, checkpoints, capture work and recovery buffers together. When capacity cannot preserve the recovery boundary, pause affected PTY reads and expose pressure; applications may block on output during a prolonged outage. No unbounded spool, silent output gap or claim of unlimited uninterrupted application progress is allowed. Reuse durable storage when configured while keeping disk loss windows distinct from surviving-owner guarantees.
  6. **Done when:** focused cases recover a partial terminal escape sequence, output already delivered to the old server, an interpretation-relevant resize and an interrupted checkpoint publication from the prior valid checkpoint/tail, without repeated terminal effects. Include a newly launched resource before its first periodic checkpoint and a retained terminal query interrupted before reply acceptance; recovery supplies its missing first reply without duplicating an accepted one. Depends on 09.29's ownership/event protocol, 05.12/05.14's canonical terminal state and 09.02/09.03's usable contribution/capture interfaces. G09.2/G09.4 exercise the installed crash path; Group 10 remains the owner of real application checkpoint participation.

<a id="todo-09-31"></a>

- [ ] **09.31 — Ship main-server crash recovery and reconnect controls**


<!-- task: {"requires": ["06.49", "09.25", "09.26", "09.27", "09.29", "09.30", "06.07", "06.21", "09.08", "09.23"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Server crash survival](doc/LIVE-SERVER-REPLACEMENT.md#server-crash-survival); [Client protocol](doc/CLIENT-PROTOCOL.md); [Persistence behavior](doc/PERSISTENCE.md); [D-29](doc/DECISIONS.md#d-29); [E-10](doc/EPICS.md#e-10); [E-14](doc/EPICS.md#e-14); [E-19](doc/EPICS.md#e-19).
  2. Deliver ordinary owner/resource inspection, compatible-server restart/reattach, recovery status and explicit shutdown controls. Recover the same external applications after a main-server failure or delayed restart; an absent/unavailable owner or incompatible checkpoint reports actionable recovery strength instead of launching equivalent replacements silently.
  3. Integrate client server-loss detection, visible recovery progress, logical-client/view rebind and coherent resubscription. Dispose of old physical frame baselines and transient interactions; gate input until its target/authority is valid. Reconcile accepted request identities without blind replay; unknown external operation outcomes remain explicit. Compatible reconnect restores recoverable preferences while other views retain their own state.
  4. Reuse 09.25–09.27's planned replacement codecs, ownership transfer and operator controls, while preserving their preflight and bounded-pause guarantees. Unplanned recovery cannot rely on a final callback, cleanup handler or fresh checkpoint from the dying server. Ordinary errors retain their current handling under D-29.
  5. **Done when:** installed terminal and semantic clients observe a killed main server, reconnect to a compatible later instance and continue using the same real processes with coherent terminal state and reported partial/uncertain outcomes. Depends on 09.29/09.30, usable 06.07/06.18/06.21 and 09.08/09.23 recovery interfaces. Test delayed restart, pressure, competing attachment and an incompatible destination narrowly; G09.2/G09.4 share combined installed evidence and G12.5 verifies the final supported distribution.

<a id="todo-09-32"></a>

- [ ] **09.32 — Capture complete persistence state through bounded coherent segments**


<!-- task: {"requires": ["05.12", "05.14", "05.15", "06.49"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Capture-foundation finding](doc/RESOURCE-LIMITS.md#persistence); [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Capture inputs](crates/plymux-native/PERSISTENCE-INPUTS.md); [E-14](doc/EPICS.md#e-14); [E-15](doc/EPICS.md#e-15). Repair the delivered 05.12 capture foundation; this audit did not reproduce a shipped disk-save failure.
  2. Reconcile whole-model 4,096-record/depth 128 guards, complete ancestor/profile/reference closure and native terminal capture using fixed aggregate defaults without continuation. The total selected state, history and metadata that can be captured must not equal one resident segment's capacity. Splitting top-level selections cannot omit or evade their dependency closure.
  3. Expose coherent retained roots/chunks and resumable native capture over the existing model/provider schemas and immutable sources. Capture one identified committed cut with complete cross-piece identities/dependencies; bound per-step work and active retention, apply explicit resource policy and release/cancel safely outside live mutation borrows. A collection of unrelated current cuts is not one coherent snapshot.
  4. Let existing writer, journal/checkpoint and restore owners consume every piece and verify final completeness before publication. Preserve previous-valid generations and dirty original data on admission/capture/write failure. Actual memory/disk/platform constraints and configured retention remain meaningful; do not omit descendants/history or raise a constant and call the save complete.
  5. **Done when:** focused native and ordinary capture cases cover more than 4,096 aggregate records, a deep finite closure and terminal/history state spanning multiple small capture segments, with stable cross-piece revisions and exact reconstructed content. Concurrent mutation, cancellation, resource pressure and release preserve the earlier valid generation. 09.03/09.17/09.18/09.19 and Group 10 own actual durable write/restore integration and reuse these results; this foundation needs no full disk writer or broad crash campaign to close.

### G09 — Crash-boundary, hidden-output, and persistence-plugin gate

<a id="todo-g09-1"></a>

- [ ] **G09.1 — Recover the declared durable state**


<!-- task: {"requires": ["G07", "06.07", "06.09", "06.10", "06.11", "06.22", "06.33", "06.34", "06.35", "06.36", "06.37", "06.38", "06.39", "06.40", "06.41", "06.42", "06.43", "06.44", "06.45", "06.46", "06.49", "06.52", "06.56", "06.57", "06.58", "06.60", "06.61", "06.62", "06.63"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Run S-08/S-09/S-16 persistence portions with multiple profiles referencing one resource, all clients disconnected, hidden multi-screen output, structural edits, accepted command metadata, and durable annotations.
  3. Terminate before/after each declared durability boundary and compare recovered canonical state/IDs to the expected cut.
  4. Verify one shared resource and distinct view preferences.
  5. Serialize and deserialize a branching structural undo history through the persistence plugin, including current branch/position, pruned records and active/expired orphan grace. Compare coherent identities and deadlines, and verify unavailable/dead processes remain explicit instead of silently launching replacements.
  6. Reuse 09.32's segmented capture foundation with the actual durable writer: state beyond old aggregate record/depth/history capture limits produces one complete coherent generation, and an interrupted/failing segment preserves the previous valid generation and exact dirty data. Do not create a new save-size maximum from the segment budget or repeat unaffected crash cases.


<a id="todo-g09-2"></a>

- [ ] **G09.2 — Exercise failure and backlog pressure**


<!-- task: {"requires": ["G07", "06.07", "06.09", "06.10", "06.11", "06.22", "06.33", "06.34", "06.35", "06.36", "06.37", "06.38", "06.39", "06.40", "06.41", "06.42", "06.43", "06.44", "06.45", "06.46", "06.49", "06.52", "06.56", "06.57", "06.58", "06.60", "06.61", "06.62", "06.63"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Run deterministic interruption/corruption/disk-full/slow-writer cases plus a short, reproducible sustained-output crash/restart case.
  3. Check visible error status, actual loss windows, bounded queues/RSS/pins, retention/compaction correctness, and no silently dropped authoritative history.
  4. Save every fault seed and recovery manifest.

  5. Run bounded 09.26 preflight/handoff/candidate-startup failure cases on identified old/new builds with continuous child output, a child exit and pending native work. Verify descriptor/endpoint/reaping ownership, source continuity, no duplicated input/effects, accurate rollback limits and preserved undo branches/orphan deadlines through the persistence-plugin contribution format. Live replacement evidence remains distinct from crash reconstruction.

  6. Run a bounded 09.29–09.31 installed case that kills only the main server without a cleanup handler and starts a compatible server later. Verify unchanged supervised child identity, exclusive controller/reaping authority, checkpoint plus ordered output/resize tail, a partial escape sequence, interrupted checkpoint replacement, partial/acknowledged input and child exit. Include crash after spawn before the first periodic checkpoint and a retained query before reply acceptance, checking initial resource binding and exactly one required protocol reply. Fill the declared spool allowance to verify backpressure without silent loss; reject a stale/second controller and incompatible recovery state. Report owner/OS failure as a separate recovery strength, and never claim exactly-once arbitrary external actions.


<a id="todo-g09-3"></a>

- [ ] **G09.3 — Prove native parity and entry correctness**


<!-- task: {"requires": ["G07", "06.07", "06.09", "06.10", "06.11", "06.22", "06.33", "06.34", "06.35", "06.36", "06.37", "06.38", "06.39", "06.40", "06.41", "06.42", "06.43", "06.44", "06.45", "06.46", "06.49", "06.52", "06.56", "06.57", "06.58", "06.60", "06.61", "06.62", "06.63"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-14](doc/EPICS.md#e-14).
  2. Build/load an external serializer contributor and process retained snapshots after engine borrows end.
  3. Re-enter restored named targets during graph/application readiness transitions and assert no name retargeting, command replay, or template invocation.
  4. Confirm G07 lifecycle/theme/profile policies are integrated before closing G09.
     - **Exit:** continuous first-party persistence through public facilities; subtree import and cooperative application restoration follow in 10.

<a id="todo-g09-4"></a>

- [ ] **G09.4 — Verify shipped shell integration and operator recovery paths**


<!-- task: {"requires": ["G07", "06.07", "06.09", "06.10", "06.11", "06.22", "06.33", "06.34", "06.35", "06.36", "06.37", "06.38", "06.39", "06.40", "06.41", "06.42", "06.43", "06.44", "06.45", "06.46", "06.49", "06.52", "06.56", "06.57", "06.58", "06.60", "06.61", "06.62", "06.63"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Local persistence source](doc/SOURCES.md#l-03); [S-09](doc/SCENARIOS.md#s-09); [E-14](doc/EPICS.md#e-14).
  2. Use packaged shell adapters and installed terminal/non-TUI commands to produce accepted shell and multiplexer history, save/inspect named generations, change destination associations, disconnect every view, continue output, and restart/recover.
  3. Exercise each accepted shell's repeated/multiline commands, history admission, cwd changes, nested epochs, exit flush, missing integration, and supported history restore with original user hooks/history preserved.
  4. Fail each graph/history/asset/participant publication stage and startup recovery boundary; assert last-valid-generation access, precise skipped/partial/error status, bounded queues/pins, and no fabricated empty snapshot or historical effect replay. Exercise generic contributed payloads here; real cooperative participant collection and its failures remain required in Group 10.
  5. Apply chosen missing/empty buffer/register and retention policies with real stored artifacts; archive source-derived versus native differences and reproducible operator commands.
  6. **Done when:** G09 proves usable continuous and explicit persistence, actual supported shell integration, and user-accessible recovery, not only serializer/observer tests.

  7. Preflight and replace the installed server executable while a real shell job and external Neovim keep their process identities and an ordinary native application follows its admitted transfer policy. Observe the server-switching indicator and bounded client pause/reconnect, recover logical targets, and reject an incompatible candidate/plugin without disrupting the current server; reuse the bounded G09.2 failure evidence.

  8. Use the same main-server-crash run from G09.2 to verify ordinary owner/resource inspection, delayed compatible restart, client recovery status, logical rebind and coherent fresh frames. Continue using the same real applications without launch replay; distinguish pending, ready, pressure, incompatible, owner-unavailable and uncertain-effect outcomes through installed controls. Planned replacement and unplanned recovery share codecs and services but retain separate success evidence.


<a id="todo-g09-5"></a>

- [ ] **G09.5 — Verify recovered client preferences, transient UI exclusion, and private buffer owners**


<!-- task: {"requires": ["G07", "06.07", "06.09", "06.10", "06.11", "06.22", "06.33", "06.34", "06.35", "06.36", "06.37", "06.38", "06.39", "06.40", "06.41", "06.42", "06.43", "06.44", "06.45", "06.46", "06.49", "06.52", "06.56", "06.57", "06.58", "06.60", "06.61", "06.62", "06.63"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Client surfaces](doc/CLIENT-SURFACES.md); [S-28](doc/SCENARIOS.md#s-28); [S-29](doc/SCENARIOS.md#s-29); [S-30](doc/SCENARIOS.md#s-30); [E-14](doc/EPICS.md#e-14); [Accepted defaults](doc/DECISIONS.md#d-18).
  2. After Group 09 implementation finishes, save/crash/recover while clients have different selected windows/layouts/zooms, multiple session subscriptions, active pickers, and common plus private buffers.
  3. Assert durable view/preference and buffer scope/owner records against the chosen policy, but no replayed surface/input/temporary preview or restored wire-connection identity. Exercise missing owner, fresh independent attach versus explicit logical-client resume, and interrupted single-buffer publication.
  4. Confirm source/history remain free of picker text and unrelated clients cannot read private data after recovery, including private payloads or metadata captured in command-history arguments/results. Keep package-specific export/import/clone assertions assigned to Group 10 and the final installed run to G12.
  5. **Exit:** actual recovery preserves the declared data and private/common boundaries without reviving transient UI or silently publishing private buffers. Share valid crash-run evidence with the other G09 items.

  6. Round-trip two 06.52 floating view profiles over shared real content, preserving positions, dimensions and stacking preferences independently. Restore no active drag, old frame/input lease or live subscription. Reuse applicable source/profile evidence and require 06.52's working contribution before closing this gate.
  7. Round-trip 06.57 visit trees, cursors and bookmarks from independent logical navigation contexts, reconciling renamed/moved/deleted targets and partial restore with the same contraction/order rules. Restore no active picker, navigation command or historical producer; require its usable persistence contribution and reuse live G06 task evidence without waiting for the G06 gate.
  8. Round-trip supported 06.56 draft data through its usable 09.23 contribution, including disconnected/orphaned originating views and an unavailable or replaced shell. Preserve recoverable text and independent owners, invalidate old readiness/claims and restore no pending handoff or execution. Use bounded save/recover cases, not a rerun of the full shell-routing integration.
  9. Recover 06.63 manual collection ranks, exact buffer bytes/names/default metadata and dirty edit drafts across the declared save/restart path. Preserve common/private ownership and unresolved/deleted-target conflicts while excluding picker tags, pending commit/paste/delete and file-write actions. Share the existing buffer/privacy recovery case rather than start a separate campaign.


<a id="todo-g09-6"></a>

- [ ] **G09.6 — Delivery completion: durable continuity and usable recovery controls**


<!-- task: {"requires": ["G07", "06.07", "06.09", "06.10", "06.11", "06.22", "06.33", "06.34", "06.35", "06.36", "06.37", "06.38", "06.39", "06.40", "06.41", "06.42", "06.43", "06.44", "06.45", "06.46", "06.49", "06.52", "06.56", "06.57", "06.58", "06.60", "06.61", "06.62", "06.63"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Client surfaces](doc/CLIENT-SURFACES.md); [E-14](doc/EPICS.md#e-14).
  2. **Delivered result:** the installed multiplexer continuously preserves its declared state without attached clients, acknowledges explicit saves only after durable publication, and exposes generation inspection/selection and restart recovery with measured bounded autosave loss and visible failures.
  3. Save real content, structure, profiles, supported shell/command histories, annotations, and common/private buffer state; disconnect every client, continue output, interrupt publication, then recover the last valid generation through ordinary controls. Explicit logical-client resume restores only the declared retained preferences and authorized private data.
  4. Public contributors, retention/spill/compaction, startup recovery, and shutdown draining operate in the production store. Corruption, full/slow storage, missing owners, and interrupted individual buffer publication retain actionable outcomes and never replay pending UI/input or silently publish private data.
  5. **Close when:** all Group 09 implementation items and G09.1–G09.5 evidence this continuity path against Group 07's final live contracts. Subtree import/clone and real cooperative application checkpoints remain Group 10; recovery reports its actual strength and launches only recipes covered by explicit resume policy.

  6. The completed Group 09 also delivers planned executable replacement through 09.25–09.27 with preserved external children, admitted ordinary plugin state and visible switching/reconnect controls. Preserve structural undo history through 09.28's persistence-plugin serialization and record unchanged active grace deadlines plus precise post-handoff failure guarantees; reuse G09.2/G09.4 evidence without treating cold restore as live preservation.
  7. Require 06.49, G07's final live contracts and the implemented Group 06 interfaces persisted/transferred: 06.07/06.09–06.11 view/profile/entry, 06.22 buffers/source, 06.33–06.44 interaction/surfaces/subscriptions/privacy/application/status/tree, 06.45 structural history, 06.46 compiled configuration and 06.52's floating profile contribution. Ordinary runtime/control portions come from 06.49 and feature owners, not every command in an aggregate parent. G06/06.48 are not prerequisites; completion makes 06.48 eligible under the explicit schedule.

  8. The delivered continuity path also includes 09.29–09.31: same-boot survival and reattachment of supervised external applications after an unexpected main-server crash while the separate process owner survives. Checkpoint/event-tail recovery, accepted-write reconciliation, bounded backlog and visible client/operator outcomes have real G09.2/G09.4 evidence. This neither extends native heap survival nor claims reboot/power-loss process continuity; ordinary durable recovery retains its declared loss boundary.
  9. Require 06.56's usable draft-data and 06.57's per-context visit-history contributions and their G09.5 round trips alongside 06.52's floating-profile contribution. This named interface dependency does not require full G06 and does not move 06.48 ahead of the durability gate.

## 10 — Subtree packages, cooperative checkpoints, and dirty editor restoration

**Scope:** E-15, E-16, E-17. Complete Q-04/Q-08 export decisions and Q-09 participant boundaries. Subtree packaging and coordinator work can proceed together after G09; Neovim restore integrates both. G10 completion also needs G08's live interaction interfaces for real fuzzback/easy-motion transient-state exclusion and retained-selection tests; those interfaces may be developed in parallel.

<a id="todo-10-01"></a>

- [ ] **10.01 — Specify subtree package manifests and reference closure**


<!-- task: {"requires": ["G09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-15](doc/EPICS.md#e-15).
  2. Define workspace/session/window/pane roots, owned descendants, selected profiles, deduplicated resources, plugin contributions, application payloads, generated assets, versions, and external dependencies.
  3. Decide include/rebind/unresolved reference modes and collision behavior.
  4. Traverse actual ownership rather than visible occurrences; an explicit reference never acquires ownership of its target during export.
  5. Classify 06.58 metadata and 06.60/06.61 theme-policy contributions in the package closure: owned durable values and supported scoped preferences follow included stable entities/profiles; server-global and external targets require explicit include/rebind/omit policy. Transient daemon status/leases, connection/watch IDs and pending effects do not revive through export, clone or restore.


<a id="todo-10-02"></a>

- [ ] **10.02 — Implement coherent export and staged restore**


<!-- task: {"requires": ["G09", "10.14", "10.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-15](doc/EPICS.md#e-15).
  2. Capture an owned subtree plus declared reference closure while retaining needed revisions/assets.
  3. Parse/migrate/validate imports into a staged graph, resolve or report dependencies/identity collisions, and publish coherent structural state before application restoration.
  4. Rebuild selector indexes from that graph.
  5. Failed import must preserve recoverable data and must not expose a half-linked hierarchy as successful restoration.

<a id="todo-10-03"></a>

- [ ] **10.03 — Implement clone identity remapping and deduplication**


<!-- task: {"requires": ["G09", "10.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-15](doc/EPICS.md#e-15).
  2. Allocate new included identities and remap homes, internal references, resources, profiles, annotation targets/anchors, application models/views, and plugin-declared references together.
  3. Preserve intended sharing within the clone and report name/profile collisions.
  4. A clone of launch metadata is not a clone of a running process; use an explicit launch policy and prevent retry from double-starting resources.

<a id="todo-10-04"></a>

- [ ] **10.04 — Preserve unresolved data and support retry/rebinding**


<!-- task: {"requires": ["G09", "10.14", "10.15", "10.17"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-15](doc/EPICS.md#e-15).
  2. Retain versioned opaque contributions where feasible when plugins/adapters are missing, with visible unavailable state and dependency information.
  3. Handle conflicting destinations, unsupported versions, failed launches, external references, and explicit later rebinding.
  4. Keep successful restored resources while retrying failed stages according to policy; no silent payload discard or duplicate process is acceptable.

<a id="todo-10-05"></a>

- [ ] **10.05 — Implement supported schema and canonical-storage migrations**


<!-- task: {"requires": ["G09", "10.14", "10.15", "G08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-15](doc/EPICS.md#e-15).
  2. Maintain saved fixtures for supported content/history, producer-state, assets, profiles, annotations, and selection schemas.
  3. Preserve retained identities and rebuild projections at new widths.
  4. Remove/disable migrated history readers and sidecars in the target production configuration, then restore fixtures without replaying historical terminal effects.
  5. Record supported migrations and deliberate unsupported-version errors; live backend hot swapping is not required.

<a id="todo-10-06"></a>

- [ ] **10.06 — Define versioned trusted application participant registration**


<!-- task: {"requires": ["G09", "07.01", "07.09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-16](doc/EPICS.md#e-16).
  2. Register actual application/model identity, resource/view bindings, checkpoint/restore capabilities, payload schemas, and supported state via the selected authenticated/local trusted mechanism.
  3. Discover participants over owned closure including hidden applications.
  4. Printed terminal output or escape sequences cannot authorize executable restore participation.
  5. Distinguish a participant capability declaration from proven restoration of each state category.

<a id="todo-10-07"></a>

- [ ] **10.07 — Implement checkpoint generation and participant state machines**


<!-- task: {"requires": ["G09", "10.06"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-16](doc/EPICS.md#e-16).
  2. Define prepare/capture/finalize/abort stages with idempotent generation IDs, participant results/manifests, durable publication, and temporary payload release.
  3. Handle timeouts, cancellation, disconnection, duplicate/late replies, partial success, and retries.
  4. Preserve payloads until their durable outcome is known.
  5. Publish per-participant success/unsupported/failure state rather than calling a partial collection a complete application snapshot.

<a id="todo-10-08"></a>

- [ ] **10.08 — Coordinate declared consistency boundaries without blocking mutation**


<!-- task: {"requires": ["G09", "10.07", "09.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-16](doc/EPICS.md#e-16).
  2. Capture structural and provider/output boundaries where available, release engine borrows before waiting, and reacquire to publish against recorded generations.
  3. Deduplicate shared application models across many views; capture supported view state separately.
  4. State whether the result is a collection of participant-consistent cuts or a stronger barrier, and test the actual contract.
  5. A global simultaneous freeze must not be implied without implementation.

<a id="todo-10-09"></a>

- [ ] **10.09 — Manage payload ownership, cleanup, and restoration phases**


<!-- task: {"requires": ["G09", "10.07", "10.08", "10.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-16](doc/EPICS.md#e-16).
  2. Assign owners for temporary files/blobs, pinned source/assets, pending generations, and participant callbacks.
  3. Bound failed/aborted cleanup and retain referenced successful payloads.
  4. Separate graph publication, process initialization, application restore, and readiness.
  5. Existing applications may continue after their capture; no borrowed context or missing module code may outlive its scope during asynchronous coordination.

<a id="todo-10-10"></a>

- [ ] **10.10 — Declare the pinned Neovim checkpoint support matrix**


<!-- task: {"requires": ["G09", "07.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-17](doc/EPICS.md#e-17).
  2. Record the tested build/configuration and support for named/unnamed buffers, paths, encoding/file-format options, modified state, shared buffers, windows/tabs/cursors, undo/folds, terminal buffers, plugin state, and extmarks.
  3. Mark unsupported categories in manifests and user-visible results.
  4. This task does not infer checkpoint support from E-09's view integration or from native Plymux annotation support.

<a id="todo-10-11"></a>

- [ ] **10.11 — Capture dirty Neovim state without ordinary file saves**


<!-- task: {"requires": ["G09", "10.19"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-17](doc/EPICS.md#e-17).
  2. Implement the participant using temporary checkpoint payloads for buffer text, identities, path associations, modified flags, supported options, and view state at the declared application generation.
  3. Store a buffer once even when several windows show it.
  4. Capture dirty unnamed buffers as first-class data.
  5. Record original-file comparison metadata without writing originals or replacing dirty status with a save operation.

<a id="todo-10-12"></a>

- [ ] **10.12 — Restore editor sharing and dirty status with conflict preservation**


<!-- task: {"requires": ["G09", "10.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [E-17](doc/EPICS.md#e-17).
  2. Initialize the application normally, recreate captured named/unnamed buffers and supported views, restore shared-buffer relationships and modified flags, and retain correct path associations.
  3. Detect external file changes and preserve both captured content and current on-disk data with a visible conflict.
  4. A saved path does not authorize overwrite; unsupported editor/plugin state stays explicit.

<a id="todo-10-13"></a>

- [ ] **10.13 — Integrate annotations, selections, profiles, and restored entry**


<!-- task: {"requires": ["G09", "G08", "10.14", "10.15", "10.21"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Fuzzback](doc/FUZZBACK.md); [Easy-motion](doc/EASY-MOTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-15](doc/EPICS.md#e-15); [E-23](doc/EPICS.md#e-23); [E-24](doc/EPICS.md#e-24); [E-25](doc/EPICS.md#e-25); [E-26](doc/EPICS.md#e-26); [E-27](doc/EPICS.md#e-27).
  2. Round-trip durable annotations separately from source, expire transient contributions, remap clone anchors/profile targets, and reflow at different widths.
  3. Rerun `gv`, source/decorated export, and missing-plugin cases from S-18/S-21.
  4. Enter named restored/cloned targets while graph/apps recover, preserving ID binding and readiness.
  5. Entry must not rerun templates or launch saved commands beyond the restore policy.
  6. Restore meaningful Prefix preferences with remapped targets while discarding pending key sequences; exclude active fuzzback finder UI, easy-motion labels, interaction locks, and typeahead from durable user state.
  7. Include [06.57 navigation history](doc/NAVIGATION-HISTORY.md#persistence) in the declared view/profile package contribution: visit-tree order, cursor, bookmarks and retention preferences use durable target identities, with explicit omitted/external/deleted-target handling. Keep it separate from ownership and structural undo; prune/contract invalid references without losing unrelated chronological descendants or making the package retain live resources.
  8. Carry supported 06.56 pending drafts as explicit editable data with owner and destination provenance under 09.23's contribution policy. Package scope determines included/external shell targets; an unavailable destination leaves a recoverable draft, never a queued action.
  9. Include supported 08.41 interaction-profile/configuration and engine identifiers in view/package contributions, preserving owner scope, inherited default versus explicit kind/instance overrides, shared per-engine mapping definitions and their resolution provenance across restored contexts. Remap stable context identities; transient picker/prompt instance overrides are not fabricated as durable contexts. Actual review/draft/document data is separate and remains recoverable when an engine is unavailable; declare compatible profile migration or an explicit operator choice without replaying input or importing executable authority.

<a id="todo-10-14"></a>

- [ ] **10.14 — Implement the package codec, dependency resolver, and asset reader**


<!-- task: {"requires": ["G09", "G08", "10.01", "09.14", "09.19"], "after": [], "priority": 100, "unit": "review-package-closure"} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-15](doc/EPICS.md#e-15).
  2. Implement the selected manifest and payload/chunk codec for every supported subtree root, including version negotiation, required/optional records, resource references, plugin contributions, view profiles, and generated/application assets.
  3. Compute export closure over ownership and the chosen external-reference mode, materialize each shared resource once, and retain required pins until package publication completes.
  4. Read and validate package structure and assets before graph publication. Imported filenames, schema metadata, and opaque plugin payloads are data and cannot execute restore code or write arbitrary final paths implicitly.
  5. Implement supported migration chains and dependency resolution, including absent/empty fields, missing assets/plugins, source-specific payloads, and an explicit unsupported-version result. Preserve feasible unresolved data for later recovery.
  6. **Done when:** actual files/packages export and import sessions/windows/panes/workspaces with shared identities and assets intact; neither a manifest-only round trip nor a synthetic graph copy closes this task.
  7. Include 10.21's dirty review-document delta/undo payloads and all required immutable source revisions in package closure, with explicit shared-document references, ownership/privacy and raw/effective preferences. Missing an old base cannot produce an apparently complete edited document or silently substitute current producer text.
  8. Round-trip supported 06.62 style/color and producer cursor contributions without reducing them to the exporting client’s capabilities. Validate schemas, defaults and supported migrations before publication; re-resolve new client presentation and current cursor ownership rather than importing physical output caches, pending sequences or a historical focused editor.
  9. Include 06.63’s declared buffer order/default metadata and recoverable edit-draft contributions in package closure and versioned decoding. Keep exact payload bytes independent of preview encoding and selected editor capability; scope-aware export/clone remaps identities and order references or preserves explicit unresolved targets without exposing private drafts.


<a id="todo-10-15"></a>

- [ ] **10.15 — Implement restore plans, collision resolutions, and clone publication**


<!-- task: {"requires": ["G09", "G08", "10.01", "09.14", "09.19"], "after": [], "priority": 100, "unit": "review-package-closure"} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [E-15](doc/EPICS.md#e-15).
  2. Produce an immutable inspectable restore/clone plan bound to package generation, destination identity/revision, root kind, profile selection, and all unresolved external references.
  3. Implement the selected resolution actions for ownership/name/resource/profile/asset conflicts. Validate user choices against the actual destination and reject or replan stale decisions before publication.
  4. Allocate and apply complete clone remapping, including plugin-declared references, application model/view identities, annotations, profiles, template instance keys, and assets; preserve intended sharing and explicitly report opaque references that cannot safely remap.
  5. Publish the structural result coherently, rebuild indexes, and persist the restore operation/results needed for retry. Keep application launches in the separate tracked executor and expose not-ready/partial states through ordinary entry services.
  6. **Done when:** collision, rebind, restore, and clone cases operate through shipped preview/execute controls with correct identities after restart and no accidental cross-package sharing or duplicate live process.
  7. Remap edit-document identity, inserted/source-backed anchors, base/delta/undo references, annotations and explicitly shared views through 10.21. Preserve independent edit documents on clone unless included sharing declares otherwise; conflict handling keeps dirty text inspectable and never edits original files or replays application commands.
  8. Restore/clone 06.57 visit-history contributions through the same target-ID remapping and per-context ownership rules. Contract excluded/deleted targets with deterministic cursor fallback, preserve supported forward branches/bookmarks, and keep cloned history independent. Restoring a visit cursor does not navigate automatically, reopen tree UI, revive subscriptions or create a historical producer.
  9. Restore supported 06.56 draft data into the correct independent logical context, remapping declared targets and marking mismatches/unavailable shells visibly. Neither import nor clone revives editor claims, handoff requests or execution authority; a later user handoff requires fresh shell/editor validation.
  10. Restore/clone the supported 08.37/08.41 interaction profile coherently with remapped owner/context identities and included engine/build capabilities. Recreate editing contexts from real data/undo, concrete document/view capabilities and available context actions; restore/remap supported explicit overrides and resolve instance over kind over default before the effective engine/configuration initializes its own state without replaying saved pending mode commands/macros/IME. Handle unavailable engines or fixed build-policy conflicts explicitly while preserving the old valid selection or recoverable artifacts; do not silently choose another engine per prompt or alter another client's profile. Preserve default/kind/instance precedence and remapped durable overrides, with shared per-engine mapping definitions. Applying a restored profile to live editors obeys 08.40's affected-context transaction and build flag; restoring configuration at startup is distinct from a runtime switch.
  11. Restore/clone 06.63 buffer collections and draft contributions with coherent identity/name/order remapping and current scope checks. A draft whose original target is missing or changed remains recoverable; neither import nor retry commits it, pastes content, deletes a tagged buffer or replays an old file-write request. Default-selection references follow their declared fallback when omitted, never an accidental new row number.


<a id="todo-10-16"></a>

- [ ] **10.16 — Ship the application participant transport and adapter SDK**


<!-- task: {"requires": ["G09", "10.06", "10.07"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-16](doc/EPICS.md#e-16); [E-19](doc/EPICS.md#e-19).
  2. Implement the selected authenticated local registration/communication mechanism, actual endpoint/bootstrap discovery, protocol/schema negotiation, and binding to declared application/content/view identities.
  3. Provide real participant request/reply codecs and adapter entrypoints for capture, capability inspection, restore, finalize, abort, status, and explicit unsupported results. Do not leave the coordinator behind an in-memory mock callback.
  4. Implement disconnect, malformed/unsupported message, duplicate/late generation, and application restart handling with bounded queues and correct invocation ownership; terminal-printed data cannot acquire executable participant authority.
  5. Package a separately built sample participant and native contribution example with setup instructions, retaining no borrowed engine context across application or client waits.
  6. **Done when:** a separately running real application participant connects, contributes an owned checkpoint payload, disconnects/reconnects, and restores it through the same published contract used by Neovim.

<a id="todo-10-17"></a>

- [ ] **10.17 — Implement durable checkpoint coordination and restart cleanup**


<!-- task: {"requires": ["G09", "10.07", "10.08", "10.09", "10.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-16](doc/EPICS.md#e-16).
  2. Implement coordinator state transitions over real participants discovered from owned closure, including hidden tools and shared models with separate supported view contributions.
  3. Capture and persist each structural/output boundary and participant generation/result; complete required payload storage before durable publication and issue idempotent finalize/abort outcomes afterward.
  4. Persist enough operation metadata to reconcile a coordinator/server restart, late application replies, and a process exit between capture and finalize. Recover or release temporary payloads according to their actual durable ownership rather than age alone.
  5. Implement user-visible partial-success, timeout, retry, cancellation, and cleanup status, with no mutation lock held during application work and no duplicate model capture/restore on retry.
  6. **Done when:** real participant failure/restart traces leave every payload either committed and referenced, explicitly retained for recovery, or cleaned up; no generation silently disappears or launches twice.

<a id="todo-10-18"></a>

- [ ] **10.18 — Package the real Neovim checkpoint integration and view bindings**


<!-- task: {"requires": ["G09", "07.03", "07.09", "07.10", "10.10", "10.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Terminal and reflow](doc/TERMINAL-AND-REFLOW.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-09](doc/EPICS.md#e-09); [E-17](doc/EPICS.md#e-17). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Ship the mandatory Neovim checkpoint adapter/configuration with pinned compatibility, actual connection/bootstrap, participant registration, and observable readiness/capabilities. Extend and share the required external-Neovim application-view adapter from 07.03/07.09/07.10; its viewing and checkpoint capabilities remain separate deliverables with one coherent model/view identity registry.
  3. Implement the model/buffer and application-window/view identity registry used jointly by viewing and checkpoints. Multiple view occurrences must resolve the same buffer/model while retaining supported independent geometry, input, cursor, and scroll context.
  4. Handle editor exit/restart, dropped transport, view creation/closure, hidden buffers, stale application handles, and restored application identities. Distinguish an unavailable adapter from a working fixed-grid compatibility path.
  5. Supply usable installation, enable/disable, launch, and diagnostic commands plus a realistic tested configuration; editor session files alone are not the participant implementation.
  6. **Done when:** a clean supported Plymux installation starts real Neovim and discovers its checkpoint capabilities without private setup or test-only registration. Checkpoint records preserve shared buffers and supported view bindings; independent application-view acceptance remains with the required external-Neovim client integration in 07.09/07.10.
  7. Register and inspect checkpoint participants for multiple concurrently connected Neovim processes using the same per-instance registry as viewing. Qualify buffer/window handles and readiness/capabilities by application identity and validated process/connection generation; same filenames or local IDs across processes cannot alias. One unavailable instance must not detach the others.


<a id="todo-10-19"></a>

- [ ] **10.19 — Implement Neovim generation capture and temporary buffer payloads**


<!-- task: {"requires": ["G09", "10.18", "10.17"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-16](doc/EPICS.md#e-16); [E-17](doc/EPICS.md#e-17); [R-18](doc/REQUIREMENTS.md#r-18). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Enumerate the real supported buffers/windows/tabs and capture text, buffer identity, named/unnamed association, modified state, encoding/file-format options, and supported view state through the pinned adapter.
  3. Implement the selected consistent-generation mechanism while edits continue, using explicit application revision/barrier validation rather than mixing text from several moments. Store each shared buffer once and reference it from window records.
  4. Write checkpoint-owned temporary payloads and original-file comparison metadata without invoking ordinary file saves, changing dirty status, or overwriting user files. Include empty, unnamed, hidden, large, and non-default-format buffers.
  5. Return a versioned support/failure manifest for undo, folds, editor terminal buffers, extmarks, plugin-local state, and other optional resources; required dirty named/unnamed text and sharing cannot be downgraded to unsupported.
  6. **Done when:** captured generations preserve exact text and relationships under concurrent edits, leave originals and modified flags untouched, and remain usable after the editor exits before durable finalize.
  7. Capture distinct instance-qualified participants and generations in a shared checkpoint/package. Deduplicate a buffer across views within its instance, retaining separate payload associations for same-path or same-local-ID buffers in different editors. Per-instance failures obey the coordinator publication policy, preserve other retained contributions and leave all original files intact.


<a id="todo-10-20"></a>

- [ ] **10.20 — Implement Neovim restore, conflicts, and usable recovery reporting**


<!-- task: {"requires": ["G09", "10.19", "10.17", "10.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-17](doc/EPICS.md#e-17); [S-10](doc/SCENARIOS.md#s-10). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Initialize the new/cooperatively restored editor through its actual adapter, recreate captured buffers with stable remapped associations, restore text/options/modified state, and recreate supported independent window/tab state over shared buffers.
  3. Detect originals changed, removed, renamed, or unavailable since capture. Preserve both captured and on-disk versions and expose the conflict through ordinary editor/Plymux reporting without silently choosing a destructive resolution.
  4. Implement partial restore and idempotent retry by application/checkpoint identity; do not duplicate buffers/windows, re-import the same text as another document, or overwrite user edits made after restoration began.
  5. Report restored/unsupported/failed categories and provide access to retained captured data when optional editor/plugin state cannot restore. Release temporary payloads only when durable/active owners no longer need them.
  6. **Done when:** a user restores dirty named and unnamed buffers from a real saved generation, still dirty and shared correctly, sees external-file conflicts, and can recover preserved text even when an optional adapter resource fails.
  7. Restore or clone multiple distinct Neovim instances with explicit instance remapping and generation validation, preserving each editor's dirty text and its own shared-view relationships. Retry and partial failure are instance-qualified; reconnecting or recovering one instance cannot bind another process by reused endpoint/handle, mutate its live editor state, or duplicate its launches/buffers.


<a id="todo-10-21"></a>

- [ ] **10.21 — Persist and restore review edit documents and their retained source closure**


<!-- task: {"requires": ["G09", "G08", "10.01", "09.14", "09.19"], "after": [], "priority": 100, "unit": "review-package-closure"} -->
  1. **References:** [Vim interaction](doc/VIM-INTERACTION.md); [Persistence/checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Package closure](#todo-10-14); [D-30](doc/DECISIONS.md#d-30); [E-13](doc/EPICS.md#e-13); [E-14](doc/EPICS.md#e-14); [E-15](doc/EPICS.md#e-15).
  2. Implement 08.36's versioned review-document contribution over 09.14's ordinary persistence facilities: identity/owner scope, original source/epoch/base closure, inserted text and edit revisions, undo/redo/provenance, modified/conflict state and explicit shared bindings. Store shared immutable payloads once and retain their complete closure before acknowledging a durable generation.
  3. Persist meaningful per-view document bindings, raw/effective preference and supported anchors independently from shared document data. Preserve the selected admitted/frozen review basis without converting raw inspection into current live producer content. Restore pending live admission only through an explicit reconciled boundary; do not replay transient modes, operators, mapping waits, typeahead, application input or historical commands.
  4. Restore and clone with validated source/inserted identities and deliberate sharing/remapping. Missing bases, overwritten sources, absent plugins and changed original files produce inspectable partial/conflict states with dirty artifacts intact; never silently replace their basis, clear modified data, write original files or relaunch a producer to simulate recovery.
  5. Integrate closure with 09.19 retention/compaction and 10.14/10.15 package publication. Failed/interrupted checkpoint replacement retains the prior valid generation and complete required source/edit/undo data; pruning cannot delete a basis still needed by a dirty document, saved view or active export. Ordinary explicit save/export reports its actual durability boundary.
  6. Expose inspect/save/restore/retry/clone and conflict results through ordinary installed controls. Recover original raw and effective edited text, undo and independent/shared view relationships at new widths, preserving virtual annotation mapping while excluding ephemeral finder/hint state.
  7. **Done when:** a bounded installed save/restart/restore/clone case preserves dirty review edits and undo with original files intact, both raw/effective presentations usable and no lost base or replayed application effects. Depends on G09's usable durability foundation and G08's 08.33/08.35/08.36 interfaces, completing alongside 10.14/10.15 before G10.1/G10.4/G10.5. This dependency is one-way: G08 live delivery never waits for Group 09 or this durable task. Reuse valid package/failure evidence at G12.
  8. Preserve engine-neutral review edits, raw source closure, undo and meaningful source/selection anchors while restoring supported profile/engine/configuration identities from 08.41. Engine-specific persistent state requires an explicit compatible contribution; pending execution/mode transitions/macros/composition never replay. Recover the same dirty document under each included engine and preserve it if a selected engine is absent; switching or reconciliation cannot rewrite raw data, clear undo or lose the protected source basis. Preserve supported inherited/default and explicit context selection provenance, including remapped durable overrides; changing one context's engine never duplicates its underlying dirty document.

### G10 — Package, checkpoint, and editor recovery gate

<a id="todo-g10-1"></a>

- [ ] **G10.1 — Run the complete subtree matrix**


<!-- task: {"requires": ["G09", "G08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Fuzzback](doc/FUZZBACK.md); [Easy-motion](doc/EASY-MOTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-15](doc/EPICS.md#e-15); [E-16](doc/EPICS.md#e-16); [E-17](doc/EPICS.md#e-17).
  2. Execute S-14 for workspace/session/window/pane exports with repeated views, internal sharing, external references, missing plugins, generated assets, active fuzzback/easy-motion UI, Prefix profile settings, conflicting IDs/names/profiles, clone, unsupported schema, and failed-launch retry.
  3. Repeatedly export/import/clone with deterministic seeds; assert closure, remapping, process counts, retained payloads, and bounded pins.
  4. Include 10.21 review edit documents in subtree/clone closure: shared raw bases, separate and explicitly shared edits, inserted anchors, undo history, dirty state and different raw/effective preferences. Verify one saved base, correct clone remapping and explicit missing-source conflicts; reuse the same package evidence for G10.4/G10.5 where valid.

<a id="todo-g10-2"></a>

- [ ] **G10.2 — Prove dirty buffers stay dirty and originals stay intact**


<!-- task: {"requires": ["G09", "G08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Fuzzback](doc/FUZZBACK.md); [Easy-motion](doc/EASY-MOTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-15](doc/EPICS.md#e-15); [E-16](doc/EPICS.md#e-16); [E-17](doc/EPICS.md#e-17).
  2. Execute S-10 using a dirty named buffer in two windows and a dirty unnamed buffer.
  3. Hash/record original files, checkpoint, independently edit the named file, stop the editor, and restore.
  4. Assert captured text/modified flags/window sharing, no original writes during checkpoint, preserved external changes, and explicit unsupported state.
  5. Repeat under the pinned realistic configuration.
<a id="todo-g10-3"></a>

- [ ] **G10.3 — Stress generation, failure, and cleanup behavior**


<!-- task: {"requires": ["G09", "G08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Fuzzback](doc/FUZZBACK.md); [Easy-motion](doc/EASY-MOTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-15](doc/EPICS.md#e-15); [E-16](doc/EPICS.md#e-16); [E-17](doc/EPICS.md#e-17).
  2. Run a short, reproducible integration workload covering mixed checkpoint/edit/abort/retry with hidden participants, slow or disconnected adapters, late/duplicate replies, partial failures, and termination around durable publication.
  3. Verify the declared consistency boundary, released engine borrows, bounded temporary payloads, and no duplicate model capture or application launches.
<a id="todo-g10-4"></a>

- [ ] **G10.4 — Verify restored source and entry after bridge removal**


<!-- task: {"requires": ["G09", "G08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Containment and views](doc/CONTAINMENT-AND-VIEWS.md); [Fuzzback](doc/FUZZBACK.md); [Easy-motion](doc/EASY-MOTION.md); [Workspace Prefix routing](doc/PREFIX-ROUTING.md); [E-15](doc/EPICS.md#e-15); [E-16](doc/EPICS.md#e-16); [E-17](doc/EPICS.md#e-17).
  2. Build the configuration with migrated readers/sidecars removed and run S-18/S-21/S-23 across supported saved fixtures at new widths.
  3. Check `gv` source identity, one canonical history, durable annotation deduplication, clone/profile remapping, no replayed terminal effects, and honest graph/application readiness.
     - **Exit:** M-4's real hierarchy/history/profile/application-state restoration proof.
  4. Restore dirty review edits and their immutable base through 10.21 after changing or removing the producer. Inspect original raw and effective edited text at different widths, undo and navigate source/inserted anchors, preserving annotation provenance without input replay or fabricated original coordinates.

<a id="todo-g10-5"></a>

- [ ] **G10.5 — Verify installed participants, real editor recovery, and package controls**


<!-- task: {"requires": ["G09", "G08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [S-10](doc/SCENARIOS.md#s-10); [S-14](doc/SCENARIOS.md#s-14). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. Start the packaged Neovim integration and a separately built participant through ordinary setup; checkpoint real dirty named/unnamed/hidden/shared buffers while clients and application edits continue.
  3. Kill/restart the coordinator or participant before/after durable publication, then inspect, restore, retry, and clean up through public controls. Assert generation identity, retained payload ownership, and no duplicate buffers/models or expired callbacks.
  4. Restore into conflicting destinations with changed/missing original files, external references, missing plugins/assets, and selected older supported schemas. Exercise preview decisions and clone remapping with actual package files, not only model fixtures.
  5. Repeat with active fuzzback/easy-motion and Prefix state from G08, proving transient resources absent, saved selections meaningful, and both restored views independently usable.
  6. **Done when:** G10 proves end-user package/checkpoint/editor recovery with actual installed adapters and precise partial-support reporting; required dirty-buffer guarantees remain mandatory.
  7. Run 10.21's installed dirty review-document save/restart/restore/clone case, including a failed publication, missing base conflict, explicit shared and independent documents, preserved raw/effective preferences and unchanged original files. Reuse the bounded package/generation cases; transient modes, mapping waits and application input are never replayed.
  8. Restore and clone a package containing a branched 06.57 visit history, bookmarks and its current cursor; remap included targets, explicitly handle omitted/deleted/external targets, preserve surviving chronological descendants and create independent destination history. No history record restores a live subscription, replays navigation or launches a producer. Reuse valid 09.23/G09.5 history evidence and test only package/remapping intersections.
  9. Round-trip supported editing profiles and dirty review/draft data with each first-party engine and independent owners. Verify missing-engine/compiled-policy outcomes, coherent default/kind/instance resolution with shared per-engine mappings, clone remapping and preserved document/undo/raw source, with no restored macros/IME/accept actions. Reuse G08's live engine/switching checks and existing package/failure evidence; test only the actual durability intersections.
  10. Extend the installed S-10 case to two concurrent Neovim participants with overlapping editor-local IDs and the same filename holding different dirty text, plus shared windows within each. Capture both, recover one while the other continues, then restore both from the package and retry a participant failure. Assert distinct participant/generation/restore identities, preserved per-instance sharing and unchanged originals; reuse existing generation/publication evidence.
  11. Include the S-06 sibling-pane arrangement in one saved Plymux window and verify restored placement, editor-instance bindings and within-instance shared buffers; use the existing S-10 round trip without an additional broad campaign. See [same-window coverage](doc/PLUGIN-APPLICATIONS.md#neovim-panes-in-one-window).


<a id="todo-g10-6"></a>

- [ ] **G10.6 — Delivery completion: portable subtree recovery and recoverable dirty editors**


<!-- task: {"requires": ["G09", "G08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence and checkpoints](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Persistence behavior](doc/PERSISTENCE.md); [Client surfaces](doc/CLIENT-SURFACES.md); [E-15](doc/EPICS.md#e-15); [E-16](doc/EPICS.md#e-16); [E-17](doc/EPICS.md#e-17). [Multiple Neovim instances](doc/PLUGIN-APPLICATIONS.md#multiple-neovim-instances).
  2. **Delivered result:** installed users can export/import, restore, and clone supported workspace/session/window/pane subtrees with identity/reference/profile/asset rules, and checkpoint real cooperative applications. Dirty Neovim text remains recoverable across restart without overwriting original files.
  3. Package a subtree with shared resources and independent views; restore and clone it into supported destinations, then inspect or retry collisions, missing dependencies, and partial participant results through ordinary controls. Preserve private-buffer ownership and the declared mappings for references outside the package.
  4. Recover named, unnamed, and shared dirty editor buffers with their dirty state and supported view relationships; verify changed-on-disk conflicts and unavailable adapters leave recoverable artifacts. Installed participant facilities and versioned packages are usable by Group 11 templates.
  5. **Close when:** all Group 10 implementation items and G10.1–G10.5 evidence the real package/checkpoint/dirty-editor path, including Group 08 interaction intersections. Generated template workflow assets arrive in Group 11; final retirement of remaining migration bridges belongs to Group 12.
  6. Complete 10.21 as part of Group 10 delivery: dirty review documents, their retained source/edit/undo closure and meaningful raw/effective view preferences survive supported durable restore/clone with explicit unresolved states and original files intact. Reuse G10.1/G10.4/G10.5 evidence; no new standalone campaign is implied.
  7. Include multiple simultaneous Neovim instances in the delivered package/checkpoint/restore path. Reuse G10.5 evidence that same-path dirty buffers remain distinct across instances, views remain shared within each instance and recovering one editor does not disrupt another.


## 11 — Workflow templates and complete public SDK dogfooding

**Scope:** E-18, E-19; E-24 workflow integration. Resolve Q-11 and final relevant Q-15 behavior. Use [themes/workflows](doc/THEMES-AND-WORKFLOWS.md) and [native plugins](doc/NATIVE-PLUGINS.md).

<a id="todo-11-01"></a>

- [ ] **11.01 — Define declarative template inputs and reviewable plans**


<!-- task: {"requires": ["G07", "G10", "11.10.1"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18).
  2. Choose syntax and validate project/source/program/arguments/LLDB-script/documentation inputs.
  3. Represent owned structure, explicit reference views, layout defaults, themes, launches, readiness dependencies, generated assets, participant capabilities, and unresolved prerequisites.
  4. Produce a concrete plan before side effects.
  5. Keep argv data separate from explicit shell fragments, and expose meaningful launch/restore choices without coupling templates to private host commands.

<a id="todo-11-02"></a>

- [ ] **11.02 — Implement create versus reconcile identity rules**


<!-- task: {"requires": ["G07", "G10", "11.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18).
  2. New template instances allocate new identities; reconciliation targets existing instances by documented stable rules.
  3. Publish graph changes coherently and track external starts separately from model edits.
  4. Define conflict, partial-success, compensation, and retry behavior.
     - Do not pretend rolling back a structural transaction undoes a process's external side effects or that opening a second view creates another instance.

<a id="todo-11-03"></a>

- [ ] **11.03 — Implement observed readiness and retryable launch steps**


<!-- task: {"requires": ["G07", "G10", "11.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18).
  2. Use application/adapter handshakes, process status, or other explicit readiness evidence rather than blind sleeps and keystroke chains.
  3. Report pending/ready/failed stages and timeouts.
  4. Retry only incomplete work using recorded identities and launch results; a partial plan or reconnect must not duplicate tools.
  5. Keep automatic command resumption governed by the chosen restore policy.

<a id="todo-11-04"></a>

- [ ] **11.04 — Give generated assets durable ownership**


<!-- task: {"requires": ["G07", "G10", "11.13"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18).
  2. Own LLDB setup scripts and related generated files for as long as live/restorable resources need them.
  3. Include assets or explicit dependencies in checkpoints and subtree packages, preserve reference identity, and clean up only after the last relevant owner releases them.
  4. Test template completion, export/import, failed launch, retry, and restore against asset lifetime rather than assuming temporary evaluation files persist.

<a id="todo-11-05"></a>

- [ ] **11.05 — Ship the required named debugging workflow**


<!-- task: {"requires": ["G07", "G10", "11.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18).
  2. Create an actual nested workspace containing an editor with the selected text file, an LLDB script/session for the chosen target, and w3m for the documentation URL.
  3. Return the workspace's name/ID and ordinary entry information.
  4. Use public structural, launch, theme, participant, and annotation facilities.
  5. Exercise the real tools and report missing prerequisites rather than silently substituting mocks in acceptance.

<a id="todo-11-06"></a>

- [ ] **11.06 — Implement supported debugger/browser restoration recipes**


<!-- task: {"requires": ["G07", "G10", "11.14", "11.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18).
  2. Preserve the supported LLDB target/setup/breakpoint/script state and browser URL/navigation or adapter state, with an explicit support matrix.
  3. Distinguish reconnect/reattach from relaunch and any supported cooperative recovery.
  4. Reuse launch/participant primitives while keeping captured-state restore separate from template reconciliation; re-entry or restore must not unconditionally rerun the whole template.

<a id="todo-11-07"></a>

- [ ] **11.07 — Publish reproducible external SDK artifacts and examples**


<!-- task: {"requires": ["G07", "G10", "G06", "11.16", "11.17", "08.37", "08.41", "02.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-19](doc/EPICS.md#e-19).
  2. Provide build-coupled SDK/type artifacts, build metadata, authoring instructions, diagnostics, and complete external examples for direct fields, optional edits, dynamic disjoint/broad contexts, delegation, snapshots, content/view providers, commands, moves, annotations, selectors/entry, and serialization/checkpoint participation. Include supported ordinary static and dynamic plugin authoring/build examples and a static-only plugin build under D-23/04.18, with equivalent public APIs and coherent artifact identities.
  3. Compile/load examples outside the host's own build and document rebuild/lifetime obligations.

  4. Include ordinary native application/model and owned-work completion examples, structured hierarchy status/tree contributions, compiled configuration and reachable static dependencies, and a live-replacement-ready state contributor using the public versioned transfer contract. Keep the external Neovim client and embedded native application examples explicitly distinct.

  5. Package the reusable rendering components and public revisioned data contracts from 06.53 with their ordinary client example. External authors can build the supported local presentation path using installed artifacts; arbitrary server-native plugin execution in clients is not implied.
  6. Package the public 08.37 engine/context and 08.34/08.41 rich binding/profile APIs with ordinary examples using native functions, conditional actions and context capabilities. Include reproducible normal and custom compiled/static build declarations that select engines, config source, live mutators and switching independently, with coherent artifacts and introspection. External authors need no private widget keymap, interpreted editor language, JIT or hot-unload mechanism to use the required facilities. Include an inherited default with explicit context-kind and instance selections, shared per-engine mappings, resolution inspection and affected-context switching through the ordinary APIs.
  7. Package 06.58/06.59’s public metadata/nonvisual-client examples, the three ordinary 06.61 theme-policy configurations and [11.17’s Git-status daemon](#todo-11-17) integration. External processes must use normal server selection, identity/value commands, watches and bounded reconnect; native authors use the existing direct-state/publication facilities rather than a new reflection layer.
  8. Publish 06.62’s shared text-style and cursor descriptors, focused-context ownership and client capability/fallback interfaces with an ordinary external status/annotation or editor example. External authors can express the complete supported attribute/underline/color/cursor vocabulary through actual native state/publication or the public protocol, with no private terminal escape emitter or first-party cursor hook.
  9. Expose 06.63 buffer editor/order/transfer and 06.65–06.71 pipe, job/synchronization, access/activity, chooser/menu, environment/linking, format and control-client services through ordinary SDK/protocol examples. Reproduce native-equivalent user workflows identified by 06.64 without private first-party handlers, terminal-only state or an inherited old command engine.
  10. Publish [06.73](doc/VIEW-SCALING.md)'s large-view region/chunk and mapping contracts in the installed renderer/ordinary-client SDK. The external example must consume a view exceeding a single working/packet budget without assembling a capped whole-view snapshot; reuse the owner's valid cases and record only the actual SDK/package intersection.
  11. Carry the [general-purpose resource contracts](doc/RESOURCE-LIMITS.md) into public examples and SDK types: complete discovery, scalable catalog/declarations, large literal launch inputs, logical source ranges and ordered paste/export continuation use the same services as first-party clients. Demonstrate bounded working units without advertising their size as a total workload maximum; reuse 06.74–06.81 and 09.32 evidence at the relevant intersections.


<a id="todo-11-08"></a>

- [ ] **11.08 — Audit every substantive first-party feature for parity**


<!-- task: {"requires": ["G07", "G10", "G06", "11.07", "11.16", "11.17"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-19](doc/EPICS.md#e-19).
  2. Review workspace, terminal/provider, layout, themes, Vim, fuzzback/easy-motion, Prefix routing, persistence, participants, templates, annotation providers, and client commands for private hooks, shadow state, special registries, or hidden initialization.
  3. Demonstrate equivalent access from an external module and ordinary non-TUI client at their respective supported tiers.
  4. Run useful configurations with persistence/templates disabled and report legitimate dependency requirements explicitly.

  5. Include the native application runtime, hierarchy tree, structured status/collapse, structural undo hooks, shell launch/promotion and live-replacement contributors. First-party application or replacement code must not acquire a second private process, state, configuration or callback authority.
  6. Include scoped entity metadata, persistent nonvisual connections, source-derived status providers, the three theme policies and 11.17’s external daemon. Demonstrate equivalent public access without private fields, visual-client requirements or author-dotfiles assumptions.
  7. Use 06.64’s pinned upstream crosswalk to verify public extension parity for actual delivered buffer and 06.65–06.71 services. A format hook, chooser action, pipe/job executor or nonvisual control cannot obtain privileged state/initialization merely because its implementation is first-party.


<a id="todo-11-09"></a>

- [ ] **11.09 — Complete SDK lifetime and performance evidence**


<!-- task: {"requires": ["G07", "G10", "11.07", "11.08"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-19](doc/EPICS.md#e-19).
  2. Expand positive/compile-fail, loader compatibility, retained-C, callback, panic/error, and shutdown tests against the final public types.
  3. Re-run optimized useful plugin operations with acquisition, field access, publication, snapshots/copies, and callbacks measured separately.
  4. Ensure first-party feature growth has not made direct fields unsafe-only, mandatory setters, or compulsory internal serialization the ordinary path.

<a id="todo-11-10"></a>

- [ ] **11.10 — Implement template discovery and workspace/session/window roots**


<!-- task: {"requires": ["G07", "G10", "11.10.1", "11.01", "11.11", "11.13", "11.16"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Templating behavior](doc/TEMPLATING.md); [Light project inspiration](doc/SOURCES.md#l-04); [Themes/workflows](doc/THEMES-AND-WORKFLOWS.md); [Persistence behavior](doc/PERSISTENCE.md); [E-18](doc/EPICS.md#e-18).
  2. Before completing 11.01, define discoverable template identity/version/provenance, supported root kind, required/optional typed inputs, destination constraints, and explicit precedence if composition/overrides are supported. Listing templates must not instantiate resources or execute launch steps.
  3. Support creating an owned workspace, a session in a selected workspace/slot, and a window in a selected session; retain the existing supported pane-template scope. Validate each parent/root relationship and return actual created IDs plus ordinary entry/view information.
  4. Snapshot a resolved plan with inputs and source provenance, validate substitutions exactly once, and keep literal strings/argv distinct from explicitly executable launch or hook steps. For generated files, check destinations, collisions, required assets, and cleanup before publication.
     - The source's placeholder spellings, runtimepath/component names, directory suffixes, and filesystem-only rename transaction are not mandatory native APIs. Graph publication and irreversible process/file effects have separate outcomes.
  5. Keep simultaneous prompts/plans isolated by request and invoking view. Previewing, cancelling, re-entering an existing instance, or opening another view must not create duplicate tools or overwrite unrelated work.
  6. Exercise all root kinds, missing/unknown inputs/templates, conflicting destinations, literal shell-looking values, composition provenance if supported, failed asset creation, partial launch/retry, and restore without rerunning the template.

<a id="todo-11-10-1"></a>

- [ ] **11.10.1 — Resolve template discovery, identity, and root contracts before plan design**


<!-- task: {"requires": ["G07", "G10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [11.10 complete discovery/root delivery](#todo-11-10); [11.01 reviewable plans](#todo-11-01); [Templating behavior](doc/TEMPLATING.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-18](doc/EPICS.md#e-18).
  2. Resolve the decisions explicitly required before 11.01 completes: discoverable template identity/version/provenance, supported workspace/session/window/pane root kinds, typed required/optional inputs, valid destination relationships and explicit composition/override precedence where supported.
  3. Define side-effect-free list/inspect/resolve/preview behavior with stable request/plan identity, literal-safe input substitution, source provenance and visible missing-input, unresolved-dependency or collision results. Preserve the distinction between structural publication and later process/file effects.
  4. Record the contract in the authoritative template/runtime documents with concrete root and failure examples. 11.11 implements the production loader/catalog/root controls; 11.12–11.16 supply actual launch/assets/reconcile integration, without pretending these later consumers already work.
  5. **Done when:** the discovery/identity/root decisions and expected plan inputs/results are reviewable, allocated to existing implementation owners and statically consistent. Full 11.10 remains pending until every real root form and its required live/failure/restore behavior is delivered; this child preserves its early design prerequisite without a completed-parent cycle.

<a id="todo-11-11"></a>

- [ ] **11.11 — Ship template loading, catalog controls, and all supported root forms**


<!-- task: {"requires": ["G07", "G10", "11.01", "11.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Templating behavior](doc/TEMPLATING.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-18](doc/EPICS.md#e-18); [E-19](doc/EPICS.md#e-19).
  2. Implement the selected definition parser/loader and native provider registry, with explicit definition/schema versions, source provenance, duplicate-resolution policy, typed parameters, and usable load/inspect diagnostics.
  3. Ship catalog/list/inspect/plan/create/reconcile/status/retry/cancel commands through both ordinary clients and the native SDK. Listing, prompting, previewing, or canceling must not instantiate resources.
  4. Implement workspace roots, sessions in valid workspace/slot destinations, windows in selected sessions, and the chosen supported pane form as actual constructors over public ownership services; validate every parent/root relationship.
  5. Implement request-scoped input/default binding and literal-safe substitution, including missing/unknown variables, concurrent prompts, invalid/stale destinations, and planned identities returned to the caller.
  6. **Done when:** installed first-party and separately loaded template providers can create each supported root form from real definitions using shipped commands, with equivalent terminal/non-TUI plan and execution results.

<a id="todo-11-12"></a>

- [ ] **11.12 — Integrate template orchestration with the shared launch and recovery executor**


<!-- task: {"requires": ["G07", "G10", "11.01", "11.02", "11.11", "04.14", "05.16", "09.08", "10.09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Persistence behavior](doc/PERSISTENCE.md); [Templating behavior](doc/TEMPLATING.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [E-15](doc/EPICS.md#e-15); [E-18](doc/EPICS.md#e-18).
  2. Build on the production launch service from 04.14/05.16 and recovery execution from 09.08/10.09. Integrate template plan steps with executable/argv or explicit shell recipes, cwd/environment, PTY/provider binding, assets, process status, and participant/view registration; this is not a second launcher or the first implementation of recovery.
  3. Track launch intent, operation/resource identity, starting/ready/failed/exited/canceled outcomes, and readiness dependencies through real process/adapter events. Spawn success is not readiness to receive dependent setup.
  4. Implement allowed live-resource reattachment and reconstruction/cooperative restore policies. Validate actual live ownership/identity instead of trusting a reused PID or saved name; unresolved launch outcomes remain explicit until reconciled.
  5. Implement bounded waits, retry/cancel, and crash/reconnect reconciliation so only incomplete work restarts. Preserve unapproved/nonresumable commands as recoverable data and separate permitted execution from package import.
  6. **Done when:** templates and persistence both launch/recover real tools through this one executor, report accurate stages, and survive injected failure/retry without duplicate live resources or repeated unintended effects.

<a id="todo-11-13"></a>

- [ ] **11.13 — Implement generated-asset storage and materialization**


<!-- task: {"requires": ["G07", "G10", "11.01", "11.02", "10.14", "10.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Templating behavior](doc/TEMPLATING.md); [Persistence behavior](doc/PERSISTENCE.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-18](doc/EPICS.md#e-18).
  2. Implement asset identities/versions and owning references for selected or generated setup scripts and other required workflow files, with explicit content/provenance and external-dependency records.
  3. Materialize assets through the chosen private staging/publication scheme, validate required outputs before dependent launches, and keep source paths/URLs/arguments literal under the selected template substitution rules.
  4. Handle destination collisions and externally changed files, preserve usable previous asset versions on failure, and report unresolved prerequisites before launching tools that need them.
  5. Integrate asset references with snapshot/export/clone/migration, live application use, reconciliation, cancellation, and deletion. Remove failed unowned staging data without deleting user files or still-needed scripts.
  6. **Done when:** the actual LLDB script consumed by a live or restored debugger remains available with the correct version across plan cleanup, export/import, clone, retries, and application exit.

<a id="todo-11-14"></a>

- [ ] **11.14 — Ship the real LLDB launch, setup, and restore adapter**


<!-- task: {"requires": ["G07", "G10", "11.12", "11.13"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Templating behavior](doc/TEMPLATING.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-18](doc/EPICS.md#e-18).
  2. Pin the tested LLDB configuration and implement target executable/arguments/cwd/environment, selected/generated script, and supported debugger setup through a real supported adapter/control mechanism.
  3. Observe debugger/setup readiness and report missing target, malformed script, failed setup/breakpoint, process exit, and timeout distinctly; dependent operations cannot rely on fixed sleeps or blind keystroke timing.
  4. Capture and restore the declared target/configuration/breakpoint/script state, distinguishing reconnecting an existing supported target from relaunching it. Declare unsupported inferior/process-memory state instead of labeling it resumed.
  5. Exercise a real small debug target, script changes, supported breakpoint state, launch/setup failure, retry, checkpoint/export, and reconstruction through ordinary workflow and persistence commands.
  6. **Done when:** the shipped debugging template opens a usable LLDB session with the intended target/setup, and supported recovery recreates that state without duplicate target launches or an unproven exact-resumption claim.

<a id="todo-11-15"></a>

- [ ] **11.15 — Ship the real w3m launch and declared browser recovery adapter**


<!-- task: {"requires": ["G07", "G10", "11.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Templating behavior](doc/TEMPLATING.md); [Persistence/checkpoint contracts](doc/PERSISTENCE-AND-CHECKPOINTS.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [E-18](doc/EPICS.md#e-18).
  2. Package the tested w3m launch recipe with the exact documentation URL, cwd/environment policy, terminal/provider context, and executable/prerequisite diagnostics.
  3. Implement the declared readiness and error/exit observation; distinguish a started browser from a successfully loaded resource where the adapter claims that capability.
  4. Persist the supported URL/navigation or application state and implement its restore/relaunch path. If only a launch URL is supported, identify it as such instead of pretending later browsing history or process memory was captured.
  5. Test real w3m against controlled valid/unavailable documentation resources, URL/path quoting, failed start, retry, view duplication, package restore, and application exit through the shared executor.
  6. **Done when:** the shipped workflow opens the intended documentation in real w3m and restores its declared browser state with honest limits and no duplicate browser process on another view or retry.

<a id="todo-11-16"></a>

- [ ] **11.16 — Ship persistent template instances and the complete debugging workflow**


<!-- task: {"requires": ["G07", "G10", "11.11", "11.12", "11.13", "11.14", "11.15", "10.18", "10.19", "10.20"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Templating behavior](doc/TEMPLATING.md); [Persistence behavior](doc/PERSISTENCE.md); [Workspace entry](doc/WORKSPACE-ENTRY.md); [E-18](doc/EPICS.md#e-18); [E-19](doc/EPICS.md#e-19); [S-11](doc/SCENARIOS.md#s-11).
  2. Implement stable template-element-to-object bindings, definition/version provenance, resolved context, owned/generated assets, and execution results as ordinary persistent plugin state.
  3. Implement actual reconcile comparison and update execution, including additions, removed/changed definitions, manually changed objects/profiles, stale plans, and partial launches under the selected conflict/compensation policy.
  4. Install the named debugging template and its usable command/help/configuration path, invoking the real editor integration, LLDB adapter/script, and w3m adapter with public ownership/layout/theme/readiness services.
  5. Return actual created identities and ordinary named-entry information. Opening another view, reconnecting, or restoring captured state cannot re-evaluate the template; explicit later reconciliation is a new operation with validation.
  6. Demonstrate an external native template provider using the same catalog, constructors, launch, assets, participants, annotations, and persistence services, without private first-party imports.
  7. **Done when:** a clean supported installation creates the full real-tool workspace from user context, reconciles it deliberately, and restores its actual state and instance bindings even when the original definition is unavailable, without duplicated tools or discarded user data.

<a id="todo-11-17"></a>

- [ ] **11.17 — Ship the external Git-status daemon integration example**


<!-- task: {"requires": ["G07", "G10", "02.12", "05.17", "06.42", "06.49", "06.58", "06.59", "06.60"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Git-status daemon example](doc/ENTITY-METADATA.md#daemon-example); [Daemon status presentation](doc/THEMES-AND-WORKFLOWS.md#daemon-status); [Public nonvisual connections](doc/ENTITY-METADATA.md#connections); [Runtime and commands](doc/RUNTIME-AND-COMMANDS.md); [E-10](doc/EPICS.md#e-10); [E-12](doc/EPICS.md#e-12); [E-19](doc/EPICS.md#e-19); [E-23](doc/EPICS.md#e-23).
  2. Package an external Git-status daemon example and ordinary status-provider/configuration assets, documented and runnable from the installed SDK/product without the author's dotfiles. It keeps one normal nonvisual connection to a selected server, watches declared relevant entities and cooperative cwd/context, computes Git status outside live mutation borrows, and publishes namespaced scoped metadata through 06.58/06.59. The default product theme remains useful with this example disabled and requires no daemon installation or launch.
  3. Bind each result to the actual resource/entity identity, process/cwd generation, repository/worktree identity and current producer/write authority. Use conditional coherent publication so a delayed result, overlapping worker, changed directory or retired/replaced producer cannot overwrite newer status. Define the shown repository for a window with several panes using the addressed view's declared active-pane policy, or an explicit fixed target; two views selecting different panes must not race to overwrite one shared window value. Shared repository results may be reused without merging view presentation authority.
  4. Demonstrate source-like branch/dirty/change information through ordinary structured status roles and a configurable field template; values are literal data and repository paths/branch names cannot become shell commands, terminal escapes or format-program execution. No screen scraping, special daemon permissions, ad hoc server endpoints or first-party-only native fields are needed. Include a one-shot CLI set/get/unset example exercising the same selectors and values as the retained connection.
  5. Keep work, per-repository caches, queued updates, subscriptions and transient metadata bounded. Handle missing Git, nonrepositories, inaccessible/deleted paths, worker errors, daemon termination, unavailable server, disconnect/reconnect and stale/expired results with honest absent/pending/error status and continued normal multiplexer use. On reconnection obtain fresh identities/context and reconcile uncertain publications; do not replay a stale write or label cached data as freshly computed. Use the metadata producer/expiry contract to clean up without deleting another producer's newer result.
  6. **Done when:** an installed end-to-end example updates Git status as real repository/cwd state changes, presents two independent views, rejects one delayed old-context result, disconnects/reconnects and degrades cleanly when Git/daemon/repository is unavailable. Inspect repeated update exchanges on one retained connection and verify no visual attach, frame stream, extra pane or PTY is created. Depends on usable 05.17 context, 06.42 status, 06.58–06.60 and 11.07 public artifacts; G11.3 reuses focused cases for external authoring, G11.5 requires the packaged example and G12 reuses valid installed evidence.

### G11 — Required workflow rehearsal and external authoring gate

<a id="todo-g11-1"></a>

- [ ] **G11.1 — Rehearse the actual debugging workflow end to end**


<!-- task: {"requires": ["G07", "G10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18); [E-19](doc/EPICS.md#e-19).
  2. Execute S-11/S-14/S-23 with real editor, LLDB target/script, and w3m URL: instantiate, enter through two ordinary clients, arrange shared tools differently, move, inject one launch failure, retry, checkpoint dirty buffers, export, restore, and re-enter during recovery.
  3. Assert resources/launch counts, script lifetime, file preservation, profile identity, and explicit recovery strengths.
<a id="todo-g11-2"></a>

- [ ] **G11.2 — Stress retries, readiness, and view churn**


<!-- task: {"requires": ["G07", "G10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18); [E-19](doc/EPICS.md#e-19).
  2. Run a short, reproducible integration workload covering repeated create/reconcile/launch-failure/checkpoint/restore over fresh instances and restored ones.
  3. Check for duplicate launches, stale assets, leaked participants, unintended command replay, name/profile retargeting, and unbounded queues/pins.
  4. Keep independent application layouts and live-source review active where supported.
<a id="todo-g11-3"></a>

- [ ] **G11.3 — Reproduce public authoring from the documented SDK**


<!-- task: {"requires": ["G07", "G10", "G06"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [E-18](doc/EPICS.md#e-18); [E-19](doc/EPICS.md#e-19).
  2. Build external plugins without private imports and exercise field edits, content providers, annotations, named entry, persistence contributions, and commands through both ordinary clients.
  3. Run the final compile-fail/loader/C lifecycle suite.
     - **Exit:** reusable required workflow and E-19 parity evidence; final retention and whole-product acceptance remain in 12.

  4. Build an external native application/status contributor with owned asynchronous work in a compiled configuration, verify reachable static dependency selection, and exercise the public live-transfer readiness/state hooks. Reuse existing runtime/handoff cases where their build and inputs remain valid; independently prove access parity rather than repeat the whole product suite.
  5. **Prerequisite for final parity evidence:** full G06 delivery, including 06.48 and 06.19's complete inventory. Earlier focused external authoring checks may prepare and exercise their supplied contracts before G06; retain and reuse valid results, but do not close this final E-19 parity gate until all Group 11 implementation and the full G06 prerequisite are complete.
  6. Build and use an external native binding/function or engine-context adapter through installed 08.37/08.41 SDK interfaces across several editing contexts. Verify rich actions and declared context precedence are equally available under Vim, Emacs and nano. Reproduce the selected compiled/runtime and independent rebinding/switching choices with actual catalogs/handlers, reusing valid focused build evidence; unsupported compiled-out commands remain inspectable failures rather than hidden GUI restrictions. Verify public configuration/selection supports default inheritance, explicit kind/instance overrides and clearing, with shared per-engine definitions and unaffected editor state preserved.
  7. Run 11.17 from installed external artifacts against a selected real server: update repository/cwd state, display two independent views, reject a delayed stale result, reconnect the same logical daemon workflow with fresh context, and exercise missing Git/repository/daemon behavior. Verify several exchanges reuse a normal nonvisual connection and the one-shot CLI shares its metadata handlers. Reuse focused 06.58/06.59/11.17 evidence; no new broad protocol or Git conformance campaign is required.


<a id="todo-g11-4"></a>

- [ ] **G11.4 — Prove clean-install template and real-tool delivery**


<!-- task: {"requires": ["G07", "G10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Templating behavior](doc/TEMPLATING.md); [Persistence behavior](doc/PERSISTENCE.md); [S-11](doc/SCENARIOS.md#s-11); [S-14](doc/SCENARIOS.md#s-14); [S-23](doc/SCENARIOS.md#s-23).
  2. From a clean supported installation, discover/inspect the shipped catalog and create actual workspace/session/window root examples; use ordinary prompts/CLI/API rather than pre-populating private state in a test harness.
  3. Create the named debugging workspace with real editor, LLDB target/script, and w3m resource; verify observed readiness, correct arguments/assets, two independent views, and direct interior entry.
  4. Change user/template state, preview/reconcile, inject asset/setup/browser/launch failures, retry only incomplete work, and checkpoint/export/restore after the original template definition disappears. Inspect identity bindings, conflict outcomes, script versions, and process counts.
  5. Repeat through a non-TUI client and separately built native template/participant providers; measure real cold/warm setup and recovery costs and archive exact setup commands/configuration.
  6. **Done when:** G11 proves usable shipped templates, real application adapters, persistent instance semantics, and public SDK parity; documentation plus a synthetic launch demo cannot close it.
  7. Use the normal installed editing profile with each required engine in the workflow's Plymux-owned editors, and inspect a custom compiled profile's declared included-engine/mutator/switching choices. Verify installed configuration, callbacks, defaults/help and restore behavior outside the checkout without treating a reduced custom artifact as full normal-product coverage. Include a deliberate mixed-engine context override, distinguish it from an inherited default, and retain the declared durable override across restore.

<a id="todo-g11-5"></a>

- [ ] **G11.5 — Delivery completion: reusable workflow templates and proven external extension paths**


<!-- task: {"requires": ["G07", "G10", "G06"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Templating](doc/TEMPLATING.md); [Themes and workflows](doc/THEMES-AND-WORKFLOWS.md); [Native plugins](doc/NATIVE-PLUGINS.md); [Installed delivery](doc/RUNTIME-AND-COMMANDS.md#delivery); [E-18](doc/EPICS.md#e-18); [E-19](doc/EPICS.md#e-19).
  2. **Delivered result:** installed users can discover, plan, instantiate, inspect, and reconcile templates for every required root kind, including the actual editor/LLDB/w3m workflow. External authors can implement substantive first-party behavior using the released ordinary SDK and client facilities.
  3. Create the workflow from the installed catalog, observe readiness, repair/retry a failed step without duplicate launches, reconcile an existing target, and checkpoint/export/restore it after its original template is unavailable. Recover required generated assets and report actual reconstruction strength.
  4. Build and load the external examples from installed artifacts, exercising direct native access and public interaction/persistence/template registration without private imports. Ship usable defaults, documentation, adapters, and template assets independent of the author's dotfiles.
  5. **Close when:** full G06 delivery plus all Group 11 implementation items and G11.1–G11.4 evidence the real workflow and external-author paths. Workflow implementation may begin after G07/G10 while G06 remains open, but final complete SDK/parity also waits for every required Group 06 capability, including 06.48. Group 12 remains responsible for the final distribution, remaining bridge retirement, and comprehensive required-product acceptance.
  6. Required D-35 authoring delivery includes the installed, documented 11.17 Git-status daemon and ordinary status-provider example, usable through public metadata and a retained nonvisual connection. The default theme remains complete with this optional configured integration disabled; a design sketch or packaged source without its bounded end-to-end evidence does not close the example.


## 12 — Finish retention/bridge retirement and prove required product scope

**Scope:** close E-22 before E-21. All required branches must pass their gates. Read [retention](doc/UPSTREAM-RETENTION.md), [scenarios](doc/SCENARIOS.md), [native clients](doc/NATIVE-CLIENTS.md), and [roadmap](doc/ROADMAP.md). Required macOS/Linux native clients and SSH attachment ship near the end through 12.12–12.15, after G06/G08/G10/G11 and before G12.6. Perform removals in owning groups as soon as feasible; this group verifies and closes the remaining outcomes.

<a id="todo-12-01"></a>

- [ ] **12.01 — Complete the canonical storage and reader cutover**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "10.05"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Remove all migration-only producer/history adapters, duplicate full archives, synchronized shadow records, and legacy readers whose consumers have migrated.
  3. Preserve any explicitly justified producer working set/history needed for compatibility.
  4. Run supported schema migrations before removing their bridge dependencies.
  5. Ensure canonical IDs/anchors/assets remain stable across supported fixtures without live backend-swapping machinery.

<a id="todo-12-02"></a>

- [ ] **12.02 — Remove old ownership, scene, and scheduling dependencies**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.01"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Inspect source references, link dependencies, and runtime construction for old session/pane graphs, client/name registries, command queues/global options, private renderer/entry paths, and competing descriptor/timer owners.
  3. Remove bridge-only dependencies or scope a justified permanent mechanism precisely, including legacy fuzzback/easy-motion helper, capture, or pane-swap transports replaced by native source/view services.
  4. Keep applicable baseline/test-only drivers with provenance; do not require a shadow tmux engine to make production C link.

<a id="todo-12-03"></a>

- [ ] **12.03 — Close every upstream component disposition**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.01", "12.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Resolve U-01 through U-18 as evidenced retained, split with all portions resolved, replaced, or not applicable.
  3. Record exact source subsets, owner, supported behavior, memory/storage authority, native contract, dependencies/notices, regression results, and measured costs.
  4. A permanent C implementation is a valid completed outcome.
  5. An unbounded bridge, unexplained language-only port, or "keep for now" cannot close E-22.

<a id="todo-12-04"></a>

- [ ] **12.04 — Assemble one reproducible acceptance runner**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Assemble the runner for preserved upstream behaviors, model invariants, Rust compile-pass/fail, loaded-module/C lifetimes, terminal semantics/input/output, recursive views, ordinary clients, full applicable Vim, fuzzback/easy-motion, both Prefix strategies, real application views, persistence/crash/migrations, participant/editor restoration, templates, annotations, and entry on one recorded target build/configuration. Validate wiring with focused cases; the remaining installed-path and cross-feature execution belongs to G12 after Group 12 implementation finishes.
  3. Reference exact fixtures and prior gate artifacts; prepare meaningful cross-feature combinations and reuse still-valid results rather than duplicating full runs for separate gate checkboxes.

<a id="todo-12-05"></a>

- [ ] **12.05 — Set and evaluate final performance/resource budgets**


<!-- task: {"requires": ["G06", "G08", "G10", "G11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Use the 01 baseline and later feature measurements to specify supported workloads and regression limits before the final pass.
  3. Use existing evidence and bounded representative samples to set budgets for ingestion throughput, interactive latency distributions, local resize cost, deep nesting/many views, long-history review, annotation-free/heavy paths, persistence/checkpoints, and stalled clients. At G12, measure the representative cases needed to establish the selected product budgets.
  4. Report CPU, memory categories, queues, pins, copy counts, batching, and output volume.
  5. Explain material regressions; do not hide them with changed workloads.

<a id="todo-12-06"></a>

- [ ] **12.06 — Exercise the integrated required-scope debugging scene**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.04"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Combine actual nested ownership, independent recursive layouts/reflow, one shared real application model, real PTYs, direct loaded-plugin mutation, inline/overlay annotations, Vim review, ownership/view themes, live moves, hidden output, checkpoints, dirty-buffer restore, and named entry through terminal/non-TUI clients.
  3. Add repeated occurrences and a stalled client.
  4. Assert identities, source contents, producer effects, durable cuts, and live-resource counts across the whole sequence.

<a id="todo-12-07"></a>

- [ ] **12.07 — Publish supported build/run and upstream-maintenance procedures**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.03", "12.09"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Make the chosen initial platform build, runtime/plugin configuration, local server startup, ordinary entry, debugging template, and recovery workflows reproducible.
  3. Document supported capabilities and observable limitations without renaming missing required features as non-goals.
  4. Preserve source/license correspondence and a repeatable process for assessing relevant upstream changes and rerunning affected retained fixtures.
  5. Package only coherent host/SDK/native artifact sets.

<a id="todo-12-08"></a>

- [ ] **12.08 — Close scope with linked implementation evidence**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.03", "12.06", "12.09", "12.10", "12.11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. For every required R/E/S, link code, runnable tests/demos, exact source/build identities, measured results, applicable decisions, and remaining limitations.
  3. Update authoritative topic documents and the decision register for actual semantic decisions; keep `EPICS.md` and `epics.json` synchronized, update `CHANGELOG.md`, and regenerate `doc/SHA256SUMS` when editing that bundle.
  4. Keep unmet required features open and report optional JIT separately.
     - This item assembles the implementation evidence and identifies pending G12 acceptance; it does not mark E-21/E-22 or the group passed before the final gate. G12 completes those evidence/status updates after its actual results are available.
  5. Review 06.64’s complete upstream feature crosswalk alongside the Plymux capability ledger, including command variants, options, formats/hooks, chooser and control workflows. Identify real handlers, native equivalents, accepted precise departures and all later-group results; a complete list of declared Plymux rows alone cannot establish source-complete tmux user-feature coverage.


<a id="todo-12-09"></a>

- [ ] **12.09 — Build and install a complete coherent Plymux distribution**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "01.02", "02.01", "02.02", "02.12", "04.14", "06.16", "06.20", "12.03", "12.12", "12.13", "12.14", "12.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Delivery contract](doc/RUNTIME-AND-COMMANDS.md#delivery); [Native plugins](doc/NATIVE-PLUGINS.md); [Retention](doc/UPSTREAM-RETENTION.md#u-17); [E-19](doc/EPICS.md#e-19); [E-21](doc/EPICS.md#e-21).
  2. Implement build/staged-install/uninstall or the chosen equivalent for `plymux`, required ordinary modules, controlled SDK/type artifacts, producer terminfo, default configuration/bindings, application adapters, workflow assets, and user/author documentation. Package the declared first-party set for hybrid and static-only plugin modes from 04.18, recording the mode/catalog and excluding dynamic plugin loader artifacts/dependencies in the latter.
  3. Implement runtime discovery of executable/module/configuration/data assets outside the source checkout; support the selected installation layouts without undeclared local-dotfiles, PATH, loader-path, or developer-home dependencies. Include 06.31's reviewed source-derived native default bindings and their help/provenance in installed assets; the design source at `~/dotfiles/tmux/` is not an installation prerequisite.
  4. Package a coherent host/module/type/dependency identity and detect partial/mismatched installations before unsafe use. Include notices, supported platform/build metadata, and concrete upgrade/rebuild/schema-migration instructions.
  5. Use focused clean-environment install/start/remove checks for the changed packaging and assets; prepare the full declared-platform and first-party feature matrix for G12.5. Start real applications solely from installed assets and remove only package-owned artifacts on uninstall.
  6. **Done when:** a user can install the supported distribution and run its complete feature set without the repository or author's dotfiles. Depends on 01.02, 02.01/02.02, 04.14, 06.16/06.20, and all shipped 07–11 assets; develop packaging before this final closure task.

  7. Include the maintained single-pane/tmux-style/floating interfaces, reusable client-rendering artifacts and separate surviving process-owner executable/services from 06.50–06.54 and 09.29–09.31. Install their configurations, lifecycle/access integration and operator assets without checkout paths; explicit whole-service shutdown remains distinct from an unexpected main-server exit.
  8. Package [12.12–12.15's native clients and SSH attachment](doc/NATIVE-CLIENTS.md#delivery): the macOS AppKit/SwiftUI application bundle, GTK4 Linux application, shared renderer/client artifacts, icons/desktop integration, required runtime assets, configuration/help and supported transport launch integration. Native tasks build against existing 02.12/11.07 foundations; this final distribution closure consumes their completed assets rather than blocking their implementation. Distinguish supported client targets from server targets: macOS-to-Linux attachment does not require a macOS server port.
  9. Ship all three first-party engines and their complete ordinary defaults/help/profile assets in the normal distribution, with runtime configuration/rebinding and switching enabled. Package the supported custom compiled/static profile path and accurate build capability metadata for independently omitted engines, live mutators and switching; retain inspection/configured execution and required codecs. Runtime language compatibility/JIT remains outside this editing requirement. Include default/kind/instance selection examples and shared per-engine binding definitions; a switch-disabled custom package can ship explicit startup mixed-engine settings with accurate runtime restrictions.
  10. Package 06.60’s reviewed default palette/status assets and inventory, all three 06.61 theme-policy plugins/examples, 06.58/06.59’s metadata command/client documentation and 11.17’s daemon/status-provider example. Keep default activation free of Git/daemon/location-service requirements and install everything needed for users to select the demonstrated integrations without the author’s dotfiles.


<a id="todo-12-10"></a>

- [ ] **12.10 — Complete the installed-product capability and operator documentation matrix**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.09", "12.06"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Delivery](doc/RUNTIME-AND-COMMANDS.md#delivery); [Commands](doc/RUNTIME-AND-COMMANDS.md#commands); [Requirements](doc/REQUIREMENTS.md); [E-21](doc/EPICS.md#e-21).
  2. Close every required row of 01.12 with actual production implementation, installed invocation, default/custom binding or command entry, and public native/protocol access as appropriate; replace remaining stubs and demo-only paths.
  3. Publish complete operator instructions for initial creation, runtime/server selection, normal object/view/process commands, configuration/reload, both Prefix modes, interaction tools, persistence/recovery, templates, and supported application capabilities.
  4. Verify help/command/binding discovery and diagnostics against the shipped implementation; document intentional legacy compatibility differences separately from unmet Plymux requirements. Publish the reviewed 06.31 source-to-native default-binding inventory and justified adaptations, including case-sensitive `PREFIX+s` previous-session toggle, `PREFIX+S` session picker and user remapping. Keep documentation consistent with the shipped configuration rather than generic upstream tmux defaults.
  5. Include normal and failure workflows in executable examples, using fresh configuration/state and installed assets rather than private fixture builders or undocumented developer commands.
  6. **Done when:** burning down TODO produces every required capability through usable product entrypoints, and no documentation or passing demonstration conceals an unimplemented runtime/command/provider branch. Depends on all required feature groups and 12.09.

  7. Document concrete tmux pane compatibility, resource versus copy-buffer discovery, floating controls, supported source/surface/frame delivery and local renderer use. State the same-boot main-server-crash guarantee, surviving-owner prerequisite, spool/backpressure behavior, recovery controls and separate durable/native-app recovery strengths. Assign every new capability its real handler and installed evidence.
  8. Close capability rows and ordinary operator paths for 06.55/06.56 shell routing, explicit draft controls and unsubmitted handoff; 06.57 branching visits, deletion contraction/pruning and persistence; and 12.12–12.15 native macOS/Linux applications and SSH attachment. Document platform input/accessibility, local/remote endpoint selection, trust/negotiation failures and reconnect behavior against shipped assets, with no toolkit prototype or local-only demonstration counted as delivered native/remote behavior.
  9. Document shared producer classification separately from per-view active routing/provenance/process generation, including new-process reset under review and restoration of current behavior on exit. Close the required Vim-selected modal pending-command and Plymux command-prompt capability with actual initially-Insert editing, independent target/undo state, and explicit submit/handoff/cancel through installed controls; basic Group 06 editor evidence alone cannot close it.
  10. Close every 08.37–08.41 capability with actual installed handlers and instructions: inherited-default and explicit context-kind/instance engine selection, shared per-engine mappings, full Emacs/nano plus preserved Vim applicability, rich mappings/functions/conditions, compiled/runtime config choices and safe optional-build runtime switching. Describe engine-specific modes and context actions without presenting Vim modes as a universal engine contract, and distinguish normal distribution acceptance from declared reduced variants. Document instance-over-kind-over-default precedence, selection provenance, override clearing, default changes preserving overrides and runtime-switching restrictions on command/reload paths.
  11. Document D-35’s source-derived visual defaults and configurable top bars at all applicable workspace depths, the three theme policies and explicit time/location/fallback sources, ordinary metadata selectors/values and nonvisual connections, and the installed Git-status example. Help must describe actual shipped syntax and producer/freshness outcomes rather than only the illustrative planning command.
  12. Close D-37’s full user-feature crosswalk with installed ordinary invocations and documented native equivalents, including 06.63 complete buffer management and 06.65–06.71’s actual workflows. Explain source-pinned syntax/semantic differences individually; a missing old feature cannot disappear behind a generic compatibility disclaimer or an unowned inventory row. Full engine/durable/native intersections close through their existing owners.


<a id="todo-12-11"></a>

- [ ] **12.11 — Fix production performance and lifecycle gaps against the chosen budgets**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.05", "12.09", "12.10"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Delivery/runtime contract](doc/RUNTIME-AND-COMMANDS.md#delivery); [Performance evidence](doc/UPSTREAM-REUSE-AND-TESTING.md#5-performance-evidence); [E-21](doc/EPICS.md#e-21); [E-22](doc/EPICS.md#e-22).
  2. Diagnose and tune installed production paths using affected bounded workloads from 12.05, recording relevant input latency, ingestion, terminal output volume, startup/attach readiness, resize/reflow, review/search/jump, persistence, and shutdown costs. Final supported-platform acceptance runs at G12 after implementation and packaging; choose measurements by unresolved product risks.
  3. Implement fixes for material regressions, starvation, repeated full-history copying, per-character generic dispatch, excess repaint/output, unbounded clients/pins/workers, and leaked process/endpoint/resource ownership found by those workloads.
  4. Preserve batching, independent invalidation, authoritative history, and supported terminal semantics while optimizing; retain minimized workload regressions and compare the same build/settings rather than shifting test scope.
  5. Re-run affected functional/lifecycle and performance checks after each fix; record explicit accepted tradeoffs with measured impact and keep unsatisfied required budgets/behavior open.
  6. **Done when:** the actual shipped configuration meets the selected functional/resource/latency contracts under representative sustained use, with no unexplained failure hidden behind a benchmark report. Depends on 12.05/12.09/12.10 and the owning runtime/provider/feature tasks.
  7. Prepare useful low-overhead trace points and correlation in the actual installed pipeline, connecting input/command admission, scoped dispatch/publication, producer ingestion, dirty layout/composition, frame/terminal output and asynchronous persistence or application work where needed to explain latency. Preserve request/view/causal identity and measure relevant tracing overhead; reuse suitable existing tracing facilities rather than building a generic framework. G12.3 executes the trace-based performance campaign only after all required feature implementation and supported-platform packages exist. Earlier Group 04/05/06 work keeps focused correctness, allocation/locality and representative path checks; preparing trace points does not authorize an early broad campaign.

<a id="todo-12-12"></a>

- [ ] **12.12 — Implement shared native-client rendering and application foundations**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "02.12", "11.07", "06.53", "06.54", "06.62"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native platform shells](doc/NATIVE-CLIENTS.md#platform-shells); [Input and accessibility](doc/NATIVE-CLIENTS.md#input-and-accessibility); [Delivery](doc/NATIVE-CLIENTS.md#delivery); [Reusable client rendering](#todo-06-53); [E-10](doc/EPICS.md#e-10); [E-21](doc/EPICS.md#e-21).
  2. After G06/G08/G10/G11, implement the shared Rust ordinary-client connection, subscription, rendering and presentation foundations used by both native applications. Reuse 06.53's public source/semantic/leaf/frame contracts and 06.54's dependency-based immutable reuse; server-owned content, geometry policy and input/effect authority remain explicit while clients own their platform windows and supported local presentation.
  3. Select and record the renderer/text stack against real text shaping, glyph fallback, cell/cluster positioning, decorations, high-DPI scaling, frame damage and resource bounds. wgpu/glyphon are candidates, not prescribed dependencies; if a separate VT library is needed, use Ghostty's library after checking its actual API/lifecycle fit at the chosen revision, preserving attribution and the existing canonical/server boundary. No full duplicate parser/history engine is required merely to create a GUI.
  4. Expose thin native-platform interfaces, including a narrow owned-value/handle C ABI from Swift to the shared Rust library with explicit allocation/destruction, callback/code lifetime and cancellation rules; no borrowed server pointers cross it. Keep blocking transport off native event loops. Support windows, committed text/IME composition, keyboard events, mouse/drag/scroll, clipboard, focus, accessibility and display lifecycle. Preserve Unicode/selection coordinates, cancellation and per-view input-session ownership; preedit text is not committed application input, and platform shortcuts cannot bypass ordinary command routing.
  5. Integrate independent view creation/closure, multi-window presentation, local/server rendering choices, bounded caches/queues, reconnect/resync and actionable errors with the same ordinary protocol as existing clients. Closing a platform window releases its views under normal lifecycle rules, not its producer; no other client's geometry/navigation is overwritten. Expose authoritative inherited/default and explicit kind/instance engine selections through native UI inspection/settings; route changes through the ordinary affected-context switching transaction, preserving other editor/IME state and honoring the server's independent switch flag.
  6. **Done when:** both native platform owners can use one shipped foundation and public protocol/rendering services for real server content, input and reconnect. Depends on G06/G08/G10/G11 and usable installed 02.12/11.07 artifacts; 12.09 final packaging consumes the result. Use focused rendering/input/lifetime checks while implementing, then share installed integration evidence at G12.2/G12.4/G12.5.
  7. Implement [06.62’s full style and cursor contract](doc/TEXT-STYLES-AND-CURSORS.md#delivery) in shared native rendering: actual bold/italic combinations, supported decorations/underline colors and block/bar/underline cursors with configured blink/color/visibility/defaults. Preserve semantic values and client-local capability/fallback reporting across font shaping, scale, clipping and focus, with current input-context cursor ownership and no duplicate canonical parser/history.
  8. Consume [06.73](doc/VIEW-SCALING.md)'s arbitrary finite view extents and bounded region/chunk progress for both native renderers. Native surface/texture/device limits apply to local targets/tiles, not the logical Plymux view; high-DPI and multi-window presentation must not introduce a global area cap or require one giant GPU texture. Verify full demanded coverage, current cursor/hit mapping and responsive resize with representative dense/sparse large views.


<a id="todo-12-13"></a>

- [ ] **12.13 — Ship the native macOS client with AppKit and SwiftUI**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.12", "12.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native platform shells](doc/NATIVE-CLIENTS.md#platform-shells); [Input and accessibility](doc/NATIVE-CLIENTS.md#input-and-accessibility); [Delivery](doc/NATIVE-CLIENTS.md#delivery); [E-10](doc/EPICS.md#e-10); [E-21](doc/EPICS.md#e-21).
  2. Implement a native macOS Swift application with AppKit window/event integration and SwiftUI where appropriate for application chrome/settings, using 12.12's shared client/rendering services. Provide normal app menus/commands, window management, endpoint selection, independent views and shipped configuration/help through ordinary Plymux interfaces.
  3. Implement and verify native keyboard/text input, IME marked/committed text, Unicode composition, shortcuts, mouse selection/drag/scroll, clipboard, focus and accessibility including assistive-technology access to meaningful content and controls. Handle Retina/display-scale changes, live resize, fullscreen and suspension/reconnection without corrupting geometry, input ownership or another view.
  4. Deliver a runnable application bundle and coherent renderer/runtime/assets through the existing build/install foundations, with version/capability/error diagnostics outside the checkout. Support the required Linux-server attachment through 12.15; a local macOS server port is not a prerequisite. Detach/close never implicitly stops that remote server or its content.
  5. **Done when:** a user installs and operates the AppKit/SwiftUI application against real Plymux content and ordinary interactions, including required remote attachment after 12.15. Depends on 12.12 and completed earlier required feature groups; develop platform and transport work together without making 12.15 depend on completed macOS delivery. Focused native input/accessibility/render/lifecycle checks feed G12.2/G12.4/G12.5; 12.09 consumes the bundle for final distribution.
  6. Verify 06.62’s attribute/underline and cursor inventory through actual AppKit/SwiftUI presentation, using 12.12’s shared descriptor/rendering path. Exercise font and display-scale changes, IME/focus transitions and independent remote views with explicit native fallback; a supported terminal escape sequence or retained flag alone is not evidence that the macOS app draws it.


<a id="todo-12-14"></a>

- [ ] **12.14 — Ship the native Linux client with GTK4**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.12", "12.15"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native platform shells](doc/NATIVE-CLIENTS.md#platform-shells); [Input and accessibility](doc/NATIVE-CLIENTS.md#input-and-accessibility); [Delivery](doc/NATIVE-CLIENTS.md#delivery); [E-10](doc/EPICS.md#e-10); [E-21](doc/EPICS.md#e-21).
  2. Implement a native Rust application using GTK4 through gtk4-rs and 12.12's shared client/rendering services, normal desktop window/command integration, endpoint selection and independent views. Package the executable, desktop entry/icons, runtime dependencies and configuration/help for the declared Linux desktop targets through existing installation foundations.
  3. Implement native text/keyboard input and IME preedit/commit, Unicode, shortcuts, mouse selection/drag/scroll, clipboard, focus and accessibility. Verify scaling, resize, window lifecycle and the declared display-backend support using actual GTK integration, with honest diagnostics for unsupported rendering/display combinations.
  4. Support real local-server use and 12.15's SSH remote attachment with ordinary protocol negotiation, render subscriptions and reconnect/resync. Independent macOS, Linux, terminal and semantic clients retain their own navigation/geometry/input sessions over shared content; GUI window closure does not stop a producer or server.
  5. **Done when:** a user installs and operates the GTK4 application on the declared Linux targets with real content, native input/accessibility and local/remote lifecycle paths. Depends on 12.12 and completed earlier required feature groups; implement transport integration alongside 12.15, with no final 12.09 prerequisite. Focused platform checks feed G12.2/G12.4/G12.5, and final 12.09 packages the finished assets.
  6. Verify 06.62’s attribute/underline and cursor inventory through actual GTK4 presentation and 12.12’s shared descriptor/rendering path. Exercise font/display-scale, focus/IME and local/remote view transitions with per-client fallback; the GTK window’s current editor cursor cannot be replaced by background producer controls.


<a id="todo-12-15"></a>

- [ ] **12.15 — Ship SSH-backed remote client attachment**


<!-- task: {"requires": ["G06", "G08", "G10", "G11", "12.12", "06.17", "06.18"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Remote attachment](doc/NATIVE-CLIENTS.md#remote-attachment); [Delivery](doc/NATIVE-CLIENTS.md#delivery); [Ordinary protocol](doc/CLIENT-PROTOCOL.md); [Runtime endpoints](#todo-06-17); [E-10](doc/EPICS.md#e-10); [E-21](doc/EPICS.md#e-21).
  2. Implement an ordinary SSH-backed transport/attachment path shared by native and other supported clients, carrying the existing binary protocol to the explicitly selected remote server endpoint through a remote helper or supported socket forwarding, without allocating a PTY for the protocol channel. Use normal SSH host verification/authentication/configuration and separate transport setup/diagnostics from framed protocol data; keep selectors/endpoint values as data rather than interpolating unescaped remote shell commands; no embedded credentials or new network-facing Plymux daemon is required.
  3. Expose remote selection through normal application/CLI configuration and controls, preserving server identity, access scope, capability/version negotiation and actionable absent/denied/incompatible/connection errors. Identical workspace names on different servers remain distinct. Attachment itself never implicitly creates a replacement workspace or launches a new producer; any remote server start is a separate explicit supported operation.
  4. Handle partial/slow I/O, disconnection, cancellation, transport-child cleanup, bounded queues and compatible reconnect/resync with fresh connection bindings. Preserve retained draft data while invalidating old readiness/input authority; never replay unknown-effect commands, PTY input or draft handoff after network failure. A dropped SSH session or closed GUI does not kill the supervised remote application.
  5. Integrate the required macOS-native-to-Linux-server and Linux-native-to-remote-server paths using 12.12's usable shared foundation and the existing 06.17/06.18 services. Develop this alongside 12.13/12.14; it does not depend on their completed GUI acceptance or on a macOS server port.
  6. **Done when:** installed clients connect to the selected remote Linux server through ordinary SSH controls, operate real content independently, report negotiation/authentication/transport failures and reconnect without duplicate effects or producer launch. Depends on G06/G08/G10/G11, usable 12.12 and existing packaging foundations; 12.09 closes all installed transport assets. Use focused process/transport failure checks, then share actual native/SSH installed evidence at G12.2/G12.4/G12.5.

  7. Exercise [06.73](doc/VIEW-SCALING.md)'s multi-chunk large-view path over SSH with bounded slow/partial delivery and reconnect. Logical extent is independent of an SSH read/write, protocol packet or client assembly budget; reuse valid local/server renderer evidence while checking remote cancellation, current mapping and unaffected parallel clients.
  8. Exercise a healthy slow transfer that makes progress beyond earlier short total assembly TTLs. Ordinary deadline/lease policy must preserve useful continuation or accurately report an explicit caller/resource cancellation; it cannot force endless resnapshot of stable requested state. Reuse [06.73 and complete export](doc/RESOURCE-LIMITS.md#capture-export) service evidence while checking the actual SSH adapter.

### G12 — Retirement acceptance and extended whole-system gate

<a id="todo-g12-1"></a>

- [ ] **G12.1 — Prove the final configuration after bridge removal**


<!-- task: {"requires": ["G06", "G08", "G10", "G11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Execute S-18/S-19 with migration-only adapters absent: hidden multi-screen output, fragmented controls/UTF-8, retained overwritten selections/`gv`, alternate screens, producer resize, resource attributes, partial I/O/deadlines, supported saved fixtures at new widths, ordinary clients, and a loaded native provider plugin.
  3. Assert no replayed effects, duplicate history, shadow engine, or changed native access.
  4. Close all U-records before E-22.
<a id="todo-g12-2"></a>

- [ ] **G12.2 — Verify required installed-product behavior**


<!-- task: {"requires": ["G06", "G08", "G10", "G11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Establish evidence for S-01 through S-14 and S-16 through S-30, the applicable Vim matrix, reused mechanisms, native boundaries, and real application/workflow recovery. Reuse valid component results; run missing installed paths and representative cross-feature cases. Do not run the unchanged tmux suite or repeat all component suites as a prerequisite.
  3. Include both entry clients, same names on different servers, name reuse, annotation lifetime/export, both Prefix routing strategies, fuzzback snapshot/selection behavior, easy-motion motion/grouping behavior, cross-plugin cancellation, dirty-buffer conflicts, and restored profiles.
  4. Any unmet required assertion keeps E-21 open.
  5. Include D-30's full Vim modes, effective review editing, original/raw toggling, ordinary key-plane sequences, protected live/frozen admission and dirty-document recovery in the relevant S-07/S-12/S-18/S-21/S-26/S-27 cases. Reuse valid G08/G10 evidence and run only missing installed intersections.
  6. Establish installed evidence for [12.12–12.15](doc/NATIVE-CLIENTS.md): native AppKit/SwiftUI macOS and GTK4 Linux applications, native text/IME/keyboard/mouse/clipboard/accessibility, independent views and SSH attachment to a selected Linux server. Include 06.55/06.56 shell routing/draft/handoff and 06.57 branching history through ordinary client controls; reuse valid earlier feature evidence and run the missing native/remote intersections.
  7. Reuse valid 06.62/G06 style and cursor evidence and verify the remaining native/platform, editing and durable intersections. Actual macOS/GTK4 drawing, independent rich/limited clients, underline color/shape and cursor focus/restore behavior must match declared capabilities; no stored-field or headless demonstration substitutes for supported visible presentation.


<a id="todo-g12-3"></a>

- [ ] **G12.3 — Verify the installed product under a representative mixed workload**


<!-- task: {"requires": ["G06", "G08", "G10", "G11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Run a short, reproducible integration workload covering sustained real output, independent view churn, large retained-history review, application edits/exits, annotation churn, checkpoint/restart cycles, entry races, and slow clients/writers.
  3. Monitor memory categories, queues, pins, resource/process counts, source/durable records, input latency, and terminal effects.
     - A crash-free run alone is insufficient; compare invariants and budgets throughout.
  4. After all required feature implementation and supported-platform packages exist, execute a trace-based performance campaign through representative interactive product workflows using 12.11's pipeline correlation. Select and record the concrete unresolved risks, workloads, build/settings and scope at that point; attribute remaining latency/work to actual stages, including waits, scheduling, projection and output rather than assuming dispatch dominates. Reuse valid focused results and keep the campaign reproducible and bounded, without arbitrary soak durations or an exhaustive matrix. Fix material findings in 12.11 or the actual owning feature, reopen affected implementation before resuming this gate, and repeat only evidence invalidated by the repair. This accepted post-feature campaign does not move broad performance testing into earlier groups.
  5. Assess performance under [D-39](doc/RESOURCE-LIMITS.md): record the complete requested logical workload, configured quotas, accepted/delivered counts, omitted work and representation/fallback choices. Do not claim throughput or latency improvement from dropped input, missing discovery records, shortened exports, rejected ordinary topology or disabled promised features. Reuse focused boundary evidence; vary finite workload scale only where needed for a concrete remaining performance/correctness question.


<a id="todo-g12-4"></a>

- [ ] **G12.4 — Review reproducibility and scope closure**


<!-- task: {"requires": ["G06", "G08", "G10", "G11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Retention and retirement](doc/UPSTREAM-RETENTION.md); [Acceptance scenarios](doc/SCENARIOS.md); [Roadmap](doc/ROADMAP.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. Reproduce the release-candidate build/run instructions on the declared supported targets, review complete R/E/S/U evidence, and resolve unexplained regressions or invalid limitations.
  3. Archive commands, manifests, reports, logs, and measurement data.
     - **Exit:** required-scope acceptance is evidenced with E-22 closed before E-21; optional E-20 is not a release dependency.
  4. Reproduce the macOS client bundle, GTK4 Linux package and SSH attachment setup on the declared client/remote-server target combinations, recording actual OS/display/input/accessibility and dependency/build identities. Distinguish native client support from server-platform support: the required macOS-to-Linux path is demonstrated without claiming a macOS server port. Reuse unchanged platform/packaging evidence from 12.12–12.15 and 12.09.
  5. Record actual normal/custom editing build capabilities separately: included engines, configuration source, live configuration/rebinding, runtime switching and plugin-loading mode. Reproduce the normal all-three/runtime-config/switching distribution and the focused orthogonal variants from G08/G11, with server-enforced command availability and accurate missing-engine/rebuild diagnostics. Reuse valid artifacts/results; no exhaustive combinatorial build matrix is required. Include startup mixed-engine context overrides in the switch-disabled variant and verify live selection/config reload cannot bypass the server's restriction.

<a id="todo-g12-5"></a>

- [ ] **G12.5 — Accept the installed multiplexer from an empty user environment**


<!-- task: {"requires": ["G06", "G08", "G10", "G11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Delivery contract](doc/RUNTIME-AND-COMMANDS.md#delivery); [Requirements](doc/REQUIREMENTS.md); [Acceptance scenarios](doc/SCENARIOS.md); [E-21](doc/EPICS.md#e-21).
  2. Install the release artifact into a clean environment, then perform the full first-use path: configure, explicitly start/create, launch shell/application content, use all normal container/view command families, both Prefix strategies, second-client entry, review/search/jumps, copy/export/paste, private switchers/buffer lists with independent sizing, concurrent session subscriptions, per-view selected windows/zooms/layouts/flows, opt-in private buffers and single-buffer publication, detach/reconnect, save/restore, and stop.
  3. Instantiate and recover the required workflow, inspect/update configuration, exercise module/build mismatch diagnostics, and verify all required first-party assets and ordinary interfaces are present without a checkout or local-dotfiles dependency. Accept the source-derived installed binding defaults, help and user overrides, including `PREFIX+s`/`PREFIX+S`, reusing valid G06 source-inventory and routing evidence and running only missing installed intersections.
  4. Run the capability ledger and extended mixed workload on every declared supported initial platform, including interrupted transport/client/server/process paths and changed terminal capabilities; use only product entrypoints for setup and operation.
  5. **Done when:** every required capability is implemented, reachable, documented, and verified in the installed product; model/extraction demonstrations remain supporting evidence rather than substitutes. This gate requires all earlier required gates plus 12.09–12.15; optional JIT remains separate.

  6. Include structured status/collapse/tree use, branching structural undo with bounded orphan grace, every accepted leaf-sizing policy, compiled configuration/static reachability and Bash/Zsh/fish launch promotion. Verify the declared supported running-job adoption path separately and replace the live installed server with visible bounded pause/reconnect while existing external children retain identity. Reuse valid component evidence and record each actual supported platform boundary.

  7. Use installed 06.50–06.54 interfaces to browse/switch real resources, exercise the declared tmux-style arrangements, independently move/resize/raise floating panes and change supported local/server presentation subscriptions. Reuse valid compatible-render work/retention measurements. Kill the main server without cleanup, delay compatible restart and reattach to the same external applications through 09.29–09.31, verifying coherent output/parser state, accounted input, owner exclusivity, pressure and visible recovery. Reuse valid G06/G09 cases on unchanged supported artifacts; no full redundant campaign is required.
  8. Accept 08.32–08.36 and 10.21 through shipped controls: enter/leave the right mode, edit without changing raw output, toggle raw/effective text, preserve independent navigation and explicit edit sharing, map complete key sequences, retain every admitted piece under pressure, and restore dirty edits/undo/source closure. Verify both raw/edited exports and no implicit file writes or producer input; reuse applicable G08/G10 results.
  9. Install and use the macOS AppKit/SwiftUI and Linux GTK4 applications with their native input/accessibility/window lifecycle, shared rendering and ordinary controls. Attach the macOS client to a selected Linux server over SSH, verify the Linux remote path, then exercise interrupted transport, reconnect and simultaneous independent clients without duplicated input or producer lifecycle changes. Include shell classification/drafts/unsubmitted handoff and visit-tree navigation/deletion/pruning/persistence through shipped controls. Reuse focused platform and G06/G09/G10 evidence, and record supported client/server combinations separately.
  10. Through shipped terminal/native/semantic controls with Vim selected, use the full modal pending-command and Plymux command-prompt editors initially in Insert, then Normal and other applicable modes, while keeping each target's text/cursor/undo separate. Verify same-pane views maintain distinct manual/default active behavior, new-process resets apply even under review/prompt masking, and exit restores current behavior without recomputation. Reuse G06/G08 evidence and verify only missing installed client intersections; no mode switch implicitly submits, hands off or flushes draft text.
  11. Accept 08.37–08.41 through installed terminal/native/semantic clients: inherited default engine across Plymux text editors, explicit context-kind/instance overrides, mappings shared per engine, complete Vim/Emacs/nano behavior, rich native/expression bindings and eligible context-action precedence. Change defaults while preserving overrides, select/clear addressed overrides, and switch affected contexts atomically without losing documents/undo/raw data, replaying pending input, canceling unaffected editors or changing shell behavior. Verify normal runtime configuration/switching and declared custom boundaries, including startup mixed-engine/switch-disabled configurations and remote authoritative-server rejection of runtime bypasses. Reuse valid G08/G10/G11 evidence and run only missing final intersections.
  12. Accept [06.73](doc/VIEW-SCALING.md)'s scalable views through installed terminal, semantic and native clients, including the remote native path: large dense requested coverage and sparse distant regions progress through small bounded work/transport chunks without increasing a compiled size limit. Reuse valid G06 cases and verify missing native/SSH intersections, actual resource-exhaustion recovery and current input/cursor authority; recovery from an arbitrary size ceiling alone is not completion.


<a id="todo-g12-6"></a>

- [ ] **G12.6 — Delivery completion: the complete required Plymux product**


<!-- task: {"requires": ["G06", "G08", "G10", "G11"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Complete product delivery](doc/RUNTIME-AND-COMMANDS.md#delivery); [Requirements](doc/REQUIREMENTS.md); [Acceptance scenarios](doc/SCENARIOS.md); [Retention and retirement](doc/UPSTREAM-RETENTION.md); [E-22](doc/EPICS.md#e-22); [E-21](doc/EPICS.md#e-21).
  2. **Delivered result:** Plymux is usable installed software implementing the entire required backlog on its declared supported targets, with coherent runtime/SDK/assets, preserved justified tmux mechanisms, completed migration, documentation, and reproducible acceptance evidence.
  3. The final installed workflow covers ordinary multiplexer use, recursive independent client views and private UI/buffers, both Prefix strategies, real cooperative applications, full applicable Vim/fuzzback/easy-motion, durable recovery and dirty editors, reusable templates, external extensions, and orderly shutdown. Every required capability-ledger row reaches a production handler through its ordinary interfaces.
  4. All required Groups 01–11 have passed their delivery gates, explicitly including full G06 after 06.48; 12.01–12.15 and G12.1–G12.5 establish the final recorded build after bridge retirement. Close E-22 before E-21, preserve source/license and performance evidence, and leave no missing required feature disguised as a limitation or future follow-up.
  5. **Close when:** the final build and installed artifacts satisfy the complete required scope, with all applicable failures resolved and prior evidence valid or replaced. Record the delivery verdict and reproducible install/use commands; this gate does not itself authorize publication or pushing. Optional JIT is excluded from required completion.

  6. Required delivery includes D-29's concrete interfaces, reusable client presentation and bounded compatible render reuse, plus supervised external process continuity across same-boot main-server crashes. All 06.50–06.54 and 09.29–09.31 implementation and owning gate evidence must be complete. Optional rendering placement/transport mechanisms do not become missing release requirements.
  7. D-31 required delivery includes 06.55–06.57 contextual shell input, recoverable pending drafts with verified unsubmitted handoff and per-context branching navigation history, plus 12.12–12.15's shared native-client foundation, AppKit/SwiftUI macOS and GTK4 Linux applications, and SSH remote attachment. Ship these near the end of required Groups 01–12 with actual installed evidence; optional Group 13 remains unrelated and no macOS server port is implied.
  8. Required D-32/D-34 completion includes 08.37–08.41 and their owning G08/G10/G11/G12 evidence. The normal product ships all three complete first-party editing engines, an inherited default engine plus explicit context-kind/instance overrides and shared per-engine rich mappings, runtime configuration and safe switching of affected contexts; supported custom compiled/static variants accurately declare omissions. Optional switch/mutator build flags do not make the required normal-distribution implementation or complete Vim semantics optional, and no interpreted editor language or Group 13 JIT is implied.
  9. D-35 required delivery includes 06.58–06.61 and the installed 11.17 daemon example with their owning G06/G07/G11 evidence. Reuse valid installed checks for source-derived default status/palettes, every applicable workspace depth, all three theme policies, scoped metadata and nonvisual connection reuse; the normal default remains independently usable without Git or its daemon.
  10. D-36 required completion includes 06.62 and its owned later theme, editor, persistence, SDK and native-client integrations: complete supported text attributes/underline styles/color and configurable cursors survive the semantic path, client-local fallback and actual rendering with correct focused-context ownership and lifecycle cleanup. Reuse valid evidence rather than adding a separate broad acceptance campaign.
  11. D-37 final required delivery closes the source-complete tmux user-feature crosswalk through implemented native equivalents and recorded accepted departures, including 06.63–06.71 and their later engine/durable/SDK/native consumers. Every capability has an actual owner and installed evidence; a larger feature list or successful parser/component audit is not proof of complete user-feature parity.


## 13 — Optional native JIT authoring track

**Scope:** desired R-05, E-20, S-15; Q-12. Begin only after the native contract and representative SDK examples work. This track does not delay or substitute for required ahead-of-time native plugins.

<a id="todo-13-01"></a>

- [ ] **13.01 — Evaluate actual runtime compiler/frontends**


<!-- task: {"requires": ["G02", "02.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [Open policy decisions](doc/OPEN-QUESTIONS.md); [E-20](doc/EPICS.md#e-20).
  2. Compare candidates against the supported Rust native types/build contract, authoring benefit, diagnostics, type/borrow-checking claims, compile latency, memory, and runtime cost.
  3. If considering another interactive language, state its access/safety tier explicitly.
  4. A compiler using LLVM, an on-demand AOT build, and a compilation cache are not themselves an implemented JIT.

<a id="todo-13-02"></a>

- [ ] **13.02 — Build equivalent AOT and JIT native examples**


<!-- task: {"requires": ["G02", "13.01", "02.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [Open policy decisions](doc/OPEN-QUESTIONS.md); [E-20](doc/EPICS.md#e-20).
  2. If pursuing a candidate, exercise the same real structures, direct field loads/stores, scoped access, batched callbacks, and explicit publication as ordinary AOT plugins.
  3. Measure cold/warm compilation and runtime costs with identical workloads.
  4. Keep layout/type identity and unsafe boundary assumptions explicit; do not replace the native tier with an RPC or proxy demonstration.

<a id="todo-13-03"></a>

- [ ] **13.03 — Implement code lifetime separately from recompilation**


<!-- task: {"requires": ["G02", "13.02"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [Open policy decisions](doc/OPEN-QUESTIONS.md); [E-20](doc/EPICS.md#e-20).
  2. Track callbacks, values/destructors, and pending work referencing generated code; retain old code while it is live.
  3. Define install/replacement behavior and failure cleanup without promising arbitrary hot reload.
  4. Compiling a new artifact must not invalidate existing references or unload still-registered callbacks.

<a id="todo-13-04"></a>

- [ ] **13.04 — Record an evidence-backed adopt/defer outcome**


<!-- task: {"requires": ["G02", "13.01", "13.02", "13.03"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [Open policy decisions](doc/OPEN-QUESTIONS.md); [E-20](doc/EPICS.md#e-20).
  2. Resolve Q-12 with measured authoring examples and remaining limitations.
  3. If adopted, complete the chosen real JIT path and maintain AOT support.
  4. If deferred, label the feature deferred/desired and retain E-20's unimplemented status; evaluation alone does not close implementation or pass S-15.

### G13 — Optional native semantics and code-lifetime gate

<a id="todo-g13-1"></a>

- [ ] **G13.1 — Verify S-15 on an adopted implementation**


<!-- task: {"requires": ["G02", "02.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [Open policy decisions](doc/OPEN-QUESTIONS.md); [E-20](doc/EPICS.md#e-20).
  2. Compare AOT/JIT observable state and publication with the same workload; recompile while old callbacks/data remain live and exercise errors and shutdown.
  3. Run a short, reproducible integration workload covering compilation/dispatch/lifetime and publish costs and supported reload behavior.
  4. If JIT is deferred, leave this gate unpassed and record the decision without affecting G12.

<a id="todo-g13-2"></a>

- [ ] **G13.2 — Delivery completion: adopted JIT authoring with native semantics**


<!-- task: {"requires": ["G02", "02.12"], "after": [], "priority": 100, "unit": null} -->
  1. **References:** [Native plugins](doc/NATIVE-PLUGINS.md); [Rust contract](doc/LANGUAGE-DECISION.md); [Q-12](doc/OPEN-QUESTIONS.md#q-12); [E-20](doc/EPICS.md#e-20).
  2. **Delivered result if adopted:** an external author can compile and execute a real runtime-generated plugin with the documented native access tier, direct-state/publication behavior equivalent to the AOT example, useful diagnostics, and measured authoring/runtime costs.
  3. The executable path covers generated callbacks, retained values/destructors, pending work, compilation failure, replacement where supported, and shutdown while keeping older code valid for its live users. State unsupported replacement behavior explicitly. Ordinary AOT plugins remain supported through the same native contracts.
  4. **Close when adopted:** 13.01–13.04 and G13.1 evidence the actual JIT path and its supported installation/authoring instructions. An on-demand AOT build or evaluation report alone cannot establish this delivery.
  5. **If deferred:** record the measured decision under Q-12 and leave this delivery gate and unimplemented E-20 scope open/desired. Optional deferral never blocks G12.6 or implies S-15 passed.

## Requirement and epic delivery index

This index identifies task ownership and evidence locations, not completion. Every required row also participates in G12. E-23's core contract is available before Vim/persistence integration, while its full cross-feature evidence arrives through G08/G09/G10/G12. E-24 live entry works before persistence; restored/template entry closes with G09/G10/G11/G12.

| Requirement | Primary work and evidence | Epic coverage |
| --- | --- | --- |
| R-01 — Reuse terminal expertise/tests | 01, 04, 05, 06, 09/10, G12 | E-01/E-05/E-06/E-08/E-10/E-14/E-15/E-19/E-21/E-22 |
| R-02 — Plugin-first dogfooding | 02, 03, 06, 11, G12 | E-03/E-10/E-19/E-21/E-22/E-23 |
| R-03 — Native direct access | 02, 05.11, 06.10, 11.07–11.09 | E-03/E-04/E-19/E-23; optional E-20 |
| R-04 — Optional ergonomic mutations | 02.06–02.09, 03.04, 07.06, G11 | E-04/E-19/E-23 |
| R-05 — Desired JIT | 13, optional G13 | E-20 |
| R-06 — Actual containment | 01, 03, 06, 10.01–10.03, G12 | E-02/E-07/E-11/E-24 |
| R-07 — Identity-preserving moves | 03.04–03.06, 06.11, 07.05–07.06 | E-11/E-12/E-24 |
| R-08 — Recursive multiple views | 01, 03, 05–07, G12 | E-02/E-06/E-07/E-09/E-10/E-23/E-24 |
| R-09 — Per-view geometry | 03, 05, 06.51–06.54, 07.01–07.03, 09/10, G12 | E-06/E-07/E-08/E-09/E-14/E-15/E-22/E-23 |
| R-10 — Theme cascades | 07.04–07.08, G07, G11 | E-12/E-24 |
| R-11 — Ordinary client parity | 06, 11.08, 12.12–12.15, G12 | E-10/E-19/E-21/E-22/E-23/E-24 |
| R-12 — Every applicable Vim feature | 08.01–08.41, 06.31/06.33, 10.21, G08/G10/G12 | E-13 |
| R-13 — Streaming/reflow selections | 05.02–05.05/05.15, 08.33/08.35/08.36 and other 08 owners, 09.19/10.21, G12 | E-06/E-08/E-13/E-14/E-15/E-22 |
| R-14 — Continuous persistence | 02.09, 05.03/05.12, 09, G10/G12 | E-06/E-08/E-14/E-15/E-19/E-22 |
| R-15 — Subtree save/reload | 09, 10.01–10.05/10.13, G10 | E-06/E-08/E-14/E-15/E-22 |
| R-16 — Histories/active-command recovery | 05, 06.55–06.57, 09.07–09.08/09.23, 10, 11 | E-06/E-14/E-15/E-18 |
| R-17 — Cooperative temporary saves | 10.06–10.09, G10/G11 | E-16 |
| R-18 — Unsaved editor restoration | 10.10–10.12, G10/G11 | E-17 |
| R-19 — Debugging workflow templates | 11.01–11.06, G11 | E-18/E-19 |
| R-20 — Rust engine/SDK | 01.02/01.08, 02, 04.09, 11, G12 | E-02/E-03/E-05/E-10/E-19/E-21/E-22 |
| R-21 — Scoped real-state contexts | 01.08, 02, 03, 06.53, 09.02–09.03, 11 | E-02/E-03/E-04/E-07/E-10/E-14/E-19/E-21/E-22/E-23 |
| R-22 — Retention and bridge retirement | 01.05, 04, 05.01/05.12, 10.05, 12 | E-01/E-05/E-06/E-08/E-10/E-13/E-14/E-15/E-19/E-21/E-22 |
| R-23 — Inline and overlay virtual text | 01.09, 03.07, 05.09–05.12, 06–10, G12 | E-02/E-04/E-06/E-07/E-10/E-12/E-13/E-14/E-15/E-19/E-21/E-22/E-23 |
| R-24 — Named workspace entry | 03.06, 06.08–06.11, 07–11, G12 | E-02/E-10/E-11/E-12/E-14/E-15/E-18/E-19/E-21/E-22/E-24 |
| R-25 — Workspace-aware Prefix targeting | 03.10–03.12, 06.13–06.15, G03.4/G06.4/G08/G10/G12 | E-25 and foundational/client/Vim/persistence/SDK/retirement integrations |
| R-26 — First-party fuzzback | 08.11–08.14, G08.4/G08.5/G10/G11/G12 | E-26; public text/interaction/annotation/Prefix services |
| R-27 — First-party easy-motion | 08.15–08.17, G08.5/G10/G11/G12 | E-27; public text/interaction/annotation/Prefix services |
| R-28 — Client-local interactive surfaces | 03.21, 06.35–06.38, 09.23, G06.7/G09.5/G12 | E-02/E-04/E-07/E-10/E-11/E-12/E-14/E-15/E-19/E-21/E-22/E-25/E-28 |
| R-29 — Concurrent multi-session subscriptions | 03.21, 06.34, 06.38, 06.53, 09.23, G06.7/G09.5/G12 | E-02/E-04/E-07/E-10/E-11/E-14/E-19/E-21/E-22/E-29 |
| R-30 — Private buffers and individual common publication | 03.21, 06.39/06.40, 09.24, G06.8/G09.5/G12 | E-02/E-04/E-10/E-13/E-14/E-15/E-19/E-21/E-22/E-28/E-30 |

The added application/runtime work stays within these existing families: 06.41/06.46 and 07.12 extend R-02/R-03/R-08/R-09/R-20/R-21 through E-03/E-09/E-19; 06.42–06.44 extend R-08/R-09/R-10/R-11/R-23/R-28 through E-07/E-10/E-12/E-23/E-28; 05.07 preserves R-09's leaf-local compatibility boundary; 05.18/06.45 extend R-06/R-07 through E-11; 06.47/06.48 and 09.25–09.27 extend ordinary lifecycle/continuity delivery through E-03/E-08/E-10/E-14/E-19. 09.28 adds ordinary persisted structural history under R-14/E-14. D-29 additionally maps 06.50–06.54 to R-06/R-08/R-09/R-11/R-21/R-29 through the content/layout/client/SDK epics and 09.29–09.31 to R-14 and ordinary runtime/client continuity. D-31 maps 06.55/06.56 contextual input and pending drafts to R-11/R-16/R-28, 06.57 visit history and its durable consumers to R-07/R-08/R-14/R-16/R-28, and 12.12–12.15 native/SSH clients to R-08/R-09/R-11/R-20/R-28/R-29 through their existing ordinary-client/runtime/persistence/SDK and delivery epics. D-32/D-34 extend the existing interaction/SDK/configuration families through 08.37–08.41: neutral shared editing contexts, required first-party Emacs/nano alongside full Vim, inherited engine defaults with explicit kind/instance overrides, rich mappings shared per engine, compiled/runtime profiles and independently selectable runtime switching of affected contexts. Persistence and final normal/custom build evidence remain in the existing Group 09–12 consumers. D-35 extends the existing configuration/theme/status and client/SDK families through 06.58–06.61 and 11.17: scoped entity metadata, retained nonvisual connections, source-derived default presentation and three theme policies, plus the external Git-status daemon example. Its declared durable contributions remain in Groups 09/10. D-36 extends the existing terminal/client/style and interaction families through 06.62, with semantic text/cursor preservation and actual rendering integrated by the existing Group 07–12 consumers. D-37 adds 06.63 complete copy/paste buffer management, 06.64 source-based user-feature closure and 06.65–06.71 concrete upstream workflow owners within the existing runtime/client/theme/ownership/interaction/persistence/SDK families. This mapping introduces no new requirement or epic IDs and makes no implementation claim.

## Acceptance scenario evidence index

Read exact assertions in [SCENARIOS.md](doc/SCENARIOS.md). Earlier gates may cover only the explicitly identified synthetic/live portions; final required scenario closure is G12.

| Scenario | Owning evidence gates |
| --- | --- |
| S-01 — Actual interior home | 01.06–01.10 model; G03 integration; G06/G12 real resources and reconnect |
| S-02 — Different recursive layouts/flow | G03 synthetic; G05/G06 real text; G06.5/G06.7 tiled/floating layouts; G07 real application; G12 |
| S-03 — Repeated target in one client | 01.06–01.10 model; G03 integration; G06 public clients; G12 |
| S-04 — Live move with views/themes | G03/G06 moves/publication; G06.5/G06.7 visit history and deletion contraction; G07 themes; G12 |
| S-05 — Two theme cascades | G07/G12 |
| S-06 — Honest provider capabilities | G04/G05 legacy semantics; G07 real cooperative path; G12 |
| S-07 — Stable Vim selection | G05 existing anchors; G08 full modes/edit-documents/raw-effective/retention; G10.1/G10.4/G10.5 dirty recovery; G12 final |
| S-08 — Native mutation publication | G02 dynamic plugin; G09 persistence; G11/G12 parity |
| S-09 — Persistence without views | G05 early observer; G09/G10 durable state; G09.2/G09.4 surviving-owner crash recovery; G12 |
| S-10 — Dirty Neovim buffers | G10/G11/G12 |
| S-11 — Reusable debugging template | G11/G12 |
| S-12 — Ordinary non-TUI client | G06.2/G06.3/G06.5 resource discovery, local rendering and stream changes; G06.5/G06.6 contextual shell input/drafts; G11 complete plugin commands; G12.2/G12.4/G12.5 native macOS/Linux and SSH clients |
| S-13 — Compatibility/performance | 01.01–01.05 reference evidence; G04/G05/G06/G09 feature costs; G12 |
| S-14 — Subtree ownership/reference export | 01.06–01.10 model; G03 integration; G10/G11 real packages/assets; G12 |
| S-15 — Desired JIT native semantics | Optional G13; never part of required G12 closure |
| S-16 — Useful scoped borrowing | 01.06–01.10 model; G02 dynamic plugin; G09 snapshots; G11/G12 |
| S-17 — Loader/C safety contracts | G02 loader; G04 C seam; G11/G12 final types/lifetimes |
| S-18 — Canonical storage cutover | G05 source/producer authority; G10 migrations/`gv`; G12 bridges absent |
| S-19 — Mechanisms without old engine | G04 headless extraction; G06 clients; G11 SDK; G12 all U-records |
| S-20 — Inline shift and overlay invariants | G03 synthetic; G05/G06 real source/client; G07 styles; G12 |
| S-21 — Annotation interaction/lifecycle/durability | G07 live contract; G08 Vim; G09/G10 restore/clone; G12 |
| S-22 — Named interior entry | G03 selector model; G06 clients; G07 themes; G12 |
| S-23 — Lookup/identity/restore failures | G06/G07 live; G09/G10 restore; G11 template; G12 |
| S-24 — Distinct Prefixes by workspace level | G03.4 model; G06.4 clients; G08 plugin modes; G10/G12 restore and final routing |
| S-25 — One Prefix with focused-chain up/down | G03.4 model; G06.4 input/dispatch; G08/G10/G12 conflicts/lifecycle |
| S-26 — Fuzzback snapshot search and selection | G08.4/G08.5 real source, finder, cancellation; G10/G12 transient-state exclusion |
| S-27 — Easy-motion hints, motions, and selection | G08.5 full motion/grouping matrix; G10/G12 lifecycle and source preservation |
| S-28 — Private UI and independent surface geometry | G03 native identity; G06.7 live clients/visit histories; G09.5/G10.5 history recovery; G12 native platform surfaces and final delivery |
| S-29 — One connection, several sessions, independent window choices | G06.2/G06.7 runtime delivery changes and window/zoom/tiled/floating layout/flow; G09.5 preferences; G12 final |
| S-30 — Private buffers individually made common | G06.8 live ownership/publication; G08 registers; G09.5/G10 recovery; G12 final |

## Open decision deadlines

Each decision task records the chosen approach, materially relevant alternatives, source/experiment evidence, and supported limitations, then updates the existing Q/D records as appropriate. These are implementation decisions to resolve during work, not unanswered questions that block writing this TODO. Owner-approved requirements remain intact.

| Question | Resolve through | Latest required point |
| --- | --- | --- |
| Q-01 — Repository/upstream/platform baseline | 01.01–01.04 | Completed Group 01 evidence; confirm host targets before G02 |
| Q-02 — Rust/native linkage and loader | 01.02/01.08, 02, 04.09 | G02 native proof; C evidence G04; ergonomics G11 |
| Q-03 — Blueprint/local layout reconciliation | 03.02/03.04; 06.51/06.52 concrete tiled/floating controls | G03 existing model; G06 new installed layouts |
| Q-04 — References/profile lifetime/export | 03.05, 06.07, 10.01–10.04 | G03 live contract; G10 durable closure |
| Q-05 — Producer sizing/region classification, defaults and eligibility | 05.06–05.08 | Implement configurable dimension-wise/area-based comparison plus other ordinary policies; resolve defaults/eligibility before G05 |
| Q-06 — Real application views and native/external distinctions | 05.13, 06.41, 07.01–07.03/07.12 | Start in 05/06; resolve by G07 |
| Q-07 — Vim reference/core/provider scope | 05.13, 08.01–08.03, 08.32–08.36 | D-30 behavior accepted; engine/provider mechanics before commitment, full live matrix G08 and durable 10.21/G10/G12 |
| Q-08 — Durability/retention/saved views | 05.04, 09, 10.01–10.05 | G09 policy/crash evidence; G10 round trips |
| Q-09 — Participant boundaries/Neovim support | 10.06–10.12 | G10 |
| Q-10 — Theme selectors/overrides | 07.04–07.06 | G07 |
| Q-11 — Template/readiness/resume policy | 09.08, 11.01–11.06 | G11 |
| Q-12 — Desired JIT frontend/reload | 13 | Optional adopt/defer record; G13 only if adopted |
| Q-13 — Retained subsets/storage cutover | 01.05, 04, 05.01/05.12, 10.05, 12.01–12.03 | Initial 01.05/G04; storage authority G05; final G12.1 |
| Q-14 — Annotation placement/mapping/lifecycle | 03.07, 05.09–05.12, 07.07, 08/09/10 | Core G05/G07; interaction/durability G08/G10 |
| Q-15 — Entry grammar/lookup/profile/restore | 03.06, 06.08–06.11, 09.10, 10.13, 11 | Live G06/G07; restored/template G10/G11 |
| Q-16 — Prefix target/depth/keys/mode policy | 03.10–03.12, 06.13–06.15, 08, 10.13 | Model G03.4; live routing G06.4; plugin/restore G08/G10 |
| Q-17 — Fuzzback/easy-motion native adaptation | 08.11–08.17 | Reference inventory/spikes in 05/06; final behavior and lifecycle G08.4/G08.5 |

The wire encoding/transport, concrete crate boundaries, and initial scheduler policy also need explicit implementation decisions (02.01/02.03/06.01); the docs do not freeze them through a separate Q-ID. Do not reopen Rust or the Plymux name as part of those tasks.
| Q-18 — Surface presentation, subscription lifecycle, private-buffer ownership | 03.21, 06.34–06.40, 06.50–06.54, 09.23/09.24 | Live contract before G06; durable owner/rebind/export policy before G09/G10 |

[Plugin applications](doc/PLUGIN-APPLICATIONS.md) requires configurable dimension-wise and area-based sizing plus ordinary policy extension; remaining numeric defaults and eligibility rules belong to 05.07. The persistence plugin owns structural undo-tree serialization/deserialization in 09.28; [live server replacement](doc/LIVE-SERVER-REPLACEMENT.md) requires 09.25–09.27 to reuse that state and preserve history across planned replacement. Bounded visible pause/reconnect with a server-switching indicator is accepted, but the exact connection-transfer mechanism remains an implementation decision. The shell/OS support boundary for already-running jobs must be established in 06.48 before any adoption claim; Bash/Zsh/fish new-launch cooperation is independently required by 06.47.

[Q-19](doc/OPEN-QUESTIONS.md#q-19) assigns remaining application/status/shell API choices to 05.07, 06.41–06.44/06.47/06.48 and Group 07. [Q-20](doc/OPEN-QUESTIONS.md#q-20) assigns grace/history limits, compiled-product choices and transfer/crash-recovery mechanics to 05.18/06.45/06.46 and 09.25–09.31. Select the surviving-owner boundary during early runtime planning, then prove its implementation at G09; same-boot survival, accepted undo serialization and bounded planned reconnect are required. Q-18 also assigns 06.50–06.54's supported delivery transitions, reusable renderer inputs and remaining cache/transport choices before G06; optional transport/placement mechanisms are not prerequisites.

## Upstream retention coverage

All records start with 01.05's pinned inventory and end with 12.03/G12.1's evidence-backed disposition. The exact source subsets come from the pinned audit, not this shorthand table. Preserve any justified C mechanism and replace incompatible representation/policy; no C-file-count target applies.

| Retention record | Main implementation and retirement work |
| --- | --- |
| U-01 | 04.01–04.03/04.09–04.10: incremental parser/context extraction and native lifetime |
| U-02 | 04.02–04.04, 05.01/05.03: semantic actions, explicit producer state, capture before loss |
| U-03 | 04.04, 05.01–05.05/05.12, 10.05, 12.01: screen/history authority and bridge retirement |
| U-04 | 05.02/05.05–05.06/05.09, 08, 10.05: reflow algorithms, source anchors, view projections |
| U-05 | 02.06–02.07, 04.03, 05.03/05.08, 09: batching with separate history/damage/effects |
| U-06 | 04.06, 06.03/06.06, 12.02: output mechanisms versus old scene/render ownership |
| U-07 | 04.06, 06.01/06.06, G12: capabilities/terminal profiles and ordinary-client integration |
| U-08 | 04.07, 06.04/06.06/06.13–06.15: physical input decoding and explicit deadlines |
| U-09 | 04.12, 05.08, 06.04/06.14: application input encoding and scoped provider routing |
| U-10 | 04.08, 05.02/05.05/05.09–05.10, 08.05: Unicode/width and independent mappings |
| U-11 | 04.08, 05.02, 07.04–07.06: attributes/colors, semantic styles, view theme policy |
| U-12 | 04.08, 05.04, 09.05/09.06, 10.05: supported resource/asset identities and lifetime |
| U-13 | 04.05, 05.07–05.08, 09.07–09.08, 11: process/PTY ownership and honest restore |
| U-14 | 02.03/02.06, 04.05/04.07, 06.03, 12.02: event/scheduling ownership and adapter removal |
| U-15 | 01.06–01.09, 03, 06.08–06.11, 07, 09/10, 12.02: replace old object/layout policy |
| U-16 | 04.10, 08.01–08.17, 10.13, 12.01: copy-mode behavior/tests and canonical text readers |
| U-17 | 01.02/01.05, 02, 04.09, 12.02–12.03: utility/build/fatal/allocator assumptions |
| U-18 | 01.03–01.04, 04.10, 08.11/08.15, 12.04/12.07: tests/fuzz/fixtures, provenance, upstream maintenance |
