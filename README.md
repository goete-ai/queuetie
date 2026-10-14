# queuetie

[Native models: user and executor guide](docs/NATIVE-MODELS.md) covers the five
bundled grammars, exact raw storage, offline validation and failure handling.
Provider authors can run the [SDK/example workflow](docs/PROVIDER-AUTHORING.md);
operators can start with [configuration and trust](docs/CONFIG.md). The
[model capability-to-task/test crosswalk](docs/MODEL-COVERAGE.md) maps the delivered
contracts to executable coverage without closing unrelated release/platform gates.

Explicit model authoring supports [auto, required and skip validation](docs/MODEL-VALIDATION.md).
Task reports support [opt-in `--resolve-model` interpretation](docs/MODEL-RESOLVED-INSPECTION.md).
Use [standalone `model describe`](docs/MODEL-DESCRIBE.md) to interpret a specification without a tracker.
Run [explicit catalogue model checks](docs/MODEL-CHECKS.md) with `check --models`,
`--strict-models`, or the independent `--single-model-units` policy.
See [model presentation and safe completion](docs/MODEL-PRESENTATION.md) for inventory filters,
raw/resolved status meanings, escaped details and metadata-only provider suggestions.
All five first-party providers ship together; see [provider distributions](docs/PROVIDER-DISTRIBUTIONS.md)
for the source ZIP, sdist, wheel, editable and relocated-wrapper checks.

A small, local task tracker built around files you can read, review, and commit.
`TASKS.md` is the authoritative catalogue. `TODO.md` is a generated pending-work
view. `DONE.md` is a completion journal whose existing notes are preserved.

This source bundle tracks its own work: see [the live catalogue](TASKS.md),
[remaining work](TODO.md), and [the contributor workflow](docs/BACKLOG.md).
The core supports named sequences, journal validation and recovery, explicit
lifecycle correction, searchable inventory and dependency explanations, automatic
IDs, stdin/editor authoring, Git-independent waiting, structured CLI results,
safe previews, project defaults, and optional Bash completion. Optional additions
include [UTC-date postponement](docs/WAITING.md), [progress notes](docs/NOTES.md),
[explicit-set edits](docs/BATCHES.md), and [cross-cutting labels](docs/LABELS.md).
Labels classify work without changing scheduling or adding new verbs. The source also includes reusable [platform verification](docs/PLATFORMS.md) and [complete-bundle
verification](docs/RELEASING.md), plus an [evidence-linked capability crosswalk
and executable examples](docs/PRODUCT.md).

**Platform acceptance is still open.** Executed evidence currently covers Linux
x86-64 with Python 3.13.5 and Bash 5.2.37. The minimum Python 3.11 runtime and real
macOS rows have not run here; a configured CI matrix is not a passing result.
Task 07.01 and final release gate G07.1 remain pending. Optional Group 90 is not
part of required acceptance.


The task-16.07 development snapshot adds [stale model publication guards](docs/MODEL-STALE-PUBLICATION.md).
Accepted model edits recheck captured configuration, discovery bindings, selected
code and declared dependencies, and user trust immediately before publication.
A changed input conflicts without rerunning provider workers under the writer lock.
Independent edits and existing recovery behavior are preserved. The existing
[version-1 CLI contract](docs/CLI-CONTRACT.md#finalized-model-cli-contract-1606)
and package version 0.20.1 remain unchanged.

## Model CLI acceptance gate

**G16.1** records acceptance of the complete model authoring, inspection,
standalone description, checking, administration and concurrency-safe validation
integration through an [eight-member acceptance crosswalk](docs/MODEL-CLI-ACCEPTANCE.md).
The [gate evidence](verification/gate-G16.1/README.md) records actual full-suite
and source/fresh-reused-wrapper/sdist-built-wheel execution, failure paths and
preserved regression ownership. This gate changes no runtime behavior or version;
first-party providers and unexecuted platform gates remain separate work.
Live completion is recorded in TASKS and DONE, not inferred from this description.

## Bundled Codex provider

Task **17.01** adds the source-reviewed [Codex grammar contract](docs/PROVIDER-CODEX-GRAMMAR.md),
versioned description schema and executable positive/negative fixtures. It separates
exact requested values from documented API defaults, pins bounded capability knowledge,
and makes unknown-model/alias uncertainty explicit. Task **17.02** implements the
[first-party offline Codex provider](docs/PROVIDER-CODEX.md), including captured
revisioned package data, typed SDK errors, bundled discovery and fresh-worker
conformance checks. The plugin describes requests; it never executes a model,
reads client configuration or credentials, or contacts a service. Task **17.03**
adds [documented examples and complete installation workflows](docs/PROVIDER-CODEX-WORKFLOWS.md)
through source, a fresh/reused wrapper and an isolated sdist-built wheel. Run
`python3 -B scripts/verify_codex_provider.py --output /tmp/qt-codex-evidence`.
The frozen corpus, strict errors, exact raw text and selected/bundled/external
provenance are checked without optional vendor software. **G17.1** records the
[three-member acceptance crosswalk](docs/PROVIDER-CODEX-ACCEPTANCE.md) and
[actual gate qualification](verification/gate-G17.1/README.md). The catalogue and
journal record completion; unexecuted platform gates and other provider sequences
remain separate. No scheduling change or version bump is introduced.

## Bundled Claude provider

Task **18.02** adds the [first-party offline Claude provider](docs/PROVIDER-CLAUDE.md)
using the public plugin API, bundled discovery and revisioned captured package data.
It implements the [18.01 grammar](docs/PROVIDER-CLAUDE-GRAMMAR.md), preserves exact
raw requests, distinguishes effort and thinking modes, and keeps aliases/defaults
symbolic. Typed specification/configuration errors and structured warnings express
its limited offline validation scope; no Claude client, SDK, account or network is
consulted. Run `python3 -B -S scripts/test.py --pattern 'test_claude_provider*.py'`
for the independent plugin corpus, public conformance and real-worker tests.
Task **18.03** supplies [documented workflows](docs/PROVIDER-CLAUDE-WORKFLOWS.md)
through source, a fresh/reused wrapper and an isolated sdist-built wheel. Run
`python3 -B scripts/test.py --pattern 'test_claude*.py'` for all Claude tests;
this broader command needs the local `requirements-dev.txt` build tools and must
not use `-S`, which hides those tools. The [G18.1 acceptance review](docs/PROVIDER-CLAUDE-ACCEPTANCE.md)
maps all three members to their checks, including the separate current-root
`check --generated` requirement. The catalogue and managing daemon own gate
status; other provider sequences and platform/release gates remain separate.

## Bundled Grok provider

Task **19.01** provides the [Grok grammar contract](docs/PROVIDER-GROK-GRAMMAR.md),
versioned JSON description schema, dated xAI capability review and 276 executable
positive/negative fixtures. It distinguishes Responses from Chat Completions,
reasoning depth from multi-agent effort, and omitted fields from documented
defaults. Unknown names and unresolved aliases remain explicit uncertainty.
Task **19.02** supplies the [first-party offline Grok provider](docs/PROVIDER-GROK.md)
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
workflows](docs/PROVIDER-GROK-WORKFLOWS.md) for source, a fresh/reused wrapper and
an isolated sdist-built wheel.
Run `python3 -B scripts/verify_grok_provider.py --output /tmp/qt-grok-evidence`
for complete command/corpus/provenance receipts, or
`python3 -B scripts/test.py --pattern 'test_grok*.py'` for the focused Grok suite.
These installation checks need the local build tools and must not use `-S`.
The [G19.1 group acceptance crosswalk](docs/PROVIDER-GROK-ACCEPTANCE.md) maps all
three members to their checks, including the separate supplied-root
`check --generated`. The catalogue and managing daemon own gate status; other
provider sequences and platform/release gates remain separate.

