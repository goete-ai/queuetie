# Codex model specification contract v1

Task **17.01** owns this specification, its dated source review, versioned JSON
description and executable fixture expectations. **17.02** owns the production
`src/queuetie/provider_plugins/codex.py` implementation and worker qualification;
**17.03** owns the comprehensive installed/public-command workflows. The
[production plugin](PROVIDER-CODEX.md) is implemented by 17.02 against this frozen
contract; package version remains 0.20.1.

The provider ID is **`codex`**, selecting a queuetie interpreter. It does not select
a Codex backend, profile, account, sandbox, tool, approval policy or executable.
The interpreter describes a local request; it neither executes a model nor emits
an executable command. Native storage remains the exact `{provider, spec}` pair.
The [Provider API v1](PROVIDER-API.md) and [result boundary](PROVIDER-RESULTS.md)
remain unchanged.

## Reviewed evidence and its limits

The current source review was retrieved on **2026-10-17 UTC** by task **34.01**,
superseding the 2026-09-26 review used by 17.01–17.03. The machine-readable
[source record](../tests/fixtures/provider_codex/sources.json) preserves requested
and resolved URLs, retrieval date, section, short observations, and source-revision
status. The current configuration reference and JSON schema describe effort as a
non-empty string advertised by the selected model, with levels that depend on the
model **and client**, while summary and verbosity have enumerated values. Do not
replace that distinction with a universal effort scale. [S1], [S2]

Model selection does not establish account access or support in a particular
Codex client. Verbosity is transport-dependent: the advanced configuration guide
limits it to Responses rather than Chat Completions. Neither transport nor local
client state is an input here. [S3], [S4]

### Codex client settings versus API reasoning effort

Codex `model_reasoning_effort` is a client setting. Most of its values coincide
with the Responses API `reasoning.effort` vocabulary (`none`, `minimal`, `low`,
`medium`, `high`, `xhigh`, `max`) [S11]. **`ultra` is a client-level setting, not
an API value**: Codex documents it as maximum reasoning that also lets the agent
proactively delegate suitable work to subagents, available only to eligible
accounts and supported models [S3], [S12]. An API model page's effort list is
therefore exhaustive only for API-level values. It can neither establish nor
exclude `ultra`, and it must never be read as the complete Codex contract.

The bounded review table is revision **`codex-capabilities-2026-10-17.1`**
(capability-table schema 2). It uses exact identifiers only, not prefixes, family
names, substrings or date parsing. Each row keeps its evidence layers separate:
the API list and source, Codex-specific advertised values and sources, and
documented Codex incompatibilities. Two derived lists drive validation:

1. **Supported:** Codex-advertised values for the exact identity plus values on
   its API model list. Codex-specific support is never overridden by an API omission.
2. **Unsupported:** API-level values absent from an exhaustive API model list,
   plus documented Codex incompatibilities.
3. Any other well-formed effort is **unverified**: accepted with a warning,
   never clamped to `max`, substituted or dropped.

| Exact identifier | API `reasoning.effort` list | Codex-specific evidence | Unsupported | API default |
| --- | --- | --- | --- | --- |
| `gpt-5.2` | `none`, `low`, `medium`, `high`, `xhigh` [S5] | Not established | `minimal`, `max` | `none` |
| `gpt-5.2-2025-12-11` | Not established separately | Not established | None established | Not established |
| `gpt-5.2-codex` | `low`, `medium`, `high`, `xhigh` [S6] | Not established | `none`, `minimal`, `max` | Not established |
| `gpt-5-codex` | Not established (regularly updated alias) [S7] | Not established | None established | Not established |
| `gpt-6-astra` | `low`, `medium`, `high`, `xhigh`, `max` [S8] | `low`–`max` and `ultra` [S13], [S14] | `none`, `minimal` | Not established |
| `gpt-6.1-sol` | `low`, `medium`, `high`, `xhigh`, `max` [S15] | `low`–`max` and `ultra` [S13], [S14] | `none`, `minimal` | `medium` |
| `gpt-6-sol` | `none`, `low`, `medium`, `high`, `xhigh`, `max` [S9] | `low`–`max` and `ultra` [S13] | `minimal` | `medium` |
| `gpt-6-luna` | `none`, `low`, `medium`, `high`, `xhigh`, `max` [S10] | `low`–`max`; documented without `ultra` [S3], [S13] | `minimal`, `ultra` | `medium` |

