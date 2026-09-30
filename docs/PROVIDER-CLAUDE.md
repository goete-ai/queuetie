# Bundled Claude provider

Task **18.02** supplies `src/queuetie/provider_plugins/claude.py`, exporting
`plugin` through the [public provider API](PROVIDER-API.md). It uses ordinary
bundled discovery and captured workers, not a special branch in the core or an
external dependency. The implementation version is **1.0.0**, API and grammar
versions are **1**, and the description schema is **`queuetie.claude.model.v1`**.
The normative [18.01 grammar](PROVIDER-CLAUDE-GRAMMAR.md) and its independent
fixtures remain unchanged. Task **18.03** adds the executable
[source, fresh-wrapper and isolated-wheel workflow](PROVIDER-CLAUDE-WORKFLOWS.md),
including documented valid/invalid examples, authoring, inspection, bindings and
complete corpus replay. The [G18.1 acceptance review](PROVIDER-CLAUDE-ACCEPTANCE.md)
collects these member requirements and their independent generated-view check;
this implementation guide does not transition gate or platform/release status.

## Explicit requests, not execution settings

Supply an ASCII model token or a strict JSON object with required `model`, optional
`effort` and optional `thinking`. Examples, from the repository's frozen review:

```text
claude-opus-4-6
default
opusplan
{"model":"claude-opus-4-6","effort":"high","thinking":{"type":"adaptive"}}
{"model":"claude-haiku-4-5-20251001","thinking":{"type":"enabled","budget_tokens":4096}}
```

The complete grammar fixes the accepted tokens, JSON limits and rejection order.
In particular, disabled, adaptive, between-tools, enabled/manual-budget and omitted
thinking are distinct. Manual budgets require an integer JSON lexeme in the local
range 1024–9007199254740991; this upper bound is **not** a model or service maximum.
Every accepted budget remains unverified against execution-time constraints.
Effort is a separate control, not an inferred thinking budget or a universal scale.

The raw string, including escapes, property order and outer whitespace, is returned
unchanged. `requested` contains only supplied values, and `omitted` records absent
controls. `documented_defaults` is separate evidence, never an effective setting.
All alias-resolution, effective-default-resolution and service-verification flags
remain false. `default` is an explicit runtime-default symbol, not a cleared native
override; `opusplan` is a client-mode symbol, not an invented concrete model.

Unknown/duplicate keys, wrong types, malformed/nonfinite JSON and unsupported known
combinations fail with `InvalidModelSpecError` and structured `claude.*` diagnostics.
For example, these are intentionally **invalid** requests:

```text
{"model":"claude-opus-4-6","effort":"xhigh"}
{"model":"claude-opus-4-6","thinking":{"type":"enabled"}}
{"model":"claude-opus-4-6","thinking":{"type":"adaptive","budget_tokens":4096}}
{"model":"claude-opus-5","effort":"max","thinking":{"type":"disabled"}}
```

No request is clamped, substituted, passed through as execution configuration or
silently repaired. Warnings identify symbolic models, unreviewed models,
unverified supplied capabilities and reviewed deprecated thinking modes in that
order. Diagnostics have stable codes, nonempty static messages and no fabricated
source offsets. Configuration and programming/import failures remain distinct
from an invalid model specification and never produce a successful description.

## Declared configuration and evidence

`unknown_model_policy` is the sole provider setting: `warn` by default, or `reject`.
It is passed explicitly as the keyword-only `config` mapping. Unknown keys, wrong
types and other values raise `InvalidProviderConfigError` **before** parsing the
specification. A reviewed symbol is known under `reject` but remains unresolved;
an unreviewed identifier is rejected. The plugin exposes detached JSON
`configuration_schema`, `syntax_help` and accepted `examples` as author metadata.

The `claude_data/` package directory contains exact copies of the predecessor's
`capabilities.json`, `description-schema.json` and `sources.json`. The local review
revision is **`claude-capabilities-2026-09-29.1`**, not an Anthropic release, a live
catalogue or an immutable upstream page revision. Its 19 exact rows are bounded
knowledge, not the complete model universe. No facts are inherited from prefixes,
families, case variants or newly suffixed identifiers. `null` capability knowledge
is different from an explicitly empty supported vocabulary.

`claude.provider.json` declares all three files so authorization fingerprints and
workers bind to the same bytes. The parser loads only the capability table using
the module loader, checks its 65536-byte bound, exact SHA-256 and revision, then
freezes it recursively. Missing, altered or undeclared data fails as a plugin
artifact/import defect; it cannot fall back to live package files or a service.
Wheel package-data and sdist rules include the declaration and resources.

## Running the offline interpreter and its tests

From the source root, using Python 3.11 or newer:

```sh
PYTHONPATH=src python3 -B -m queuetie model describe --provider claude --spec 'default' --json
PYTHONPATH=src python3 -B -m queuetie model describe --provider claude --spec '{"model":"claude-opus-4-6","effort":"high"}' --json
python3 -B -S scripts/test.py --pattern 'test_claude_provider*.py'
python3 -B -S scripts/test.py --pattern test_claude_grammar_contract.py
# Qualification needs local development build tools, never a vendor SDK.
python3 -B scripts/verify_claude_provider.py --output /tmp/queuetie-claude-evidence
python3 -B scripts/test.py --pattern test_claude_cli.py
```

No Claude executable, vendor SDK, account, API key or network access is needed.
The source tests also run with site packages disabled (`-S`). The direct plugin
suite replays all **366** independently authored raw fixtures (131 positive and
235 negative), verifies schema/presence invariants, typed errors, deterministic
outputs, integer/Unicode/depth boundaries and exactly one structured JSON parse.

Six data-only [public conformance](PROVIDER-CONFORMANCE.md) suites cover all **348**
worker-eligible fixtures, each twice in distinct workers. The
[conformance index](../tests/fixtures/provider_claude/conformance-index.json) maps
every case back to its untouched 18.01 input and explains the **18** direct-only
cases: their raw type/content or configuration shape is intentionally rejected
before the host can call a worker. These are covered by direct SDK tests, not
skipped plugin tests. The suite expectations are copied from the independent
corpus, not generated by parsing with the production provider.

Public CLI conformance can also run a suite explicitly:

```sh
PYTHONPATH=src python3 -B -m queuetie providers --no-project --no-user-config --no-user-directory --no-entry-points check claude --suite tests/fixtures/provider_claude/conformance-1.json --timeout 300 --json
```

Integration tests verify metadata-only discovery, exact captured data, real worker
identity/provenance/cleanup, public description and conformance, invalid-spec versus
config/import failure, tampering, cancellation, disabled providers and an untrusted
external lookalike. Positive-controlled worker guards reject environment reads,
network activity, client-file access and subprocess execution during import and
parse; poisoned synthetic settings cannot influence results. Those guards provide
finite test evidence, not a general security sandbox or live-service qualification.
