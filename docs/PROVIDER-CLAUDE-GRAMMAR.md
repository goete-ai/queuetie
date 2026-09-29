# Claude model-request grammar, version 1

Task **18.01** specification and executable fixtures; not the runtime provider.
The public plugin implementation belongs to 18.02 and its installed/workflow
qualification to 18.03. This document does not claim either task, the sequence
gate, or model execution is complete. See [the design plan](MODEL-OVERRIDES-PLAN.md)
and [the public plugin API](PROVIDER-API.md).

The provider ID is `claude`, public provider API version is **1**, and the JSON
description schema is **`queuetie.claude.model.v1`**. These versions are distinct
from the dated capability evidence revision, **`claude-capabilities-2026-09-29.1`**.
An incompatible grammar or description change requires a new version. Updating
reviewed model facts requires a new evidence revision and reviewed fixtures; it
must not silently change historical evidence. This specification owns its syntax:
it is neither a Claude Code settings file nor a complete Messages API request.

## Reviewed evidence and its limits

The primary-source review was performed on **2026-09-29 UTC**. The exact requested
and resolved URLs, sections, paraphrased observations and uncertainties are in
[`sources.json`](../tests/fixtures/provider_claude/sources.json). The pages are
mutable and exposed no immutable source revision; the revision above identifies
this local review, not an Anthropic release or a page hash. No account, user
settings, environment credentials, Claude process, model listing or service was
queried. An accepted fixture means the request passes this offline contract, not
that a client will execute it or an account can access that model.

The starting [Claude Code model configuration documentation][code-model-config]
describes aliases, a runtime-default reset, and a planning mode. Targets and
controls depend on client revision, provider and settings. For example, the
reviewed version notes require client v2.1.284 for Sonnet 5.5 and v2.1.280 for
Opus 5.5. Client effort defaults can differ from the API: reviewed Code defaults
include Opus 4.7 `xhigh` and Sonnet 5.5 `medium`. These are observations, not
inferred defaults or client-version requirements imposed by this interpreter.

The [model ID documentation][api-model-ids] distinguishes listed dateless 4.6+
snapshot IDs from earlier aliases. Consequently, neither “contains a date” nor
“starts with claude” is our alias/capability algorithm. The table uses exact
identifiers only. [Effort documentation][api-effort] treats effort as its own
`output_config.effort` control, not a fixed thinking budget. The
[thinking compatibility matrix][api-thinking-matrix] supplies explicit mode and
combination restrictions. The [legacy manual-thinking guide][api-extended-thinking]
and [thinking steering guide][api-thinking-steering] distinguish manual budgets
from adaptive reasoning. These distinctions remain visible in request data.

## Input grammar

Queuetie's native override is the pair `{"provider":"claude","spec":RAW}`.
`RAW` remains a string: do not parse it into task metadata fields, mutate it or
persist the derived description into the task. An absent native override still
means delegation. A supplied model named `default` is instead an explicit,
symbolic Claude request; it does **not** delete the override or become JSON null.

`RAW` must be nonempty after removing only ASCII space, tab, carriage return and
line feed. It must be at most **16384 UTF-8 bytes**, including whitespace and JSON
escape spellings. Literal NUL and surrogate code points are rejected before
parsing. Queuetie's native structural validation additionally rejects its frozen
set of all-blank strings; the fixture field `native_input_valid` separates that
host boundary from direct interpreter cases. Native structural validity never
implies Claude grammar validity.

Two forms are accepted:

```text
bare   := ws model-token ws
object := ws strict-json-object ws
ws     := any sequence of U+0020, U+0009, U+000D, U+000A
```

A model token is 1–256 ASCII bytes and must full-match:

```regex
[A-Za-z0-9][A-Za-z0-9._-]*(?:[/:@][A-Za-z0-9][A-Za-z0-9._-]*)*(?:\[1m\])?
```

