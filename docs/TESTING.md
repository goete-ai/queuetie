# Testing and verification

## Model request exclusion in plans (44.10)

`test_plan_model_exclusion.py` covers `plan --exclude-model` through the CLI and
the Python API: exact matching only, repeats, `--ready` and `--id`, exit 3 when
only excluded work remains, dependants staying blocked, joint units, a current
selection, deferred candidates, malformed pairs, and unchanged files and output.
Run it with the model unit, planner frontier, scheduling policy, Python API,
shell completion, command and documentation modules.

## Promotion with delivery reorganization (01.19)

`test_milestone_promotion.py` covers explicit unplanned and rejected promotion
with required ownership, sequence placement and milestone ownership together,
and preserved identities, history and active selection. It checks exact
retries, CLI/Python parity, the combined preview summary and history link, and
interrupted publication recovery. These are refused with no partial changes:
off-plan reconsideration; a missing intent, owner, acknowledgement or reopen;
an unknown or invalid placement; cycles; stale previews; and changed request
keys. `test_retained_promotion.py` reads the settled and pending receipts
written by the unreleased b5fce74 build (`tests/fixtures/retained_promotion`).
Run both with the milestone reorganization and publication, reorganization
summary, sequence composition and disposition inspection modules. This does not
require a distribution rebuild or the full suite, and does not extend the
heterogeneous bulk API.

## Container start barrier gate review (G37.1)

The [Group 37 acceptance review](START-BARRIERS-ACCEPTANCE.md) maps 37.01 to its
current evidence. `verification/task-G37.1/review.py` binds runtime/test inputs to
the member's completion commit, so its focused and 869-test regression results
are reused. It also executes the published start-barrier commands literally and
compares 14 views of the repository's real catalogue byte for byte against
pre-feature `671ed56`. The prose review needs structural link/whitespace and
native strict checks, with no new behavioral tests or builds. No full-suite,
platform or release acceptance follows.

## Container start barrier checks (37.01)

`test_start_barriers.py` exercises each container kind through the shared
callables: stored-once declarations, member/gate edges and provenance, and container
`add`/`edit` fields. It covers later members through add placement, container
edit, move, bulk and milestone reorganization; member removal; and sequence
first-item completion, reordering and removal. It also covers simultaneous
unblocking, overlapping containers, joint units, self-reference/cycle/misuse
refusals, stale revisions and 31.07 recorded-acceptance meaning.
`test_start_barriers_cli.py` checks CLI/callable parity, flag validation, shell
completion, `next`/`Project` facade provenance for a barrier-blocked selection,
filtered delivery reports with outside-filter barriers,
interrupted publication with `sync` repair, and a no-barrier differential.
That differential compares fifteen CLI views (including dry-run previews)
byte for byte against pre-feature commit `671ed56` extracted with `git archive`.
Existing entity-prerequisite, milestone, release, sequence, transfer, bulk,
preview, delivery-report, completion, API and shell-completion modules own
affected regressions. These focused checks establish no full-suite, installed
package, platform or release acceptance.

## Typed resolution and task claim gate review (G36.1)

The [Group 36 acceptance review](RESOLUTIONS-CLAIMS-ACCEPTANCE.md) maps both native
definitions and completed cycles to current resolution, claim, legacy and combined
workflow evidence. Bind relevant inputs and original receipts before reusing
36.02's integrated resolution/claim tests and connected source, fresh/reused
launcher and installed-wheel scenarios; the failed initial launcher aggregate
retains its status alongside the later successful repair. Run only missing checks.
The gate's additional ten-row pre-feature next/plan differential and literal public
examples address compatibility and documentation. Prose-only acceptance commentary
uses structural UTF-8/links/anchors, evidence/preservation and strict native checks;
it requires no new behavioral test or build. Inherited native guidance remains
advisory. These results establish no full-suite/platform or release acceptance.

## Cooperative claims qualification (36.02)

`test_claims.py` exercises command/CLI/supported Python parity, joint units,
eligibility, before/at/after controlled UTC expiry, revision/retry refusal,
detached snapshots, claimant-aware/default selection and lifecycle history.
`test_claims_recovery.py` uses real competing processes with lock barriers and
zero loser writes, SIGKILL and expiry, each command's interrupted publication,
native completion/rejection recovery and a ten-row whole-result next/plan
differential against pre-claims commit `8704ef1`. Recomputed malformed recovery
receipts must refuse publication. The existing selection, snapshot, completion,
disposition, lifecycle, API and shell modules own affected shared regressions.

Explicit task acceptance also requires `test_claims_installation.py`: its same
connected multi-agent CLI/Python scenario runs from source, a fresh and reused
launcher, and an isolated offline sdist-built installed wheel. Install
requirements-dev.txt for these builds. Preserve stable source manifests, bootstrap
identity and installed origins, and retain actual command receipts and artifact
hashes. Run these required focused qualifications once inputs are stable; reuse
unchanged results. See [the claim contract](CLAIMS.md). This does not establish
full-suite, platform-matrix, minimum-Python or release acceptance.

## Typed rejection resolution checks (36.01)

`test_rejection_resolutions.py` exercises every resolution through CLI and the
supported Python API, canonical links and refusals, failed-attempt evidence,
explicit amendments, keyed retries/revisions, pre-page register filtering,
legacy rendering, snapshot warnings and removal/restore. It interrupts before
and after every native creation, transition and amendment publication boundary,
then checks exact retry/sync recovery, original event identity and unchanged DONE.
Recomputed malformed receipts must fail without publishing. Existing rejected
authoring, register, inputs, reconsideration, lifecycle and recovery modules own
affected regressions; shared planning/creation/API modules cover the native writer
and schema compatibility. Run the affected modules, reusing unchanged results.
These checks do not require packaging, platform matrices or a full-suite run and
do not establish those broader acceptance claims.

## Native per-task testing guidance (33.01)

The [guidance contract and Codette handoff](TEST-GUIDANCE.md) distinguish running
existing tests, adding tests and explicit acceptance/non-test validation. Omission
inherits the runner's defaults; guidance is advisory. `test_test_guidance.py` owns
create/edit/inspect, dotted/gate IDs, invalid data, detached reads, batch/bulk,
history/lifecycle, recovery, stale/model authoring, comparison and a representative
consumer. API, catalogue, inventory, completion, retained creation/transfer, batch
and bulk owners retain affected regression coverage. Run relevant checks and reuse
valid results. Codette's native prompt-router change remains separately pending;
metadata/local prompts do not prove that branch executes.

## Sequence size gate review (G30.1)

The [sequence size acceptance review](SEQUENCE-SIZE-ACCEPTANCE.md) maps all three
native members to current configuration, final-count authoring, correction and
source/installed evidence. Verify native definitions/cycles/messages and bind
relevant input/report hashes before reuse. Run only missing integration checks;
unchanged member results need no new suite or build. This prose-only review uses
structural links/anchors, UTF-8/whitespace, evidence/preservation checks and native
strict generated/evidence validation, with an explicit no-new-tests rationale.
It establishes no full-suite, minimum-Python/platform or release-artifact claim.

## Sequence size workflow qualification (30.03)

