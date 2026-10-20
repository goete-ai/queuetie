# Labels: small cross-cutting review sets

The [runnable workflow guide](LABEL-WORKFLOWS.md) combines incremental CLI/Python
edits, bulk requests, all/any groups, generated views and completed-work review.
The [G29.1 acceptance review](LABEL-ACCEPTANCE.md) maps the three members to their
current evidence and limits; native completion owns the gate decision.

Labels classify tasks; they do not schedule them. They have no effect on identity,
priority, prerequisites, sequences, gates, selection, deferrals, completion or
note provenance. A label named `ready` or `done` has no special meaning.

## Create, replace, clear and inspect

```bash
queuetie add --title "Review catalogue publication" --labels publication-review
queuetie edit 01.01 --labels publication-review documentation
queuetie edit 01.01 --also 02.01 --labels publication-review --dry-run
queuetie status --label publication-review --state pending --sort priority
queuetie status --label documentation --label publication-review --group 01
queuetie edit 01.01 --labels
```

`add/edit --labels [LABEL ...]` replaces the complete set on each explicitly
addressed item. Omit the option to preserve existing labels; supply the option
with no values to clear them. Batch edit applies the same complete replacement
set to every named target; it does not merge, implicitly select search results,
or skip invalid identities. Labels are task fields, not sequence-container fields.
Children, sequence members and joint-work partners do not inherit one another's
labels.

`status --label LABEL` tests exact normalized membership. Repeating it means OR
by default (`--label-mode any`); `--label-mode all` requires every requested
label. Different categories combine with AND. Normalized duplicate requests
collapse. An empty requested list imposes no label restriction in either mode.
It composes with literal title/description search, priority bounds, sorting and
pagination, over both live and archived items. Unknown valid labels match zero
items successfully; there is no central registry to update or typo-based guess.
Text search itself still searches only titles and descriptions, not labels.

Normal item status and each inventory row expose a detached `labels` array in
JSON. Inventory `filters.labels` contains the normalized requested set and
`filters.label_mode` records `any` or `all`. Human
status and inventory display nonempty sets. Configured filenames and the existing
versioned success/error envelopes apply. Bash completion offers existing label
names, including names in archived definitions, through its read-only helper.

## Used labels and current-state groups — 29.02

```bash
queuetie status --labels
queuetie status --labels --label-scope live --disposition planned --state pending
queuetie status --labels --label a --label b --label-mode all --limit 10
queuetie status --labels --label-scope archived --json
queuetie status --release v1 --label a --label b --label-mode all
```

`status --labels` discovers labels actually used by matching definitions, in
normalized Unicode order. It shares inventory search, parent/group, lifecycle,
disposition, provider/presence and priority filters. `--label-scope all` is the
default; `live` excludes removed definitions and `archived` includes only removed
definitions. Scope and lifecycle intersect: live plus removed matches nothing.
An unknown valid label matches nothing; it creates no registry entry. Used
labels on matching tasks are all shown, including labels beyond those requested.
Unlabelled tasks remain in distinct task totals with no invented label group.

`total` is the number of used labels in the unfiltered scope, `matched` is the
number after filters and `displayed` is the number of groups on this page.
`limit`, `offset` and `next_offset` page label groups, after computing all totals;
inventory `sort` controls member order within each group. `task_counts` describes
all scoped tasks and `matched_task_counts` describes distinct matching tasks.
Each group's `counts` distinguishes implementation tasks, gates, lifecycle and
planning disposition. Units count distinct implementation unit keys represented
in that group, not implied membership expansion. Live and archived unit counts
stay separate even when a historical unit spelling is reused. Group counts
overlap and must not be added to infer distinct project work or acceptance.

