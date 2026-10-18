# Deterministic provider selection and bindings

**Implemented owner: 15.04.** `queuetie.provider_registry` selects among the
captured bundled, file and installed candidates supplied by
[discovery](PROVIDER-DISCOVERY.md). It is an explicit callable layer, not a new
CLI command, configuration loader, approval store, model validator or executor.
Ordinary tracker operations do not build or consult it. Raw task overrides still
work without a provider plugin.

## Selection is not authorization

Three different inputs remain separate:

* Discovery describes registrations and origins. File candidate IDs identify
  locations; entry-point IDs also bind the declared object target and extras.
  Neither identity is a source digest, verified dependency closure or signature.
* `CandidateTrust` is a **current assertion supplied by trusted host code** from
  its authorization layer, not an operation that grants or persists trust. Its
  exact provider and candidate ID identify which external candidate is eligible.
  `pinned_artifact`, `user_directory` and `installed_environment` describe distinct
  caller policy scopes. The registry cannot verify those claims. Do not populate
  them from project TOML, provider metadata, a provider name or a JSON report.
* `ProviderBinding` names one candidate explicitly. It records a `user`, `project`
  or `invocation` origin, but **does not grant trust or override disabling**.
  Upstream configuration policy must resolve precedence before supplying one
  binding per provider. Even duplicate identical bindings are rejected instead
  of silently imposing first/last-writer precedence.

Only candidates from the mandatory directory of the running queuetie package get
`bundled_installation` eligibility without an external trust assertion. A project
lookalike, extra search root or packaged registration cannot acquire that origin.
The registry checks captured root, candidate identity, filename/registration and
origin consistency without opening a path or executing a plugin.

Task 15.05 owns user-local approval/revocation, captured artifact fingerprints,
helpers/dependencies and authorization freshness. A location can retain its ID
while its code changes. A binding deliberately survives such a code update;
execution approval does not automatically survive it. These typed Python records
are internal host inputs, not unforgeable capabilities or a security sandbox.

## Callable interface

```python
from queuetie.provider_discovery import discover_providers
from queuetie.provider_entry_points import capture_entry_points
from queuetie.provider_registry import build_provider_registry

snapshot = discover_providers(entry_points=capture_entry_points())
registry = build_provider_registry(snapshot)
report = registry.inspect_provider("codex")
# Returns a selected candidate or a typed failure report; no plugin is imported.
```

Task 17.02 supplies the real [bundled Codex interpreter](PROVIDER-CODEX.md).
This metadata example does not load it or assert that a model/service is available. Supply `file_locations=capture_file_locations(...)` to the
existing discovery call for the documented user/project roots.

`build_provider_registry` accepts explicit `bindings`, `trust_assertions` and
`disabled_candidates` iterables. Inputs are captured once. Changing the original
lists, environment, working directory, plugin files, or discovery on a later
invocation does not mutate an existing registry. Callers must capture a new
registry when policy or discovery changes and recheck approved execution inputs.
All records are frozen and all `as_dict()`/inspection results are detached.

The registry retains the full discovery report, including roots, origins,
installation environment, disabled state and incomplete-source diagnostics.
Candidates and policy records are sorted by stable identities; directory and
registration enumeration order cannot choose an implementation.

## Exact rules

With an explicit binding, select only that registration. An absent candidate,
wrong provider, disabled candidate or missing current authorization is an error.
**Never fall back** to a bundled, older, similarly named or otherwise available
implementation after a binding fails.

Without a binding, consider enabled trusted candidates only. Zero candidates
reports missing, disabled or untrusted as appropriate; one eligible candidate is
selected; multiple eligible candidates produce `provider_ambiguous`. Untrusted
lookalikes remain visible but cannot compete with a trusted candidate. File roots
have no implicit user/project priority, and packages have no priority over files.

An external candidate may replace a discovered bundled implementation only with
an explicit binding **and** its own authorization. With both enabled and trusted,
there is ambiguity until a binding resolves it. Disabling the bundled candidate
alone does not authorize replacement: the otherwise sole external candidate gets
`external_binding_required`. The selected row still says `file` or `entry_point`,
not `bundled`. `explicit_external_replacement` and `replaces_bundled` identify the
choice, and the displaced (including disabled) bundled rows stay visible.

Provider-wide disabling from discovery and candidate-specific disabling are
combined. Neither a binding nor a trust assertion re-enables a candidate. Unknown
disabled candidate IDs remain captured policy data; they neither invent candidates
nor confer trust.

An approved candidate that disappears must not cause an automatic fallback.
A current assertion whose candidate is missing yields `trusted_candidate_missing`
for that provider. An explicit valid binding to another candidate may deliberately
resolve that choice. A bad binding or stale assertion for another provider does
not break inspection/selection of an unaffected provider.

## Duplicate and incomplete observations

Repeated identical observations of one candidate identity coalesce and retain an
observation count. Inconsistent observations of that same identity (for example,
two captured versions/receipts or disabled states) stay visible but are ineligible.
Selection for the affected provider fails with `duplicate_candidate_identity`,
even with a binding; the host must recapture rather than choose a version by order.
Different candidate IDs remain distinct even when provider names, plugin source,
distribution names or versions match. A malformed location-ID digest or mismatched
registration is a `RegistryInputError`, not a second identity silently accepted.

