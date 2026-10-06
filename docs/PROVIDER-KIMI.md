# Bundled Kimi provider

Task **20.02** implements [`provider_plugins/kimi.py`](../src/queuetie/provider_plugins/kimi.py)
using the public [provider API](PROVIDER-API.md), ordinary bundled discovery,
artifact capture and isolated workers. It interprets requests offline; it is not
a model runner, an HTTP-body adapter or a Kimi client. No vendor SDK, executable,
API key, account configuration, network catalogue or implicit model default is
required or consulted.

The [20.01 grammar and capability review](PROVIDER-KIMI-GRAMMAR.md) remains
normative. Its literal cases and test-only interpreter remain independent of the
runtime plugin. The [20.03 workflow guide](PROVIDER-KIMI-WORKFLOWS.md) supplies
documented valid/invalid examples and reproducible source/fresh-wrapper/installed
authoring and inspection qualification. **G20.1**, other providers and
platform/release gates remain separate work; this document does not transition
the tracker.

## Identity and explicit configuration

| Identity | Value |
| --- | --- |
| Export | `plugin`, an already-constructed `KimiProvider` |
| Provider ID | `kimi` |
| Public API | `1` |
| Implementation | `1.0.0` |
| Grammar | `1` |
| Description | `queuetie.kimi.model.v1` |
| Captured capabilities | `kimi-capabilities-2026-10-05.1` |

The sole setting is `unknown_model_policy`: exact string `warn` (also the omitted
default) or `reject`. The plugin publishes a fresh `configuration_schema`,
`syntax_help` and executable `examples`. Configuration must be an explicit
mapping, may contain no other keys, and is checked before the specification.
Neither the mapping nor the stored specification is modified.

```python
from queuetie.provider_plugins.kimi import plugin

result = plugin.parse_model_spec(
    '{"model":"kimi-k3","surface":"chat-completions","reasoning_effort":"max"}',
    config={"unknown_model_policy": "reject"},
)
assert result.description["requested"]["reasoning_effort"] == "max"
assert result.description["capability_check"]["service_verified"] is False
```

Direct import is for already-trusted application/author code. Ordinary CLI
resolution uses the normal captured worker, not a core Kimi-specific branch.

## Supported syntax

Use a bare case-sensitive model token or a strict JSON object with required
`model`. Tokens match `[A-Za-z0-9][A-Za-z0-9._-]*`, with a 256-ASCII-byte maximum.
The grammar accepts these optional fields:

| Field | Exact values | Presence and capability rules |
| --- | --- | --- |
| `surface` | `chat-completions`, `responses`, `messages`, `code-chat-completions`, `code-messages` | Required when effort or thinking is supplied; never inferred from the model name. |
| `reasoning_effort` | `low`, `high`, `max` | Local lexical vocabulary; the exact model and explicit surface determine reviewed support. |
| `thinking.type` | `enabled`, `disabled` | Optional member of a nonempty `thinking` object; distinct from reasoning effort and retained history. |
| `thinking.keep` | JSON null or `"all"` | Optional member of the same object; null is an explicit value, not omission or the string `"null"`. |

