# Model request and executor boundary contract

**Contract: `queuetie.model-override.v1`; owner: task 13.01.** These are normative
meaning and ownership rules for the feature. Native storage is implemented by
13.02, structural authoring by 13.03, and lifecycle/snapshot preservation by
13.04, [raw inspection](MODEL-INSPECTION.md) by 13.05, and
[joint-unit aggregation](MODEL-UNITS.md) by 13.06.
[Provider resolution](PROVIDER-RESOLUTION.md), [authoring policies](MODEL-VALIDATION.md),
[explicit report resolution](MODEL-RESOLVED-INSPECTION.md) and
[strict model/unit checks](MODEL-CHECKS.md) are implemented. The five bundled
providers interpret local requests; none is a model executor.
The [runnable consumer example](examples/model_executor.py) and
[user guide](NATIVE-MODELS.md) demonstrate the hand-off without launching models.

The [storage/inspection contract](MODEL-OVERRIDES.md) defines the raw pair and
limits. The [coverage crosswalk](MODEL-COVERAGE.md) records implementation/test
ownership. The package still reports 0.20.1; unmodified 0.20.1 readers/writers do
not support this field. This contract does not promise old-reader compatibility.

## 1. Requested choice is not actual execution

An explicit task pair requests replacement of the executor's ordinary
provider/model choice for that task. An absent pair delegates the entire choice
to the executor. Queuetie MUST NOT synthesize a provider, specification, project
default, inherited value or automatic fallback.

The pair is atomic semantically as well as in storage: an executor must not use a
task's provider with an unrelated default specification, or the reverse, and
claim it honored the override. An executor owns its acceptance/refusal policy;
when it intentionally substitutes a choice, that is an explicit execution-policy
decision to report, not a changed or successfully honored task request. It must
not silently fall back from an invalid/unavailable override.

The override is not an execution authorization, shell command, API credential,
pricing promise, access grant or proof that a model exists. A registry provider
can describe a tool-specific language as well as a direct service language.
Recognizing its identifier does not cause that tool or service to be invoked.

## 2. No inheritance or scheduling changes

Only the addressed actual task carries the request. Organizational parentage,
dotted IDs, group membership, sequence membership, dependencies, sibling tasks
and joint-unit membership MUST NOT propagate it. A parent task or gate may have
its own pair, but that does not assign one to its children or covered work. Group
and sequence containers gain no model settings from this feature. Separate
activities requiring separate requests should be separate tasks or explicit
executor policy, not implicit implementation/review/testing phase overrides.

Provider availability and resolution MUST NOT change dependencies, priorities,
readiness, optional policy, deferrals, selection order, completion or gate rules.
A missing plugin, structurally well-formed but provider-invalid specification,
or mixed/conflicting unit request does not make the scheduling graph invalid.
Basic status, planning, comparison, completion, reopening, synchronization and
restoration MUST remain plugin-free. Basic metadata structure is still checked;
this is not a bypass for malformed JSON or malformed pairs.

## 3. Joint-unit aggregation

Retain the per-member raw request for every live member of the unit, including a
member already marked complete. A nonempty unit's aggregate is determined by the
exact `(provider, spec)` pairs, with no plugin normalization:

| Status | Rule | Aggregate request |
| --- | --- | --- |
| `delegate` | All members lack an override. | null |
| `uniform` | Every member has the same explicit pair. | A detached copy of that pair. |
| `mixed` | Some members delegate and all explicit members share one pair. | null |
| `conflict` | Two or more different explicit pairs exist, whether or not others delegate. | null |

An empty member list is an invalid unit input, not an all-delegating unit. A
one-member unit is delegate or uniform. Conflict takes precedence over mixed.
Differences in raw whitespace, normalization form, line endings or provider
identity count; equal generated descriptions do not establish equal requests.
Aggregate inspection MUST NOT fill any member's missing pair or choose a winner.

Mixed/conflict states are valid task data and leave scheduling untouched. An
explicit policy requiring one choice for the entire unit rejects them unless the
executor resolves the disagreement explicitly; this check is opt-in. Task 13.06
owns runtime aggregation and 16.04 owns the strict checking interface.

## 4. Structural validity versus provider resolution

The core validates the [storage contract](MODEL-OVERRIDES.md), entirely without
plugins. A selected authorized provider validator locally interprets a raw specification and
may reject its grammar, parameters or combinations. These are separate checks.
A well-formed identifier without an installed plugin is structurally valid.

Every resolution result preserves the raw pair and distinguishes these outcomes:

