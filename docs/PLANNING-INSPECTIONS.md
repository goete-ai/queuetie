# Planning inspections and retained decisions — task 24.05

Planning disposition is now available consistently in ordinary inspections,
review and rejection inventories, organizational views, comparisons and retained
history. These are read-only projections from one captured tracker. They neither
plan an item nor authorize implementation or provider execution.

The [transition API](PLANNING-TRANSITIONS.md) owns deliberate planning changes.
The [scheduling guide](PLANNING-SCHEDULING.md) owns implementation eligibility.
[26.01](UNPLANNED-CAPTURE.md) implements direct unplanned capture and
[26.02](UNPLANNED-COMMITMENTS.md) exposes planned/unplanned transitions.
[26.03](UNPLANNED-REVIEW.md) adds a paged live-only review entry point and full
review reading view. Public rejection remains sequence 27.
Task 24.06 supplies [integrated foundation qualification](PLANNING-FOUNDATIONS-QUALIFICATION.md);
the [G24.1 acceptance guide](PLANNING-FOUNDATIONS-ACCEPTANCE.md) records acceptance
of all six foundation members and their regression ownership.

## Inspect the independent axes

```sh
queuetie status 01.01 --json
queuetie status 01.01 --context --json
queuetie status 01.01 --dependencies --json
queuetie status 01.01 --impact --json
queuetie status 01.01 --history --json
queuetie status --tree --json
queuetie status delivery --sequence --json
```

Task rows expose `disposition` as exactly `planned`, `unplanned` or `rejected`.
It is independent from `state` (`pending`, `done`, `removed`), `complete`,
`enabled`, `status`, `active`, `deferred`, `prerequisite_ready` and `selectable`.
Ordinary current off-plan status labels are `unplanned` and `rejected`; removed
rows still have `state: "removed"` and `status: "removed"` alongside their captured
planning value. Neither rejection nor removal certifies implementation.
Reopen-impact reports expose the addressed and affected tasks' planning and
lifecycle fields without changing the correction calculation or authorizing a
cascade.

Task/context/unit-member and sequence-member detail retain these axes alongside
raw metadata and organization. Tree rows retain organization, raw model requests
and planning/lifecycle fields without repeating full task metadata. A context's sequence closing gate also
identifies its planning value; a sequence container is not itself a task and does
not receive an invented disposition. Gate objects remain planned.

`delivery_membership` describes current obligations independently from the numeric
group, parent and retained unit association:

```json
{
  "group_gates": ["G01.1", "G01.2"],
  "sequence": {"sequence": "delivery", "position": 0}
}
```

The sequence position is zero-based. An unsequenced planned item has a null
sequence binding. Off-plan and removed identities always have empty `group_gates`
and a null sequence binding. The separate raw `metadata.requires`, `after`,
`unit`, `parent`, labels and exact model request remain available. Dependency
reports use the effective graph: dormant off-plan references do not become
implementation obligations or hypothetical successful completion.

## Review and rejection inventories