## Bundled Kimi provider

Task **20.01** adds the source-reviewed [Kimi grammar contract](docs/PROVIDER-KIMI-GRAMMAR.md),
closed versioned description schema, exact-name/product/surface capability table
and 378 literal positive/negative fixtures. Generation, reasoning effort and
historical-thinking retention are distinct; conflicting documentation, unknown
models and symbolic Code selectors retain visible offline uncertainty. Raw values,
omissions and explicit defaults are never silently rewritten or resolved. The
executable specification is test-only: bundled runtime implementation belongs to
**20.02**, installation workflows to **20.03**, and sequence acceptance to **G20.1**.
No live service, model execution or completed project is claimed.

Task **20.02** supplies the [first-party offline Kimi provider](docs/PROVIDER-KIMI.md)
using the public API, bundled discovery and captured workers. It preserves raw
requests and nested omissions, applies exact model/surface capabilities, and
reports unresolved aliases, documentation conflicts and combinations without
coercion. Run `python3 -B -S scripts/test.py --pattern 'test_kimi_provider*.py'`
for runtime unit/corpus and public conformance coverage. All interpretation is
standard-library-only and requires no Kimi client, SDK, credentials or network.
Task **20.03** adds [documented examples and installation workflows](docs/PROVIDER-KIMI-WORKFLOWS.md)
through copied source, a fresh/reused wrapper and an isolated sdist-built wheel.
Run `python3 -B scripts/verify_kimi_provider.py --output /tmp/qt-kimi-evidence`
for the same strict/non-strict description, task authoring/inspection, configuration,
binding and complete-corpus scenario in all three modes, with exact raw values and
selected/bundled/external provenance checked. Run
`python3 -B scripts/test.py --pattern 'test_kimi*.py'` for the focused Kimi suite;
installation checks need the local build tools and must not use `-S`, which hides
those tools. The [G20.1 group acceptance crosswalk](docs/PROVIDER-KIMI-ACCEPTANCE.md)
maps all three members to their maintained checks and the separate supplied-root
`check --generated`. The catalogue and managing daemon own tracker transitions;
other provider sequences and platform/release acceptance remain separate.

## Bundled DeepSeek provider

Task **21.02** supplies the [first-party offline DeepSeek provider](docs/PROVIDER-DEEPSEEK.md)
through the public API, bundled discovery and captured workers. It implements the
[21.01 grammar](docs/PROVIDER-DEEPSEEK-GRAMMAR.md) using the frozen capability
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

