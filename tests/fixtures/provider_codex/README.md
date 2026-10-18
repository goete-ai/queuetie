# Task 17.01: reusable Codex grammar fixtures

These are **specification fixtures**, not a bundled implementation, account
qualification or service support guarantee. See
[the normative contract](../../../docs/PROVIDER-CODEX-GRAMMAR.md).

- `contract.json`: grammar/API/schema identities, option vocabulary, limits,
  provider configuration and diagnostic codes.
- `sources.json`: primary-source review retrieved 2026-09-26 UTC, requested and
  resolved URLs, section and revision limitations. No unavailable revision or
  source-byte hash is invented.
- `capabilities.json`: bounded exact-key knowledge. Null is unknown, never a
  wildcard or false claim. The local revision is not an upstream service version.
- `description-schema.json`: closed draft-2020-12 description schema. Byte limits,
  raw preservation and cross-field invariants also require semantic checks.
- `cases.json`: independently authored expectations, including raw malformed JSON
  and duplicate keys. Do not preparse, trim, normalize, repair or translate a
  `raw_spec` before testing it. `expected.description` is complete for positives;
  diagnostic codes are ordered, while human message wording is not pinned.
  Negative expectations distinguish `model_spec` from `provider_config` errors.

`native_input_valid` means only that the raw specification satisfies the existing
native pair boundary. Direct guard cases (wrong raw types, forbidden codepoints,
blank/oversized text) stay in this corpus but cannot be sent through the public
host expecting a plugin diagnostic. Likewise, invalid non-mapping configuration
is tested directly, not passed off as valid host configuration.

`tests/codex_grammar_contract.py` is an independent test-only reference, following
the earlier model-override contract pattern. It does not export a `plugin` object,
read Codex state or change scheduling. `tests/test_codex_grammar_contract.py`
checks every fixture, independent boundary/negative controls, provenance,
description invariants and compatibility with the **existing** host result
boundary. It uses only Python's standard library plus the local queuetie SDK.
The small schema checker explicitly supports only this schema's vocabulary, not
arbitrary JSON Schema; unsupported validation keywords fail closed.

Task 17.02 consumes the same raw corpus with its real SDK implementation and
workers, without importing the reference. Task 17.03 owns actual public source,
wrapper and installed-wheel Codex examples. Known identity does not establish
all capabilities; aliases are not resolved to snapshots, and unverified options
produce warnings rather than fabricated capability claims. No test is a live
model request or an account-access assertion.

The authoring record in `verification/task-17.01/prepare_fixtures.py` deliberately
does not import the reference checker. The reviewed files here remain the
maintained contract inputs; any capability refresh requires new reviewed sources
and a new local table revision, not automated network lookup during parsing.


## Production conformance (17.02)

The original `contract.json`, `capabilities.json`, `description-schema.json`,
`sources.json` and `cases.json` are unchanged. The production provider uses its
own code and byte-identical packaged data, never the test-only reference.

`diagnostics-v1.json` independently records the static implementation messages.
`conformance-1.json` through `conformance-4.json` adapt 235 worker-eligible cases
to the existing public conformance schema (59, 59, 59 and 58 cases). The
`conformance-index.json` maps every original fixture to a public case or one of
15 direct-only raw/config guards. The host prepends its typed exception summary
to provider-specific error diagnostics; the public expectations retain both.
Descriptions and raw specifications remain the frozen 17.01 expectations.

`test_codex_provider.py` runs all 250 corpus cases directly against the SDK
export. `test_codex_provider_integration.py` runs every worker-eligible case
twice in fresh captured workers, including exact diagnostic, identity and
repeated-result comparisons. Test-only positive controls exercise environment,
network, file and process guards during actual provider import and parsing.
These finite checks are not an OS sandbox or a proof of purity for arbitrary code.
The conformance files can also be passed to `queuetie providers check codex --suite`.


## Capability evidence refresh (34.01)

Revision `codex-capabilities-2026-10-17.1` (table schema 2) replaces the
2026-09-26 table, which had treated API model effort lists as the complete Codex
contract and so rejected supported requests such as Astra with `ultra`. Each row
now separates `api_effort_values`, `codex_effort_values` and documented
`codex_unsupported_effort_values`, with derived `supported_effort_values` and
`unsupported_effort_values`. The reference derives outcomes from the layers and
the tests compare that derivation with the shipped lists.

`sources.json` is re-retrieved on 2026-10-17 and adds Codex reasoning guidance,
the API reasoning guide, the GPT-6.1 Sol model page, an official Astra/Sol Ultra
example and one `client-catalogue` record: the catalogue bundled with Codex CLI
0.163.0, inspected once during review (`codex debug models --bundled`). Its record
names the release and observed output digest; it is never a runtime input.

In `cases.json`, nine former `*-reject-ultra`/`*-reject-future_effort` cases are
re-expressed (Astra/Sol 6 `ultra` documented; API-only rows and new tokens
unverified; Luna `ultra` still rejected), every positive description carries the
new revision, and twelve cases cover `gpt-6.1-sol` and Astra `ultra` under the
reject policy and with an unverified summary. Existing case IDs keep their
`fixture-NNN` public IDs and suites; the public suites were regenerated with the
unchanged 17.02 adaptation. The local, undistributed authoring record is
`verification/task-34.01/refresh_capabilities.py`.
