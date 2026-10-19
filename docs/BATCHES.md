# Explicit sets, not batch scripts

Use `edit ID --also ID ...` to apply **the same explicitly supplied fields** to a
named set of live items. Every other field remains unchanged. This adds no verb,
query language, wildcard expansion, custom-field system, or new state schema.

```bash
queuetie edit 01.01 --also 01.02 01.03 --priority 5 --dry-run --json
queuetie edit 01.01 --also 01.02 01.03 --priority 5
printf '%s\n' 'Shared acceptance criteria.' |
  queuetie edit 01.01 --also 01.02 --description-file -
```

The primary ID comes first; `--also` requires at least one further ID. The flag
may repeat, accumulating targets. Duplicates (including the primary ID), malformed
IDs, missing items, and removed identities are errors, never silently skipped.
Restore a removed identity explicitly before editing it. No status filter or
search result implicitly authorizes a change. A shell expands its own globs before
queuetie sees arguments; queuetie itself accepts only explicit numbered IDs and
has no wildcard-matching mutation mode.

## Scope and field rules

The available fields include title, description, priority, `requires`,
`after`, joint-work `unit`, parent, aliases, labels and model requests. Lists
**replace**, not append to, each addressed
item's metadata. `--requires` or `--after` without values clears that list;
`--clear-unit` clears unit membership. An explicitly empty description clears it.
A shared `--title` deliberately gives every target the same title. Use separate
commands for different values on different items.

Label edits additionally accept `--add-labels`/`--remove-labels`, or Python
`changes.add_labels`/`remove_labels`. Deltas compute separately against every
explicit target's current normalized set; unrelated classifications survive.
They cannot combine with `labels` replacement or overlap one another after
normalization. Empty/existing additions and absent removals are no-ops. See
[incremental labels](LABELS.md#incremental-edits--2901) for preview, concurrency
and heterogeneous proposal rules.

Descriptions may be inline, a UTF-8 file, or stdin (`--description-file -`). Input
is acquired once before taking the writer lock. `--also --editor` is rejected
before project discovery: a single prefilled draft cannot safely represent several
independent descriptions and revision tokens. Author a shared file instead.
`--also` cannot address sequence containers; sequence membership/order continues
to use `edit --sequence NAME --items ...`.

Pending and completed tasks, active/deferred tasks, and excluded optional tasks
can be edited. Editing does not complete, select, enable or undefer anything.
The existing work-unit, sequence, gate and optional-policy graph constraints
still apply. A new unmet prerequisite of an already-completed claim is rejected,
including an inherited prerequisite of an unedited completed joint-unit peer.
Use `status ID --impact` and explicitly `reopen` the affected set first; editing
is not permission to silently invalidate completion claims.

All replacements are computed against one captured catalogue, and the **final
combined graph** is validated. There are no per-item intermediate publications.
For example, mutually dependent members can move together from one joint unit to
another even if moving either one alone would temporarily create a dependency cycle.

## Preview and publication

`--dry-run` uses the same target resolution, field replacement and final graph
validation as execution. Its `tasks` is exactly the requested set. `fields`,
`catalogue_diff`, dependency changes, and eligibility changes describe actual
consequences, including consequences for unedited dependants. Preview neither
creates a missing lock nor changes files or reserves identities. Applying later
recaptures and revalidates inputs; a preview does not reserve a generation.

Execution takes the existing writer lock, reloads the project, validates every
member and the proposed graph, then publishes:

1. One atomic replacement of the authoritative catalogue containing **all** edits.
2. The regenerated TODO using the configured forecast length.

State and DONE are not written. Existing progress notes, deferral history,
selections, completion cycles, task IDs, sequence definitions and unedited text
remain intact. The state schema does not change, even in an older project.

This is not a multi-file filesystem transaction. Before catalogue replacement,
an interruption leaves the old set; after replacement, the entire new set is
present. A TODO interruption can leave a stale view, but never half the target
set edited. The structured error includes the target set, conservative publication
status, and recovery guidance. Inspect the set, then run `sync` to regenerate the
view from the catalogue **without reapplying fields over later edits**. Repeating
the same edit on an unchanged project is also idempotent, including no-op mtimes.

No additional receipt is needed: there is only one authoritative file mutation,
with no state/journal transition to coordinate. The existing removal, completion,
and lifecycle receipt protocols are unchanged. An outstanding receipt blocks
unrelated edits and previews with `recovery_pending`; they never finish somebody
else's operation. Noncooperating editor changes observed before a publication are
reported as conflicts, not overwritten. As elsewhere, an editor ignoring locks can
race the final compare/replace window; arbitrary network-filesystem guarantees
are not claimed.

## Existing explicit transitions

`remove ID [ID ...]` already validates an explicit set and uses its archive/recovery
receipt. `reopen ID --also ID ... --reason TEXT` already requires exactly the
completed claims affected by that reopening, with no implicit cascade. These are
not replaced by a general batch command. Restoration remains one identity at a
time. `done` remains **one task, one explicitly supplied completion message**
(or `--no-message`); this release does not copy evidence across tasks or execute
a series of commands as a transaction.

## Machine interface and verification

Single-item edit retains its item-status result. With `--also`, `data` contains
`operation: "edit"`, `result: "ok"`, ordered `tasks`, matching per-item status
objects in `items`, `current`, and nullable `head`. The enclosing JSON contract and
exit codes are unchanged. Python callers use the same `edit_task` entrypoint with
keyword-only `also`; its returned snapshot exposes `edited_tasks` and, for a
preview, `preview`. No compatibility entrypoint or alias is introduced.

`tests/test_batch_edits.py` covers all-request rejection, UTF-8/CRLF, input timing,
no-op retries, final-graph-only validation, completed claims, explicit diamond/
sequence/gate corrections, optional and removed items, concurrent writers,
conflicting editors, and both sides of each publication boundary.
`tests/batch_scenario.py` runs the same history-preserving public workflow through
the source CLI, fresh source wrapper and isolated wheel built from the sdist.

## Heterogeneous bulk API

The [supported Python API](PYTHON-API.md) extends existing callable operations
with a supported proposal interface for
different per-item values, planned task creation and ordinary sequence changes.
It also composes the typed [milestone reorganization](MILESTONES-PLAN.md#bulk-reorganization-and-migration)
owned by 31.06 and entity references from 31.07. Group 31 delivers these domain
operations first; Group 28 reuses them through the supported general API.

A delivery proposal can change membership, ownership and gate prerequisites in
one validated final graph, with explicit accounting for removed obligations and
affected accepted claims. Only explicitly named companion reconciliation actions
can clear affected selection/holds, acknowledge gate changes, reopen claims or
withdraw commitments through existing operations. Generic field edits imply none
of those decisions. Completion and unrelated retirement/restoration or disposition
workflows remain separate operations with their existing evidence requirements.

The delivered bulk API reuses native preview, freshness, publication and recovery;
a loop of independent edits does not constitute one bulk proposal. `edit --also`
continues to apply one same-change-set to explicit tasks.
