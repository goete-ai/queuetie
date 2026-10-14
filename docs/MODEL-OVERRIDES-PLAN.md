# Native model overrides and provider plugins — implementation plan

## Current implementation navigation

The [native-model user/executor guide](NATIVE-MODELS.md),
[configuration guide](CONFIG.md), [provider author workflow](PROVIDER-AUTHORING.md)
and [capability-to-task/test crosswalk](MODEL-COVERAGE.md) describe the delivered
interfaces, including all five bundled providers. The staged notes below retain
their task-time scope; statements about what a particular task did not implement
are not claims that the current product lacks subsequent implementations.
Live task/gate status remains exclusively in the configured tracker. This
documentation does not close G22.1, group 23 or platform gates.

## Staged implementation notes

Task **22.05** adds [bounded model-work guards and measurements](MODEL-WORK-BOUNDS.md):
indexed invocation lookup, lazy report traversal and bounded compact previews,
with large catalogue/member fixtures and retained before/after observations.
Freshness, authorization, exact request data and complete report scope are unchanged.

Task **16.02** adds [explicit task-report resolution](MODEL-RESOLVED-INSPECTION.md).
`--resolve-model` decorates displayed raw requests with typed interpretations and
host provenance after filtering/planning/selection, never changing scheduling.
All raw/ID-only paths remain provider-free; strict checks and final publication
freshness remain with their separate owners.

Task **14.06** now adds [invocation-local deterministic reuse](PROVIDER-INVOCATIONS.md).
It bounds results and provider pins, preserves exact request/loaded/artifact/configuration
identities, and rechecks input observations and authorization before returning hits.
No persistent cache or implicit refresh is introduced. Task 16.01 now enforces
authoring policies only for explicitly supplied pairs; other task commands remain
provider-free unless a supported inspection explicitly requests `--resolve-model`. See [model validation](MODEL-VALIDATION.md).

Task **14.05** now connects configuration, selection, reviewed artifacts and workers
through the [lazy provider resolver](PROVIDER-RESOLUTION.md). It returns exact raw
requests, typed outcomes and host-only provenance, rejects stale inputs and never
falls back. Task 14.06 implements scoped reuse and 16.01 integrates explicit
authoring policies; raw inspection and unrelated edits remain provider-free.

Task **15.06** now supplies [native provider configuration](PROVIDER-CONFIGURATION.md):
strict project/user TOML, explicit invocation precedence, isolated non-secret settings,
user-enforced execution limits and generation/effective fingerprints. This is the
configuration adapter used by administration (15.07) and explicit authoring
validation (16.01). No config file grants code authority.

Task 13.07 now supplies [model publication guards](MODEL-PUBLICATION.md):
slow-input target/field revisions and an immutable, lock-free preflight seam with
fresh locked generation checks. Task 14.04 supplies configurable worker limits;
authoring policies are integrated by 16.01. Task 16.07 adds
[publication-boundary plugin/trust freshness checks](MODEL-STALE-PUBLICATION.md)
without executing workers under the writer lock.

Task **14.02** now supplies the [strict result boundary](PROVIDER-RESULTS.md):
six-state local outcomes, bounded JSON/diagnostics, detached exact raw requests,
safe display and a versioned reply codec. Task **14.03** adds [isolated selected
workers](PROVIDER-WORKERS.md) with explicit caller approval, separate streams and
bound handshakes/results. Task 14.04 supplies [bounded worker policy and cleanup](PROVIDER-LIMITS.md).
Discovery/trust, full provenance and model CLI integration remain with their later owners.

Task **15.04** supplies the [deterministic provider registry](PROVIDER-REGISTRY.md):
explicit bindings, current host-authorization assertions, typed duplicate/stale
selection errors and observable external replacements without origin relabeling.
Selection does not load providers or grant trust. Worker locators and loaded
identity checks bind to the exact selected registration. Stored approvals,
fingerprinted artifacts and model/configuration CLI integration remain pending.

