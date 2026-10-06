# Bundled DeepSeek provider: syntax, examples and qualification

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
independent of this public runtime. Task **21.03** supplies the documented
examples and source, fresh-wrapper and installed-wheel authoring/inspection
qualification described below.
The [G21.1 group acceptance crosswalk](PROVIDER-DEEPSEEK-ACCEPTANCE.md) maps
these members to maintained checks, launch evidence and the separate supplied-root
generated-view check. Five-provider integration and platform/release work retain
their separate acceptance criteria; this guide does not transition task state.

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
documents the reserved scalar forms. Bare `0` is a JSON scalar and fails with
`deepseek.object_required`; `{"model":"0"}` supplies a model string and is valid
with `deepseek.unknown_model` under the default policy.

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

## Documented examples

The maintained scenario runs all **35** rows below through strict and non-strict
standalone description, required task authoring, raw inspection and explicitly
resolved inspection in every launch mode. The first six are the plugin's exact
exported examples. Under the default policy, eleven are accepted and twenty-four
are rejected. Complete expected descriptions and diagnostics come from the
independent frozen contract and literal corpus.

| Example ID | Exact raw specification | Default-policy outcome |
| --- | --- | --- |
| bare | `deepseek-flash` | Valid; no warnings; thinking and effort remain omitted. |
| thinking | `{"model":"deepseek-v4-pro","thinking":{"type":"enabled"},"reasoning_effort":"high"}` | Valid; no warnings; both controls remain explicitly requested. |
| disabled | `{"model":"deepseek-flash","thinking":{"type":"disabled"}}` | Valid; no warnings; effort stays omitted. |
| aliases | `{"model":"deepseek-v4-flash","reasoning_effort":"medium"}` | Valid; `deepseek.model_alias`, then `deepseek.effort_alias`; both literal spellings remain unchanged. |
| ultra | `{"model":"deepseek-flash","reasoning_effort":"ultra"}` | Valid; `deepseek.effort_alias`, `deepseek.documentation_gap`, then `deepseek.unverified_capabilities`; effort mapping and endpoint support remain unverified. |
| unknown | `deepseek-future-2099` | Valid; `deepseek.unknown_model`; no capability profile is inferred. |
| effort-none | `{"model":"deepseek-flash","reasoning_effort":"none"}` | Valid; no warnings; no thinking object is inserted. |
| disabled-none | `{"model":"deepseek-flash","thinking":{"type":"disabled"},"reasoning_effort":"none"}` | Valid; no warnings; both aligned controls remain explicit. |
| historical | `deepseek-chat` | Valid; `deepseek.historical_alias`, then `deepseek.unknown_model`; current routing remains unverified. |
| unknown-controls | `{"model":"deepseek-future-2099","thinking":{"type":"enabled"},"reasoning_effort":"high"}` | Valid; `deepseek.unknown_model`, then `deepseek.unverified_capabilities`; both control paths remain unverified. |
| vision-alias | `deepseek-v4-flash-vision-exp` | Valid; `deepseek.model_alias`; the selector is retained without resolving its target. |
| invalid-token | `bad!` | Invalid; `deepseek.model_identifier`. |
| duplicate | `{"model":"deepseek-flash","model":"deepseek-v4-pro"}` | Invalid; `deepseek.duplicate_option`; no last-value-wins rule. |
| escaped-duplicate | `{"model":"deepseek-flash","mo\u0064el":"deepseek-v4-pro"}` | Invalid; `deepseek.duplicate_option` after decoding the escaped key. |
| nested-duplicate | `{"model":"deepseek-flash","thinking":{"type":"enabled","type":"disabled"}}` | Invalid; `deepseek.duplicate_option` within thinking. |
| nested-escaped-duplicate | `{"model":"deepseek-flash","thinking":{"type":"enabled","ty\u0070e":"disabled"}}` | Invalid; `deepseek.duplicate_option` after decoding the nested key. |
| conflict-none | `{"model":"deepseek-flash","thinking":{"type":"enabled"},"reasoning_effort":"none"}` | Invalid; `deepseek.conflicting_controls`; enabled and none request contradictory modes. |
| conflict-high | `{"model":"deepseek-flash","thinking":{"type":"disabled"},"reasoning_effort":"high"}` | Invalid; `deepseek.conflicting_controls`; disabled and high request contradictory modes. |
| unknown-conflict | `{"model":"deepseek-future-2099","thinking":{"type":"enabled"},"reasoning_effort":"none"}` | Invalid; `deepseek.conflicting_controls`; unknown names still obey the local intent rule. |
| wrong-thinking | `{"model":"deepseek-flash","thinking":null}` | Invalid; `deepseek.option_type`; thinking must be an object. |
| empty-thinking | `{"model":"deepseek-flash","thinking":{}}` | Invalid; `deepseek.missing_thinking_type`; no implicit type is inserted. |
| missing-type | `{"model":"deepseek-flash","thinking":{"enabled":true}}` | Invalid; `deepseek.unknown_option`; the unrecognized nested key rejects before missing-type validation. |
| thinking-type | `{"model":"deepseek-flash","thinking":{"type":"auto"}}` | Invalid; `deepseek.thinking_value`. |
| wrong-effort | `{"model":"deepseek-flash","reasoning_effort":"automatic"}` | Invalid; `deepseek.effort_value`; unsupported spellings are not corrected. |
| effort-type | `{"model":"deepseek-flash","reasoning_effort":1}` | Invalid; `deepseek.option_type`; effort is a string. |
| unknown-setting | `{"model":"deepseek-flash","reasoning_effrot":"high"}` | Invalid; `deepseek.unknown_option`; the typo is not dropped. |
| excluded | `{"model":"deepseek-flash","surface":"chat-completions"}` | Invalid; `deepseek.unsupported_option`; the selector's fixed surface is not an input field. |
| excluded-reasoning | `{"model":"deepseek-flash","reasoning_content":"text"}` | Invalid; `deepseek.unsupported_option`; message/response content is not a selector control. |
| unknown-thinking | `{"model":"deepseek-flash","thinking":{"type":"enabled","budget_tokens":1024}}` | Invalid; `deepseek.unknown_option`; the nested object is closed. |
| nonfinite | `{"model":"deepseek-flash","reasoning_effort":Infinity}` | Invalid; `deepseek.invalid_json`; nonfinite literals are prohibited. |
| overflow | `{"model":"deepseek-flash","reasoning_effort":1e9999}` | Invalid; `deepseek.invalid_json`; overflowing numeric values are prohibited. |
| scalar | `null` | Invalid; `deepseek.object_required`; reserved JSON scalars are not bare model tokens. |
| array | `["deepseek-flash"]` | Invalid; `deepseek.object_required`. |
| malformed | `{"model":` | Invalid; `deepseek.invalid_json`; malformed JSON cannot fall back to a bare token. |
| trailing-json | `{"model":"deepseek-flash"} {}` | Invalid; `deepseek.invalid_json`; trailing material is not ignored. |

