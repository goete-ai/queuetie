# Provider SDK contract — API version 1

**Owner: 14.01.** This is the supported Python interface for provider authors,
implemented in [provider_api.py](../src/queuetie/provider_api.py). Explicit host
checks are in [provider_contract.py](../src/queuetie/provider_contract.py).
Both use only the standard library and Python 3.11-compatible syntax. The wheel
ships a `py.typed` marker so installed consumers can use the inline annotations.

The SDK module does not discover or approve code. The product separately provides
[discovery](PROVIDER-DISCOVERY.md), [approval](PROVIDER-TRUST.md),
[isolated workers](PROVIDER-WORKERS.md), [strict results](PROVIDER-RESULTS.md) and
[model CLI integration](NATIVE-MODELS.md), with all five bundled providers.
A checked interface is not a successful model validation. Start with the
[executable provider-author guide](PROVIDER-AUTHORING.md), or see the
[implementation plan](MODEL-OVERRIDES-PLAN.md) and [executor boundary](MODEL-EXECUTOR-CONTRACT.md).

## Export and structural typing

A file plugin exports an already-constructed object named `plugin`. A packaged
entry point in the `queuetie.providers` group resolves to the same kind
of object, conventionally `package.module:plugin`. Neither route exports a factory
or a class to instantiate. Optional extra object attributes are allowed but are
not inspected by this API. There are no mandatory base classes, decorators,
registration calls, third-party libraries or annotations on an implementation.

`ProviderPlugin` is a typing `Protocol`. Its read-only properties may be supplied
by ordinary class/instance attributes or properties. It is deliberately **not**
`runtime_checkable`: runtime protocol membership would not validate member types
or signatures. Consumers use explicit interface checks, not `isinstance`.

The required members are:

| Member | API v1 contract |
| --- | --- |
| `api_version` | Built-in `int`, exactly `PROVIDER_API_VERSION` (`1`); not a boolean, float, string or integer subclass. |
| `provider_id` | Built-in `str`, exactly the registration/request identity, matching `[a-z][a-z0-9_-]{0,63}`. |
| `plugin_version` | Built-in `str`, 1–128 printable ASCII characters with no whitespace, controls or DEL. |
| `description_schema` | Built-in `str`, 1–256 printable ASCII characters with no whitespace, controls or DEL. |
| `parse_model_spec` | A synchronous callable with the call contract below, returning `ModelSpecResult` or raising a documented failure. |

Implementation version and description-schema identifier are separate opaque
identities, not semver ranges, numbers to coerce, model names, import paths or URLs
to follow. For example, implementation `7.2.0+data.2026` may emit
`example.model.v3` under API `1`. A code fix need not change the description schema;
a change to the schema's meaning requires a new description identity. Changes
incompatible with this SDK require a different API version. Unsupported API
integers are rejected before inspecting the parser, with no fallback.

## One synchronous operation

```python
def parse_model_spec(raw_spec, *, config):
    ...
```

For bound methods, `self`/`cls` is not part of the checked signature. Both named
parameters are required. `raw_spec` must be positional (positional-only is also
accepted), and `config` must be keyword-only. No defaults, extra parameters,
`*args` or `**kwargs` are accepted in API v1. This deliberately narrow interface
prevents accidental ambient/default configuration and hidden tracker arguments.
Use configuration keys rather than additional call parameters.

Regular bound methods, static/class methods and callable instances may implement
this contract. Classes masquerading as parser callables, coroutine functions,
generator functions and async-generator functions are rejected. A decorator must
expose the actual two-parameter calling signature; inspecting the wrapped original
instead of the callable that will run is not sufficient. Annotations are optional;
string annotations are never evaluated to establish conformance. A return type
annotation does not prove that the returned value is a `ModelSpecResult`.

There is no separate `validate`/`to_json` pair. A successful parse validates and
interprets the provider's language in one operation. The host supplies only:

**Raw text:** the exact decoded, structurally valid task specification, retaining
Unicode, significant whitespace, BOM and line endings. Never trim, interpolate,
execute, replace with an alias, or overwrite the stored request.