Task **15.01** supplies [mandatory bundled discovery](PROVIDER-DISCOVERY.md)
and the conventional `src/queuetie/provider_plugins/` package. Its explicit
metadata-only service always reports the installation root and keeps disabled
candidates visible without imports. Task **15.02** adds
[captured external file locations](PROVIDER-FILE-LOCATIONS.md): XDG/HOME fallback,
project-root-relative and explicit absolute roots, canonical deduplication and
no-follow ancestor checks. All external candidates remain untrusted. Task **15.03** adds
[installed entry-point capture](PROVIDER-ENTRY-POINTS.md): active-interpreter
registrations, duplicate preservation, distribution/metadata identities and
scoped absence diagnostics without plugin imports. Tasks 15.04–15.07 now provide
selection, trust, configuration and administration. There are no first-party
placeholder implementations; production providers remain separate tasks.

**Status: accepted scope; implementation proceeds through the live tracker.**
The backlog comprises 11 sequences, 58 implementation items and 11 acceptance
gates in the [TASKS catalogue](../TASKS.md). Task 13.01 supplies the normative
[format/inspection contract](MODEL-OVERRIDES.md),
[executor boundary contract](MODEL-EXECUTOR-CONTRACT.md), and executable fixture
corpus. Task **13.02** implements strict native parsing and comment-safe storage
serialization, with production fixtures and source/wrapper/installed-wheel tests.
Task **13.03** adds structural whole-pair authoring, bounded file/stdin capture,
explicit batch edits, description-editor composition and no-write previews; see
[model authoring](MODEL-AUTHORING.md). Task **13.04** qualifies exact request
preservation through lifecycle/snapshots and binds post-removal recovery archives
to the original catalogue hash; see [model lifecycle](MODEL-LIFECYCLE.md).
Task **13.05** adds detached pair-or-null reports, provider/presence inventory
filters, exact model comparison/preview deltas and safe full request projections;
see [model inspection](MODEL-INSPECTION.md). Task **13.06** adds exact, detached
[joint-unit requests](MODEL-UNITS.md), retaining completed members while leaving
scheduling/deferrals/selection unchanged.
Task **13.08** adds [integrated structural qualification](MODEL-QUALIFICATION.md)
through the same source/wrapper/sdist-built-wheel workflow with broken provider
candidates, per-invocation guards and explicit regression ownership. The native
[acceptance gate G13.1](MODEL-ACCEPTANCE.md) accepts this group using recorded
three-mode execution, complete regression results and explicit scope limits.
Task **14.01** publishes the [provider SDK contract](PROVIDER-API.md) and
explicit already-loaded interface validation, with typed result/diagnostic and
exception classes. Task **14.02** implements strict results and the reply data
codec; task **14.03** implements the selected-candidate worker protocol.
Task **14.04** adds [user-bounded limits, cancellation and original-group cleanup](PROVIDER-LIMITS.md). The explicit resolver is implemented by 14.05 over discovery/trust/configuration
services from 15.01–15.06. Provider-administration CLI is implemented by 15.07.
The package version remains **0.20.1** pending release qualification; explicit
authoring policies (16.01), report resolution (16.02), and standalone
[model description (16.03)](MODEL-DESCRIBE.md) are available.
[Catalogue-wide model checks and independent single-model-unit policy (16.04)](MODEL-CHECKS.md)
are implemented with explicit live/archived/all request scope. Individual status and evidence
belong to TASKS and DONE, not a second roadmap database. Existing completion
history and independent platform requirements remain intact.

The scope includes native per-item requests, trusted local validation and JSON
interpretation, and real first-party plugins for **codex, claude, grok, kimi and
deepseek**. The old requirement to support readers/writers from 0.20.1 is removed.

## Sequence and dependency map

