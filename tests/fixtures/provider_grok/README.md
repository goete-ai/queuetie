# Grok grammar contract fixtures (19.01)

See [the normative grammar](../../../docs/PROVIDER-GROK-GRAMMAR.md).
`contract.json` pins the local grammar and ownership, `capabilities.json` pins
bounded model evidence, and `sources.json` records the dated primary-source
review and unresolved facts. `description-schema.json` specifies the versioned,
closed description shape; cross-field and raw-preservation requirements are
additional normative constraints.

`cases.json` is an independently authored literal corpus, not interpreter output:
276 unique cases, 70 accepted and 206 rejected. Every case has `id`, `category`,
`raw_spec`, explicit `config`, `native_input_valid`, `accepted`, `source_ids`,
`rationale` and `expected`. `native_input_valid` concerns only the existing host
record validator; many native-valid strings deliberately fail Grok parsing.
Positive expectations contain the full description and ordered diagnostic codes.
Negative expectations contain `error_kind` (`model_spec` or `provider_config`)
and a namespaced `code`. Cases include invalid non-string raw inputs so the
reference can verify guards even when normal host validation rejects first.
Source IDs explain reviewed facts; local grammar/range choices do not imply
that the vendor implements or rejects those same choices. Unknown and alias
acceptance expressly does not claim current service availability.

Run from the repository root:

```sh
python3 -B -S scripts/test.py --pattern test_grok_grammar_contract.py
```

The test-only interpreter in `tests/grok_grammar_contract.py` is neither a
bundled plugin nor a runtime dependency. The tests replay all raw cases, check
complete expected descriptions, validate the schema and relational invariants,
probe the public SDK boundary and deny ambient I/O. Task 19.02 supplies an
independent [runtime implementation](../../../docs/PROVIDER-GROK.md); its direct
provider tests replay every original case, including host-ineligible raw/config
types. Task 19.03 owns installation workflows. Fixtures alone do not complete a
task or group gate. No vendor libraries, credentials or online tests are
prerequisites for this contract suite.

## Public runtime conformance (19.02)

`diagnostics-v1.json` freezes the implementation's static message text separately
from the grammar's established codes. Four `conformance-*.json` suites adapt the
original literal expectations to the public conformance envelope. They contain
253 cases (64/63/63/63), each run twice in distinct real workers. No production
parser was used to generate expected descriptions, request fields or codes.

`conformance-index.json` maps every public case to its original fixture and
documents the 23 direct-only cases. The public transport requires a native-valid
raw request and a strict JSON configuration object; deliberately invalid inputs
at those boundaries cannot be sent to a worker. They are still tested directly,
not skipped. Integration tests verify complete, duplicate-free mapping and exact
expectations, then replay all four suites through bundled discovery, captured
artifact authorization and the public `check_provider` API.

```sh
python3 -B -S scripts/test.py --pattern 'test_grok_provider*.py'
```

When primary evidence changes, review contradictory/partial facts explicitly,
bump the capability revision, and update relevant expectations with rationale.
Do not regenerate expected descriptions from the implementation being tested,
remove failing negative cases or reinterpret unknowns as proven service facts.