**Explicit configuration:** `ProviderConfig`, a read-only *interface* to a mapping
of string keys to JSON values, captured from deliberate, non-secret settings.
A plugin may inspect this configuration but must not mutate it. The type alias
does not itself freeze nested dictionaries/lists. The worker transport boundary
validates and detaches all input/output data. No Tracker, filesystem/publication
handle, credentials, inherited environment settings, live vendor configuration
or implicit configuration lookup is supplied by the SDK. Configuration is required
even when empty. The SDK cannot automatically prove that an arbitrary string is
not a credential; callers and providers are responsible for keeping secrets out.

Interpretation must be deterministic, local and offline, depending only on the raw
string, explicit configuration and identified plugin/packaged interpretation data.
Do not call a model, discover credentials, perform network lookups, modify task
files or emit a replacement CLI envelope. These are trusted-code requirements,
not a sandbox guarantee.

## Results and diagnostics

`ModelSpecResult(description, diagnostics=())` has two frozen top-level fields.
`description` is a provider-specific JSON **object**, typed `JSONObject`.
`diagnostics` is a tuple of `Diagnostic` objects, empty by default. A successful
result may contain `info` and `warning` diagnostics, never an error diagnostic.
The description is not an authenticated request, a shell command, an execution
policy, proof of live model availability or evidence of actual task execution.
It is derived data and must not be persisted as the authoritative task request.

`Diagnostic(code, message, severity='error', start=None, end=None)` describes one
issue. Codes are stable provider-defined identifiers; messages are data, not
terminal-safe output or machine-readable categories. The allowed severities are
`info`, `warning` and `error`. Optional offsets must be provided together and use
zero-based Unicode code-point indices into the unmodified raw string, with an
inclusive start and exclusive end: `0 <= start <= end <= len(raw_spec)`. They are
not UTF-8 byte or display-column positions, and booleans are not integers here.
Configuration diagnostics have no raw-spec span.

The types are authoring containers, **not validators**. Frozen fields do not make
a nested dictionary immutable, and Python annotations do not enforce runtime
values. Task **14.02** implements the [strict host boundary](PROVIDER-RESULTS.md): checking types, Unicode,
finite numbers, object keys, cycles, size/depth, spans, diagnostic codes/messages
and outcome consistency, followed by detached output. Its reply codec also checks malformed messages. Task 14.03 now supplies [selected worker launch and separated streams](PROVIDER-WORKERS.md);
14.04 supplies [configurable bounded execution and cleanup](PROVIDER-LIMITS.md). Do not accept plugin output
as trustworthy JSON merely because its outer object uses these dataclasses.

## Failures are distinct

Raise `InvalidModelSpecError(message, diagnostics=...)` for an expected rejection
of the specification by a functioning parser. Raise
`InvalidProviderConfigError(message, diagnostics=...)` for invalid explicit
configuration. Configuration failures are plugin/configuration errors, **not**
invalid task requests. A provider should validate its configuration before using
it to interpret a specification.

Both exceptions preserve the ordinary exception message and snapshot the supplied
diagnostic sequence into a tuple. Their public classes are distinct siblings;
neither is a subclass of the other. Their diagnostics still require host-side
validation. Do not catch `Exception` around the parser and relabel everything as
an invalid specification. Programming errors such as `TypeError`/`RuntimeError`
remain unexpected failures; `SystemExit`/interrupts require worker handling and
must not become a model rejection. The interface checker does not invoke parsers
or catch/reclassify their eventual call failures. Typed resolution outcomes and a result-reply codec are provided by 14.02;
worker execution and lifecycle handling remain in 14.03–14.04.

## Explicit host checks (already loaded, trusted objects only)

```python
from queuetie.provider_contract import validate_plugin, validate_plugin_module

# Inside the worker, after explicit trust/selection/loading:
checked_file = validate_plugin_module(loaded_module, provider_id="example")
checked_entry_point = validate_plugin(loaded_object, provider_id="example")
```

`validate_plugin_module` requires an actual module with a literal `plugin` export
in its namespace; it does not invoke a module's dynamic `__getattr__` to fabricate
an export. It does not accept or open a file path. `validate_plugin` consumes the
object, not an entry-point registration string. Neither function imports a
provider, creates an instance, discovers candidates or calls `parse_model_spec`.
The expected `provider_id` is mandatory and validated before object-member access.

A successful check returns `ValidatedPlugin`: a frozen `PluginIdentity` containing
the four checked identity fields and the captured `parse_model_spec` callable.
Each required attribute is fetched once, checked, and retained rather than
re-read after validation. The callable remains arbitrary Python with potentially
mutable code/state; this is **not** a code fingerprint, trust receipt, pure-function
proof, model outcome or execution authorization. Signature introspection can be
misrepresented by Python objects; later calls/results still require validation.

