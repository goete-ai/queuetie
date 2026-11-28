# Named sequences

A sequence is a **named, ordered list of individual task IDs**. It is not a
numeric group, a joint work unit, a second task catalogue, or a task executor.
Separate sequences can progress independently; explicit task prerequisites may
connect them. Sequence edges use the same planner and validation as other edges.

Use the [public `move` command](SEQUENCE-MOVE-CLI.md) to transfer existing tasks
across sequences or reorder an exact block atomically, with explicit original
positions, destination and companion consent. The [transfer design](SEQUENCE-TRANSFERS.md)
remains the shared engine contract. The existing operations below edit one sequence
at a time; separate detach/add edits do not form one atomic transfer proposal.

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

For example, `items: [A, B, C]` supplies `B requires A` and `C requires B`
without separate authored edges. Explicit task prerequisites can add constraints
within or between sequences; sequence containers have no dependency field today.

`status --sequence` lists all sequences. With a name, it returns the sequence's
title, description, ordered items and member statuses, total/done/pending counts,
and first pending ID. `next` in this result is the first *pending* member, not a
promise that external prerequisites, optional policy or deferrals permit selection.
An empty sequence has status `empty`, not a completed delivery claim.

These are object selectors on existing verbs; no noun command is added.
`--epoch` and `--series` are synonyms for `--sequence`, including on `done`.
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
selected as one work unit: its members own lifecycle states. An explicit closing
gate supplies the sequence closure and its supporting commentary, as below.

Removing a sequence removes only its planning container and implicit order.
Task definitions, checkboxes, explicit dependencies, state and DONE survive.
Sequence names are not archived task identities and may be used again after the
container is removed. Task IDs remain subject to permanent retirement rules.

**Renaming (47.05).** `queuetie rename --sequence OLD=NEW` renames sequences.
It can rename several at once (including swaps) and can be mixed with
`--release` and `--milestone` in one call. Members, order and prose are
unchanged. The rename rewrites typed `sequence:` references and start barriers,
advances the sequence's epoch (the old name's epoch is kept, so a later
sequence reusing it is a new incarnation), and records one `renamed`
scope-history event. A sequence whose final gate is complete, or whose name an
accepted closure records, is refused until those gates are reopened. See
[container renames](CONTAINER-RENAMES.md).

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
sequence definition operation (`add`, `edit`, or `remove`). Explicit closure uses
the ordinary gate-completion journal transaction. Concurrent appends preserve all members; lock acquisition
order decides their order, with no claim of deterministic process scheduling.

After failure before TASKS replacement, repeat the operation. After TASKS succeeds
but TODO fails, inspect status and run `sync`. Repeating an unchanged edit is
idempotent, while repeating an already-created name is a duplicate error and
repeating an already-removed name is an unknown-name error. Previews do not write
files or finish pending recoveries. This retains the per-file atomicity and
noncooperating-editor limitations documented in [architecture](ARCHITECTURE.md).

## Close an epoch with supporting commentary

A roadmap **epoch** or **series** is a named sequence. Its description is already
first-class text, separate from its ordered items. Keep the epoch scope and
shared requirements in that description, and put its acceptance contract in an
ordinary gate task as the **final sequence member**:

```bash
queuetie add --epoch delivery --title "Deliver the feature" \
  --description-file epoch-scope.md
queuetie add 01.01 --title "Implement" --in-sequence delivery
queuetie add G01.1 --title "Integration acceptance" \
  --description-file acceptance.md --in-sequence delivery
queuetie done 01.01 --message-file implementation-evidence.md
queuetie done --epoch delivery --message-file integration-evidence.md --dry-run
queuetie done --epoch delivery --message-file integration-evidence.md
queuetie status --epoch delivery --json
queuetie status G01.1 --history
```

