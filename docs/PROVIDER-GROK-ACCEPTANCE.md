# Grok provider qualification acceptance crosswalk (19.03)

This document maps the selected **19.03** task to maintained checks for the
bundled Grok provider. It does not accept **G19.1**, change task state, repeat
the upstream capability review or declare the project complete. The managing
daemon and live tracker remain the completion authority. Execution receipts
belong to the delivery's `notes.md` and `result.json`; a documented command or
an asserted success flag is not proof that a check ran.

## Selected-task requirements

| 19.03 requirement | Concrete evidence and regression owner |
| --- | --- |
| Finish supported syntax and valid/invalid examples. | [Grammar](PROVIDER-GROK-GRAMMAR.md), [plugin guide](PROVIDER-GROK.md), [workflow examples](PROVIDER-GROK-WORKFLOWS.md), public exported examples and `grok_cli_support` inputs. |
| Standalone describe, task authoring and inspection from source, fresh wrapper and isolated installed wheel. | `scripts/verify_grok_provider.py` runs the same complete scenario in each mode; `test_grok_cli.py` maintains the launch and evidence checks. |
| Deterministic complete descriptions, warnings, strict rejection and raw preservation. | Strict/non-strict example pairs, inline/file/stdin exact text, required authoring, skip/raw/resolved inspection, independent full JSON/schema comparisons, typed error and stream/exit assertions. |
| Selected/bundled/external binding and provenance. | Metadata inventory, untrusted copy, explicit bundled binding, fingerprint review/approval, ambiguous trusted candidates, external selection, invocation override and revocation; exact five-file artifacts and real worker receipts. |
| Malformed configuration and unknown-model policy. | Unknown-name reject versus warn, known-name behavior, wrong settings/types, malformed TOML, separate config/spec failure reasons and failed-publication preservation. |
| Complete provider corpus and all returned JSON values. | All 276 direct SDK fixtures, 253 transport-eligible cases twice in public conformance, closed schema plus relational invariants, complete expected wire digests, diagnostic values and negative outcomes. |
| Arbitrary CWD/project roots and package data. | Unrelated execution directory, separate root with spaces/Unicode, explicit-root configuration, source origins, fresh/reused wrapper, verified sdist-built installed wheel, exact module/manifest/resource bytes. |
| No optional vendor software, credentials or network. | Allowlisted credential-free environment, positive-controlled host/worker audit guards, installed-runtime optional SDK inventory including `xai_sdk`, standard-library focused tests and offline builds. |

The direct-only 23 fixtures are fully exercised. They deliberately violate host
raw-request or strict JSON configuration transport rules, so they cannot be
worker inputs; the frozen index records that distinction. They are not missing
coverage or verification exceptions. Successful warnings do not become strict
CLI errors under the warning policy. `unknown_model_policy="reject"` is exact
name membership policy, not a claim that all accepted capabilities are verified.

## Frozen contract and independent expected values

The grammar is version 1, public API version 1, plugin version **1.0.0** and
description discriminator **`queuetie.grok.model.v1`**. Reuse capability revision
**`grok-capabilities-2026-10-04.1`** and its recorded official source review with
its original dates and uncertainty. This task does not update model rows or
reinterpret a different vendor's effort scale. Responses and Chat Completions,
reasoning depth and multi-agent effort, omitted settings and explicit settings,
documented defaults and effective defaults all remain distinct.

The production plugin is independent of the test-only reference interpreter.
Expected corpus values are the previously authored literal fixtures; they must
not be regenerated from the implementation under test. The description schema
is necessary but insufficient: compare every value, raw text, ordered diagnostic
list and the omission/documentation partitions. Flags for service, alias and
effective-default verification remain literal false.

The maintained verifier requires complete command accounting, real invocation
origins, actual captured worker import/parse, matching artifact bytes, exact
error streams and positive controls that prove the offline guards are active.
Mutation tests reject detached real records with missing/duplicated receipts,
wrong values or identities, incomplete corpus outcomes and absent controls.
A source change requires new qualification at that source identity; historical
logs must retain their original identity and scope.

## Reproduction and evidence retention

Use Python 3.11+, POSIX process support, Git, Bash and the locally available
build tools listed in `requirements-dev.txt`. Use private HOME/XDG state and
safe temporary directories. Do not lower trust-store path protections or
download optional vendor software to satisfy these local checks.

```sh
python3 -B scripts/test.py --pattern 'test_grok*.py' --json-report /tmp/qt-grok-tests.json
python3 -B scripts/verify_grok_provider.py --output /tmp/qt-grok-three-modes
python3 -B -S scripts/test.py --pattern test_grok_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_grok_provider*.py'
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

## Gate and platform boundaries

**G19.1** separately requires the integrated group review and the current-root
`queuetie check --generated`. That gate is not completed by 19.03's workflow,
nor does a structural/generated check on a disposable test tracker prove the
supplied project's generated views are current. The selected implementation
does not edit protected task catalogues, generated tracker views, native task
state, local configuration, dependency pins or historical evidence.

This crosswalk qualifies local grammar, captured capabilities, errors,
descriptions and packaging/workflows. It does not execute models, verify an
account, resolve live defaults or aliases, contact xAI, establish service
availability or certify another operating system. Only the environment actually
recorded in the delivery is execution evidence. Other providers, **07.01/G07.1**,
whole-product integration and release qualification remain independent future
work; their full suites are not added as blockers to this selected task.
