# Grok grammar and offline capability contract (19.01)

This is the **version 1 specification and executable fixture contract** for the
grammar/fixture member of [the native override design](MODEL-OVERRIDES-PLAN.md).
The [bundled public-API implementation](PROVIDER-GROK.md) in
`src/queuetie/provider_plugins/grok.py` consumes this contract in **19.02**.
Source/wrapper/installed workflow qualification remains with **19.03**. These
offline descriptions do not execute models or verify availability. The managing
daemon alone changes task state.

The host retains `{provider: "grok", spec: <exact string>}`. Native validation
checks only that record's structure. Grok owns interpretation of the string;
it does not change scheduling, native storage, or another provider's grammar.
The reference in [tests/grok_grammar_contract.py](../tests/grok_grammar_contract.py)
reads captured resources at import and otherwise uses only explicit inputs. It
exports no plugin and imports no vendor software. The
[fixture guide](../tests/fixtures/provider_grok/README.md) explains reuse by 19.02.

## 1. Dated review and bounded knowledge

Local capability revision: **`grok-capabilities-2026-10-04.1`**, reviewed **2026-10-04
UTC**. [sources.json](../tests/fixtures/provider_grok/sources.json) records requested
and resolved official URLs, sections, visible page-update dates, observations and
uncertainties. `source_revision: null` means the pages supplied no immutable
revision. This is a versioned local review, **not** a vendor version pin or a
snapshot of every currently deployed model. Tests need no network.