Automatic selection requires sufficient discovery evidence for that provider.
Unreadable, unsafe, changed or partial roots cannot establish uniqueness. A missing
mandatory bundled root also prevents automatic selection. A missing **optional**
external directory is observed absence, not unknown directory contents; it need
not block a known unique candidate. The original discovery `complete` remains
false for such a missing root, while `automatic_selection_complete` can be true.
Neither field is rewritten to hide the distinction.

A malformed installed registration explicitly belonging to a different provider
need not block the requested one. An installation error with no attributable
provider may hide a competitor, so automatic selection reports
`discovery_incomplete`. An explicit binding can still choose a known, enabled,
trusted candidate from an unaffected successfully captured source, with all
incompleteness visible. It cannot bind a candidate omitted by a failed scan.

## Typed results and failures

`select(provider_id)` returns a frozen `ProviderSelection` or raises
`ProviderSelectionError`. `inspect_provider(provider_id)` returns either outcome
as a detached JSON-ready report, allowing inventory to show problems without
loading providers. Invalid host argument types/shapes raise `RegistryInputError`.

The selection report has `schema_version: 1`, provider, status, reason, binding,
selected row or null, all matching candidate rows, discovery-completeness fields,
and explicit replacement information. A row contains the unchanged captured
candidate metadata plus effective `trusted`, `trust_scope`, `disabled`, `eligible`,
`observations` and `identity_conflict` fields. Raw captured disabling can differ
from effective candidate-specific disabling; both remain inspectable.

| Reason | Meaning |
| --- | --- |
| `only_eligible` | One enabled trusted candidate, no explicit binding needed. |
| `explicit_binding` | The named candidate passed identity, trust and disabled checks. |
| `provider_missing` | No matching captured registration in a sufficiently observed discovery. |
| `provider_disabled` | All matching candidates are disabled. |
| `provider_untrusted` | No enabled trusted candidate is available. |
| `provider_ambiguous` | More than one enabled trusted candidate is eligible. |
| `binding_stale` | Bound candidate identity is absent. |
| `binding_provider_mismatch` | The binding points to a different registered provider. |
| `binding_disabled` / `binding_untrusted` | The bound candidate is not eligible. |
| `external_binding_required` | Automatic selection would replace a disabled bundled candidate. |
| `trusted_candidate_missing` | An asserted candidate disappeared; no automatic fallback. |
| `discovery_incomplete` | Automatic uniqueness cannot be established from the captured sources. |
| `duplicate_candidate_identity` | One identity has conflicting observations; recapture required. |
| `provider_identity_mismatch` | Loaded identity data does not match the selected registration/API. |

These are registry outcomes, not new CLI exit codes or additional `ModelResolution`
states. The later runtime/CLI adapter owns that mapping. Exception summaries are
fixed text; candidate paths and metadata remain data, not interpolated terminal
messages. Consumers rendering raw reports must use safe presentation helpers.

## Worker handoff and loaded identity

`selection.worker_target(source_sha256=...)` constructs a file locator from the
selected candidate and a **caller-captured reviewed digest**. Omitting a file digest
is invalid. An entry-point selection constructs a locator with its exact canonical
object target and captured import root; metadata hashes cannot be substituted for
a source digest. No path is opened, no approval is created and no worker starts.
Entry-point extras remain metadata, not instructions to activate dependencies.

The [worker](PROVIDER-WORKERS.md) still requires explicit caller approval and
checks the loaded `provider_id` against the locator before acknowledging parsing.
`selection.check_loaded_identity(identity)` additionally checks already-reported
SDK identity data on the host. It does not inspect a live plugin object. Identity
mismatch, missing export/dependency, parser failure, or a changed file digest does
not cause fallback to another registration. Execution identity, authorization
freshness and complete dependency provenance remain with 15.05/14.05 and later
runtime tasks. Selecting a candidate is not proof that it can load or parse.

## Verification

```bash
python3 scripts/test.py --pattern 'test_provider_registry*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

Focused cases cover each source pairing/triple, multiple file and installed
locations, disabled and stale choices, exact duplicate/conflicting IDs, every
candidate-order permutation, independent provider failures, optional-root absence,
incomplete capture, forged bundled origins, detached snapshots and no-effect
tripwires. Real file and entry-point workers must reject mismatched declarations
before parser sentinels can be written.

`tests/provider_registry_scenario.py` is shared by copied-source, fresh/reused
wrapper and the existing isolated sdist-built-wheel test. It explicitly builds
and installs a tiny provider wheel as fixture setup, observes all three origins,
checks ambiguity/binding/replacement behavior with imports/reads/spawn/network
guarded during registry use, and executes only the explicitly approved selected
candidate. Positive controls verify guards and actual import behavior. Bundled
fixture files are removed, and copied/installed queuetie input identities are
preserved. No production plugin placeholder is added.

Execution evidence belongs to `verification/task-15.04/` and the adjacent final
archive report. The existing Python 3.11 interpreter/macOS qualification tasks
remain open; syntax checks and Linux runs do not close those platform requirements.

## Artifact authorization

The [trust service](PROVIDER-TRUST.md) can supply fresh host trust assertions to
this registry. Select with existing bindings/disabled rules, verify the selected
identity matches the reviewed artifact, and execute through its authorization
handle. A selected low-level worker target is not a substitute for rechecking
content and approval generation.
