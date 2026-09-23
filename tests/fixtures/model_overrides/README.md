# Native override contract fixtures — 13.01

This is the reusable corpus for `queuetie.model-override.v1`.
[Format rules](../../../docs/MODEL-OVERRIDES.md) and
[executor rules](../../../docs/MODEL-EXECUTOR-CONTRACT.md) are normative.

`contract.json` is a small machine-readable **contract profile**, not a general
JSON Schema dialect or an additional stored task field. `fixture_schema` versions
the fixture/profile encoding; `contract_id` identifies the normative contract.
It fixes pair keys, provider grammar, decoded UTF-8 byte budget, frozen blank and
rejected codepoint ranges, escaping policy and the delegation/no-inheritance
boundary. The test-only reference reads it; no production parser imports it.

`cases.json` contains 88 golden examples. Each has a unique `id`, coverage
`category`, raw `metadata_json`, and `accepted` boolean. Accepted cases specify
an `inspection` pair/null and, for a present pair, its `spec_utf8_bytes`. Rejected
cases carry `reason` and `field` expectations for the test-only reference. Those
classifications are not additional public CLI error-code promises. Existing
scheduling metadata is supplied for normal cases; deliberate raw JSON-boundary
cases need not reach scheduling validation.

The input is a **string containing the JSON source**, not an already-decoded
object. This preserves duplicate keys, escape spelling and malformed JSON so
future tests cannot accidentally normalize away the very condition they test.
The outer fixture file is always valid JSON. Large boundary strings are stored
literally rather than generated from the tested limit, providing fixed 16,384
and 16,385-byte anchors. Examples use fictional raw model syntax and require no
network, credentials, plugin imports or live vendor model catalogue.

Run `python3 scripts/test.py --pattern test_model_override_contract.py` from the
source root. `tests/model_override_contract.py` is an independent, test-only
reference predicate/serializer/aggregator. The tests also exhaustively exercise
ASCII identifier suffixes, every surrogate, all remaining C0/DEL/C1 controls,
multibyte boundaries, exact preservation, safe single-comment encoding, detached
inspection and joint-unit semantics.

**Hand-off to 13.02:** apply accepted/rejected raw cases to the actual native
catalogue parser and safe source writer, preserving original raw invalid JSON.
Do not substitute this reference for production integration tests. Add realistic
source-span/fence/CRLF/mode/no-write regressions. Task 13.03 adds CLI/input tests;
13.06 adds production joint-unit/planning tests. This contract-only delivery does
not assert that the current 0.20.1 CLI accepts the new field.
