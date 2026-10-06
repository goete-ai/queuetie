# DeepSeek model grammar, capability review and fixtures

## Status and ownership

Task **21.01** owns this specification, a closed JSON description schema, dated
primary-source observations, literal fixtures and a **test-only executable
specification**. It does not supply a discoverable provider, execute models, or
qualify installed runtime behavior. Task **21.02** owns the public implementation
at `src/queuetie/provider_plugins/deepseek.py`; **21.03** supplies
[documented examples and source/wrapper/installed workflows](PROVIDER-DEEPSEEK.md#documented-examples).
G21.1 and other provider, platform and release gates remain
separate. Live task state belongs to the tracker, not this document.

The contract follows [the design plan](MODEL-OVERRIDES-PLAN.md),
[native request preservation](MODEL-OVERRIDES.md) and the
[public API](PROVIDER-API.md). Native `{provider, spec}` remains authoritative,
opaque data. A description is a derived offline interpretation, not an executable
command, complete API body, saved effective setting or authorization to run.

The resources are in
[`tests/fixtures/provider_deepseek`](../tests/fixtures/provider_deepseek/README.md).
[`tests/deepseek_grammar_contract.py`](../tests/deepseek_grammar_contract.py) is a
reference interpreter with no plugin export. Its recovered literal corpus is
retained without regeneration. Runtime and installation checks replay the same
independent expectations against the public plugin; the reference interpreter
does not replace that implementation under test.

## Versions and evidence

| Layer | Version |
| --- | --- |
| Public provider API | `1` |
| Local grammar | `1` |
| Fixture schema | `queuetie.deepseek.fixtures.v1` |
| Description discriminator | `queuetie.deepseek.model.v1` |
| JSON Schema ID | `urn:queuetie:deepseek:model:v1` |
| Capability review | `deepseek-capabilities-2026-10-06.3` |
| Actual documentation observation | October 6, 2026, UTC |

These independent versions do not identify an immutable upstream model release.
`sources.json` records five freshly retrieved primary pages separately from
unverified guide claims recovered from the rejected result, with observation
receipts, sections and limitations. The pages did not supply immutable revisions
or reliable last-modified dates; those fields are null. Revision `.3` corrects
provenance without changing the grammar or corpus outcomes. There is no automatic
refresh, and a future change to description shape needs its own schema revision.

### Primary-source review

| Source ID | Official page and observations used |
| --- | --- |
| `deepseek-first-call` | [First API call content via the legacy guide URL](https://api-docs.deepseek.com/guides/reasoning_model): the retrieved title/content is the English landing page, not a reasoning guide; model names, compatibility footnote and enabled/high example. |
| `deepseek-chat` | [Chat Completions, Chinese edition](https://api-docs.deepseek.com/zh-cn/api/create-chat-completion/): controls, enums, defaults, compatibility effort mappings and assistant-message/response data. |
| `deepseek-models-zh` | [Models, Chinese edition](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/): current names, display versions, both thinking modes and legacy Flash routing. |
| `deepseek-models-en` | [Models, English edition](https://api-docs.deepseek.com/quick_start/pricing/): independently reviewed model table and compatibility footnote. |
| `deepseek-changelog` | [Change log, Chinese edition](https://api-docs.deepseek.com/zh-cn/updates/): September/April announcement context; an announced retirement is not evidence of actual current routing. |
| `deepseek-thinking-zh` | [Thinking mode, Chinese edition](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode/): **not reverified**; rejected guide claims are retained as context only. |
| `deepseek-thinking-en` | [Thinking mode, English edition](https://api-docs.deepseek.com/guides/thinking_mode/): **not reverified**, including the alleged `ultra` mapping. |

These five rendered pages were read on October 6, 2026 UTC. The canonical landing
URL, English endpoint, both thinking guides and English changelog timed out.
A direct credential-free public-document request failed with a DNS-resolution
error. A separately offered interactive-browser capability was not connected;
it was not used or claimed as successful. Search snippets were navigation leads,
not the evidence for capability assertions. No API key, account settings, SDK,
model-list endpoint or inference call was consulted.

The retrieved endpoint omits `ultra`. The old draft attributed `ultra -> max` to
the guides, but those pages were not freshly accessible. V1 retains this spelling
only with explicit uncertainty: its mapping and endpoint support are unverified.
Neither a server rejection nor a confirmed discrepancy between live services is
asserted. Contradictory explicit mode-control precedence is also unspecified in
the retrieved endpoint; the plugin-owned rule below avoids guessing it.

## Deliberately narrow surface

V1 describes **model selection and thinking controls for DeepSeek-hosted Chat
Completions only**. This is a fixed grammar scope, not an inferred executor
protocol or an endpoint selected from local settings. Bare and object forms have
the same scope. Responses, Anthropic Messages, FIM, third-party hosting and SDK
wrappers are not alternative spellings of this grammar. In particular,
`reasoning.effort`, `output_config`, `surface` and `extra_body` are not accepted
selector options. This does not claim those protocols or fields are unsupported
by the provider; they are outside this selector's contract.

No generation budget, sampling option, message history, tools, credential,
endpoint or output-format setting is accepted. `contract.json.excluded_options`
lists recognized out-of-scope fields; they produce `deepseek.unsupported_option`.
Any other extra key, including a typo, produces `deepseek.unknown_option`. Neither
is silently forwarded. A nested unknown key is always an unknown-option error.

`reasoning_content` is **not a thinking switch or an effort setting**. The
reference describes it as assistant response/message data, including beta prefix
input; the rejected guide described replay with tools, which remains unverified here. Calling it universally
"output-only" would also be wrong. This grammar neither accepts, stores in a
description, nor generates reasoning-message content. `content`, `messages` and
`reasoning_tokens` likewise cannot configure a model selector. The executor owns
any actual conversation construction and protocol-specific validation.

## Syntax

The provider ID is the exact lowercase identifier `deepseek`. The specification
is either a bare model token or a strict JSON object:

```text
spec := ASCII-WS ( bare-model | selector-object ) ASCII-WS
selector-object := { "model": model-string,
                     optional "thinking": { "type": mode-string },
                     optional "reasoning_effort": effort-string }
ASCII-WS := zero or more of U+0020, U+0009, U+000D, U+000A
model-string := 1..256 ASCII characters matching [A-Za-z0-9][A-Za-z0-9._-]*
mode-string := "enabled" | "disabled"
effort-string := "none" | "low" | "high" | "max" |
                 "minimal" | "medium" | "xhigh" | "ultra"
```

The displayed optional-object notation is explanatory; input must be actual
JSON. Member order is free, but keys and enum values are case-sensitive. No YAML,
TOML, shell syntax, URL, key/value tail, `model:effort`, `model@effort`, comment,
trailing comma, coercion, interpolation or environment expansion is performed.

After removing ASCII outer whitespace **for parsing only**, input beginning with
`{`, `[` or `"`, or matching a complete JSON number or the literal tokens `null`,
`true`, `false`, `NaN`, `Infinity`, `-Infinity`, takes the JSON path. JSON must
produce one object; scalar/array roots are rejected. Nonfinite numbers are
rejected. Other text takes the bare-token path. Consequently bare `0` and `null`
are reserved JSON roots, while `{"model":"0"}` and `{"model":"null"}` are
syntactically valid unknown names. `01` does not match a JSON number and is a bare
unknown name. There is no heuristic fallback after a JSON failure.

Only `model`, `thinking` and `reasoning_effort` are accepted at the top level.
`model` and `reasoning_effort` must be strings. Explicit `thinking` must be an
object with exactly one string member, `type`. Null, `{}`, booleans, numbers,
arrays and an unwrapped string such as `"enabled"` are not substitutes for
omission. This is intentionally narrower than the API's nullable-object shape.
Duplicate keys fail at **every object depth**, including equal values, unknown
objects and equivalent JSON-escaped keys. The last occurrence never wins.

The raw decoded specification is at most **16,384 UTF-8 bytes**, including outer
whitespace. JSON nesting is bounded at 16 container levels, counting the root;
brackets in quoted strings do not add depth. Numeric request positions never
exist in v1. Oversized finite integer literals remain wrong types, independently
of Python's integer-conversion digit limit; nonfinite/overflowing JSON numbers
remain malformed JSON. No numeric placeholder can reach an accepted request.

Raw and JSON-decoded strings/keys must contain no NUL or lone surrogate. Valid
Unicode escapes are decoded for interpretation only: `\u006dodel` is the same
key as `model`, and an escaped ASCII model letter denotes that letter. Non-ASCII
model characters, typographic punctuation, Unicode whitespace, BOMs, controls
inside tokens and visually similar spellings fail the ASCII identifier rule.
JSON's own interior whitespace is also only its standard ASCII whitespace.
Exact original whitespace and escape spelling remain in `raw_spec`; they are
never replaced in native storage.

## Dated capabilities and aliases

Only exact keys in `capabilities.json.models` receive the reviewed Chat profile:

| Requested name | Local classification |
| --- | --- |
| `deepseek-flash` | Documented request name; not an immutable version pin. |
| `deepseek-v4-pro` | Documented request name; not an immutable version pin. |
| `deepseek-v4-flash` | Documented compatibility alias; retain spelling and warn. |
| `deepseek-v4-flash-vision-exp` | Documented compatibility alias; retain spelling and warn. |

The landing-page footnote and model table record routing of the two legacy Flash
names to the displayed V4.1 Flash model. That observation remains attributed data,
not a `resolved_model` field or a replacement for the requested name. A marketing
label such as `DeepSeek-V4.1-Flash`, a dated suffix or a same-prefix future name
does not gain capabilities by resemblance.

The Chinese changelog's April 24, 2026 entry names `deepseek-chat` and
`deepseek-reasoner`, describes their then-transitional mode routing, and announces
July 24, 2026 as their planned discontinuation date. The capability table records
`historical_evidence_status: verified-announcement-only`. This verifies the
announcement, **not whether removal occurred or how either name routes now**.
These names stay outside the current known profile: they receive historical-alias
and unknown-model warnings, no defaults, and unverified explicit control
capabilities. No current support, server rejection or old R1/V3 mode behavior is
inferred from that chronology.

For the current reviewed profile, the endpoint documents `thinking.type` values
`enabled` and `disabled`, and `reasoning_effort` values `none`, `low`, `high`,
`max`. `none` requests non-thinking; the other three request thinking. The
compatibility spellings `minimal`, `medium` and `xhigh` are accepted and recorded
as aliases for `low`, `high` and `high` respectively. Requested spellings remain
unchanged and alias diagnostics are advisory. The unverified guide-context `ultra` spelling additionally produces `deepseek.documentation_gap` and
`deepseek.unverified_capabilities`; `reasoning_effort` remains in
`unverified_options`, not `documented_options`.

### Cross-field rule: refuse contradictory intent

A supplied `thinking.type` must agree with a supplied effort's mode intent.
`enabled` with `none`, and `disabled` with any effort other than `none`, fail with
`deepseek.conflicting_controls`. This **plugin-owned restriction** applies even
to unknown model names, as a property of this language, not an inferred vendor
capability. The retrieved endpoint does not establish contradictory-control precedence; there is no claim that the service returns an
error. Supply one mode control, or two agreeing controls, instead.

`disabled` with `none`, and `enabled` with a thinking effort, preserve both
explicit fields. Giving an effort without `thinking` does not materialize a
thinking object. Giving `thinking` without effort does not insert an effort.
Unverified-guide or unknown-model warnings still apply to otherwise agreeing inputs.

## Omission, defaults and unknown-model policy

`requested` contains precisely the decoded explicit model and options. `omitted`
is the absent top-level option list in `thinking`, `reasoning_effort` order;
`omitted_paths` uses `thinking.type`, `reasoning_effort` order. Empty and null
objects are rejected rather than treated as omitted or automatic values.

`documented_defaults` contains contextual facts for known profile names only:
`thinking.type=enabled` when both mode controls are omitted, and
`reasoning_effort=high` when thinking is enabled and effort is omitted. Each fact
has a condition and source ID. These facts are emitted separately even when an
explicit request differs; **they are not applied or resolved effective settings**.
All unknown/historical-profile names have an empty defaults object.

| Input | Explicit request | Omitted controls |
| --- | --- | --- |
| `deepseek-flash` | Model only. | Both. |
| `{"model":"deepseek-flash","thinking":{"type":"enabled"}}` | Explicit enabled switch. | Effort. |
| `{"model":"deepseek-flash","reasoning_effort":"high"}` | Explicit high effort. | Thinking. |
| `{"model":"deepseek-flash","reasoning_effort":"none"}` | Explicit none effort. | Thinking; no disabled object is inserted. |

Only explicit, non-secret provider configuration is read. `config` must be a
mapping with zero or one key: `unknown_model_policy`. Its exact string value is
`warn` (default) or `reject`. Null, misspellings, extra keys, credentials and
nonstring values are configuration errors, not model errors. Configuration is
validated before the specification; it cannot alter the grammar or add defaults.

Under `warn`, a well-formed unreviewed name is accepted with
`deepseek.unknown_model`. Explicit controls must still satisfy the closed syntax
and contradiction rule, but are listed as unverified with
`deepseek.unverified_capabilities`. Historical-alias labels have an additional
explicitly unverified current-routing uncertainty. Under `reject`, any name outside the four exact current
profile keys fails with `deepseek.unknown_model`, including historical aliases.
Even strict acceptance does not prove current support, access or immutable
identity. Neither policy silently accepts unknown **option** typos.

## Description and diagnostics

`description-schema.json` is closed Draft 2020-12 JSON Schema. Required fields are
`schema`, `provider`, `raw_spec`, `form`, `requested`, `omitted`, `omitted_paths`,
`documented_defaults` and `capability_check`. Every nested object is closed.
The capability object records revision, fixed surface, local model status,
identity classification, the ordered documented/unverified partition of **only
explicit** controls, and uncertainty IDs. `service_verified`,
`effective_defaults_resolved` and `alias_resolved` must all be literal `false`.

The reference `validate_description` additionally checks exact raw/request
relationships, omission, source/default facts, partitions and revision. JSON
Schema alone cannot establish those relationships. Schema IDs are identifiers,
not URLs fetched during validation. Unknown schema keywords fail closed in the
small standard-library test validator.

`contract.json` pins all error and warning codes. Model errors and provider
configuration errors have separate kinds and map to the existing public API's
`InvalidModelSpecError` and `InvalidProviderConfigError` respectively. They do
not return a partial successful description. Diagnostics must not echo arbitrary
raw input or claim live HTTP errors. Warning order is model alias, historical
alias, unknown model, effort alias, documentation gap, unverified capabilities;
only applicable codes appear, without duplicates.

Error precedence is configuration, raw type/Unicode/size, lexical/JSON validation
(including duplicates and decoded forbidden scalars), root object, missing model,
unknown top-level options, recognized excluded options, top-level types, nested
thinking shape/types, model identifier, thinking value, effort value, conflicting
controls, then strict known-model policy. Multiple JSON violations report the
first encountered by bounded decoding; duplicates never become last-wins input.

## Examples and verification

Accepted syntax, subject to the documented offline scope:

```deepseek-spec
deepseek-flash
```

```deepseek-spec
{"model":"deepseek-v4-pro","thinking":{"type":"enabled"},"reasoning_effort":"high"}
```

```deepseek-spec
{"model":"deepseek-flash","thinking":{"type":"disabled"}}
```

```deepseek-spec
{"model":"deepseek-v4-flash","reasoning_effort":"medium"}
```

The last example warns about both literal aliases without rewriting either.
The following is grammar-valid **with an unresolved endpoint capability**, not a
verified service example:

```deepseek-spec
{"model":"deepseek-flash","reasoning_effort":"ultra"}
```

The literal corpus includes both accepted and rejected cases, full description
expectations, raw/configuration types, malformed JSON, duplicates at multiple
depths, unknown and excluded options, contradictory controls, omission versus
explicit defaults, whitespace/Unicode, bounds, aliases and future-looking names.
Each case identifies source-backed observations or a local syntax/policy rationale.
Core native validity is checked separately from provider-grammar validity.

```sh
python3 -B -S scripts/test.py --pattern test_deepseek_grammar_contract.py
```

The contract tests replay every literal case, check source/revision coverage,
validate all accepted descriptions through the public result boundary, exercise
schema mutations, and rerun interpretation with file/environment/network/process
access forbidden after fixed resources are loaded. These are local contract
checks. The [public provider qualification guide](PROVIDER-DEEPSEEK.md#reproduce-the-qualification)
documents complete runtime-corpus, real-worker, source, fresh-wrapper and
installed-wheel execution. That workflow additionally runs the documented
valid/invalid examples through standalone description and task
authoring/inspection, compares every returned JSON value and selected provenance,
and tests configuration and binding failures. Actual commands and outcomes belong
in the delivery report. Neither the contract checks nor these workflows verify
live account or service access.
