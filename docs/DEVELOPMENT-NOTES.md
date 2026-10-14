# Development notes and qualification history

These task-by-task updates were moved from the README on 2026-10-14. They retain
implementation scope, reproduction commands, and evidence links from successive
development snapshots. References to later work describe the point at which a
change landed; some have since been superseded. They are historical records,
not the current user guide or a second status database.

For current behavior, use the [command guide](USAGE.md), [native-model guide](NATIVE-MODELS.md),
[planning inspections](PLANNING-INSPECTIONS.md), and [documentation index](README.md).
[TASKS.md](../TASKS.md) owns current work status; [DONE.md](../DONE.md) retains
completion evidence. [CHANGELOG.md](../CHANGELOG.md) records changes by release.
Commands below run from the source root. Historical `verification/` outputs may
be absent from a checkout or source distribution; linked guides retain reproduction
instructions.

## Snapshot status and provenance

This is version **0.20.1**, with one canonical command vocabulary, derived from the
user-supplied Projector/Plymux tracker. See [provenance](PROVENANCE.md).
No license has been selected or added; the project owner has not supplied one.
The package is not represented as licensed open-source software.

**Platform acceptance is still open.** Executed evidence currently covers Linux
x86-64 with Python 3.13.5 and Bash 5.2.37. The minimum Python 3.11 runtime and real
macOS rows have not run here; a configured CI matrix is not a passing result.
Task 07.01 and final release gate G07.1 remain pending. Optional Group 90 is not
part of required acceptance.

## Stale model publication

