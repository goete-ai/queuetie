# Kimi model specification, capability review and fixtures

## Status and ownership

Task **20.01** supplies this plugin-owned grammar, a versioned JSON description
schema, a dated capability review, literal positive/negative fixtures and a
**test-only executable specification**. It does not install a provider or claim
that a Kimi request has executed. The public provider implementation and worker
qualification belong to **20.02**; source/wrapper/installed workflows belong to
**20.03**; see the [bundled runtime](PROVIDER-KIMI.md) and
[installation workflow guide](PROVIDER-KIMI-WORKFLOWS.md) for those layers.
G20.1 and unrelated provider/platform/release gates remain separate.

The design follows [native model overrides and provider plugins](MODEL-OVERRIDES-PLAN.md).
Core storage still treats `{provider, spec}` as opaque native input. The exact
`spec` string remains authoritative. Descriptions are derived, offline evidence,
not persisted effective settings or permission to execute a request.

Contract resources live in [`tests/fixtures/provider_kimi`](../tests/fixtures/provider_kimi/README.md):
`contract.json`, `sources.json`, `capabilities.json`, `description-schema.json`
and `cases.json`. The interpreter is
[`tests/kimi_grammar_contract.py`](../tests/kimi_grammar_contract.py), not
`src/queuetie/provider_plugins/kimi.py`. It has no plugin export. The literal
corpus is independently replayed against the actual public plugin by the runtime
and workflow suites; the reference is not a substitute for that implementation.

## Versions and evidence boundaries

| Layer | Pinned value |
| --- | --- |
| Public provider API | `1` |
| Local grammar | `1` |
| Fixture schema | `queuetie.kimi.fixtures.v1` |
| Description discriminator | `queuetie.kimi.model.v1` |
| JSON Schema identifier | `urn:queuetie:kimi:model:v1` |
| Capability knowledge | `kimi-capabilities-2026-10-05.1` |
| Public-documentation review | October 5, 2026, UTC |

The knowledge revision pins **captured observations and uncertainties** in this
source tree. The reviewed pages did not supply immutable source revisions or
reliable page-update dates; `sources.json` records those fields as null. It would
be misleading to call the local revision an upstream release or immutable model
pin. No live model catalogue, API key, account configuration, inference request
or vendor CLI was used to decide fixture outcomes. A documentation model list is
not a runtime catalogue dependency.

Syntax restrictions below are Queuetie policy. Documented capability checks use
exact reviewed identifiers and the explicitly selected surface. Unknown does not
mean nonexistent, discontinued does not mean the offline parser knows today's
routing, and documented does not mean service-tested.

## Grammar v1

A specification is either a bare model identifier or one strict JSON object:

```text
bare:   MODEL
object: { "model": MODEL,
          "surface"?: SURFACE,
          "reasoning_effort"?: EFFORT,
          "thinking"?: { "type"?: THINKING_TYPE, "keep"?: KEEP } }

MODEL         = ASCII [A-Za-z0-9][A-Za-z0-9._-]*, 1–256 bytes
SURFACE       = "chat-completions" | "responses" | "messages"
              | "code-chat-completions" | "code-messages"
EFFORT        = "low" | "high" | "max"
THINKING_TYPE = "enabled" | "disabled"
KEEP          = null | "all"
```

The notation above describes optional members; it is not literal JSON with `?`
keys. The outer object requires `model`. A supplied `thinking` object must have
at least one of its two fields. All objects are closed. Model, surface, effort
and thinking type require exact strings, without coercion. Keep accepts exactly
JSON null or the string `all`: neither a boolean nor the string `null` is null.
`thinking: null`, an empty thinking object, arrays and scalar roots are invalid.

**A surface is required whenever either control is supplied.** Bare models and
model-only objects deliberately leave it unspecified. No endpoint is selected
by parsing a model prefix. These surface labels distinguish products as well as
protocols:

| Local surface | Reviewed product/protocol | Control evidence in this revision |
| --- | --- | --- |
| `chat-completions` | Moonshot platform Chat Completions | Exact reviewed K3/K2.x profiles below |
| `responses` | Moonshot platform Responses | K3 model/surface documented; nested reasoning mapping and levels not fully established here |
| `messages` | Moonshot platform Anthropic-compatible Messages | K3 model/surface documented; output-config mapping and K2.x listings remain qualified |
| `code-chat-completions` | Kimi Code subscription Chat Completions | Code selectors documented; symbolic target/control capabilities unresolved |
| `code-messages` | Kimi Code subscription Messages | Code selectors documented; symbolic target/control capabilities unresolved |