`effort-none` and `disabled-none` are distinct requests even though their supplied
controls agree. For `effort-none`, `requested` has no thinking object,
`omitted` is `["thinking"]`, and `omitted_paths` is `["thinking.type"]`. The
separately sourced contextual defaults remain observations; they do not fill
that omission. Every known profile can report those defaults while preserving
explicitly different controls. Unknown and historical profiles have no
documented defaults.

## Standalone description and exact text

Run from the source root with Python 3.11 or newer. These examples explicitly
disable optional user/project sources for an isolated bundled demonstration:

```sh
PYTHONPATH=src python3 -B -S -m queuetie model --no-project --no-user-config --no-user-directory --no-entry-points describe --provider deepseek --spec deepseek-flash --json
PYTHONPATH=src python3 -B -S -m queuetie model --no-project --no-user-config --no-user-directory --no-entry-points describe --provider deepseek --spec '{"model":"deepseek-v4-flash","reasoning_effort":"medium"}' --strict --json
PYTHONPATH=src python3 -B -S -m queuetie model --no-project --no-user-config --no-user-directory --no-entry-points describe --provider deepseek --spec '{"model":"deepseek-flash","thinking":{"type":"enabled"},"reasoning_effort":"none"}' --strict --json
```

The final command is an intentional invalid-specification example: strict
description exits 2 and returns `model_validation_failed` with the original
provider/spec pair and complete resolution in its error details. It writes one
JSON envelope to stderr and leaves stdout empty. Successful command envelopes
go to stdout with empty stderr. Every envelope has reversible ASCII-safe JSON
escaping and one trailing newline; worker output cannot contaminate those streams.