| Primary reference | What was reviewed |
| --- | --- |
| [xAI reasoning](https://docs.x.ai/developers/model-capabilities/text/reasoning) | Model-specific effort, omission default, disallowed controls, transport examples. |
| [Model overview](https://docs.x.ai/developers/models) | Alias conventions and unsupported/ignored log-probability controls. |
| [Grok 4.7 detail](https://docs.x.ai/developers/models/grok-4.7) | Exact identifier and effort choices/default. |
| [Multi-agent](https://docs.x.ai/developers/model-capabilities/text/multi-agent) | Agent-count semantics, Responses usage, unsupported Chat Completions and `max_tokens`. |
| [API comparison](https://docs.x.ai/developers/model-capabilities/text/comparison) | Responses versus legacy Chat request/response and parameter distinctions. |
| [Retirement guide](https://docs.x.ai/developers/migration/may-15-retirement) | Redirected names; inconsistent general versus code-workload target descriptions. |
| [Responses reference](https://docs.x.ai/developers/rest-api-reference/inference/responses) | Request/response distinction and compatibility-only unsupported fields. |
| [Chat Completions reference](https://docs.x.ai/developers/rest-api-reference/inference/chat-completions) | Legacy surface; retrieved optional-field text did not establish model-specific effort support. |

The exact seven rows in
[capabilities.json](../tests/fixtures/provider_grok/capabilities.json) are the
entire known-name set, matched case-sensitively. The reasoning and model detail
sources establish these effort restrictions; the multi-agent source establishes
the different semantics and surface exclusion:

| Exact identifier | Locally allowed explicit effort | Meaning | Documented omission evidence | Responses | Chat Completions |
| --- | --- | --- | --- | --- | --- |
| `grok-4.7` | low, medium, high, xhigh | Reasoning depth | high, reasoning guide only | Documented | Unverified by this review |
| `grok-4.6` | low, medium, high, xhigh | Reasoning depth | high, reasoning guide only | Documented | Unverified by this review |
| `grok-4.5` | low, medium, high | Reasoning depth | high, reasoning guide only | Documented | Unverified by this review |
| `grok-4.20-multi-agent` | low, medium, high, xhigh | Agent count: low/medium 4; high/xhigh 16 | Not pinned | Documented | Explicitly unsupported |
| `grok-3`, `grok-4-0709`, `grok-code-fast-1` | Grammar only; no capability list inherited | Unverified redirect target | Not pinned | Unverified | Unverified |

`none` is rejected for the four reasoning rows; omission is not a request to
turn reasoning off. The reasoning guide describes service coercion of `xhigh`
to `high` on Grok 4.5. **This contract rejects it**: an offline description must
not present a changed request as honored. Multi-agent effort is not reasoning
depth; the reference records `agent-count` rather than assigning another
provider's meaning to the same word. Beta behavior is not a stable service promise.

In the captured table, surface `true` means reviewed documentation, `false`
means documented incompatibility, and `null` means unestablished. Effort `null`
means unknown, not an empty supported set. A non-null list is exhaustive for
local checks even when the requested transport is unverified. All explicit
fields are retained or the whole request is rejected; nothing is clamped,
renamed, discarded or inferred from an environment setting.

Known redirect slugs remain symbolic. The retirement guide's broad target
language and code-workload target differ; no target is chosen or verified here.
`symbolic: false` on a `documented-name` row means only that it is not classified
as a redirect row: **it does not prove an immutable deployment**. No model,
including a dated-looking name, gets `alias_resolved: true`. Case changes,
`-latest`, constructed dates, old names not reviewed here, and future prefixes
never acquire capabilities by string similarity. For example `grok-3-mini`,
`grok-4.7-latest` and `grok-future-2099` are unknown to this captured revision,
not assertions that those identifiers exist or do not exist at the service.

## 2. Plugin-owned grammar

Raw input must be an exact string (not bytes or a coerced number), without actual
NUL or UTF-16 surrogate code points, at most **16,384 UTF-8 bytes including outer
whitespace**. The only ignored outer whitespace is ASCII space, tab, CR and LF.
The original string always survives unchanged as `raw_spec`. No Unicode
normalization, case folding, shell expansion or environment expansion occurs.

A model token is 1–256 ASCII bytes matching the entire expression
`[A-Za-z0-9][A-Za-z0-9._-]*`. Slash, colon, `@`, internal whitespace and Unicode
lookalikes are not accepted. JSON escapes decoding to allowed ASCII characters
are allowed; decoded field values are not trimmed. Combining marks, nonbreaking
space, BOM and zero-width characters never become token characters.

There are exactly two forms:

```text
bare := ASCII-outer-space* model-token ASCII-outer-space*
object := strict JSON object with required "model" and only the keys below
```

Dispatch is explicit: after outer trimming, text starting with `{`, `[` or `"`,
an entire JSON number, or one of `null`, `true`, `false`, `NaN`, `Infinity`,
`-Infinity` takes the JSON path. It must decode to an object. Non-finite numbers
are invalid JSON for this contract. Thus bare `123` is `object_required`, whereas
`{"model":"123"}` is an unknown model request; `01` is a token rather than a
valid JSON number. This reservation removes ambiguity with JSON scalar errors.

JSON is strict: no single quotes, comments, trailing commas or extra values.
Reject duplicate **decoded** keys at every object depth, even identical values
or duplicates inside otherwise unsupported options. `model` and `m\u006fdel`
are duplicates. Reject NaN, infinities and overflow to infinity anywhere.
Maximum JSON container nesting is **16**, including the root; quoted brackets
do not count. Over-depth requests reject before recursive decoding. Integer
parsing must not depend on an ambient Python digit limit: arbitrarily long JSON
integers within the raw-byte bound are rejected as range/type errors, never
converted to an accepted option. In particular 8,000-digit token counts reject.

| Key | Exact type / vocabulary | Local rule |
| --- | --- | --- |
| `model` | String token above; required | Exact lookup, never substituted. |
| `surface` | String `responses` or `chat-completions` | Optional only for model-only requests; never defaulted. |
| `reasoning_effort` | String `none`, `low`, `medium`, `high`, `xhigh` | Requires explicit surface; intersect with exact known-model evidence. This union is grammar, not a universal effort scale. |
| `max_output_tokens` | JSON integer, 1–2,147,483,647 | Requires `responses`; per-model limit/semantics **unverified**. |
| `max_tokens` | JSON integer, 1–2,147,483,647 | Requires `chat-completions`; per-model limit/semantics **unverified**. |

Boolean, null, floating-point/exponent notation and numeric strings are not
integers for this grammar (`1`, not `1.0` or `1e0`). The integer bounds are a
local interchange/safety limit, **not a model token allowance**. Both token
spellings supplied together always reject; a transport mismatch is never
repaired. Missing surface with any control is `surface_required`.

This structured string is **not an xAI HTTP body**. The spelling
`reasoning_effort` is our single plugin key. The reviewed Responses examples
use nested `reasoning.effort`; xAI SDK examples use their own field, and the
multi-agent SDK uses `agent_count`. No equivalence with every OpenAI-compatible
client or SDK is assumed. No wire adapter or SDK dispatch is implemented.
Responses uses `input` and `max_output_tokens`, while legacy Chat uses `messages`
and `max_tokens` (API comparison); conversation state, tools and encrypted
reasoning differ as well. Those execution fields are outside model overrides.

Every unlisted key is `unknown_option`, including `reasoning`, `effort`,
`reasoningEffort`, `agent_count`, `thinking`, `temperature`, `top_p`,
`max_completion_tokens`, `input`, `messages`, `tools`, `api_key` and `base_url`.
`presence_penalty`, `frequency_penalty`, their camelCase variants, `stop`,
`logprobs` and `top_logprobs` also reject, including null/false/zero values.
The reasoning/Responses documentation excludes penalties/stop in relevant
contexts; the model overview describes ignored log-probability controls on
newer models. Uniform exclusion here is a **bounded v1 grammar policy**, not
an invented assertion of universal vendor rejection on all models/surfaces.

Examples (strings to be interpreted offline, not commands that run models):

```json
{"model":"grok-4.7","surface":"responses","reasoning_effort":"high"}
```

```json
{"model":"grok-4.20-multi-agent","surface":"responses","reasoning_effort":"low"}
```

```json
{"model":"grok-future-2099","surface":"responses","max_output_tokens":512}
```

The last example succeeds under the warning policy with unknown-model and
unverified-capability diagnostics. It does not promise a valid service request.

## 3. Explicit configuration, errors and unknown policy

Configuration must be a mapping. Its only permitted key is
`unknown_model_policy`, an exact string `warn` (omitted-config-key default) or
`reject`. No model, effort or surface can be defaulted through this config.
Unknown/non-string keys or wrong values are configuration errors. Configuration
validation precedes raw interpretation and uses `provider_config` error kind;
model grammar/capability failures use `model_spec`. Provider API version is 1.
For a runtime implementation these correspond to the existing public
`InvalidProviderConfigError` and `InvalidModelSpecError`, respectively; 19.01
checks this boundary without registering a provider.

`warn` accepts well-formed unknown models, retaining all supported grammar
fields and reporting their capabilities as unverified. `reject` rejects unknown
exact identifiers only after grammar checks. Neither policy relaxes a known
incompatibility. Known redirects are not "unknown" under `reject`; they remain
unresolved with warnings and no inherited capability/default claims. An
unverified surface on a known name also remains explicitly unverified under
either policy; `reject` is a **name policy**, not a fully-verified-execution mode.

Diagnostics are namespaced, ordered codes. Warnings are `grok.unknown_model`
for unknowns or `grok.symbolic_model` for known redirect rows, followed by
`grok.unverified_capabilities` when any supplied optional field lacks positive
evidence. Omitted controls are not listed as supplied unverified controls.
Future runtime diagnostics must have nonempty messages and warning severity;
byte spans are optional and not invented by these fixtures.

Stable error precedence (within each step use `model`, then optional-key order
below; token ranges use `max_output_tokens`, then `max_tokens`):

1. Config mapping/key/value: `grok.config_type`, `grok.unknown_config`,
   `grok.config_value`.
2. Raw type/code points/byte limit/blankness: `grok.spec_type`,
   `grok.spec_unicode`, `grok.spec_too_large`, `grok.spec_blank`.
3. Depth or JSON decode: `grok.invalid_json`, `grok.duplicate_option`,
   `grok.object_required`. Depth preflight precedes JSON decode; during decode
   duplicates and non-finite values fail as encountered, before field checks.
4. Required model, unknown keys, exact field types: `grok.missing_model`,
   `grok.unknown_option`, `grok.option_type`.
5. Token, surface, effort, integer ranges: `grok.model_identifier`,
   `grok.surface_value`, `grok.effort_value`, `grok.token_range`.
6. Surface requirement / incompatible token spelling: `grok.surface_required`,
   `grok.wrong_surface_option`.
7. Strict unknown-name policy: `grok.unknown_model`.
8. Known capability rejection: `grok.unsupported_surface`, then
   `grok.unsupported_effort`.

Any failure yields an error, never a partially successful description.

## 4. Versioned description and presence semantics

[description-schema.json](../tests/fixtures/provider_grok/description-schema.json)
is a closed Draft 2020-12 JSON Schema with identifier
`urn:queuetie:grok:model:v1`. The description discriminator is
**`queuetie.grok.model.v1`**, independent of provider API version, grammar version
and capability revision. Incompatible syntax/shape changes require new grammar
and/or description versions. A capability review change requires a new captured
revision and explicit fixture review, never a live table mutation at test time.

All envelope fields shown below are required. Object key order is not semantic;
requested optional fields and all presence/evidence arrays use this stable
order: `surface`, `reasoning_effort`, `max_output_tokens`, `max_tokens`.
`requested` contains exactly decoded supplied fields. `omitted` is precisely
the ordered complement. `documented_defaults` contains separately scoped,
sourced observations, never effective values or injected request keys. It can
appear even with explicit effort and does not promise defaults for a particular
unverified transport. `capability_check` records exact knowledge revision,
name/surface classifications and effort meaning. `documented_options` and
`unverified_options` partition only supplied optional fields, without overlaps.
A documented Responses surface and reviewed effort are documented; token
controls are always unverified in this revision. For an unverified surface,
effort remains unverified even if its model-level restriction was checked.

`service_verified`, `effective_defaults_resolved` and `alias_resolved` are
always **literal false**, not `0`, strings or null. There is no account, endpoint,
credential, SDK, default resolution or live alias lookup behind the result.

A complete bare-name example:

```json
{
  "schema": "queuetie.grok.model.v1",
  "provider": "grok",
  "raw_spec": "grok-4.7",
  "form": "bare",
  "requested": {
    "model": "grok-4.7"
  },
  "omitted": [
    "surface",
    "reasoning_effort",
    "max_output_tokens",
    "max_tokens"
  ],
  "documented_defaults": {
    "reasoning_effort": {
      "value": "high",
      "scope": "xai-reasoning-guide",
      "source": "xai-reasoning"
    }
  },
  "capability_check": {
    "revision": "grok-capabilities-2026-10-04.1",
    "validation_scope": "offline-grammar-and-reviewed-capabilities",
    "model_status": "known",
    "identity_kind": "documented-name",
    "surface_status": "unspecified",
    "effort_semantics": "reasoning-depth",
    "documented_options": [],
    "unverified_options": [],
    "service_verified": false,
    "effective_defaults_resolved": false,
    "alias_resolved": false
  }
}
```

For an explicit `reasoning_effort: "high"` with `surface: "responses"`, those two
keys must appear in `requested` and `documented_options`, not in `omitted`.
The same documented default remains separate. An omitted surface and an
explicit Responses surface are likewise different requests; neither implies
execution. Errors or omitted controls never become a fabricated description.

Schema validation alone does not establish UTF-8 byte bounds, lexical integer
types, exact raw decoding, complement/partition relationships or capability
checks. The test-only validator also reinterprets raw input and compares the
whole description. It supports only the committed schema's keyword subset and
fails closed on unknown keywords; it is not a general-purpose JSON Schema
library. Literal corpus expectations are authored separately, not produced by
calling the reference interpreter. Testing both shape and exact expectations
prevents schema acceptance from substituting for semantic review.

## 5. Verification and reuse

From the source root, using Python 3.11 or newer:

```sh
python3 -B -S scripts/test.py --pattern test_grok_grammar_contract.py
```

The 276 frozen cases (70 positive, 206 negative) include exact full descriptions
or typed error codes, source references/rationale, and separate native-input
validity expectations. They cover the matrix above, omission/explicit defaults,
unknown and redirect names under both policies, malformed JSON, duplicate
escaped/nested keys, exact types, Unicode/whitespace, 16-KiB and depth boundaries,
8,000-digit integers, excluded fields, unsupported combinations and precedence.
Additional tests cover schema tampering, documented/unverified partitions,
no request/default rewriting, no environment/file/process/network I/O during
interpretation, detached results and the real public SDK result boundary.

The 19.02 [public provider](PROVIDER-GROK.md) has its own implementation and
replays these raw fixtures against it; the test oracle is not a runtime dependency.
19.03 and G19.1 retain their source/wrapper/installed and integrated gate scope.
No live xAI check, current model listing, macOS qualification, future group gate
or entire-project completion is asserted by this task. These exclusions are
scope boundaries, not skipped verification of 19.01.