Task **21.03** adds [35 documented examples](docs/PROVIDER-DEEPSEEK.md#documented-examples)
and [installation qualification](docs/PROVIDER-DEEPSEEK.md#reproduce-the-qualification)
through source, a fresh/reused wrapper and an isolated sdist-built wheel. Run
`python3 -B scripts/verify_deepseek_provider.py --output /tmp/qt-deepseek-evidence`
for strict/non-strict description, task authoring/inspection, exact raw values,
configuration failures, selected/bundled/external provenance and the complete
direct/worker corpus in all three modes. Run
`python3 -B scripts/test.py --pattern 'test_deepseek*.py'` for the focused suite;
keep `-S` off installation checks so the local build tools remain available.
The [G21.1 group acceptance crosswalk](docs/PROVIDER-DEEPSEEK-ACCEPTANCE.md)
maps the three members to their maintained checks and the separate supplied-root
`check --generated`. Persisted launch evidence binds source, wrapper and wheel
results to their setup receipts and observed package/interpreter origins.
These are local syntax/capability and packaging checks. Other provider, platform
and release gates retain their own scope, and the managing daemon owns tracker
transitions.

## Reject features with explicit reasons

Task **27.01** adds [public rejection authoring](docs/REJECTED-AUTHORING.md):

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
remains separate. See [recorded qualification](verification/task-27.01/README.md).

## Capture unplanned work

Task **26.01** adds [native unplanned capture](docs/UNPLANNED-CAPTURE.md) through
`add --disposition unplanned`, with optional rationale and bounded text input.
Captured work keeps its identity, descriptive metadata and review visibility
without delivery/gate obligations or implementation recommendations. Ordinary
creation remains planned. A recoverable native creation decision preserves prior
history; explicit model authoring retains its existing validation policy.
Existing-item commitments, live review and lifecycle preservation are documented
below; rejection authoring is supplied separately by 27.01 above.

## Explicit commitment changes

Task **26.02** adds public [planned/unplanned commitment changes](docs/UNPLANNED-COMMITMENTS.md):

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

Task **26.03** adds [bounded live review and generated review documents](docs/UNPLANNED-REVIEW.md):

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

Task **26.04** qualifies [editing, retirement, interchange and recovery](docs/UNPLANNED-LIFECYCLE.md).
Unplanned definitions, literal IDs, aliases, notes, planning decisions and earlier
successful cycles survive ordinary authoring and remove/restore without becoming
delivery work. Full clones retain history; catalogue-only adoption does not invent
it. New removal receipts bind retained state and configured managed inputs, so a
validly rewritten rationale or note conflicts during recovery rather than being
silently adopted. Legacy receipts retain their original guarantees.

## Atomic sequence transfers: public move commands

Task **25.01** specifies [atomic sequence transfers](docs/SEQUENCE-TRANSFERS.md):
explicit source membership and insertion positions, ordered batches, previews,
revision checks, exact retries, gate obligations and named associated actions.
Its [contract fixtures](tests/fixtures/sequence_transfers/README.md) exercise
move, reorder, attach and detach examples through a test-only proposal model.
They preserve task identity, distinguish numeric groups and parents from
sequence membership, and make invalid or incomplete proposals fail as a whole.

Task **25.02** adds the [internal membership-transfer engine](docs/SEQUENCE-TRANSFER-ENGINE.md):
one validated catalogue generation, bound previews, durable schema-9 receipts,
exact retry/recovery, and preserved unrelated bytes and history.
Task **25.03** adds [complete graph and delivery-claim analysis](docs/SEQUENCE-TRANSFER-GRAPH.md):
typed cycle witnesses, exact gate/completion/selection effects, validated consent
sets and affected-gate revision binding. Task **25.04** adds
[composed publication](docs/SEQUENCE-TRANSFER-COMPOSITION.md): explicit planning,
selection, hold cancellation and native reopen actions under one recoverable
transfer intent, with complete human/JSON previews. Task **25.05** exposes the
[public `move` command and Python API](docs/SEQUENCE-MOVE-CLI.md): exact ordered
IDs/aliases and source positions, explicit destination indexes, bounded JSON
file/stdin requests, revision-bound previews, safe completion, and retained
retry/recovery reports. Task **25.06** adds the connected mixed-state
[end-to-end qualification](docs/SEQUENCE-MOVE-QUALIFICATION.md), including actual
source, wrapper and installed-wheel workflows, competing recovery processes,
complete regression accounting and fresh archive checks. **G25.1** records
[acceptance of the complete sequence-move feature](docs/SEQUENCE-MOVE-ACCEPTANCE.md),
with checked requirement ownership and complete passing regression evidence. The [25.01 record](verification/task-25.01/README.md) retains the
original contract qualification; current engine evidence is in
[task 25.02](verification/task-25.02/README.md) and
[task 25.03](verification/task-25.03/README.md) and
[task 25.04](verification/task-25.04/README.md). Current qualification outcomes
and reproduction commands are in [task 25.06](verification/task-25.06/README.md) and
the [G25.1 acceptance record](verification/gate-G25.1/README.md). Standalone
unplanned/rejected authoring workflows remain owned by sequences 26 and 27.
Existing sequence add/edit/remove operations retain their documented behavior;
separate membership edits are not an atomic cross-sequence transfer.

## Planning dispositions: inspections, transitions and scheduling

Task **24.06** adds [foundation qualification](docs/PLANNING-FOUNDATIONS-QUALIFICATION.md):
a checked contract/fixture map for 24.01–24.05, one integrated mixed-disposition
workflow across source, wrapper and installed wheel, and real publication/reader
process barriers. The map connects concrete test identities to actual passing
full-suite evidence; future authoring syntax remains specification-only.
The [24.06 qualification record](verification/task-24.06/README.md) retains its
baseline, environment, regression and package checks. Gate **G24.1** records the
[six-member acceptance and regression ownership](docs/PLANNING-FOUNDATIONS-ACCEPTANCE.md)
and [recorded gate qualification](verification/task-G24.1/README.md). Native task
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
[inspection guide](docs/PLANNING-INSPECTIONS.md).

Task **24.04** makes execution eligibility and effective delivery scope depend
on planned commitment. Unplanned and rejected tasks stay out of forecasts,
ready lists, strict next/select paths, deferred fallback and implementation
completion suggestions. Optional inclusion, priority and wait expiry cannot
promote them. Gate scope includes planned members, while withdrawal never
completes a gate. Empty implementation output distinguishes retained review and
rejection decisions from successful delivery. See the
[scheduling guide](docs/PLANNING-SCHEDULING.md).

Task **24.03** adds the provider-free Python `transition_tasks` API for all six
planning-disposition changes, explicit reason amendments, detached previews and
recoverable publication. It records structured decision events in state schema 8
and requires exact associated actions for selection, holds, sequence membership,
gate scope and completed claims. Prior reasons and successful completion evidence
remain intact. See the [transition guide](docs/PLANNING-TRANSITIONS.md) for API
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
**26.05** adds [connected intake and commitment qualification](docs/UNPLANNED-QUALIFICATION.md),
including paired planned/mixed scheduling, explicit failure and recovery evidence,
and source/launcher/offline-wheel execution. [**G26.1**](docs/UNPLANNED-ACCEPTANCE.md)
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
Task 13.01 delivers the normative [format contract](docs/MODEL-OVERRIDES.md),
[executor boundary](docs/MODEL-EXECUTOR-CONTRACT.md), and reusable executable
contract fixtures. See the [implementation plan](docs/MODEL-OVERRIDES-PLAN.md)
and [live catalogue](TASKS.md) for progress.

Task **14.08** adds [integrated runtime fault qualification](docs/PROVIDER-RUNTIME-QUALIFICATION.md):
one 26-condition hostile corpus exercises actual resolution, provider-free CLI
paths, bounded reuse, clean streams and process teardown under source, a fresh
wrapper and an isolated sdist-built wheel. Reproduce with
`python3 -B scripts/verify_provider_runtime.py --output /tmp/qt-runtime-evidence`.
This qualifies the current runtime; it does not enable automatic task validation.

Task **15.08** adds [five-mode bundled-discovery qualification](docs/PROVIDER-DISCOVERY-QUALIFICATION.md):
one audited public workflow exercises source, relocated source, actual editable
installation, sdist-built wheel and fresh/reused wrapper. Broken test providers
are packaged only in disposable copies; native configuration cannot hide bundled
candidates, and metadata inspection never loads them. Reproduce with
`python3 -B scripts/verify_provider_discovery.py --output /tmp/qt-discovery-evidence`.

Task **15.07** adds [public provider administration](docs/PROVIDER-ADMINISTRATION.md):
`providers list`, `show`, `check`, `approve` and `revoke`. Metadata views do not
read provider source or import code; loaded inspection and explicit conformance
corpora use fresh authorized workers. Approval requires a reviewed fingerprint;
revocation can address stored keys after code disappears. These operations never
change tracker data or automatically validate task overrides.

Task **14.06** adds [explicit invocation-local provider reuse](docs/PROVIDER-INVOCATIONS.md):
identical deterministic requests can share an approved interpretation while
metadata, artifacts, configuration and grants are rechecked. Bounded LRU storage,
detached results and late-change rejection prevent reuse from becoming authority.
Ordinary resolver calls and tracker commands retain their existing behavior.

Task **14.05** adds [explicit lazy provider resolution](docs/PROVIDER-RESOLUTION.md):
requested-candidate selection, independent artifact authorization, bounded workers,
detached host provenance and typed non-fallback failures in one callable service.
No override/inspection/skip paths perform provider work. Native configuration,
source and approval generations are checked around execution; ordinary tracker
commands without an explicit model request remain provider-free. Task 16.01 now
wires authoring policies; task 16.02 adds explicit task-report resolution.
Raw inspection without `--resolve-model` remains provider-free.

Task **15.06** adds [native layered provider configuration](docs/PROVIDER-CONFIGURATION.md):
project and user TOML, explicit invocation overrides, provider-isolated settings,
user-bounded execution policy, deterministic fingerprints and captured-file change
checks. Config does not grant trust or load plugins. Provider administration is now available through 15.07;
authoring validation is wired by 16.01. Raw overrides still work without a
validator under `auto`, or without any attempt under explicit `skip`.

Task **15.04** adds a [deterministic provider registry](docs/PROVIDER-REGISTRY.md):
explicit provider-to-candidate bindings, typed ambiguity/stale-binding failures,
visible bundled/file/installed origins and no silent external replacement.
Selection consumes captured discovery and host authorization assertions; it never
grants trust, reads provider source or starts workers. The
provider administration adapters are implemented by 15.07. Native configuration is now
implemented by 15.06; persisted trust is implemented by 15.05.

This development snapshot supports strict native `model_override`
storage and [whole-pair authoring](docs/MODEL-AUTHORING.md) through add/edit,
explicit batch sets, description-editor composition and no-write previews.
Use `--model-provider` with `--model-spec` or `--model-spec-file` (stdin `-`), or
`--clear-model` to remove the pair. File/stdin text is captured once with a
16,384-byte UTF-8 bound and no newline/BOM/whitespace normalization.
Structural checks require no provider plugin. Task 13.04 adds
[lifecycle and recovery qualification](docs/MODEL-LIFECYCLE.md): exact historical
requests survive completion/reopening and retirement/restoration, with archived
metadata bound to both removal-receipt catalogue identities. Task 13.05 adds
[raw model inspection](docs/MODEL-INSPECTION.md): detached pair-or-null reports,
provider/presence filters, exact semantic deltas and safely escaped generated
views. Task 13.06 adds [joint-unit summaries](docs/MODEL-UNITS.md) with every
live member's exact request, including completed members. Conflicting requests
do not change scheduling or selection. Task 13.07 adds
[model publication guards](docs/MODEL-PUBLICATION.md): slow-input alias/field
revisions and an unlocked pre-publication hook with fresh generation validation.
Independent edits survive; stale model requests conflict rather than overwrite.
Task 13.08 adds [integrated model qualification](docs/MODEL-QUALIFICATION.md):
one guarded public workflow across copied source, fresh wrapper and an isolated
sdist-built wheel, with preserved regression ownership and recorded commands.
**G13.1** accepts this native scope with an explicit
[acceptance crosswalk](docs/MODEL-ACCEPTANCE.md), fresh three-mode qualification
and whole-suite evidence. Provider validation and strict executor checks were outside that gate
and have their own G16.1 evidence. All five first-party implementations now ship;
their grammar, workflow and cross-provider tests have separate ownership. The package version
stays **0.20.1** pending release qualification; the original 0.20.1 release does
not support these fields or flags. See [gate qualification](verification/gate-G13.1/README.md)
for delivered scope and actual results; prior evidence retains its original scope.

**G14.1** accepts the completed callable provider runtime and conformance scope
through an explicit [acceptance crosswalk](docs/PROVIDER-RUNTIME-ACCEPTANCE.md).
The gate records full-suite results, actual source/wrapper/installed fault checks,
regression ownership and containment/platform limitations. Automatic task-model
validation has separate G16.1 evidence; first-party implementations and workflows
retain their own coverage in the model crosswalk rather than inheriting this gate.
See [gate evidence](verification/gate-G14.1/README.md).

**G15.1** accepts the implemented discovery, bindings, trust, native configuration
and administration scope using [the acceptance crosswalk](docs/PROVIDER-DISCOVERY-ACCEPTANCE.md).
See [current gate evidence](verification/gate-G15.1/README.md).

The [planning lifecycle backlog](docs/PLANNING-LIFECYCLE-PLAN.md) introduced **four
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

Task **14.01** supplies the public [provider SDK](docs/PROVIDER-API.md):
structural Protocol/result/diagnostic types, separate specification/configuration
exceptions, and explicit already-loaded interface checks with bound identity and
API version. Source and wheel consumers receive inline typing metadata. This is
not discovery or model execution; worker integration is supplied separately by 14.03. See [task evidence](verification/task-14.01/README.md).

Task **14.02** supplies [strict results and typed outcomes](docs/PROVIDER-RESULTS.md):
bounded JSON descriptions, validated diagnostics, exact request preservation,
detached reports, safe ASCII presentation and a versioned result-reply codec.
Malformed output becomes a plugin error rather than an invalid model request.
This is a data boundary, not worker execution, registry/trust or model CLI integration.

Task **14.03** supplies [selected provider workers](docs/PROVIDER-WORKERS.md):
explicit caller approval, isolated file/entry-point loading, versioned hello and
identity acknowledgement, separate binary stdout/stderr capture, strict bound
replies and typed import/interface/configuration/parse/termination failures.
Raw inspection and lifecycle commands do not load providers; explicit model-pair
submission uses the selected authoring policy. Task 14.04 extends the initial fixed
guards with configurable containment and cleanup qualification. Registry, stored
trust and complete provenance are now supplied by groups 14 and 15; automatic
task-model authoring policies are implemented by 16.01, with explicit read/check
resolution in 16.02–16.04.

Task **15.02** adds [captured user/project file locations](docs/PROVIDER-FILE-LOCATIONS.md):
XDG/HOME defaults, explicit project-relative and absolute directories, canonical
location deduplication, and no-follow scanning without provider imports. All
external candidates remain untrusted; configuration-file precedence and the
provider CLI are implemented by 15.06 and 15.07 respectively.
Task **15.03** adds [installed entry-point capture](docs/PROVIDER-ENTRY-POINTS.md):
active-interpreter metadata, exact registration/distribution identities, duplicate
preservation, bounded metadata receipts and scoped absent/incomplete diagnostics.
It neither loads plugins nor authorizes installed code. Provider selection, trust
and public provider CLI integration are implemented by 15.04, 15.05 and 15.07.

Task **15.01** adds [mandatory bundled discovery](docs/PROVIDER-DISCOVERY.md):
an explicit, import-free service always includes the running package's
`provider_plugins/` directory, even when candidates are disabled or the directory
is missing. Project lookalikes never receive bundled classification. Source,
wrapper, editable and sdist-built-wheel workflows are covered. The package is
present with all five first-party implementations and captured resources; no new provider
CLI/configuration or automatic discovery in ordinary tracker commands is added.

Task **14.04** adds [user-bounded limits and cancellation](docs/PROVIDER-LIMITS.md):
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
[audit and measurement guide](docs/PARENT-AUDIT-0201.md).

## Organizational parentage in 0.20.0

Items now have explicit, cycle-safe parents at arbitrary depth, independently of
dependencies. Use `add --parent ID`, `edit ID --parent PARENT`,
`edit ID --clear-parent`, and `status --tree` (or `status ID --tree`). Explicit
new IDs can also have parents. Existing dotted IDs are not silently interpreted
as relationships; establish those links explicitly without renaming tasks.
Parent-only edits do not change readiness, completion or scheduling. See the
[parentage guide](docs/HIERARCHY.md) for metadata, JSON output, removal/restore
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
See [native workflows](docs/NATIVE-WORKFLOW.md) for configuration, safety,
automation results, source ownership, and upgrade instructions.

## Evidence-backed epoch closure in 0.18.0

Named sequences retain their full descriptions and now close explicitly through
their final gate using `done --sequence`, `done --epoch`, or `done --series` with
supporting commentary. Unfinished requirements are never auto-completed. See the
[sequence guide](docs/SEQUENCES.md) and [measured release qualification](verification/0.18.0/QUALIFICATION.md).

## Input and evidence hardening in 0.17.0

Special lock/configuration files fail cleanly rather than hanging a read. Incoming
catalogue comparisons no longer depend on unrelated project history. Strict JSON
admission reports malformed numeric and Unicode input through the ordinary error
contract, and indexed journal validation avoids repeated history scans. Commands,
persisted schemas and runtime dependencies are unchanged. See the
[findings, measurements and regression scope](docs/HARDENING-017.md).

## Query hardening in 0.16.0

Deep dependency graphs no longer depend on Python's recursion limit. Forecasts
use a per-call dependency frontier, and filtered inventory pages build detailed
rows only after selection. Working-context reports are detached from the internal
graph and ignore fenced example headings when locating real group introductions.
These changes keep the existing command vocabulary, file formats, scheduling
policy and history. See the [review and measurement method](docs/HARDENING.md).

## Quick start

The intended runtime contract is **Python 3.11 or later**, Bash, and a local POSIX
filesystem on Linux or macOS; see the [executed-versus-target platform
matrix](docs/PLATFORMS.md) before relying on an unverified row.
There are **no third-party runtime dependencies**; behavior tests use the standard library. Git is optional for
ordinary task operations; commit-based deferrals need an existing Git history.

Unpack the source bundle and invoke the executable `queuetie` Bash wrapper:

```bash
# From the unpacked queuetie source directory:
./queuetie --root /path/to/my-project init
./queuetie --root /path/to/my-project add \
  --title "Ship the first useful feature" \
  --description $'- Implement the behavior.\n- Add focused regression tests.'
./queuetie --root /path/to/my-project status 01.01
./queuetie --root /path/to/my-project edit 01.01 \
  --title "Ship and document the first useful feature" --priority 10
./queuetie --root /path/to/my-project done 01.01 \
  --message "Implemented the feature; the focused regression tests pass."
```

For a multiline description, use a UTF-8 Markdown file and
`--description-file criteria.md`, `--description-file -` for stdin, explicit
`--editor` using VISUAL/EDITOR, or Bash's `$'first line\nsecond line'` syntax.
Ordinary double-quoted arguments do not interpret `\n` as a newline.

The wrapper creates `.venv` beside the source, serializes simultaneous bootstrap
attempts, and reuses the environment on subsequent runs. It runs the local
`src/queuetie` package without changing the caller's directory. Bootstrap ignores
ambient Python import paths; the package invocation does not prepend the target
project directory to Python's import path. With the shipped
empty `requirements.txt`, bootstrap requires **no network access**. If runtime
requirements are added later, it installs them only when the bootstrap inputs
change; installation failures stop the command. It never upgrades pip implicitly.

`QUEUETIE_PYTHON=/path/to/python3.13` chooses the bootstrap interpreter.
`QUEUETIE_VENV=/path/to/a/venv` chooses the environment directory. A symlink to the
wrapper is supported, including paths containing spaces. Recreate a venv or choose
a fresh `QUEUETIE_VENV` after moving a checkout/environment or changing interpreters;
Python environments themselves are not promised to be relocatable.

For normal package installation instead of the source wrapper:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install /path/to/queuetie
queuetie --help
# Equivalent once installed:
python -m queuetie --help
```

Package building uses setuptools, declared in `pyproject.toml`; installation may
need to obtain that build dependency. The source wrapper does not need it.
No PyPI publication is implied by this source release.

## One canonical verb per responsibility

| Verb | Meaning |
| --- | --- |
| `init` | Create missing tracker files or adopt a catalogue without resetting it. |
| `add [ID] --title TEXT` | Create a pending item; allocate its stable ID when omitted. |
| `remove ID [ID ...]` | Remove explicitly named definitions, retaining history and retired IDs. |
| `move ID ...` | Atomically transfer explicit ordered items between sequence positions or detach them. |
| `disposition ID --to planned\|unplanned\|rejected` | Make an explicit commitment, withdraw work into review, or reject it with a reason. |
| `edit ID ...` | Change title, description, priority, dependency/unit metadata, or organizational parent. |
| `note ID -m TEXT` | Append a progress observation; leave definitions, completion and scheduling unchanged. |
| `done ID -m TEXT` | Record completion and its message, retaining the definition in TASKS. |
| `reopen ID --reason TEXT` | Return a completion to pending; name affected completed claims with `--also`. |
| `restore ID` | Recover the same archived identity without reviving old selections or deferrals. |
| `status [ID]` | Inspect an item or sequence; search/filter the inventory, or inspect dependencies/history. |
| `next --id` | Strictly identify the first unfinished authorized task, or refuse a blocked/deferred boundary. |
| `plan` | Forecast work; `--id` prints one recommendation and `--ready` lists prerequisite-ready units. |
| `select ID` | Record active work; `select --clear` clears only the active selection. |
| `defer ID --reason TEXT` | Postpone indefinitely, until a UTC date (`--until`), or for N Git commits (`--for-commits`). |
| `undefer ID` | Cancel an existing explicit deferral. |
| `sync` | Reconcile initialized state and regenerate the forecast and configured views; recover interrupted completion, removal, correction, planning, or sequence transfer. |
| `check` | Validate tracker files without writing; explicitly opt into model interpretation or single-model-unit policy. |
| `compare PATH` | Compare another catalogue without modifying either file. |
| `providers ACTION` | Explicit provider discovery, inspection, checking and user-local approval/revocation. |
| `model describe --provider ID (--spec TEXT \| --spec-file PATH)` | Locally interpret one specification without creating a tracker; `--strict` requires a valid resolution. |

There are **21 public verbs and no command aliases** (19 tracker verbs, the
provider-administration family, and standalone `model` inspection). `note` appends an observation
without changing definitions, scheduling, or completion. See [progress notes](docs/NOTES.md). In particular, `done` is not
`remove`: completion keeps the definition and checks its box; removal retires an
item without claiming it was completed. `edit` changes fields but cannot create,
remove, rename, or complete IDs. `select --clear` only clears the current selection;
`undefer` only cancels a deferral. `init` creates/adopts files; `sync` requires an
existing catalogue and state and never fabricates completion messages.

Only the verbs and options documented here and in `--help` are recognized.
Unknown commands and options fail with exit 2 before accessing project files;
there are no deprecated commands, compatibility dispatchers, or migration hints.

Every verb accepts `--json` and `--root PATH`, including before the verb.
`--include-optional` applies to tracker operations; provider administration and
standalone model description reject it. Without `--root`, tracker commands discover
the closest enclosing `queuetie.toml` or unconfigured `TASKS.md`, stopping at a Git
boundary. **`init` defaults to the current directory**, rather than unexpectedly
initializing an enclosing project. **`model describe` never discovers a project**:
only an explicit `--root` enables project provider configuration and scoped trust.
See [standalone description](docs/MODEL-DESCRIBE.md).

### Capture without bookkeeping

```bash
queuetie add --title "Write instructions"          # built-in default group is 01
queuetie add --group 04 --title "A grouped task"   # choose a numeric group
queuetie add --parent 04.01 --title "A child"      # stored parent, no dependency
printf '%s\n' 'Acceptance criteria.' | queuetie add --title "Piped" --description-file -
queuetie edit 04.01 --editor                      # explicitly edit its description
```

IDs are allocated under the insertion lock, above live/archived/retained-anchor
numbers. Explicit IDs may have a parent; `--group` cannot combine with an explicit ID or `--parent`. The
assigned ID and optional sequence membership are returned in human/JSON output.
Children do not inherit completion or dependencies. Read [capture and text
inputs](docs/CAPTURE.md) for concurrent capture, stdin/file equivalence, editor
selection and private-draft recovery. An editor holds no project lock; conflicting
target/lifecycle changes retain the draft instead of silently overwriting work.

### Edit exactly the requested fields

```bash
queuetie edit 01.01 --title "Clarified title" --priority 5
queuetie edit 01.01 --description-file criteria.md
queuetie edit 01.01 --description ""               # Clear the description.
queuetie edit 02.01 --requires 01.01 --after G01.1   # Replace the named edge lists.
queuetie edit 02.01 --requires --after              # Clear both edge lists.
queuetie edit 01.01 --unit shared-service
queuetie edit 01.01 --clear-unit
```

Smaller priority numbers are more urgent; priorities are nonnegative integers,
with new tasks using the project default (built-in: 100). Unspecified fields are retained. A task's ID
and completion checkbox are not ordinary editable fields. Invalid dependencies,
cycles, malformed metadata, and conflicting joint work units fail before
publication. `edit` permits clarification of completed definitions, but does not
rewrite the historical title or notes in DONE or claim new verification.

Descriptions support Markdown headings, lists, links, and fenced examples.
Canonical task anchors/headers, group headings, and task-metadata comments are
reserved structure outside fenced code blocks. Unclosed fences are rejected.
Title/metadata edits leave all unrelated catalogue bytes untouched, including
CRLF line endings. Description replacement changes that task's description region
and its surrounding blank-line separators, not neighboring tasks or group prose.

### Completion messages are required by default

```bash
queuetie done 01.01 --message "Implemented and tested the new behavior."
queuetie done 01.02 --message-file completion.md
queuetie done 01.03 --no-message
```

Message/description input file paths are relative to the caller's working directory.
Links in descriptions are retained literally and should be relative to TASKS;
links in completion messages should be relative to DONE.

Exactly one of these choices is required. Empty/whitespace messages and empty
message files are errors. `--no-message` records an
explicit **“No completion message supplied”** entry, not invented verification.

A durable completion intent is recorded first; DONE is then written **before**
the canonical checkbox. Repeating the same completion
message is idempotent, including after interrupted publication. A different
message on an already-completed item is rejected; existing handwritten evidence
is never overwritten. Completion requires actual prerequisites even with
`--no-message` or `--include-optional`. Queuetie records what the caller says;
it does **not** run tests or certify the implementation automatically.

An interrupted completion can be finished by `queuetie sync` without the original
message file. Inspection and unrelated writes report its pending receipt instead
of silently treating the work as complete. Recovery checks recorded input hashes
and refuses changed catalogues, journals, state, configuration or policy rather
than overwriting them. Once the receipt is finalized, `sync` can repair a stale
TODO. [Journal and recovery contract](docs/JOURNAL.md).

`sync` does not invent DONE messages for manually checked items. Use `done` for
normal completion and `reopen` for explicit corrections. Old evidence does not
certify a manually rechecked box after an explicit reopen. Every later completion
has its own cycle identity; exact retries do not create extra evidence.

### Correct completed or retired work

```bash
queuetie status 01.01 --impact
queuetie reopen 01.01 --reason "Regression found" --dry-run
# When impact reports these completed dependants, explicitly name all of them:
queuetie reopen 01.01 --reason "Regression found" --also 01.02 G01.1
queuetie restore 01.04 --reason "Retired the wrong item"
queuetie status 01.01 --history
```

Reopening requires a reason and the exact affected completed set. Pending work is
not silently reopened; independent selections/deferrals and all previous messages
are preserved. Restoration recovers the exact archived definition and validates
its dependencies, gates and retained marker before writing. It never recycles an
ID, implicitly rebuilds sequence membership or reactivates an old deferral.
Both support `--dry-run` and recoverable intent through `sync`. A missing-decision
preview reports `can_apply: false` without writing; application requires explicit
consent. [Full lifecycle, retry, recovery and history contract](docs/LIFECYCLE.md).

### Remove exactly the requested items

```bash
queuetie add 01.04 --title "Investigate the obsolete approach"
queuetie remove 01.04 --dry-run     # Validate and preview; do not change files.
queuetie remove 01.04               # Retire a pending item.
queuetie remove 01.05 01.06         # Explicit batch; never cascade.
queuetie remove 01.07 --allow-done  # Completed items require explicit permission.
queuetie status 01.04              # Read the archived definition/history.
```

`restore ID` is the inverse for the same retired identity.

`remove` deletes the task definition from the live TASKS catalogue and refreshes
TODO. It retains the canonical anchor and a short HTML comment (not a task), so
old links still resolve. The exact removed block, prior completion flag, removal
time/Git identity, and any deferral history are archived in task state. Existing
selection history stays in order and is never erased. A removed current item is
cleared; another item's selection is untouched. **DONE is never modified by
removal**, even with `--allow-done`. A removed ID is permanently reserved while
its state/archive or retained anchor exists; choose a new ID for new work.

Explicit `requires` and `after` references from retained items block removal,
including references expanded from gate groups such as `G01`. Edit those
references deliberately or explicitly include their owners in the batch. There
is no force/cascade mode that silently drops prerequisites. Automatic gate
membership follows the remaining catalogue; removing a group member intentionally
reduces that gate's scope. Merely sharing a joint unit does not implicitly remove
its other members. Group introductions, unrelated definitions, and other notes
remain unchanged. As with `edit`, removal can curate an excluded optional item
without selecting it as active work.

The complete proposed change is validated before writing. A state-first receipt
makes interrupted removal recoverable by repeating the same `remove` request or
running `sync`. While that receipt is pending, normal readers and unrelated
mutations report the interruption instead of treating a partial publication as a
finished operation. `--dry-run` never performs recovery. Recovery refuses to
overwrite an unexpectedly edited catalogue. Keep a normal backup or Git commit
before broad backlog curation; see [recovery details](docs/ARCHITECTURE.md#removal-recovery).

### Find existing work and explain dependencies

```bash
queuetie status --all                         # Every live and archived identity.
queuetie status --search "focus repaint"       # Literal title/description search.
queuetie status --state pending --group 03 --sort priority
queuetie status --state done --state removed --limit 10 --offset 0 --json
queuetie status --disposition unplanned --state pending --limit 10 --json
queuetie status --disposition rejected --state pending
queuetie status --disposition unplanned --label design --parent 03.01
queuetie status 03.01 --dependencies           # What blocks it, and what it would unblock.
```

Inspection includes optional work without enabling it. Lifecycle state (`pending`,
`done`, `removed`) is separate from eligibility (`ready`, `blocked`, `active`,
`deferred`, `excluded`) and planning disposition (`planned`, `unplanned`,
`rejected`). Off-plan status labels are `unplanned` and `rejected`; they do not
claim completion or removal. Filters combine with AND; repeated values within a
category form unions. `--parent` matches direct organizational children and
accepts canonical IDs or recorded aliases. Search is Unicode-normalized and
case-insensitive, not a regular expression.
JSON reports full totals, matched/displayed counts and `next_offset`. Priority
bounds, four stable sort choices and explicit limit/offset allow small subsets
without a query language or new command verbs.

`--dependencies` explains direct/transitive paths and named sequence position.
It simulates only the addressed completion: a second unfinished prerequisite,
a deferred dependant, an optional exclusion or an unfinished joint partner still
matters. Conditional readiness is not an actual completion or a recommendation.
See [discovery contracts and examples](docs/DISCOVERY.md).

### Inspect without extra synonymous commands

```bash
queuetie status 01.02                 # Status, dependencies, and description.
queuetie status 01.02 --context       # Full joint-unit definitions and links.
queuetie plan --next 20               # Multi-step advisory forecast.
queuetie plan --ready                 # Current prerequisite-ready units.
queuetie plan --id                    # One ID, or no_task when no planned candidate remains.
queuetie select 01.02
queuetie select --clear
queuetie sync --next 20
queuetie check --generated --next 20
queuetie check --strict-evidence      # Require managed evidence for completed items.
queuetie check --models               # All live requests; unvalidated requests warn.
queuetie check --strict-models        # Also reject unvalidated requests.
queuetie check --models --model-scope all  # Include archived definitions explicitly.
queuetie check --single-model-units   # Require delegate/uniform live units; no providers.
```

`plan --ready` includes labeled deferrals; prerequisite-ready does not
necessarily mean selectable now. `plan --id` retains the old one-recommendation
contract: a deferred fallback is explicitly warned about on stderr, and `--json`
returns the complete one-unit forecast including eligibility. `--ready` and `--id`
are mutually exclusive and cannot be combined with `--next`. `status --context`
requires an ID, as do the mutually exclusive `--history` and `--impact` modes. These modes select the scope/output of one verb, not a second
spelling for a command.

### Journal checks and catalogue comparison

Normal `check` validates the configured completion journal, including exact UTF-8
payload digests, managed identities and cycle metadata. Missing or corrupted
managed history is an error. Completed checkboxes without managed records generate
explicit `unmanaged-completion` warnings; `--strict-evidence` makes those unknown
historical claims an error. Handwritten notes are retained, never certified or
converted into invented evidence. `--generated` independently checks TODO.

`check --models` interprets every live task request, including completed/optional
items. `--strict-models` also rejects unvalidated providers. Use `--model-scope
archived|all` for explicit removed-definition scope. `--single-model-units` checks
all complete live units for mixed/conflicting requests, independently of provider
validation. Every model failure retains the complete report and counts under
`error.details.check`; ordinary checks remain provider-free. See [model checks](docs/MODEL-CHECKS.md).

`compare PATH` reports task presence/completion, titles/descriptions, priority,
prerequisite/ordering sets, joint units, task document order, and sequence
membership/order. Incoming metadata and graphs must be valid. Exit status is
0 for identical catalogues, 1 for differences and 2 for invalid input. JSON key
ordering, dependency-list ordering and CRLF/LF are cosmetic; internal prose
whitespace and filenames are not rewritten. Comparison never merges anything.

Normal inspections capture all project inputs under a shared existing writer
lock. They do not create lock files, run recovery, or reread a changed journal
partway through a result. See [architecture](docs/ARCHITECTURE.md).

## Named ordered sequences

Use `add --sequence NAME --title TEXT` to create an ordered container,
`add [ID] --title TEXT --in-sequence NAME` to append a new task,
`edit --sequence NAME --items ID ...` to set its order, and
`status --sequence [NAME]` to inspect progress. `remove --sequence NAME`
removes only the container, preserving tasks and completion notes.

Sequence edges participate in normal dependency validation, planning, selection
and completion. Read the [sequence contract and examples](docs/SEQUENCES.md)
for order, gates, removal guards, validation and recovery. No top-level verb
or alias was added.

## Files and configuration

`init` creates `queuetie.toml` with configurable root-relative file locations:

```toml
schema = 1

[files]
tasks = "TASKS.md"
todo = "TODO.md"
done = "DONE.md"
state = "task-state.json"
policy = "task-policy.json"
```

For example:

```bash
queuetie init --tasks-file planning/WORK.md \
  --todo-file planning/TODO.md --done-file history/DONE.md \
  --state-file .queuetie/state.json --policy-file .queuetie/policy.json
```

All generated cross-file links are relative to their containing file; spaces and
other URL characters are encoded. Existing handwritten links are not rewritten.
Paths cannot escape the project, alias each other, overlap as file/directory
names, use `.git`, or traverse symlinks. This deliberately favors safe ordinary
files over flexible symlink layouts. Managed files must not be used as completion
or description input files, including through hard links.

`init` retains existing valid TASKS, state, and DONE bytes; it regenerates TODO.
It refuses to initialize an empty replacement catalogue over an orphan state or
existing TODO. Repeated initialization is byte/mtime idempotent when the derived
view and inputs have not changed. Initialization creates no fake starter task,
no Git repository, and no commit. Change configured filenames deliberately in
`queuetie.toml` and relocate the files together; rerunning `init` with different
paths does not silently relocate or reset an existing project.

Optional-group policy is absent by default (all groups participate). Declare it
explicitly with `init --optional-group 13`, repeating the flag for multiple groups.
This creates a schema-1 policy file only when requested. See
[the format and scheduling rules](docs/FORMAT.md) and
[adopting the supplied Plymux files](docs/EXISTING-PROJECTS.md).

Commit TASKS, DONE, the configuration/policy, and state when you want to share
selection/deferral history. TODO can be committed as a convenient derived snapshot.
Ignore `.task-state.lock`, the wrapper's `.*.queuetie-venv.lock`, virtual environments,
and Python/build caches. Foreign runner checkpoint files are ignored and never
adopted, removed, or modified.

## Validation and tests

```bash
python3 scripts/test.py                   # Run the bundled suite.
queuetie check                           # Validate canonical files and dependencies.
queuetie check --generated               # Verify the configured TODO forecast (built-in: 10 units).
queuetie sync --next 20
queuetie check --generated --next 20      # Match an explicitly longer forecast.
```

The optional distribution test needs setuptools (declared in `requirements-dev.txt`)
and is explicitly skipped if that build backend is absent. All behavior tests use
the standard library. The tests include real Git history, cooperative concurrent writers, publication
failure injection, CLI workflows, venv bootstrap, and the complete user-supplied
Plymux data fixtures. They do not require or run the Plymux project's application
tests. Test fixtures are copied to temporary directories before mutations.

Exit codes: **0** success; **1** differences from `compare`; **2** invalid arguments,
configuration, data, or I/O/workflow errors; **3** pending work with no next
recommendation; **130** an interrupted CLI operation. An editor process exiting
nonzero is reported as a workflow error, with its exit status and retained draft. A deferred fallback from `plan --id` still exits 0 with a warning on
stderr; callers must inspect its eligibility before selection.

See [architecture and durability](docs/ARCHITECTURE.md) for ownership and recovery
limits, and [test results](docs/TESTING.md) for the release verification record.

## Project status and provenance

This is version **0.20.1**, with one canonical command vocabulary, derived from the
user-supplied Projector/Plymux tracker. See [provenance](docs/PROVENANCE.md).
No license has been selected or added; the project owner has not supplied one.
The package is not represented as licensed open-source software.


## Waiting without Git

```bash
queuetie defer 01.01 --reason "Waiting for external review"
queuetie status 01.01
queuetie status 01.01 --history
queuetie undefer 01.01

# An explicitly finite lifetime in a project with a real Git HEAD:
queuetie defer 01.01 --reason "Revisit after integration" --for-commits 5
```

The default is **indefinite in every project**, not a mode chosen by detecting Git.
`--indefinite` states that intent explicitly. Choose at most one of `--indefinite`,
`--for-commits N`, or `--until YYYY-MM-DD`. Indefinite waits have no remaining-commit count and never expire
because a task finished, a command ran, or Git advanced. They remain visible pending
work; dependent tasks do not become ready through deferred forecast filler.

`status ID --history` retains scheduling changes and cancellations as well as the
existing completion/correction history. Active units cannot be silently deferred.
An explicit completion may record work that actually finished while postponed;
its historical wait remains inspectable. [Waiting rules and examples](docs/WAITING.md)
document mode changes, read-only computation, archives, and failure recovery.
Writing a deferral change uses at least state schema 6; use this release thereafter.


### Wait until a UTC date

```bash
queuetie defer 01.01 --until 2028-03-01 --reason "Review becomes available on this UTC date"
```

This becomes eligible for reconsideration at **00:00 UTC on the given date**,
subject to its actual prerequisites. It is not a deadline, reminder, or background
job. Today/past dates are accepted as explicit immediate reconsideration. Read-only
commands evaluate the captured UTC day without changing history; run `sync` to
refresh a TODO snapshot that spans a date boundary. Mixed date/commit waits are
shown separately, never converted into estimated commits. Use 0.12.0 or newer for
projects containing date records, including historical ones; date waiting needs no schema beyond 6 and preserves newer schemas.


## Progress observations without completion

```bash
queuetie note 01.01 -m "Reproduced the failure; investigation continues."
queuetie note 01.01 --message-file investigation.md --request-id investigation-01
queuetie note 01.01 --editor
queuetie status 01.01 --history
```

Notes require text and append only to the configured state file. They preserve
task definitions, checkboxes, selection, waits and DONE. Identical unkeyed calls
are distinct observations; an exact `--request-id` retry returns the original
note without duplicating it, including after removal/restoration. New notes
require a live identity. `--dry-run`, UTF-8 stdin/file input, ordinary editor
conflict handling, structured results, and Bash completion are supported. The
first note upgrades state to **schema 7**, requiring queuetie 0.13.0+. See the
[notes contract](docs/NOTES.md) for failure recovery and timeline ordering.


## Apply shared changes to explicit items

```bash
queuetie edit 01.01 --also 01.02 01.03 --priority 5 --dry-run
queuetie edit 01.01 --also 01.02 01.03 --priority 5
```

Every named live item receives the same supplied fields. Unknown, removed,
duplicate or invalid targets reject the whole request. The final graph validates
before one atomic catalogue replacement; TODO follows. No state, journal,
completion or waiting history is rewritten. A partial derived-file publication
needs `sync`, not a per-item repair loop. Shared inline/file/stdin descriptions
are supported; batch editor and sequence-container fan-out are not.
[Batch scope, previews, JSON results and recovery](docs/BATCHES.md) describe the
deliberately small interface and existing explicit removal/reopen operations.

## Epoch closure

Named sequences also accept the `--epoch` and `--series` selector spellings.
Descriptions hold shared scope; an explicit final gate holds the acceptance
contract. After its individual members are complete, use
`queuetie done --epoch NAME --message-file evidence.md` to close only that gate
with supporting commentary. `status --epoch NAME` identifies the closure gate;
`status GNN.N --history` reads its retained evidence. See [named sequences](docs/SEQUENCES.md)
for creation, descriptions, dry runs, correction and recovery.

### Provider artifact trust (task 15.05)

The callable [provider trust service](docs/PROVIDER-TRUST.md) captures declared
source/helpers/resources, stores explicit user-local approvals, and executes
reviewed bytes through the isolated worker. Pinned grants and broad user-directory
policy have distinct scopes and revocation. CLI/configuration integration is
provided by 15.06/15.07; 16.01 integrates explicit model authoring policies.

### Provider authors: explicit conformance (14.07)

The [conformance guide](docs/PROVIDER-CONFORMANCE.md) includes a reusable strict
corpus checker and two runnable examples: a standalone token-grammar file and a
separately installed JSON-grammar entry point. Independent artifact approval is
required; every repeat uses a fresh bounded worker. Metadata-only listing executes
neither example. These are teaching plugins, not the five bundled production
providers. Task 16.01 now validates explicit model submissions according to policy;
model-free and explicit-skip operations do not execute providers.


### End-to-end model CLI qualification

`python3 -B scripts/verify_model_cli.py --output /tmp/queuetie-model-cli` runs the
same 103-command local-provider workflow against copied source, a fresh/reused
wrapper, and an isolated wheel built from a verified source distribution. It
retains actual outcomes, offline audit controls and unexecuted platform rows.
See [model CLI qualification](docs/MODEL-CLI-QUALIFICATION.md); first-party provider
semantics and live services are outside this framework qualification.

### Claude provider workflow qualification

The [Claude workflow guide](docs/PROVIDER-CLAUDE-WORKFLOWS.md) documents offline
syntax, warnings and strict failures, exact task-request preservation, explicit
provider bindings, and reproducible source/fresh-wrapper/isolated-wheel checks.
These are local interpretation checks, not account access or model execution.
