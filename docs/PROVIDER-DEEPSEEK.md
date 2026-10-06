# Bundled DeepSeek provider

Task **21.02** supplies
[`provider_plugins/deepseek.py`](../src/queuetie/provider_plugins/deepseek.py),
exporting an already-constructed `plugin` through the
[public provider API](PROVIDER-API.md). Ordinary bundled discovery selects the
installation-owned provider; the existing resolver captures its declared files
and invokes it in a real worker. Interpretation is local and deterministic. It
requires only the standard-library core and does not consult a DeepSeek CLI,
SDK, API key, account, model catalogue, environment model default or client
configuration.

The [21.01 grammar](PROVIDER-DEEPSEEK-GRAMMAR.md),
[literal corpus](../tests/fixtures/provider_deepseek/cases.json) and frozen source
review define the semantics. The test-only reference interpreter remains
independent of this public runtime. Task **21.03** owns the later complete
source, fresh-wrapper and installed-wheel authoring/inspection qualification.
**G21.1**, five-provider integration and platform/release work retain their
separate acceptance criteria; this guide does not transition task state.

## Identity and explicit configuration

| Identity | Value |
| --- | --- |
| Export | `plugin`, a `DeepSeekProvider` instance |
| Provider ID | `deepseek` |
| Public API | `1` |
| Implementation | `1.0.0` |
| Grammar | `1` |
| Description | `queuetie.deepseek.model.v1` |
| Description JSON Schema | `urn:queuetie:deepseek:model:v1` |
| Captured review | `deepseek-capabilities-2026-10-06.3` |

The only configuration field is `unknown_model_policy`. It accepts the exact
string `warn` (the omitted default) or `reject`. Configuration is an explicit
mapping, is checked before the specification, and may contain no other keys.
Null, wrong types and misspelled fields are configuration errors. The plugin
publishes `syntax_help`, accepted `examples` and a fresh JSON
`configuration_schema`; neither the input mapping nor native specification is
modified.

```python
from queuetie.provider_plugins.deepseek import plugin

result = plugin.parse_model_spec(
    '{"model":"deepseek-v4-pro","thinking":{"type":"enabled"},"reasoning_effort":"high"}',
    config={"unknown_model_policy": "reject"},
)
assert result.description["requested"]["reasoning_effort"] == "high"
assert result.description["capability_check"]["service_verified"] is False
```

Direct imports are for already-trusted application or provider-author code.
Normal CLI resolution uses the existing authorization and captured-worker path.

## Selector language

The fixed surface is DeepSeek-hosted **Chat Completions**. Use a bare model token
or a strict JSON object containing `model`. Model tokens have 1–256 ASCII
characters matching `[A-Za-z0-9][A-Za-z0-9._-]*`; case and spelling are significant.

| Optional field | Exact lexical values | Presence rule |
| --- | --- | --- |
| `thinking` | Object with exactly `type: "enabled"` or `type: "disabled"` | Null, empty objects and partial alternatives are invalid. |
| `reasoning_effort` | `none`, `low`, `high`, `max`, `minimal`, `medium`, `xhigh`, `ultra` | Must be a string; spelling is retained. |

These are selector controls. Generation budgets, sampling settings, messages,
tools, credentials, endpoints and protocol wrappers are outside this grammar.
Recognized excluded options, including `surface`, `reasoning_content`,
`reasoning_tokens`, `extra_body` and `api_key`, fail with
`deepseek.unsupported_option`. Other extra keys, including misspellings and all
unknown nested `thinking` keys, fail with `deepseek.unknown_option`.
`reasoning_content` is assistant message/response data, including beta prefix
input in the frozen reference; this interpreter does not treat it as a thinking
switch or synthesize reasoning-message content.

Supplying both mode controls requires consistent intent: `enabled` with `none`,
or `disabled` with any effort other than `none`, raises
`deepseek.conflicting_controls`. This is a plugin-owned contradiction rule that
also applies to unknown models. The captured endpoint documentation does not
establish how the service resolves contradictory explicit controls.

For example:

```text
deepseek-flash
{"model":"deepseek-v4-pro","thinking":{"type":"enabled"},"reasoning_effort":"high"}
{"model":"deepseek-flash","reasoning_effort":"none"}
{"model":"deepseek-v4-flash","reasoning_effort":"medium"}
```