Inventory, review, rejected and milestone/release/delivery reports accept the
same all/any mode. Delivery reports keep complete scope counts, acceptance,
coverage and outside-filter blockers even on empty pages. Label reports also
compute blockers for matching live tasks before group pagination, at the
requested [blocker detail](DELIVERY-REPORTS.md#blocker-detail-and-report-size):
by default a summary of blockers outside the filter or scope, with paths on
request. Each displayed group lists at most `member_limit` members (default
50; CLI `--member-limit N` or `--all-members`); `items_total` and the group's
counts always cover every member, and `items_truncated` says when the list is cut.
Queries never select, rewrite classifications, repair views or load providers.

The supported Python boundary uses one captured generation:

```python
from queuetie.api import Project

snapshot = Project(root).capture()
rows = snapshot.inventory(labels=["a", "b"], label_mode="all").data
groups = snapshot.label_status(scope="live", dispositions=["planned"],
                               labels=["a", "b"], label_mode="all", limit=10).data
```

Opt in to a current-state reading view in `queuetie.toml`:

```toml
[views]
labels = "views/Labels.md"
labels_filters = { scope = "live", labels = ["a", "b"], label_mode = "all", limit = 10 }
```

The optional filter table accepts the label report's ordinary arguments. Run
`queuetie sync`; its escaped Markdown links/counts and embedded JSON use the same
report as CLI/Python. Archives link to history inspection rather than a missing
live definition. Normal mutations refresh configured views; strict generated
checks detect staleness. An authoritative write followed by a view failure is
repaired with `sync`, preserving its original evidence. Output ownership, custom
paths, titles/intros and per-file atomic publication use existing view rules.
This projection is current classification, not a historical chart or saved query
system. It never changes TASKS, DONE or state as a consequence of reading it.

## Incremental edits — 29.01

```bash
queuetie edit 01.01 --add-labels review documentation --remove-labels obsolete
queuetie edit 01.01 --also 02.01 --add-labels review --dry-run --json
queuetie edit 01.01 --remove-labels
```

`edit --add-labels [LABEL ...]` and `--remove-labels [LABEL ...]` operate on each
explicit target's own current set. Python callers use the same native semantics:

```python
project.command("edit_task", {
    "ident": "01.01", "also": ["02.01"],
    "changes": {"add_labels": ["review"], "remove_labels": ["obsolete"]}
})
```

Each result is `(current labels ∪ additions) − removals`; unrelated labels on
different tasks remain different. Creation still uses complete-set `labels`.
Both inputs use the existing Unicode normalization below. Duplicate equivalent
tokens within one list collapse. An existing addition, absent removal or empty
delta list is a no-op. Additions/removals must be disjoint after normalization;
overlap is `invalid_arguments` with reason `conflicting_labels`. Supplying
`labels` replacement together with either delta field also conflicts, even if
one list is empty. Each delta CLI flag may occur once. Omission preserves the
set; only `--labels` with no values clears the entire set.

Preview uses `fields[ID].labels.before/after` and the catalogue diff to show exact
canonical changes; no-op fields are omitted. Invalid intent or targets reject
the complete request. No search result, joint-work partner or child is implicitly
edited. Labels are task fields, not container fields. Unplanned/rejected items
keep their disposition; completed tasks/gates keep their acceptance history.

Ordinary edits reload under the native writer lock before computing each delta,
preserving a cooperating writer's unrelated labels. A supplied supported API
review revision instead conflicts if its generation changed. Model validation
still runs outside the lock; mixed model/delta edits bind the label base and
refuse a changed generation before publication.

Heterogeneous proposals accept `add_labels`/`remove_labels` in an `edit` row's
`changes`. Both address the logical `labels` field: another row writing label
replacement or deltas on the same resolved task conflicts, including aliases.
Creates use `labels`; deltas on a create are unsupported. Bulk application needs
a current preview; concurrent edits produce a stale conflict. Repreview computes
against the new set. Exact retry retains normalized delta intent and native
identity; recovery recomputes from the original captured base. Legacy replacement
receipts retain their existing identity.

Only the resulting `labels` set is stored on tasks; no delta metadata, registry
or new state schema is added. Native bulk receipts retain their existing bounded
request format. Ownership, gate scope, execution dependencies, disposition and
earlier completion/acceptance evidence remain unchanged.

## Tokens and normalization

Input is a list of Unicode strings. Surrounding whitespace is trimmed. Normalize
to NFC **before** case folding and again afterward, then remove equivalent
values and sort by Unicode code point. Thus `BUG` and `bug` are one label;
`Café` and `CAFÉ` are one label; `Straße` folds to `strasse`. The two NFC steps
also preserve canonical equivalence when Greek combining marks expand during
case folding. Accents are not removed: `cafe` and `café` remain distinct.

A token starts with a Unicode letter or number. Remaining characters may also
include combining marks, hyphens, underscores or dots. Internal whitespace,
control/format characters, markup delimiters and path separators are rejected.
Use `needs-review`, not a multiword phrase. Confusable but non-equivalent Unicode
characters remain distinct. Normalization is not language translation.

Malformed API input produces `invalid_arguments`; malformed stored label data
produces `invalid_data`. Existing validation still rejects unknown task metadata
keys, duplicate JSON object keys and missing required scheduling fields.

## Ownership, preservation and comparison

Nonempty labels are stored as the optional `labels` list in a task's ordinary
metadata comment in TASKS. The original four fields remain required. An absent
list or an empty list means no labels; unlabeled catalogues need no rewrite.
Manual spelling, order and duplicate equivalents normalize in memory on reads;
inspection and `check` do not rewrite source. Add and changed label edits write
canonical sorted unique values. Clearing removes the optional key.

Label-only editing publishes TASKS through the existing lock, complete-request
validation and atomic replacement. TODO is still checked/regenerated by the
ordinary edit path, but its content does not display labels, so an otherwise
current TODO remains byte- and mtime-identical. Configured label reading views
refresh when classification changes. State and DONE are not written.
A preview shows label sets before/after and no dependency or eligibility changes.
All accepted field edits still use the existing conflict detection and recovery
rules; labels do not authorize silently reopening completed claims.

Removed definitions retain their exact original block and labels. Archived labels
remain searchable. Restoration recovers the same set with the original identity,
without reactivating selections or waits. `done` and `reopen` preserve labels;
changing a label never changes historical messages or certifies work.
`compare` reports set differences under `metadata_changes[].fields.labels`.
Order, case and canonical-equivalent spellings are not semantic differences;
missing versus empty is likewise equivalent.

No state-schema migration is involved. Catalogues containing labels require
**queuetie 0.15.0 or newer**. Earlier versions reject the additional metadata
field rather than silently ignoring it. No compatibility aliases are introduced.

## Adoption decision for 90.04

**Adopt a label set, not a custom-field framework.** The actual self-tracker
contains 39 items. A recorded `status --search publication --json` returned 22
items, mixing implementation owners with consumers, examples and verification
gates. For one focused publication review, the maintainer selected this narrower
working set across four existing sequences:

| Task | Existing sequence | Review focus |
| --- | --- | --- |
| 01.04 | integrity | Completion receipt and journal-first publication |
| 02.02 | lifecycle | Reopening catalogue claims |
| 02.03 | lifecycle | Restoring archived definitions |
| 04.01 | capture | Allocating and publishing a new identity |
| 90.03 | followups | Publishing an explicit batch of field edits |

The `publication-review` label records that **chosen review scope**, not an
exhaustive classification of every module that can write TASKS. Text search cannot
express that exact membership without changing prose; groups select whole numeric
branches; sequences imply ordering and already have single-membership constraints.
A label expresses only the independent membership needed here. The five actual
label edits and the matching filtered result are recorded through queuetie, with
before/after planning and file-preservation checks in the delivery evidence.

The unchanged original Plymux catalogue also exercises labels without rewriting
its definitions, numbered IDs or historical evidence. This demonstrates the
interface on a larger real input; it does not assert that Plymux users requested
a label taxonomy.

This evaluation was explicitly scheduled after delivered discovery, command
contract and packaging foundations. It does not depend on the missing macOS run
and does not waive the independent requirements of 07.01 or G07.1.

There are no label-specific verbs, registry, colors, hierarchy, arbitrary custom
fields, saved reports, query language, workflow rules, reminders or assignees.
Use the existing text/group/sequence views when they suffice. Labels stay optional.

## Executable verification

`tests/test_labels.py` covers normalization, malformed data, field preservation,
search intersections, archives/restoration, comparison, snapshots, concurrent
edits, publication interruption, shell completion and unchanged scheduling.
`tests/labels_scenario.py` runs the same ordinary command workflow through the
source CLI, fresh Bash wrapper and isolated installed wheel. The wheel is built
from the extracted source distribution, not the development checkout.
`tests/test_labels_integration.py` also verifies the 391-task Plymux fixture.
`test_incremental_labels.py` covers conflicts, per-target sets, no-ops, concurrent
writers, mixed model authority, exact retry/recovery and accepted classification.
The shared `incremental_labels_scenario.py` compares native CLI and supported
Python previews/results. `test_incremental_labels_workflow.py` and
`test_incremental_labels_installation.py` run it from source and an offline
sdist-built wheel without optional providers/UI. Install requirements-dev.txt
before building. Follow the [testing scope policy](TESTING.md#choose-the-verification-scope);
these focused checks establish no full-suite, platform or release acceptance.
`test_label_reports.py` owns all/any, scopes, distinct/overlapping counts,
pagination, captured API reads and preserved acceptance. `test_label_reports_cli.py`
owns actual CLI/Python/generated equality, safe links/output, view ownership,
interruption recovery and completion. 29.03 retains connected workflow
qualification; these focused checks do not establish release acceptance.

```bash
python3 scripts/test.py --pattern 'test_labels*.py' \
  --json-report /tmp/queuetie-label-tests.json
```

## Delivery boundary

The [accepted product plan](PRODUCT-EVOLUTION-PLAN.md#labels-and-grouping) reuses
this label field for the requested tags. 29.01 supplies incremental edits and
29.02 supplies explicit all/any filters, used-label discovery, summaries and
generated views. Repeated `--label` still defaults to OR. 29.03 maintains runnable
source/installed workflows; G29.1 retains the native acceptance decision.

Labels are conveniences after the [milestone foundation](MILESTONES-PLAN.md).
They never set ownership, dependencies or gate scope, promote unplanned work,
or reopen completed tasks. Filtered delivery views must still explain blockers
outside the filter. Historical label membership and progress over time are
planned separately as the `scope-history` sequence
([38.01](../TASKS.md#todo-38-01)).
