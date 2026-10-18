# Frozen model/provider release acceptance matrix (23.01)

This is a **test plan, not execution evidence**. The checked-in
[machine-readable matrix](model-release-matrix.json) connects the accepted
[design](MODEL-OVERRIDES-PLAN.md) and every feature task's scope, acceptance,
verification and boundaries to maintained executable checks. It does not complete
23.02–23.05, G23.1, 07.01/G07.1 or the project, and it does not change the package
version. Live status belongs exclusively to the configured tracker.

## Audit the frozen plan

From the source checkout, with Python 3.11 or later:

```bash
python3 -B scripts/check_model_release_matrix.py
python3 -B scripts/test.py --pattern test_model_release_matrix.py
```

The first command reads source, tests, revisioned provider data and the strict
completion journal. It **does not run any command stored in the JSON**, import
provider modules, approve code, install packages, access services or write tracker
files. It reports `matrix_valid`, `mapped_checks_executed: 0` and
`release_qualified: false`; there is deliberately no release-test `passed` field.
An optional `--json-report` must name a new file in an existing directory outside
the source. Existing files and source-directory symlink aliases are refused.
`--root` supports a relocated source tree and unrelated caller working directory.
The checker emits JSON errors on stderr with exit 2; success is exit 0 on stdout.

The first command is the **explicit release audit** of the retained matrix against
the current checkout. Between releases it is expected to report a stale matrix;
its error names every stale section and the changed, added or removed files or
rows, so a stale baseline is diagnosable in isolation. Refresh is a deliberate
[23.04 release step](RELEASING.md#refresh-the-model-release-matrix-2304):
`--refresh-candidate PATH` writes a newly derived plan to a new file for review
and replaces nothing.

The second command executes the matrix's actual regressions: omission, duplicate,
wrong-owner, changed-command, empty-test, stale-byte/configuration/knowledge,
reopened-prerequisite, inconsistent-journal and dishonest-evidence controls, plus a real local sdist build/fresh-extraction
audit proving the matrix and its checker are distributed together. Its
passing result is evidence for the **matrix auditor**, not for the mapped product
or platform checks. These regressions derive a fresh plan from the checkout and
mutate that, so each control reaches its intended invariant and reports the
specific stale section even when the retained matrix is stale; they never
substitute for the release audit above. Assertions run against disposable copies when they deliberately
change source or ledger data; the real tracker is never changed.

Use a clean local virtual environment and the preprovisioned build backend in
`requirements-dev.txt` for installed-documentation and provider conformance tests.
Use private, user-owned HOME/XDG/TMPDIR directories, an allowlisted environment,
`PIP_NO_INDEX=1`, Bash and Git. Do not pass credentials to project commands. The
existing [integration runner](MODEL-INTEGRATION-ACCEPTANCE.md) describes startup-hook
qualification; a global hook that shadows test guards must be resolved with ordinary
clean-environment setup, not by weakening the assertions.

## Coverage granularity and review rules

There are 42 independently mapped paragraph/table/layout blocks in numbered design
sections 1–10 and Non-goals, plus 69 complete task definitions: 53 implementation
members in groups 13–22, their ten gates, and all six group-23 items including its
gate. Each row contains the exact source text or complete task contract, its hash,
and named check IDs. The JSON contains literal argv arrays, relative working
directories, source-byte pins and statically enumerated test method names.

The design's staged implementation navigation and dated planning research are
historical context, not new release claims. Their complete file is still pinned;
any change requires review. Task completion checkboxes are deliberately excluded
from requirement identity so the daemon can complete 23.01 without rewriting the
matrix. The **preceding gates and their members** must nevertheless remain complete
and have state receipts matching the strict journal's actual cycle and payload
hash. This is a read-only prerequisite check, not another completion ledger.

| Requirement family | Design rows | Exact task owners | Maintained executable checks |
| --- | --- | --- | --- |
| Optional atomic pair, exact Unicode/byte/blank rules, safe Markdown/CRLF/modes | `plan.1.*` | 13.01–13.03 | `test_model_override_contract`, storage and authoring unit/integration owners |
| Completion/reopen, removal/restore, snapshots, recovery and raw comparisons | `plan.1.03`, `plan.8.02` | 13.04–13.05, 13.07 | Lifecycle, inspection and publication unit/integration owners |
| Delegation, all four exact-pair unit states, completed members, unchanged scheduling | `plan.2.*` | 13.06, 16.02, 16.04, 22.03 | Unit, resolved-inspection, model-check and five-provider lifecycle owners |
| Public SDK, distinct versions, strict result/diagnostic JSON and all six statuses | `plan.3.*`, `plan.4.01` | 14.01–14.03 | SDK, results, transport and worker protocol/integration owners |
| Selected workers, hangs/noise/descendants, limits, cancellation and teardown | `plan.8.01` | 14.03–14.04, 14.08 | Worker/limit/bounds suites and `verify_provider_runtime.py` |
| Lazy exact-request resolution, host provenance, detached bounded invocation reuse | `plan.4.*` | 14.05–14.06, 16.02–16.03, 22.05 | Resolver, invocation, describe, work-bound and corresponding integration owners |
| Mandatory running-package root; disabled/missing/corrupt/lookalike roots | `plan.5.*` | 15.01, 15.08, 22.01, 22.04 | Discovery, installation, packaging and offline suites |
| XDG/HOME, explicit absolute and captured project-relative roots; unsafe file/path cases | `plan.6.01`–`plan.6.02` | 15.02 | File-location unit/integration owners |
| Active-interpreter entry points, malformed/duplicate registrations, missing dependencies | `plan.6.01` | 15.03 | Entry-point unit/integration owners and real installed-example conformance |
| Explicit binding, ambiguity, no fallback, external replacement and identity matching | `plan.5.05`, `plan.6.02` | 15.04 | Registry unit/integration owners |
| Bundled trust, user-local artifact approval/revoke and distinct directory policy | `plan.6.03`, `plan.8.02` | 15.05, 16.07 | Trust and stale-publication unit/integration owners |
| CLI/user/project/built-in precedence, explicit settings, user ceilings and fingerprints | `plan.6.04` | 15.06 | Configuration unit/integration owners |
| auto/required/skip, whole-pair editor/batch/file/stdin, no-op/rejection, plugin-free lifecycle | `plan.7.01`–`plan.7.02` | 13.03, 16.01 | Structural authoring and validation unit/integration owners |
| Raw versus resolved views, provider/presence filters, safe text, ID-only output | `plan.7.03` | 13.05, 16.02–16.03, 16.05 | Inspection, describe, presentation and real Bash-completion owners |
| Live/completed/archived/all checks, strict policy, unit disagreement, complete issue reports | `plan.7.04` | 16.04 | Model-check unit/integration owners |
| Metadata-only list/help/completion, explicit load/check/approve/revoke | `plan.7.05` | 15.07, 16.05 | Administration, presentation and completion owners |
| Stable envelopes/reasons, inspection-as-data, exit 2, stderr/stdout, interrupts/pipes | `plan.7.06` | 16.06 | CLI-contract unit/integration and output-pipe owners |
| Task/config/candidate/code/helper/trust freshness, workers outside locks | `plan.8.02` | 13.07, 16.07, 22.03 | Publication/stale-publication and real five-provider process-barrier owners |
| Five different frozen grammars, schemas, capabilities, aliases, omissions, uncertainty | `plan.9.*` | 17.01–21.03 | Each provider's grammar, implementation, integration, CLI and three-mode qualification owners |
| Two genuinely different third-party grammars and public conformance | `plan.3.*`, `plan.10.01` | 14.07, 22.02 | Conformance, shared corpus and provider-isolation owners |
| Complete ZIP/sdist/wheel/editable/relocated/fresh-reused-wrapper contents and origins | `plan.5.*`, `plan.10.02` | 22.01, 22.04, future 23.04 | Bundles, first-party packaging/offline, future exact-bundle verification |
| Structural/call-count/memory/output guards and retained before/after measurements | `plan.8.01`, `plan.10.01` | 22.05 | Model/provider work bounds, worker bounds and invocation owners |
| Public contracts, local links, verbatim source/installed examples, executor hand-off | `plan.10.01`, `plan.non-goals.01` | 22.06 | `test_docs`, `test_model_documentation` |
| Full inherited discovery, real platforms, exact final artifact and truthful closure | `plan.10.02`–`plan.10.03` | future 23.02–23.05/G23.1 | Full-suite, platform, build-bundle, verify-bundle and generated-view checks |

The [capability crosswalk](MODEL-COVERAGE.md) supplies the detailed public guide
links. The matrix is stricter about release identities: its independent minimum
owner map cannot be replaced by an unrelated test, a missing/empty module, a shell
`true`, a placeholder method, a phase count or a success label. Static enumeration
only proves a maintained test target exists, not that the runtime test loader ran
it. Full discovered/per-case accounting remains the execution runners' job.

## Provider knowledge, artifact and configuration pins

`provider_knowledge.providers` contains one entry for each of codex, claude, grok,
kimi and deepseek. Each pins the public API/provider/plugin/description identity,
capability revision, all recorded source observation dates and source revisions,
package marker/module/declaration/declared resources, and the entire provider-owned
fixture directory. It also retains the shared acceptance entry: exact direct and
worker case counts, direct-only boundary accounting, full-JSON conformance suites
and named capability facets. Both teaching grammar entries remain separate.

All distinct literal configurations in each direct corpus are retained with
canonical input hashes, including intentionally invalid configuration fixtures.
These hashes mean **exact test input**, not successful configuration validation.
All maintained Python checks/helpers and fixture/example configuration inputs are
also pinned under `execution_inputs`, so changes in an indirect scenario helper
cannot silently reuse old evidence. Runtime/build configuration inputs,
default/precedence implementation, user ceilings
and dependency declarations are separately pinned under `source_identity`.
Do not change a capability revision, fixture, helper, schema or option and continue
using the old matrix merely because a plugin version string stayed the same.

The portable manifest hash is SHA-256 of ASCII canonical JSON (sorted object keys,
no optional whitespace, finite JSON values). File rows are sorted by UTF-8 path
bytes and contain relative path, exact-byte SHA-256, byte size and ordinary executable
mode. A provider's portable artifact digest includes its package marker, module,
declaration and every declared dependency/resource. Fixture digests cover complete
fixture inventories. The runtime source identity covers all runtime leaves and
explicit build/configuration inputs; it excludes live tracker completion state.

**These are not path-bound authorization fingerprints.** A later execution receipt
must retain the actual interpreter, installation and candidate source, selected
host artifact fingerprint and captured/effective configuration/settings fingerprints,
as the existing provider/packaging runners already do. Relocation legitimately
changes host identities; compare portable content pins as well, never substitute
one identity kind for another. Actual ZIP/sdist/wheel bytes must be hashed in their
own final run. The matrix does not invent hashes for unbuilt artifacts.

## Preceding gates and evidence provenance

`prerequisites` covers exactly G13.1–G22.1, including each gate's implementation
members. All were recorded complete in baseline
`ceebf9e62768b9c82e3d92b030b1c9e3484719af`. Each receipt stores its actual completion
cycle, exact journal payload hash, timestamp and recorded source commit. The strict
journal decoder checks the payload digest, and the latest state receipt must name
the same task/cycle/hash. A missing, reopened, deferred or inconsistent prerequisite
fails the matrix audit. The generated-view check remains an independent native
consistency check; the auditor never repairs state by writing it.

For embedded Projector records, the matrix retains the prior request/source/payload/
report identities and **all** recorded verification exceptions and outstanding
acceptance. They are historical agent-reported observations, not tests rerun by
Projector or by this auditor. Older prose completion records retain their exact
payload identity without being promoted into invented structured command receipts.
Historical `verification/` links whose files are not in this snapshot are not
claimed inspected. Current release execution must supply its own retained logs.

The earlier gate acceptance documents explain the recorded scope:
[native metadata](MODEL-ACCEPTANCE.md), [runtime](PROVIDER-RUNTIME-ACCEPTANCE.md),
[discovery/trust](PROVIDER-DISCOVERY-ACCEPTANCE.md),
[CLI](MODEL-CLI-ACCEPTANCE.md), [Codex](PROVIDER-CODEX-ACCEPTANCE.md),
[Claude](PROVIDER-CLAUDE-ACCEPTANCE.md), [Grok](PROVIDER-GROK-ACCEPTANCE.md),
[Kimi](PROVIDER-KIMI-ACCEPTANCE.md), [DeepSeek](PROVIDER-DEEPSEEK-ACCEPTANCE.md),
and [integration](MODEL-INTEGRATION-ACCEPTANCE.md).

## Execution hand-off and limitations

Every check in this matrix has `execution: planned`; `execution_evidence` must
remain empty. Adding a passing claim, live-service result, simulated platform
result or unrecognized outcome field makes the matrix invalid. Store genuine
execution reports separately using the maintained runners. Their negative evidence
controls remain relevant: [integration accounting](../tests/test_model_integration_gate.py)
and [release tools](../tests/test_release_tools.py) reject incomplete results.

The mapped commands use concrete fresh `/tmp/qt-model-release-*` output paths.
Choose unused external destinations when executing them and record the exact argv
actually used. Select the real Python executable for each platform row; expected
OS/Python flags verify an environment and cannot manufacture one. For the source
`python3 -m queuetie check --generated` command, supply `PYTHONPATH=src` or use the
installed interpreter. Other task tests use `scripts/test.py`, which selects source
and test imports itself. Never copy historical output into a new run as fresh evidence.

23.02 owns complete inherited/new execution and failure repair; 23.03 owns actual
available platform rows; 23.04 owns the final versioned, exact-artifact build and
fresh-extraction verification; 23.05/G23.1 own evidence reconciliation. These are
mapped obligations, not additional blockers or completed work in 23.01.

Frozen limitations remain explicit: offline interpretation is not live service
access; dated knowledge is not today's catalogue; aliases and partial capabilities
stay uncertain; workers and hashes are not a sandbox or signatures; cleanup has
process-group/platform limits; performance observations are host-scoped; and a
source pin is not an exact-archive execution receipt. **07.01/G07.1 remain open**
until their actual independent minimum-Python/macOS/system-Bash evidence exists.
Do not remove their requirements or infer them from configuration, syntax checks,
historical Linux results or this plan's validity.
