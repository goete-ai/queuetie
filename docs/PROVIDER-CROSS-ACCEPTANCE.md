# Cross-provider corpus and interpretation boundaries (22.02)

Task 22.02 checks that the common provider runtime preserves the meaning of each
provider's language. It covers the five bundled providers and the two shipped
third-party teaching grammars. It does not refresh vendor evidence or turn a
successful local interpretation into evidence that a model ran.

The [shared manifest](../tests/fixtures/provider_acceptance/manifest.json) indexes
the maintained corpora and representative semantic coverage. The
[shared acceptance tests](../tests/test_provider_acceptance.py) compare the
provider-specific expectations across the common boundary; the
[isolation tests](../tests/test_provider_cross_isolation.py) exercise independent
provider changes. The existing provider corpora remain the complete oracles,
including their negative cases, exact raw inputs and ordered diagnostics.

## Maintained corpus inventory

Every listed plugin currently declares provider API version `1` and implementation
version `1.0.0`. Description identities are independent of those versions and of
the conformance envelope's `schema_version: 1`. The first-party description
schemas and capability revisions are owned by each provider, not by a universal
model schema. See the [SDK](PROVIDER-API.md) and
[conformance contract](PROVIDER-CONFORMANCE.md).

| Provider | Literal first-party cases | Public conformance cases | Description identity |
| --- | ---: | ---: | --- |
| [Codex](../tests/fixtures/provider_codex/) | 250 | 235 in 4 suites | `queuetie.codex.model.v1` |
| [Claude](../tests/fixtures/provider_claude/) | 366 | 348 in 6 suites | `queuetie.claude.model.v1` |
| [Grok](../tests/fixtures/provider_grok/) | 276 | 253 in 4 suites | `queuetie.grok.model.v1` |
| [Kimi](../tests/fixtures/provider_kimi/) | 378 | 355 in 6 suites | `queuetie.kimi.model.v1` |
| [DeepSeek](../tests/fixtures/provider_deepseek/) | 396 | 369 in 6 suites | `queuetie.deepseek.model.v1` |
| [Token example](examples/providers/file/corpus.json) | Separate teaching corpus | 14 in 1 suite | `demo_tokens.model.v1` |
| [JSON example](examples/providers/entry-point/corpus.json) | Separate teaching corpus | 19 in 1 suite | `demo_json.model.v1` |

The five first-party corpora contain **1,654** literal cases. Their **1,548**
transport-eligible cases run through the public conformance interface. The other
**106** cases intentionally violate the native raw-input or strict configuration
boundary and are exercised directly against the provider. They are required
local checks, not skipped tests: a host must reject those inputs before dispatch,
so expecting a provider diagnostic from a worker would test the wrong contract.
The two teaching corpora add **33** public cases, for **1,581** public conformance
cases in **28** suites. Provider-local `conformance-index.json` files account for
the first-party direct/transport partition.

Public conformance expectations include the complete description, ordered
diagnostics, status and reason. They distinguish JSON numeric types as well as
values. Specification errors have `invalid` / `invalid_model_spec`; invalid
provider configuration has `plugin_error` / `invalid_provider_config`. The host's
leading exception diagnostic and any provider diagnostics both belong to the
expected result. A deliberately expected rejection can pass a conformance case;
an import failure, timeout or unexpected plugin exception cannot be relabeled an
expected grammar rejection. The [conformance contract](PROVIDER-CONFORMANCE.md)
defines these rules and fresh-worker repetition.

## Three different kinds of fact

**Syntax-only facts** follow from a provider's local language: accepted JSON keys,
token rules, types, duplicate-key handling, explicit configuration, numeric
bounds, presence and contradictory-intent rules. A syntactically accepted unknown
model has not acquired reviewed capabilities. Rejecting an excluded field also
does not claim that a vendor endpoint rejects the same field; the local selector
may deliberately describe a narrower language.

**Locally reviewed facts** come from the identified, bundled capability and
source records. Exact names, documented controls and separate default annotations
are interpreted only within the recorded model/product/surface scope. Null or
unverified knowledge is not a documented supported set, an unsupported set, or
permission to inherit another model's row. The current revisions are
`codex-capabilities-2026-10-17.1` (task 34.01; G22.1 accepted 2026-09-26.1),
`claude-capabilities-2026-09-29.1`,
`grok-capabilities-2026-10-04.1`, `kimi-capabilities-2026-10-05.1` and
`deepseek-capabilities-2026-10-06.3`. Their source review dates describe this
captured evidence, not a continuously updated service catalogue.

