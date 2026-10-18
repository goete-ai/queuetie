# Lazy provider resolution and interpretation provenance

Task **14.05** connects captured configuration, candidate selection, artifact trust,
and isolated workers through `queuetie.provider_resolution`. This is a callable
service, not a new CLI command or automatic authoring-policy enforcement. Ordinary
status, planning, editing, completion, restoration and synchronization remain
provider-free. Native raw overrides still work without any provider implementation.

## Explicit host inputs and callers

```python
from pathlib import Path
from queuetie.config import Config
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import UserTrustStore

project = Path('/absolute/project')
configuration = capture_provider_configuration(project=Config.load(project))
# User-owned input, never a directory taken from project provider configuration.
trust = UserTrustStore.from_user_environment(project_root=project)
resolver = ProviderResolver(configuration, trust)
report = resolver.resolve({'provider': 'example', 'spec': '  opaque;effort=high\r\n'})
data = report.to_dict()
```

`example` and its grammar are illustrative, not a bundled production provider.
The resolver never approves code. An external provider must already have an
independent [artifact approval or applicable user-directory policy](PROVIDER-TRUST.md).
A binding chooses a candidate; it cannot provide that authority.

For standalone use, omit the project from configuration capture and trust-store
construction. Both objects must have the same captured project context, or both
must be standalone. Project pins do not automatically become standalone approvals.
`resolve_task(task)` accepts an existing catalogue `Task` and copies only its raw
pair; it does not obtain a writer lock, select work, inherit parent/unit settings,
read a new task snapshot, or pass a tracker to a worker. A consumer publishing task
changes must still use the existing revision/publication checks.

Direct calls are independent and resolve afresh. Task 14.06 adds explicit
[invocation-local deterministic reuse](PROVIDER-INVOCATIONS.md) through
`resolver.invocation()`. CLI integration remains group 16. No interpretation or validation status is
written into task metadata, state, TODO or DONE.

## Laziness and candidate choice

`resolve(None)` returns `not_applicable / no_override`. `mode='inspect'` returns
`unchecked / not_requested` for a pair; `mode='skip'` returns
`unchecked / validation_skipped`. Those paths neither recheck configuration files,
read trust, discover candidates, capture source nor start workers. Invalid raw
pairs and invalid host arguments still fail structural checks. Configuring
`authoring_policy='required'` does not change these explicit service modes or wire
ordinary edits to validation; policy enforcement remains the author's caller.

Resolve mode rechecks configuration and performs one metadata discovery, always
including the running installation's bundled directory. It evaluates only the
requested provider. Disabled candidates are not captured. A binding also prevents
source capture of the unselected candidates for that provider. Unrelated provider
settings are neither interpreted nor forwarded to the worker.

User-local trust records determine which external candidates could be authorized.
Unapproved/revoked candidates do not need a source read. An untrusted malformed
lookalike therefore cannot hide a trusted implementation. Potentially authorized
candidates are captured without importing them, then checked against their current
approval and full declared-file fingerprint. Without an explicit binding, failure
to assess a potentially authorized competitor is not proof that another candidate
is unique. An active pinned registration that disappeared cannot silently cause a
switch to a different implementation. Explicitly disabled absent pins are excluded
from that selection rule. Revocation is not an implicit new binding.

The existing [registry rules](PROVIDER-REGISTRY.md) own duplicate identities,
ambiguity, missing/disabled/untrusted candidates, binding errors and explicit
external replacement of bundled providers. Only the selected authorized capture
is executed. Import, interface, configuration, specification or worker failure
never causes another candidate to run. No entry-point `load()` is performed in
the host; Python's [entry-point documentation](https://docs.python.org/3/library/importlib.metadata.html#entry-points)
distinguishes metadata observations from resolving the exported object.

## Typed outcomes and failure details

The existing `ModelResolution` remains the worker/data-boundary result. The
immutable `ProviderResolution` wraps it with host-assembled provenance.
`report.resolution` exposes the typed result; `report.to_dict()` retains the
existing raw/result fields and adds `model_resolution.provenance`.

| Condition | Status / reason |
| --- | --- |
| No override | `not_applicable / no_override` |
| Inspection or deliberate skip | `unchecked / not_requested` or `validation_skipped` |
| Missing provider | `unvalidated / provider_missing` |
| Disabled provider or disabled binding | `unvalidated / provider_disabled` |
| No usable authority or untrusted binding | `unvalidated / provider_untrusted` |
| Multiple eligible candidates | `plugin_error / provider_ambiguous` |
| Other selection/binding defects | `plugin_error / provider_selection_failed` |
| Incomplete discovery | `plugin_error / provider_discovery_failed` |
| Approved source/helper/declaration capture fails or changes | `plugin_error / provider_artifact_error` |
| Unsafe trust state, changed/revoked authorization during execution | `plugin_error / provider_trust_error` |
| Configuration generation changes | `plugin_error / configuration_changed` |
| Host staging/execution I/O fails | `plugin_error / provider_execution_error` |
| Complete host report exceeds its bound | `plugin_error / resolution_output_limit` |
| Selected plugin rejects a specification | `invalid / invalid_model_spec` |
| Selected plugin accepts a specification | `valid`, with no failure reason |

