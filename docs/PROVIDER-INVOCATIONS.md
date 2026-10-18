# Invocation-local deterministic provider resolution

Task **14.06** adds `queuetie.provider_invocation`. A command can explicitly share
interpretations through one `ProviderInvocation`. Direct `ProviderResolver.resolve`
and `resolve_task` calls still resolve afresh. Ordinary tracker commands do not
create invocations, discover providers or enforce provider authoring policy.

## Explicit lifetime

Given a [configured resolver with independent trust](PROVIDER-RESOLUTION.md):

```python
from queuetie.provider_invocation import InvocationLimits

with resolver.invocation(limits=InvocationLimits(
        max_entries=128, max_bytes=8 * 1024 * 1024, max_providers=128)) as invocation:
    first = invocation.resolve({'provider': 'example', 'spec': '  raw\r\n'})
    repeated = invocation.resolve({'provider': 'example', 'spec': '  raw\r\n'})
    task_report = invocation.resolve_task(captured_task)
    counters = invocation.cache_info()
```

`example` is illustrative. An executor supplies the captured task and still owns
its task-definition revision/publication checks. Different task IDs with the same
exact request may share a result. The service never assigns models, changes task
status, acquires a tracker lock, or writes descriptions to TASKS/state/TODO/DONE.

A scope is private to that object, not a module, process, project or disk cache.
There is no automatic global cache or TTL. Use a context manager, or call `close()`
in a `finally` block. Closing releases retained results and provider pins and is
idempotent. Using a closed scope is a host error. `clear_cache()` releases result
bytes but **does not refresh or forget input-generation pins**.

A lock serializes requests within one scope, including worker execution, freshness
checks and insertion. Concurrent identical requests therefore do not launch duplicate
workers. Waiting callers check their cancellation token before doing provider work;
they may wait for the current bounded worker attempt. Separate scopes are independent.
No claim of general task scheduling or parallel provider execution is made here.

## Exact request and identity keys

A lookup seed binds the exact decoded provider/specification pair, the selected
registration, the full declared code/data/dependency artifact fingerprint, its
independent authorization generation, the captured configuration and provider
settings, the trusted runtime identity, and the invocation's metadata/trust
observation. The final key also binds the loaded plugin's provider ID, API version,
implementation version and description-schema identifier. The latter are learned
from the first validated worker reply, not by importing code in the host.

Significant whitespace, BOM, line endings and Unicode normalization differences
are never merged. There is no canonicalization, environment interpolation or
model ranking. Loaded versions do not by themselves identify code: changing a
helper or declared catalogue invalidates reuse even without a version bump.
Changing versions or settings requires the corresponding new captured generation.

Only completed `valid` interpretations and deterministic `invalid_model_spec`
rejections are retained. Missing/untrusted/disabled outcomes, configuration and
plugin errors, timeouts, cancellation, output-limit failures, protocol errors and
unconfirmed execution are not result-cache entries. Inspection, explicit skip and
absent overrides do not discover providers or consume entries/pins. A pre-cancelled
request does not do provider discovery, including when a matching entry exists.

## Freshness is required on hits

An entry is **not an authorization capability**. Every attempted request still
performs metadata discovery, candidate selection, non-executing artifact review,
and current approval checks. Hits avoid worker creation, import and parsing—not
all filesystem I/O. The host does not retain loaded provider objects or long-lived
approval handles. No import or network call is used to determine a cache key.

The scope lazily pins one canonical metadata/trust/configuration observation on
its first attempted resolution. Subsequent attempts and final observations must
match it. Selected artifact/authorization identities pin per provider on first
use, independently of the result LRU. This avoids reading unselected, unapproved
provider source merely to begin an invocation. New registrations, changed installed
metadata or grants, and a changed captured configuration invalidate the scope.
Even an unrelated trust-store change conservatively requires a new scope.

Source/helper changes, unsafe or revoked authorization, and stale configuration
retain the resolver's precise failure when first detected. A metadata/generation
mismatch returns `plugin_error / invocation_changed`; exceeding bounded snapshot
or provider-pin capacity returns `plugin_error / invocation_limit`. Failures have
null descriptions and preserve the requested raw pair. These conditions discard
all cached entries. Later attempted resolutions return `invocation_changed`
without implicitly recapturing inputs or executing another implementation. Raw
inspection/skip/absence remain usable until the object is closed.

Configuration and selected authorization are rechecked after the final metadata
observation as well, so an observable change during that check cannot leave a
cached success exposed. A host exception or interrupt also invalidates retained
entries. A new invocation with newly captured configuration and independently
approved artifacts is the deliberate way to accept new inputs.

These are coherent **observations**, not a multi-file filesystem transaction. Code
already executed cannot be undone if a change is detected afterward. Inputs can
change just after the last check. Runtime/stdlib contents and undeclared external
services are not fingerprinted; see the declared-files-only scope in
[artifact trust](PROVIDER-TRUST.md). This is not a sandbox for hostile same-user code.

