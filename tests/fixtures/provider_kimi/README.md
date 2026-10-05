# Kimi grammar v1 review and literal corpus

Task 20.01 owns these offline specification fixtures. See the normative
[grammar and review](../../../docs/PROVIDER-KIMI-GRAMMAR.md), the
[test-only interpreter](../../kimi_grammar_contract.py) and the
[contract tests](../../test_kimi_grammar_contract.py).

`contract.json` pins grammar, description, API and capability versions, closed
option vocabularies, limits and every diagnostic code. `sources.json` records
primary documentation URLs, UTC review date, captured observations and explicit
uncertainties; null upstream revisions are intentional, not invented pins.
`capabilities.json` gives an exact-name, exact-product/surface lookup. Profile
null means not established; false means explicitly excluded by dated evidence;
a profile name records surface support with independently bounded controls.
Null control lists mean unverified; empty lists mean documented unsupported.
No live catalogue or prefix/alias-target inference is involved.

`description-schema.json` is closed Draft 2020-12 JSON Schema for
`queuetie.kimi.model.v1`. Structural checks alone do not establish exact raw,
presence/default, capability-partition or review-revision relationships; use the
reference `validate_description` invariants too. It never fetches schema URLs.

`cases.json` is a literal oracle: 378 cases, 115 accepted and 263 rejected.
Every case has `id`, `category`, exact `raw_spec`, explicit `config`,
`native_input_valid`, `accepted`, `source_ids`, `rationale` and `expected`.
Accepted expectations contain a complete `description` and ordered
`diagnostic_codes`; negatives contain `error_kind` and `code`. JSON null is a
real null in requests/config, not an omitted sentinel. JSON-escaped raw strings
can contain the intentionally invalid NUL/surrogate inputs needed for refusal
tests; they are fixture data, not paths or commands. Expectation construction did
not invoke/import the reference interpreter or copy its output.

Core native acceptance and provider-grammar acceptance are intentionally distinct.
A structural native pair can hold a raw string that the plugin must reject.
Warnings in accepted fixtures are unresolved capabilities, not passed service
checks. Sources are attached to vendor claims; project-owned syntax/config rules
do not pretend to have vendor error receipts.

```sh
python3 -B -S scripts/test.py --pattern test_kimi_grammar_contract.py
```

Run from the repository root. The test reader loads fixed fixture data once,
then replays interpretation without credentials, environment reads, files,
subprocesses or networking. There is no runtime plugin export here. Task 20.02
must independently implement the bundled public provider and replay this corpus;
20.03 owns installed workflows. These resources do not close those tasks or G20.1.