`done --sequence NAME`, `done --series NAME`, and `done --epoch NAME` complete
only that final gate. They never mark unfinished members complete. The gate must
already exist as the final member; empty and ungated sequences refuse explicit
closure. All normal gate/group, sequence-order and external prerequisites apply.
An optional gate requires `--include-optional`. This reuses a single task identity,
completion cycle and evidence journal, not a parallel epoch status bit.

The description remains unchanged at closure. Supporting commentary accepts
`--message`, `--message-file` (including stdin), or explicit `--editor`, with the
same conflict protection and text validation as ordinary completion. Explicit
`--no-message` retains the normal visibly omitted-evidence record; it must not be
mistaken for a passing acceptance report. Attach later observations using
`note G01.1 ...`; never edit old completion evidence.

Sequence status includes `closure`: null for an ungated sequence, otherwise the
closing `gate`, `closed`, prerequisite `ready`, and `history_task` for the full
commentary. `ready` describes prerequisites, not permission to start deferred or
optional work. An ungated sequence whose members are done retains its historical
`status: done`, but has no explicit acceptance/closure record.

The gate is resolved under the completion writer lock. Preview writes nothing;
exact retries with the same message preserve one cycle; different commentary
requires an explicit correction rather than silently changing history. Interrupted
closure has the same evidence-first recovery receipt as task completion: retry the
exact `done --epoch` request or use `sync`. Editor sessions validate the sequence
and final gate again before publication. Reopening a member requires explicitly
reopening affected completed gates; old commentary remains in history. Reclosing
records a new gate cycle. Adding new members before a closed gate is refused by
the existing completed-prefix/closed-gate rules; revise and reopen deliberately.

## Generated roadmap views and the completion journal

The configured `done` file is the **authoritative completion journal**, not a
throwaway view. Native optional `[views]` configuration generates full reading
views separately. Set `done = "COMPLETIONS.md"` and
`todo = ".queuetie/QUEUE.md"` before assigning `TODO.md`, `DONE.md` and
`DEFERRED.md` to the pending/completed/deferred outputs. Native lifecycle writes
and `sync` regenerate them; `check --generated` checks the same renderer.
No project-specific renderer, private `Tracker` imports, migration backups or
hash manifest are necessary. See [native workflows](NATIVE-WORKFLOW.md).

Sequence descriptions and gate requirements remain canonical data. Current gate
completion commentary is rendered from the managed journal; notes cannot certify
completion and reopened cycles do not reuse old acceptance. Imported historical
completion must be labelled as such in project documentation or view preamble,
not represented as a new test run. Preserve its provenance separately.

<a id="planned-milestones-entity-prerequisites-and-size-policy"></a>
## Milestones, entity prerequisites and size policy

The delivered [milestone model](MILESTONES.md) keeps sequences ordered and supplies
unordered explicit delivery membership with its own acceptance gate. A task may
belong to both a sequence and a milestone; milestones can span sequences and
include complete joint units. Their membership order creates no dependency.

Group 31 also supplies [typed entity prerequisites](ENTITY-PREREQUISITES.md)
among tasks and declared sequence, milestone and release acceptance boundaries.
An entity used as the dependent constrains its acceptance gate, not the start of
every member. An explicit sequence implementation-complete reference expands the
bound member scope; acceptance requires a declared closing gate. Both use the
same graph and preserve actual sequence edges.

A gate stays one acceptance record with zero to N extra verification-task
prerequisites. Those tasks can themselves be organized using sequences or
milestones. All currently supported legacy formats must remain readable without
changing their meaning or rewriting on read; legacy group-gate conversion is
explicit. This work does not reinterpret the existing sequence named `release`
or make `--epoch` a release selector.

Group 30 supplies [optional project sequence size policy](SEQUENCE-SIZE.md).
Its disabled defaults, warnings and explicit admission enforcement preserve
sequence ordering, closure and recovery under the contracts described above.
The [G30.1 review](SEQUENCE-SIZE-ACCEPTANCE.md) records applicable member evidence;
native gate completion remains separate.