It may contain opaque cloud/deployment-style segments, but this is deliberately
not a grammar for every provider ARN or deployment name. Only the exact terminal
`[1m]` suffix is supported, with no whitespace or second suffix. There is no case
folding, Unicode normalization, prefix stripping, alias expansion, whitespace
inside a token, empty segment, shell interpolation or URL decoding. Unicode
confusables, combining characters, bidi controls, BOM, nonbreaking space and
zero-width characters are not model-token characters. JSON escapes for valid
ASCII characters decode normally; the original escaped `RAW` is still retained.

After removing `ws`, a leading `{`, `[` or `"`, an exact JSON scalar spelling
(`null`, `true`, `false`, `NaN`, `Infinity`, `-Infinity`), or a full JSON-number
lexeme selects JSON parsing. Everything else selects bare-token parsing. JSON
numbers follow `-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?`.
A JSON root that is not an object is rejected. Thus bare `123` is not a model
request, while `{"model":"123"}` is an unknown identifier under the usual policy.
This reservation also makes quoted bare names invalid rather than a third form.

JSON parsing is strict: no comments, trailing comma/data, nonfinite numbers
(including overflowing exponents), or nesting deeper than 16 simultaneous open
objects/arrays, ignoring quoted contents. Duplicate **decoded** keys are rejected
at every depth, even if values agree, escape spellings differ, or the enclosing
option is itself unknown. No first-wins/last-wins repair is allowed. Reject large
integers without relying on an interpreter-specific integer conversion limit;
never round or return a truncated integer.

The object has exactly one required key, `model` (string), and two optional keys,
`effort` and `thinking`. Missing, unknown and duplicate keys are errors; null is
not omission. All option and enum names are case-sensitive.

```json
{"model":"claude-opus-4-6","effort":"high","thinking":{"type":"adaptive"}}
```

`effort` is exactly one string from `low`, `medium`, `high`, `xhigh`, `max`.
These are vocabulary members, **not** a universally supported scale. `auto`,
`default`, `none`, `ultracode`, numbers and booleans are rejected. There are no
synonyms such as `reasoning_effort`, `effortLevel`, or `output_config`.

`thinking` is exactly one of these objects:

```json
{"type":"adaptive"}
{"type":"disabled"}
{"type":"between_tools"}
{"type":"enabled","budget_tokens":4096}
```

`enabled` requires `budget_tokens`. All other modes forbid that key, even if its
value is null or zero. The budget must use an integer JSON lexeme, not a boolean,
quoted number, fraction or exponent (`1024.0` and `1.024e3` are wrong types).
The inclusive local range is **1024–9007199254740991**. The lower boundary follows
[manual-thinking documentation][api-extended-thinking]; the upper is this
contract's JSON interoperability bound, **not a service limit or model maximum**.
Execution-time output limits, interleaving and transport constraints remain
unknown, so every accepted numeric budget is marked unverified. `adaptive`,
`disabled`, `between_tools`, manual `enabled`, omitted thinking and a client toggle
are never substituted for one another. No control is inferred from another.

Full execution configuration is out of scope and rejected: prompts, tools,
permissions, secrets, API endpoints, transport/provider selection, streaming,
`max_tokens`, per-message effort, thinking display/binding controls, context-window
sizes, auto-compaction, system prompts and Claude Code settings/environment keys.
Supporting one of these later requires a deliberate contract change, not passing
through unknown keys.

## Exact, bounded capability knowledge

The machine-readable table is [`capabilities.json`](../tests/fixtures/provider_claude/capabilities.json).
Only its **19 exact rows** count as known. This is a deliberately bounded review,
not a complete list of current models or a retirement/access policy.

Seven rows describe snapshot requests. The following summarizes the reviewed
[effort][api-effort] and [thinking][api-thinking-matrix] constraints; `enabled`
continues to require a locally valid budget and never proves service validity.

| Exact identifier | Effort vocabulary | Thinking types |
| --- | --- | --- |
| `claude-opus-4-6`, `claude-sonnet-4-6` | low, medium, high, max | adaptive, enabled (deprecated), disabled |
| `claude-opus-4-7` | low, medium, high, xhigh, max | adaptive, disabled |
| `claude-opus-5` | low, medium, high, xhigh, max | adaptive, disabled |
| `claude-opus-5-5` | low, medium, high, xhigh, max | adaptive |
| `claude-sonnet-5-5` | low, medium, high, xhigh, max | adaptive, between_tools |
| `claude-haiku-4-5-20251001` | no effort control | enabled, disabled |

