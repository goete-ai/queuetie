# Claude grammar contract fixtures (18.01)

Normative specification: [PROVIDER-CLAUDE-GRAMMAR.md](../../../docs/PROVIDER-CLAUDE-GRAMMAR.md).
These are **request interpretation** fixtures, not service acceptance results or a
Claude Code execution configuration. No model or account was queried.

`contract.json` freezes the plugin-owned v1 grammar, limits, configuration, stable
codes and task boundaries. `sources.json` records the 2026-09-29 primary-source
review, URLs/redirect, sections and limitations, without inventing an upstream
revision. `capabilities.json` contains 19 exact reviewed identities and distinguishes
unknown capabilities (`null`) from a reviewed unsupported control (`[]`). Symbolic
identities never receive an inferred target or capability table.

`description-schema.json` versions the closed JSON description shape as
`queuetie.claude.model.v1`. Its JSON Schema checks are supplemented by exact raw,
UTF-8, presence, ordered partition, evidence and known-combination checks in the
reference. `cases.json` contains 366 independently authored cases: 131 accepted
and 235 rejected. Each positive expectation is a complete description plus ordered
warning codes; each negative expectation states the error kind and code. Expected
values were authored separately from the reference interpreter, not captured from
its output. Case source IDs connect provider-specific assertions to reviewed
primary documentation; purely local syntax cases may have no source IDs.

`native_input_valid` indicates whether the raw input can pass Queuetie's native
opaque-string boundary. False cases still qualify direct interpreter failure
behavior but must not be described as worker-dispatched inputs. True does not mean
a valid Claude request. Preserve raw strings, including invalid JSON and decoded
Unicode; do not reserialize them before interpretation. Nulls, booleans and other
nonstring inputs intentionally test direct boundary failures.

Run from the source root:

```sh
python -B scripts/test.py --pattern test_claude_grammar_contract.py
```

`tests/claude_grammar_contract.py` is a test-only executable specification with no
`plugin` export. `tests/test_claude_grammar_contract.py` replays all cases, independently
checks required boundary classes and schema failures, verifies host structural and
SDK-result compatibility, and guards interpretation against settings/environment,
file, network and process access. Subtests are corpus entries, not extra unittest
case counts. No production plugin, installed discovery, wrapper model command,
Claude client or live service success is asserted here. Tasks 18.02 and 18.03 own
those implementation/qualification layers; they should consume this same corpus.

Updating this bounded evidence requires a new capability revision, dated source
review, revised full expectations and rerun checks. Adding another model by prefix,
clamping effort, filling omitted fields or erasing warnings is not an evidence update.
