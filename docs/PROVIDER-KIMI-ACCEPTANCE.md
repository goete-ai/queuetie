# First-party Kimi provider group acceptance crosswalk (G20.1)

**G20.1** accepts the **provider-kimi** group: the reviewed grammar and fixtures
(**20.01**), the bundled offline interpreter (**20.02**), and source/wrapper/installed
qualification (**20.03**). This crosswalk maps the member requirements to their
maintained checks and the separate supplied-root generated-view check. It defines
the evidence needed for acceptance; it does not change tracker state or declare
a run successful. Actual commands, outcomes, diagnostics and source identities
belong in the delivery's `notes.md` and `result.json`. The managing daemon alone
performs ledger transitions.

## Member requirements and regression ownership

| Member | Requirement | Concrete evidence and maintained checks |
| --- | --- | --- |
| 20.01 | Review official Kimi/Moonshot parameter, thinking and reasoning sources; distinguish exact model families and API/product surfaces and pin the captured review. | [Normative grammar and dated source review](PROVIDER-KIMI-GRAMMAR.md), fixture and packaged `sources.json` and `capabilities.json`, explicit source observations and uncertainties. |
| 20.01 | Define unambiguous bare/structured syntax and versioned descriptions; reject duplicate/unknown options and wrong types; preserve omission versus explicit defaults. | `tests/fixtures/provider_kimi/contract.json`, closed `description-schema.json`, all **378** literal cases (**115** accepted, **263** rejected), and `test_kimi_grammar_contract.py`. |
| 20.01 | Cover malformed grammar, unsupported known combinations, whitespace/Unicode, symbolic selectors and future-looking identifiers without inventing service facts. | Independent full descriptions and typed errors in the literal corpus; exact-name/surface tests, Unicode/size/depth bounds, escaped nested duplicates, symbolic and unknown-name policies, and sourced conflict/uncertainty assertions. |
| 20.02 | Ship a functional public-API provider unconditionally, with ID `kimi`, API/implementation/description versions, syntax help, examples and declared configuration. | [Plugin contract](PROVIDER-KIMI.md), `src/queuetie/provider_plugins/kimi.py`, its declaration, `test_kimi_provider.py`, metadata-only bundled discovery and public plugin conformance. |
| 20.02 | Parse/validate once; preserve raw text; return deterministic strict JSON and structured warnings; distinguish invalid input from configuration/plugin failure. | Direct corpus replay, parse-count checks, complete public result-boundary assertions, immutable knowledge/detached results, exact diagnostic values/order and damaged-resource/configuration failure tests. |
| 20.02 | Ship bounded revisioned package data and resolve through bundled discovery and a real captured worker without credentials, network, ambient defaults, local client configuration or vendor software. | Five-file captured artifact (`kimi.py`, declaration and three resources), `test_kimi_provider_integration.py`, six public conformance suites, positive-controlled ambient-I/O guards, and explicit standard-library-only execution. |
| 20.03 | Document supported syntax and valid/invalid examples; run standalone description and task authoring/inspection from source, fresh wrapper and installed wheel. | [Workflow guide](PROVIDER-KIMI-WORKFLOWS.md), all **35** documented examples, seven public plugin examples, `scripts/verify_kimi_provider.py` and `test_kimi_cli.py`. |
| 20.03 | Verify deterministic descriptions, warnings, strict rejection, raw preservation and provenance. | Strict/non-strict example pairs; exact inline/file/stdin text; required authoring; rejected-publication preservation; skip/raw/resolved inspection; independent complete JSON, schema, presence and capability-partition checks. |
| 20.03 | Exercise selected/bundled/external bindings and failure paths. | Metadata inventory, untrusted copy, explicit bundled binding, artifact review/approval, ambiguous trusted candidates, external selection, invocation override, disabled binding, stale resource, restoration and revocation. |
| 20.03 | Exercise malformed configuration and unknown-model policy without concealing uncertainty. | Wrong settings/types, malformed TOML, `warn`/`reject` name policy, symbolic and known-but-unverified requests under reject, known incompatibilities under both policies, and separate configuration/specification errors. |
| 20.03 | Exercise the complete provider corpus, description schema and every returned JSON value. | All **378** cases through the direct SDK probe; **355** transport-eligible cases twice through six public conformance suites (**710** fresh workers per mode); exact wire-result digests, finite/exact JSON types, ordered diagnostics and false proof flags. |
| 20.03 | Discover the provider from arbitrary CWD/project roots and ship package data without optional vendor dependencies. | Separate roots with spaces/Unicode; copied source; fresh/reused wrapper; isolated wheel built from a verified sdist; source-import exclusion; byte-identical module/declaration/data and package initializer; optional SDK inventory; `test_kimi_packaging.py`. |
| G20.1 | Integrate member evidence and run `queuetie check --generated` on the supplied project root. | Focused Kimi group suite, complete source/wrapper/wheel qualification and a separate read-only supplied-root receipt tied to the proposed source identity. |

The **23** direct-only corpus cases deliberately violate native raw-request or
strict configuration transport rules. They are executed by the direct provider
checks, not omitted or called skipped worker tests. The frozen
[conformance index](../tests/fixtures/provider_kimi/conformance-index.json) maps
both the eligible and direct-only cases without changing their expectations.

## Frozen semantics and evidence boundaries

