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

**13.02 integration:** `tests/test_model_override_storage.py` applies all 88 raw
cases to the real native parser/serializer. It lexically escapes only literal
angle brackets when embedding JSON in a comment, retaining duplicate keys and
malformed source JSON. Unsafe literal comment boundaries are tested separately.
The production tests cover source spans, fences, CRLF, modes, repeated parse/write
cycles and rejection without publication. The shared storage scenario runs via
source, fresh wrapper and the installed sdist-built wheel. Task 13.03 owns new
model CLI/input authoring; 13.06 owns production joint-unit/planning behavior.
