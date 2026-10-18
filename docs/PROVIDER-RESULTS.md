# Strict provider results and typed local outcomes

**Owner: 14.02.** The data boundary is implemented in
[provider_json.py](../src/queuetie/provider_json.py),
[provider_results.py](../src/queuetie/provider_results.py) and
[provider_transport.py](../src/queuetie/provider_transport.py). It complements the
[SDK](PROVIDER-API.md), rather than making unvalidated SDK containers trustworthy.
All modules use the standard library and Python 3.11-compatible syntax.

This is not provider discovery, trust approval, a worker launcher, a bounded pipe
reader, a model CLI command or model execution. No provider is imported or called
by these functions. Queuetie's existing package initializer exports Tracker; that
import does not construct/read a tracker, and the boundary receives no tracker or
publication handle. Ordinary tracker paths do not import these boundary modules.

## Enforced outcome representation

`ModelResolution` is an immutable host record with validated construction. Its
`model_override`, `description` and `to_dict()` accessors return detached mutable
JSON data. The supplied request, description, identity and diagnostic records are
copied; changing input containers or a returned report cannot change the recorded
interpretation. Descriptions are retained internally as bounded immutable JSON
bytes, not live plugin-owned containers. No result is written into task metadata.

`to_dict()` separates `model_override` (exact native pair or null) from
`model_resolution`. The latter has exactly `status`, `reason`, `validation_scope`,
`plugin`, `description_schema`, `description`, and `diagnostics`. Scope is always
`local`: this identifies the kind of validation, not a claim that an unchecked or
unavailable request was actually validated. Success does not prove credentials,
account access, service reachability, live availability or execution.

| Status | Allowed reason | Invariants |
| --- | --- | --- |
| `not_applicable` | `no_override` | The only outcome with a null raw request; no identity, description or diagnostics. |
| `unchecked` | `not_requested`, `validation_skipped` | Exact request retained; no loaded identity or description. |
| `valid` | null | Bound API/provider identity, independent implementation/schema versions, strict object description; info/warning diagnostics only. |
| `unvalidated` | `provider_missing`, `provider_disabled`, `provider_untrusted` | Request retained; no loaded identity or description. Missing plugins are not rejected specs. |
| `invalid` | `invalid_model_spec` | Functioning plugin identity, at least one error diagnostic, null description. |
| `plugin_error` | See below | Request retained, at least one error diagnostic, null description; identity can be absent when loading never succeeded. |

Other statuses/reasons and inconsistent combinations are rejected. Unattempted
outcomes cannot claim a loaded plugin identity. Nonfailure outcomes cannot carry
error diagnostics. The immutable `OUTCOME_REASONS` registry and `ResolutionStatus`
and `ResolutionReason` typing aliases describe the version-one vocabulary.

The complete `plugin_error` reason registry is maintained here in the same
vocabulary as `OUTCOME_REASONS` (including resolver and invocation failures):

<!-- plugin-error-reasons:start -->
`provider_ambiguous`, `invalid_provider_config`, `import_failed`,
`missing_dependency`, `invalid_plugin_interface`, `unsupported_api_version`,
`provider_identity_mismatch`, `plugin_exception`, `worker_timeout`,
`worker_terminated`, `worker_cancelled`, `worker_input_limit`,
`worker_output_limit`, `worker_protocol_error`, `invalid_plugin_result`,
`provider_selection_failed`, `provider_discovery_failed`, `provider_artifact_error`,
`provider_trust_error`, `provider_execution_error`, `configuration_changed`,
`resolution_output_limit`, `invocation_changed`, `invocation_limit`.
<!-- plugin-error-reasons:end -->

These are not model rejections. Fine-grained selection/trust observations remain
in host provenance. Retry only after addressing the recorded cause; never convert
a stale binding, changed invocation or exhausted budget into successful fallback.

When present, `plugin` contains `provider`, `api_version`, and `version`.
`description_schema` is separate. Bound identities must be exact SDK
`PluginIdentity` records satisfying the existing interface checks. A mismatched
provider or unsupported API cannot label a result valid. Full selected-source,
artifact/dependency and configuration provenance is supplied by the
[14.05 resolver](PROVIDER-RESOLUTION.md): this boundary
does not invent fingerprints or claim that an identity is a trust receipt.

## SDK result and failure conversion

```python
from queuetie.provider_api import Diagnostic, ModelSpecResult
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_results import result_from_plugin

request = {"provider": "example", "spec": "  model;effort=high\r\n"}
identity = PluginIdentity(1, "example", "1.0+catalogue.3", "example.model.v1")
# In production this data comes from an explicitly trusted, checked provider.
returned = ModelSpecResult(
    {"model": "model", "parameters": {"effort": "high"}},
    (Diagnostic("catalogue.advisory", "Locally interpreted only", "info"),),
)
result = result_from_plugin(request, identity, returned)
assert result.status == "valid"
assert result.model_override == request
assert result.description["model"] == "model"
```