The third request does not gain an implicit `thinking` object. The fourth keeps
both literal aliases and reports their warnings. Contradictory controls, a typo
such as `reasoning_effrot`, or an extra `surface` are whole-request rejections.
No rejected option is silently dropped or corrected.

## One parse and exact descriptions

One `parse_model_spec` operation validates and describes. Bare tokens require no
JSON decode; structured input is decoded once, with duplicate decoded-key
rejection at every depth. Complete JSON scalar spellings and numbers take the
JSON path. Valid JSON with a scalar or array root fails the object requirement;
malformed structured input never falls back to a bare token. The
[grammar](PROVIDER-DEEPSEEK-GRAMMAR.md#syntax)
documents the reserved scalar forms, including the distinction between bare `0`
and the explicit string model `{"model":"0"}`.

Raw input is bounded at **16,384 UTF-8 bytes** and JSON at **16 container levels**.
Finite oversized integers remain wrong-type errors independent of Python's
integer-conversion digit limit; nonfinite and overflowing JSON numbers fail
strict decoding. Raw and decoded strings and keys reject NUL and lone
surrogates. Decoded Unicode checks cover excluded fields and scalar/array roots
before semantic field validation. These rules bound interpretation without
consulting ambient process settings.

Only outer ASCII space, tab, CR and LF are ignored for parsing. `raw_spec` keeps
every original character, including JSON escape spelling, property order and
line endings. `requested` contains only the supplied decoded fields; `omitted`
and `omitted_paths` preserve the exact absence of each control. The closed JSON
description includes the captured revision, fixed surface, exact-name
classification, ordered documented/unverified partition of supplied controls,
and uncertainty IDs. Every successful result is detached from other results and
the frozen capability data.

For known profiles, `documented_defaults` contains the separately sourced,
conditional facts about enabled thinking and high effort, including when the
request explicitly differs. It never applies those defaults or inserts them in
`requested`. Unknown and historical-profile names have no documented defaults.
`service_verified`, `effective_defaults_resolved` and `alias_resolved` remain
literal `false` in every result. Description schema identifiers are local
identities; no schema URL is fetched.

## Dated capabilities and honest warnings

The four exact known names are `deepseek-flash`, `deepseek-v4-pro`,
`deepseek-v4-flash` and `deepseek-v4-flash-vision-exp`. The latter two are captured
compatibility aliases. Their routing labels remain attributed observations in
package data and never replace the requested identifier. Same-prefix names,
case variants, display labels and future-looking suffixes do not inherit the
known profile.

The historical labels `deepseek-chat` and `deepseek-reasoner` have a captured
discontinuation announcement, with current routing explicitly unverified. They
receive historical-alias and unknown-model warnings under `warn`; `reject`
rejects them along with every other name outside the four reviewed keys.
Unknown names still obey all syntax and contradiction rules. Explicit controls
on them remain unverified, and no historical model behavior is inferred.

For the known profile, `minimal`, `medium` and `xhigh` are documented effort
aliases for `low`, `high` and `high`. The raw and requested effort remains the
supplied alias. The grammar also retains `ultra`, but the frozen review did not
verify its alleged guide mapping or endpoint support. On known models it carries
effort-alias, documentation-gap and unverified-capability warnings;
`reasoning_effort` stays in `unverified_options`. Unknown/historical models do
not borrow even that profile-specific evidence.

Applicable structured warnings appear once in this order: `deepseek.model_alias`,
`deepseek.historical_alias`, `deepseek.unknown_model`, `deepseek.effort_alias`,
`deepseek.documentation_gap`, `deepseek.unverified_capabilities`. Their static
messages have warning severity and do not echo arbitrary request values or
invent raw-spec offsets. A successful warning-bearing interpretation establishes
the local language contract, not live service support.

Expected model failures raise `InvalidModelSpecError`, which the host classifies
as `invalid / invalid_model_spec`. Invalid explicit configuration raises
`InvalidProviderConfigError`, classified as
`plugin_error / invalid_provider_config`. Unexpected code/import/resource errors
remain plugin failures. No failure returns a partial successful description.

## Bounded package data

[`deepseek.provider.json`](../src/queuetie/provider_plugins/deepseek.provider.json)
declares `deepseek_data/capabilities.json`, `description-schema.json` and
`sources.json`. These are byte-identical copies of the frozen 21.01 resources.
The source manifest and unconditional package-data rules ship all three files
with the provider. Data files remain resources rather than discovery candidates.

The capability loader checks its **65,536-byte** bound, pinned SHA-256 and exact
revision, then recursively freezes the table. In a captured worker, loader
`get_data` reads only declared artifact bytes. Missing, changed or undeclared
capability data cannot silently fall back to ambient installation or client
files. The runtime has no data refresh or model-list request path.

The packaged [source record](../src/queuetie/provider_plugins/deepseek_data/sources.json)
retains the predecessor's October 6, 2026 observations, null upstream revisions
and explicit guide-retrieval limitations. This implementation does not recast
those inherited observations as new service checks. In particular, `ultra`,
historical routing and contradictory-control precedence remain uncertain in
the precise ways recorded by the grammar.

## Source reproduction and maintained checks

Run from the source root with Python 3.11 or newer. Explicitly disable optional
user/project sources for an isolated bundled demonstration:

```sh
PYTHONPATH=src python3 -B -S -m queuetie model --no-project --no-user-config --no-user-directory --no-entry-points describe --provider deepseek --spec deepseek-flash --json
PYTHONPATH=src python3 -B -S -m queuetie model --no-project --no-user-config --no-user-directory --no-entry-points describe --provider deepseek --spec '{"model":"deepseek-v4-flash","reasoning_effort":"medium"}' --strict --json
PYTHONPATH=src python3 -B -S -m queuetie model --no-project --no-user-config --no-user-directory --no-entry-points describe --provider deepseek --spec '{"model":"deepseek-flash","thinking":{"type":"enabled"},"reasoning_effort":"none"}' --strict --json
```

The final command is an intentional invalid-specification example: strict
description exits 2 and returns `model_validation_failed` with the structured
model rejection. Ordinary non-strict description can successfully display an
invalid resolution; `--strict` requires valid interpretation but permits
warnings. `unknown_model_policy="reject"` is a separate provider setting, not an
effect of `--strict`.

```sh
python3 -B -S scripts/test.py --pattern test_deepseek_grammar_contract.py
python3 -B -S scripts/test.py --pattern test_deepseek_provider.py
python3 -B -S scripts/test.py --pattern test_deepseek_provider_integration.py
python3 -B -S scripts/test.py --pattern test_provider_conformance.py
PYTHONPATH=src python3 -B -S -m queuetie providers --no-project --no-user-config --no-user-directory --no-entry-points check deepseek --suite tests/fixtures/provider_deepseek/conformance-1.json --timeout 120 --json
```

The focused package-data smoke test builds an sdist, builds its wheel from the
delivered archive, and installs that wheel into a new virtual environment with
no index or dependency downloads. It compares all five captured provider files
to the source bytes, then parses directly and resolves through a real installed
bundled worker from an unrelated directory without source `PYTHONPATH`. Its
literal `ultra` example verifies that the shipped table retains the documented
uncertainty and structured warnings. This check needs the local development
build tools in `requirements-dev.txt`; run it without `-S`:

```sh
python3 -B scripts/test.py --pattern test_deepseek_packaging.py
```

The direct runtime suite replays all **396** independent literal cases: **143**
accepted and **253** rejected. It verifies public API/result types, closed schema
and exact raw/presence/capability relationships, configuration failures, parse
counts, bounds, deterministic fresh results and immutable knowledge. Its offline
checks deny environment, file, network and process operations after fixed
resources load, with positive controls for the guards.

The [conformance index](../tests/fixtures/provider_deepseek/conformance-index.json)
maps all **369** transport-eligible cases into six data-only public suites of
62/62/62/61/61/61 cases. Every mapped case runs twice through real captured bundled
workers. Expected descriptions, statuses and rejection codes come from the
original literal corpus; versioned diagnostic text is frozen separately. The
remaining **27** cases have raw/configuration shapes rejected before worker
transport and are exercised directly. They are tested cases, not skipped worker
checks or fabricated worker passes.

Integration coverage exercises metadata-only discovery, artifact capture,
loaded identity, raw/provenance preservation, worker cleanup, error
classification and resource failures. A test-only worker bootstrap denies
environment, network, client-file and subprocess access before provider import
and keeps guards active through parsing. These checks verify this provider's
offline behavior; they do not create a sandbox for arbitrary trusted plugins.
Actual attempted commands, outcomes and tested source identities belong in each
delivery report. Complete source/wrapper/installed workflows and group acceptance
remain the separately selected 21.03 and G21.1 work.