With an installed console script, the corresponding commands are:

```sh
queuetie model describe --provider deepseek --spec 'deepseek-flash' --strict --json
queuetie model describe --provider deepseek --spec 'deepseek-future-2099' --strict --json
queuetie model describe --provider deepseek --spec 'bad!' --json
# Expected exit 2: strict description rejects the same invalid specification.
queuetie model describe --provider deepseek --spec 'bad!' --strict --json
```

Non-strict description reports invalid syntax as data with exit 0. `--strict`
requires a valid interpretation but permits warnings. Consequently an unknown
name is valid with warnings under the default `unknown_model_policy="warn"`,
including with `--strict`. The explicit `"reject"` policy rejects names absent
from the four exact reviewed model keys, including historical aliases. It still
permits known compatibility aliases and known requests carrying the `ultra`
uncertainty. It does not resolve alias targets or require live capability proof.

To run from an arbitrary CWD, use an absolute source path:
`PYTHONPATH=/absolute/checkout/src python3 -B -m queuetie`. The executable source
wrapper is `/absolute/checkout/queuetie`; it creates a local environment on first
use and reuses it on later calls. After installation the console script loads
the wheel's bundled provider without any source `PYTHONPATH`.

Inline, file and stdin inputs preserve the exact decoded text. This example
retains leading space/CRLF, reversed property order, escaped keys and effort,
and trailing tab/space:

```sh
printf ' \r\n%s\t ' '{"reasoning_effort":"hi\u0067h","thinking":{"ty\u0070e":"enabled"},"mo\u0064el":"deepseek-v4-pro"}' > request.txt
queuetie model describe --provider deepseek --spec-file request.txt --strict --json
queuetie model describe --provider deepseek --spec-file - --strict --json < request.txt
```

The stored `raw_spec` remains the original text, rather than a serialization of
`requested`. Independent workers must return the same complete descriptions,
ordered diagnostics and selected artifact identity. Actual worker PIDs,
invocation IDs and timing observations describe separate executions and need
not stay constant.

Standalone `model describe` without `--root` does not find or initialize a
tracker and does not discover project configuration from CWD. An explicit
`--root /absolute/project` deliberately selects that project's configuration.
The qualification uses unrelated CWDs and separate project roots with spaces
and Unicode, checks the running installation's bundled origin, and proves that
standalone interpretation leaves those locations and private user state unchanged
after wrapper bootstrap.

## Task authoring, inspection and configuration

Use a disposable project for these examples:

```sh
queuetie --root /absolute/project init
queuetie --root /absolute/project add 01.01 --title 'Implement request' \
  --model-provider deepseek --model-spec 'deepseek-flash' --model-validation required --json
queuetie --root /absolute/project status 01.01 --json
queuetie --root /absolute/project status 01.01 --resolve-model --json
```

The same description and diagnostics appear during required authoring and
explicitly resolved inspection. Ordinary raw inspection stays provider-free and
returns the exact stored pair. Descriptions remain derived reports; the tracker
does not save effective settings, replace the raw request or execute a model.

Required authoring rejects invalid examples without changing catalogue, state
or journal bytes. When the native pair is structurally valid, an explicit
`--model-validation skip` can store provider-invalid text such as `bad!`; its
outcome is `unchecked` / `validation_skipped`. Raw inspection still preserves
that text, and later resolved inspection reports its invalid syntax as data.