**Facts deliberately unverifiable offline** include current account access,
availability, quotas, routing of a symbolic selector, endpoint acceptance today,
effective client settings and whether a model was actually invoked. Successful
first-party descriptions retain `service_verified: false` and
`effective_defaults_resolved: false`; schemas that expose `alias_resolved` retain
`false`. Warnings about unknown models, conflicting documentation and unverified
capabilities are successful local outcomes with unresolved meaning, not successful
service checks. These scope limits are part of the expected JSON, not missing
verification that a local test should conceal.

The teaching plugins make no vendor claims at all. Their profile/default values
are local example data. Neither has a known-model catalogue, strict known-model
policy or alias resolver. The shared corpus records that boundary instead of
inventing those capabilities to make the examples resemble the bundled plugins.

## Meaning that must remain provider-specific

| Grammar | Syntax and local interpretation | Reviewed or deliberately unresolved meaning |
| --- | --- | --- |
| [Codex](PROVIDER-CODEX-GRAMMAR.md) | Bare name or strict JSON with `model_reasoning_effort`, `model_reasoning_summary` and `model_verbosity`. Omission leaves controls absent. | Exact reviewed effort restrictions apply only to their own model rows. A known alias or snapshot with partial evidence can accept a syntactically valid effort with an unverified-capabilities warning even under strict known-model policy. Summary/verbosity capability claims remain unverified. API default annotations never become effective Codex settings. |
| [Claude](PROVIDER-CLAUDE-GRAMMAR.md) | `effort` and nested `thinking` are separate controls. Manual thinking requires an integer `budget_tokens`; adaptive or disabled modes have different shape rules. | Symbolic selectors such as `default` and `opusplan` stay explicit requests; they do not become delegation, targets or inherited defaults. Known symbolic names may pass strict known-model policy while their controls remain unverified. An accepted numeric budget is locally well formed without proving live budget compatibility. |
| [Grok](PROVIDER-GROK-GRAMMAR.md) | Supplying controls requires an explicit `surface`; `responses` and `chat-completions` retain their own token-control rules. | `effort_semantics` distinguishes reasoning depth from multi-agent behavior. Known incompatible effort values are rejected rather than clamped. A reviewed Responses capability is not copied into an unverified Chat Completions surface, and symbolic names do not inherit a target's capabilities. |
| [Kimi](PROVIDER-KIMI-GRAMMAR.md) | Product/surface, `reasoning_effort`, `thinking.type` and `thinking.keep` remain distinct. An explicit `thinking.keep: null` is present data, not omission. | Platform Chat profiles do not supply defaults or restrictions to Code, Messages or Responses profiles. Keeping prior reasoning and enabling generation are different requests. Recorded conflicting documentation produces explicit uncertainty. Symbolic selectors remain unresolved under both known-model policies. |
| [DeepSeek](PROVIDER-DEEPSEEK-GRAMMAR.md) | The local Chat Completions selector accepts `thinking.type` and `reasoning_effort`, with a contradiction rule that also applies to unknown names. It does not accept a `surface` adapter or response `reasoning_content` as a control. | Compatibility spellings remain literal with alias warnings. Historical `deepseek-chat` / `deepseek-reasoner` labels are outside the captured current profile and fail strict known-model policy. The guide-only `ultra` interpretation remains explicitly unverified. Contextual enabled/high defaults remain separate annotations. |
| [Token example](examples/providers/file/demo_tokens.py) | `model` or `model@low`, `model@medium`, `model@high`; whitespace is not trimmed. `default_effort` supplies an omitted effort, and an explicit effort wins. | `legacy` demonstrates a warning, not a live-model or alias claim. Any matching model token has the same syntax-only model-name treatment. Its description is just the teaching grammar's model and effort object. |
| [JSON example](examples/providers/entry-point/README.md) | Strict JSON with an exact nonblank Unicode model, optional profile and typed nested options. Duplicate keys, booleans where numbers are required, nonfinite numbers and unknown profiles fail. | `profiles.py` supplies local `fast` / `deep` interpretation data and configured defaults. JSON formatting whitespace is accepted while whitespace inside the model remains exact. This grammar has no known-model policy or vendor capability evidence. |