The first three are not the subscription Code product. `kimi-k3` is not silently
changed to `k3` or `kimi-for-coding` when a Code surface is selected.

This is **model-selector intent, not an API request body**. The local field
`reasoning_effort` is not a promise that every API has that top-level spelling.
The platform Responses reference describes a nested `reasoning` object; Messages
describes `output_config`. Their retrieved child attributes did not establish
complete mappings and enums. Explicit intent on those surfaces therefore carries
`kimi.unverified_capabilities`; this contract does not manufacture an adapter.
Similarly, a local thinking intent on a non-Chat surface can be syntactically
accepted without asserting that the surface accepts a Chat-shaped thinking body.

The three effort tokens are the finite **v1 lexical vocabulary**, not a universal
capability enum. Acceptance still depends on model and surface. Client spellings
such as `medium`, `xhigh`, `ultra`, `none`, `auto` or `minimum` are rejected rather
than coerced, including for Code selectors whose clients may perform mappings.
No general relationship such as “effort requires thinking enabled” is invented
for unknown models.

### Lexical selection, duplicates, Unicode and bounds

Raw input must be an exact Unicode string, with no actual NUL or surrogate code
points, at most **16,384 UTF-8 bytes**, including padding. Only outer ASCII space,
tab, CR and LF are ignored for interpretation. They remain in `raw_spec`. Other
Unicode whitespace, a BOM, zero-width characters, case changes and confusable
letters are not normalized. Inside JSON, decoded model/control values are exact;
leading/trailing whitespace inside them is not stripped.

After the permitted outer trim, input starting with `{`, `[` or `"`, an exact
JSON scalar token (`null`, `true`, `false`, `NaN`, `Infinity`, `-Infinity`) or a
complete JSON number lexeme takes the JSON path. Everything else takes the bare
identifier path. JSON must contain exactly one object. Thus bare `123` or `true`
is rejected as a scalar, while `{"model":"123"}` or `{"model":"true"}` is an
unreviewed model name. `01` is not a JSON number lexeme and is a syntactically
valid, unreviewed bare identifier. Malformed object input is never retried as a
bare model.

JSON disallows comments, trailing commas, trailing material, non-finite numbers
and exponents overflowing finite floats. Integers are never valid option values;
a rejection-only integer sentinel for oversized lexemes avoids dependence on
Python's ambient integer digit limit. No such value is returned in a description.
Nesting is limited to 16 object/array levels, counting the root; quoted brackets
do not count. This preflight applies even to subsequently rejected unknown keys.

**Duplicate decoded keys are always errors at every nesting depth**, including
repeated equal values, escaped-key aliases (`model`/`mo\u0064el`), thinking
subfields and objects under unknown keys. No first-wins/last-wins merge occurs.
Escaped ASCII characters can legitimately form a key or model once; decoded
non-ASCII model characters, escaped NUL or escaped surrogates still fail the
identifier/value rules. The raw string is preserved unchanged.

There is no suffix, colon, slash, URL, shell, environment expansion or
comma-separated option language. In particular, `moonshot:kimi-k3`,
`kimi-k3/high`, `kimi-k3@latest` and shell fragments are not model identifiers.

### Excluded fields and configuration

Unknown top-level or thinking-subobject options are rejected, not forwarded.
This v1 deliberately excludes sampling and token-budget fields, request
messages/input/tools, response `reasoning_content`, SDK `extra_body`, nested API
`reasoning`/`output_config`, endpoint URLs and credentials. The exclusion is a
local scope decision, **not** a claim that these fields are universally invalid
in vendor APIs. Required execution-body fields and model context/output limits
are not invented as model-selector prerequisites.

The only provider configuration key is `unknown_model_policy`, with exact string
values `warn` (also the omitted default) or `reject`. The configuration must be a
mapping; unknown keys and wrong types/values are configuration errors. The mapping
is not mutated and no environment, credential file, user config or live service
fills missing fields. This is separate from an omitted model request, which core
storage handles outside this grammar.

## Reviewed capability matrix