| Status | Meaning |
| --- | --- |
| `not_applicable` | No task override exists. |
| `unchecked` | A pair exists but plugin execution was not requested or was deliberately skipped. |
| `valid` | The selected trusted plugin accepted and interpreted it. |
| `unvalidated` | Missing, disabled or untrusted provider prevents attempting interpretation. |
| `invalid` | A functioning selected plugin rejected the specification. |
| `plugin_error` | Ambiguity, configuration, import, interface, execution, timeout or malformed-result failure prevents a trustworthy answer. |

Do not conflate provider absence, plugin malfunction and an actual negative
validation. Failed/non-applicable/unchecked interpretation has null description,
not `{}` or a fabricated default. Reason codes and diagnostics are machine
readable; English messages are not categories. The SDK (14.01), strict response fields, reason registry and reply codec
(14.02) are now implemented; see [strict results](PROVIDER-RESULTS.md). Worker
execution and CLI policy have their own group 14 and 16 implementations. An ordinary inspection can report an outcome as data; a separately
requested strict check can fail because that outcome violates its policy.

Validation is local/offline. It does not establish credentials, account access,
quotas, network reachability, live model availability, pricing or current service
capabilities. Deterministic interpretation MUST depend on declared inputs and
identified plugin/configuration data, not ambient credentials or live lookups.
No provider API verification or service calls are performed by 13.01 fixtures.

## 5. Derived JSON and provenance

The raw pair is the only persistent model request. A generated JSON description
is a versioned, provider-specific interpretation, not a request body containing
credentials, an executable command, or a task-completion result. Queuetie owns
its output serialization. A plugin does not write to task definitions or print
its own replacement CLI envelope. Any canonical spelling is advisory only.

Expose the description separately from the raw pair when resolution is explicitly
requested. Record the selected plugin/source identity, API/implementation and
description versions, relevant artifact identities and non-secret configuration
fingerprint. The same string interpreted after a plugin upgrade can yield a
different description; the provenance explains that observation. Do not persist
a validation status or description as another authoritative task field.

Interpretations are not authorization to run commands. An executor must map a
validated description through its own safe integration; neither raw text nor a
JSON value is an instruction to concatenate a shell command. Credentials remain
outside task definitions and validator inputs. Trusted plugin imports execute
code; separate discovery/trust/worker tasks own that boundary. Structural parsing
and inspection do not grant trust or execute source-tree plugins merely because
a file has the same name as an installation-owned bundled provider. Discovery
always includes the running package directory, not a project substitute;
external replacement requires an explicit binding and independent approval.

## 6. Lifecycle, freshness and truthful history

Editing a description MUST NOT alter the pair. Completion/reopening retains it.
Removal archives it with the definition; restoration preserves it without
requiring a present-day plugin to approve an old request. Old archives without a
pair still delegate. Snapshots, revision identities, previews and comparisons
must carry the field when they carry the task definition. Task 13.04 implements
[lifecycle and snapshot qualification](MODEL-LIFECYCLE.md), including binding
post-removal archives to the original catalogue identity. Task 13.05 implements
exact comparison/preview deltas and detached raw reports. [Publication guards](MODEL-PUBLICATION.md) and
[final model freshness checks](MODEL-STALE-PUBLICATION.md) have separate coverage.

Archived requests say what the definition requested, not what executed. Resolving
an archive now yields today's interpretation with today's captured provenance,
not historical validation or proof of execution. DONE remains a journal; task
completion is not inferred from a model description or validation result.

The executor owns recording actual execution evidence (actual provider/model,
relevant settings, intentional substitutions and results). Queuetie must not
fabricate this evidence from the override. A trustworthy hand-off binds a request
to the inspected task/definition revision; stale validation must not be used to
claim acceptance of a different request. The implemented authoring integration uses captured inputs,
revalidation/conflict handling, and the existing publication protocol, without
running plugin work under the writer lock or promising database transactions.

## 7. Explicitly excluded capabilities

There is no project default model, implicit inheritance, phase-specific override,
model intelligence ranking, inference from prose, automatic fallback, credential
management, task/model execution, network availability check, automatic plugin
installation/update, or persisted derived description. Adding this contract does
not mark its downstream metadata, plugin, first-party-provider or release tasks
done, and it does not satisfy the independent macOS/minimum-Python release gate.

The [contract tests](../tests/test_model_override_contract.py) exercise exact
request/delegation and four aggregate outcomes using an independent test-only
reference. Task 13.06 now compares production aggregation and scheduling against
these independent references; see [unit qualification](MODEL-UNITS.md). Provider
resolution and strict model/unit checks retain their separate runtime/CLI tests.
Executors must inspect complete status/reason/schema/provenance data, handle
unknown versions explicitly, and bind any later execution to their own captured
definition revision. A report hash identifies an observation, not a live revision
token or a reservation. Only explicit requested fields may be mapped by a safe
executor integration; documented defaults and aliases are not effective settings.
