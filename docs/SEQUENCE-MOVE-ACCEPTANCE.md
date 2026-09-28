# Atomic sequence-move acceptance (G25.1)

G25.1 accepts the implemented `sequence-moves` members 25.01–25.06. The
[public move command and Python API](SEQUENCE-MOVE-CLI.md) provide exact identity
and source targeting, one validated membership proposal, graph/gate analysis,
explicit associated planning and lifecycle actions, typed previews and reports,
and durable retry/recovery. Completion of this gate closes this sequence through
Queuetie's ordinary completion history.

The current acceptance result, complete test outcomes, native closure and
preservation evidence are recorded in `verification/gate-G25.1/`. The package
version remains 0.20.1.

## Accepted member responsibilities

| Member | Accepted responsibility | Contract and regression ownership |
| --- | --- | --- |
| 25.01 | Exact transfer requests, membership/position semantics, no-ops, gate effects and associated-action consent | `SEQUENCE-TRANSFERS.md`; independent contract fixtures paired with actual runtime owners |
| 25.02 | Atomic proposed membership generation, aliases/batches, byte preservation, revisions, retries and recovery | `SEQUENCE-TRANSFER-ENGINE.md`; engine/input/publication/reader-writer tests |
| 25.03 | Complete graph, order, units, optional policy, closed gates and exact affected completion/selection sets | `SEQUENCE-TRANSFER-GRAPH.md`; graph, freshness and legacy-receipt tests |
| 25.04 | Explicit planning, reopen, selection and hold actions under one recoverable intent | `SEQUENCE-TRANSFER-COMPOSITION.md`; composition, native-history, compatibility and publication tests |
| 25.05 | Public CLI/API, strict bounded input, safe output, completion/help and editor interaction | `SEQUENCE-MOVE-CLI.md`; public command/input/completion/editor/barrier/documentation tests |
| 25.06 | Connected mixed-state workflow across installations and real abrupt-death/competing-recovery qualification | `SEQUENCE-MOVE-QUALIFICATION.md`; source, fresh/reused launcher, offline sdist-built wheel and process-recovery tests |

The maintained map at `tests/fixtures/sequence_transfers/acceptance-map.json`
names actual contract headings, fixtures and exact discovered test identities.
It retains legacy sequence editing tests alongside the new transfer capability.
`verification/gate-G25.1/member-audit.json` records the independent member review
and the evidence available before the fresh gate run.

## Checked evidence rather than inferred completion

`scripts/check_sequence_moves.py` validates the map and can bind it to a complete
recorded regression. It reuses the existing discovery and evidence-validation
primitives from `check_planning_foundations.py`.

A static run proves that the declared contract references, fixture references,
member coverage, runtime-test ownership and deferred boundaries are coherent.
Its report has `map_valid: true` and `evidence: null`; it does not prove tests ran
or authorize gate completion. A contract-only fixture oracle cannot substitute
for actual runtime tests or source/wrapper/installed command execution.

When `--suite` is supplied, the checker requires the exact current discovered
inventory, a complete passing outcome for every case, every module's process
receipt and matching log hash, and the unchanged tested input manifest. Missing,
failed, skipped, duplicated or stale evidence prevents acceptance. The inherited
recorder distinguishes expected failures and unexpected successes from passing
cases. Negative tests in `test_sequence_move_acceptance.py` protect this boundary.

The checker is developer tooling. It does not change task state, complete a gate,
start provider workers or convert an inspection into successful delivery evidence.

## Reproduction

Use Python 3.11 or newer with the local prerequisites in `requirements-dev.txt`,
Bash, Git, venv and ensurepip. Run with ordinary filesystem permissions enforced.
The evidence identifies the exact interpreter, operating system and tools used.
Select fresh report paths so earlier execution records remain intact.

```sh
python3 scripts/check_sequence_moves.py --output /tmp/sequence-map-new.json
python3 scripts/test.py --json-report /tmp/queuetie-all-new.json
```

For complete per-module evidence suitable for `--suite`, use the existing bounded
queue. The queue executes every module afresh through the maintained unittest
recorder; historical timings only choose scheduling order.

```sh
python3 -B verification/task-25.01/run.py --root "$PWD" \
  --output "$PWD/verification/new-sequence-process.json" --timeout 7200 --live -- \
  python3 -B verification/task-25.01/run_modules.py "$PWD" \
  "$PWD/verification/new-sequence-suite" --jobs 4
python3 scripts/check_sequence_moves.py --root "$PWD" \
  --suite "$PWD/verification/new-sequence-suite" \
  --output "$PWD/verification/new-sequence-acceptance.json"
```

Supported checker options are `--root`, `--map`, `--suite`,
`--allow-tracker-progress` and `--output`. The tracker-progress option permits
only the existing named tracker files to differ after the complete run. It needs
real suite evidence and does not excuse changes to source, tests, fixtures or
documentation. Native history preservation and the exact permitted gate change
are verified separately before delivery.

## Native gate completion and preservation

Acceptance requires all six members complete, the checked map bound to actual
passing execution and strict generated/evidence validation. The gate is selected,
noted, previewed and completed using Queuetie itself. Only G25.1 gains a completion
cycle; previous member completions, planning decisions, notes and journal bytes
are retained. The final native state is `sequence-moves` closed at 7/7 with G25.1
as its closure-history identity. Task 26.01 becomes eligible; it is not completed.

The final source ZIP is built with `scripts/build_bundle.py` and a fresh manifest.
The gate's archive verifier extracts it into a private temporary directory,
checks all bytes and modes, binds executable inputs and test discovery to the
complete passing run, checks native gate/sequence state, and exercises source,
wrapper and installed workflows from the extraction. Mutable trust-store paths
use private owned temporary ancestors; security checks are not relaxed for a
world-writable workspace. The final archive report and checksum are delivered
alongside the immutable ZIP.

## Scope remaining outside this gate

Standalone unplanned intake/planning commands remain owned by 26.01–26.05 and
G26.1. Standalone rejection/reconsideration commands remain owned by 27.01–27.05
and G27.1. The associated planning actions accepted here do not mark those public
workflows implemented. Rejected and unplanned examples remain decisions or review
records, not successfully implemented features.

This gate does not complete unrelated provider, release or platform tasks.
Source inspection, static grammar tests and execution on one host do not establish
support on unexecuted platforms. The archive report names the actual tested
platform and installation modes. Earlier per-member evidence remains historical;
the fresh complete gate run establishes the accepted combined generation.