`test_sequence_size_workflow.py` runs the maintained public
[size policy example](examples/sequence_size.py), actual CLI/Python read/refusal
parity, warning publication, a real writer invalidated by changed configuration
and native interrupted bulk/sync/exact-retry recovery. It preserves independent
labels, milestone/release scope, explicit prerequisites and original DONE claims.
`test_sequence_size_installation.py` repeats the same scenario from an offline
sdist-built wheel with verified input hashes/modes, installed origins, no
PYTHONPATH/optional runtime dependencies and unchanged source. Install
requirements-dev.txt before this explicitly required build. Reuse unchanged
30.01/30.02 configuration, sequence, move, planning, bulk and recovery results;
run only missing/affected integration checks. The
[workflow and repair guide](SEQUENCE-SIZE.md#run-a-complete-example) records
reproduction, predicted counts and integrity limits. This scope establishes no
full-suite, platform matrix, minimum-Python runtime or final release acceptance.

## Sequence size admission checks (30.02)

`test_sequence_size_admission.py` exercises actual append, sequence, explicit
planning, move and bulk paths with CLI/Python diagnostics, atomic refusal,
final-only exchanges, allocation/no-op behavior, completed prefixes, both bases,
lowered caps and configuration changes before/under the writer lock. It checks
truthful standalone/composed reopening, interrupted native transfer/bulk recovery,
exact retry and retained-input conflicts. Existing size/configuration, API,
batch, planning/transfer publication and retained legacy receipts own affected
regressions. Reuse applicable passing results; source/installed connected
qualification is owned by 30.03 above. These checks establish no full-suite or release pass.

## Captured read reports (01.16)

`test_captured_reads.py` checks API-v1 parity for status, inventory and
next_task, one capture per read with no writes, and identity retained across a
later publication with cursor recovery. It also covers typed refusals carrying
the snapshot, bounded request and response refusal, and the watch capability.
`test_change_reports`, `test_watch_lifetime`, `test_contract`,
`test_shell_completion` and `test_test_scopes` own the neighbouring CLI and
watch formats. Clients are covered in the sibling queuetie-tui repository:
`test_captured_remote` with its remote browsing, lazy loading and startup
modules, and the loopback-SSH project switching and authoring cases. The
seed-715 SSH writer exercise measures freshness against its <2000 ms budget;
retain failing trials as well as passing ones.

## Sequence size configuration and diagnostic checks (30.01)

`test_sequence_size.py` owns disabled/project-only settings, strict configuration
and round-trip/init preservation, gate/completed counts, lowered limits and
CLI/Python read diagnostics. It exercises final-count warning/enforcement decisions,
no-growth/reducing edits and new scopes, plus actual completion, truthful reopening
and interrupted completion/sync/exact retry without losing evidence. The
[contract](SEQUENCE-SIZE.md) records the evaluator and 30.02's native mutation
integration. Configuration/default/native sequence checks
retain regression ownership. Reuse current results and run only affected paths;
30.03 above owns connected source/installed qualification. No full-suite/platform
or release acceptance follows from these focused checks.

## Label workflow gate review (G29.1)

The [label acceptance review](LABEL-ACCEPTANCE.md) maps all three native members
to current edit/filter/count/view behavior, retained cycles and source/installed
evidence. Bind relevant input/report hashes before reuse; older package inputs
are not new final-artifact qualification. Run only missing integration checks.
This prose-only review uses structural link/evidence/preservation checks and
native strict generated/evidence validation; no new behavior, test or build
requires execution. Full-suite, platform and release claims retain their own scope.

## Connected label navigation qualification (29.03)

`test_label_workflow.py` executes the maintained public
[label example](examples/label_workflows.py), real CLI/Python/generated equality,
milestone/release outside-filter blockers, actual competing writers and native
bulk/view recovery. It checks completed classification preserves original cycles
while a newly declared milestone's acceptance stays pending.
`test_label_workflow_installation.py` repeats the identical scenario from an
offline sdist-built wheel with verified input hashes/modes, installed origins,
no PYTHONPATH/optional runtime dependencies and unchanged source. Install
requirements-dev.txt before this explicitly required build. Reuse current label,
inventory, view and lifecycle results; run only missing/affected bulk and example
checks. The [workflow guide](LABEL-WORKFLOWS.md) records meanings, outcomes and
current-versus-historical limits. No full-suite/platform/release pass is implied.

## Label filtering and grouped reading checks (29.02)

`test_label_reports.py` exercises all/any defaults, Unicode/empty/unknown input,
filter composition, live/archive and off-plan scope, overlapping counts, gate/
implementation/unit distinctions, pre-pagination totals, outside-filter blockers,
captured detached provider-free reads and accepted-history preservation.
`test_label_reports_cli.py` compares actual CLI/Python/generated reports and
checks safe output/links, output ownership, configuration, ordinary refresh and
view interruption/sync recovery. Inventory/frontier, existing labels, delivery,
review/rejected, API, config/view and completion tests retain affected regression
ownership. Reuse current passing cases; a failed development aggregate stays
failed even when unaffected passing cases are reused. 29.03 retains connected
source/installed workflow qualification; no full-suite or release claim follows.

## Incremental label authoring checks (29.01)

`test_incremental_labels.py` owns normalized disjoint delta/replacement intent,
empty/existing/absent no-ops, per-target sets, all-request failure, stale reviews,
actual cooperating CLI writers, mixed model authority, retry/recovery and
completed-task/scoped-gate history preservation. Source/installed CLI/Python
parity uses the same `incremental_labels_scenario.py` through
`test_incremental_labels_workflow.py` and `test_incremental_labels_installation.py`.
The installed owner verifies an offline sdist-built wheel, source hashes/modes,
site-packages origins and optional-dependency absence; install requirements-dev
before that explicitly required build. Existing labels, batch, API, bulk and
completion/model admission checks retain regression ownership. Reuse applicable
passing results, run only changed/affected paths, and do not infer a full-suite,
platform or release pass. Broader label views remain 29.02/29.03 work.

## Supported Python API gate review (G28.1)

The [API acceptance review](PYTHON-API-ACCEPTANCE.md) maps all five members to
current design, native behavior and source/installed evidence. Review native
completion histories and bind relevant inputs/reports before reuse. Run only
missing integration checks; unchanged member results need no new suite or build.
This documentation-only gate uses structural link/evidence/preservation checks
and native strict validation. It creates no full-suite, platform or release claim.

## Supported Python and bulk workflow checks (28.05)

`python3 -B scripts/test.py --pattern test_python_bulk_workflow.py` runs the
maintained public [Python example](examples/python_bulk.py), filtered CLI/API
delivery equality, actual stale/identical cooperating writers and interrupted
bulk recovery. A pending exact retry rechecks history if CLI sync finishes first;
an edit after that sync yields a structured stale retry without overwriting it.
`test_python_bulk_installation.py` repeats the same scenario from an offline
sdist-built wheel with verified hashes/modes, installed import origins, no
PYTHONPATH, no optional runtime dependencies and unchanged source. It also runs
the maintained individual API scenario against that same wheel. Install
requirements-dev.txt before this designated packaging check. Positive-control
provider/UI import guards apply to workflow and CLI children. The
[workflow guide](PYTHON-WORKFLOWS.md) maps promises to existing native regression
owners and records reproduction/limits. Reuse applicable passing evidence;
these checks establish no full-suite, platform matrix or release acceptance.

## Combined catalogue publication checks (28.04)

`python3 -B scripts/test.py --pattern test_bulk_publication.py` checks bulk apply
against actual native storage: final-only graph changes, mixed task/sequence/
milestone intent, retained allocation and exact keys, no-ops, stale review,
competing CLI/Python writers, unlocked model policy and late authority changes.
It injects failures before/after intent, catalogue, settled state, TODO and
configured-view replacements, checks exact retry/sync with native children,
refuses changed/forged recovery inputs and preserves original source/journal
content. The [publication guide](BULK-PUBLICATION.md) records boundary reports
and an executable disposable script. Native transfer publication/composition/
compatibility, milestone publication, preview and API checks retain regression
ownership. Reuse current passing evidence; source/installed workflow qualification
is owned by 28.05 above. This focused scope establishes no full-suite or release acceptance.

## Combined catalogue proposal checks (28.03)

`python3 -B scripts/test.py --pattern test_bulk_preview.py` checks the
[heterogeneous preview](BULK-PREVIEWS.md) against actual native graph/delivery
results: mixed creates/edits/memberships, captured alias rebinding, forward refs,
final-only validity, exact obligations/consent, completed claims, units, ownership,
model policy, read-only/custom-path/CRLF/pending behavior and strict limits. The
1000-create/10,000-reference case counts capture, reservation scan, parsing and
rendering rather than asserting host-dependent timings. Affected native allocation,
batch, transfer graph/composition, milestone and API tests retain regression
ownership. Reuse their results while relevant inputs remain unchanged. This task
does not own the 28.04 publisher or 28.05 source/installed workflow qualification;
no full suite, packaging or platform matrix is required for each proposal edit.

## Supported query and individual-operation API (28.02)

`python3 -B scripts/test.py --pattern test_python_api.py` checks the
[supported facade](PYTHON-API.md): explicit roots, detached/captured reports,
native query and operation parity, revision guards with actual cooperating
writers, provider-free ordinary tracking, model policy and exact native recovery.
`test_python_api_workflow.py` owns the paired source CLI/API delivery scenario;
`test_python_api_installation.py` repeats it from an offline sdist-built wheel
with recorded origins and source/input preservation. Install requirements-dev.txt
for that build check. Shared lock/admission/captured-read/comparison tests retain
their regression ownership. These focused checks establish their recorded scope,
not full-suite, cross-platform or release acceptance; bulk remains later work.

## Supported API contract checks (28.01)

`python3 -B scripts/test.py --pattern test_python_api_contract.py` runs the
test-only protocol cases for the [planned Python facade](PYTHON-API-CONTRACT.md).
They distinguish mixed catalogue intent, provisional references, final-domain
decisions, exact delivery consent, model policy, stale review and retained retry
identity. Domain facts stand for native engine outputs; these checks do not
implement or qualify a working facade, heterogeneous writer or installation.
28.02–28.05 must consume the relevant cases against their actual implementation.

## Milestone delivery gate review (G31.1)

The [delivery acceptance review](DELIVERY-ACCEPTANCE.md) maps all seven members
to their current focused and source/installed evidence. The gate reuses those
results while their relevant inputs remain unchanged, checks native completion
history and strict generated/evidence validation, and runs only missing
integration checks. A documentation-only review needs structural verification;
it does not create a new full-suite, platform or release-artifact claim.

## Connected milestone workflow qualification (31.05)

`python3 -B scripts/test.py --pattern test_milestone_workflow.py` exercises the
connected source CLI/callable migration, explicit ownership adoption, typed
prerequisites, withdrawal, release acceptance and accepted-unit transfer with
native correction/recovery. `test_milestone_workflow_installation.py` runs the
same delivered scenario from an offline sdist-built wheel in an isolated venv;
install `requirements-dev.txt` before that build check. Both run 32 retained
legacy-format cases in their selected interpreter. The
[workflow guide](MILESTONE-WORKFLOWS.md) records reproduction, regression owners,
Group 28 coordination and evidence limits. Reuse applicable member results;
this integration task does not require a platform matrix or full-suite claim.

## Typed prerequisite checks (31.07)

`python3 -B scripts/test.py --pattern 'test_entity_prerequisites*.py'` exercises
every endpoint pair in both directions, gated/ungated/empty sequences, exact
implementation scope, aliases, whole units, cycles, external blockers, final-graph
assignments and delivery composition, stale previews, completed consumers,
retargeted acceptance bindings, frozen evidence and native CLI/callable parity.
Boundary tests cover custom paths, CRLF, derived-view interruption and native
completion recovery. Shared graph, acceptance, transfer, model-authoring,
comparison and completion modules retain regression ownership.

These focused source checks do not establish full-suite, installed-package,
platform or release acceptance. Follow the scope policy below; 31.05/G31.1 retain
broader qualification. See [typed prerequisites](ENTITY-PREREQUISITES.md).

## Delivery and release report checks (31.04)

`python3 -B scripts/test.py --pattern 'test_delivery_reports*.py'` exercises
declared release coverage, omitted gates, external blocker paths outside filters,
mixed ready/blocked work, units/shared references, historical ownership contexts,
separate planning inventories, pagination, detached read-only results, native
CLI/callable parity, hostile text, generated-view consistency/recovery, semantic
comparison and frozen evidence after implementation archival. Shared milestone,
acceptance, transfer, parser, comparison, view and CLI modules retain regression
ownership. Reuse current results under the scope policy below.

See [delivery reports](DELIVERY-REPORTS.md) for the implemented boundary. Focused
source checks do not establish full-suite, installed-package, platform or release
acceptance; 31.05/G31.1 retain broader qualification.

## Combined milestone reorganization checks (31.06)

`python3 -B scripts/test.py --pattern 'test_milestone_reorganization*.py'`
exercises final-graph ownership transfers, joint units, explicit obligation and
consumer acceptance coverage, legacy conversion, completed claims, sequence
ordering, selection and hold reconciliation, native planning/lifecycle history,
CLI/callable parity, stale requests, concurrent writers and publication recovery.
Boundary checks use custom paths, CRLF, configured views and native child records.
Affected transfer, planning, milestone and CLI regressions retain their ownership.

These focused source results do not establish full-suite, installed-package,
platform or release acceptance. Reuse stable results under the policy below;
31.05/G31.1 retain broader qualification. See
[the reorganization guide](MILESTONE-REORGANIZATION.md) for the delivered boundary.

## Scoped acceptance checks (31.03)

`python3 -B scripts/test.py --pattern 'test_milestone_acceptance*.py'` exercises
ready-but-unaccepted gates, zero/multiple verification prerequisites, frozen
member/unit/order/cycle evidence, historical unknown provenance, stale requests,
exact retries, native CLI/callable parity and concurrent CLI writers. It covers
the native completion publication boundaries, semantic receipt reconstruction,
explicit reopening through shared prerequisites and pending intermediates,
sequence-transfer corrections, withdrawal/retirement with retained evidence,
custom paths, CRLF, no-Git provenance and snapshot integrity.

Shared-path regressions belong to the affected journal, completion/recovery,
lifecycle, milestone, sequence-transfer, editor and shell-completion modules.
Reuse passing results while their relevant inputs remain unchanged. These focused
source checks do not establish full-suite, packaging/platform or release
acceptance; 31.05/G31.1 retain broader qualification. See
[scoped acceptance](MILESTONE-ACCEPTANCE.md) for behavior and boundaries.

## Milestone foundation checks (31.02)

`python3 -B scripts/test.py --pattern 'test_milestone*.py'` exercises native
CLI/callable parity, unordered independent work across numeric groups, complete
joint units, ownership adoption/reporting, historical exemptions, ordinary
authoring guards, explicit legacy conversion, current selection, stale previews,
safe rendering and publication interruptions. Legacy state schemas 2–9 and
retained ordinary/compound transfer fixtures are read without mutation; the
unchanged Plymux input remains a legacy catalogue regression.

Existing graph, sequence, planning, configuration, completion, state-storage,
comparison and shell-completion tests retain their ownership. Use affected
modules for shared-path regression checks; the later 31.05/G31.1 qualification
still owns source/installed workflow acceptance. Local focused results do not
establish full-suite, packaging, platform or release acceptance. See the
[milestone guide](MILESTONES.md) for current runtime and later-task boundaries.

## Choose the verification scope

During development, run the smallest checks that exercise changed behavior and
the task's explicit acceptance criteria. Start with the affected test method or
module, then add integration coverage where the change crosses a boundary. Reuse
passing results while the relevant code, fixtures, configuration and environment
remain unchanged; an unrelated prose edit need not invalidate a behavioral test.
Status, completion and commit hooks do not need another test run solely to finish
their bookkeeping.

Documentation, tracker and other changes without executable behavior may need
only relevant structural checks, such as TOML parsing, local-link validation or
`./queuetie check --generated --strict-evidence`. Record why no tests are needed.
This does not waive an explicit task acceptance requirement or require adding
tests for every change. [Native machine-readable guidance](TEST-GUIDANCE.md) from
[33.01](../TASKS.md#todo-33-01) makes advisory decisions explicit; full task
acceptance and this scope policy still apply. Codette's downstream consumer
integration remains separately pending as described in that handoff.

Aim for seconds to a few minutes of routine feedback. That is a scope target,
not a deadline that makes unfinished verification pass. Broaden checks when a
failure, shared behavior change or explicit delivery requirement justifies it.
Run full regression at designated integration checkpoints after substantial
related changes and before a release; do not wait for the entire backlog to end.
Packaging, exact-artifact and platform matrices remain explicit qualification
work. A full suite is not required after each implementation turn.

For example, choose a module matching the change:

```bash
python3 scripts/test.py --pattern test_codex_provider.py
# A specific regression, without running other classes in the module:
PYTHONPATH=src:tests python3 -m unittest test_codex_provider.CodexProviderTests.test_sdk_export_identity_and_signature
```

`--pattern` is a filename filter, not a speed guarantee: some integration modules
build packages or execute hundreds of subprocesses. For broader routine checks use
the maintained scopes below rather than a wildcard.

## Maintained scopes, timings and progress

[`tests/scopes.json`](../tests/scopes.json) assigns every `tests/test*.py` module
exactly one tier. `--scope` selects cumulatively:

| Scope | Runs | Use |
| --- | --- | --- |
| `routine` | routine tier | Ordinary development feedback; in-process and short subprocess checks. |
| `integration` | routine + integration tiers | Changes to shared CLI, worker, provider or qualification behavior. |
| `release` | every module, by complete discovery | Designated checkpoints and release qualification. |

```bash
python3 -B scripts/test.py --scope routine --json-report /tmp/qt-routine.json
python3 -B scripts/test.py --scope integration
```

The routine tier needs only the standard library. Its platform-runner fixture
rows in `test_release_tools` build no package, so they replace only the
setuptools/wheel probe; a test keeps that probe covered (44.11). In the
integration tier, `test_model_cli_workflow_integration` runs only the source and
wrapper modes of `verify_model_cli`, which build no package and skip that probe,
so it needs no build backend either (44.14). Release-tier
packaging modules (the `*_installation`, `*_packaging` and `test_distribution`
owners and the sdist/wheel variants of integration scenarios) and every real
[platform row](PLATFORMS.md) need `requirements-dev.txt` (setuptools >= 68 and
wheel). CPython 3.12+ virtual environments and Homebrew's Python do not bundle
setuptools; without it those modules fail at `No module named 'setuptools'` and
a real row records `setup_error`. Install the requirements into a dedicated
virtual environment, not an externally managed system interpreter.

Each scope's purpose, membership criteria and what it omits are recorded in the
manifest and copied into the report's `selection` (scope, tiers, module list,
excluded counts, `coverage_limits`, manifest SHA-256). Routine and integration
reports use pattern `scope:routine`/`scope:integration` and `complete_scope:
false`; release consumers reject them as complete-suite evidence. A new, removed
or misclassified module stops every scoped run until the manifest is reviewed,
while unfiltered discovery and `--scope release` always include every module, so a
new test can never be silently omitted. Classification is by what a module does
and its measured duration, not by its filename.

Every case row records monotonic `seconds` and `setup_seconds` (the gap since the
previous case, which includes class/module fixtures and teardown); reports add
per-module `module_timings`. Report consumers accept these numeric fields and still
reject other extra keys. `--progress` prints a JSON event on stderr when each
module starts. `--heartbeat SECONDS` (default 60, 0 disables) names a case or
fixture phase that is still running, so slow setup is visible before the final
report. `--hang-timeout SECONDS` (off by default) dumps all thread tracebacks,
publishes a partial report marked `interrupted` with the stalled phase in `hang`,
and exits 124. An interrupt (Ctrl-C) likewise publishes completed cases with
`interrupted: true` and exits 130. Neither is ever a pass. Under
`scripts/run_qualification.py` each module also has a process-group timeout and
cleanup, and `progress.json` lists running modules with their start times and the
seconds of each completed module while the run continues.

Cancellation ownership ([35.05](../TASKS.md#todo-35-05)): an actual OS SIGINT
remains requested by each active suite owner even if a nested helper catches its
`KeyboardInterrupt`. The current case may finish after that catch; no following
case or class/module setup starts. Registered case/class/module cleanups run,
completed outcomes and cleanup errors remain visible, and the owner publishes an
interrupted partial report with exit 130. Module workers retain partial reports
too. Prior signal handlers are restored on return or exception; nested runs do
not carry cancellation into later runs. Library calls outside the main thread
cannot install Python signal handlers and retain exception-based cancellation.

A caught synthetic `raise KeyboardInterrupt` is an ordinary test event, not an
OS cancellation request. Tests that deliberately signal their own interpreter
must use a subprocess, so their control cannot cancel the surrounding suite.
`test_test_scopes.CancellationTests` exercises real signals, fixture boundaries,
nested owners, handler restoration and bounded child-group cleanup without
provider corpora. Run it and the affected runner/entrypoint modules for changes
here; routine cancellation repair does not require a full qualification campaign.
Keep the original interrupted G07.1 archives and their cancellation records
unpassing; these focused checks do not qualify those historical artifacts.

Timings are diagnostics. Behavioral tests do not assert speed limits; tier changes
and consolidations cite before/after measurements from the same host (see
[testing follow-ups](TESTING-PLAN.md)).

Diagnose failures with the affected test or module. Compare that same scope with
an unchanged baseline when necessary, rather than starting another full suite.
Record pre-existing failures and outstanding checks without reporting them as
passes. Do not repeatedly rerun a blocked qualification or repair unrelated
failures as part of a small feature task. The [testing follow-up plan](TESTING-PLAN.md)
records the recursive harness, macOS path and stale release-matrix issues found
on 2026-10-17; they are not resolved by this policy change.

Run qualification against a stable checkout or isolated source snapshot. Edits
during source-preservation checks invalidate that evidence. Avoid overlapping
duplicate broad runs; retain command exit status, logs and scope, and inspect
stalled progress before launching a replacement. A log filtered through `tail`
or `grep` must not hide a failing test command's exit status.

This policy governs routine development across the feature guides below. Their
full-suite commands describe broader reproduction/qualification scopes, not a
requirement to repeat every scope after each edit. Historical completion evidence
and explicit current release/gate acceptance requirements retain their scope.

## Temporary roots and path identity

Fixtures may keep the platform's default temporary spelling (macOS `/var/...`)
or use an explicitly chosen canonical `TMPDIR`; both are supported. Product paths
canonicalize host-managed aliases themselves (see [configuration](CONFIG.md)
and [trust](PROVIDER-TRUST.md)), and arbitrary ancestor symlinks remain refused.
When a test compares a reported project, root, prefix or policy path, compare
canonical identities ([`tests/path_fixtures.py`](../tests/path_fixtures.py)).
Substitutes for values production always derives canonically, such as the
running package directory, must be canonical too. Qualification reports
record the temporary root and policy they actually used. Unexecuted runtime,
OS and architecture combinations remain separate evidence obligations; executed
rows retain the scope recorded in docs/PLATFORMS.md.

## New executables on macOS (43.05)

Tests that copy the launcher, build a virtual environment or write proxy scripts
execute files created moments earlier. On macOS (observed on 26.6) the first
execution of each such unsigned file carrying `com.apple.provenance` waits for a
Gatekeeper scan by `syspolicyd` and XProtect. Under load these scans queue. On
2026-10-21 a temporary `bash-proxy`'s scan ran after its test had already timed
out at 15 seconds, and `amfid` checked a copied launcher's new venv interpreter
33 seconds after its sibling, so 60-second bounds failed intermittently. The same
tests passed later with no code change, inside and outside the agent sandbox.

`scripts/release_support.FIRST_EXECUTION_TIMEOUT` (300 seconds) is the allowance
for one first execution of a new executable. Each new executable is assessed
separately, so a run that makes several first executions gets one allowance for
each (`first_executions_timeout(count)`).

Every test module that copies sources or creates a venv applies it through one
module fixture (44.09):

```python
from first_execution import setUpModule
```

While the module's tests run, every `subprocess.run` (and so `check_output` and
`check_call`) and every `Popen.communicate` or `Popen.wait` timeout, including
those inside scenario runners, goes through `release_support.first_execution_bound`:
- an executable in a temporary directory that the process has not run before
  gets one allowance;
- a copied launcher whose `.venv` does not exist yet gets three
  (`FIRST_LAUNCH_TIMEOUT`): the script, the new venv's `bin/python3.x`, and
  `bin/python`;
- `-m venv` adds one for the new interpreter, which runs `ensurepip`.

A larger bound is never lowered, an unbounded run stays unbounded, and later
runs of the same executable keep their own short bounds. Real stalls still fail
within the allowance. `release_support.run` applies the same bound to a single
call.

`test_first_execution_bounds` checks the bound and requires the fixture in every
module that copies sources or creates a venv, or that uses a script under
`scripts/` that does, directly or through another such script. A provider CLI
test reaches the launchers that `verify_model_cli` creates; 07.01 found the
first, direct-only rule missed them. It exempts `test_release_tools`,
which tests `copy_sources` itself and grants its selected-shell scripts
`first_executions_timeout(2)` explicitly, `test_five_provider_qualification`,
which mocks `copy_sources`, and `test_test_scopes`, which runs the qualification
runner on synthetic trees with the current interpreter.

The fixture cannot reach a scenario's separate driver process. A test that hands
a new installed entry point to such a driver runs it once with `--version`
first, so the driver only sees a warm executable (the claims and milestone
installation tests). Modules from 44.03–44.08 also keep their explicit
`FIRST_LAUNCH_TIMEOUT` and `first_timeout` arguments, which the fixture never
lowers.

In 44.07 (2026-10-23) a copied wrapper's first `--version` took 218 s of wall
time and 0.19 s of CPU; its second took 0.17 s.

A fresh launcher's first run makes three first executions (measured in 44.03 on
2026-10-22, load average 3-4, first run 153 s in total, second run 0.24 s):
1. the copied `queuetie` script: `syspolicyd` `GK performScan` to
   `evaluateScanResult` took 53 s;
2. the new venv's `bin/python3.14`, which runs `ensurepip`: 57 s;
3. `bin/python`, which the bootstrap probes: 35 s. `amfid` assesses it
   separately (`not valid … adhoc signed`) although it is a link to the same
   interpreter.

One 300-second allowance for the whole run was therefore too little under load.
Later executions of the same files keep their short bounds, and the tests'
assertions are unchanged.

The `queuetie` launcher's bootstrap (`scripts/bootstrap.py`) gives the same
allowance to its first probe of a virtual environment it has just created
(found during 44.02: those fresh-launcher tests still failed when the launcher's
own 30-second probe timed out). Probing an existing environment keeps the
30-second bound.

To avoid the delay on a development Mac, grant the terminal application that
runs the tests Developer Tools access (System Settings > Privacy & Security >
Developer Tools). Its processes are then exempt from these scans. If a fresh
executable still exceeds the allowance, look for `GK performScan` and XProtect
entries naming the test's temporary path in `/usr/bin/log show --predicate
'process == "syspolicyd"'`.

## State file layout (43.06)

`test_state_storage` checks the canonical layout:
- scalar lists are written inline, with one compact record per line;
- the output is deterministic and decodes identically;
- `dumps_state` uses it;
- appending a record changes exactly three diff lines: the new record, and the
  previous record's line gaining its comma.

`test_state_storage_integration` checks that read-only commands leave an older
layout untouched, that `sync` rewrites it once into `layout(encoded)` with an
unchanged decoded state, and that a second `sync` changes nothing.

## Storage schema 3 (43.07)

`test_state_storage` checks storage schema 3:
- default per-task context, common and other unchanged pairs, unchanged closures
  and milestone declarations are factored, and restored with identical spelling,
  key order included;
- differently spelled records stay as written;
- eleven malformed forms are refused;
- unknown storage schemas get an explicit upgrade message;
- expanded, schema-1 and schema-2 states, including version-1 delivery records,
  read identically and re-encode losslessly, as schema 3 when they factor.

Reorganization, recovery and publication modules exercise it through real
writes, and the Plymux measurements are in the 43.07 evidence.

## Settled bulk attachments (43.08)

`test_bulk_publication` checks settled version-2 attachments, both freshly
written and converted from a settled version-1 attachment:
- digests and summary are recorded;
- an exact retry is still `already_applied` and returns its operations;
- the first write persists version 2;
- after the edited task is removed, an exact retry is `stale_retry` and a
  different request under the key is `request_id_conflict`;
- nine malformed version-2 forms and a corrupt version-1 event are refused;
- a pending version-1 receipt recovers exactly and then settles.

## Full regression and release qualification

`python3 scripts/test.py` discovers every bundled unittest against local sources,
including expensive integration and distribution checks. Behavioral tests use
the standard library. The source-distribution/wheel installation test also needs
setuptools, declared in requirements-dev.txt; it explicitly skips only when that
backend is absent. The release environment supplies it, so distribution coverage
must actually run. Wrapper and installation tests disable package-index access.

The maintained release entrypoints are:

Platform campaigns assume the private HOME/XDG/TMP and allowlisted environment
prepared in [platform verification](PLATFORMS.md). Missing prerequisites and
unsafe inherited user-state ancestors are setup failures, not passing skips.

```bash
# Individual test outcomes as well as the human log:
python3 scripts/test.py --json-report /tmp/queuetie-tests.json
# One real platform row, including clean source copy and full suite:
QT_BASELINE_ARCHIVES=/tmp/queuetie-baselines python3 scripts/verify_platform.py --bash /bin/bash \
  --workers 4 --timeout 10800 --output /tmp/queuetie-row
# Build and verify exactly what will be delivered:
python3 scripts/build_bundle.py --output /tmp/queuetie-source.zip
QT_BASELINE_ARCHIVES=/tmp/queuetie-baselines python3 scripts/verify_bundle.py /tmp/queuetie-source.zip \
  --output /tmp/queuetie-archive-check  # baseline archive: see docs/RELEASING.md
```

Choose new output paths; existing evidence is not overwritten. The release runner
requires complete, nonempty discovery and zero skips/expected failures as well as
zero failures/errors. It verifies source preservation and records actual Python,
OS, architecture, shell and backend identities. A focused `--pattern` run is useful
during development but cannot masquerade as full-suite release evidence. See
[platforms](PLATFORMS.md) and [packaging](RELEASING.md).

This delivery's per-run logs and results live under `verification/0.17.0/` in the
complete ZIP. The final exact-ZIP report and full log accompany the archive rather
than being inserted into the archive they identify. The embedded
`BUNDLE-MANIFEST.json` binds every packaged input, including retained evidence,
with SHA-256, size and mode. Historical verification results retain their original
scope; they are not claims that later code or unavailable platforms passed.

## Coverage

Compact state-storage checks are in `tests/test_state_storage.py` and
`tests/test_state_storage_integration.py`; run them with
`python3 scripts/test.py --pattern 'test_state_storage*.py'`.
The integration fixture promotes real unplanned work into a large nine-gate
catalogue and checks both exact expanded semantics and a material reduction in
stored evidence. It covers old expanded state, read-only byte/mtime preservation,
idempotent sync, exact keyed retries, interrupted planning and compound-transfer
recovery, and refusal of stale requests or corrupt receipts. TASKS, DONE,
selection history and linked decision/correction identities are checked directly.
These are storage/publication regressions, not a timing benchmark or permission to
replace the existing lifecycle and recovery suites.

`tests/test_state_storage_scale.py` (integration scope, about 30 seconds) bounds
task-state growth from milestone reorganizations at Plymux scale. Its
deterministic fixture has about 1,300 tasks, 124 gates with layered closures, and
eight reflows that each change a few closures and withdraw many obligations under
one decision. Each reflow must store at least ten times less than its expanded
form, and so must an existing expanded state when re-encoded. It prints the
measured sizes (`reorganization-state-growth`, `reorganization-state-reencode`).
A third test retains the same reflows as version-2 records (43.02). Each record
must keep exactly the gates whose closure changed (11 or 12 of 124), and growth is
bounded absolutely:
- expanded growth below 3 MB per reflow (version 1: about 6.9 MB);
- stored growth below 500 KB for the first reflow and below 300 KB after it.
It prints `reorganization-state-growth-v2`.
The milestone reorganization boundary test asserts that recovered states use
storage schema 2.

`tests/test_write_validation_scale.py` (integration scope, a few seconds) times
`sync`, a repeat `sync` and an ordinary edit on a catalogue shaped like Plymux's:
- 1,302 tasks with group gates, each group requiring the previous group's gate;
- 105 milestone gates, and gates requiring 40 milestone acceptances each.
Each command must finish within 5 seconds; before 43.03 they took 11.6 and
13.0 seconds. It also checks that the shared acceptance inputs give the same
scopes and gate set as computing them per gate. It prints the measured times
(`write-validation-scale`).

`tests/test_state_load_scale.py` (integration scope, about a minute) retains
four 500-task bulk proposals, 3.4 MB of state, on the same catalogue. They are
written as before 43.08, with each request retained in full; the measured `sync`
settles them, and the state shrinks more than twentyfold. For `sync`
and an ordinary edit it asserts that:
- each captured state generation is decoded once: the published state and
  the proposed final state;
- each settled transfer event is validated exactly once;
- each command finishes within 10 seconds (each takes about one second);
- a corrupt retained event is still refused.
It prints `state-load-scale`. Its settled-validation tests check that a derived
tracker skips only events byte-identical to what its source validated. An event
changed after validation, an equal event spelled with another key order, and a
smaller set of known identities are all validated again.

The inherited 46 workflow regressions remain in tests/test_workflow.py, adapted
to current command/API spelling. Product, command, removal, Plymux fixture,
wrapper and installation tests are all retained. None is replaced by a planning
check or deleted merely to make sequence ordering pass.

Sequence tests exercise create/edit/remove/inspect, no-Git use, ordered completion
and selection, independent branches, external dependencies, automatic gates,
optional-policy conflicts, completed prefixes, active-work guards, repeated edits,
unknown/retired IDs, invalid CLI combinations, CRLF/Unicode, fenced examples,
reserved structure, custom paths, interrupted publication and concurrent appends.
They assert preservation of task definitions, journal bytes and state when editing
or removing only the sequence container.

Backlog tests validate detailed acceptance/test/boundary text, full recommendation
coverage, nine distinct sequences and explicit optional Group 90. A real subprocess
run creates the entire frozen backlog through 51 public CLI invocations in a
fresh temporary target. Assertions compare its definitions, dependencies, actual
membership and generated TODO with the input. Repeated seeding or orphaned input
is refused without resetting or overwriting a user's project.

Integrity coverage adds lossless journal parsing, strict versus unknown-evidence
policy, repeated identical/no-message completion cycles, ledger corruption,
evidence-first recovery at all five before/after publication boundaries, conflicts
on every captured input, and repeated interruption. Shared-read tests use spawned
processes and explicit pipe barriers rather than sleep-based timing assertions.
Comparison cases cover scheduling metadata, task/sequence order, meaningful prose,
invalid input and byte/mtime preservation. Workflow fixtures now explicitly create
the required journal; interruption assertions inspect pending receipts rather
than treating partial publication as an ordinary readable state.

The test runner is import-safe for spawned workers, preventing child processes
from recursively executing the entire suite. Installed-wheel acceptance combines
handwritten notes, repeated identical completion cycles, a real installed-process
failure injection, sync recovery, strict checks, payload corruption and priority-only
comparison. All those commands run outside the source tree.

Distribution checks inspect every required source input and executable mode,
extract the source distribution, build the wheel from that extraction (not the
development checkout), install in a clean venv, and exercise tasks/sequences
from outside the source tree.
Source distributions include the root self-tracking files, seeder and its frozen
input; wheels contain the reusable runtime package, console entrypoint and optional Bash-completion asset.

Lifecycle coverage adds impact diamonds, unit inheritance, automatic/final gates,
sequence suffixes and optional branches; required rationale and exact decisions;
identical-message completion cycles, manual recheck detection, legacy evidence;
archived identity/CRLF/Unicode/deferral round trips, marker and dependency conflicts,
concurrent restoration, and no-side-effect previews. Before/after fault injection
covers each changed publication stage, exact command and sync recovery, repeated
interruption, changed inputs and semantically altered receipts. History tests cover
same-second ordering, unknown legacy provenance, retained prose and malformed data.
The installed-wheel scenario exercises correction/history with an actual sequence,
completed gate, independent active work and a recoverable process interruption.

Discovery tests exercise all lifecycle/eligibility combinations, detached rows,
validated archive reuse, Unicode/CRLF, literal phrase boundaries, repeated filters,
natural-ID and stable tie ordering, page counts/offsets and invalid combinations.
Dependency tests cover shortest-path diamonds, explicit and derived edge kinds,
sequence order independent of IDs, joint-unit inheritance, completed/removed items,
optional/deferral policy and planner-consistent conditional readiness. The complete
391-task Plymux fixture is inspected without changes.

`tests/discovery_scenario.py` is shared by the source CLI integration test, the
isolated installed-wheel test, and the reproducible gate runner. It creates mixed
pending/done/removed/optional work through commands, checks byte/mtime preservation,
and verifies the hypothetical ready delta against an actual single completion.

The version-specific scripts under verification are retained historical evidence,
not the maintained release entrypoints. Use scripts/verify_platform.py and
scripts/verify_bundle.py for current source and archive verification.

## Scope and limits

Release execution here uses Linux x86-64 and Python 3.13.5. The minimum Python
version and macOS execution remain tracked in 07.01; neither is claimed as having
run in this environment. Native Windows and arbitrary network filesystems are not
supported by the current POSIX-locking implementation. Fault-injection tests show
specific recovery behavior, not universal multi-file atomicity or protection from
all noncooperating editors. See [architecture](ARCHITECTURE.md).

Original Plymux fixtures are unchanged regression inputs. Their historical command
text and implementation evidence do not assert present queuetie capabilities,
and no Plymux application test is run by this project. Negative tests intentionally
exercise invalid arguments, failed dependency installation and injected writes;
those expected outcomes are neither test failures nor skipped tests.


## Capture verification

`test_allocation.py` and `test_capture.py` cover automatic/explicit ID capture,
live and archived numeric reservations, retained anchors, large decimal components,
concurrent callers, interruption candidates, groups/children, optional policy and
sequence appends. `test_text_input.py` exercises stdin/file equivalence, Unicode,
CRLF, empty/invalid/broken input, literal dash filenames, binding changes, and a
real slow-pipe barrier with an independent writer.

`test_authoring.py` uses the bundled deterministic `fake_editor.py` executable.
It checks seed text, private permissions, argv quoting, no implicit invocation,
non-TTY use, cancellation/failure, atomic saves, invalid/nonregular outputs,
unchanged text, cleanup and publication errors, target/lifecycle conflicts,
unrelated writer progress, and delayed allocation. Tests explicitly release
barriers; timeouts are hang guards, not performance assertions.

`capture_scenario.py` combines newcomer capture, retirement, sequences, four
simultaneous additions, stdin, editor completion and concurrent conflict recovery.
The ordinary CLI test and the isolated installed-wheel test run the same scenario.
Fresh-wrapper acceptance exercises the combined release walkthrough;
source and installed-package capture remain in the full suite. The final
counts/outcomes are recorded under verification/0.11.0 rather than assumed here.
Linux execution is evidence only for the recorded interpreter/platform; macOS
and Python 3.11 execution remain pending in task 07.01.


## Waiting verification

`tests/test_deferrals.py` covers indefinite and commit modes, actual Git ancestry,
no-Git and unborn directories, explicit-mode validation, mixed joint-unit waits,
optional/current work, completed and archived histories, schema preservation,
concurrency, and failures before and after state/TODO publication. Earlier commit
expiry regressions now explicitly request five commits instead of relying on the
previous default; those assertions and cases remain in the suite.

`tests/waiting_scenario.py` is the shared real-command acceptance case. The source
CLI integration test, installed-wheel test, and fresh-wrapper gate execute it in
separate disposable projects. It checks no-Git sequence eligibility and retained
notes, unborn repositories, real first-parent merge counting, rewritten anchors,
mode changes, cancellation, and restoration without silently reinstating waits.

The current release evidence is under `verification/0.11.0/`. Earlier exploratory
runs are retained with their actual outcomes; only the final full run is release
passing evidence. Platform execution is limited to the interpreter/OS recorded in
that result. The pending platform-matrix task is not closed by this feature work.


## Command-contract and polish verification

The current `test_contract.py` cases exercise every canonical verb and distinguish
valid empty data, comparison differences, usage errors, identity/prerequisite
failures, publication conflicts, pending recovery, broken pipes and interruption.
Expected errors are assigned codes at their source, not classified by English text.
The editor regressions retain diagnostic output separately on JSON-mode failures
with redirected stderr, exposing the private draft/output paths as structured data.
Interactive editors retain TTY access. JSON success diagnostics do not enter stdout.

`test_previews.py` checks the shared staged-generation path for tasks and sequences,
exact field/message/diff output, no-op and retry cases, no reserved ID, graph and
journal validation, changed inputs, pending recovery, and byte/mtime preservation
including a missing lock file. Previews cannot invoke an editor or finish recovery.

`test_defaults.py` verifies all three settings, partial/builtin fallback, explicit
flag precedence, raw-config preservation, rejection of invalid values, and every
mutation's regenerated TODO. Changing default priority/group affects new items,
not existing task identities or priorities. `test_shell_completion.py` exercises
parser-derived vocabulary, appropriate task/sequence candidates, choices and path
quoting through the real Bash asset, with isolated Python lookup and no bootstrap,
repair, content execution or project writes.

`tests/polish_scenario.py` combines nondefault paths/settings, JSON and human-facing
command responsibilities, previews and actual publication, lifecycle cycles,
completion lookup and journal preservation. The source module and isolated installed
wheel run it through the suite. The older per-version scripts retain their original
results. New release checks use the maintained developer scripts listed above;
they discover all current tests without version-specific hardcoded counts or task
completion assumptions. Development failures remain in the evidence directory
with their actual outcomes and do not count as passing evidence.

## Release tooling and documentation

`test_release_tools.py` verifies individual outcome reporting, incomplete/empty or
malformed reports, real prerequisite checks, shell selection, environment/source
preservation and timeout/interruption handling. `test_bundles.py` verifies complete
manifests, deterministic archive bytes, executable modes, source-drift rejection,
non-overwriting output and guarded extraction of malformed archives. Hashes detect
corruption; they are not signatures or a reason to execute untrusted code.

`tests/release_scenario.py` asserts every canonical verb using only public commands,
including configured paths, Unicode/stdin, previews, dependency errors, lifecycle
history, indefinite waiting, archived restoration, semantic comparison and retained
handwritten notes. `test_docs.py` runs the exact newcomer and maintainer shell
examples against a freshly bootstrapped wrapper and checks maintained local links.
The isolated distribution test repeats those same examples against the installed
wheel built from the sdist. All original scenarios and test methods remain.

Bash completion is shipped for Bash only and uses Bash 3.2-compatible syntax.
Earlier delivery evidence covered Bash 5.2 on Linux; the current campaign's actual
OS, interpreter and system-shell results are recorded in [platform verification](PLATFORMS.md).
The shipped asset does not support zsh or fish.


## UTC-date waiting (90.01)

`tests/test_date_deferrals.py` extends waiting without replacing the original
commit/indefinite tests. The clock seam supplies exact UTC days for leap-day,
before/on/after-boundary, clock-rollback, stable-snapshot and no-forecast-aging
assertions. Offset-aware instants straddle UTC midnight and daylight-saving
transitions without relying on installed timezone data. Other cases cover strict
syntax/calendar validation, mixed work units, history/cancellation, coherent
previews, missing Git, custom paths, CRLF, concurrent writers, external-editor
conflicts and interruption recovery.

`tests/date_waiting_scenario.py` exercises the same public workflow in the source
CLI, a freshly bootstrapped Bash wrapper, and the sdist-built isolated wheel.
It checks labelled distant-future and past dates, sequence blocking, human/JSON
history across modes, restored archives and preserved handwritten notes. No test
changes the host clock, sleeps until a due date, or claims to execute reminders.


## Explicit-set editing coverage

The 0.14.0 additions are `test_batch_edits.py` and `test_batch_integration.py`,
with the shared `batch_scenario.py` additionally executed by the existing sdist/
wheel installation test. All previous test methods remain. Focused development
logs preserve initial fixture mistakes; only complete passing reruns count as
verification. The final suite and archive reports identify exact tested inputs
and execution scope. Real macOS, Python 3.11 and Bash 3.2 acceptance is still owned
by 07.01, not implied by tests on a different Linux/Python/Bash environment.

## Label-set verification (0.15.0)

Run `python3 scripts/test.py --pattern 'test_labels*.py'` for focused labels and
public source/wrapper integration. The existing isolated distribution test now
also runs `labels_scenario.py` using the installed wheel from the extracted sdist.
No old test method or original Plymux fixture is removed. The final release log
reports actually executed counts; real macOS/Python 3.11 rows remain unexecuted.

## 0.16.0 architecture and query regression coverage

`test_graph_scale.py` validates 2,500-task chains without changing the recursion
limit, deep concrete cycle errors and a side-effect-free public CLI check.
`test_planner_frontier.py` compares whole responses with the frozen test-only
0.15.0 scan planner over seeded DAGs, partially completed joint work, all waiting
modes, active selections, both optional-policy modes, gates and sequences, and
the original 391-task Plymux fixture. Structural counters guard preparation work
without imposing host-dependent elapsed-time thresholds.

`test_inventory_frontier.py` compares filters/sorts/pages with the former eager
inventory and checks detailed-row construction counts, lazy wait evaluation,
validated description offsets, CRLF/Unicode/fence fidelity and complete input
validation. `test_context_isolation.py` verifies detached reports and real group
context in the presence of misleading fenced examples.

`hardening_scenario.py` imports a 1,300-task dependency chain through the public
CLI, checks its full forecast and one-item query, verifies group context, rejects
a deep cycle without writes/tracebacks, and records an actual completion. It runs
through the source CLI, fresh Bash wrapper and the wheel built from the extracted
sdist by the existing distribution test. The full suite has 730 cases; executed
counts/outcomes are recorded in the accompanying report, not inferred from this
number. The benchmark driver and raw before/after samples are described in
[HARDENING.md](HARDENING.md).


## 0.17.0 input and history regression coverage

`test_lock_admission.py` and `test_config_admission.py` cover special-file hangs,
nonblocking descriptor admission, changed writer inodes and cleanup.
`test_catalogue_snapshot.py` checks the exact incoming read set, local policy,
configuration rebinding and a real shared-lock barrier. `test_json_boundary.py`
checks shared strict decoding and JSON CLI failures without publication.
`test_journal_index.py` verifies immutable per-generation record indexes, bounded
record traversal, legacy/CRLF evidence, notes, lifecycle and reopening cutoffs.
`input_integrity_scenario.py` runs from the source CLI, fresh wrapper and isolated
sdist-built wheel. See [review and measurement details](HARDENING-017.md).

## Parentage regressions (0.20.0)

`python3 scripts/test.py --pattern test_hierarchy.py` exercises the independent
organizational forest, including 2,501-item deep chains/cycles, a 1,301-item CLI
workflow, concurrency, preservation, archives and scheduling independence.
`tests/hierarchy_scenario.py` runs through the source CLI and the actual isolated
sdist-built wheel in `test_distribution.py`. Focused execution is not a substitute
for complete discovery. Version-specific evidence is in `verification/0.20.0/`.

## Native override contract qualification (13.01)

```bash
python3 scripts/test.py --pattern test_model_override_contract.py
```

This qualifies the normative [format](MODEL-OVERRIDES.md) and
[executor boundary](MODEL-EXECUTOR-CONTRACT.md), not a working model-override
parser or provider. The independent test-only reference consumes the frozen
profile and 88 golden raw-JSON cases in `tests/fixtures/model_overrides/`.
Additional checks cover exact UTF-8 byte boundaries, multiline/BOM preservation,
all surrogate values, remaining scalar controls, hostile comment content,
detached inspection and exact-pair unit aggregates. No network/vendor validation
or production plugin import is required. Task 13.02 must reuse the corpus against
the real parser and add storage integration tests; later tasks own CLI/lifecycle
qualification. Existing full-suite, source/wrapper and isolated sdist-built wheel
tests remain required. Evidence is under `verification/task-13.01/`; the final
exact-ZIP report accompanies the immutable archive rather than being embedded
inside the artifact it hashes.

## Native override production storage qualification (13.02)

```bash
python3 scripts/test.py --pattern 'test_model_override_storage*.py'
```

The real parser/serializer now consumes the unchanged 88-case raw contract corpus.
Coverage includes strict pair shape, duplicate keys, all surrogates, frozen blank
characters, scalar/control preservation, exact decoded UTF-8 budgets, safe comment
encoding, Unicode separators versus physical Markdown lines, ambiguous boundaries,
fenced invalid examples, pretty-printed source spans, CRLF/modes, deterministic
rewrites, ordinary edits/no-ops and rejected current/proposed generations with no
publication. Provider imports/discovery are forbidden during structural checks.

`model_override_storage_scenario.py` also runs through the source CLI, a fresh
wrapper, and the actual sdist-built installed wheel in `test_distribution.py`.
No model authoring flags or provider validation are claimed. Full discovery is
still required; isolated non-root Linux evidence is retained under
`verification/task-13.02/`. Real macOS and minimum-version acceptance remain
independent requirements, not implied by this environment's results.

The existing normalized-label context test now checks ASCII-escaped source JSON
and independently decodes it back to `café`; human/structured label assertions
remain unchanged. This is the explicit metadata-writer encoding change required
by 13.01, not a relaxation of the label normalization contract.


## Atomic model authoring qualification (13.03)

```bash
python3 scripts/test.py --pattern 'test_model_authoring*.py'
```

The 47 focused cases in `test_model_authoring.py` cover add/edit/native API,
whole-pair set/replace/clear/no-op, explicit aliases/batches and invalid target
sets, preview before/after data and unreserved IDs, preserved CRLF/modes/prose,
Unicode/BOM/control/delimiter strings, bounded binary/text streams and partial
UTF-8 reads, file/stdin separation, managed aliases, nonregular inputs and clean
errors. A real pipe barrier permits an independent writer while model input is
blocked. Editor cases test capture-before-editor, failed/invalid drafts,
concurrent target/configuration conflicts and no-op descriptions. Completion
checks cover static model options and paths with spaces, without plugin imports.

`model_authoring_scenario.py` is shared by two source/fresh-wrapper tests and the
existing real sdist-built installed-wheel test. No old test is removed or weakened.
The original 13.03 completion included the complete suite. Its evidence is
under `verification/task-13.03/`; baseline/environment attempts keep their actual
outcomes. This task does not qualify unavailable macOS/minimum-Python rows or
implement provider authoring policy (16.01).

## Native model lifecycle qualification (13.04)

`test_model_lifecycle.py` exercises exact pairs through completion/reopen cycles,
retirement/restoration, old archives, aliases, historical deferrals and selections,
maximum-size Unicode, custom paths, CRLF, file modes, detached project snapshots,
and editor revisions (including sequence closing gates). Provider discovery,
imports and file loading have explicit failure tripwires.

The fault matrix covers every completion/removal/reopen/restore publication stage
before and after writes using both exact command retries and sync. Changed live
requests, changed archived pairs and equivalent-but-different source escaping must
be rejected before recovery writes. Repeated recovery interruption is included.
`model_lifecycle_scenario.py` runs the same public-command acceptance through source,
fresh wrapper and sdist-built wheel, including real process fault injection and a
provider startup guard. No first-party plugin implementation is implied.

Run `python3 scripts/test.py --pattern 'test_model_lifecycle*.py'` for focused
qualification or `python3 scripts/test.py` for full discovery. Results and development
attempts are retained under `verification/task-13.04/`. Platform scope is recorded
per run; macOS and Python 3.11 acceptance remain independently pending.

## Raw model inspection verification (13.05)

`test_model_inspection.py` covers pair-or-null output for each definition builder,
detached nested data, historical versus current requests, exact provider/presence
filters, empty results, sorting/ties/pages, argument failures, and page-only detail
construction. Comparison cases cover pair-only changes, whitespace/line endings,
Unicode normalization, equivalent JSON escapes, invalid incoming data and detached
deltas. Previews exercise add/replace/clear/batch/no-op and derived-file predictions.

Display cases cover controls, C1/bidi characters in hand-edited JSON, code/comment
injection, explicitly truncated compact strings and full maximum-size values.
TODO and all three roadmap projections are checked for exact requests, stale
model-only edits, off-view gates, lifecycle changes and plugin-free regeneration.
`model_inspection_scenario.py` runs identical guarded command workflows against
source, a fresh wrapper and the sdist-built installed wheel. Existing tests remain
in the full suite; [13.05 evidence](../verification/task-13.05/README.md) records
actual commands, counts, environments and limitations.

## Joint-unit model-request qualification (13.06)

`tests/test_model_units.py` compares all short combinations with the unchanged
13.01 reference and every accepted structural fixture. It covers exact strings,
completed members, singleton gates/parents, sequence boundaries, aliases,
membership edits, snapshot/copy isolation, archived non-aggregation and safe
human rendering. Provider-loading/discovery tripwires remain active.

Seeded scheduling matrices compare original output fields against both otherwise
identical no-override graphs and the frozen scan-based planner, including every
wait mode, active selections and optional policy. The existing frontier tests
project out only additive model-report fields; their original reference algorithm
is unchanged. Inventory/status common-field comparisons exclude only the new
addressed-unit report, keeping pagination free of repeated unit expansion.

`model_units_scenario.py` runs the same all-aggregate, partial-completion, explicit
selection/defer/undefer and parent/gate workflow against source, fresh wrapper
and the installed sdist-built wheel. Run `python3 scripts/test.py --pattern
'test_model_units*.py'` for focused work and the complete test command above for
release evidence. Logs, corrections and scope live under
`verification/task-13.06/` in the full source bundle.

## Model publication qualification (13.07)

`test_model_publication.py` adds immutable preflight, field/reference/lifecycle
revision, fresh-generation graph, source binding and automatic-candidate checks.
Pipe-barrier workers demonstrate that a cooperating writer progresses during
preflight; same-field requests conflict while independent fields survive.
Before/after replacement cases exercise complete-pair batch publication across
TASKS, TODO and a configured roadmap, with exact edit retries and sync; additions
retain duplicate/candidate behavior and no inferred transaction rollback.

`model_publication_scenario.py` repeats real slow-stdin conflicts and alias
retargeting against source, fresh wrapper and sdist-built installed wheel, with
provider-loading tripwires and exact modes/CRLF/no-ops. The final delivery's
actual results are under `verification/task-13.07/`; the full original tests and
fixtures remain. No additional platform is claimed merely by adding these tests.


## Integrated native model qualification (13.08)

`model_structural_scenario.py` exercises all native authoring, inspection,
comparison and lifecycle responsibilities in one shared CLI workflow, including
custom paths, optional work, every joint agreement state, editor composition,
legacy absence and exact historical requests. It runs from copied source, fresh
wrapper and an isolated sdist-built wheel without provider work. All earlier
model scenarios and installed acceptance cases remain in the suite.

`test_model_structural_guard.py` proves that per-process/per-invocation tripwires
catch imports, filesystem discovery, entry-point lookup and network attempts;
real broken candidate files and distribution metadata exercise plausible lookup
locations. Runner/ownership tests reject incomplete evidence and stale regression
references. The checked matrix lives in
`tests/fixtures/model_overrides/structural-coverage.json`.

```bash
python3 scripts/test.py --pattern 'test_model_structural*.py'
python3 scripts/verify_model_metadata.py --output /tmp/queuetie-model-qualification
```

Use a fresh output directory. The second command records every scenario command
and actual result for all three launch forms; it is focused qualification, not a
replacement for the full suite or exact-ZIP checks above. See
[model qualification](MODEL-QUALIFICATION.md) for boundaries and reproduction.


## Native model acceptance gate (G13.1)

The [gate crosswalk](MODEL-ACCEPTANCE.md) maps every 13.01–13.08 requirement to
its preserved regression owner and documents the source/wrapper/sdist-built-wheel
acceptance commands. Gate evidence checks all owned test cases against the actual
full-suite report, unchanged qualified inputs, every real workflow phase and the
strict generated/evidence check before invoking queuetie completion.

No second native workflow or replacement regression suite is introduced by this
gate. Existing concurrency, recovery, negative-validation, guard positive-control
and differential-planner tests remain in the complete suite. Recorded runs and
limitations are under `verification/gate-G13.1/`; exact-ZIP verification is adjacent
to the delivery so it cannot invalidate its own archive hash. Only G13.1 is closed;
07.01/G07.1, provider work and full release qualification remain independent.


## Provider SDK contract (14.01)

`test_provider_sdk.py` covers public types, duck-typed implementations, required
members and exact primitive types, registration identity, independent bounded
version/schema tokens, unsupported APIs, strict synchronous call signatures,
annotation strings, mutable descriptors, error classes and plugin-free ordinary
imports. SDK containers are explicitly not mistaken for validated model outcomes.

`test_provider_sdk_integration.py` and `provider_sdk_scenario.py` exercise one
trusted external fixture via explicit file loading and a standard-library
EntryPoint object. Source, the newly bootstrapped wrapper's interpreter and the
existing sdist-built isolated-wheel test use the same scenario. It verifies exact
raw text/configuration, expected and unexpected failures, installed origin and
`py.typed` packaging with no new runtime dependency. It does not claim registry
discovery, approvals, worker containment, live provider calls or the future
14.07 conformance toolkit. Full-suite installation assertions are retained.

See [SDK documentation](PROVIDER-API.md) and [task evidence](../verification/task-14.01/README.md).
Syntax checks using the 3.11 grammar do not substitute for running that interpreter;
platform execution is reported separately and unrelated platform tasks remain open.


## Strict provider result qualification (14.02)

`test_provider_results.py` checks exact JSON types, object roots, finite numbers,
fixed integer limits, Unicode/duplicate keys, cyclic/shared/wide/deep structures,
wire/canonical byte budgets, diagnostic types/spans, all six outcomes and reasons,
mutation isolation, expected/unexpected failures and attempted terminal controls.
`test_provider_transport.py` checks the versioned reply schema, complete identity,
correlation and exact raw-request binding, optional offsets, malformed/oversized
messages and a deterministic node-replacement corpus. Hostile SDK containers do
not become successful descriptions or invalid-spec diagnoses.

`provider_results_scenario.py` and `test_provider_results_integration.py` exercise
the same code from source and a new wrapper interpreter. The preserved isolated
sdist-built-wheel acceptance test also executes this scenario, checks module origins
and verifies all three new modules are packaged. No provider or worker runs and no
new CLI flag is implied. See [result contract](PROVIDER-RESULTS.md). The complete
suite remains the release gate; focused checks do not substitute for it.


## Selected provider workers (14.03)

`test_provider_worker.py` runs actual isolated children for file and package
candidates: approval denial, exact input, detached configuration, stderr/stdout
separation, binary writes, import/parse/contract failures, source-byte changes,
old pyc, module-root isolation, inherited handles, child exits/signals and basic
fixed guards. `test_provider_worker_protocol.py` adds strict control/frame tests
and real malformed peers, including handshake/identity failures, premature
results, duplicated/truncated/trailing messages and nonzero post-result exits.

`provider_worker_scenario.py` and `test_provider_worker_integration.py` qualify
clean host JSON and module origins from source and a fresh wrapper. The existing
isolated sdist-built-wheel test executes the same scenario and verifies the three
new runtime modules are packaged. These checks are added to, not substituted for,
the inherited SDK, result-boundary and structural tracker workflows. See
[workers](PROVIDER-WORKERS.md) for semantics and scope. The full source and final
ZIP results remain the release evidence; configurable ceilings and comprehensive
OS/process-tree qualification is extended by 14.04; the existing platform tasks remain independent.


## Bounded worker cancellation and cleanup (14.04)

Run `python3 -B scripts/test.py --pattern 'test_provider_limits.py'` for captured
policy and `python3 -B scripts/test.py --pattern 'test_provider_worker*.py'` for
workers, protocol, limits and process-tree integration. The full suite remains
`python3 -B scripts/test.py`; no prior assertion or scenario is replaced.

New tests cover user/project ceilings, invalid/unlimited settings, tiny and exact
budgets, near-1-MiB replies, UTF-8 requests, simultaneous binary streams, partial
versus truncated captures, every execution phase, prelaunch/in-flight cancellation,
actual host SIGINT, repeated cleanup interrupts, startup errors and repeated FD /
waitable-child checks. A clock barrier verifies that result handling cannot reset
or escape the original deadline without benchmarking host speed.

The shared `provider_worker_limits_scenario.py` runs six real process-tree cases
in source, fresh wrapper and the isolated sdist-built wheel. It verifies KILL of
TERM-ignoring descendants, leader-before-child exit, leftovers after success,
flooding, interruption and an intentionally escaped child cleaned up by the test.
Only its disposable Linux supervisor enables subreaping; production never changes
the caller's reaping policy. See [limits](PROVIDER-LIMITS.md) for exact OS limitations.
The supervisor installs Python's default SIGINT handler itself (44.04). A
non-interactive shell starts background commands (`cmd &`) with SIGINT ignored,
and Python keeps that, so the interruption case would otherwise fail whenever
the tests run in the background. A worker that misses the start barrier is
reported as "fixture barrier not reached", never as a lost interrupt.


## Mandatory bundled provider discovery (15.01)

`test_provider_discovery.py` checks package-relative mandatory roots, disabled
visibility, exact immutable/detached location records, deterministic explicit-root
composition, missing/unsafe/unreadable roots, no candidate source reads/imports,
safe file names, symlinks/FIFOs/sockets, mid-scan failure/replacement and descriptor
cleanup. Broken source, missing dependencies and poisoned initializers remain
metadata rather than errors from executing them.

`provider_discovery_scenario.py` is shared across relocated and symlinked source,
a fresh/reused wrapper, actual offline editable installation, and the existing
sdist-built isolated wheel test. It exercises six cases, a positively checked
import guard, `--root` elsewhere, disabled candidates, untrusted lookalikes,
empty/missing roots and restoration of all temporary installation fixtures.
`test_distribution.py` additionally asserts the conventional package is shipped.
The implementation adds no production providers or provider CLI commands.
See [bundled discovery](PROVIDER-DISCOVERY.md) for reproduction and boundaries.


## Captured user/project file discovery (15.02)

`test_provider_file_locations.py` covers XDG fallback and invalid settings,
missing homes, captured project roots/environment/generators, safe filenames,
ordinary files, resolved deduplication with all origin requests, hard links,
symlink escapes, changed ancestors, no-source-read guards, failed scans and
resource cleanup. Rejected escape requests cannot suppress independent valid
registries. Existing bundled discovery assertions remain unchanged.

`provider_file_locations_scenario.py` runs six identical cases from relocated
source, a fresh/reused wrapper, an actual offline editable installation and the
sdist-built installed wheel. It leaves package inputs unchanged and includes
ordinary CLI no-discovery assertions and a positive-control source-read guard.
Run `python3 scripts/test.py --pattern 'test_provider_file_locations*.py'` for
affected location behavior. Add `test_distribution.py` when installed-package
behavior needs qualification; schedule the complete suite at a regression checkpoint.
See [file-provider locations](PROVIDER-FILE-LOCATIONS.md) for the precise boundary;
passing these tests does not claim trust, entry-point or provider CLI integration.


## Installed entry-point verification (15.03)

`test_provider_entry_points.py` exercises strict registration and distribution
metadata, immutable source/dependency-declaration receipts, duplicate installations,
active environment/absence diagnostics, limits, changed inputs, special files,
ZIP/legacy sources, and combined bundled/file/installed reporting. Guarded listing
must not load a plugin, call an arbitrary metadata finder, start a process, or use
a network. Source-content hashes are deliberately not inferred from RECORD.

`provider_entry_points_scenario.py` builds two actual tiny provider wheels and
installs them only in isolated test setup. Source and fresh/reused wrapper tests
and the existing sdist-built-wheel acceptance all run that same scenario. A
second interpreter lacking those installations reports scoped absence; duplicates,
malformed registrations and declared missing dependencies remain explicit. Live
no-load guards and an actual sentinel-producing import serve as positive controls.
All prior assertions remain in place. See [entry points](PROVIDER-ENTRY-POINTS.md).

## Provider registry selection (15.04)

`test_provider_registry.py` covers all bundled/file/installed source combinations,
exact binding, trust separation, stale/disabled/mismatched references, explicit
external replacement, no fallback, duplicate identity conflicts, order invariance,
partial discovery, mandatory-root and origin consistency, detached snapshots and
provider-free selection. Real file and installed-target workers reject a mismatched
provider declaration before invoking its parser.

`provider_registry_scenario.py` is shared by `test_provider_registry_integration.py`
and the existing installed-wheel distribution test. It explicitly builds/installs
one fixture provider wheel and exercises ten checks across all three origins in
copied source, a fresh/reused wrapper and an actual sdist-built queuetie wheel.
No fixture installation is part of production discovery/selection. Guard positive
controls, actual selected worker execution, stale bindings and ordinary raw model
authoring verify the API boundaries. Fixtures do not alter retained source inputs.
See [provider registry](PROVIDER-REGISTRY.md) for interface/reproduction commands.

## Provider artifact trust acceptance

[Provider trust](PROVIDER-TRUST.md) documents the focused state/race/worker tests
and a shared real-provider-wheel workflow for source, wrapper and installed-wheel
environments. All inherited suites remain required. The task 15.05 qualification
may shard whole test modules into separate source copies; its report must prove
that every discovered test ID ran exactly once with no skips or failures.


## Native provider configuration (15.06)

`test_provider_configuration.py` qualifies the strict table schema and bounded
TOML input, every precedence layer, provider-isolated exact data, user ceilings,
credential-like/authority rejection, detached fingerprints, changed/absent sources,
unsafe user files and provider-free ordinary config/CLI behavior. The eight-case
`provider_configuration_scenario.py` is reused by source/fresh-wrapper tests and
`test_distribution.py` against its verified-sdist-built installed wheel. It captures
native files, explicitly approves a real provider, checks exact worker settings and
semantic config failures, and exercises stale input and six ordinary CLI commands.
See [configuration contract](PROVIDER-CONFIGURATION.md) for scope and reproduction.


## Lazy provider resolution (14.05)

`test_provider_resolution.py` exercises actual selected worker calls, every outcome,
precise binding diagnostics, stale configuration/approval/source handling,
non-fallback across trusted competitors, unapproved lookalikes, provider-only
settings, detached provenance and report bounds. Real parser cancellation and
source-change fixtures coordinate through sentinels rather than performance
thresholds. Absence/inspect/skip and ordinary CLI paths retain no-load guards.

`provider_resolution_scenario.py` is one twelve-case real-wheel workflow shared
by source/wrapper tests and the existing verified-sdist-built installed-wheel test.
It covers installed, project-file and bundled providers, captured helpers,
reapproval, native bindings, revocation and task versus standalone inputs. No
first-party implementation is substituted by a fixture. See the
[resolver contract](PROVIDER-RESOLUTION.md) and `verification/task-14.05/` evidence.

```sh
python3 -B scripts/test.py --pattern 'test_provider_resolution*.py'
# Full regression checkpoint only; see the scope policy above.
python3 -B scripts/test.py
```

## Invocation-local deterministic reuse (14.06)

```sh
python3 -B scripts/test.py --pattern 'test_provider_invocation*.py'
python3 -B scripts/test.py --pattern 'test_distribution.py'
```

`test_provider_invocation.py` counts real approved workers for repeated, concurrent
and distinct requests; covers changed grants/artifacts/configuration, post-check
races, eviction/clear/close, transient outcomes, detached results and bounded large
inventories without performance timing thresholds. The shared ten-case
`provider_invocation_scenario.py` builds an actual plugin wheel and exercises all
three origins under copied source, fresh/reused wrapper and the sdist-built installed
queuetie wheel. It also verifies provider-free ordinary CLI and shared task requests.
See [invocation contract](PROVIDER-INVOCATIONS.md) and `verification/task-14.06/`.

## Provider-author conformance and shipped examples (14.07)

The [conformance guide](PROVIDER-CONFORMANCE.md) documents the public data-only
suite and explicit checks. `test_provider_conformance.py` tests corpus bounds,
complete preflight validation, expected success/rejection/configuration failures,
exact diagnostics/types/raw strings, API/identity/version failures, fresh-worker
nondeterminism, trust freshness, cancellation, timeouts and safe listing.
`provider_conformance_scenario.py` builds an actual example sdist/wheel and runs
the shipped 14-case token and 19-case JSON corpora in source/wrapper/installed
queuetie environments. `test_distribution.py` verifies examples in the queuetie
sdist and excludes their registrations from the queuetie wheel. No model calls,
network verification, automatic approval or first-party stand-ins are introduced.

## Public provider administration (15.07)

```sh
python3 -B scripts/test.py --pattern 'test_provider_admin*.py'
python3 -B scripts/test.py --pattern 'test_provider_inspection.py'
python3 -B scripts/test.py --pattern 'test_distribution.py'
```

`test_provider_admin.py` checks every public action and pure JSON/human streams,
metadata-only source-read/import tripwires, recorded trust versus fresh approval,
artifact review/fingerprint binding, disappeared-code revocation, separate broad
directory policies, scope/error handling, stale configuration and unchanged task
bytes. `test_provider_inspection.py` runs real workers and hostile protocol peers
with a separate no-model exchange, ensuring no parser call and bounding identity,
time, output, cancellation and cleanup failures.

`provider_admin_scenario.py` exercises the same ten-case public-CLI workflow under
copied source, the actual fresh/reused wrapper and an isolated installed queuetie
wheel. It builds the JSON example through a verified sdist into a real installed
plugin wheel, checks all three discovery origins, runs both shipped conformance
corpora, approves/revokes actual manifests and proves an ignored import tripwire.
The installed-distribution acceptance is additive. Exact public-vocabulary tests
now include 18 commands: the original 17 tracker verbs plus `providers`. The
structural model qualification still exercises all 17 tracker verbs with its
provider-free tripwires; it must not pretend the explicitly requested provider
administration family is provider-free.


## Bundled discovery installation qualification (15.08)

[Five-mode qualification](PROVIDER-DISCOVERY-QUALIFICATION.md) now exercises the
same native configuration, metadata-only inspection, registry and recorded-trust
workflow under source, relocated source, editable installation, sdist-built wheel
and the actual fresh/reused wrapper. Test-only broken bundled providers are
injected before packaging into disposable copies, never into the shipped runtime.

The maintained `scripts/verify_provider_discovery.py` records build and CLI
commands, code-origin and artifact checks, per-process guard receipts, six
positive controls, and complete phase accounting. The new
`test_provider_installation*.py` modules cover the shared workflow and reject
incomplete evidence. Existing focused path, entry-point, registry, trust,
configuration and administration tests remain required and unchanged.

This task adds qualification tooling, not automatic model validation, production
provider implementations or a sandbox. G15.1 and whole-product/platform gates
remain separate. See the linked guide for reproducible commands and limits.


## Integrated provider runtime qualification (14.08)

[Runtime fault qualification](PROVIDER-RUNTIME-QUALIFICATION.md) combines a
26-condition hostile corpus, actual resolver calls, public administration,
provider-free ordinary tracking, bounded invocation reuse and scoped process-tree
cleanup under source, fresh/reused wrapper and sdist-built wheel installations.

`python3 -B scripts/verify_provider_runtime.py --output /tmp/qt-runtime-evidence`
records exact outcomes, original raw pairs, worker/discovery counts, capture and
teardown observations, actual-PID audit receipts and six positive guard controls.
`python3 -B scripts/test.py --pattern 'test_provider_runtime*.py'` runs its focused
regression tests; all earlier worker/registry/conformance tests and the complete
suite remain required. No timing benchmark, live model call, security-sandbox
claim or unexecuted-platform acceptance is implied. Gates G14.1/G15.1 and task-model
validation policy integration remain separate work.


## Provider runtime acceptance gate

[G14.1](PROVIDER-RUNTIME-ACCEPTANCE.md) maps the eight runtime members to concrete
regression owners, fixtures and failure boundaries. Its review reconciles actual
passing case records against the full discovered suite and current input hashes,
and checks actual source, wrapper and installed-wheel runtime qualification. It
does not substitute historical counts for current execution or close untested
platform rows. Full logs, per-case outcomes and the checked crosswalk live under
`verification/gate-G14.1/`; final-archive results accompany the verified ZIP.


## Discovery acceptance and planning backlog update

[G15.1](PROVIDER-DISCOVERY-ACCEPTANCE.md) links each discovery/trust member to
maintained tests and the actual five-installation scenario. Current source-suite
case identities, fixture/source hashes and command outcomes are recorded under
`verification/gate-G15.1/`. The separately requested future-work catalogue is
recorded in `verification/planning-backlog/`; it verifies creation through public
commands, exact new memberships/dependencies, all-new-pending state and preservation
of previous definitions, history and policy. The [planning design](PLANNING-LIFECYCLE-PLAN.md)
is an implementation plan, not a tested runtime capability. Final-archive checks
are described with their actual scope in the adjacent delivery report.

## Model authoring policy acceptance (16.01)

`test_model_validation.py` qualifies the policy/outcome matrix and real worker
acceptance/rejection, exact data, no partial batches, no-op revalidation, previews,
editors, lifecycle independence, malformed input, diagnostics and unlocked
publication. `test_model_validation_integration.py` and the additive distribution
scenario run the same real CLI workflow against source, fresh/reused wrapper, and
the installed wheel built from the verified sdist. Existing structural-only
qualification requests now explicitly use skip; their audit guards remain active.
See [MODEL-VALIDATION.md](MODEL-VALIDATION.md).

## Explicit model inspection acceptance (16.02)

`test_model_resolved_inspection.py` covers opt-in reports across status, filtered
inventories, complete context/units, sequences, trees, dependency/impact/history,
plan/ready, next and explicit select. Assertions retain raw/native metadata, exact
strings, historical requests, original scheduling and ID-only behavior; they
exercise trust/configuration/worker failures as successful inspection data,
absence fast paths, import guards and their positive controls, output isolation,
detached repeated results, out-of-lock post-selection execution and final policy
freshness. The task 13.05 raw-inspection suite remains unchanged.

`test_model_resolved_inspection_integration.py` and the additive distribution test
run the same 22-command workflow under copied source, a fresh/reused wrapper and
an installed wheel built from a verified sdist. The workflow checks raw/derived
separation, reviewed authorization, invalid member requests, partial inventories,
archives, completed members, ID-only rejection and no persisted descriptions.
See [resolved inspection](MODEL-RESOLVED-INSPECTION.md) for reproduction.


## Standalone model description acceptance (16.03)

`test_model_describe.py` exercises exact inline/file/stdin capture, byte limits,
short reads, invalid UTF-8 and nonregular files, explicit-only project scope,
mandatory bundled discovery, user sources, ambiguity/bindings, trust/configuration
failures, strict outcomes, interruption, worker limits, safe output and late
configuration changes. It compares the raw/resolution structure with task
inspection and guards provider-free help/version/static completion.

`test_model_describe_integration.py` and the additive distribution test run the
same 25-command workflow under copied source, the actual fresh/reused wrapper,
and an isolated wheel built from a verified sdist. A cold wrapper's first command
is standalone description; its existing environment bootstrap is distinguished
from tracker/trust/cache writes. Successful and unsuccessful inspections preserve
file bytes, names, modes and mtimes. Native approval commands are explicit fixture
setup, never incidental effects of description.

The fixed-vocabulary tests now require 19 public verbs. Shared contract and release
walkthrough scenarios also execute `model describe` and check its typed result and
no-write behavior; all previous assertions and commands remain. Historical task
15.07 counts above describe that earlier snapshot, not the current vocabulary.
Focused and full-suite commands are in [MODEL-DESCRIBE.md](MODEL-DESCRIBE.md).
Qualification records for this implementation are under `verification/task-16.03/`.


## Catalogue model-check acceptance (16.04)

Run `python3 -B scripts/test.py --pattern 'test_model_checks*.py'` for focused
coverage, and `python3 -B scripts/test.py` for the complete inherited suite.
The tests cover all request scopes, completed/optional work, exact archived pairs,
all four aggregate states, non-strict warnings/strict errors, multiple failures,
shared-pair worker reuse, diagnostic spans, complete failure envelopes and counts.
They assert plugin-free ordinary/unit-only checks, unchanged scheduling and files,
static help/completion, structural-first failure, unlocked captured inputs, setup/
late-configuration failures, timeouts and interrupts.

`tests/model_checks_scenario.py` runs the same actual command workflow against
copied sources, a real fresh/reused wrapper, and the isolated wheel built from the
source distribution. Successful and failed reads preserve names, bytes, modes and
mtimes. Unit agreement and provider interpretation are asserted independently;
archive interpretations never become historical completion claims. See
[model checks](MODEL-CHECKS.md) and `verification/task-16.04/` for the executed
scope/results. The final archive's verification is stored outside that archive.

## Model presentation and completion (16.05)

Run `python3 scripts/test.py --pattern 'test_model_presentation*.py'` for affected
focused and source/wrapper cases. Use the full suite at regression checkpoints.
The installed-distribution
test runs the same scenario against its wheel and Bash asset. Coverage includes
armed malicious provider sentinels, file and installed entry-point metadata,
no artifact/trust/worker access during completion, parser-derived help/options,
project-free standalone scope, repeated directories, stored unknown providers,
labels/paging/tree boundaries, terminal-safe full/raw/resolved output and known
credential/configuration/worker-chatter guards. Evidence and any exploratory
failures are retained in verification/task-16.05; later qualification results
identify their exact source scope. No inherited test case is removed.

Task 16.05 also includes `test_model_readline_completion.py`: ten regression cases
cover literal byte-cursor reconstruction and actual Tab-key insertion through a
Bash pseudo-terminal. This exercises Readline's real equals/colon word splitting,
quoted roots, escaped filenames and replacement prefixes rather than assuming
that synthetic COMP_WORDS arrays reproduce interactive behavior.


## Finalized model CLI contract (16.06)

`test_model_cli_contract.py` asserts version-1 field/reason snapshots, exact
stdout/stderr placement and final-newline framing, canonical command identity,
complete authoring/check/describe failure data, typed provider/config/trust/artifact
categories, and message-independent classification. It also tests early and typed
interrupts, buffered parser EPIPE, shared writers and readable escaped human errors.
The snapshot is `tests/fixtures/model-cli-contract-v1.json`; it freezes field
presence and machine vocabulary, not dynamic host IDs or arbitrary plugin schemas.

`model_cli_contract_scenario.py` is used by copied-source, fresh/reused-wrapper,
and installed-wheel acceptance. It runs local reviewed/approved fixtures with
binary/JSON-looking chatter on both worker streams and unrelated exception text.
It checks real successful/failed inspection, standalone policies, complete live/
completed/archived checks, batch authoring, malformed configuration/trust, five
file-barrier host SIGINT paths and seven closed-pipe paths. No network/provider
credentials are used, and all read-only commands preserve bytes/modes/mtimes.
The installed scenario is added to the inherited distribution test; none of its
existing scenarios or assertions is removed.

The inherited provider-configuration scenario intentionally changes its precise
non-conflict error expectation from `invalid_data` to the finalized
`provider_configuration_failed`; its rejection, no-echo and conflict checks remain.
Other inherited test identities and assertions are retained. Development failures,
complete per-case reports, installation records and preservation evidence are under
`verification/task-16.06/`. Final exact-ZIP evidence accompanies the immutable ZIP,
rather than changing that ZIP after it has been verified. Executed platform scope
is recorded in those reports; unexecuted gates are not marked complete.


## End-to-end model CLI integration (16.08)

The maintained `scripts/verify_model_cli.py` runner exercises one continuous
local-provider lifecycle in source, fresh/reused wrapper and isolated sdist-built
wheel. See [the qualification contract](MODEL-CLI-QUALIFICATION.md) for commands,
audited offline boundaries, exact evidence fields and platform limitations. Its
focused reports do not replace `scripts/test.py` complete-suite qualification.


## Task 25.03: complete transfer graph and delivery effects

The [graph-analysis contract](SEQUENCE-TRANSFER-GRAPH.md) is covered by real parsed
25.01 examples and adversarial cases in `test_sequence_transfer_graph.py`, review
and older-writer compatibility cases in `test_sequence_transfer_graph_freshness.py`,
and source/fresh/reused/installed execution in
`test_sequence_transfer_graph_integration.py`. The shared scenario checks native
completed gates and selection, exact consent refusal, changed-gate staleness,
an actual cross-sequence diamond transfer, exact retry and a typed cycle.

```bash
python3 scripts/test.py --pattern 'test_sequence_transfer*.py' \
  --json-report /tmp/queuetie-transfer-tests.json
```

This focused command can verify affected transfer behavior during development.
It does not claim complete `scripts/test.py` discovery or exact archive
verification at release checkpoints. The task's records live under
`verification/task-25.03/`; earlier verification remains historical. No compound
lifecycle publication or public move adapter is claimed by these checks.

## End-to-end sequence-move qualification (25.06)

The [qualification guide](SEQUENCE-MOVE-QUALIFICATION.md) connects the mixed-state
CLI workflow, real process termination and competing recovery commands to the
retained transfer, graph, composition, editor and legacy sequence tests. The same
connected workflow executes through source, fresh/reused launcher and an isolated
wheel built offline from its sdist. Run `python3 scripts/test.py` for all cases;
the focused `test_sequence_move_qualification*.py` pattern runs the added cases.

`verification/task-25.06/` records actual complete-suite outcomes, source and case
preservation, environment prerequisites and native tracker progress. The archive
verifier binds the full execution to a fresh extraction and runs the qualification
cases and ordinary walkthrough again. Only actual executed platforms are recorded.
Task 25.06 completion does not complete G25.1 or the later public planning workflows.


## Atomic sequence-move acceptance (G25.1)

The [acceptance guide](SEQUENCE-MOVE-ACCEPTANCE.md) documents the maintained
`check_sequence_moves.py` requirement/fixture/test map, complete-suite binding,
negative evidence-checker cases and native gate closure. Static map validation
is not an execution result. The G25.1 full run executes every inherited and new
case; source, wrapper, installed-wheel, recovery and legacy sequence coverage
remain required. Current outcomes and commands live in `verification/gate-G25.1/`.

The archive verifier extracts to a private temporary directory, checks complete
manifest and source identities, validates native gate/sequence closure, and runs
real packaged workflows. Trust stores must have safe owned ancestors; permission
and provider-trust checks are not relaxed for a writable workspace directory.


## Native unplanned capture (26.01)

The `test_unplanned_capture*` modules exercise direct capture, organization,
closed gates, retained metadata/history, bounded CLI/editor input and the
source/fresh-reused-launcher/offline-sdist-wheel workflow.
`test_unplanned_creation_recovery.py` covers typed pending creation publication,
reconstruction and refusal of conflicting or forged inputs. Existing planning,
sequence, model, authoring and installation regressions retain their ownership.

Run `python3 -B scripts/test.py --pattern 'test_unplanned*.py'` for the added
coverage, then the complete maintained suite. Actual per-case results, commands,
input preservation and final artifact checks are retained under
`verification/task-26.01/`. Task completion follows the full passing regression
and native strict checks; later sequence members and G26.1 retain their own work.


## Explicit planned/unplanned commitments (26.02)

The `test_unplanned_commitment*.py` modules qualify the public adapter over the
native transition/recovery engine. Tests cover complete explicit batches, exact
cleanup and gate effects, fresh placement, no-ops, retries, history, model and
input preservation, provider-free execution, safe output/completion, stale
reviews, independent edits and racing/killed real processes. Both directions run
before and after every real publication boundary, through exact retry and sync.

`unplanned_commitment_scenario.py` runs the same connected public workflow under
source, fresh/reused launchers and an isolated offline sdist-built wheel. The
installed mode checks the operation's site-packages origin without a source
PYTHONPATH. See [the feature guide](UNPLANNED-COMMITMENTS.md) and actual records in
`verification/task-26.02/`. All earlier tests remain in complete discovery; the
canonical-vocabulary, batch-edit vocabulary and all-command envelope tests are
extended for the new verb. The ordinary release walkthrough retains all earlier
commands/assertions and adds withdrawal, revision-bound preview, exact retry and
fresh group-only commitment, exercising all 21 canonical verbs in 45 commands.

## Explicit rejected authoring (27.01)

The new `test_rejected_authoring`, `test_rejected_inputs`, `test_rejected_recovery`
and `test_rejected_integration` modules qualify public rejection of both source
states, complete explicit dependent/unit batches, mandatory bounded reasons,
file/stdin/private editor acquisition, amendments/retries, no false DONE entries,
and rejected creation under closed gates. Real subprocess editors admit another
writer and refuse stale drafts; real competing and killed CLI writers plus every
creation/transition publication boundary verify exactly-once recovery without
clobbering changed inputs. Hostile recomputed receipts cannot change disposition
semantics or erase required rationale.

`rejected_authoring_scenario.py` connects the complete workflow through source,
fresh/reused launchers and a verified offline-sdist-built wheel. Provider guards
have positive controls; a source variant guards every command. The reproducible
`scripts/verify_rejected_authoring.py` records actual subprocess outcomes and
frozen inputs but does not replace full-suite or G27.1 acceptance. The three
inherited authoring/completion expectations updated for the new public destination
retain every previous test identity and all prior behavioral assertions.

## Move, unplanned and rejected lifecycle qualification (27.05)

`planning_lifecycle_scenario.py` runs one project through planned moves,
withdrawal to review, explicit rejection, reconsideration, fresh placement,
completion and historical inspection. It covers every disposition direction and
compares against an all-planned reference. A real SIGKILL interrupts a
cross-sequence move, and a real lock barrier holds a writer while a conflicting
edit lands. `test_planning_lifecycle_qualification` (integration) runs it from
source with and without provider guards. `test_planning_lifecycle_integration`
(release) runs it from fresh and reused launchers and from a verified offline wheel.
`test_planning_lifecycle_acceptance` (routine) checks the requirement map.
`scripts/check_planning_lifecycle.py --suite DIR` binds that map to a complete
`run_qualification.py` capture. See the [qualification record](PLANNING-LIFECYCLE-QUALIFICATION.md).

```sh
python3 -B scripts/test.py --pattern 'test_planning_lifecycle*.py'
python3 -B scripts/verify_planning_lifecycle.py --output /tmp/qt-lifecycle
python3 -B scripts/check_planning_lifecycle.py --suite /tmp/qt-complete
```

## Rejected items acceptance (G27.1)

`tests/fixtures/rejected_items/acceptance-map.json` maps 27.01–27.05 to their
contract headings, native scenarios and every runtime case in their owning
modules. `scripts/check_rejected_items.py --suite DIR` binds it to a complete
`run_qualification.py` capture, and `test_rejected_acceptance` (integration)
checks the checker's refusals. The gate also verifies the final extracted bundle.
See [G27.1 acceptance](REJECTED-ACCEPTANCE.md).

## Roadmap views qualification (40.03)

`docs/examples/roadmap_views.py` is the maintained roadmap example, and
`roadmap_workflow_scenario.py` runs it together with CLI parity, filters,
refusals, read-only reads and generated-view stale detection and repair:

- `test_roadmap_workflow` (integration): from source.
- `test_roadmap_workflow_installation` (release): from a fresh and a reused
  launcher, and from an isolated offline wheel built from a hash-verified sdist.
  Needs `requirements-dev.txt`.

The report and view regressions are `test_roadmap` (routine), `test_roadmap_contract`
(routine), `test_roadmap_scale` (integration) and `test_roadmap_split`
(integration; 42.01 split pages: add, rename and remove lifecycle, stale and
orphan checks, unrelated files, a creation race, interrupted view publication,
orphan retirement and receipt boundaries, and a 1,290-task size check). See
[roadmap views](ROADMAP-VIEWS.md#example-project-and-qualification).

## Scope history (38.02)

`test_scope_history` (routine) drives every authoring path and checks that
replaying the history reproduces current membership, with the operation as the
cause. It also covers interruption before and after each write of a receipt
publication (sync and retry), hand edits caught up as `unattributed`, legacy
adoption (including schema-4 archives and unreconciled off-plan records that
keep a project legacy), read-only inspection and corruption detection.
`test_scope_history_contract` (routine) keeps the 38.01 premises. Because every
writer publishes through the hook, a change to it needs the routine scope.
Fixtures that simulate legacy stored records use
`disposition_storage_support.legacy_state`, which returns a state to the lowest
schema its content needs, `as_schema` to compare with recorded older states, and
`without_scope_history` where a test checks that an edit changes nothing else.

`test_baselines` (routine) covers review baselines (38.03): each command through
Python, the API and the CLI; comparison after later label, milestone, release
and project changes; retirement leaving history and comparisons unchanged;
exact retries and project-wide request-ID conflicts; preview revisions and
`stale_revision`; interruption before and after the state write; catch-up of
unrecorded changes before pinning; starting history; and corruption.
`test_commands` and `test_contract` own the `baseline` vocabulary entry.

`test_scope_reports` (routine) covers scope reports (38.04) over a recorded
five-day fixture history and the Plymux fixture adopted mid-history: report
ends equal the actual project state captured at a baseline and now for
project, labels, milestone and release; overlapping scopes with a deduplicated
combined total; reopened work and repeated cycles; withdrawal and
recommitment; removal and restore; position and time intervals; the daily
series from the observation day; refusal before observation; read-only API and
CLI agreement; unrecorded changes; and bounded identities.

## Scope history qualification (38.05)

`docs/examples/scope_history.py` is the maintained example, and
`scope_history_scenario.py` runs it with CLI/API parity, read-only reports, an
interrupted publication caught up by `sync`, an interrupted baseline recorded by
its retry key, and legacy adoption of the Plymux fixture:

- `test_scope_history_workflow` (integration): from source.
- `test_scope_history_workflow_installation` (release): from a fresh and a reused
  launcher, and from an isolated offline wheel built from a hash-verified sdist.
  Needs `requirements-dev.txt`.

The affected regressions are `test_scope_history`, `test_scope_history_contract`,
`test_baselines`, `test_scope_reports` and `test_scope_history_json` (routine;
client-facing field names, added by the [G38.1 review](SCOPE-HISTORY-ACCEPTANCE.md)). See
[scope history](SCOPE-HISTORY.md#example-project-and-qualification).

## DeepSeek examples and installation qualification (21.03)

The [DeepSeek guide](PROVIDER-DEEPSEEK.md#documented-examples) documents 35 exact
valid/invalid examples shared by the maintained CLI scenario. The scenario runs
strict and non-strict standalone description, required task authoring, raw and
resolved inspection, exact inline/file/stdin preservation, unknown-model policy,
malformed configuration and selected/bundled/external authorization transitions.
All outcomes are checked against the frozen grammar, complete descriptions,
ordered diagnostics and selected artifact provenance.

```sh
python3 -B scripts/test.py --pattern 'test_deepseek*.py' --json-report /tmp/qt-deepseek-tests.json
python3 -B scripts/verify_deepseek_provider.py --output /tmp/qt-deepseek-evidence
```

The verifier independently prepares copied source, a fresh/reused wrapper and
an isolated wheel built from an sdist. Every mode replays all 396 direct corpus
cases and all 369 transport-eligible cases twice through the six public
conformance suites. The other 27 cases exercise invalid native raw/configuration
shapes directly. The package checks compare the module, declaration and three
data resources with the source inventory and require the installed package's
origin without a source `PYTHONPATH`.

Use Python 3.11+, POSIX process support, Bash, Git, locally available development
build tools, and safe private HOME/XDG/TMPDIR state. Keep `-S` off wrapper/wheel
qualification because it hides the local build backend. For focused
standard-library-only checks, use `python3 -B -S scripts/test.py --pattern
'test_deepseek_provider*.py'` and `--pattern test_deepseek_grammar_contract.py`.
See [reproduction and evidence](PROVIDER-DEEPSEEK.md#reproduce-the-qualification)
for mode selection, exact receipts, offline guards and verification scope.

The scenario checks generated views only in its disposable tracker. The separate
supplied-root generated-view check belongs to G21.1; task 21.03 does not close that
gate or other provider, platform and release work. No live service/account access
or model execution is claimed, and no workflow changes the delivered tracker.

## DeepSeek provider group acceptance (G21.1)

The [group acceptance crosswalk](PROVIDER-DEEPSEEK-ACCEPTANCE.md) maps
21.01–21.03 to the focused group checks and retained source/wrapper/wheel
qualification above. Launch validation compares the saved setup commands with
their summary, checks the actual launcher and package/interpreter origins, and
requires each mode's installation evidence. The CLI regression suite exercises
real source, fresh/reused wrapper and isolated-wheel scenarios, then rejects
incomplete or relabelled receipts.

The gate additionally requires a separate read-only check of the actual supplied
tracker:

```sh
PYTHONPATH=src python3 -B -S -m queuetie check --generated --json
```

The disposable scenario's generated-view check does not replace this receipt.
Record the actual source identity, commands, outcomes and limitations without
changing protected tracker files or completing unrelated gates. The frozen
documentation review remains attributed to its original observations; local
qualification does not claim a new documentation retrieval or live service test.

## Native-model documentation verification (22.06)

Run `python3 -B scripts/test.py --pattern test_docs.py` for maintained local links
and the original executable source workflows. Run
`python3 -B scripts/test.py --pattern test_model_documentation.py` for the model
coverage audit, verbatim user/author examples in source and isolated sdist-built
installed CLI, the exact CONFIG example, and executor refusal tests. The latter
requires the available setuptools/wheel build tools from requirements-dev.txt;
it does not fetch dependencies or require model SDKs, vendor executables or keys.

[The model crosswalk](MODEL-COVERAGE.md) records focused regression ownership and
scope. Static links/symbol checks establish map integrity, not execution evidence
for every linked suite. Full release/platform qualification remains separate;
record actual commands/outcomes for the selected change without silently importing
later gate requirements or marking unavailable environments as tested.

## Frozen model-provider release matrix (23.01)

See the [release acceptance matrix](MODEL-RELEASE-MATRIX.md) for the complete
requirement-to-command plan, frozen knowledge/content/configuration identities and
preceding-gate receipt checks. `python3 -B scripts/check_model_release_matrix.py`
is a read-only plan audit, not execution of the mapped tests. Run its negative
controls with `python3 -B scripts/test.py --pattern test_model_release_matrix.py`.
Full discovery, real platform rows and exact final artifacts retain their separate
23.02–23.05 owners; neither this audit nor static test enumeration qualifies them.