For Opus 5, explicit `disabled` with `xhigh` or `max` is rejected. For Sonnet 5.5,
explicit `between_tools` with those efforts is rejected. Omitted controls are not
materialized merely to test a pair: only supplied combinations are checked.
An individually documented option does not assert compatibility with unknown
ambient settings or per-message controls. Haiku's explicit effort exclusion is
also documented on its [model page][api-haiku-4-5].

The twelve symbolic rows are `best`, `fable`, `sonnet`, `opus`, `haiku`,
`sonnet[1m]`, `opus[1m]`, `fable[1m]`, `default`, `opusplan`,
`claude-haiku-4-5` and `claude-sonnet-4-5` ([client aliases][code-model-config],
[API ID conventions][api-model-ids], [Haiku alias][api-haiku-4-5]). `default` has
identity kind `runtime-default`; `opusplan` has kind `client-mode`; the rest have
kind `alias`. All stay symbolic. A known symbolic spelling may be accepted under
strict unknown-model policy while its supplied controls remain unverified.

Table `null` means a capability was **not established**; an empty array means the
review explicitly established that no value of this control is supported. Never
replace null with an empty list or vice versa. Case variants, new dated IDs,
snapshot IDs with suffixes, unreviewed current models and future-looking names do
not inherit facts from a prefix, family or similar-looking name.

The sole provider configuration key is `unknown_model_policy`, with exact string
values `warn` (default if omitted) or `reject`. Configuration must be a mapping;
unknown keys, wrong types and unknown values are **provider-configuration errors**.
Under `warn`, a syntactically valid unreviewed identifier is preserved, identified
as unknown and warned about. Its supplied controls remain unverified. Under
`reject`, it is a model-spec error. Known invalid combinations reject under both
policies. Neither policy queries or admits an account, resolves a target, clamps
an effort, substitutes a model, or falls back to another provider.

## Description schema and presence semantics

[`description-schema.json`](../tests/fixtures/provider_claude/description-schema.json)
is a closed JSON Schema 2020-12 document (`urn:queuetie:claude:model:v1`). The
following is an illustrative *complete* description for the explicit default
API effort on a reviewed snapshot:

```json
{
  "schema":"queuetie.claude.model.v1",
  "provider":"claude",
  "raw_spec":"{\"model\":\"claude-opus-4-6\",\"effort\":\"high\"}",
  "form":"object",
  "requested":{"model":"claude-opus-4-6","effort":"high"},
  "omitted":["thinking"],
  "documented_defaults":{"effort":{"value":"high","scope":"claude-api","source":"api-effort"}},
  "capability_check":{
    "revision":"claude-capabilities-2026-09-29.1",
    "validation_scope":"offline-grammar-and-reviewed-capabilities",
    "model_status":"known",
    "identity_kind":"snapshot",
    "documented_options":["effort"],
    "unverified_options":[],
    "service_verified":false,
    "effective_defaults_resolved":false,
    "alias_resolved":false
  }
}
```

`requested` contains precisely the decoded supplied controls and model; it never
contains effective settings. Bare and object forms may request the same values
but keep different `raw_spec` and `form`. JSON property order is not semantic;
`raw_spec` preserves that original order and every escape/whitespace character.
`omitted` is the exact complement of the top-level optional keys, in order
`effort`, `thinking`. Explicit `high` is not omitted even when a reviewed API
default happens to be `high`. Explicit disabled/manual/adaptive modes remain
present. No null placeholders or fabricated defaults are inserted.

`documented_defaults` is a separate evidence annotation, independent of whether
the option was supplied. Reviewed API effort defaults are high for 4.6, 4.7 and 5
([effort][api-effort]), medium for [Opus 5.5][api-opus-5-5], and high for
[Sonnet 5.5][api-sonnet-5-5]. Symbols, unknowns and Haiku have an empty annotation.
Thinking defaults are intentionally not encoded. These annotations do not decide
what Claude Code, a gateway, an account, a future revision or any execution will
actually use. They are not a precedence engine.