Retain grammar version **1**, public API version **1**, plugin version **1.0.0**,
description discriminator **`queuetie.kimi.model.v1`** and capability revision
**`kimi-capabilities-2026-10-05.1`**. The revision identifies the captured October 5,
2026 documentation review, not an immutable upstream release or a live model
catalogue. Its source observations, unavailable upstream revisions and recorded
uncertainties remain intact. Gate acceptance reuses that review; it does not
refresh provider knowledge or silently change the literal oracle.

Thinking generation (`thinking.type`), prior-turn retention (`thinking.keep`)
and reasoning effort are distinct controls. Omitted thinking, partial thinking,
explicit keep-null and explicit defaults remain different requests. An omitted
surface stays omitted; an explicit surface selects the reviewed product/protocol
context. Platform Chat profiles and defaults never leak into Responses,
Messages or symbolic Code selectors. A shared lexical effort vocabulary does not
establish universal capability support.

Known incompatibilities reject without dropping fields, coercing values or
expanding aliases. Partial K2.7 thinking documentation, K2.6 disabled-generation
with retained history, conflicting Messages listings and unreviewed surface
controls retain their specific warnings and unverified supplied-path partitions.
`unknown_model_policy="reject"` checks exact reviewed name membership, not live
access or complete capability verification. Symbolic known names remain symbolic.

The production interpreter is independent of the test-only grammar reference.
Expected results are the previously authored literal fixtures, not regenerated
from production output. Closed JSON Schema validation is supplemented by full
expected-value comparisons and raw/presence/default/capability invariants.
`service_verified`, `effective_defaults_resolved` and `alias_resolved` remain
literal false; warnings are not service verification failures or invented passes.

## Integrated execution and failure evidence

Each launch mode runs the same **243 CLI commands**, complete direct corpus and
six worker suites. The checks cover actual worker import and parsing, provenance,
package origins and resource digests, read-only operations and failed-publication
preservation. Positive controls prove that the test guards deny the ambient I/O
being checked. Ordinary tracking and metadata-only discovery separately prove
that they do not execute the plugin. This is finite offline qualification, not a
security-sandbox claim.

Persisted scenario bytes must validate completely and agree with the launch
summary's hash and counts. The summary is also bound to the requested launch
mode, observed interpreter/prefix and mode-specific wrapper/source-import flags.
The installation runner independently checks actual package origins, fresh and
reused wrapper state, and the installed wheel's source isolation. Source evidence
alone cannot satisfy the required wrapper or wheel execution.

The scenario reviewer derives command kind and expected exit from the independent
scenario contract, not the receipt's own success flags. Strict invalid descriptions
and rejected required edits exit 2 with the specified error stream; non-strict
invalid descriptions exit 0 while retaining their invalid resolution. Tests mutate
records from real execution to reject missing/duplicate commands, wrong semantic
values, counts, exits, identities, launch metadata and inactive/missing controls.
Expected refusal/control exits are successful negative tests, not unexplained
command failures.

Use existing focused results at their actual source identity and scope. Changes
to implementation or evidence validation require fresh applicable execution;
historical results are not relabelled as new runs. Whole-product, other-provider
and later release suites are not added to this gate's requirements.

## Reproduction

Use Python 3.11+, POSIX process support, Bash, Git and the local build tools in
`requirements-dev.txt`. No dependency download, Kimi client, SDK, account or
network service is needed. Use a private HOME and safe private temporary state.
A group-writable non-sticky ancestor can legitimately cause
`unsafe_trust_directory` even when the leaf directory is private. Relocate test
HOME/TMPDIR to a private directory under the system temporary directory; do not
weaken trust checks or change shared-directory protections to get a pass.

Run from the supplied project root with fresh evidence destinations:

```sh
# Complete focused group suite, including packaging and all launch modes.
python3 -B scripts/test.py --pattern 'test_kimi*.py' --json-report /tmp/qt-kimi-tests.json
# Persistent integrated receipts for source, fresh/reused wrapper and installed wheel.
python3 -B scripts/verify_kimi_provider.py --output /tmp/qt-kimi-three-modes
# Explicit standard-library grammar and provider/worker checks.
python3 -B -S scripts/test.py --pattern test_kimi_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_kimi_provider*.py'
# Separate required check of the actual supplied tracker, not a scenario fixture.
PYTHONPATH=src python3 -B -S -m queuetie check --generated --json
```

`--mode source`, `--mode wrapper` and `--mode wheel` select diagnostic subsets;
one subset does not qualify the others. Do not use `-S` for build/install checks,
which need the local backend. Keep exact argv, working directories, exit statuses,
relevant output/diagnostics and the tested source fingerprint. Managed reports
use relative working directories, with absolute execution locations in notes.
Retain failed attempts and their actual corrective reruns. Unavailable verification
must remain explicitly unverified under the managing request's policy; a repairable
setup or assertion failure still needs repair and a successful runnable check.

## Generated views and completion boundary

The scenario's disposable-tracker generated check does not establish that the
supplied project's generated views are current. Preserve the separate actual
current-root `check --generated` outcome. Do not repair a gate by rewriting
protected task catalogues, generated views, task state, task policy or local
configuration. Dependency contents/pins and historical evidence retain their
existing ownership. The daemon, not the qualification script, completes tasks.

This gate accepts only local Kimi syntax, captured-capability interpretation,
diagnostics and qualified packaging/workflows. It does not execute a model,
resolve live defaults/aliases, verify account access or establish service
availability. Evidence applies only to the environment actually exercised.
Other provider sequences, **07.01/G07.1**, downstream integration and platform/
release qualification remain separate. G20.1 is not whole-project completion.