`result_from_plugin(request, identity, returned)` accepts an exact SDK
`ModelSpecResult`, not an arbitrary object exposing similar properties. It does
not call a provider. Malformed results, descriptions or diagnostics become
`plugin_error` / `invalid_plugin_result`; the trusted request is retained and
partial output is discarded. Invalid caller requests/identities instead raise a
`ResultBoundaryError`, since those are host input defects, not model rejections.

`result_from_exception(request, identity, error)` distinguishes exact SDK
`InvalidModelSpecError` (`invalid` / `invalid_model_spec`) from
`InvalidProviderConfigError` (`plugin_error` / `invalid_provider_config`). The
validated exception message becomes a primary error diagnostic, followed by the
validated supplied diagnostics. Malformed exception fields become
`invalid_plugin_result`. Subclasses/other ordinary exceptions are unexpected
`plugin_exception` failures, with a fixed diagnostic: their `str`/`repr` hooks and
messages are not evaluated or echoed. `SystemExit`, `KeyboardInterrupt`, and
other non-Exception lifecycle events are not accepted by this conversion helper;
later worker control owns handling them. They never become an invalid spec.

## Strict JSON and resource limits

`encode_json_object` validates data and emits deterministic compact ASCII JSON.
`decode_json_object` consumes built-in UTF-8 bytes and validates both wire and
canonical representations. Object keys sort by Unicode code-point order. Only
exact built-in dict/list/string/integer/float/boolean/null values are permitted;
there is no default encoder, coercion, object traversal hook or arbitrary class
serialization. Dict/list subclasses, tuples, sets, decimal objects and nonstring
keys are rejected. Shared acyclic subcontainers are allowed and copied; cycles
are rejected.

| Limit | Version-one definition |
| --- | --- |
| Result bytes | 1,048,576 bytes for the **complete canonical reply**, not just its description; input wire bytes have the same cap. |
| Description depth | 32 containers, counting the root object as one. Scalars do not add depth. |
| Reply depth | 36 containers, reserving the fixed envelope layers without reducing the permitted description depth. |
| Integer magnitude | At most 640 decimal digits, excluding sign, independent of the process-wide Python conversion setting. No float coercion. |
| Diagnostic count | At most 256, including a synthesized primary exception diagnostic. |
| Diagnostic message | Nonempty, at most 16,384 decoded UTF-8 bytes; included again in the complete reply budget. |
| Raw specification | Existing 16,384 decoded UTF-8 byte storage contract, unchanged. |
| Correlation ID | 1–128 ASCII characters, matching `[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}`. |

Canonical size includes every punctuation and escaped Unicode character. A
non-ASCII wire representation can fit its input budget but exceed its canonical
budget and must be rejected. The constructor reserves a maximum-size correlation
ID so every accepted outcome fits a reply. Near-limit success is tested; oversized
output is rejected, not silently truncated. Lower byte/depth budgets can be
supplied to the JSON helpers; booleans and ceilings above the fixed limits are
invalid host options. Configurable user ceilings and stream execution limits are
implemented by [14.04 worker limits](PROVIDER-LIMITS.md), outside this pure data boundary.

Finite floats and exact bounded integers remain their original types, including
negative floating zero. NaN/Infinity, exponent overflow to infinity, lone
surrogates, invalid UTF-8, UTF-16/32 and a leading BOM in transport are rejected.
BOM and control characters *inside JSON strings* remain exact data. Valid surrogate
pairs in JSON escapes decode to a scalar. No Unicode normalization is applied.

Duplicate decoded object keys are rejected at every nesting level, including
keys with different escape spellings. Wire depth is checked lexically before
recursive decoding; decoded structures are then fully checked. Trailing documents,
logs, comments, literal unescaped control characters and malformed JSON are not
accepted. Size accounting bounds repeated shared-container expansion, and numeric
conversion limits apply before expensive decimal conversion. These are data
budgets, not an OS memory limit or sandbox guarantee.

## Diagnostics and safe presentation

A diagnostic must be an exact SDK `Diagnostic` record. Codes match
`[a-z][a-z0-9_.-]{0,127}` and severity is exactly `info`, `warning`, or `error`.
Messages preserve Unicode, newlines and attempted terminal controls as data.
Offsets are either both absent or paired built-in integers (not booleans), with
`0 <= start <= end <= len(raw_spec)`. They count Unicode code points, not UTF-8
bytes, graphemes or display columns; empty spans, including end-of-input, are
valid. Configuration diagnostics cannot have raw-spec offsets.

`render_resolution(result)` is a reversible one-line ASCII JSON display primitive.
It escapes controls, bidi marks and non-ASCII characters without changing the raw
or structured machine result. It does not print, select streams, interpolate
markup, or concatenate a shell command. The [human/JSON CLI contract](MODEL-PRESENTATION.md) preserves
this display/data distinction. Boundary error summaries themselves are fixed ASCII
text and never interpolate unknown keys, invalid values or exception strings.