`documented_options` and `unverified_options` partition the supplied leaf paths in
order `effort`, `thinking.type`, `thinking.budget_tokens`. No absent leaf may be
listed; every present leaf appears exactly once. A reviewed mode/effort is
documented only for the exact row; numeric budgets are always unverified.
All three proof flags are literal `false`, not null or numeric zero. The schema
also requires raw-input equality, presence, partition, table revision/default
agreement, model classification and known-combination invariants, enforced by the
reference validator in addition to JSON Schema. Standard JSON Schema alone cannot
establish UTF-8 byte counts, decoded duplicate keys or these cross-field facts.

## Diagnostics and fixture execution

[`contract.json`](../tests/fixtures/provider_claude/contract.json) enumerates stable
codes. Every rejection produces no description. Type/config validation precedes
spec processing. Then check raw limits, JSON parse/duplicates, object root,
required model, unknown keys, top-level types, model token, effort vocabulary,
thinking required/unknown keys and types, mode vocabulary, required/forbidden
budget and range, unknown-model policy, known effort, known mode, then known
explicit combinations. Parser-level malformed-input errors follow deterministic
left-to-right decoding; the depth limit is a preflight check. Duplicate detection
is performed before semantic option checks, including in unrecognized objects.

Warnings are ordered: `claude.symbolic_model` **or** `claude.unknown_model`, then
`claude.unverified_capabilities` if applicable, then `claude.deprecated_thinking`.
Only applicable warnings occur. Human-readable messages are not fixture-stable;
SDK diagnostics must have warning severity, stable code, useful nonempty message
and `start=None, end=None` in the SDK record. The existing host JSON serializer
omits both offsets when absent; it does not emit a `span` member. Future production
code maps model errors to
`InvalidModelSpecError` and configuration errors to `InvalidProviderConfigError`,
without converting either into a generic successful description.

[`cases.json`](../tests/fixtures/provider_claude/cases.json) contains independently
authored raw cases and full positive descriptions or typed negative expectations.
It covers all reviewed rows, all effort and thinking values, both unknown-model
policies, omissions, defaults, unsupported pairs, duplicates (including escapes
and nested objects), excluded settings, wrong types, limits, malformed JSON,
whitespace/Unicode and future-looking identifiers. Invalid raw strings must not be
preparsed, sanitized or reserialized by a consumer of the corpus.

The test-only reference is `tests/claude_grammar_contract.py`; it has no plugin
export or discovery registration. It reads only these captured fixture tables
at import and consumes explicit arguments during interpretation. The focused
suite also tests schema rejection, native structural compatibility and host SDK
result serialization without claiming provider execution:

```sh
python -B scripts/test.py --pattern test_claude_grammar_contract.py
```

Run from the source root using a supported Python. These are offline, standard
library tests. Source-backed tests do not need a browser, credential, service,
Claude installation or user settings. The follow-on implementation must replay
the same expectations through its actual plugin, then separately qualify promised
worker/wrapper/installed behavior. Those are future tasks, not simulated passes
or unverified live-service facts in this task's evidence.

[code-model-config]: https://code.claude.com/docs/en/model-config
[api-model-ids]: https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions
[api-effort]: https://platform.claude.com/docs/en/build-with-claude/effort
[api-thinking-matrix]: https://platform.claude.com/docs/en/build-with-claude/thinking-troubleshooting
[api-extended-thinking]: https://platform.claude.com/docs/en/build-with-claude/extended-thinking
[api-thinking-steering]: https://platform.claude.com/docs/en/build-with-claude/thinking-steering-and-cost
[api-haiku-4-5]: https://platform.claude.com/docs/en/models/haiku-4-5/overview
[api-opus-5-5]: https://platform.claude.com/docs/en/models/opus-5-5/overview
[api-sonnet-5-5]: https://platform.claude.com/docs/en/models/sonnet-5-5/overview