The task-16.07 development snapshot adds [stale model publication guards](MODEL-STALE-PUBLICATION.md).
Accepted model edits recheck captured configuration, discovery bindings, selected
code and declared dependencies, and user trust immediately before publication.
A changed input conflicts without rerunning provider workers under the writer lock.
Independent edits and existing recovery behavior are preserved. The existing
[version-1 CLI contract](CLI-CONTRACT.md#finalized-model-cli-contract-1606)
and package version 0.20.1 remain unchanged.

## Model CLI acceptance gate

**G16.1** records acceptance of the complete model authoring, inspection,
standalone description, checking, administration and concurrency-safe validation
integration through an [eight-member acceptance crosswalk](MODEL-CLI-ACCEPTANCE.md).
The [gate evidence](../verification/gate-G16.1/README.md) records actual full-suite
and source/fresh-reused-wrapper/sdist-built-wheel execution, failure paths and
preserved regression ownership. This gate changes no runtime behavior or version;
first-party providers and unexecuted platform gates remain separate work.
Live completion is recorded in TASKS and DONE, not inferred from this description.

## Bundled Codex provider

Task **17.01** adds the source-reviewed [Codex grammar contract](PROVIDER-CODEX-GRAMMAR.md),
versioned description schema and executable positive/negative fixtures. It separates
exact requested values from documented API defaults, pins bounded capability knowledge,
and makes unknown-model/alias uncertainty explicit. Task **17.02** implements the
[first-party offline Codex provider](PROVIDER-CODEX.md), including captured
revisioned package data, typed SDK errors, bundled discovery and fresh-worker
conformance checks. The plugin describes requests; it never executes a model,
reads client configuration or credentials, or contacts a service. Task **17.03**
adds [documented examples and complete installation workflows](PROVIDER-CODEX-WORKFLOWS.md)
through source, a fresh/reused wrapper and an isolated sdist-built wheel. Run
`python3 -B scripts/verify_codex_provider.py --output /tmp/qt-codex-evidence`.
The frozen corpus, strict errors, exact raw text and selected/bundled/external
provenance are checked without optional vendor software. **G17.1** records the
[three-member acceptance crosswalk](PROVIDER-CODEX-ACCEPTANCE.md) and
[actual gate qualification](../verification/gate-G17.1/README.md). The catalogue and
journal record completion; unexecuted platform gates and other provider sequences
remain separate. No scheduling change or version bump is introduced.

## Bundled Claude provider

Task **18.02** adds the [first-party offline Claude provider](PROVIDER-CLAUDE.md)
using the public plugin API, bundled discovery and revisioned captured package data.
It implements the [18.01 grammar](PROVIDER-CLAUDE-GRAMMAR.md), preserves exact
raw requests, distinguishes effort and thinking modes, and keeps aliases/defaults
symbolic. Typed specification/configuration errors and structured warnings express
its limited offline validation scope; no Claude client, SDK, account or network is
consulted. Run `python3 -B -S scripts/test.py --pattern 'test_claude_provider*.py'`
for the independent plugin corpus, public conformance and real-worker tests.
Task **18.03** supplies [documented workflows](PROVIDER-CLAUDE-WORKFLOWS.md)
through source, a fresh/reused wrapper and an isolated sdist-built wheel. Run
`python3 -B scripts/test.py --pattern 'test_claude*.py'` for all Claude tests;
this broader command needs the local `requirements-dev.txt` build tools and must
not use `-S`, which hides those tools. The [G18.1 acceptance review](PROVIDER-CLAUDE-ACCEPTANCE.md)
maps all three members to their checks, including the separate current-root
`check --generated` requirement. The catalogue and managing daemon own gate
status; other provider sequences and platform/release gates remain separate.

## Bundled Grok provider

Task **19.01** provides the [Grok grammar contract](PROVIDER-GROK-GRAMMAR.md),
versioned JSON description schema, dated xAI capability review and 276 executable
positive/negative fixtures. It distinguishes Responses from Chat Completions,
reasoning depth from multi-agent effort, and omitted fields from documented
defaults. Unknown names and unresolved aliases remain explicit uncertainty.
Task **19.02** supplies the [first-party offline Grok provider](PROVIDER-GROK.md)
through the public API, bundled discovery and captured revisioned package data.
It preserves exact raw requests, rejects unsupported known surface/effort
combinations, and returns typed errors or deterministic JSON with structured
warnings. No Grok client, vendor SDK, API key, local client settings or network
is used. Run `python3 -B -S scripts/test.py --pattern 'test_grok_provider*.py'`
for direct corpus, public conformance and real-worker checks, and
`python3 -B -S scripts/test.py --pattern test_grok_grammar_contract.py` for the
independent grammar contract. Package-resource checks use
`python3 -B scripts/test.py --pattern test_grok_packaging.py` with the local
development build tools. **19.03** adds [documented examples and installation
workflows](PROVIDER-GROK-WORKFLOWS.md) for source, a fresh/reused wrapper and
an isolated sdist-built wheel.
Run `python3 -B scripts/verify_grok_provider.py --output /tmp/qt-grok-evidence`
for complete command/corpus/provenance receipts, or
`python3 -B scripts/test.py --pattern 'test_grok*.py'` for the focused Grok suite.
These installation checks need the local build tools and must not use `-S`.
The [G19.1 group acceptance crosswalk](PROVIDER-GROK-ACCEPTANCE.md) maps all
three members to their checks, including the separate supplied-root
`check --generated`. The catalogue and managing daemon own gate status; other
provider sequences and platform/release gates remain separate.

## Bundled Kimi provider

Task **20.01** adds the source-reviewed [Kimi grammar contract](PROVIDER-KIMI-GRAMMAR.md),
closed versioned description schema, exact-name/product/surface capability table
and 378 literal positive/negative fixtures. Generation, reasoning effort and
historical-thinking retention are distinct; conflicting documentation, unknown
models and symbolic Code selectors retain visible offline uncertainty. Raw values,
omissions and explicit defaults are never silently rewritten or resolved. The
executable specification is test-only: bundled runtime implementation belongs to
**20.02**, installation workflows to **20.03**, and sequence acceptance to **G20.1**.
No live service, model execution or completed project is claimed.

Task **20.02** supplies the [first-party offline Kimi provider](PROVIDER-KIMI.md)
using the public API, bundled discovery and captured workers. It preserves raw
requests and nested omissions, applies exact model/surface capabilities, and
reports unresolved aliases, documentation conflicts and combinations without
coercion. Run `python3 -B -S scripts/test.py --pattern 'test_kimi_provider*.py'`
for runtime unit/corpus and public conformance coverage. All interpretation is
standard-library-only and requires no Kimi client, SDK, credentials or network.
Task **20.03** adds [documented examples and installation workflows](PROVIDER-KIMI-WORKFLOWS.md)
through copied source, a fresh/reused wrapper and an isolated sdist-built wheel.
Run `python3 -B scripts/verify_kimi_provider.py --output /tmp/qt-kimi-evidence`
for the same strict/non-strict description, task authoring/inspection, configuration,
binding and complete-corpus scenario in all three modes, with exact raw values and
selected/bundled/external provenance checked. Run
`python3 -B scripts/test.py --pattern 'test_kimi*.py'` for the focused Kimi suite;
installation checks need the local build tools and must not use `-S`, which hides
those tools. The [G20.1 group acceptance crosswalk](PROVIDER-KIMI-ACCEPTANCE.md)
maps all three members to their maintained checks and the separate supplied-root
`check --generated`. The catalogue and managing daemon own tracker transitions;
other provider sequences and platform/release acceptance remain separate.

## Bundled DeepSeek provider

Task **21.02** supplies the [first-party offline DeepSeek provider](PROVIDER-DEEPSEEK.md)
through the public API, bundled discovery and captured workers. It implements the
[21.01 grammar](PROVIDER-DEEPSEEK-GRAMMAR.md) using the frozen capability
revision, preserves raw specifications and omitted controls, and rejects typos,
duplicate keys and contradictory thinking/effort intent. Historical model names
and the `ultra` spelling retain their documented uncertainty; interpretation never
resolves live model identity, account access or effective defaults.

Run `python3 -B -S scripts/test.py --pattern 'test_deepseek_provider*.py'` for
the independent 396-case runtime corpus and public worker conformance. The
focused package-data smoke is
`python3 -B scripts/test.py --pattern test_deepseek_packaging.py`; it needs the
local build tools and runs without `-S`. The runtime requires only the standard
library, with no DeepSeek CLI, SDK, credentials or network.

Task **21.03** adds [35 documented examples](PROVIDER-DEEPSEEK.md#documented-examples)
and [installation qualification](PROVIDER-DEEPSEEK.md#reproduce-the-qualification)
through source, a fresh/reused wrapper and an isolated sdist-built wheel. Run
`python3 -B scripts/verify_deepseek_provider.py --output /tmp/qt-deepseek-evidence`
for strict/non-strict description, task authoring/inspection, exact raw values,
configuration failures, selected/bundled/external provenance and the complete
direct/worker corpus in all three modes. Run
`python3 -B scripts/test.py --pattern 'test_deepseek*.py'` for the focused suite;
keep `-S` off installation checks so the local build tools remain available.
The [G21.1 group acceptance crosswalk](PROVIDER-DEEPSEEK-ACCEPTANCE.md)
maps the three members to their maintained checks and the separate supplied-root
`check --generated`. Persisted launch evidence binds source, wrapper and wheel
results to their setup receipts and observed package/interpreter origins.
These are local syntax/capability and packaging checks. Other provider, platform
and release gates retain their own scope, and the managing daemon owns tracker
transitions.

## Reject features with explicit reasons

Task **27.01** adds [public rejection authoring](REJECTED-AUTHORING.md):

```sh
./queuetie disposition idea-alias --to rejected --reason "Not part of this product" --dry-run
./queuetie add --title "Declined proposal" --disposition rejected --reason "No implementation commitment"
./queuetie status --disposition rejected --state pending --state done
```

Rejection preserves the feature and prior history without implementation/gate
obligations or false completion. The preview requires explicitly named selection,
hold, sequence, dependent-commitment and completed-claim reconciliation. Reasons
support bounded UTF-8 inline/file/stdin input and an explicit `--reason-editor`;
failed or stale editor drafts are retained. Exact repeats are read-only and
`--amend-reason` appends history. Native creation/transition recovery keeps one
accepted decision. Public reconsideration remains **27.02** and gate **G27.1**
remains separate. See [recorded qualification](../verification/task-27.01/README.md).

## Capture unplanned work

Task **26.01** adds [native unplanned capture](UNPLANNED-CAPTURE.md) through
`add --disposition unplanned`, with optional rationale and bounded text input.
Captured work keeps its identity, descriptive metadata and review visibility
without delivery/gate obligations or implementation recommendations. Ordinary
creation remains planned. A recoverable native creation decision preserves prior
history; explicit model authoring retains its existing validation policy.
Existing-item commitments, live review and lifecycle preservation are documented
below; rejection authoring is supplied separately by 27.01 above.

## Explicit commitment changes

Task **26.02** adds public [planned/unplanned commitment changes](UNPLANNED-COMMITMENTS.md):

```sh
./queuetie disposition 01.01 --to unplanned --reason "Retain for review" --dry-run
./queuetie disposition 01.01 --to planned --group-only --reason "Fresh commitment" --dry-run
```

Review exact gate, selection, hold, membership and reopen effects before applying.
Fresh planning requires explicit placement; neither old waits nor old positions
are restored. Ordered batches, revision-bound previews and keyed retries use the
shared recoverable planning writer. No planning decision fabricates completion
or invokes a model provider. `plan` remains a read-only forecast, and public
rejection is supplied by 27.01 above; public reconsideration remains separate 27.02 work.

## Live unplanned review

Task **26.03** adds [bounded live review and generated review documents](UNPLANNED-REVIEW.md):

```sh
./queuetie status --review --limit 25 --offset 0
./queuetie status --review --label research --id
./queuetie status idea-alias --history --json
```

Review contains live unplanned identities, not archives or delivery recommendations.
It supports the existing raw metadata filters, defaults to 50 rows, and distinguishes
review-page IDs from the unchanged delivery-only `next --id` and `plan --id` streams.
Configure `[views] review = "REVIEW.md"` for a full reading document grouped by
organization rather than implementation sequence. Overview, TODO and pending views
continue to surface review when the planned queue is empty. Reads and notes do not
plan tasks or load providers; explicit planning or rejection changes membership.

## Unplanned lifecycle preservation

Task **26.04** qualifies [editing, retirement, interchange and recovery](UNPLANNED-LIFECYCLE.md).
Unplanned definitions, literal IDs, aliases, notes, planning decisions and earlier
successful cycles survive ordinary authoring and remove/restore without becoming
delivery work. Full clones retain history; catalogue-only adoption does not invent
it. New removal receipts bind retained state and configured managed inputs, so a
validly rewritten rationale or note conflicts during recovery rather than being
silently adopted. Legacy receipts retain their original guarantees.

## Atomic sequence transfers: public move commands

Task **25.01** specifies [atomic sequence transfers](SEQUENCE-TRANSFERS.md):
explicit source membership and insertion positions, ordered batches, previews,
revision checks, exact retries, gate obligations and named associated actions.
Its [contract fixtures](../tests/fixtures/sequence_transfers/README.md) exercise
move, reorder, attach and detach examples through a test-only proposal model.
They preserve task identity, distinguish numeric groups and parents from
sequence membership, and make invalid or incomplete proposals fail as a whole.

Task **25.02** adds the [internal membership-transfer engine](SEQUENCE-TRANSFER-ENGINE.md):
one validated catalogue generation, bound previews, durable schema-9 receipts,
exact retry/recovery, and preserved unrelated bytes and history.
Task **25.03** adds [complete graph and delivery-claim analysis](SEQUENCE-TRANSFER-GRAPH.md):
typed cycle witnesses, exact gate/completion/selection effects, validated consent
sets and affected-gate revision binding. Task **25.04** adds
[composed publication](SEQUENCE-TRANSFER-COMPOSITION.md): explicit planning,
selection, hold cancellation and native reopen actions under one recoverable
transfer intent, with complete human/JSON previews. Task **25.05** exposes the
[public `move` command and Python API](SEQUENCE-MOVE-CLI.md): exact ordered
IDs/aliases and source positions, explicit destination indexes, bounded JSON
file/stdin requests, revision-bound previews, safe completion, and retained
retry/recovery reports. Task **25.06** adds the connected mixed-state
[end-to-end qualification](SEQUENCE-MOVE-QUALIFICATION.md), including actual
source, wrapper and installed-wheel workflows, competing recovery processes,
complete regression accounting and fresh archive checks. **G25.1** records
[acceptance of the complete sequence-move feature](SEQUENCE-MOVE-ACCEPTANCE.md),
with checked requirement ownership and complete passing regression evidence. The [25.01 record](../verification/task-25.01/README.md) retains the
original contract qualification; current engine evidence is in
[task 25.02](../verification/task-25.02/README.md) and
[task 25.03](../verification/task-25.03/README.md) and
[task 25.04](../verification/task-25.04/README.md). Current qualification outcomes
and reproduction commands are in [task 25.06](../verification/task-25.06/README.md) and
the [G25.1 acceptance record](../verification/gate-G25.1/README.md). Standalone
unplanned/rejected authoring workflows remain owned by sequences 26 and 27.
Existing sequence add/edit/remove operations retain their documented behavior;
separate membership edits are not an atomic cross-sequence transfer.

## Planning dispositions: inspections, transitions and scheduling

Task **24.06** adds [foundation qualification](PLANNING-FOUNDATIONS-QUALIFICATION.md):
a checked contract/fixture map for 24.01–24.05, one integrated mixed-disposition
workflow across source, wrapper and installed wheel, and real publication/reader
process barriers. The map connects concrete test identities to actual passing
full-suite evidence; future authoring syntax remains specification-only.
The [24.06 qualification record](../verification/task-24.06/README.md) retains its
baseline, environment, regression and package checks. Gate **G24.1** records the
[six-member acceptance and regression ownership](PLANNING-FOUNDATIONS-ACCEPTANCE.md)
and [recorded gate qualification](../verification/task-G24.1/README.md). Native task
history records completion of the foundation sequence; later public workflows
and unexecuted platform gates keep their separate owners.

Task **24.05** adds consistent planning inspections, explicit live disposition
counts, and separate review and rejection inventories. Use
`status --disposition unplanned --state pending` for pending live review work and
`status --disposition rejected --state pending` for pending live rejection decisions.
Repeat disposition values for OR; combine them with labels, model providers,
direct parents and existing filters using AND. Full counts precede pagination.
Task, context, tree, sequence, dependency, comparison and history reports retain
planning commitment separately from completion and execution eligibility.
Captured history keeps its own provenance and prior reasons. See the
[inspection guide](PLANNING-INSPECTIONS.md).

Task **24.04** makes execution eligibility and effective delivery scope depend
on planned commitment. Unplanned and rejected tasks stay out of forecasts,
ready lists, strict next/select paths, deferred fallback and implementation
completion suggestions. Optional inclusion, priority and wait expiry cannot
promote them. Gate scope includes planned members, while withdrawal never
completes a gate. Empty implementation output distinguishes retained review and
rejection decisions from successful delivery. See the
[scheduling guide](PLANNING-SCHEDULING.md).

Task **24.03** adds the provider-free Python `transition_tasks` API for all six
planning-disposition changes, explicit reason amendments, detached previews and
recoverable publication. It records structured decision events in state schema 8
and requires exact associated actions for selection, holds, sequence membership,
gate scope and completed claims. Prior reasons and successful completion evidence
remain intact. See the [transition guide](PLANNING-TRANSITIONS.md) for API
examples, revision/retry semantics and the implemented boundaries.

Task **24.02** supplies native `disposition` metadata: exact `planned`, `unplanned`
or `rejected`, with absence meaning planned. Existing schemas remain readable
without automatic upgrades. Entering the transition workflow requires coherent
decision history; it refuses to invent events for legacy hand-edited off-plan
metadata. Effective graph validation keeps dormant relationships and validates
the combined proposed delivery scope across supported state schemas.

Direct unplanned capture and existing-item planned/unplanned commitment commands
are implemented by **26.01–26.02**. Public rejection is supplied by 27.01 above; reconsideration remains
sequence 27. Review and lifecycle preservation are implemented by **26.03–26.04**;
**26.05** adds [connected intake and commitment qualification](UNPLANNED-QUALIFICATION.md),
including paired planned/mixed scheduling, explicit failure and recovery evidence,
and source/launcher/offline-wheel execution. [**G26.1**](UNPLANNED-ACCEPTANCE.md)
accepts these five members with a maintained per-requirement runtime map and a
complete recorded regression run. Only the native gate completion closes
`unplanned-items`; 27.01 rejection authoring and later reconsideration retain separate ownership.
Foundation qualification is owned by **24.06** and acceptance by **G24.1**.
Package version remains **0.20.1**.

## Native model overrides and provider development

The accepted backlog contains **11 sequences and 69 items** (58 implementation
items and 11 acceptance gates) for native model overrides, provider validation,
and bundled **codex, claude, grok, kimi and deepseek** plugins. All five are present
in `src/queuetie/provider_plugins/`, with declared, revisioned resources. Every
actual provider discovery includes that directory in the running package, not
CWD or a project substitute; ordinary raw tracking does not perform discovery.
Task 13.01 delivers the normative [format contract](MODEL-OVERRIDES.md),
[executor boundary](MODEL-EXECUTOR-CONTRACT.md), and reusable executable
contract fixtures. See the [implementation plan](MODEL-OVERRIDES-PLAN.md)
and [live catalogue](../TASKS.md) for progress.

Task **14.08** adds [integrated runtime fault qualification](PROVIDER-RUNTIME-QUALIFICATION.md):
one 26-condition hostile corpus exercises actual resolution, provider-free CLI
paths, bounded reuse, clean streams and process teardown under source, a fresh
wrapper and an isolated sdist-built wheel. Reproduce with
`python3 -B scripts/verify_provider_runtime.py --output /tmp/qt-runtime-evidence`.
This qualifies the current runtime; it does not enable automatic task validation.

Task **15.08** adds [five-mode bundled-discovery qualification](PROVIDER-DISCOVERY-QUALIFICATION.md):
one audited public workflow exercises source, relocated source, actual editable
installation, sdist-built wheel and fresh/reused wrapper. Broken test providers
are packaged only in disposable copies; native configuration cannot hide bundled
candidates, and metadata inspection never loads them. Reproduce with
`python3 -B scripts/verify_provider_discovery.py --output /tmp/qt-discovery-evidence`.

Task **15.07** adds [public provider administration](PROVIDER-ADMINISTRATION.md):
`providers list`, `show`, `check`, `approve` and `revoke`. Metadata views do not
read provider source or import code; loaded inspection and explicit conformance
corpora use fresh authorized workers. Approval requires a reviewed fingerprint;
revocation can address stored keys after code disappears. These operations never
change tracker data or automatically validate task overrides.

Task **14.06** adds [explicit invocation-local provider reuse](PROVIDER-INVOCATIONS.md):
identical deterministic requests can share an approved interpretation while
metadata, artifacts, configuration and grants are rechecked. Bounded LRU storage,
detached results and late-change rejection prevent reuse from becoming authority.
Ordinary resolver calls and tracker commands retain their existing behavior.

Task **14.05** adds [explicit lazy provider resolution](PROVIDER-RESOLUTION.md):
requested-candidate selection, independent artifact authorization, bounded workers,
detached host provenance and typed non-fallback failures in one callable service.
No override/inspection/skip paths perform provider work. Native configuration,
source and approval generations are checked around execution; ordinary tracker
commands without an explicit model request remain provider-free. Task 16.01 now
wires authoring policies; task 16.02 adds explicit task-report resolution.
Raw inspection without `--resolve-model` remains provider-free.

Task **15.06** adds [native layered provider configuration](PROVIDER-CONFIGURATION.md):
project and user TOML, explicit invocation overrides, provider-isolated settings,
user-bounded execution policy, deterministic fingerprints and captured-file change
checks. Config does not grant trust or load plugins. Provider administration is now available through 15.07;
authoring validation is wired by 16.01. Raw overrides still work without a
validator under `auto`, or without any attempt under explicit `skip`.

Task **15.04** adds a [deterministic provider registry](PROVIDER-REGISTRY.md):
explicit provider-to-candidate bindings, typed ambiguity/stale-binding failures,
visible bundled/file/installed origins and no silent external replacement.
Selection consumes captured discovery and host authorization assertions; it never
grants trust, reads provider source or starts workers. The
provider administration adapters are implemented by 15.07. Native configuration is now
implemented by 15.06; persisted trust is implemented by 15.05.

This development snapshot supports strict native `model_override`
storage and [whole-pair authoring](MODEL-AUTHORING.md) through add/edit,
explicit batch sets, description-editor composition and no-write previews.
Use `--model-provider` with `--model-spec` or `--model-spec-file` (stdin `-`), or
`--clear-model` to remove the pair. File/stdin text is captured once with a
16,384-byte UTF-8 bound and no newline/BOM/whitespace normalization.
Structural checks require no provider plugin. Task 13.04 adds
[lifecycle and recovery qualification](MODEL-LIFECYCLE.md): exact historical
requests survive completion/reopening and retirement/restoration, with archived
metadata bound to both removal-receipt catalogue identities. Task 13.05 adds
[raw model inspection](MODEL-INSPECTION.md): detached pair-or-null reports,
provider/presence filters, exact semantic deltas and safely escaped generated
views. Task 13.06 adds [joint-unit summaries](MODEL-UNITS.md) with every
live member's exact request, including completed members. Conflicting requests
do not change scheduling or selection. Task 13.07 adds
[model publication guards](MODEL-PUBLICATION.md): slow-input alias/field
revisions and an unlocked pre-publication hook with fresh generation validation.
Independent edits survive; stale model requests conflict rather than overwrite.
Task 13.08 adds [integrated model qualification](MODEL-QUALIFICATION.md):
one guarded public workflow across copied source, fresh wrapper and an isolated
sdist-built wheel, with preserved regression ownership and recorded commands.
**G13.1** accepts this native scope with an explicit
[acceptance crosswalk](MODEL-ACCEPTANCE.md), fresh three-mode qualification
and whole-suite evidence. Provider validation and strict executor checks were outside that gate
and have their own G16.1 evidence. All five first-party implementations now ship;
their grammar, workflow and cross-provider tests have separate ownership. The package version
stays **0.20.1** pending release qualification; the original 0.20.1 release does
not support these fields or flags. See [gate qualification](../verification/gate-G13.1/README.md)
for delivered scope and actual results; prior evidence retains its original scope.

**G14.1** accepts the completed callable provider runtime and conformance scope
through an explicit [acceptance crosswalk](PROVIDER-RUNTIME-ACCEPTANCE.md).
The gate records full-suite results, actual source/wrapper/installed fault checks,
regression ownership and containment/platform limitations. Automatic task-model
validation has separate G16.1 evidence; first-party implementations and workflows
retain their own coverage in the model crosswalk rather than inheriting this gate.
See [gate evidence](../verification/gate-G14.1/README.md).

**G15.1** accepts the implemented discovery, bindings, trust, native configuration
and administration scope using [the acceptance crosswalk](PROVIDER-DISCOVERY-ACCEPTANCE.md).
See [current gate evidence](../verification/gate-G15.1/README.md).

The [planning lifecycle backlog](PLANNING-LIFECYCLE-PLAN.md) introduced **four
sequences and 26 total items** (22 implementation tasks and four gates) for shared
planning-state foundations, atomic sequence moves, unplanned review and reversible
rejection decisions. The shared foundations are implemented, including the Python
transition API, planned-only delivery scope and separate review/decision views.
Task 25.01 adds the sequence-transfer contract and executable design examples;
25.02 implements the internal ordinary membership writer and recovery layer;
25.03 validates the complete resulting graph and exact delivery-claim impacts;
25.04 composes explicitly approved planning, selection and lifecycle actions in
one recoverable publication.
Public sequence-move, unplan/plan and reject/reconsider workflows remain later
work. Current progress is recorded in the live catalogue and completion journal;
the original backlog narrative remains frozen.

Task **14.01** supplies the public [provider SDK](PROVIDER-API.md):
structural Protocol/result/diagnostic types, separate specification/configuration
exceptions, and explicit already-loaded interface checks with bound identity and
API version. Source and wheel consumers receive inline typing metadata. This is
not discovery or model execution; worker integration is supplied separately by 14.03. See [task evidence](../verification/task-14.01/README.md).

Task **14.02** supplies [strict results and typed outcomes](PROVIDER-RESULTS.md):
bounded JSON descriptions, validated diagnostics, exact request preservation,
detached reports, safe ASCII presentation and a versioned result-reply codec.
Malformed output becomes a plugin error rather than an invalid model request.
This is a data boundary, not worker execution, registry/trust or model CLI integration.

Task **14.03** supplies [selected provider workers](PROVIDER-WORKERS.md):
explicit caller approval, isolated file/entry-point loading, versioned hello and
identity acknowledgement, separate binary stdout/stderr capture, strict bound
replies and typed import/interface/configuration/parse/termination failures.
Raw inspection and lifecycle commands do not load providers; explicit model-pair
submission uses the selected authoring policy. Task 14.04 extends the initial fixed
guards with configurable containment and cleanup qualification. Registry, stored
trust and complete provenance are now supplied by groups 14 and 15; automatic
task-model authoring policies are implemented by 16.01, with explicit read/check
resolution in 16.02–16.04.

Task **15.02** adds [captured user/project file locations](PROVIDER-FILE-LOCATIONS.md):
XDG/HOME defaults, explicit project-relative and absolute directories, canonical
location deduplication, and no-follow scanning without provider imports. All
external candidates remain untrusted; configuration-file precedence and the
provider CLI are implemented by 15.06 and 15.07 respectively.
Task **15.03** adds [installed entry-point capture](PROVIDER-ENTRY-POINTS.md):
active-interpreter metadata, exact registration/distribution identities, duplicate
preservation, bounded metadata receipts and scoped absent/incomplete diagnostics.
It neither loads plugins nor authorizes installed code. Provider selection, trust
and public provider CLI integration are implemented by 15.04, 15.05 and 15.07.

Task **15.01** adds [mandatory bundled discovery](PROVIDER-DISCOVERY.md):
an explicit, import-free service always includes the running package's
`provider_plugins/` directory, even when candidates are disabled or the directory
is missing. Project lookalikes never receive bundled classification. Source,
wrapper, editable and sdist-built-wheel workflows are covered. The package is
present with all five first-party implementations and captured resources; no new provider
CLI/configuration or automatic discovery in ordinary tracker commands is added.

Task **14.04** adds [user-bounded limits and cancellation](PROVIDER-LIMITS.md):
project requests may only tighten host ceilings, execution shares one deadline,
result/capture/depth budgets are enforced, and original-group cleanup is reported
explicitly. Real process-tree tests cover ignored signals, exited leaders,
interruption and escaped descendants as a documented limitation. The ordinary CLI
still does not invoke providers automatically.

## Parent-edge audit in 0.20.1

Parent edges can be added/replaced with `edit CHILD --parent PARENT` and removed
with `edit CHILD --clear-parent`; cycle rejection and dependencies remain
independent. This patch fixes parent-alias reassignment during editor sessions,
reduces batch-edit copying and organizational-edit overhead, and makes deep
text trees compact without limiting stored depth or omitting items. The source
tracks this work with queuetie task 12.02 and its children. See the
[audit and measurement guide](PARENT-AUDIT-0201.md).

## Organizational parentage in 0.20.0

Items now have explicit, cycle-safe parents at arbitrary depth, independently of
dependencies. Use `add --parent ID`, `edit ID --parent PARENT`,
`edit ID --clear-parent`, and `status --tree` (or `status ID --tree`). Explicit
new IDs can also have parents. Existing dotted IDs are not silently interpreted
as relationships; establish those links explicitly without renaming tasks.
Parent-only edits do not change readiness, completion or scheduling. See the
[parentage guide](HIERARCHY.md) for metadata, JSON output, removal/restore
integrity, compatibility and regression coverage.

## Native automation and roadmap views in 0.19.0

`next --id` is a strict, read-only automation selector distinct from the advisory
`plan --id`: it follows declared sequence/member order, excludes optional work
unless explicitly included, and refuses to skip a blocked or deferred first item.
Since 24.04 it also excludes unplanned and rejected identities. `no_task` means
no unfinished authorized planned candidate; retained review or rejection records
are reported separately and do not imply successful delivery.

Explicit task `aliases` are native metadata, accepted by task inspection and
lifecycle commands. They are never extracted from titles. Optional `[views]`
configuration generates full pending/completed/deferred documents, including
sequence descriptions, gate contracts and completion commentary. Native writes
and `sync` publish these views; `check --generated` checks their exact contents.
There is no project adapter or required views manifest. Defaults remain unchanged.
See [native workflows](NATIVE-WORKFLOW.md) for configuration, safety,
automation results, source ownership, and upgrade instructions.

## Evidence-backed epoch closure in 0.18.0

Named sequences retain their full descriptions and now close explicitly through
their final gate using `done --sequence`, `done --epoch`, or `done --series` with
supporting commentary. Unfinished requirements are never auto-completed. See the
[sequence guide](SEQUENCES.md) and [measured release qualification](../verification/0.18.0/QUALIFICATION.md).

## Input and evidence hardening in 0.17.0

Special lock/configuration files fail cleanly rather than hanging a read. Incoming
catalogue comparisons no longer depend on unrelated project history. Strict JSON
admission reports malformed numeric and Unicode input through the ordinary error
contract, and indexed journal validation avoids repeated history scans. Commands,
persisted schemas and runtime dependencies are unchanged. See the
[findings, measurements and regression scope](HARDENING-017.md).

## Query hardening in 0.16.0

Deep dependency graphs no longer depend on Python's recursion limit. Forecasts
use a per-call dependency frontier, and filtered inventory pages build detailed
rows only after selection. Working-context reports are detached from the internal
graph and ignore fenced example headings when locating real group introductions.
These changes keep the existing command vocabulary, file formats, scheduling
policy and history. See the [review and measurement method](HARDENING.md).

## Provider artifact trust (task 15.05)

The callable [provider trust service](PROVIDER-TRUST.md) captures declared
source/helpers/resources, stores explicit user-local approvals, and executes
reviewed bytes through the isolated worker. Pinned grants and broad user-directory
policy have distinct scopes and revocation. CLI/configuration integration is
provided by 15.06/15.07; 16.01 integrates explicit model authoring policies.

## Provider authors: explicit conformance (14.07)

The [conformance guide](PROVIDER-CONFORMANCE.md) includes a reusable strict
corpus checker and two runnable examples: a standalone token-grammar file and a
separately installed JSON-grammar entry point. Independent artifact approval is
required; every repeat uses a fresh bounded worker. Metadata-only listing executes
neither example. These are teaching plugins, not the five bundled production
providers. Task 16.01 now validates explicit model submissions according to policy;
model-free and explicit-skip operations do not execute providers.


## End-to-end model CLI qualification

`python3 -B scripts/verify_model_cli.py --output /tmp/queuetie-model-cli` runs the
same 103-command local-provider workflow against copied source, a fresh/reused
wrapper, and an isolated wheel built from a verified source distribution. It
retains actual outcomes, offline audit controls and unexecuted platform rows.
See [model CLI qualification](MODEL-CLI-QUALIFICATION.md); first-party provider
semantics and live services are outside this framework qualification.

## Claude provider workflow qualification

The [Claude workflow guide](PROVIDER-CLAUDE-WORKFLOWS.md) documents offline
syntax, warnings and strict failures, exact task-request preservation, explicit
provider bindings, and reproducible source/fresh-wrapper/isolated-wheel checks.
These are local interpretation checks, not account access or model execution.