So `{"model":"gpt-6-astra","model_reasoning_effort":"ultra"}` is accepted with a
documented effort and its exact requested value; the 2026-09-26 table rejected it
because it had copied the API list as if it were exhaustive for Codex. `ultra` on
`gpt-5.2` or `gpt-5.2-codex`, and a new well-formed token on any known row, are
unverified rather than rejected. `none` on `gpt-6-sol`/`gpt-6-luna` remains
documented by the API list even though the reviewed client catalogue omits it;
`none` on Astra/Sol 6.1 remains unsupported, as the API reasoning guide states.

[S13] is a review-time observation of the catalogue bundled with **Codex CLI
0.163.0** (`codex debug models --bundled`, which skips catalogue refresh). The
source record names the release and the digest of the observed output. It is
evidence that this client advertises the setting, not proof of account access,
availability in every client, or a model invocation. Parsing never reads an
installed client, user cache, credential or network; the reviewed facts are
bundled data.

These are documentation and catalogue observations, not service probes,
availability promises, rankings, a complete model catalogue, or effective Codex
defaults. Client catalogue defaults are not imported. API defaults remain
explicitly scoped to the API model page; they are never inserted into the
requested options. The review establishes no exhaustive per-model summary or
verbosity capability matrix. A `null` capability-table field means **not
established**, not unsupported and not universally supported.

No immutable upstream revision was exposed by the retrieved pages. Their
`source_revision` is therefore `null`, with an explanation; no commit, full-page
hash, hidden source content, or unavailable source bytes are invented. The local
revision identifies the reviewed facts in this bundle, not the service revision.
Sources may change after review. Updating known capabilities requires a deliberate
new table revision, refreshed source record and re-reviewed fixtures; parsing must
never refresh the table through a network request. The plugin ships exact copies
of the reviewed table, schema and source record as captured artifact dependencies.

## Input language

This is a **queuetie plugin-owned grammar**, not a Codex configuration-file parser
and not shell syntax. The raw text must satisfy the existing native UTF-8 limit
of **16,384 bytes**, including all whitespace and JSON escape characters. There
is no Unicode normalization, case folding, variable expansion or alias expansion.
Raw NUL and surrogate code points are invalid under the native input contract.

Two forms are accepted:

```text
bare:    optional ASCII JSON whitespace, model token, optional whitespace
object:  a strict JSON object containing model and optional model controls
```

Bare example (all controls omitted):

```text
gpt-5.2-codex
```

Structured example (all values are strings):

```json
{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}
```

A model token is 1–256 ASCII characters matching the entire expression:

```text
[A-Za-z0-9][A-Za-z0-9._-]*(?:[/:][A-Za-z0-9][A-Za-z0-9._-]*)*
```

Slash and colon separate opaque identifier segments only. `codex:model` does not
mean “select the codex backend”; it is an unknown literal model identifier.
Leading punctuation, empty slash/colon segments, embedded whitespace, Unicode
lookalikes, controls, shell metacharacters, home expansion and executable paths
are not accepted. A future identifier such as `vendor/future-model:revision-7`
is syntax, not proof that a service recognizes it.

Only space, tab, CR and LF are insignificant outside syntax. In a JSON string,
leading/trailing spaces are part of the value and fail token/enum validation.
A BOM, non-breaking space, zero-width separator or other Unicode whitespace is
not trimmed. JSON escapes are decoded once; escaped ASCII letters in keys and
values are accepted, but the original raw spelling remains intact.

JSON object, array and quoted-string starters select strict JSON parsing. Exact
JSON scalar literals and complete JSON-number spellings are reserved as JSON,
not bare model names; a numeric name remains representable as `{"model":"123"}`.
`NaN`, `Infinity` and `-Infinity` select JSON parsing and are invalid. Other input
is a bare token. The object form rejects arrays, null, booleans, strings and
numbers at the top level. It also rejects comments, trailing commas or documents,
invalid escapes, unescaped controls, nonfinite decoded numbers and excessive JSON
nesting (more than 16 open containers, ignoring quoted strings). This limit does
not depend on interpreter recursion settings. Integers are never valid option values; a very long numeric token must
not depend on Python's integer-digit conversion setting to be rejected.

### Keys and values

`model` is always required, even when a client has a recommended model. No key
aliases, abbreviations, dotted JSON paths, nested request objects or `key=value`
forms exist. The only optional keys, in canonical output order, are:

