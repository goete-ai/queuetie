# Bundled Grok provider

Task **19.02** supplies `src/queuetie/provider_plugins/grok.py`, exporting
`plugin` through the [public provider API](PROVIDER-API.md). Normal bundled
discovery selects the installation-owned provider and the existing worker
loads its captured artifact. No provider-specific branch is added to the core.
The implementation version is **1.0.0**, API and grammar versions are **1**,
and the description identity is **`queuetie.grok.model.v1`**.

The [19.01 grammar](PROVIDER-GROK-GRAMMAR.md), its independently authored corpus,
and the reviewed capability data define the contract. This implementation guide
covers offline parsing, descriptions, packaging and worker checks. **19.03** adds
[documented examples and source/wrapper/installed workflows](PROVIDER-GROK-WORKFLOWS.md).
The [G19.1 group acceptance crosswalk](PROVIDER-GROK-ACCEPTANCE.md) maps all three
members to their checks and the separate supplied-root `check --generated`.
The managing daemon owns task and gate state; this guide is not a completion ledger.

## Requests and exact preservation

Use a bare ASCII model token or a strict JSON object with required `model`:

```text
grok-4.7
{"model":"grok-4.7","surface":"responses","reasoning_effort":"high"}
{"model":"grok-4.20-multi-agent","surface":"responses","reasoning_effort":"low"}
{"model":"grok-future-2099","surface":"responses","max_output_tokens":512}
```

The last request has an unknown name under the captured review. The default
policy accepts its syntax with unknown-model and unverified-capability warnings.
That is not a claim that the name exists at the service.

The optional keys are `surface`, `reasoning_effort`, `max_output_tokens` and
`max_tokens`. Supplying any control requires an explicit `surface`:
`max_output_tokens` requires `responses`, while `max_tokens` requires
`chat-completions`. Token counts must be integer JSON lexemes in the local
range 1–2147483647; these limits are not a model's token allowance. Neither a
transport nor an effort value is inferred from omissions or client defaults.

All raw text survives unchanged, including outer whitespace, JSON escapes and
property order. `requested` holds only decoded supplied fields; `omitted` holds
the ordered complement. Separately sourced `documented_defaults` never adds a
requested setting. `documented_options` and `unverified_options` partition the
supplied optional fields. Service, effective-default and alias verification
flags remain literal false.

The grammar bounds input to 16384 UTF-8 bytes, model tokens to 256 ASCII bytes,
and JSON containers to depth 16. It rejects malformed/nonfinite JSON, duplicate
decoded keys at every depth, unlisted fields, wrong exact types and unsupported
known combinations. Boolean, float, exponent and string values cannot become
integer token counts. Overlong integers reject without depending on Python's
ambient integer-digit setting. Interpretation performs one structured JSON
decode; it does not run a separate validation parse.

These requests are intentionally invalid:

```text
{"model":"grok-4.5","surface":"responses","reasoning_effort":"xhigh"}
{"model":"grok-4.20-multi-agent","surface":"chat-completions"}
{"model":"grok-4.7","reasoning_effort":"high"}
{"model":"grok-4.7","surface":"responses","max_tokens":512}
```

Known effort restrictions apply even on an unverified surface. Grok 4.5 `xhigh`
is rejected instead of described as an honored `high` request. The multi-agent
row records effort semantics as `agent-count`; it is not assigned reasoning-depth
semantics. These rules come from the dated local contract, not live service calls.

## Configuration, warnings and failures

`unknown_model_policy` is the sole declared provider setting: `warn` by default,
or `reject`. The keyword-only `config` mapping is explicit and is checked before
the raw specification. Unknown keys and wrong types/values raise
`InvalidProviderConfigError`; model grammar and known-capability failures raise
`InvalidModelSpecError`. Unexpected programming/import/resource failures retain
their separate plugin-error outcome. No failed request returns a partial description.