Worker import/interface/API/identity errors, semantic `invalid_provider_config`,
malformed results, timeout, cancellation, output limits and termination retain
their existing [typed reasons](PROVIDER-RESULTS.md). A pre-cancelled request or a
specification exceeding a tighter configured input limit does not discover code.
Malformed native TOML and policy remain structural `ProviderConfigurationError`
errors during configuration capture, not a plugin's semantic rejection.

Top-level unavailable reasons are intentionally grouped. The exact registry
reason (for example `binding_untrusted` or `binding_stale`) remains in
`provenance.selection.reason`. Assessments report approval state without claiming
an unapproved source's current contents were captured. Host failures provide a
fixed stage and code in `provenance.failure`; unexpected exception text is not
copied into diagnostics. Programming errors and host `KeyboardInterrupt` are not
relabelled as invalid model specifications.

All failed outcomes retain the exact raw pair and a null description. A revoked
or stale successful worker reply is discarded, not retained through an alternative
public success field. Incidental `stdout`/`stderr` are bounded bytes on the wrapper,
never printed or mixed into the JSON document; explicit diagnostic consumers must
render them safely. Worker exit/capture/cleanup observations remain separate from
interpretation data. `execution_requested` means the authorization handle was
called, not proof that the worker started. If that handle rejects freshness after
a worker ran, its worker observations may be unavailable; null `worker` therefore
means no returned observation, not proof that no code executed.

## Host-owned provenance

Attempted resolution records a version-one provenance object containing:

* Selected source and complete registry decision, binding origin and relevant
  candidate assessments. No loaded plugin identity is invented before a successful
  worker identity handshake.
* The selected artifact review: resolved identity, registration/distribution
  metadata receipts, complete captured-file paths/sizes/SHA-256 values, declaration
  and artifact fingerprint. Helpers, resources and package initializers are covered
  only when actually captured by the artifact service.
* The approval scope and a digest of its observed generation, not an authorization
  handle or raw approval token. Bindings are not authorization.
* Provider-specific effective-settings fingerprint, whole effective-policy
  fingerprint, exact configuration-capture fingerprint, and source receipts.
  Configuration option values and unrelated provider settings are not copied into
  provenance or implicitly forwarded as worker input.
* Running interpreter implementation/version/executable/prefixes, queuetie version
  and installation directory. This is runtime identity metadata, explicitly **not**
  a content hash or security verification of Python, its standard library or SDK.
* Available worker phase, PID, return code, enforced limits, bounded capture
  counts/completeness/truncation and cleanup observations. These observations are
  not part of a deterministic interpretation/cache key.

The loaded API version, plugin implementation version and description-schema
identifier remain on `ModelResolution`, independently of these host records.
Fingerprints use [SHA-256](https://docs.python.org/3/library/hashlib.html), identify
captured bytes/records, and are not signatures, safety claims or authentication.
The artifact's scope remains `declared_files_only`; unlisted dependencies, native
extensions, runtime/stdlib contents and arbitrary external services are not claimed
as a complete dependency closure. There is no live model-availability check.

The raw string is authoritative and remains exact, including significant Unicode,
whitespace and line endings. Worker-supplied description keys named `provenance`
remain ordinary description data and cannot replace the host's provenance object.
Properties and JSON reports return detached containers.

The complete result plus host provenance is bounded to **1 MiB canonical ASCII
JSON** and **36 container levels**, using the shared strict-JSON boundary. This is
separate from a user's tighter worker reply budget. A near-maximum worker reply
can therefore exceed the combined host-report budget after provenance is added.
That returns `resolution_output_limit`, a null description and an explicit minimal
`detail_omitted` failure record; it never silently truncates a successful report.

## Freshness and limits of the guarantee

Configuration receipts are checked before discovery, again before execution and
before returning any attempted outcome, including unavailable/error outcomes.
The selected artifact authorization handle independently rechecks source and grant
generation around its isolated worker. Changes discard stale output; this service
does not retry, refresh policy implicitly, or execute a fallback implementation.

Selection uses the captured metadata snapshot. These checks are observations, not
a multi-file transaction or protection against hostile same-user mutation between
checks. They do not promise that discovery roots can never change just after the
snapshot. Explicit [invocations](PROVIDER-INVOCATIONS.md) add coherent observation checks
and bounded reuse without bypassing approval or artifact freshness. Bounded worker
cleanup covers the existing process-group contract, not escaped descendants;
trusted code is not made into a security sandbox. Revocation cannot undo code that
already ran.

## Verification

```sh
python3 -B scripts/test.py --pattern 'test_provider_resolution*.py'
python3 -B scripts/test.py --pattern 'test_distribution.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

Focused tests exercise all outcomes, selected semantic failures, bindings and
non-fallback, untrusted lookalikes, real cancellation/source mutation, configuration
freshness, task/standalone contexts, detached provenance, helper fingerprints,
incidental output, and combined-report limits. The shared twelve-case
`provider_resolution_scenario.py` builds and installs a real provider wheel and
executes bundled, project-file and installed providers. It runs under copied
source, a fresh/reused wrapper, and an isolated wheel built from a verified source
distribution. Disposable bundled fixtures are removed and maintained installation
inputs are checked unchanged. No first-party provider placeholders are shipped.

Evidence is under `verification/task-14.05/`; the adjacent archive report records
post-packaging verification. Linux execution does not close the pending macOS or
minimum-supported-Python platform qualifications.