| Key | Syntax in this contract | Meaning of omission |
| --- | --- | --- |
| `model_reasoning_effort` | A lowercase ASCII token matching `[a-z][a-z0-9_-]{0,31}`; known model restrictions apply afterward | No effort requested |
| `model_reasoning_summary` | `auto`, `concise`, `detailed`, `none` [S1], [S2] | No summary setting requested |
| `model_verbosity` | `low`, `medium`, `high` [S1], [S2] | No verbosity setting requested |

The bounded effort token syntax is our forward-compatible language constraint,
not a claim that every token is a Codex setting. The Codex JSON schema itself is
an open nonempty string; it does not justify assuming that every model supports
every effort token. [S2]

Every supplied value must be a string. Null is not omission, and booleans/numbers
are not coerced. Every unknown key is an error, including `provider`,
`model_provider`, `profile`, `temperature`, `model_supports_reasoning_summaries`,
context-window overrides, credentials, tools, transport and execution policy.
Even documented Codex settings outside this model-request subset are excluded.
Do not inspect local settings to “help” fill or validate any of these fields.

Every duplicate decoded JSON key is an error, including duplicates with identical
values, escaped-equivalent keys, unknown keys and keys inside a rejected nested
object. No first-wins or last-wins interpretation is allowed. JSON member order
does not affect meaning, but raw source order and whitespace remain preserved.

## Capability and unknown-model policy

The only provider configuration is:

```json
{"unknown_model_policy":"warn"}
```

Omitting this configuration field means `warn`. The alternative is `reject`.
No other configuration keys or value types are accepted. It is an explicit,
non-secret provider configuration, not a raw-spec key and not a Codex profile.
No environment variable or local config file supplies a fallback.

1. Validate configuration, raw input and complete syntax before capability policy.
2. Match the exact model identifier against the bounded table.
3. For a supplied effort on a known row, reject a value on the row's derived
   unsupported list as `codex.unsupported_effort`. Never clamp, downgrade,
   drop, substitute a default, or switch model. This remains an error even when
   another requested option has unverified capabilities. A supported value is a
   documented option; any other well-formed value is unverified.
4. With `warn`, accept an unknown well-formed model/alias with
   `codex.unknown_model`; with `reject`, reject it. A known identity with partial
   knowledge stays known under either policy. “Known” is not “fully supported.”
5. Accepted explicitly requested options lacking reviewed model-specific support
   appear in `unverified_options`, with `codex.unverified_capabilities`. Omitted
   options create no support claim and no such warning. Summary/verbosity are
   currently unverified for every row; unknown models have no documented options.

Warnings are ordered unknown-model first, then unverified-capabilities, with at
most one of each. No lexical warning is used to conceal a known incompatibility.
A new suffix, case variant or similar spelling cannot borrow a sibling's rules.
`gpt-5.2` and its listed snapshot retain their exact requested names; no mutable
alias is converted into a dated snapshot. `codex` and `latest` are unknown model
identifiers under this bounded table, not shortcuts to a recommended model.

The generic CLI's `--strict` behavior is unchanged: a locally valid result with
warnings remains a successful interpretation. `unknown_model_policy=reject` is
an explicit provider policy, not a redefinition of the host strict flag.

## Description schema and defaults

The independent identities are provider API **1**, grammar **1**, description
schema **`queuetie.codex.model.v1`**, and the capability-table revision above.
Implementation version **1.0.0** is separately declared by 17.02. The closed
[JSON Schema](../tests/fixtures/provider_codex/description-schema.json) uses JSON
Schema draft 2020-12; its identifier is `urn:queuetie:codex:model:v1`.

Every accepted description contains exactly:

- `schema`, `provider`, `raw_spec` and `form` (`bare` or `object`). `raw_spec`
  equals the caller's exact string, not a normalized reserialization.
- `requested`, containing `model` and **only supplied options**; `omitted`, the
  ordered exact complement of optional fields.
- `documented_defaults`, holding only reviewed defaults with `value`,
  `scope: api-model` and a source-record ID. This is descriptive evidence,
  including when a different value was requested, never an effective-value map.
- `capability_check`, with table `revision`, `model_status` (`known`/`unknown`),
  `identity_kind`, `documented_options`, `unverified_options`, and the invariant
  booleans **`service_verified: false`** and **`effective_defaults_resolved: false`**.

Both option arrays are ordered, disjoint and together cover exactly the supplied
optional controls. An unknown identity has kind `unverified`, no documented
options and no defaults. A bare form cannot introduce optional controls. The raw
UTF-8 byte limit and these relational invariants complement the JSON Schema;
JSON Schema `maxLength` alone is a character limit, not the byte limit.