Checking properties and signatures itself can execute plugin code. These functions
must therefore run only after trust is established, ultimately inside the bounded
worker. They must never be used in ordinary catalogue reads, planner operations,
help, completion or metadata-only discovery. The SDK has no timeout, sandbox,
trust store, artifact pinning, deep-copy transport or output-capture mechanism.

## Interface errors

Plugin defects raise `PluginContractError`, with stable SDK fields `code` and
`member`. `str(error)` is a diagnostic summary, not a category. Invalid caller
identifiers raise `ValueError`; omitted required Python arguments raise
`TypeError`. SDK interface codes are distinct from the outer CLI/model-resolution reason
codes; the host maps typed boundary failures without classifying English text.

| Code | Meaning |
| --- | --- |
| `invalid_module` | File checker did not receive an already-loaded module. |
| `missing_export` | Module has no literal `plugin` export. |
| `invalid_plugin` | Export/object is null, a module or a class rather than an instance. |
| `missing_member` | A required attribute is unavailable (attribute lookup raised `AttributeError`). |
| `member_access_failed` | A required attribute raised another ordinary exception. |
| `invalid_member` | Required value has the wrong type, grammar or range, or parser is not a callable instance. |
| `unsupported_api_version` | Integer API version is not supported. |
| `provider_identity_mismatch` | Declared identity differs from the requested registration. |
| `invalid_signature` | Signature is unavailable, malformed or outside the explicit v1 call shape. |
| `unsupported_callable` | Parser is coroutine/generator/async-generator code. |

Interface summaries do not interpolate plugin values, parser signatures or raw
exception text. A chained cause retains diagnostic detail for developers; it must
not be dumped unescaped into public CLI output. Attribute/introspection interrupts
and `SystemExit` propagate rather than being silently suppressed.

## Reproduction and boundaries

Run the focused SDK tests and complete suite:

```bash
python3 scripts/test.py --pattern 'test_provider_sdk*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

[Unit coverage](../tests/test_provider_sdk.py) checks duck-typed implementations,
missing/wrong fields, signatures, exact identities, version rejection, annotation
strings, changed descriptors and documented failure classes. The
[shared SDK scenario](../tests/provider_sdk_scenario.py) explicitly loads a trusted
[file fixture](../tests/fixtures/provider_sdk/fixture_plugin.py) and a standard-library
`EntryPoint` object, and verifies exact text/configuration and failure behavior.
It runs from source, the freshly bootstrapped wrapper's interpreter and the
existing isolated installed-wheel test. It does not claim discovery, registry
trust or bounded worker execution. Those remain separate tasks.

The wrapper accepts tracker commands, not arbitrary Python programs. Its SDK test
uses the wrapper-created interpreter and the same explicit source path the wrapper
uses; the installed-wheel test uses no source `PYTHONPATH` and checks installed
module origins. The wheel contains the runtime SDK and typing marker, not fixtures.

## Python references

The design follows Python's [Protocol typing contract](https://docs.python.org/3.11/library/typing.html#typing.Protocol),
[signature inspection](https://docs.python.org/3.11/library/inspect.html#inspect.signature)
and [PEP 561 inline-typing marker](https://peps.python.org/pep-0561/).
The tests do not require a type checker or third-party runtime library. Syntax
checks against the 3.11 grammar are not a claim of running a Python 3.11 interpreter;
platform qualification records the actual interpreter used.

## Deterministic interpretation and invocation reuse

[Invocation-local reuse](PROVIDER-INVOCATIONS.md) keys exact raw text, declared
code/dependency/data artifacts, explicit configuration and loaded identity. Plugins
must not consult account state, a network catalogue, clock, randomness or implicit
configuration to choose their interpretation or diagnostics. Package interpretation
data and declare it alongside helpers in the artifact manifest. Cache hits cannot
prove that arbitrary trusted Python obeys this contract; they avoid repeated
approved worker execution without normalizing specifications or granting trust.

## Reusable author checks (14.07)

The [conformance tooling and two grammars](PROVIDER-CONFORMANCE.md) now ship as a
separate explicit author command/API. It checks exact results and diagnostics
through independently approved fresh workers, with finite deterministic repeat
checks. The examples require no SDK inheritance and are not production providers.