The provider's only setting belongs in the disposable project's `queuetie.toml`:

```toml
schema = 1
[providers.settings.deepseek]
unknown_model_policy = "reject"
```

The setting defaults to `"warn"` when omitted. Configuration is validated
before the specification. A wrong string such as `"bad"`, a non-string such as
`1`, or an unknown provider setting raises a provider configuration error with
status `plugin_error`, reason `invalid_provider_config` and null description.
These failures are distinct from specification errors, which have status
`invalid`, reason `invalid_model_spec` and null description. Malformed TOML
fails earlier as host `invalid_data`, before plugin interpretation.

The scenario checks description and required edits under each invalid
configuration and verifies that rejected edits do not publish. It separately
checks unknown-name rejection, known models, compatibility aliases and uncertain
known efforts under `"reject"`. Contradictory controls remain invalid under
either policy, including on unknown names. Normal raw status/inventory,
title-only edits, completion and structural/generated checking remain
provider-free when optional provider code or settings are broken. These checks
use disposable trackers; they do not edit the delivered project's tracker.

## Bundled and external selection

`queuetie providers list --provider deepseek --json` returns the actual candidate
IDs. The running installation's bundled directory always participates in
discovery, independently of CWD, project root and optional provider directories.
An external copy of `deepseek.py`, its declaration and its three data files does
not inherit installation trust or displace an eligible bundled candidate.

Selection and authorization are separate. In project configuration an explicit
binding has this shape:

```toml
[providers.bindings]
deepseek = "file:<64 lowercase hex digits from the actual candidate ID>"
```

This placeholder explains the field, not a usable ID. Copy the full candidate ID
from the real inventory. A bound untrusted external candidate returns
`unvalidated` / `provider_untrusted`, starts no worker, and causes required
authoring to reject without publication.

Review the chosen external candidate with
`providers show deepseek --candidate ID --review --json`. After reviewing its
source and declared resources, authorize only that artifact with
`providers approve deepseek --candidate ID --fingerprint SHA256 --json`.
Use the actual candidate and fingerprint returned in that discovery scope.
These commands authorize local interpretation code; they do not grant vendor
account access. See [provider administration](PROVIDER-ADMINISTRATION.md) for the
complete review, approval and revocation workflow.

When both candidates are eligible and trusted, resolution without a binding is
ambiguous. An explicit external binding selects source kind `file` and
`pinned_artifact` authorization. An explicit bundled binding, or an invocation
`--candidate` selecting it, uses source kind `bundled` and `bundled_installation`
authorization. Disabling a bound candidate, changing an approved artifact, or
revoking its pin fails without fallback. Disabled bundled candidates remain
visible in the inventory.

The scenario exercises these transitions through real discovery, metadata
inspection, review, approval, binding, disabling, artifact change and revocation.
Provenance connects the selected candidate, all five captured files with exact
sizes/digests, artifact and configuration fingerprints, authorization, runtime
API/plugin/schema identity, actual worker PID and cleanup. The shared
[registry](PROVIDER-REGISTRY.md), [configuration](PROVIDER-CONFIGURATION.md) and
[trust](PROVIDER-TRUST.md) rules apply without a DeepSeek-specific resolver path.

## Reproduce the qualification

Use Python 3.11 or newer, POSIX process support, Git and Bash. Wrapper/wheel
checks need the locally available build tools in `requirements-dev.txt` and
must run without `-S`, which hides those tools. Use a credential-free environment
and private HOME/XDG/TMPDIR locations. Trust validation rejects unsafe writable
ancestors; prepare safe temporary directories rather than weakening that check.

Run from the delivered source root with new evidence destinations:

```sh
python3 -B scripts/verify_deepseek_provider.py --output /tmp/qt-deepseek-evidence
python3 -B scripts/test.py --pattern 'test_deepseek*.py' --json-report /tmp/qt-deepseek-tests.json
# Focused reference, runtime and captured-worker checks use only the standard library.
python3 -B -S scripts/test.py --pattern test_deepseek_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_deepseek_provider*.py'
```

