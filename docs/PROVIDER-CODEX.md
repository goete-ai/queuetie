# Bundled offline Codex provider

Task **17.02** implements `queuetie.provider_plugins.codex.plugin` against the
frozen [17.01 grammar](PROVIDER-CODEX-GRAMMAR.md). It is a request interpreter,
not a Codex client: it neither executes a model nor produces a shell command.

## Use

```sh
./queuetie model describe --provider codex --spec 'gpt-5.2-codex' --json
./queuetie model describe --provider codex --strict \
  --spec '{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}' --json
./queuetie providers list --provider codex --json
./queuetie providers show codex --load --json
./queuetie providers check codex \
  --suite tests/fixtures/provider_codex/conformance-1.json --json
```

The existing authoring and resolved-inspection commands can select `codex` in
exactly the same way as other providers. Ordinary structural commands do not
load the plugin. Metadata discovery lists the candidate without importing code
or reading interpretation data. Bundled authorization uses the running
installation; it does not create a user approval record. External lookalikes
remain subject to the unchanged explicit selection and trust policy.

`--strict` tests validation success, not certainty of every model capability.
Unknown identifiers are valid with a warning under the default `warn` policy.
To reject unknown exact identities, explicitly configure:

```toml
[providers.settings.codex]
unknown_model_policy = "reject"
```

The only accepted provider configuration field is `unknown_model_policy` with
values `warn` or `reject`. Unknown fields, wrong types and invalid values produce
`InvalidProviderConfigError`, not an invalid-specification result. Configuration
is supplied by the host; this plugin does not read a config file itself.

## Stable implementation surface

The supported export is `plugin`; API version is **1**, implementation version
is **1.0.0**, grammar version is **1**, and description schema is
**`queuetie.codex.model.v1`**. The export also supplies `syntax_help`, `examples`,
`configuration_schema`, `grammar_version` and `capability_revision`. The
configuration-schema property returns a detached JSON object. These descriptive
attributes do not add methods or requirements to the shared Provider API.
The queuetie distribution version remains **0.20.1**.

Parsing validates the explicit configuration, checks the native raw boundary,
then parses the bare token or strict JSON object once. It rejects duplicate
keys, unknown controls, invalid types, malformed/non-finite JSON, prohibited
Unicode, and bounds violations. It preserves the complete original raw text.
No syntax normalization is written back to task storage. Requested controls,
omissions and separately documented defaults are different fields; omission
never becomes an effective runtime default. Known unsupported combinations
are rejected rather than silently downgraded. Unknown or incompletely reviewed
capabilities are identified in deterministic warning order, without prefix or
substring inference.

Expected bad specifications use `InvalidModelSpecError` with static structured
`codex.*` diagnostics. Expected bad configuration uses
`InvalidProviderConfigError`. The host prepends its existing typed summary
(`invalid_model_spec` or `invalid_provider_config`) to those diagnostic records.
The provider never echoes arbitrary input/configuration in diagnostic messages.
Unexpected implementation or package-data errors remain plugin failures.

## Captured, bounded package data

`codex_data/capabilities.json`, `description-schema.json` and `sources.json` are
byte-identical copies of the reviewed fixture records (17.01, refreshed by 34.01). `codex.provider.json` declares
all three as artifact dependencies, so authorization, provenance and final
publication/reuse checks include their identities. All are included in both
sdist and wheel packaging. They are not discovered as independent providers.

The implementation pins capability revision `codex-capabilities-2026-10-17.1`
(table schema 2) and its complete SHA-256 digest. Each row separates API
`reasoning.effort` evidence, Codex client evidence and documented Codex
incompatibilities; the plugin applies the row's derived supported/unsupported
lists, so an API-only list never rejects a client-level setting such as `ultra`
(see the [grammar contract](PROVIDER-CODEX-GRAMMAR.md#codex-client-settings-versus-api-reasoning-effort)).
Load also rejects a table whose derived lists overlap. The table is limited to 65,536 bytes, loaded
once per worker and deeply frozen. Data comes through the module loader: inside
authorized workers it is the captured byte map, not a fresh original-path read.
Missing, omitted, corrupt or changed data fails closed. No fallback to an
undeclared filesystem resource, client installation or network exists.

An intentional capability update requires a new reviewed table/source record,
revision/digest update and reviewed fixtures. Task 34.01 is the first such
update. The source review is dated,
not live service validation; this implementation does not refresh its claims.

## Offline and test boundaries

Runtime imports are Python standard library plus the queuetie SDK. No vendor
SDK, executable, API key, account, local `.codex` configuration, environment model
default, shell command, authentication setting or network request is consulted.
The host's existing worker isolation, cancellation and deadline behavior is
unchanged. This plugin introduces neither caching of requests nor scheduling
policy. The immutable table is knowledge, not a persistent result cache.

Run the direct and real-worker suites from a source checkout:

```sh
python3 -B scripts/test.py --pattern 'test_codex_provider*.py'
```

All 250 fixtures run against the actual SDK implementation. The 235
cases admitted by the native request/configuration transport also run twice
through public conformance in fresh workers; 15 direct-only boundary guards
are explicitly mapped, not silently omitted. Repeated results include exact
identity, description and diagnostic expectations. Independent test-only worker
guards positively test environment, network, file and process blocking, then
observe provider import and parsing. These finite audit checks are not a proof
that arbitrary third-party Python code is sandboxed.

The distribution regression also checks declared bytes in the sdist-built wheel
and performs actual installed-worker description outside source `PYTHONPATH`.
Task **17.03** adds the [executable examples and installation workflow](PROVIDER-CODEX-WORKFLOWS.md),
including the full corpus under source, fresh/reused wrapper and isolated wheel,
strict errors, exact raw requests, configuration and external binding/trust paths.
Reproduce with `python3 -B scripts/verify_codex_provider.py --output /tmp/qt-codex-evidence`.
**G17.1** records [Codex acceptance](PROVIDER-CODEX-ACCEPTANCE.md), its maintained
regression owners and execution evidence. Unexecuted platform gates and the other
provider sequences remain separate; acceptance does not imply live service access.
