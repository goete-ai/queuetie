# First-party Grok provider group acceptance crosswalk (G19.1)

**G19.1** accepts the **provider-grok** group: the reviewed grammar and fixtures
(**19.01**), the bundled offline interpreter (**19.02**), and source/wrapper/installed
qualification (**19.03**). This crosswalk maps every member to maintained checks
and the separate current-root generated-view check. It defines required evidence;
it does not change task state or declare a run successful. The managing daemon
and live tracker remain the completion authority. Actual execution receipts
belong to the delivery's `notes.md` and `result.json`; a documented command or
an asserted success flag is not proof that a check ran.

## Member requirements

| Member | Requirement | Concrete evidence and regression owner |
| --- | --- | --- |
| 19.01 | Review official xAI model/reasoning sources; distinguish API surfaces, model-specific controls, omissions and explicit defaults without assuming another provider's effort semantics. | [Normative grammar and dated source review](PROVIDER-GROK-GRAMMAR.md), fixture and packaged `sources.json`/`capabilities.json`, exact-name restrictions and recorded uncertainty. |
| 19.01 | Define bare/structured syntax and versioned descriptions; reject unknown/duplicate options and wrong types; cover malformed grammar, whitespace/Unicode, aliases, unsupported combinations and future identifiers under the explicit unknown-model policy. | All 276 literal cases in `tests/fixtures/provider_grok/`, `contract.json`, `description-schema.json`, and `test_grok_grammar_contract.py`; full descriptions, typed errors, schema and relational invariants. |
| 19.02 | Ship the functional public-API plugin unconditionally with provider ID, API/implementation/description versions, syntax help, examples and declared configuration. | [Plugin contract](PROVIDER-GROK.md), `src/queuetie/provider_plugins/grok.py`, `test_grok_provider.py`, metadata-only bundled discovery and public plugin conformance. |
| 19.02 | Parse/validate once; preserve raw text; return deterministic strict JSON and structured warnings; distinguish invalid specs from config/import/resource failures. | Direct corpus and public result-boundary checks, decode-count assertions, detached-result/immutable-knowledge checks, explicit configuration precedence and damaged-resource failure tests. |
| 19.02 | Ship bounded revisioned package data; resolve bundled discovery through a real worker offline with standard-library core, without an account, environment defaults, local client configuration or vendor software. | `grok.provider.json`, exact package/fixture resource checks, `test_grok_provider_integration.py`, four public conformance suites, `test_grok_packaging.py`, and positive-controlled ambient-I/O guards. |
| 19.03 | Finish supported syntax and valid/invalid examples. | [Grammar](PROVIDER-GROK-GRAMMAR.md), [plugin guide](PROVIDER-GROK.md), [workflow examples](PROVIDER-GROK-WORKFLOWS.md), public exported examples and `grok_cli_support` inputs. |
| 19.03 | Standalone describe, task authoring and inspection from source, fresh wrapper and isolated installed wheel. | `scripts/verify_grok_provider.py` runs the same complete scenario in each mode; `test_grok_cli.py` maintains the launch and evidence checks. |
| 19.03 | Deterministic complete descriptions, warnings, strict rejection and raw preservation. | Strict/non-strict example pairs, inline/file/stdin exact text, required authoring, skip/raw/resolved inspection, independent full JSON/schema comparisons, typed error and stream/exit assertions. |
| 19.03 | Selected/bundled/external binding and provenance. | Metadata inventory, untrusted copy, explicit bundled binding, fingerprint review/approval, ambiguous trusted candidates, external selection, invocation override and revocation; exact five-file artifacts and real worker receipts. |
| 19.03 | Malformed configuration and unknown-model policy. | Unknown-name reject versus warn, known-name behavior, wrong settings/types, malformed TOML, separate config/spec failure reasons and failed-publication preservation. |
| 19.03 | Complete provider corpus and all returned JSON values. | All 276 direct SDK fixtures, 253 transport-eligible cases twice in public conformance, closed schema plus relational invariants, complete expected wire digests, diagnostic values and negative outcomes. |
| 19.03 | Arbitrary CWD/project roots and package data. | Unrelated execution directory, separate root with spaces/Unicode, explicit-root configuration, source origins, fresh/reused wrapper, verified sdist-built installed wheel, exact module/manifest/resource bytes. |
| 19.03 | No optional vendor software, credentials or network. | Allowlisted credential-free environment, positive-controlled host/worker audit guards, installed-runtime optional SDK inventory including `xai_sdk`, standard-library focused tests and offline builds. |
| G19.1 | Integrate the member evidence and run `queuetie check --generated` against the supplied project root. | Focused group suite, complete source/wrapper/wheel verifier and a separate current-root generated-view receipt, tied to the delivered source identity. |