For example, omitting effort on `gpt-6-sol` leaves it out of `requested`. Explicit
`medium` remains explicitly requested even though its reviewed API default is
also `medium`. `auto` summary remains a literal requested policy, not a resolved
summary mode. The string `none` is an actual requested value, distinct from
missing and from JSON null. No effective values are calculated from any default.

Output contains no timestamp, account claim, runtime path, shell command,
authorization, routing choice, token price, performance ranking or scheduling
instruction. The host, not this description, attaches execution provenance and
keeps the authoritative raw override separate from derived interpretation.

## Errors, diagnostics and precedence

The [contract data](../tests/fixtures/provider_codex/contract.json) enumerates
stable diagnostic codes. A functioning production provider uses
`InvalidModelSpecError` for invalid raw requests and
`InvalidProviderConfigError` for invalid explicit provider configuration, with
Provider API v1 diagnostics. The host's reason/exit envelopes remain unchanged;
the `codex.*` codes are plugin diagnostics, not alternate host error codes.

Configuration errors precede raw-spec validation. Raw type, prohibited Unicode,
size and blank checks precede parsing. JSON parsing rejects malformed/duplicate
content before object-key checks. Required `model` precedes unknown-key checks;
unknown keys precede value types, then model token and effort/summary/verbosity
syntax. Unknown-identity policy and known effort restrictions run only after
syntax succeeds. No partial description is returned on rejection. The corpus
pins meaningful combined-error cases; a JSON decoder may encounter malformed or
duplicate content at its first invalid parse position.

Warnings use severity `warning`, rejection diagnostics use `error`, with absent
spans (`start` and `end` both null) in v1. Diagnostic messages are human
explanations, not fixture-stable text, and should not echo untrusted input. Codes,
severity, ordering and absence of fabricated spans are stable. Host interruption,
worker failure, trust and publication behavior remain existing framework concerns.

## Executable acceptance and next implementation boundary

The [fixture directory](../tests/fixtures/provider_codex/README.md) contains the
source review, contract, table, schema and independently authored positive and
negative expectations. The test-only `tests/codex_grammar_contract.py` reference
classifies those expectations without a plugin object. It must never be imported
by production code. The corpus includes direct raw/config guard cases that the
public host may reject before invoking a provider; they are not evidence of live
worker execution. Use its `native_input_valid` marker when choosing the boundary.

Run focused qualification from the source root:

```sh
python3 -B scripts/test.py --pattern test_codex_grammar_contract.py
```

The maintained full suite discovers these tests automatically. It also retains
all inherited source, wrapper and installed-distribution tests. The distribution
test checks that the sdist carries the new docs and fixture files; this does not
claim that a Codex provider has been installed or executed. Full-suite evidence,
input preservation, environment limitations and native task progress are recorded
under `verification/task-17.01/`.

17.02 uses the shared corpus with its actual production implementation, Provider
API records, shipped revisioned data, bundled discovery and fresh workers. Its
separate tests verify controlled offline behavior and structured diagnostic
mapping without importing the test-only reference into production. See
[implementation and reproduction](PROVIDER-CODEX.md); comprehensive provider
workflows and acceptance remain 17.03 and G17.1.

## Primary sources

[S1]: https://developers.openai.com/codex/config-reference/
[S2]: https://developers.openai.com/codex/config-schema.json
[S3]: https://developers.openai.com/codex/models/
[S4]: https://developers.openai.com/codex/config-advanced/
[S5]: https://developers.openai.com/api/docs/models/gpt-5.2
[S6]: https://developers.openai.com/api/docs/models/gpt-5.2-codex
[S7]: https://developers.openai.com/api/docs/models/gpt-5-codex
[S8]: https://developers.openai.com/api/docs/models/gpt-6-astra
[S9]: https://developers.openai.com/api/docs/models/gpt-6-sol
[S10]: https://developers.openai.com/api/docs/models/gpt-6-luna
[S11]: https://developers.openai.com/api/docs/guides/reasoning
[S12]: https://learn.chatgpt.com/docs/agent-configuration/subagents#choosing-models-and-reasoning
[S13]: Codex CLI 0.163.0 bundled model catalogue (`codex-cli-0.163.0-catalog` in the source record)
[S14]: https://developers.openai.com/blog/maintaining-software-with-the-gpt-6-family
[S15]: https://developers.openai.com/api/docs/models/gpt-6.1-sol
