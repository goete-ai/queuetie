# Catalogue discovery

`status` describes what exists. `plan` recommends pending work; inspection never
selects, completes, restores, or reorders anything.

## Inventory

```bash
queuetie status                  # compact project summary
queuetie status --all            # every live and removed identity
queuetie status --all --json     # complete, structured inventory
queuetie status 01.01            # one item, with the same inventory fields
```

Inventory includes optional items without requiring `--include-optional`.
That flag changes their eligibility, not their existence or the inventory totals.
Every identity appears once, even in a joint work unit. Groups and sequences are
not counted as tasks. Default order is live catalogue order, followed by archived
items ordered by removal timestamp and then natural numbered ID.

A row's `state` is exactly `pending`, `done`, or `removed`. Its separate `status`
label is `ready`, `blocked`, `active`, `deferred`, `excluded`, `done`, or `removed`.
Task 24.05 also exposes `disposition` independently, with off-plan status labels
`unplanned` and `rejected`, compact actual decision evidence and effective
`delivery_membership`. See [planning inspections](PLANNING-INSPECTIONS.md) for
current/captured semantics and full live/archive disposition counts.
Independent boolean attributes expose eligibility even when several conditions
coexist: `prerequisite_ready`, `deferred`, `active`, `enabled`, and `selectable`.
A completed member of a still-active joint unit is not itself active. Optional
pending work can be prerequisite-ready while policy excludes its selection.

Removed rows retain description, priority and metadata, and carry an `archive`
with `removed_at`, `at_commit`, and the archived `complete` flag. For these rows,
`complete` describes the archived version and `current_complete` is null: there is
no live completion assertion. Archived dependencies and unit metadata describe
history, not current scheduling edges; current blockers/deferrals/members are
empty and sequence/position are null. Restoration does not silently recreate a
sequence membership. A removed item can never enter `plan` through inspection.

JSON reports contain `items`, `total`, `matched`, `displayed`, `totals` by lifecycle
state, ordering and pagination fields. Empty results are successful, with an empty
items list and zero displayed/matched counts. Inventory and normal item status
use the same detached row representation and a single captured project snapshot;
no files are repaired or written by these reads.

## Finding tasks

```bash
queuetie status --search "focus repaint"
queuetie status --state pending --group 03 --sort priority
queuetie status --state done --state removed --search "parser" --json
queuetie status --min-priority 0 --max-priority 30 --limit 5 --offset 0
queuetie status --disposition unplanned --state pending --state done
queuetie status --disposition rejected --parent 01.01 --label design --json
```

Any filter, sort, limit or offset requests inventory mode; `--all` requests that
mode without requiring a filter. `--all` can also be narrowed with filters.
An item ID, `--sequence`, `--context`, `--history` or `--impact` cannot be combined
with inventory flags. Those modes inspect an individual object, not a collection.

Search matches a literal substring in either the title or description, **not**
metadata, IDs, sequence descriptions or completion messages. It normalizes Unicode
to NFC and applies Unicode case folding (so `STRASSE` matches `Straße`, and
composed/decomposed `café` match). Accents are not stripped, whitespace is not
collapsed, punctuation is literal, and there is no regex mode. A blank search is
an error. Archived descriptions are searched exactly like live descriptions.

Repeated `--state` values form a union, as do repeated `--group` values. Distinct
filter categories combine with AND. The same rule applies to repeatable
`--disposition` and direct-parent `--parent` filters. Parent aliases resolve to
canonical live/removed identities; matching uses each definition's actual
captured parent. State is lifecycle state only: use `pending`
for work that may be ready, blocked, active, deferred or excluded; `blocked` is
not a lifecycle state. Without a state filter, all three lifecycle states are
included. Groups must be ASCII two-digit IDs that occur in at least one live or
archived item. An unknown group is an error rather than a silently empty result.
A known group with no tasks in the requested state returns an empty success.

Priority bounds are inclusive nonnegative integers. Minimum greater than maximum
is an error. Smaller priority numbers are more urgent, but `status --sort priority`
does not simulate dependencies or recommend work. Sort choices are:

- `catalogue`: live document order, then archives by removal timestamp and ID.
- `id`: numeric group, implementation before gate, then natural numbered components;
  raw spelling breaks leading-zero ties, and no number is rounded or truncated.
- `priority` or `title`: ascending number or normalized case-folded title, with
  catalogue/archive order breaking ties.

`--limit` must be positive; `--offset` must be nonnegative. Filter first, sort
second, slice last. JSON `matched` is the pre-slice count, `displayed` is the
returned count, `total` and `totals` always describe the full inventory. Repeat the
same query with JSON `next_offset` (or the human-output hint) to continue; null
means no later page. An offset beyond the end is a successful empty slice. Pages
are not a database cursor: intervening edits can change subsequent results.
All defaults and normalized filters are reported in JSON, and no output is
silently truncated unless a limit is explicitly requested.

