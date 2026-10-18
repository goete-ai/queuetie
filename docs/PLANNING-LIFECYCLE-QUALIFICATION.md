# Move, unplanned and rejected lifecycle qualification

Task **27.05** qualifies the three requested workflows together: sequence moves,
unplanned review and rejected decisions. The user-facing walkthrough is the
[lifecycle guide](PLANNING-LIFECYCLE.md). Passing this task does not accept gate
G27.1 and does not close platform task 07.01 / G07.1 or any release task.

## One connected scenario

`tests/planning_lifecycle_scenario.py` drives one project through public CLI
processes only. Every process's argv, exit status and output digests are
retained in `process-trace.jsonl`.

| Phase | What is shown |
| --- | --- |
| Captured off plan | Unplanned and rejected captures, including one beneath an already accepted gate, have no membership. An all-planned reference copy gives identical `next`/`plan` output and forecasts. |
| Planned move recovered | A cross-sequence `move` is killed with SIGKILL after a real durable write. Reads refuse the partial state, `sync` settles it once, the exact retry is read-only, and the reference still matches. |
| Withdrawn to review | Refusals come first: an unnamed dependent, a partial joint unit, a closed gate, off-plan `done`/`select`, and `edit` changing a disposition. Then a withdrawal writer is held at a real lock barrier while a conflicting edit lands. It refuses `stale_revision` without writing, and a fresh preview publishes with named detach, hold and gate effects. |
| Explicit rejections | Unplanned (`02.04`, `01.02`) and planned (`02.01`) work is rejected. The register, summary counts and generated review view separate review from rejected decisions. A held snapshot is copied. |
| Reconsidered to review | Rejected work returns to review, and the report names the reversed rejection. |
| Fresh planning | Planning without placement is refused. Review and rejected work is committed into explicit positions, and an obsolete withdrawal key cannot overwrite the later decision. No earlier hold returns. |
| Completed delivery | All planned work completes in recommendation order (`02.03 02.04 02.02 02.01 G02.1 03.01 03.02`). Off-plan records are never recommended. `status` reports `no-planned-work` with one review and two rejected items. |
| Historical inspection | Decision history lists every direction with its reason. A rejected item is archived (its identity stays reserved) and restored with its reason. The held snapshot keeps its captured view, and the reference, the snapshot and the project all pass strict generated/evidence checks. |

Every phase also verifies, from a guarded in-installation inspection, that
earlier completion journal bytes and records of `01.01`/`G01.1` are unchanged,
that no decision is completion evidence, and that no off-plan record has
sequence, gate, selection or hold membership. All six disposition directions
are exercised: planned↔unplanned, unplanned↔rejected and planned↔rejected.

## Installations and provider boundaries

- `tests/test_planning_lifecycle_qualification.py` (integration tier) runs the
  scenario from source and again with provider imports and entry-point discovery
  blocked around every CLI process, behind positive controls.
- `tests/test_planning_lifecycle_integration.py` (release tier) runs it from a
  fresh and a reused launcher, and from an isolated environment with an offline
  wheel. The wheel is built from an sdist whose extracted files are first checked
  against every source hash and mode. The installed run has no source
  `PYTHONPATH`, and its operation modules must load from that environment.

Provider guards are not live model or service execution. Only the platform and
interpreter actually recorded are qualified.

## Requirement map

`tests/fixtures/planning_lifecycle/acceptance-map.json` maps each 27.05
acceptance clause to exact test identities. `scripts/check_planning_lifecycle.py`
checks that every named test exists, that each clause the scenario exercises
names it, and that all installation modes and the guarded run are present. With
`--suite` it binds the map to a complete `run_qualification.py` capture. Only
then does it report the mapped tests as passed.

| Requirement | Owners besides the connected scenario |
| --- | --- |
| Connected workflow | Guarded, launcher and wheel runs |
| Unplanned ↔ planned | `test_unplanned_commitment_cli` |
| Rejected ↔ planned/unplanned | `test_rejected_authoring`, `test_rejected_reconsideration` |
| No off-plan membership | `test_rejected_authoring`, `test_unplanned_commitment_cli`, `test_unplanned_qualification_differential` |
| No recommendation or resurrection | `test_rejected_reconsideration`, `test_rejected_lifecycle`, `test_unplanned_review`, `test_unplanned_qualification_differential` |
| Review versus rejected | `test_unplanned_review`, `test_rejected_register` |
| Identity and evidence | `test_rejected_lifecycle` |
| Public help and JSON | Guarded run, `test_rejected_register` |
| Installation modes | Launcher and wheel runs |
| Process barriers and fault injection | `test_rejected_recovery`, `test_rejected_lifecycle_recovery`, `test_sequence_move_qualification_recovery` |
| Dependents, closed gates, mixed units | `test_unplanned_commitment_cli`, `test_rejected_authoring` |
| Generated views and unrelated history | Wheel run, `test_rejected_lifecycle` |
| All-planned differential and empty queue | `test_unplanned_qualification_differential`, `test_rejected_authoring` |
| Provider-free | Guarded run |

## Reproduce

Run as an unprivileged user, with the development build backend installed
(`requirements-dev.txt`) for the wheel test. Use a new output path each time.

```sh
python scripts/test.py --pattern 'test_planning_lifecycle*.py'
python scripts/verify_planning_lifecycle.py --output verification/local-lifecycle
python scripts/verify_planning_lifecycle.py --guarded --output verification/local-lifecycle-guarded
python scripts/run_qualification.py --output verification/local-complete --workers 4
python scripts/check_planning_lifecycle.py --suite verification/local-complete
./queuetie check --generated --strict-evidence
```

The focused modules are not the complete regression suite. A complete capture
fails closed if any discovered case is missing, skipped or failing, or if the
source changed while it ran.