The verifier refuses to overwrite an existing evidence directory. Its default
`--mode all` runs all three launch modes; `--mode source`, `--mode wrapper` and
`--mode wheel` select diagnostic subsets. Each mode's evidence applies only to
the mode actually run.

| Mode | Launch and installation boundary |
| --- | --- |
| source | Copied source tree, selected Python and an explicit source path. |
| wrapper | Copied executable wrapper with no pre-existing `.venv`, offline bootstrap, complete scenario and verified reuse. |
| wheel | Verified sdist, wheel built from its extraction, new virtual environment, installation with `--no-index --no-deps`, and console-script execution outside the checkout without source `PYTHONPATH`. |

Every mode runs the documented valid/invalid examples through strict and
non-strict standalone description, required authoring, raw inspection and
resolved inspection. It also runs exact inline/file/stdin preservation,
configuration failures, selection/authorization transitions, provider-free
ordinary commands, the direct provider corpus and all public worker suites.

The complete direct corpus has **396** independent literal cases: **143**
accepted and **253** rejected. Its expectations retain every returned description
value and ordered diagnostic code. The closed description schema and relational
validator check exact raw/presence/default/capability relationships. Public result
types and all returned JSON values are checked without fetching schemas or
deriving expected results from the runtime parser under test.

The [conformance index](../tests/fixtures/provider_deepseek/conformance-index.json)
maps **369** transport-eligible cases into six public suites of
62/62/62/61/61/61 cases. Each runs twice through captured bundled workers, giving
**738 fresh worker attempts per launch mode**. The remaining **27** corpus
cases have invalid raw values or configuration roots rejected before transport;
they are exercised directly. They are not skipped tests or worker passes.
Versioned diagnostic messages remain separately frozen, and conformance digests
are checked against full expected wire values.

The separate package-data smoke remains available:

```sh
python3 -B scripts/test.py --pattern test_deepseek_packaging.py
```

It builds an sdist and then a wheel from that extraction, installs offline,
compares all five provider files against the source bytes, and interprets through
the installed API and a real worker from an unrelated directory. The integrated
qualification additionally binds every launch to its package origin and complete
provider inventory, including the declaration and all three JSON resources.

Evidence records exact setup and CLI argv, working directories, exits,
stdout/stderr, source and artifact fingerprints, full JSON results, corpus
outcomes and process guard receipts. Failure reports retain partial observations.
Successful qualification requires the complete expected command/case inventory;
the reviewer checks persisted receipts against their independent expectations,
not only self-reported success booleans. Record actual attempts and successful
reruns chronologically in the delivery report. Unavailable verification remains
explicitly unverified under the managing request's policy.

## Offline scope and completion boundary

The harness uses an allowlisted credential-free environment with disposable
HOME/configuration/state. Positive-controlled audit hooks deny host network
operations during the CLI scenario. A test-only worker bootstrap denies
environment reads, network, undeclared file access and subprocesses before the
actual provider import and keeps these guards active through parsing. Provider
source and packaged data are not modified to satisfy the guards. The wrapper's
isolated bootstrap is separately checked for offline installation and environment
reuse; Python's isolated startup does not load the scenario's audit-hook module.
No optional vendor SDK or DeepSeek client is required in the fresh wrapper or
wheel environment.

These checks establish the local selector, captured-capability interpretation,
error handling, package contents and workflows in the environment actually
exercised. They do not establish a security sandbox, account access, live service
availability, model execution, effective defaults, alias routing or unexecuted
platform behavior. The captured `ultra` and historical-routing uncertainties
remain visible interpretation results, not omitted local tests.

Task **21.03** does not close **G21.1** or impose its separate supplied-root
generated-view gate; the [acceptance crosswalk](PROVIDER-DEEPSEEK-ACCEPTANCE.md)
documents that gate's evidence and reproduction. Other provider sequences,
**07.01/G07.1**, integration and
platform/release work retain their own requirements. The managing daemon owns
tracker transitions; the qualification script does not complete tasks.