Unknown fields, duplicate decoded keys at any depth and incorrect exact JSON
types reject the whole specification. The grammar deliberately excludes API
bodies, sampling/token budgets, credentials, endpoints, shell expressions and
vendor-client configuration. Platform and Code surfaces remain distinct. The
[reviewed capability matrix](PROVIDER-KIMI-GRAMMAR.md#reviewed-capability-matrix)
records the exact K3, K2.6 and K2.7 restrictions and unresolved protocol mappings;
the [workflow examples](PROVIDER-KIMI-WORKFLOWS.md#documented-examples) exercise
both accepted intent and strict rejection.

`unknown_model_policy="warn"` preserves a well-formed unreviewed name with
warnings, including under CLI `--strict`. `"reject"` turns that unknown exact
name into a specification error; it does not reject every uncertain capability
or resolve a known symbolic Code selector. Known incompatibilities reject under
both policies.

## Interpretation and failure boundaries

One `parse_model_spec` call validates and describes. Bare tokens do not invoke a
JSON decoder. Structured input invokes it once, with decoded-key duplicate
rejection at every nesting depth, finite-number handling and preflight depth
limits. Raw text is checked for exact type, prohibited Unicode and the 16,384-byte
UTF-8 bound. Only outer ASCII space/tab/CR/LF is ignored for interpretation;
`raw_spec` retains it. Model identifiers use the grammar's bounded ASCII token
language. Unknown keys, wrong types, empty thinking objects and controls without
an explicit surface are rejected without grammar fallback.

The exact model **and** explicit surface choose a reviewed profile. Unknown
identifiers never inherit capabilities from prefixes, case folding or suffixes.
Symbolic Code selectors are never expanded. No omitted surface, effort or
thinking field is inserted into `requested`; `omitted` and `omitted_paths` retain
presence distinctions, including explicit JSON null. Captured defaults are
separate evidence for the explicitly selected reviewed profile, never effective
settings. All three proof flags remain literal false.

Known incompatibilities fail under both policies. Review conflicts, uncertain
combinations and unreviewed controls produce ordered structured warnings and a
precise supplied-path partition in `capability_check`, not silent repairs. The
[grammar review](PROVIDER-KIMI-GRAMMAR.md#deliberate-uncertainty-not-fabricated-service-facts)
explains the partial-thinking, disabled-with-retained-history and Messages
uncertainties. A warning-bearing description is not a service capability proof.

`InvalidModelSpecError` maps to `invalid / invalid_model_spec`;
`InvalidProviderConfigError` maps to `plugin_error / invalid_provider_config`.
Static `kimi.*` messages never echo excluded request values or configuration
values, and do not fabricate raw-spec spans. Unexpected exceptions and damaged
package data remain plugin failures, never invalid-model rejections. Rejected
input has no success description.

## Captured package data

[`kimi.provider.json`](../src/queuetie/provider_plugins/kimi.provider.json)
declares `kimi_data/capabilities.json`, `description-schema.json` and `sources.json`.
These are byte-identical copies of the reviewed 20.01 resources. The package-data
configuration and source-distribution manifest ship all three files along with
the plugin and declaration; helpers/data do not become provider candidates.

The capability table is bounded at 65,536 bytes, pins the revision above, and is
SHA-256 checked before interpretation. The loader recursively freezes the table;
results receive fresh mutable JSON containers without sharing its nested
profiles/defaults. In a worker, loader `get_data` reads only declared captured
bytes. Removing a declaration entry cannot fall back to ambient installation
data. Missing data fails capture; altered data invalidates the artifact and a
fresh import rejects a digest mismatch. There is no data refresh path.

## Source examples

Run from the source root with `PYTHONPATH=src` (or use an installed `queuetie`
entry point). All of these are local interpretation, not inference:

```sh
PYTHONPATH=src python3 -B -S -m queuetie model describe --provider kimi --spec kimi-k3 --json
PYTHONPATH=src python3 -B -S -m queuetie model describe --provider kimi --spec '{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":null}}' --json
PYTHONPATH=src python3 -B -S -m queuetie model describe --provider kimi --spec '{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled"}}' --json
```

The last example retains a partial thinking object and reports conflicting and
unverified capability evidence. A documented incompatibility instead fails with
exit 2 and the normal structured error on stderr:

```sh
PYTHONPATH=src python3 -B -S -m queuetie model describe --provider kimi --spec '{"model":"kimi-k2.6","surface":"chat-completions","reasoning_effort":"max"}' --strict --json
```

## Maintained checks

```sh
python3 -B scripts/verify_kimi_provider.py --output /tmp/qt-kimi-evidence
python3 -B scripts/test.py --pattern 'test_kimi*.py'
# Focused parser and captured-worker checks need only the standard library.
python3 -B -S scripts/test.py --pattern test_kimi_provider.py
python3 -B -S scripts/test.py --pattern test_kimi_provider_integration.py
python3 -B -S scripts/test.py --pattern test_kimi_grammar_contract.py
python3 -B -S scripts/test.py --pattern test_provider_conformance.py
```

The verifier and the full `test_kimi*.py` pattern include real distribution
build/install work and need the locally available tools in `requirements-dev.txt`.
Do not add `-S` to those two commands. The verifier uses a new evidence directory
and defaults to all three launch modes; see the
[reproduction instructions](PROVIDER-KIMI-WORKFLOWS.md#reproduce-the-qualification)
for mode boundaries, receipts and environment preparation.

The runtime unit suite independently replays all **378 literal cases** (115
accepted, 263 rejected), verifies the closed JSON schema plus raw/presence/evidence
relationships, and tests typed SDK results, configuration failures, deterministic
fresh results, byte/depth bounds, immutable knowledge and parse counts. A complete
corpus replay denies environment, file, network and process operations, with
positive controls proving the guards are active.

The public [conformance suites](../tests/fixtures/provider_kimi/conformance-index.json)
retain the literal 20.01 descriptions, statuses, rejection codes and raw inputs,
adding versioned API diagnostic text from `diagnostics-v1.json`. Six data-only
suites contain **355 transport-eligible cases** (60/59/59/59/59/59); every case runs
twice in independently launched, authorized bundled workers. The public
`providers check` CLI also exercises a real suite. The other **23 cases** require
direct parser tests because native raw/configuration transport rejects them
before provider execution. They are tested, not skipped or substituted with
fabricated worker evidence. The index names every mapping and direct-only reason.

Integration tests cover metadata-only discovery, exact artifact capture, loaded
identity, error classification, raw/provenance preservation, silent streams,
cleanup, disabled/unrequested resolution, unknown-name policy, corrupt/missing/
undeclared/symlinked data and untrusted lookalikes. A test-only bootstrap activates
positive-controlled denial of environment, network, client-file and subprocess
access before the captured plugin import and keeps those guards active through
parsing. This instrumentation is evidence about this provider, not a claim that
arbitrary trusted Python is sandboxed. Actual attempt commands, outcomes and
source identities are recorded in the delivery report, not inferred from this
reproduction guide.

## Group acceptance (G20.1)

The [group acceptance crosswalk](PROVIDER-KIMI-ACCEPTANCE.md) maps 20.01–20.03
to their maintained checks, all three launch modes and the separate supplied-root
`check --generated` requirement. Actual outcomes belong in the delivery evidence,
not in a static success claim. The daemon alone performs ledger transitions.