| Sequence | Implementation items | Acceptance gate | Responsibility |
| --- | --- | --- | --- |
| model-overrides | 13.01–13.08 | G13.1 | Native format, authoring, lifecycle, raw views, units and publication. |
| provider-runtime | 14.01–14.08 | G14.1 | SDK, strict JSON, bounded workers, resolution, provenance and conformance. |
| provider-discovery | 15.01–15.08 | G15.1 | Always-present bundled path, user/project files, entry points, trust and configuration. |
| model-cli | 16.01–16.08 | G16.1 | Authoring policies, inspection, describe/check, errors and stale-validation protection. |
| provider-codex | 17.01–17.03 | G17.1 | Codex grammar, bundled implementation and verification. |
| provider-claude | 18.01–18.03 | G18.1 | Claude grammar, bundled implementation and verification. |
| provider-grok | 19.01–19.03 | G19.1 | Grok grammar, bundled implementation and verification. |
| provider-kimi | 20.01–20.03 | G20.1 | Kimi grammar, bundled implementation and verification. |
| provider-deepseek | 21.01–21.03 | G21.1 | DeepSeek grammar, bundled implementation and verification. |
| model-integration | 22.01–22.06 | G22.1 | Five-provider distributions, common acceptance, performance and documentation. |
| model-release | 23.01–23.05 | G23.1 | Complete tests, actual platform scope, exact bundle and evidence-backed closure. |

Every sequence has an explicit final gate. Its members have executable sequence
ordering. Cross-sequence `requires` edges identify usable prerequisites, not a
blanket requirement to finish all earlier numeric groups. In particular, the five
provider sequences do not depend on one another: grammar work can start after the
shared contract exists, and implementation consumes the public runtime and
registry. The integrated gate depends on every provider gate. Dependencies form a
validated acyclic graph, including the automatic group-gate dependencies.