## Versioned reply codec

The result codec uses `WORKER_PROTOCOL_VERSION = 1`, independently of SDK API and
CLI envelope versions. A reply has exactly these fields:

```json
{
  "protocol_version": 1,
  "kind": "model_resolution",
  "request_id": "request:1",
  "data": {
    "model_override": {"provider": "example", "spec": "model"},
    "model_resolution": {
      "status": "valid",
      "reason": null,
      "validation_scope": "local",
      "plugin": {"provider": "example", "api_version": 1, "version": "1.0"},
      "description_schema": "example.model.v1",
      "description": {"model": "model"},
      "diagnostics": []
    }
  }
}
```

`encode_worker_reply(result, request_id=...)` encodes only worker-side `valid`,
`invalid`, or `plugin_error` outcomes. A worker cannot return host-only delegation,
unavailability or unchecked states. `decode_worker_reply(payload, request_id=...,
model_override=..., expected_plugin=...)` requires the exact correlation token,
raw request, complete schema and supported protocol. `expected_plugin` optionally
binds an already captured full identity including implementation and description
versions. Unknown/missing keys, boolean protocol versions, malformed diagnostics
and explicitly null/partial wire offsets are rejected. Optional offsets use
omission, not null. Failed replies must not carry a description.

The strict decoder raises `ResultBoundaryError` on defects.
`accept_worker_reply` instead returns `plugin_error` / `worker_protocol_error`
with a fixed diagnostic and the **host-captured pair**, discarding all untrusted
partial data. Host argument mistakes still raise. Neither function reads a pipe,
starts a process, discovers a provider or grants trust to a result.

The stable boundary diagnostic codes include `object_required`, `invalid_json_type`,
`invalid_json_key`, `cyclic_json`, `json_too_large`, `json_too_deep`,
`non_finite_number`, `number_too_large`, `duplicate_json_key`, `invalid_json`,
`invalid_wire_type`, `invalid_text`, `text_too_large`, `invalid_unicode`,
`invalid_request`, `invalid_identity`, `invalid_record`, `invalid_outcome`,
`invalid_result_type`, `invalid_exception`, `invalid_diagnostics`,
`invalid_diagnostic`, `invalid_diagnostic_code`, `invalid_diagnostic_severity`,
`invalid_diagnostic_span`, `invalid_worker_message`, `request_mismatch`, and
`identity_mismatch`. These describe defects, not CLI exit statuses. Groups 14 and
16 separately own runtime integration and CLI policy.

## Qualification

```bash
python3 scripts/test.py --pattern 'test_provider_*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

[Result/JSON tests](../tests/test_provider_results.py) cover all states, limits,
mutation isolation, malformed SDK records, Unicode, numbers, cycles, code-point
spans and controls. [Reply tests](../tests/test_provider_transport.py) exercise
schema/correlation/request/identity failures and a deterministic malformed-node
corpus. The [shared scenario](../tests/provider_results_scenario.py) runs from
source, a fresh wrapper interpreter and an isolated wheel built from a verified
source distribution. It verifies module origins and all six outcomes without
executing a provider or inventing model CLI commands. Task 14.03 now supplies [selected workers](PROVIDER-WORKERS.md); 14.04 supplies [bounded cancellation/cleanup](PROVIDER-LIMITS.md). Discovery, full provenance and all five first-party providers are supplied by
the [current integration](NATIVE-MODELS.md); the wire boundary described here
remains separate from host-only provenance.

Python's [JSON documentation](https://docs.python.org/3.13/library/json.html)
describes permissive defaults for repeated names and non-finite numbers; this
boundary deliberately overrides them. Python's
[integer-conversion limits](https://docs.python.org/3.13/library/stdtypes.html#integer-string-conversion-length-limitation)
explain why the protocol uses a fixed decimal budget without changing global
interpreter settings. No third-party runtime dependency is introduced.


Task 14.04 extends the existing `plugin_error` reason vocabulary with
`worker_cancelled` (host token cancellation) and `worker_input_limit` (a tighter
execution request-size budget). These are not model-specification rejections.
Timeout/output failures retain `worker_timeout` / `worker_output_limit`.


## Resolver-layer outcomes (14.05)

The host resolver adds `provider_selection_failed`, `provider_discovery_failed`,
`provider_artifact_error`, `provider_trust_error`, `provider_execution_error`,
`configuration_changed` and `resolution_output_limit` to the version-one
`plugin_error` reason vocabulary. Failed outcomes still require error diagnostics,
retain the captured raw pair, and have no description. Fine-grained selection,
artifact and trust reasons live in detached host provenance, not plugin claims.
The worker's base reply schema is unchanged: the resolver appends provenance
only after receiving and checking the worker's typed outcome.
