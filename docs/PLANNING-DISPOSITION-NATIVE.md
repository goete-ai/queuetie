# Native planning-disposition storage — task 24.02

This guide records the storage increment. The current runtime also includes
[auditable transitions](PLANNING-TRANSITIONS.md) from 24.03 and
[planned-only scheduling](PLANNING-SCHEDULING.md) from 24.04.

## Implemented representation

A task's optional `disposition` lives in its existing `<!-- task: ... -->` JSON
metadata, beside the required scheduling fields. The only valid values are the
exact strings `planned`, `unplanned`, and `rejected`. Missing metadata means
planned. No coercion, case folding, whitespace trimming or Unicode lookalike
normalization is performed. Null, numbers, booleans, arrays, objects, duplicate
keys (including escaped spellings), malformed comments and reserved lookalikes
`planning_state`/`planning_disposition` fail structural validation.

Canonical metadata serialization omits `disposition: planned`; it writes either
off-plan value explicitly. This only affects a metadata span already being
rewritten by an actual edit. A read, sync, no-op or description-only edit does not
rewrite an explicit planned field. Unrelated blocks, line endings, raw model
specifications, prose and file modes retain existing preservation guarantees.
The serializer validates first and does not mutate the caller's mapping.

TASKS is the sole current authority. There is no new state-file map, alternate
catalogue, checkbox meaning or synthetic completion. State schemas 2–7 and their
existing upgrade rules are unchanged. The schema-8 planning events/receipts
specified in 24.01 are not implemented here. A raw off-plan block can be parsed
and adopted for storage tests without fabricating an author or decision event.

## Captures, history and identity

The shared validated task type exposes `Task.disposition`. `status ID --json`,
archived inventory records and task-history summaries expose the effective value;
raw metadata remains distinguishable from the implicit default. Detached result
objects remain detached. Project snapshots use their captured catalogue and
state, not a subsequent disk read.

Removal already stores a complete source block. Its validated disposition travels
with that block through retirement, pending-publication recovery and restoration.
There is no redundant archive field. A removal-history row reports the value in
that particular removal event's block, even after restore, reconsideration by an
external edit or another removal. A historical captured block lacking the field
means planned at that capture. Invalid archived or historical blocks are rejected,
not repaired from the live task.

Legacy note, completion, reopen and restore event records do not all contain task
definitions. They gain no guessed disposition, and old notes/cycles are not
regenerated. Current summary state must not be mistaken for a statement about
those uncaptured historical definitions.

IDs, aliases, descriptions, labels, organizational parent edges, exact model
requests and recorded notes/completion cycles remain independent. The storage
layer adds no provider lookup, trust read, model worker or model API request.

## Comparisons and publication guards

`compare` reports changed dispositions only under `metadata_changes`, not prose
or completion. Missing and explicit planned are semantically equal. Shared
proposal field comparisons normalize this default, so canonical spelling changes
do not introduce a phantom disposition delta.

Model-authoring revision identity includes the addressed task's effective
disposition even when only its model pair is being edited. A changed disposition
between preflight and publication causes a conflict without publishing the model
edit; the external change is preserved. An independent task's change can still
be recaptured. Existing editor revisions bind exact task bytes, which is stronger
than semantic comparison and remains intentional.

## Increment boundaries and later foundations

The complete planning contract spans multiple tasks. The original 24.02 increment
stored values without changing scheduling. Task 24.03 subsequently added decision
events, consistency and explicit gate/unit reconciliation. Task 24.04 now excludes
off-plan items from implementation and effective delivery scope, while preserving
legacy captured evidence. `edit` has no disposition field and cannot bypass the
transition API. Task 24.05 adds [full inspections](PLANNING-INSPECTIONS.md),
summaries and separate review/decision inventories; public workflow sequences
retain their original obligations.

## Maintained verification

- `test_disposition_storage.py`: exact grammar, canonical defaults, provider-free
  parsing, localized writes and invalid edits that publish nothing.
- `test_disposition_lifecycle.py`: captures, old archives, repeated retirement,
  detached results, completion/notes preservation and injected recovery failures.
- `test_disposition_revision.py`: all semantic value pairs, preview defaults,
  stale target rejection and independent edit preservation.
- `test_disposition_storage_integration.py`: the shared CLI workflow against
  source and a fresh/reused wrapper. `test_distribution.py` runs the same scenario
  against an isolated installed wheel built from a verified source distribution.

Run the focused cases with `python3 -B scripts/test.py --pattern
"test_disposition_*.py" --json-report /tmp/queuetie-disposition-tests.json`, or run
all tests by omitting `--pattern`. The task's finite qualification receipts are
in `verification/task-24.02/`; unexecuted platform gates remain open.
