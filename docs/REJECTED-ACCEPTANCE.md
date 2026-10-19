# Rejected items acceptance (G27.1)

G27.1 accepts the five `rejected-items` members 27.01–27.05:
- explicit rejection;
- reversible reconsideration;
- the rejected register;
- lifecycle preservation;
- connected qualification of the whole move/unplanned/rejected lifecycle.

The gate's native completion record closes this sequence through Queuetie. A
valid map or a static review cannot close it. The package version remains 0.21.0.

## Accepted member responsibilities

| Member | Accepted responsibility | Contract and actual regression owners |
| --- | --- | --- |
| 27.01 | Explicit rejection of planned and unplanned work, plus native rejected creation. Reasons are mandatory and bounded (inline, file, stdin or editor). Delivery effects are named, closed gates need explicit reopen, retries and amendments are idempotent, and publication is recoverable. Rejection is never completion. | [Rejection authoring](REJECTED-AUTHORING.md); authoring, input, recovery and installation tests |
| 27.02 | Rejected work returns to review or planned only by explicit reconsideration with fresh placement. Earlier reasons stay in history, and stale holds, selections, positions and receipts are never revived. | [Reconsider a rejected feature](REJECTED-AUTHORING.md#reconsider-a-rejected-feature); reconsideration tests and the connected lifecycle |
| 27.03 | A separate, searchable, paged rejected register with current and earlier reasons. It is never review, pending implementation, delivery or archive, and reading it is read-only and provider-free. | [Inspect rejected decisions](REJECTED-AUTHORING.md#inspect-rejected-decisions); register tests and the connected lifecycle |
| 27.04 | Edits, notes, removal/restore, comparisons, snapshots, clones and reopen keep rejections without planning or reusing identities. Mismatched or rewritten decisions are refused. | [Edits, archives, comparisons and recovery](REJECTED-AUTHORING.md#edits-archives-comparisons-and-recovery); lifecycle and recovery tests |
| 27.05 | One connected public workflow across every disposition direction and installation, with killed-writer and lock-barrier refusals, an all-planned differential and a requirement map | [Lifecycle qualification](PLANNING-LIFECYCLE-QUALIFICATION.md), [lifecycle guide](PLANNING-LIFECYCLE.md); connected lifecycle and map tests |

`tests/fixtures/rejected_items/acceptance-map.json` names, for every member:
- its exact contract headings;
- its native scenario and support files;
- every discovered runtime case in its owning modules: 92 cases at this gate.

Each coverage area has real test witnesses from its owning module. Every member
keeps a source case, a fresh/reused launcher case and an offline wheel case built
from a hash-verified sdist. 27.01 uses its own connected rejection scenario.
27.02–27.05 use the connected lifecycle, which runs reconsideration, the register,
archive/restore and history in each installation. 27.05 also keeps the run with
providers blocked behind positive controls.

## Acceptance is bound to actual execution

`scripts/check_rejected_items.py` resolves the map without running tests or
changing native state. Without `--suite` it reports `map_valid: true` and
`evidence: null`, which is no claim of passing execution. With `--suite` it uses
the same strict verifier as the earlier gates. It refuses evidence unless it is
the entire current discovered inventory, with:
- exact per-case outcomes;
- module process receipts and unchanged log hashes;
- the complete frozen source manifest.

`tests/test_rejected_acceptance.py` checks that the checker refuses:
- omitted members or areas, and trimmed inventories;
- witnesses from the wrong module, and relabelled oracles or checker tests;
- omitted installations or provider guards;
- out-of-scope tasks, or this gate listed as open;
- malformed references and overwritten reports;
- incomplete, changed or stale evidence.

`--allow-tracker-progress` allows only native tracker files to differ, such as
this gate's selection and completion. Changed code, tests, fixtures, scripts or
docs are still refused.

## Reproduce the acceptance checks

Run as an unprivileged user with `umask 022` and the development build backend
(`requirements-dev.txt`). Use fresh output paths.

```sh
python scripts/check_rejected_items.py --output verification/local-map.json
python scripts/run_qualification.py --output verification/local-complete --workers 4 --timeout 3600
python scripts/check_planning_foundations.py --suite verification/local-complete
python scripts/check_sequence_moves.py --suite verification/local-complete
python scripts/check_unplanned_intake.py --suite verification/local-complete
python scripts/check_planning_lifecycle.py --suite verification/local-complete
python scripts/check_rejected_items.py --suite verification/local-complete
python scripts/build_bundle.py --output /tmp/queuetie-g27/queuetie-source.zip
python scripts/verify_bundle.py /tmp/queuetie-g27/queuetie-source.zip --output /tmp/queuetie-g27/verify
./queuetie check --generated --strict-evidence
```

The complete run already executes every member's source, launcher and wheel
workflows, real killed and concurrent writers, publication boundaries and
provider-denial controls. The bundle verifier re-checks the final archive's
files and modes, extracts it, and runs the complete extracted suite and the
ordinary CLI workflow. `verification/gate-G27.1/` keeps this gate's actual
results.

## Scope and evidence limits

This gate accepts **only** `rejected-items`. It does not close platform task
07.01 / G07.1, release tasks or later sequences. Rejected and unplanned example
features are retained decisions, never recorded as implemented work. Planning
disposition stays separate from execution, deferral and retirement:
- a rejection is not a completion;
- a deferral is still planned;
- retirement is an independent lifecycle axis.

Platform claims are limited to the recorded run: macOS arm64 and CPython 3.14.5
as an unprivileged user. Provider guards are positive controls for provider-free
operations, not live provider results. Publication is recoverable multi-file
publication, not a filesystem-wide transaction.