The maintained direct suites exercise the 23 direct-only fixtures. They
deliberately violate host raw-request or strict JSON configuration transport
rules, so they cannot be worker inputs; the frozen index records that distinction.
They are not omitted from the corpus or treated as skipped verification.
Successful warnings do not become strict CLI errors under the warning policy.
`unknown_model_policy="reject"` is exact name membership policy, not a claim
that all accepted capabilities are verified. Known unsupported combinations
must reject without dropping controls or changing requested effort.

## Frozen contract and independent expected values

The grammar is version 1, public API version 1, plugin version **1.0.0** and
description discriminator **`queuetie.grok.model.v1`**. Reuse capability revision
**`grok-capabilities-2026-10-04.1`** and its recorded official source review with
its original dates and uncertainty. Group acceptance does not require a new
model catalogue or capability revision. Responses and Chat Completions,
reasoning depth and multi-agent effort, omitted settings and explicit settings,
documented defaults and effective defaults all remain distinct.

The production plugin is independent of the test-only reference interpreter.
Expected corpus values are the previously authored literal fixtures; they must
not be regenerated from the implementation under test. The description schema
is necessary but insufficient: compare every value, raw text, ordered diagnostic
list and the omission/documentation partitions. Flags for service, alias and
effective-default verification remain literal false. Unknown well-formed models
retain their requests and documented warnings without acquiring capabilities
from a similar prefix, case variant, constructed date or alias.

## Integrated execution evidence

The maintained verifier requires complete command accounting, real invocation
origins, actual captured worker import/parse, matching artifact bytes, exact
error streams and positive controls that prove the offline guards are active.
Each source, fresh/reused-wrapper and isolated-wheel run exercises the complete
scenario, direct corpus and all four public worker conformance suites. One
successful launch mode does not supply the other modes' evidence.

The reviewer derives each command's required exit status from its scenario label
and independent expectations. Both the recorded expectation and actual exit must
match that contract; changing the two recorded numbers together cannot turn an
incorrect exit into success. Non-strict invalid descriptions retain exit 0,
whereas strict failures and rejected required edits retain exit 2 and the
specified error stream. Mutation tests reject detached real records with
missing/duplicated receipts, wrong exits, values or identities, incomplete corpus
outcomes and absent controls.

Reuse valid focused results at their actual source identity and scope; a group
gate does not demand repeated broad audits. Changed behavior or evidence checks
need fresh applicable execution against the proposed source. Historical logs
retain their original identity and scope and are not relabeled as new runs.

## Reproduction and evidence retention

Use Python 3.11+, POSIX process support, Git, Bash and the locally available
build tools listed in `requirements-dev.txt`. Use private HOME/XDG state and
safe temporary directories. Do not lower trust-store path protections or
download optional vendor software to satisfy these local checks.

From the supplied project root, with fresh output paths:

```sh
# Complete focused group suite, including packaging and launch-mode regressions.
python3 -B scripts/test.py --pattern 'test_grok*.py' --json-report /tmp/qt-grok-tests.json
# Persistent receipts for the complete source, wrapper and installed scenarios.
python3 -B scripts/verify_grok_provider.py --output /tmp/qt-grok-three-modes
# Explicit standard-library grammar and provider/worker coverage.
python3 -B -S scripts/test.py --pattern test_grok_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_grok_provider*.py'
# Separate required read-only check of the supplied current tracker.
PYTHONPATH=src python3 -B -S -m queuetie check --generated --json
```

Output destinations must be new. `--mode source`, `--mode wrapper` and
`--mode wheel` are diagnosis options; each supplies only its own coverage.
Do not pass `-S` to installation checks because they need the local build
backend. Pure interpreter/worker patterns above intentionally disable site
packages to exercise the standard-library boundary.

Retain exact argv, working directories, exit statuses, stdout/stderr or relevant
diagnostics, source identities and real outcomes. Managed result reports use
working directories relative to their extracted project root, with absolute
execution directories explained in notes. Keep unsuccessful attempts followed
by their actual corrective reruns; never replace failures with an invented pass.
If an environment genuinely cannot perform a check, keep its exact intended
command, concrete limitation and unverified scope visible under the managing
request's verification policy. A repairable assertion or setup failure still
requires repair and successful execution.

## Generated views and completion boundary

The current-root `queuetie check --generated` is a separate G19.1 requirement.
A structural/generated check on a disposable scenario tracker does not prove
that the supplied project's generated views are current. Retain the actual
current-root outcome and diagnostics; do not substitute a test fixture's pass,
weaken stale-view detection or edit protected trackers to manufacture acceptance.
Protected task catalogues, generated tracker views, native task state, local
configuration, dependency pins and historical evidence remain under their
existing ownership. The managing daemon alone performs ledger transitions.

This gate covers local grammar, captured capabilities, errors, descriptions and
packaging/workflows. It does not execute models, verify an account, resolve live
defaults or aliases, contact xAI, establish service availability or certify another
operating system. Only the environment actually recorded in the delivery is
execution evidence. Other providers, **07.01/G07.1**, whole-product integration
and release qualification remain independent future work; their full suites are
not added as blockers to G19.1. Group acceptance does not declare the project
complete or mark downstream tasks complete.
