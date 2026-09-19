# Named sequences

A sequence is a **named, ordered list of individual task IDs**. It is not a
numeric group, a joint work unit, a second task catalogue, or a task executor.
Separate sequences can progress independently; explicit task prerequisites may
connect them. Sequence edges use the same planner and validation as other edges.

## Create and inspect

From an initialized project:

```bash
queuetie add --sequence delivery --title "Deliver a useful feature" \
  --description "Build the implementation, then verify its integration."
queuetie add 01.01 --title "Implement the feature" --in-sequence delivery
queuetie add 01.02 --title "Verify the integration" --in-sequence delivery
queuetie status --sequence
queuetie status --sequence delivery --json
queuetie plan
```

`add --in-sequence NAME` appends a new task and its membership in a **single
TASKS publication**. The name must already exist. Unknown names, invalid task
metadata, cycles and closed-gate violations do not create a partial task.

For existing tasks, use `add --sequence NAME --title TEXT --items ID ID ...`.
The order is exactly the order supplied, not numeric ID order, priority order or
the order of task blocks in the file. Each non-first member gets an implicit
prerequisite on its preceding member, labeled `sequence NAME` in status output.
Selection and completion enforce that prerequisite. Completion retains membership;
it does not consume or delete the task.

`status --sequence` lists all sequences. With a name, it returns the sequence's
title, description, ordered items and member statuses, total/done/pending counts,
and first pending ID. `next` in this result is the first *pending* member, not a
promise that external prerequisites, optional policy or deferrals permit selection.
An empty sequence has status `empty`, not a completed delivery claim.

These are object selectors on existing verbs; no noun command or alias was added.
`--include-optional` applies to task/planning operations, not sequence authoring.
Sequence inspection always includes its members and labels excluded optional work.

## Edit and remove deliberately

```bash
queuetie edit --sequence delivery --title "Revised delivery" \
  --description-file scope.md --items 01.01 01.03 01.02
queuetie edit --sequence delivery --items    # Clear membership, keep the container.
queuetie remove --sequence delivery --dry-run
queuetie remove --sequence delivery
```

The example edit assumes `01.03` already exists and the proposed order is valid.
`--items` replaces the complete ordered list; omitting it preserves membership.
`--description ""` clears the description. Task-only fields such as priority,
requires, after and unit are rejected on sequence operations. A sequence is not
itself completed or selected: its members own those lifecycle states.

Removing a sequence removes only its planning container and implicit order.
Task definitions, checkboxes, explicit dependencies, state and DONE survive.
Sequence names are not archived task identities and may be used again after the
container is removed. Task IDs remain subject to permanent retirement rules.

Removing a **member task** is refused until its membership is explicitly edited
out, even for a batch naming every member. This prevents silently dropping order.
After an explicit membership edit, normal task dependency/removal guards still
apply. There is no implicit cascade or automatic sequence reconstruction.

## Validation and storage

Every sequence member must be a known live task, and an item can belong to at most
one sequence. Members of a multi-task joint unit cannot be individual sequence
steps: sequence order and joint implementation are different contracts. A gate
may be a step, but its automatic group dependencies still apply.

Cycles through any combination of explicit dependencies, gates and sequence edges
are rejected. Required work cannot acquire a dependency on optional work. Completed
members must form a prefix: placing unfinished work before an already completed
member requires explicit reconciliation, never a rewritten completion history.
A sequence edit that would block current selected work is refused until selection
is explicitly cleared. Existing task-field edit semantics remain unchanged.

Sequences are stored once in the configured TASKS file:

```markdown
## Sequence delivery — Deliver a useful feature

<!-- sequence: {"items": ["01.01", "01.02"]} -->

Build the implementation, then verify its integration.
```

The slug uses lowercase ASCII words separated by single hyphens. Only `items` is
allowed in sequence metadata. Description text follows the metadata; the next
task anchor, numeric group/gate heading, or sequence heading terminates the block.
Use fenced code for literal examples of reserved syntax. Fenced examples are not
interpreted as real sequences. No new state schema or auxiliary sequence file is
needed. The JSON list is the sole authoritative membership list; TODO renders a
readable ordered pending list and progress summary.

## Publication limits

Sequence mutations use the existing project writer lock, full-graph validation,
input conflict checks, and TASKS-then-TODO publication. DONE is never written by a
sequence operation. Concurrent appends preserve all members; lock acquisition
order decides their order, with no claim of deterministic process scheduling.

After failure before TASKS replacement, repeat the operation. After TASKS succeeds
but TODO fails, inspect status and run `sync`. Repeating an unchanged edit is
idempotent, while repeating an already-created name is a duplicate error and
repeating an already-removed name is an unknown-name error. Previews do not write
files or finish pending recoveries. This retains the per-file atomicity and
noncooperating-editor limitations documented in [architecture](ARCHITECTURE.md).