## Dependencies and completion consequences

```bash
queuetie status 03.01 --dependencies
queuetie status 03.01 --dependencies --json
```

This item view exposes effective prerequisites, current blockers, direct and
transitive dependants with deterministic shortest paths, and named sequence
position. `next_pending` is the first currently unfinished member of that
sequence, not the lowest-numbered ID or necessarily a selectable task. The
hypothetical next member is reported separately. A single path explains
reachability; it is not a claim that all other prerequisites are satisfied.

Relationship kinds are the planner's `requires`, `after`, `group implementation`,
`final group gate`, and `sequence NAME`. Joint partners inherit external
requirements, with each edge identifying the member that declared it. Internal
joint-unit references are shown separately as nonblocking; they do not become
false readiness barriers or cycles in the dependency view. Completed dependants
remain structurally visible, but cannot be advertised as new pending work.
Removed tasks have no live edges, even if their archived metadata contains IDs.

The `hypothetical_completion` section simulates **only the addressed pending
checkbox**, using the planner's actual blockers and deferrals. It does not
complete partners, other prerequisites or transitive dependants; it does not age
Git deferrals or override optional policy. `allowed_now`, `blockers`,
`policy_excluded` and `reason` separately state whether that completion can
currently be requested. After-values are conditional, not actual transitions.
A done/removed item produces no new ready work. Completing an item still requires
a message or an explicit `--no-message` invocation.

`newly_prerequisite_ready_units` can include deferred or excluded optional units.
`newly_selectable_units` cannot. Already-ready independent units are not newly
unblocked. A dependant that still needs a second prerequisite retains that blocker;
a transitive path does not promise immediate readiness. Counts and output are by
work unit when describing readiness, but each dependant task appears only once.
The existing `done` prerequisite check includes every joint member's external
requirements, while planning evaluates still-pending members; the explanation
reports the completion barrier separately rather than changing either behavior.

`--dependencies` is read-only inspection of a completion hypothesis.
`--impact` instead calculates the explicit completed claims that must be named
when **reopening** a completed item. Neither view authorizes or performs a cascade.
Neither combines with collection filters or the other individual views.

## Cross-cutting label membership

`status --label LABEL` filters the optional normalized label set across live and
archived tasks. Repeat for OR, combine with search/state/group/priority for AND.
Unknown valid labels match nothing. Labels do not feed the planner; see
[LABELS.md](LABELS.md) for the exact set and normalization contract.

## Organizational tree (0.20.0)

`status --tree` shows all live organizational roots and descendants, including
completed/optional tasks. `status ID --tree` selects one subtree. Siblings follow
catalogue order. This view does not traverse scheduling edges and cannot combine
with inventory filters or another item view. JSON is flat preorder with parent,
children and depth fields, supporting arbitrarily deep forests. Normal status
and inventory also expose parentage. See [parentage](HIERARCHY.md).

## Model requests (13.05)

Task rows now expose a detached `model_override` pair or null in addition to the
existing metadata object. `--model-provider PROVIDER` matches exact raw provider
identifiers (repeat for OR); `--has-model` and `--no-model` select presence/absence.
All imply inventory mode and compose with existing filters before sorting/paging.
A valid provider with no matching definitions returns empty success; no registry
or plugin is loaded. Provider-plus-no-model is an argument error. Literal search
remains title/description-only. See [raw model inspection](MODEL-INSPECTION.md)
for the complete report, comparison, escaping and generated-view contract.

## Tracker inspection versus provider discovery

The inventory above reads task data, not provider code. Native model pairs remain
exact raw metadata unless a supported report explicitly uses `--resolve-model`.
A missing validator does not change readiness, filtering or lifecycle state.
[Native models](NATIVE-MODELS.md) explains raw versus resolved reports and checks.

`providers list/show` uses metadata-only [provider discovery](PROVIDER-DISCOVERY.md):
all five bundled implementations are found relative to the running package, never
CWD or a sibling project. Extra user/project roots and installed entry points
cannot remove the bundled root; disabled candidates remain visible. Listing,
installation and bindings are not approval. `show --review` captures bytes;
`show --load` and `check` deliberately execute independently authorized code.

For a missing plugin, compare the reported interpreter, installed distribution,
bundled location, captured `--root`, optional-source switches and disabled/binding
settings in that same CLI environment. A source launcher's private venv is not
another shell's installed interpreter. [Configuration](CONFIG.md) and
[the author workflow](PROVIDER-AUTHORING.md) show safe diagnosis and approval;
do not broaden trust or execute candidate imports just to discover metadata.
