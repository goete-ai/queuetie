# Fresh planning with required milestone ownership

This is the record of unmerged commit b5fce74 (2026-10-28), whose `Task: 31.06`
trailer was stale. Task 01.19 merged it, added sequence placement, the explicit
rejected-source rule, the combined preview and history views and retained
receipt coverage, and reran its evidence. See
[MILESTONE-REORGANIZATION.md](MILESTONE-REORGANIZATION.md#explicit-companion-actions)
for the current contract.

On 2026-10-28, scheduling Plymux task 11.116 exposed an authoring dead end at
Queuetie `6b5d0edaada80f1ebb49f56fa9d9aca37d17cfab`: standalone promotion
failed `missing_owner`, milestone membership failed `off_plan_member`, and a
combined proposal rejected the explicit promotion before checking its final graph.
The task and its history had to survive; relaxing required ownership was not an
acceptable workaround.

The repair permits an explicit transition to `planned` in a standalone `move`
proposal with `delivery`. The existing transfer machinery stages that transition
and the owner together, validates their final graph, and records the original
planning child within its recoverable publication. No storage schema, implicit
promotion, default scheduling or heterogeneous bulk API contract changes.
Off-plan-to-off-plan reconsideration remains a separate operation.

## Original verification (b5fce74)

On the pinned source plus this repair, the following command passed **110 tests**
in 156.999 seconds:

```sh
PYTHONPATH=src:tests python3 -m unittest -v \
  test_milestone_promotion \
  test_milestone_reorganization \
  test_milestone_reorganization_publication \
  test_sequence_transfer_composition \
  test_sequence_transfer_composition_publication
```

The five new tests cover unplanned and rejected promotion, required owner and
explicit intent, graph refusal, unchanged identity/history/active selection,
CLI/Python parity, stale review and conflicting retry keys, and recovery after
three interrupted publication points. Existing modules retain broader ownership,
completed-claim, competing-writer and publication-boundary checks. An initial run
found a new test's invalid assumption that the public preview exposed a catalogue
field; the corrected test compares the complete public preview objects.

`PYTHONPATH=src python3 -m queuetie check --generated --strict-evidence` passed
with 223 tasks, 223 work units, 34 sequences, 231 managed journal records, zero
cycles and no warnings. `git diff --check` passed. No full-suite, distribution,
platform or release acceptance is claimed, and no completed task record changed.

The command transcript is retained with the parent Plymux planning verification;
this document keeps the useful reproduction and scoped result if disposable logs
are reclaimed. Usage and consent requirements are in
[MILESTONE-REORGANIZATION.md](MILESTONE-REORGANIZATION.md).
