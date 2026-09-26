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

Task 17.02 must consume the same raw corpus with its real SDK implementation and
worker, without importing the reference. Task 17.03 owns actual public source,
wrapper and installed-wheel Codex examples. Known identity does not establish
all capabilities; aliases are not resolved to snapshots, and unverified options
produce warnings rather than fabricated capability claims. No test is a live
model request or an account-access assertion.

The authoring record in `verification/task-17.01/prepare_fixtures.py` deliberately
does not import the reference checker. The reviewed files here remain the
maintained contract inputs; any capability refresh requires new reviewed sources
and a new local table revision, not automated network lookup during parsing.
