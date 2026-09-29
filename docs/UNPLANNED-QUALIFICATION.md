# Unplanned intake, review and commitment qualification

Task **26.05** connects the implemented behavior of 26.01–26.04. It qualifies
unplanned intake and reversible delivery commitment; it does **not** accept
G26.1 by itself or the later rejection/reason/reconsideration authoring workflow in
sequence 27. [G26.1 acceptance](UNPLANNED-ACCEPTANCE.md) binds this retained runtime
qualification and all four implemented members to the complete gate regression. An example retained for review is never represented as implemented work.
The package version remains 0.20.1.

## One connected workflow

`tests/unplanned_qualification_scenario.py` runs the following six phases through
actual public CLI entry points. Every subprocess retains its exact arguments,
exit status, stdout and stderr. Initialization and authored fixture changes use
Queuetie itself rather than manually editing native state. A selected-interpreter
worker inspects detached snapshots, supplies a deterministic clock for one expiry
check, and injects an abrupt process death at an actual durable replacement.

| Phase | Observable invariant |
| --- | --- |
| Capture without commitment | Four unplanned records stay reviewable beneath an already closed numeric gate, organizational parents and optional policy. They have no effective gate or sequence membership. An empty delivery queue emits `no_task`, not a completion claim. |
| Mixed inventory and planned waits | Delivery commands run identically in an all-planned reference and its mixed copy. `next` refuses a deferred first task rather than skipping it. Expiry, notes, priority, metadata and dependency references do not promote review. |
| Explicit atomic commitment | A named prerequisite batch gains a chosen destination and order only after complete gate consent. An affected edit invalidates its preview; an independent note survives a fresh accepted proposal. Exact retries add no decision. |
| Atomic sequence transfer | Both newly planned members move together to a second sequence. Source membership, gate acknowledgment, history and the request identity remain explicit. |
| Interrupted withdrawal and recovery | Selected work, its hold, membership and an incoming dependent all require named reconciliation. A SIGKILL after durable intent emits no success. Reads refuse the partial generation; recovery refuses an independently changed catalogue, then settles the restored accepted inputs exactly once. |
| Reconsideration at a fresh position | The withdrawn batch is explicitly planned after a new anchor. Prior selection, holds and sequence position do not return. An obsolete withdrawal retry cannot overwrite the later decision. Two unrelated records remain in review. |

The workflow also checks filtered/paged review, exact raw model requests from an
unavailable provider, read-only inspection, generated review ownership, snapshot
history and strict generated/evidence validation. Prior completion journal bytes
and completion cycles remain identical through all six phases. The only completed
example identities are the two genuinely completed before intake began.

## Differential regression ownership

`tests/test_unplanned_qualification_differential.py` adds paired all-planned/mixed
fixtures for scheduling limits, joint work units, optional policy, effective
dependency/gate edges, active selection, indefinite fallback and UTC-date waits.
It exercises the day before, the day of and the day after expiry without rewriting
wait records or disposition. Actual planned completion and a closed gate behave
identically with or without unplanned siblings. Dependency edits cannot quietly
plan an off-plan prerequisite. Historical `Tracker` snapshots retain their
captured meaning, and changed destination positions invalidate earlier proposals.

Generated views are checked against their publication clock and optional scope;
read-only alternate projections do not silently regenerate the stored document.
A sequence's unrelated description is not itself a placement change. Staleness
checks use changes to actual affected placement or definitions, not harmless prose.

## Installation and provider boundaries

`tests/test_unplanned_qualification_integration.py` runs the same connected
workflow from source, a freshly initialized launcher, that reused launcher, and
an isolated installed wheel. The wheel is built offline from an extracted source
distribution after verifying every maintained input hash and mode. Installed
execution has no source `PYTHONPATH`, and the actual operation-module origin must
be inside the isolated environment. The extracted shipped tracker receives a
strict generated/evidence check independently of the disposable workflow.

Source and wheel qualification each additionally run **every** workflow CLI
command under positive-control guards that refuse provider imports, entry-point
discovery and provider file loading. Raw task operations neither resolve nor run
a model. This is not live provider/service validation or model execution evidence.

## Recovery limits

Publication is recoverable multi-file publication, not filesystem-wide atomic
rollback. Pending native inputs are validated before recovery. After settled
native authority exists, an exact retry is read-only and explicit `sync` repairs
derived views. Generated reading documents are tool-owned output: editing such a
document is not an edit to an authoritative task definition, and `sync` can
regenerate it. Put persistent authored text in task definitions or configured view
introductions instead. The qualification's conflicting-input test changes TASKS,
not a disposable generated review document.

The local POSIX writer lock coordinates cooperating processes. Digests establish
generation identity, not signatures against an author able to rewrite all stored
records. Platform and interpreter claims are limited to the retained execution
reports; syntax parsing for another Python version is not runtime execution.

## Reproduce and inspect evidence

Run as an unprivileged user with the development build backend available. Choose
new output paths for each attempt; prior evidence is never resumed or overwritten.

```sh
python scripts/test.py --pattern 'test_unplanned_qualification*.py' \
  --json-report verification/local-unplanned.json
python scripts/verify_unplanned_intake.py --output verification/local-intake
python scripts/verify_unplanned_intake.py --guarded --output verification/local-intake-guarded
python scripts/run_qualification.py --output verification/local-complete --workers 2
python scripts/check_planning_foundations.py --suite verification/local-complete
python scripts/check_sequence_moves.py --suite verification/local-complete
./queuetie check --generated --strict-evidence
```

The focused suite is not the complete regression suite. The source workflow
recorder retains frozen inputs, actual command output, deliberate refusals and
interrupted-process output, disposable reference/historical/current trackers, and
a source-generation fingerprint. Complete-suite reports enumerate every case,
module process and log hash. `verification/task-26.05/` contains this task's actual
results, environment, baseline preservation, development failures and native
completion evidence. The final archive verification is delivered next to the ZIP
so the archive is not required to contain its own checksum.