Known redirect names remain symbolic under either policy. `reject` checks exact
name membership; it does not promise verified transport support or resolve an
alias. Unknown well-formed names never inherit capabilities from a similar
prefix, date, suffix or case variant. Optional fields remain unchanged or the
entire request is rejected.

Successful warnings have ordered stable `grok.*` codes: unknown or symbolic
model first, then unverified supplied capabilities. Diagnostics carry nonempty
static text and proper severity, without reflecting rejected input values or
inventing source offsets. Public metadata includes `syntax_help`, six accepted
`examples`, and a fresh JSON `configuration_schema`. Results and configuration
schemas are detached across calls; recursively frozen knowledge cannot be
mutated through a returned description.

## Revisioned package resources

`grok_data/` contains exact copies of the predecessor's `capabilities.json`,
`description-schema.json` and `sources.json`. The seven-name table is revision
**`grok-capabilities-2026-10-04.1`**, a bounded local documentation review rather
than a vendor release or complete model catalogue. The grammar guide and
packaged source records retain its uncertainties and source URLs.

`grok.provider.json` declares all three resources so capture, authorization and
execution bind to the same bytes. The module loader reads the capability table,
checks its 65536-byte bound, exact SHA-256 and revision, and recursively freezes
it. Corrupt, missing or undeclared table bytes are plugin defects; the captured
worker cannot fall back to uncaptured installation or client files. The sdist
manifest and unconditional wheel package-data rules include all resources.

## Reproduction

From the source root with Python 3.11 or newer:

```sh
PYTHONPATH=src python3 -B -S -m queuetie model describe --provider grok --spec 'grok-4.7' --json
PYTHONPATH=src python3 -B -S -m queuetie model describe --provider grok --spec '{"model":"grok-4.7","surface":"responses","reasoning_effort":"high"}' --json
python3 -B -S scripts/test.py --pattern test_grok_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_grok_provider*.py'
```

For the complete describe/author/inspect scenario, including a fresh wrapper
and an isolated wheel built from a verified sdist, use a new output directory:

```sh
python3 -B scripts/verify_grok_provider.py --output /tmp/queuetie-grok-evidence
python3 -B scripts/test.py --pattern 'test_grok*.py' --json-report /tmp/queuetie-grok-tests.json
```

These installation checks need the local development build tools and must not
use `-S`, which hides those tools. The [workflow guide](PROVIDER-GROK-WORKFLOWS.md)
documents exact valid/invalid examples, strict versus unknown-name policy,
source/installed commands, external selection and evidence requirements.

The direct suite replays all **276** independent fixtures: 70 positive and 206
negative. Four data-only [public conformance](PROVIDER-CONFORMANCE.md) suites
cover all **253** worker-eligible cases, each twice in fresh workers. The
[index](../tests/fixtures/provider_grok/conformance-index.json) maps them to the
original corpus and identifies **23** direct-only cases. Their raw inputs or
configuration shapes are rejected by the host transport before a worker can
receive them; every one is exercised directly. They are not skipped tests.
Descriptions and codes come from the original literal expectations; diagnostic
messages are separately frozen in `diagnostics-v1.json`.

Run an individual public conformance suite with:

```sh
PYTHONPATH=src python3 -B -S -m queuetie providers --no-project --no-user-config --no-user-directory --no-entry-points check grok --suite tests/fixtures/provider_grok/conformance-1.json --timeout 120 --json
```

The packaging test uses locally available `requirements-dev.txt` build tools
to build an sdist and its wheel offline, compare resource bytes, and load the
plugin from that wheel with site packages disabled:

```sh
python3 -B scripts/test.py --pattern test_grok_packaging.py
```

Integration tests check metadata-only discovery, declared artifact contents,
actual worker PID and cleanup, exact raw text and bundled provenance, distinct
specification/configuration/import failures, and damaged resource handling.
Test-only worker guards have active denial controls for environment reads,
network activity, client-file access and subprocess execution during provider
import and parsing. Synthetic poisoned client settings do not affect results.
These finite checks support offline behavior; they are not a security sandbox
or proof of live model execution, account access or service availability.