## Bounds and eviction

`InvocationLimits` is immutable and validates exact integers, rejecting booleans.
Defaults are **128 result entries, 8 MiB of retained payload/key text, and 128
selected-provider pins**. Supported ceilings are 4,096 entries, 64 MiB and 4,096
pins. `max_entries=0` or `max_bytes=0` disables result retention; provider pins
still protect the invocation from mixing generations.

A deterministic least-recently-used policy evicts old results to satisfy both
entry count and byte limits. The byte counter includes the complete canonical
ASCII JSON report (including its exact raw string and host provenance), retained
stdout/stderr bytes, and both 64-character key digests. It does not claim to measure
Python object overhead or process RSS. Object counts and provider pins are bounded
separately. Worker, artifact and configuration transient allocations retain their
existing independent bounds. Metadata/trust observation documents are limited to
1 MiB canonical JSON and 36 container levels before fingerprinting.

An individually oversized result is returned intact but not retained. It is never
truncated to fit the cache. The existing complete-resolution limit still applies:
if adding invocation provenance makes a report too large, it fails explicitly and
is not stored as a valid interpretation. Eviction and `clear_cache` do not forget
selected-provider identities. Reaching the provider-pin limit fails closed rather
than quietly mixing snapshots.

`cache_info()` returns detached counters: entries, retained bytes, pinned providers,
lookup hits/misses, evictions, oversized/disabled-retention bypasses, limits and
closed/invalidated state. It contains no source code, raw specification or reusable
trust token. A hit counts a successful lookup, even if a later freshness or
cancellation check rejects that attempt. Transient outcomes are not cached.

## Reports, detachment and deterministic provider obligations

Every returned object is independent. Cache payloads are immutable serialized bytes;
hits reconstruct validated result objects. Mutating an output dictionary, nested
description, raw pair or provenance cannot alter a future report. Byte captures
are immutable and are never printed by the service.

`model_resolution.provenance.invocation` reports the scope ID, snapshot fingerprint,
cache key, hit flag and worker-observation origin. For a hit, `execution_requested`
is false: no authorization handle was executed by that attempt. Existing worker
PID, exit and capture observations identify the **original** execution and are
explicitly labeled `original_execution`, not a fictitious new worker. First attempts
are labeled `current_attempt`. Invocation IDs and execution observations are host
provenance, not part of the provider's deterministic description.

The plugin contract requires the same raw string, artifact identity, declared
packaged interpretation data and explicit non-secret configuration to produce the
same interpretation and diagnostics. Providers must declare helper modules,
catalogues and resources in their `.provider.json` artifact declarations and
version their structured description schema appropriately. Network state, wall
clock, randomness, implicit account access, credentials and undeclared ambient
configuration must not determine local interpretation. A model-availability query
is a separate operation, not a cache input guessed by queuetie.

Arbitrary Python cannot be proven deterministic by memoization. A nonconforming
trusted plugin can violate that contract. No probabilistic sampling, remote model
list lookup, hidden credential discovery or promise of a security sandbox is
introduced. Plugin conformance tooling remains task 14.07.

## Reproduction and coverage

```sh
python3 -B scripts/test.py --pattern 'test_provider_invocation*.py'
python3 -B scripts/test.py --pattern 'test_distribution.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

Focused tests count real approved-worker calls rather than relying on timing
speedups. They cover raw identity, providers/settings/versions, changed helpers
and grants, late configuration/artifact changes, deterministic rejections,
non-retained errors, cancellation, concurrent identical requests, empty overrides,
mutation isolation, LRU byte/count eviction, provider-pin and snapshot bounds, and
large repeated inventories. There is no new persistence format.

The shared ten-case `provider_invocation_scenario.py` builds and installs a real
provider wheel with a declared helper. The same scenario resolves installed,
project-file and bundled fixtures in copied source, fresh/reused wrapper and an
isolated wheel built from a verified source distribution. It also creates actual
queuetie tasks through the CLI and verifies their shared request and unchanged
tracker inputs. Ordinary CLI commands remain provider-free. No first-party
placeholder providers are shipped.

Evidence is under `verification/task-14.06/`; final-archive results are recorded
in the adjacent verification report. Linux execution does not qualify the pending
macOS or minimum-supported-Python tasks.

## Bounded lookup and reporting measurements (22.05)

The result LRU now has a bounded seed-to-final-key index: hits and misses do not
scan retained entries. The loaded-identity key, freshness/authorization checks
and payload-byte accounting are unchanged. Eviction, clear, invalidation and
close remove index references with their entries. See the maintained
[model-work guards and measurements](MODEL-WORK-BOUNDS.md) for maximum-capacity
lookup assertions, large unit/member reports, selected-load counts, hostile
worker cleanup and same-script before/after observations.