For the current review backlog use `status --review`, with a default 50-row page.
It contains only live unplanned records, including captured completed records with
that disposition; it excludes archives. `--review --id` is an explicitly requested
review stream, not a delivery recommendation. See [live review](UNPLANNED-REVIEW.md)
for filters, counts, detail/history and optional generated reading documents.
For live rejected decisions use the separate register `status --rejected`, which
adds each feature's current reason and retained decision history; see
[rejected decisions](REJECTED-AUTHORING.md#inspect-rejected-decisions).
The complete disposition inventories below retain their established archive scope
and pagination defaults.

```sh
# Complete inventories, including captured removed definitions by existing policy.
queuetie status --disposition unplanned
queuetie status --disposition rejected --json

# Live identities only, including any retained legacy completed capture.
queuetie status --disposition unplanned --state pending --state done
queuetie status --disposition rejected --state pending --state done

# Compose independent categories; repeated values within a category mean OR.
queuetie status --disposition unplanned --disposition rejected \
  --label design --model-provider unavailable-provider --parent 01.01 \
  --sort title --limit 10 --offset 0 --json
```

`--disposition` is repeatable and accepts the three exact native values. It does
not overload the lifecycle `--state` filter. `--parent` is also repeatable and
matches direct organizational children. Parent IDs or recorded aliases resolve
to canonical identities; known removed parents can match captured archived
children. A valid parent with no matching children produces an empty result.
Unknown parents fail before pagination rather than silently matching nothing.

Different filter categories combine with AND; values repeated within one category
combine with OR. Disposition and parent filters compose with lifecycle, group,
literal title/description search, labels, stored model provider, model presence
and priority bounds. Provider filtering compares the raw stored identifier and
does not discover or load a plugin. Search retains its title/description meaning;
it does not silently expand into decision reasons or completion messages.

Any filter requests inventory mode. Inventory filters do not combine with a
single addressed task, tree, sequence, context, history or dependency view.
All dispositions and lifecycle states remain inspectable under the existing
default inventory selection. Use `--state` when only live or only removed rows
are wanted. An archived rejection remains removed history, not a current review
obligation or a live delivery candidate.

## Counts, ordering and pagination

Every disposition count map explicitly includes `planned`, `unplanned` and
`rejected`, including zero values. Counts refer to task identities, including
gate tasks; joint units do not collapse identities and sequence containers do
not inflate them.

| Inventory field | Scope before page slicing |
| --- | --- |
| `total`, `totals` | Entire live and removed inventory, with unchanged lifecycle totals. |
| `disposition_counts` | All live task identities, independently of filters. |
| `removed_disposition_counts` | All captured removed identities, independently of filters. |
| `matched` | All rows satisfying the complete filter expression. |
| `matched_disposition_counts` | Matching live identities. |
| `matched_removed_disposition_counts` | Matching removed identities. |
| `displayed`, `items` | Only the requested page. |

The sum of `disposition_counts` equals the live task total. Adding all live and
removed counts equals `total`; adding the two matched maps equals `matched`.
An empty page beyond the end still reports the full counts and a null
`next_offset`. Filter normalization, stable sorting and pagination remain
deterministic within a captured snapshot. New calls observe later edits; offsets
are not persistent database cursors.

Overview counts cover the whole live project. A tree's disposition counts cover
the selected live forest/subtree; a sequence's counts cover its explicit live
members. Counts do not reinterpret completion or optional authorization.
The normal overview and generated pending views display all three live counts.
When off-plan items exist, they include an explicit **Unplanned review** section,
a separate rejected-decision count and a discovery command. Generated all-planned
views can show the zero review/rejection counts without empty sections.
Review identities remain visible until a deliberate
planning or rejection transition. Rejection does not leave an item outstanding
in the implementation queue or the unplanned review inventory.

## Current decisions and captured history

`planning_decision` is null when no applicable retained decision exists. When
present, it reports actual decision identity, reason, timing/provenance and the
addressed task's before/after change. A no-op participant in a mixed batch does
not acquire the batch's reason. An explicit reason amendment becomes the latest
applicable decision while every earlier rationale remains in history.

Normal task rows carry an addressed decision projection, avoiding repetition of
a whole batch's other tasks and publication context. `status ID --history`
retains complete planning events in `planning_history`, with explicit applied
versus no-op participation. Planning decisions always have
`completion_evidence: false`; their reasons are user assertions, not a report
that queuetie ran tests or implemented a feature.

The compact decision uses `scope: "task"`, `task`, `change` (`before`, `after`,
`changed`), `operation`, `kind`, `operation_id`, `request_id`, `reason`,
`recorded_at`, `head`, `source`, `provenance`, `applied`, `completion_evidence`
and the addressed `cycle_context`. Full history entries use `scope: "event"` and
retain the original whole-batch fields. Source is `task-state`; provenance is
`git` or `no-git` according to the actual captured HEAD. These are explicit
inspection projections, not newly allocated publication receipts.

A history entry whose decision was published inside a composed `move` (a
promotion or withdrawal placed with a sequence or milestone change) adds
`publication` (01.19). It names that transfer's `operation_id` and
`request_id`, the task's `sequence` membership change (`before`/`after`, each
`{sequence, position}` or null), and its milestone ownership change in
`milestones`. Either change is null when the task's membership or ownership did
not change. The text view prints one "Published with" line. Other entries omit
the field.

Removal history reads the archived definition and the decision applicable at
that captured lifecycle position. Later restoration, reconsideration or
rejection cannot rewrite that capture. A legacy captured definition without a
disposition means planned at that capture. Events that did not capture a
definition have an unknown historical planning value rather than borrowing the
present task's disposition; they retain the existing absence of a `disposition`
field, explained by the history evidence notice. The top-level current/captured item and its old
events therefore have distinct meanings.

JSON retains the exact stored Unicode and internal reason text. Human terminal
output escapes controls and bidirectional characters. Generated decision text
uses the existing safe presentation conventions; it cannot introduce active
markup or rewrite a catalogue. Returned nested metadata and decision objects
are detached from the captured tracker and from subsequent reports.

## Semantic comparisons

`compare` still compares definitions rather than importing another project's
execution or decision history. Existing completion, prose, metadata, order and
sequence differences remain separate. Additive disposition-bearing differences
identify the local and incoming values and preserve completion independently.
Count differences describe captured catalogue definitions, including gates.

| Additive comparison field | Meaning |
| --- | --- |
| `disposition_changes` | Shared identities with local/incoming dispositions and independent completion flags. |
| `item_changes` | Changed, added or absent definitions, with nullable local/incoming title, description, completion, disposition and raw metadata. |
| `disposition_count_changes` | Local/incoming three-value count maps only when those counts differ. |

Each item difference has `comparison_basis: "catalogue-definitions"` and
`decision_history_compared: false`. Pure order/sequence differences retain their
established ordering reports. No separate current decision is imported from the
incoming file.

An identical comparison remains empty, including absent versus explicit
`planned` metadata. It succeeds with the existing exit status; the addition of
inspection information does not manufacture a difference. Incoming definitions
without decision receipts do not inherit local reasons or provenance.

## Delivery output and verification

The implementation forecast, strict selector and ID-only output keep the 24.04
rules. An off-plan-only tracker reports no planned work and visible review or
rejection counts. `next --id` and `plan --id` still emit exactly `no_task` and one
newline when successful with no candidate, with no appended review IDs or prose.
Actual blocked/deferred planned work retains its established exit behavior.

The maintained tests exercise mixed/empty/all-rejected catalogues, composed
filters, page counts, detached snapshots, removed parents, completed history,
reason amendments, control characters and source/wrapper/installed-package
views. Run the complete maintained suite with:

```sh
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

Actual qualification and native task completion receipts are retained in the
source ZIP under `verification/task-24.05/`. These checks do not close later
acceptance gates or claim an unexecuted platform matrix.
