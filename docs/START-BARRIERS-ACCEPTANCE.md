# Container start barriers acceptance review — G37.1

This review covers Group 37 at `5fccfba9017f524d6e8749f6d460ad9a7a12f1cb`
(`37.01: completed`), after its only member recorded completion.
[TASKS.md](../TASKS.md#todo-g37-1) owns the gate decision and
[DONE.md](../DONE.md) owns its eventual completion evidence. Native gate
completion is left to the later hook. The [testing scope policy](TESTING.md)
governs evidence reuse. Inherited run_tests/new_tests guidance does not waive
explicit acceptance.

## Member and evidence

| Member / completion commit | Delivered contract | Applicable evidence |
| --- | --- | --- |
| [37.01](../TASKS.md#todo-37-01), `5fccfba` | [Container start barriers](ENTITY-PREREQUISITES.md#container-start-barriers-3701): a dependent-only `KIND:NAME:start` boundary stored once on a sequence, milestone or release and derived for every current implementation member. | `test_start_barriers.py` (10) and `test_start_barriers_cli.py` (6) pass. They include a 15-view byte-identical no-barrier differential against pre-feature `671ed56`. An 869-test run over the 43 affected regression modules plus the new ones passed. |

Native history has exactly one completion cycle for 37.01,
`933a8974983942469adbb944a0586f27` (digest `9491920916a2…`), with a nonempty
message that records exact checks and omissions. The gate review confirms that
runtime, test and dependency inputs are unchanged since the member's completion
commit, so those results are reused rather than rerun.

## Requirement crosswalk and regression ownership

| Requirement | Concrete outcome and verification |
| --- | --- |
| Explicit `start` boundary, dependent only | `prerequisites KIND:NAME:start`, container `add`/`edit --start-requires/--start-after` and the Python `start_requires`/`start_after` arguments author it. It is refused in task fields, container gate fields and reorganization gate keys. The CLI/API parity, invalid-flag and refusal cases cover each kind. |
| Stored once; derived per member | One `start` object in container metadata; no member definition changes. Edges are derived per snapshot for planned implementation members. Joint units inherit whole, and overlapping containers give the union. Covered by the each-kind, overlap and joint-unit cases. |
| Closing gate decision | The closing or acceptance gate is not a member. It is reached through its members, and the decision is documented. Verified by the absence of a direct gate edge plus the frozen gate snapshot retaining member barrier edges. |
| Later members; no per-task edit | Add placement, container edit, move, bulk and milestone reorganization each show `barrier_changes` in previews, and the new member is blocked. Sequence member removal drops its barrier. |
| First-item move/completion; removal | A completed first item, reordering and removal leave the others blocked. Clearing the declaration unblocks all members together and restores byte-identical TASKS. |
| Refusals and cycles | Own acceptance, implementation, members and gate (including a release's committed milestone gates) refuse with `barrier_self_reference`, including when membership would pull a target in. Other cycles use the existing detector. Managed files stay unchanged. |
| Stale review and recovery | Barrier and membership changes invalidate prerequisite, milestone and release revisions. An interrupted derived-view write keeps the authoritative barrier; an exact retry is a no-op, and `sync` repairs. |
| Provenance and filtered views | `start barrier of KIND NAME` appears in `status --dependencies`, the blocked `next` refusal, `plan` (JSON and human text), delivery reports (with `outside_filter`), inspection, `Tracker` and the `Project` facade. |
| Typed prerequisites keep 31.07 meaning | `acceptance` dependents still mean only the gate. Barrier acceptance targets require recorded acceptance, and an unscoped historical checkbox is refused until it is reopened. The existing `test_entity_prerequisites*.py` owners passed unchanged. |
| No barrier, no change | The member's 15-view fixture differential is retained. This gate additionally ran 14 views of this repository's real catalogue (196 tasks, 32 sequences, milestones/releases absent) against `671ed56` source. All were byte-identical, including next, plan, delivery, dependencies, context and strict check. |
| Public examples | The five start-barrier commands in ENTITY-PREREQUISITES.md ran literally in a disposable project, with preview/apply/inspect/clear and a strict check. No completion evidence was created. |

## Decision and limits

37.01 satisfies its native criteria with applicable passing checks and no
unacknowledged regression. Projects without barriers behave as before. Gate
completion remains an explicit, separate native step.

Limits: milestone member removal through plain `milestone edit` is still governed
by the existing lost-obligation refusal, so removal is exercised through sequences
and reorganization. Barrier declarations are not separately frozen in acceptance
snapshots; the derived edges and their provenance are. One unrelated packaging
test, `test_model_documentation.test_verbatim_source_and_sdist_installed_examples`,
fails here only because `setuptools` is not installed. No full-suite,
installed-package, platform-matrix or release qualification is claimed. This
gate does not close other gates or plan the deferred ideas 32.01–32.03.

Exact gate commands, receipts and bindings are in
[gate evidence](../verification/task-G37.1/README.md).
