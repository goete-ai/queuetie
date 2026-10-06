# First-party DeepSeek provider group acceptance crosswalk (G21.1)

**G21.1** accepts the **provider-deepseek** group: the reviewed grammar and
fixtures (**21.01**), the bundled offline interpreter (**21.02**), and documented
examples with source/wrapper/installed qualification (**21.03**). This crosswalk
maps those member requirements to maintained checks and the separate supplied-root
generated-view check. It defines acceptance evidence; it does not declare an
execution successful or change task state. Actual commands, outcomes, diagnostics,
limitations and tested source identities belong in the delivery's `notes.md` and
`result.json`. The managing daemon alone performs ledger transitions.

## Member requirements and regression ownership

| Member | Requirement | Concrete evidence and maintained checks |
| --- | --- | --- |
| 21.01 | Retrieve and review official DeepSeek API/model documentation before freezing supported behavior; record observation dates, sources, model/alias rules and cross-field restrictions. | [Normative grammar and captured primary-source review](PROVIDER-DEEPSEEK-GRAMMAR.md), fixture and packaged `sources.json` and `capabilities.json`, and source-attribution assertions in `test_deepseek_grammar_contract.py`. Five records retain verified October 6, 2026 observations; two thinking-guide records retain their explicit unverified status. |
| 21.01 | Define unambiguous bare/structured syntax and a versioned description schema; reject duplicate/unknown fields and wrong types; distinguish omitted controls from explicit defaults. | `tests/fixtures/provider_deepseek/contract.json`, closed `description-schema.json`, all **396** literal cases (**143** accepted, **253** rejected), and the independent test-only interpreter and grammar checks. |
| 21.01 | Cover malformed grammar, unsupported known fields/combinations, duplicates, whitespace/Unicode, aliases, unknown-model policy and future-looking identifiers without asserting unverified service facts. | Complete literal descriptions and typed errors; exact-name and alias tests; UTF-8/depth bounds; reserved JSON roots; escaped nested duplicates; unknown-name policy; and assertions preserving the `ultra`, historical-routing and contradictory-control uncertainties. |
| 21.02 | Ship a functional first-party public-API provider unconditionally, with ID `deepseek`, versions, syntax help, examples and declared configuration. | [Plugin contract](PROVIDER-DEEPSEEK.md), `src/queuetie/provider_plugins/deepseek.py`, its declaration, `test_deepseek_provider.py`, metadata-only bundled discovery and public plugin-contract checks. |
| 21.02 | Parse/validate once; preserve raw text; return deterministic strict JSON and structured warnings; distinguish invalid input from configuration/plugin failures. | Direct complete-corpus replay, parse-count checks, exact public result/error boundaries, immutable knowledge and detached results, ordered diagnostic values, strict configuration and damaged/missing-resource tests. |
| 21.02 | Ship bounded revisioned package data and resolve through bundled discovery and a real captured worker without credentials, network, ambient model defaults, client configuration or vendor software. | Five-file captured artifact (`deepseek.py`, declaration and three JSON resources), `test_deepseek_provider_integration.py`, six public conformance suites, positive-controlled ambient-I/O guards, and explicit standard-library-only checks. |
| 21.03 | Run supported valid/invalid examples through standalone description and task authoring/inspection from source, a fresh wrapper and an isolated installed wheel. | [Documented examples and workflows](PROVIDER-DEEPSEEK.md#documented-examples), all **35** exact examples including the provider's six exported examples, `test_deepseek_cli.py` and `scripts/verify_deepseek_provider.py`. |
| 21.03 | Verify deterministic descriptions, warnings, strict rejection, raw preservation and provenance. | Strict/non-strict example pairs; exact inline/file/stdin bytes; required authoring; rejected-publication preservation; skip/raw/resolved inspection; complete expected JSON, schema, omission/default and supplied-capability partitions. |
| 21.03 | Exercise selected/bundled/external bindings and failure paths. | Metadata inventory, untrusted external copy, explicit bundled binding, artifact review/approval, ambiguous trusted candidates, selected external binding, invocation override, disabled binding, stale resource, restoration and revocation. |
| 21.03 | Exercise malformed configuration and unknown-model policy while preserving uncertainty. | Wrong policy values/types, unknown settings, malformed TOML, `warn`/`reject` exact-name policy, known aliases and `ultra` under reject, historical-name rejection, and distinct configuration/specification errors. |
| 21.03 | Exercise the complete provider corpus, description schema and every returned JSON value. | All **396** cases through the direct probe, repeated to check determinism; **369** transport-eligible cases twice through six public suites (**738** fresh worker attempts per launch mode); full expected wire digests, exact finite JSON types, ordered diagnostics and literal false proof flags. |
| 21.03 | Discover the provider from arbitrary CWD/project roots and ship complete package data without optional vendor software. | Separate roots with spaces/Unicode; copied source; fresh/reused wrapper; isolated wheel built from a verified sdist; source-import exclusion; byte-identical module, declaration, resources and package initializer; optional SDK inventory; `test_deepseek_packaging.py`. |
| G21.1 | Integrate the member evidence and run `queuetie check --generated` on the actual supplied project root. | Focused DeepSeek group tests, persisted source/wrapper/wheel qualification and a separate read-only supplied-root receipt tied to the tested proposed source identity. |

The **27** direct-only cases deliberately violate native raw-request or strict
configuration transport rules. The direct provider checks execute them. They are
not omitted corpus cases, skipped tests or claimed worker passes. The frozen
[conformance index](../tests/fixtures/provider_deepseek/conformance-index.json)
maps **369** eligible cases into suites of **62/62/62/61/61/61** and records the
remaining direct-only cases without changing their expected outcomes.

## Frozen semantics and evidence boundaries

Retain grammar version **1**, public API version **1**, plugin version **1.0.0**,
description discriminator **`queuetie.deepseek.model.v1`**, schema ID
**`urn:queuetie:deepseek:model:v1`** and review revision
**`deepseek-capabilities-2026-10-06.3`**. The revision identifies captured
documentation evidence, not an immutable upstream release or a live model
catalogue. The [packaged source record](../src/queuetie/provider_plugins/deepseek_data/sources.json)
retains its original observation receipts, null upstream revisions and explicit
retrieval limitations. G21.1 reuses that review; it does not relabel historical
retrieval as a new run, refresh capability knowledge or regenerate the oracle.

The reviewed language is limited to model selection and thinking controls for
DeepSeek-hosted Chat Completions. `thinking.type` and `reasoning_effort` are
request controls; `reasoning_content` is message/response data outside this
selector. The grammar does not accept protocol wrappers, endpoints, credentials,
generation budgets or unknown parameter typos. An excluded field or malformed
option rejects the whole request without dropping fields, coercing values,
expanding aliases or reading local client configuration.

Omitted controls remain omitted even when the reviewed profile supplies
separately attributed conditional defaults. Bare and structured forms retain
the exact raw text, property order, escape spelling and outer whitespace.
Known names and compatibility aliases match exact keys. Historical and
future-looking names do not inherit a current profile by spelling or chronology.
`unknown_model_policy="reject"` checks exact reviewed name membership, not live
access or complete capability verification.

The captured endpoint reference documents the lexical controls and compatibility
mappings recorded in the frozen table. The retained `ultra` spelling still has
an unverified guide mapping and endpoint capability; its warnings and
`unverified_options` partition remain visible. Historical `deepseek-chat` and
`deepseek-reasoner` evidence verifies an announcement, not current routing or
actual retirement. Refusing contradictory explicit thinking/effort controls is
a plugin-owned language rule, not a claim about service-side precedence or
server rejection. These scoped uncertainties are interpretation results covered
by runnable local tests, not missing executions of those tests.

The production interpreter is independent of the test-only grammar reference.
Expected descriptions and errors come from previously authored literal fixtures.
Closed JSON Schema validation is supplemented by complete expected-value
comparisons and raw/presence/default/capability invariants. `service_verified`,
`effective_defaults_resolved` and `alias_resolved` remain literal false.

## Integrated execution and failure evidence

Each launch mode runs the same **247 CLI commands**, the complete direct corpus
and all six worker suites. The maintained
[scenario plan](../tests/deepseek_cli_scenario.py) covers standalone description,
authoring, configuration, bindings, corpus and ordinary operations. The checks
cover real worker import and parsing, selected artifact provenance, package
origins and resource digests, read-only behavior and failed-publication
preservation. Positive controls prove that the instrumentation denies the
ambient I/O being checked. Ordinary tracker operations and metadata-only discovery
separately demonstrate that they do not execute optional provider code.

Persisted scenario bytes must validate completely and agree with the launch
summary's digest and counts. The saved setup commands must agree with the
summary and establish the requested mode. Launch validation cross-checks their
outcomes and controls, actual launcher argv, interpreter/prefix and package
origin with the scenario's observed runtime. The installation runner independently
checks fresh and reused wrapper state and the installed wheel's source isolation.
These are consistency checks on retained observations, not authentication of an
arbitrary report or independent re-execution. The standalone verifier
retains evidence from all three modes; source execution or package contents
alone cannot satisfy promised wrapper and installed workflow execution.

The scenario reviewer derives expected command kinds and exits from the
independent scenario contract. Strict invalid descriptions and rejected required
edits exit 2 with the prescribed error envelope. Non-strict invalid descriptions
exit 0 while retaining the invalid resolution. Tests mutate records from real
execution to reject missing/duplicate commands, wrong semantic values, counts,
exits, identities and missing/inactive controls. Real wrapper and wheel launcher
regressions supplement the source scenario; receipt mutations cannot turn a
source execution into either installed-mode claim. Expected refusals and positive
control denials are successful negative checks when their exact contract is met;
unexpected assertion, setup or process failures still require diagnosis.

Use focused evidence at its actual source identity and scope. Changes affecting
implementation or evidence validation require fresh applicable execution;
historical results cannot be relabelled as new runs. The gate does not import
whole-product, other-provider or later release suites as new acceptance criteria.

## Reproduction

Use Python 3.11+, POSIX process support, Bash, Git and the locally available build
tools in `requirements-dev.txt`. No dependency download, DeepSeek client, vendor
SDK, account or network service is needed. Run with an allowlisted
credential-free environment and private HOME/XDG/TMPDIR state. An unsafe writable
ancestor can legitimately cause `unsafe_trust_directory` even when its leaf is
private. Prepare private temporary state below a safe ancestor rather than
weakening trust validation or changing shared-directory protections.

Run from the supplied project root with fresh evidence destinations:

```sh
# Focused grammar, runtime, worker, CLI and packaging regressions.
python3 -B scripts/test.py --pattern 'test_deepseek*.py' --json-report /tmp/qt-deepseek-tests.json
# Retained integrated source, fresh/reused wrapper and installed-wheel receipts.
python3 -B scripts/verify_deepseek_provider.py --output /tmp/qt-deepseek-three-modes
# Explicit standard-library grammar and provider/worker checks.
python3 -B -S scripts/test.py --pattern test_deepseek_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_deepseek_provider*.py'
# Separate required check of the actual supplied tracker, not a scenario fixture.
PYTHONPATH=src python3 -B -S -m queuetie check --generated --json
```

The verifier refuses to overwrite an existing evidence directory. Its default
`--mode all` qualifies all three launch modes. `--mode source`, `--mode wrapper`
and `--mode wheel` select diagnostic subsets; one subset does not qualify the
others. Do not use `-S` for wrapper, build or install qualification because it
hides the local backend. A focused resource/install smoke is also available as
`python3 -B scripts/test.py --pattern test_deepseek_packaging.py`; valid evidence
from the complete focused suite can satisfy that same check.

Record exact argv arrays, relative working directories, exit statuses, relevant
outputs and the tested source fingerprint. Keep absolute execution locations in
notes. Preserve unsuccessful attempts and their actual corrective reruns in
chronological order. A repairable setup error or assertion failure needs repair
and a successful runnable check. Under the managing request's verification
policy, genuinely unavailable platform, browser, service or credential checks
remain explicitly skipped and their affected criteria unverified, with specific
limitation evidence and the environment needed to rerun them. Such unavailable
verification alone does not make the implementation blocked or incomplete.

## Generated views and completion boundary

The scenario's generated-view check runs in a disposable tracker. It cannot
establish that the supplied project's generated views are current. Retain a
separate actual supplied-root `check --generated` result, with source identity
and preservation evidence. Do not repair a gate by rewriting protected task
catalogues, generated views, task state, task policy or local configuration.
Dependency bytes, pins and historical evidence retain their existing ownership.
The daemon, not a qualification command or this crosswalk, completes tasks.

This gate accepts the bundled local selector, captured-capability interpretation,
diagnostics, package contents and workflows in the environment actually
exercised. It does not execute models, resolve live defaults or aliases, establish
account access or service availability, or qualify unexecuted platforms. The
ambient-I/O instrumentation establishes finite offline evidence; it is not a
security-sandbox claim. Other provider sequences, **07.01/G07.1**, downstream
integration and platform/release qualification remain separate. G21.1 is not
whole-project completion.
