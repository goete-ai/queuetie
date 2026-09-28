# End-to-end sequence-move qualification (25.06)

This qualification connects the [public move command](SEQUENCE-MOVE-CLI.md),
[graph validation](SEQUENCE-TRANSFER-GRAPH.md) and
[composed recovery contract](SEQUENCE-TRANSFER-COMPOSITION.md) in one real CLI
workflow. It supplements the focused 25.01–25.05 tests and executes the entire
discovered regression suite. Actual commands, per-case outcomes and the tested
input generation are retained in `verification/task-25.06/`.

## Connected workflow

`tests/sequence_move_qualification_scenario.py` owns a continuous tracker with
planned, unplanned and rejected records, closed delivery gates, native completion
evidence, progress notes, requested models, explicit dependencies and a joint unit.
It exercises cross-sequence movement, attachment, detachment, reordering and an
ordered batch, followed by explicitly consented lifecycle and gate changes.
Review-state re-entry requires a fresh destination and explicit planning decision.

The workflow checks that stable IDs, aliases, task definitions, notes and requested
models survive. Prior successful completion records and earlier planning decisions
remain historical evidence even when a current claim is explicitly reopened.
Invalid or stale requests preserve managed bytes and modes; dry runs are read-only.
Every accepted stage checks the resulting membership and generated views. Moving
or withdrawing work never manufactures successful completion evidence.

`test_sequence_move_qualification_integration.py` runs that same workflow through
three installation modes:

| Mode | Execution boundary |
| --- | --- |
| Source | The active interpreter runs `python -m queuetie` from captured sources. |
| Fresh and reused launcher | A copied source tree bootstraps its own environment; the bootstrap marker must remain unchanged on reuse. |
| Installed distribution | Build an sdist offline, build a wheel from its extracted contents, install it into an isolated environment, and verify that imported product modules belong to that installation. |

Test fixtures are copied to temporary projects. Provider interpretation is never
needed merely to preserve requested model metadata. The source wrapper and installed
entry point must execute their own product code rather than falling back to another
source tree through `PYTHONPATH`.

## Fault, concurrency and legacy coverage

The additional `test_sequence_move_qualification_recovery.py` cases terminate a
real compound writer after a durable replacement and race cooperating recovery
commands. They verify that pending operations are diagnosed without a false
delivery claim, recovery completes the accepted intent once, and retained native
completion/decision/administrative history remains consistent.

Existing regression ownership remains intact:

| Requirement | Retained test modules |
| --- | --- |
| Every compound publication boundary, before and after replacement; exact retry and explicit sync | `test_sequence_transfer_composition_publication` |
| Coherent readers, interrupted writers, independent and affected concurrent edits | `test_sequence_transfer_composition_barriers`, `test_sequence_transfer_barriers` |
| Changed or corrupted pending authority; native child history and older receipt compatibility | `test_sequence_transfer_composition_publication`, `test_sequence_transfer_composition_compatibility`, `test_sequence_transfer_graph_freshness` |
| Closed gates, completed prefixes, dependency diamonds/cycles and joint units | `test_sequence_transfer_graph`, `test_sequence_transfer_composition` |
| Actual stdin acquisition, output streams, typed failures and recovery | `test_sequence_move_inputs`, `test_sequence_move_barriers`, `test_sequence_move_integration` |
| Managed editor races and move-away-and-back invalidation | `test_sequence_move_editors` |
| Existing sequence creation, editing, removal, ordering and recovery | `test_sequences` |
| Contract examples, identity and exact source assertions, batches and no-ops | `test_sequence_transfer_contract`, `test_sequence_transfer_engine`, `test_sequence_move_cli` |

The verification record compares inherited test identities and file hashes with
the supplied ZIP. Previous assertions are not relaxed to accommodate qualification.
The complete run also includes every ordinary workflow, provider, model, storage,
permission, distribution and wrapper test discovered by `scripts/test.py`.

## Reproduction and evidence

Use Python 3.11 or newer, Bash, Git, venv/ensurepip and the local build dependencies
listed in `requirements-dev.txt`. Permission-denial tests require an environment
where filesystem permissions are enforced; a privileged root process can bypass
the behavior under test. The retained environment report records actual permission
probes, interpreter and build-tool versions for this execution.

Run the focused tests or the complete suite, choosing fresh report paths:

```sh
python3 scripts/test.py --pattern 'test_sequence_move_qualification*.py' \
  --json-report /tmp/queuetie-qualification-new.json
python3 scripts/test.py --json-report /tmp/queuetie-complete-new.json
PYTHONPATH=src python3 -m queuetie check --generated --strict-evidence \
  --strict-models --model-scope all --single-model-units --json
```

The retained complete run may execute whole modules in a bounded subprocess queue
using `verification/task-25.01/run_modules.py`. This uses the same unittest recorder
and all discovered cases. Previous timings determine scheduling only: every module
must execute freshly. Completion requires exact matching discovery/outcome
inventories, zero failures/errors/skips/expected failures/unexpected successes,
and unchanged executable, test and documentation inputs throughout the run.

`scripts/check_planning_foundations.py --suite PATH` independently checks the full
module records, log hashes, current test discovery and tested source manifest as
well as the existing foundation contract map. After native tracker progress,
`--allow-tracker-progress` permits only the explicitly identified tracker files to
differ from that tested generation.

The final ZIP is built with `scripts/build_bundle.py`. The task's
`verification/task-25.06/verify_archive.py` validates all members against the
manifest, binds extracted inputs to the full passing run, checks the native task
state, and freshly executes the added qualification cases and ordinary CLI
walkthrough from that extraction. Its result and final archive digest are recorded
outside the immutable archive to avoid a self-referential checksum.

## Completion boundary

Task 25.06 qualifies the existing sequence-move feature and its associated actions.
Its native completion record names the actual verification result.
[G25.1](SEQUENCE-MOVE-ACCEPTANCE.md) separately records acceptance of all six
implemented sequence-move members. Standalone unplanned/rejected workflows,
later provider work and unexecuted platform/release gates retain their own tasks.
The report names the operating system and interpreter actually used; grammar or
source inspection does not establish support on another platform.