The current exact platform names in the bounded table are `kimi-k3`,
`kimi-k2.6`, `kimi-k2.7-code` and `kimi-k2.7-code-highspeed`. The thinking guide
explicitly extends the K2.7 behavior to that highspeed spelling; no other suffix
or family-pattern inference is performed. Evidence comes from the
[thinking guide](https://platform.kimi.ai/docs/guide/use-thinking-models),
[effort guide](https://platform.kimi.ai/docs/guide/use-reasoning-effort),
[parameter reference](https://platform.kimi.ai/docs/api/models-overview) and
[Chat reference](https://platform.kimi.ai/docs/api/chat), with source IDs and
review qualifications recorded in `sources.json`.

For **platform Chat Completions only**:

| Exact profile | Effort | Generation control | History-retention control |
| --- | --- | --- | --- |
| `kimi-k3` | `low`, `high`, `max`; documented default `max` | Any explicit `thinking` object rejected | No K2.x keep parameter |
| `kimi-k2.6` | Explicit effort rejected | `enabled` or `disabled`; documented default `enabled` | null or `all`; documented default null |
| `kimi-k2.7-code`, `kimi-k2.7-code-highspeed` | Explicit effort rejected | Only `enabled`; `disabled` rejected | Only `all`; explicit null rejected |

The K2.6 switch governs generation; keep governs prior-turn reasoning retention.
They are not synonyms or an effort scale. Combining an otherwise valid effort
with an incompatible thinking control does not make the latter valid. Explicit
known incompatibilities are refused under both unknown-model policies, without
silently dropping or replacing a field.

### Deliberate uncertainty, not fabricated service facts

**K2.7 partial objects.** The thinking guide allows omission of `thinking.keep`;
the parameter reference says an explicit thinking object must be the complete
`{"type":"enabled","keep":"all"}`. Omitting thinking entirely is distinct
from supplying only one subfield. The full enabled/all object is documented by
both. A partial explicit object with otherwise allowed values is retained, not
filled in, and receives `kimi.conflicting_documentation` plus
`kimi.unverified_capabilities`. Its supplied thinking paths stay unverified in
the description. Explicit disabled or null is still rejected: these are clear
negatives shared by the reviewed sources.

**K2.6 disabled plus retained history.** The guide recommends using keep-all with
enabled generation but does not establish that disabled plus all is a service
error. The fixture preserves that combination and emits
`kimi.unverified_combination` plus `kimi.unverified_capabilities`; both thinking
paths are classified unverified as a combination. This is not automatic
compatibility, nor is the recommendation promoted into a fabricated prohibition.

**Other platform protocols.** The
[Responses reference](https://platform.kimi.ai/docs/api/responses) currently lists
only `kimi-k3`; its explicit exclusion of the reviewed K2.x names is a dated
negative for that surface. The
[Messages reference](https://platform.kimi.ai/docs/api/messages) lists K3, while
the [Claude Code integration guide](https://platform.kimi.ai/docs/guide/claude-code-kimi)
also lists K2.x. The latter mismatch stays visible as
`messages-model-list-and-integration-differ`, a conflicting-documentation warning
and an unverified surface/option partition. K3's client-facing thinking behavior
is also not evidence that its platform Chat thinking parameter exists. Chat
restrictions and defaults are never copied into Messages, Responses or Code.

The description's `uncertainties` array records the three stable, review-specific
IDs in `contract.json`. A warning-bearing grammar success remains explicitly
unverified as to the indicated capabilities; no uncertainty is silently repaired.

## Symbolic names and unknown-model policy

The [Code API documentation](https://www.kimi.com/code/docs/en/) names `k3`,
`k3-256k`, `kimi-for-coding` and `kimi-for-coding-highspeed`. The
[Code model-configuration guide](https://www.kimi.com/code/docs/en/kimi-code/models.html)
describes mutable target selection, product-specific effort defaults, client
effort mappings and thinking-off routing. This contract conservatively marks all
four **`symbolic-code`**, preserving the configured selector, not resolving its
current target. It does not emulate fallback routing for an invalid name or
switch the target when thinking is disabled. The Code product's documented K3
default of high is not copied from, or into, the platform Chat default of max.

A reviewed symbolic name is known for the purpose of strict unknown-name policy,
so `reject` does not reject it merely for being symbolic. Every such description
still emits `kimi.symbolic_model`; explicit control capabilities remain
unverified. Only its documented Code model/surface pair is classified documented.
No symbolic defaults or target-derived restrictions are injected into the
result. There is no `resolved_model`, and `alias_resolved` remains false.

The table is not a complete historical registry. Plausible names such as
`kimi-future-2099`, `kimi-k3-20990101`, `kimi-k2-thinking`, `moonshot-v1-8k` and
unreviewed spellings of `latest`/`default` are **unknown**, not automatically
invalid or delegated. The reviewed
[documentation model list](https://platform.kimi.ai/docs/models) also discusses
retired models; this contract does not turn historical knowledge into a complete
live allow-list. Case changes and future suffixes never inherit a known profile.

Under `warn`, valid unknown identifiers retain supplied values and emit
`kimi.unknown_model`, plus `kimi.unverified_capabilities` for any supplied
surface/control paths. Under `reject`, they produce `kimi.unknown_model` as a
model-specification error. Both policies are offline and deterministic. Strict
mode is a local review requirement, not evidence of current service availability.

## Description schema and omission semantics

[`description-schema.json`](../tests/fixtures/provider_kimi/description-schema.json)
is a closed Draft 2020-12 JSON Schema. All envelope/evidence fields are required.
`requested` requires only `model`; supplied options and subfields remain supplied,
while omitted fields remain absent. A description contains:

| Field | Meaning |
| --- | --- |
| `schema`, `provider` | Fixed `queuetie.kimi.model.v1` and `kimi` |
| `raw_spec`, `form` | Exact input and the chosen bare/object parse branch |
| `requested` | Exact decoded model and supplied options; no defaults, alias expansion or API adaptation |
| `omitted` | Missing top-level optional keys, in `surface`, `reasoning_effort`, `thinking` order |
| `omitted_paths` | Missing paths in `surface`, `reasoning_effort`, `thinking.type`, `thinking.keep` order |
| `documented_defaults` | Separate sourced observations, only for an explicitly selected reviewed platform Chat profile |
| `capability_check` | Pinned review, identity/surface classification, supplied-path partition, uncertainties and false proof flags |

`documented_options` and `unverified_options` partition **only supplied control
paths**, in the fixed path order, including `surface`. They are disjoint and
neither includes an omitted path. A known model alone is not a capability proof.
For bare/model-only input or any non-Chat/unknown/symbolic profile, documented
defaults are empty in this revision.

For example, the local request

```json
{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":null}}
```

supplies keep-null but omits thinking-type. `requested.thinking` remains exactly
`{"keep":null}`; `omitted` is `["reasoning_effort"]`, and `omitted_paths` is
`["reasoning_effort","thinking.type"]`. The documented enabled/null defaults
appear only as separate observations with source `kimi-thinking` and scope
`chat-completions`. No enabled field is inserted. Conversely, a K3 request with
explicit max differs from one omitting effort, even though max is the documented
Chat default. Omitted thinking, partial thinking and an explicit default are
never collapsed into one state.

`service_verified`, `effective_defaults_resolved` and `alias_resolved` are
**literal false**, never true, null, zero or other falsy substitutes. The
`validate_description` reference checks JSON shape and reinterprets exact raw
input to verify presence, partition, revision, default and capability
relationships that JSON Schema alone cannot express. The test-only validator
fails closed on unimplemented schema keywords. It does not contact a JSON Schema
URL or any other endpoint.

## Error and diagnostic contract

The reference raises `ContractViolation` with `kind` `model_spec` or
`provider_config` and a stable `kimi.*` code. It does not return a partial success
description on rejection. These kinds map to the public SDK's
`InvalidModelSpecError` and `InvalidProviderConfigError` in the
[runtime implementation](PROVIDER-KIMI.md); malformed configuration must not be
reported as an invalid model.

Error precedence is deterministic: configuration; raw type/Unicode/size/blank;
JSON selection/depth/parsing (including duplicates); required model then unknown
top-level keys; top-level types; thinking keys/nonempty/types/values; model
identifier; surface and effort enum values; required surface; strict unknown-name
policy; known surface exclusion; known effort, thinking and keep incompatibility.
No rejected parse is retried with a different grammar. Oversized integer lexemes
remain type errors, not ambient Python conversion-limit errors.

| Codes | Meaning |
| --- | --- |
| `config_type`, `unknown_config`, `config_value` | Invalid explicit provider configuration |
| `spec_type`, `spec_unicode`, `spec_too_large`, `spec_blank` | Raw input violates local structural/lexical bounds |
| `invalid_json`, `object_required`, `duplicate_option` | Strict JSON or decoded-key failure |
| `missing_model`, `unknown_option`, `option_type`, `empty_thinking` | Closed request shape/type failure |
| `model_identifier`, `surface_value`, `effort_value`, `thinking_value`, `keep_value` | Local lexical/value failure |
| `surface_required` | A control has no explicit product/protocol context |
| `unknown_model` | Strict policy rejects a name outside the bounded review |
| `unsupported_surface`, `unsupported_effort`, `unsupported_thinking`, `unsupported_keep` | Specific negative backed by the dated, surface-scoped review |

The table abbreviates the common `kimi.` prefix. Successful warning codes are
`kimi.symbolic_model`, `kimi.unknown_model`, `kimi.conflicting_documentation`,
`kimi.unverified_combination`, then `kimi.unverified_capabilities`, in that order
when applicable. Unknown-name appears as either a warning or an error according
to explicit policy. Warnings are not passed/met service facts. Runtime messages
must describe uncertainty without echoing credentials or executing raw text.

## Fixture review and verification

The corpus contains **378 independently specified literal cases: 115 accepted,
263 rejected**. Expectations were authored from the explicit grammar/review
choices, not captured from reference-interpreter output. Every positive contains
the complete description and ordered diagnostic codes; every negative pins the
error kind and code. Each case records a category, rationale, source IDs for
vendor claims and whether core native override validation alone accepts the raw
pair. Local syntax/configuration cases need no fabricated vendor attribution.

Review crosswalk:

| Area | Representative literal case IDs / evidence |
| --- | --- |
| Model-dependent controls | `k3-chat-effort-max`, `k3-thinking-0`, `kimi-k2.6-effort-max` |
| Omission versus defaults | `kimi-k3-omitted-controls`, `k26-keep-none`, `k26-type-enabled-keep-none` |
| K2.7 conflicting partial objects | `kimi-k2.7-code-type-only`, `kimi-k2.7-code-keep-only`, `kimi-k2.7-code-full` |
| Unproven combinations | `k26-type-disabled-keep-all` |
| Different API surfaces | `kimi-k2.6-responses`, `kimi-k2.6-messages`, `k3-messages-disabled` |
| Symbolic selectors and no coercion | `kimi-for-coding-alias-strict`, `k3-code-messages-controls`, `code-effort-not-normalized` |
| Unknown and future names | `kimi-future-2099-future`, `kimi-future-2099-strict`, `future-all-controls` |
| Malformed/type/duplicate inputs | `json-malformed-*`, `wrong-*`, `duplicate-*`, `thinking-excluded-*` |
| Unicode and resource limits | `decoded-options-and-order`, `raw-forbidden-*`, `raw-length-16384`, `raw-utf8-limit`, `depth-17` |

Run the applicable executable specification with no optional dependencies:

```sh
python3 -B -S scripts/test.py --pattern test_kimi_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_*grammar_contract.py'
python3 -B -S scripts/test.py --pattern test_provider_sdk.py
python3 -B -S scripts/test.py --pattern test_provider_results.py
python3 -B -S scripts/test.py --pattern test_model_override_contract.py
```

Tests replay full literals, check closed schema and forged evidence, exact native
storage, SDK success/error envelopes, table provenance, parser limits and
no-ambient-I/O behavior. File/environment/credential/network/subprocess access is
denied during full corpus interpretation after fixture loading. These checks
are runnable offline. SDK boundary exercise is not a discovery or worker test.
This section records the **20.01 grammar verification scope**. Those checks do
not supply service inference, account authorization, installed Kimi runtime
qualification or the later sequence gate's integrated evidence. The
[20.02 runtime guide](PROVIDER-KIMI.md) and
[20.03 workflow guide](PROVIDER-KIMI-WORKFLOWS.md) document the separate public
plugin and source/wrapper/installed checks. All three layers retain the offline
boundary; G20.1 has its own acceptance scope.

A future knowledge update must re-review primary sources, preserve unresolved
conflicts honestly, bump the capability revision and deliberately review changed
literal expectations. An incompatible grammar/description shape change needs
its own version change; an updated capability table is not permission to silently
reinterpret stored raw data or fabricate effective settings. The tracker and
completion ledger are managed separately from these source artifacts.