Inspect the live model-overrides sequence; [13.08](../TASKS.md#todo-13-08)
qualifies the structural deliverables consumed by G13.1 acceptance. Existing release sequence
07.01/G07.1 remains pending and is not reordered, reopened, completed or made a
prerequisite of independent feature implementation. A global strict `next` may
still encounter that older blocked sequence; use a named sequence for focused
inspection rather than deleting the old requirement.

Existing commands available in this development snapshot:

```bash
./queuetie status --sequence model-overrides --json
./queuetie status 13.01 --context --json
./queuetie plan --next 10
./queuetie check --generated
```

Select a task only when actually starting its implementation. Record completion
with `done` and real implementation/test notes only after its criteria pass.

## 1. Native request data and exact preservation

Each actual task, including a gate or organizational parent task, may have one
optional native `model_override` object with exactly `provider` and `spec`.
Absent storage means no override; inspection consistently returns a pair or null.
Setting/replacing the whole pair is atomic and clearing removes the object.
Partial pairs, unknown nested fields, duplicate keys and wrong types are errors.
No extension comment, sidecar assignment file or old-output mode is introduced.
Old catalogues without the optional field remain naturally readable.

The provider identifier is case-sensitive lowercase ASCII matching
`[a-z][a-z0-9_-]{0,63}`. It is neither an import path nor a command. The specification
is a nonblank Unicode string owned by the plugin's grammar. The normative [format contract](MODEL-OVERRIDES.md) fixes a 16,384-byte decoded
UTF-8 limit and frozen nonblank rule. Reject NUL and surrogates; preserve every
other scalar (including controls) using safe ASCII JSON escaping. File/stdin input permits multiline specifications.
The exact decoded string is authoritative: no trimming, environment expansion,
interpolation, shell evaluation, canonical replacement or account-dependent
rewriting. Markdown comment delimiters and reserved structure must be safely
serialized; unrelated source spans, CRLF and file modes are preserved.

A plugin description is derived data. It is not persisted as a second authority,
and it is never presented as evidence that a model was invoked. All snapshots,
archives, comparisons, views, lifecycle operations and recovery inputs must carry
the native request consistently.

Owners: 13.01–13.05, 13.07, 16.01, 16.07.

## 2. Meaning, delegation and joint work

An explicit pair replaces the executor's normal model choice for that task. An
absent pair delegates the choice to the executor. There is no project model
default, inheritance from parent/group/sequence/dependency, automatic ranking,
phase-specific selection or silent fallback. Model requests do not change
priority, prerequisites, readiness, optional policy, deferrals or completion.

Retain every joint-unit member's raw request and emit one summary:

| Aggregate | Definition |
| --- | --- |
| delegate | All members have no override. |
| uniform | Every member has the same explicit pair. |
| mixed | Some members delegate and the explicit members share one pair. |
| conflict | Two or more distinct explicit pairs exist. |

Compare exact stored pairs, not allegedly equivalent plugin descriptions. Mixed
and conflict are valid catalogue data; no member inherits a sibling's choice.
An explicit single-model-unit check rejects unresolved mixed/conflict aggregates.
Executors remain responsible for choosing or rejecting a unit-level policy.

Owners: 13.06, 16.02, 16.04, 22.03.

## 3. Public plugin API and JSON boundary

The SDK and interface checks are implemented by **14.01**; the normative
[API v1 contract](PROVIDER-API.md) fixes exports, call shape, independent versions,
exception semantics and scope. Strict result/transport validation remains
14.02–14.04, not an assurance made by the SDK containers.

Provide a supported Python Protocol, result/diagnostic types and documented
exceptions. A file module exports `plugin`; an entry point resolves to the same
object contract. Require `api_version`, `provider_id`, `plugin_version`,
`description_schema` and `parse_model_spec(raw_spec, *, config)`. Do not require
inheritance from a private implementation. Explicitly check runtime member types,
call contract, identity, supported API and all results.

One operation validates and interprets. Invalid specifications, invalid plugin
configuration and unexpected execution failures remain distinct. Pass only raw
text and explicit non-secret provider settings, not tracker or publication
handles. Require deterministic local/offline interpretation and declared,
revisioned interpretation data; no ambient credentials, account state, network
catalogue or local vendor-client settings. The runtime cannot turn arbitrary
trusted Python into a sandbox, so side-effect restrictions are also an explicit
plugin contract.

Return a strict JSON object with string keys, finite numbers, valid Unicode,
bounded depth/size and structured diagnostics. Reject arbitrary Python objects,
cycles, malformed transport and misleading success values. Queuetie serializes
all CLI output. Descriptions are versioned provider-specific interpretations, not
shell commands, authenticated API request bodies or execution policies.
Implementation, API and description versions have separate meanings. Any
canonical spelling is advisory and never replaces the raw request automatically.

Owners: 14.01–14.04, 14.07, 22.02.

## 4. Explicit resolution outcomes and provenance

Every result preserves the raw pair and reports one status:
`not_applicable`, `unchecked`, `valid`, `unvalidated`, `invalid` or `plugin_error`.
Missing/disabled/untrusted providers are unvalidated, not invalid specifications.
Ambiguity, broken configuration, import/handshake failure, exceptions and timeout
have stable diagnostic reasons; they never silently choose a different provider.
Failed resolution has a null description. Successful interpretation may carry
warnings and always states its local validation scope.

Expose selected source/candidate, provider and plugin/API/description versions,
code/dependency artifact identity and non-secret configuration fingerprint.
Descriptions for archived tasks computed now are current interpretations, not
historical execution facts. Account access, quotas, reachability and current
service availability are not promised by offline validation.

Deduplicate identical requests within an invocation using all captured relevant
identities. Return detached results, bound the cache and retain exact-string
keys. No persistent cache or persisted validation status is required.

Owners: 14.02, 14.05–14.06, 16.02–16.04.

## 5. Always-present first-party source/package directory

The implemented source layout is:

```text
src/queuetie/provider_plugins/
    __init__.py
    codex.py
    claude.py
    grok.py
    kimi.py
    deepseek.py
```

This directory is deliberately **inside the importable queuetie package**, so it
can ship with source ZIPs, sdists, wheels and editable installations. Resolve it
relative to the running package, not CWD, project root, a sibling checkout or an
arbitrary project-supplied path. Every provider-discovery operation includes it,
even when extra user/project roots or entry-point sources are configured. The
bundled root cannot be removed by configuration. Disabled bundled candidates
remain visible in inventory. A missing/corrupt installed directory receives an
explicit diagnostic rather than silently changing search policy.

Discovery is lazy: ordinary task reads, scheduling, comparison and lifecycle
operations need not enumerate or import providers at all. "Always look" means
that every actual provider discovery includes the installation's bundled root,
not that every tracker operation executes Python plugins.

Only the running installation's own bundled artifacts inherit its code trust. A
repository containing a same-named directory does not become trusted. External
providers may deliberately replace a bundled provider only through the explicit
binding/trust rules. Both candidate origins and the selected implementation stay
visible. There is no silent filesystem-order override.

Owners: 15.01, 15.04, 15.08, 22.01, 22.04.

## 6. External discovery, configuration and trust

Support file plugins from the documented XDG user directory and explicit extra
roots, project-relative roots resolved against the captured project, and the
`queuetie.providers` installed entry-point group in the active interpreter.
Metadata-only listing/help/completion must not import plugin code. Diagnose wrong
interpreter installations and malformed registrations without automatic install,
update, dependency fetch or arbitrary recursive filesystem scanning.

Use explicit provider-to-candidate bindings. Otherwise choose the only eligible
trusted candidate; multiple eligible candidates are an ambiguity error. Untrusted
project code cannot shadow a trusted candidate. Define safe filename, symlink,
special-file, duplicate-path, disabled-state and stale-binding behavior.

Keep project approval outside project-controlled files in user-local state.
Approval is bound to resolved code/artifact identity, including declared local
helpers/resources/dependencies; pinning only one file while allowing unapproved
imports is insufficient. Approval and execution must use the same captured
artifact. Changed pinned code requires renewed approval. Provide revoke and a
clearly distinct deliberate directory-level trust policy for user-managed code.
Fingerprints are identities, not signatures or a sandbox.

Native `queuetie.toml` settings may describe discovery, provider configuration,
bindings and default authoring policy. Define CLI/user/project/built-in precedence;
projects cannot approve their own code, remove bundled discovery or raise user
execution ceilings. Only explicit non-secret configuration reaches plugins.

Owners: 15.02–15.07, 16.07.

## 7. Authoring policies and command interfaces

The feature commands/flags below are **planned**, not available in this 0.20.1
planning bundle. Extend `add`/`edit` with `--model-provider`, one of `--model-spec`
or `--model-spec-file` (stdin `-`), and `--clear-model`. Support aliases, explicit
multi-item sets, editor sessions, previews and real no-ops. Reject incomplete or
conflicting arguments before publication.

Use `--model-validation auto|required|skip`. Auto validates newly supplied pairs
when a trusted provider is available; invalid/plugin errors reject, while missing,
disabled or untrusted providers permit storage with an explicit warning. Required
accepts only successful provider validation. Skip performs structural checks only
and reports unchecked. Ambiguous selection never silently chooses an
implementation. Clearing, unrelated edits and historical lifecycle restoration
need no provider execution.

Raw inspection stays cheap; explicit `status ... --resolve-model` adds derived
results. Inventories/context/plan/next/selection outputs carry the raw pair and
relevant member aggregation without changing ID-only formats. Provide provider
and override-presence filters, safe compact human views and complete detailed raw
strings. Implement standalone `model describe --provider ... --spec ...` with
file/stdin and strict options without initializing a project.

`check --models` reports all live tasks, including completed ones, and fails for
invalid/plugin errors. Strict model checking also fails for unvalidated outcomes.
Archived definitions are an explicit scope option. Add `--single-model-units` for
consumers requiring uniform/delegate units, deterministic complete issue reports
and scope/count information. Ordinary `check` remains structural and plugin-free.

Provide provider list/show/check plus explicit approval/revoke operations.
`providers show --load` and `check` explicitly execute trusted code; listing and
shell completion do not. No command automatically installs or invokes a model.

Retain the existing success/error envelope and stream conventions. Inspection can
succeed while reporting an invalid resolution as data; required checks and
authoring fail with exit 2 and structured full results. Define stable
`model_validation_failed` and per-result reasons rather than parsing English
messages. Capture incidental plugin output so it cannot corrupt JSON stdout or
expected structured errors.

Owners: 13.03, 15.07, 16.01–16.06.

## 8. Bounded execution and safe publication

Run selected provider import/initialization and parsing in a worker. Bound total
load-plus-call time, result/diagnostic output, depth and cache size. Proposed
starting defaults are 16 KiB raw spec, 1 MiB result, depth 32 and five seconds per
request; task work must test/document them and any user-bounded overrides.
Capture noisy output, signal/terminate/reap supported worker/process groups on
timeout/interruption, and record platform-specific limitations. Fault containment
is not a security sandbox.

Validate proposed edits outside the writer lock against captured task, config,
plugin/dependency identity, binding and trust inputs. Before publishing, verify
relevant inputs still match; bounded revalidation or an explicit conflict is
required if they changed. No stale successful validation may authorize a different
request or different code. Preserve existing coherent snapshots, localized edits,
recovery and durability semantics; do not claim multi-file transaction rollback.

Owners: 13.07, 14.03–14.06, 16.07, 22.03–22.05.

## 9. First-party provider deliverables

Each provider has a dedicated three-item sequence: audit and specify its grammar,
implement its real plugin, then verify/document source and installed use. Every
implementation must use the public interface and normal bundled discovery, not a
special core branch. Standard-library/offline operation needs no vendor SDK,
client executable, credentials or network access. Each has a versioned description
schema, syntax help, meaningful positive/negative examples and conformance corpus.

Grammars may share utilities, but provider option names, accepted values and
cross-field restrictions remain provider-owned. Define bare-name and structured
option forms unambiguously, reject unknown/duplicate options and wrong types, and
preserve omitted versus explicitly requested settings. A well-formed unknown
model is not automatically a currently supported service model: define syntax-only
versus known-capability behavior and warnings, with an optional explicit strict
known-model policy where justified. Do not infer capabilities from substrings,
apply a universal effort scale, silently clamp parameters or expand an
account-dependent alias into an invented concrete model.

Concrete model identifiers and option support must be verified against primary
sources at implementation time and recorded with observation/revision information.
There is no frozen "latest model" claim in this plan. The provider tasks require
capability fixtures rather than passing all strings unchanged.

### Planning research and implementation starting points

The following primary pages were inspected during planning on September 22, 2026
(America/Los_Angeles). They inform the need for provider-specific controls; they
are not vendored specifications, permanent compatibility promises or live tests.

| Provider | Primary starting point | Planning observation |
| --- | --- | --- |
| codex | [Official configuration reference](https://developers.openai.com/codex/config-reference/) | Model and reasoning settings are documented separately; supported controls may depend on the model/client. |
| claude | [Official model configuration](https://code.claude.com/docs/en/model-config) | Aliases and effort/thinking controls need explicit interpretation without relying on account settings. |
| grok | [Official reasoning documentation](https://docs.x.ai/developers/model-capabilities/text/reasoning) | Effort and other accepted fields depend on the selected model and API surface. |
| kimi | [Official thinking-model guide](https://platform.kimi.ai/docs/guide/use-thinking-models) and [reasoning-effort guide](https://platform.kimi.ai/docs/guide/use-reasoning-effort) | Thinking/reasoning parameters differ among model families. |
| deepseek | [Official API documentation](https://api-docs.deepseek.com/) | Retrieval failed during planning; 21.01 explicitly requires successful verification before freezing semantics or concrete examples. |

No statement in this plan asserts that any account can access a particular model.

Owners: 17.01–21.03, G17.1–G21.1, 22.01–22.02.

## 10. Verification, documentation and release closure

Ship the public SDK, two genuinely different example grammars (file and packaged
entry point), reusable conformance tooling, every first-party plugin/resource,
format/config/CLI/trust guidance, and executable source/installed examples.
Regression coverage must include metadata fidelity, all policies/outcomes,
malformed result types, import exceptions, worker hangs/noise/descendants,
trust/binding changes, no-import basic commands, every lifecycle, coherent
publication and arbitrary-CWD package discovery. Preserve every inherited test
and fixture. Use structural/call-count performance assertions instead of fragile
host-time limits or mandatory long soaking.

Groups 22 and 23 qualify complete source/wrapper/sdist-wheel/editable paths,
blocked-network/no-credentials operation, the five-provider corpus, maintained
documentation links and actual available platform rows. Run full discovery, record
all outcomes and missing prerequisites honestly, build complete manifest-bound
artifacts, verify a fresh exact extraction and use non-root execution where
possible. External exact-ZIP evidence accompanies the artifact it identifies
rather than being inserted into that same immutable ZIP.

Keep existing 07.01/G07.1 requirements intact until real platform evidence exists.
The original planning delivery marked no new item complete. Subsequent completion
requires the owned implementation and actual evidence, not merely this plan.
Original planning creation/validation evidence is under
[verification/model-provider-plan](../verification/model-provider-plan/README.md).
The frozen input/transcript there is provenance, never a replacement live tracker.

## Non-goals

This feature does not execute models/tasks/tests, manage credentials, check live
access/quotas/prices, rank intelligence, infer task models from prose, auto-install
or auto-update providers, silently fallback, inherit model defaults, add phase
policies, or create a general arbitrary workflow plugin system. Trust
administration is narrowly for validation code, not hosted user accounts or
collaboration permissions. Executors still own actual invocation and execution
evidence. Dropping 0.20.1 compatibility does not excuse regressions in unrelated
tracker behavior.

## Task 15.05 implementation boundary

The callable [artifact trust service](PROVIDER-TRUST.md) supplies explicit user-local
pins, revoke, separately scoped user-directory policy, reviewed helper/resource
capture and digest-bound worker execution. Project configuration is not an
authority source. File/entry-point selection remains separate. Native TOML policy
loading (15.06) and resolver/provenance orchestration (14.05) are implemented.
Invocation-local deduplication (14.06) is implemented through explicit scopes.
Administration CLI (15.07) is implemented; automatic model-policy wiring remains group 16.

### Implemented author-conformance boundary (14.07)

[Provider conformance](PROVIDER-CONFORMANCE.md) supplies a versioned, data-only
positive/negative corpus, an independently authorized check API/module command,
and standalone-token versus installed-JSON examples. Fresh-worker repeats bypass
all interpretation caching. Examples are deliberately not production providers.
Task 14.08 owns the integrated runtime gate qualification; 15.07 owns the primary
provider administration CLI rather than this explicit author harness.

### Implemented public administration boundary (15.07)

[Public administration](PROVIDER-ADMINISTRATION.md) supplies `providers list/show/
check/approve/revoke` with static help/completion, metadata-only recorded-trust
previews, explicit artifact review, independently authorized interface-only loads,
optional data-only conformance corpora, fingerprint-bound approval, separate user
directory policy and stored-key revocation after code disappears. It reuses
captured configuration, registry selection, artifact authorization and bounded
workers; it neither invents model specifications nor validates task edits.
Task 14.08 owns runtime qualification and 15.08 owns integrated discovery/trust
qualification; their gates and first-party production plugins remain separate.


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


## Provider runtime acceptance (G14.1)

[The runtime acceptance crosswalk](PROVIDER-RUNTIME-ACCEPTANCE.md) records the
accepted 14.01–14.08 contract, continued focused regression owners and integrated
source/wrapper/installed evidence. Live status belongs to TASKS and DONE; this
gate does not close G15.1, platform qualification or downstream model-policy and
first-party plugin work. Exact commands, per-case results and preservation checks
are retained in `verification/gate-G14.1/` and the adjacent delivery report.


## Discovery acceptance (G15.1)

The [discovery acceptance crosswalk](PROVIDER-DISCOVERY-ACCEPTANCE.md) records
15.01–15.08 regression ownership and real installation evidence. Live status is
in TASKS/DONE. New sequence moves and planning dispositions have a separate
[future-work plan](PLANNING-LIFECYCLE-PLAN.md); their items remain pending and do
not change the provider-runtime contract or implement automatic model policies.

## Human presentation and safe completion (16.05)

[Model presentation](MODEL-PRESENTATION.md) completes metadata-only provider-name
and exact candidate-ID suggestions, existing inventory filters/compact/full views,
help and status documentation, safe diagnostics and standalone spec-file completion.
Help/version/static completion remain discovery-free; dynamic suggestions never
execute plugins or authorize them. The [CLI contract](CLI-CONTRACT.md#finalized-model-cli-contract-1606)
finalizes model envelopes, typed codes, streams, interrupts and pipes in 16.06.
Task 16.07 adds final stale-input publication checks. Later release/platform gates remain separate.