The two examples deliberately produce description shapes different from the
first-party shapes. They need not invent `raw_spec`, `requested`, `omitted` or
`capability_check` members inside their descriptions. The common envelope retains
the exact raw provider/spec pair and the plugin's versioned description identity.
Requiring those first-party members from every plugin would change the public
[opaque provider result contract](PROVIDER-RESULTS.md).

The example plugins also deliberately calculate local defaults in their derived
descriptions. That does not authorize the core to insert defaults into a stored
request, a first-party provider's `requested` object or another plugin's output.
Likewise, the common spelling `high` supplies no cross-provider effort ranking,
model-quality comparison, pricing claim or execution policy.

## Representative coverage anchors

These are existing literal case IDs, not newly inferred expected results. The
shared manifest supplies the machine-readable coverage references; the complete
provider and conformance suites remain required even when only representative
cases are listed here.

| Provider | Representative distinctions |
| --- | --- |
| Codex | `bare-gpt-5.2` versus `explicit-api-default`; `unknown-future-codex-2099` versus `strict-future-codex-2099`; `partial-strict`; `gpt-5.2-reject-minimal`. |
| Claude | `claude-opus-4-6-bare` versus `claude-opus-4-6-effort-high`; `default-symbolic-reject`; `claude-opus-4-6-thinking-enabled`; `reject-unknown-claude-future-2099-12`; `claude-opus-4-6-effort-xhigh`. |
| Grok | `grok-4.7-bare` versus `grok-4.7-responses-high`; `grok-4.7-chat-completions-high`; `alias-grok-3-50`; `strict-grok-future-2099`; `grok-4.7-responses-none`. |
| Kimi | `kimi-k3-bare`, `kimi-k3-omitted-controls` and `k3-chat-effort-max`; `k26-keep-none`; `k3-alias-strict`; `kimi-k2.6-messages`; `kimi-k2.6-responses`. |
| DeepSeek | `bare-flash` versus `explicit-both-defaults`; `flash-effort-medium`; `flash-effort-ultra`; `unknown-deepseek-chat-high` versus `strict-deepseek-chat`; `flash-conflict-none`. |
| Token example | `default`, `configuration`, `explicit-beats-default`, `warning`, `json-language`, `typed-config`. |
| JSON example | `default`, `configuration`, `options`, `unicode`, `token-language`, `nested-duplicate`, `bool`, `unknown-profile`, `typed-config`. |

The examples' reciprocal `json-language` and `token-language` rejections are
particularly useful: accepting one plugin's language must not make the other
accept it. An unknown JSON profile is a profile error, not a strict unknown-model
check, and the token example's warning is not alias resolution.

## Reproduction and update discipline

Run from the source root with a supported Python and the project's available
build tools. Use a new report path so a prior execution record is preserved:

```sh
python3 -B scripts/check_provider_corpora.py --json-report /tmp/qt-provider-corpora.json
```

The runner selects the five grammar-contract suites, the five production
provider suites and their worker/conformance suites, the generic conformance
tests including both example grammars, and the shared acceptance/isolation
tests. Provider-local tests cover direct-only inputs and exact schemas;
conformance tests exercise captured artifacts, checked plugin identities,
complete expected JSON and fresh workers. The JSON teaching grammar is also
exercised as an installed entry-point plugin. The checks use local source/data
and no model service calls. Credential and ambient-I/O guards are finite,
positive-controlled checks, not a claim that trusted Python is an OS sandbox.

Expected descriptions must come from reviewed literal inputs, not be regenerated
by the parser being tested. A provider update must deliberately revise its own
implementation/description identity or captured capability evidence as
appropriate, along with its own expectations. The common API carries exact raw
text and opaque strict-JSON descriptions; it does not need a new core grammar
branch for a changed provider language. Isolation tests exercise that boundary
and compare unaffected providers' results and identities. A changed artifact's
old authorization or identity must not silently authorize replacement code.

Actual commands, exit statuses and limitations belong in the implementation
run's report. This document specifies the maintained checks and their scope; it
does not certify an unexecuted platform. Lifecycle/concurrency task 22.03,
remaining integration tasks, G22.1 and later release/platform gates keep their
own verification requirements. Task 22.02 does not close them.
