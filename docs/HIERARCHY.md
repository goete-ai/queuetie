# Organizational parents and trees

An item may have one parent, which may have its own parent, and so on. Parentage
forms a forest: every item is a root or belongs beneath exactly one parent.
There is no configured depth limit. Validation and traversal use iterative
algorithms, not the Python call stack. Any finite hierarchy that fits available
memory and output resources is admissible. Self-parenting and longer cycles are
rejected before publication, with the actual cycle reported.

**Parentage is organization only.** It does not create a prerequisite, sequence,
joint work unit, completion barrier, completion roll-up, inherited deferral,
priority, optional policy, or selection rule. Existing `requires`, `after`,
sequence ordering and automatic numeric-group gate rules remain independent.

## Create, move and detach

```bash
queuetie add 01.01 --title "Parent"
queuetie add --parent 01.01 --title "Child"        # 01.01.01
queuetie add --parent 01.01.01 --title "Grandchild" # 01.01.01.01
queuetie add 02.77 --parent 01.01 --title "An independently numbered child"
queuetie edit 02.77 --parent 01.01.01
queuetie edit 02.77 --clear-parent
queuetie status --tree
queuetie status 01.01 --tree
```

`add --parent` now persists a real relationship. When the new ID is omitted,
the existing allocator also uses the non-gate parent's ID as a numeric prefix.
Explicit IDs can be combined with `--parent`, including a parent from another
group. `--group` remains an automatic-ID selector, mutually exclusive with both
an explicit ID and `--parent`. Gate IDs remain explicitly allocated: use an
explicit new ID or `edit --parent` to organize an item beneath a gate.

Parent operands accept explicit aliases, resolved under the writer lock to a
canonical live task ID. Completed and optional tasks may be parents. Only the
organizational relationship is changed: moving an existing item never renames
its ID, relocates its canonical block, or changes its numeric group. Descendants
move with their existing parent chain; their own metadata is not rewritten.

`edit ID --also OTHER ... --parent PARENT` sets the same parent on an explicit
set, validating the complete proposed forest before replacing the catalogue.
`--clear-parent` makes that set roots. These options are mutually exclusive and
are not sequence-container fields. Dry runs use the same validation and do not
write, reserve IDs or launch an editor. A parent-only edit leaves task-state and
completion-journal bytes unchanged. Repeating the same successful assignment or
clear is a byte-and-mtime no-op when generated views are fresh. A first clear may
normalize an explicitly stored `"parent": null` by omitting that key; both
representations mean a root.

Adding or replacing an edge can fail with a reported parent cycle. Self-parenting
and longer cycles reject the whole change; a rejected replacement retains the
old parent. Clearing an edge removes only that relationship, not either item or
its descendants, and cannot create a parent cycle.

An external editor may stay open while another process writes. The parent
operand and its canonical identity are bound when the editor starts. If that
binding disappears or changes before publication, queuetie rejects the operation
as a `conflict` and keeps the draft rather than silently choosing a different
parent. Unrelated parent prose edits remain allowed. The final current forest
is still validated under the writer lock. Existing target-editor revision and
publication conflict checks remain in force.

## Two independent graphs

```bash
# Organization: child belongs beneath parent.
queuetie edit 01.01.01 --parent 01.01
# Scheduling: parent waits for child only because this dependency is explicit.
queuetie edit 01.01 --requires 01.01.01
```

This is valid: the organizational graph and dependency graph have opposite edges,
but neither graph contains a cycle. They must not be combined for cycle checks.
Conversely, an actual dependency cycle is still rejected regardless of parentage,
and a parenthood cycle is rejected even when the dependency graph is empty.

Completing a normal parent with unfinished children is allowed when its actual
prerequisites permit it. Completing a child does not complete its parent. Neither
reopening nor deferring an item propagates through its organizational children.
Gate and sequence behavior continues to follow the existing scheduling contract,
not organizational parentage.

## Persisted format and compatibility

The existing four scheduling fields are unchanged. `parent` is an optional field:

```json
{"requires": [], "after": [], "priority": 100, "unit": null, "parent": "01.01"}
```

Omitted `parent` and `"parent": null` both mean a root. A non-null value must be a
canonical numbered ID of a live task, not an alias, list, gate-group shorthand or
arbitrary string. Parent existence and cycles are validated whenever a complete
catalogue is loaded, including reads, `check`, `init`, `sync`, comparison and
proposed mutations. The state schema and JSON envelope version do not change.
Older queuetie runtimes do not understand the new optional metadata key: use
0.20.0 or later for catalogues that adopt parentage.

Existing catalogues remain valid and are not migrated or rewritten on read.
**No parent is inferred from dotted IDs**, Markdown indentation, title, group,
prose links or dependencies. Before 0.20.0, `add --parent` only allocated a dotted
ID and left no persisted relationship to recover. To organize such existing
items, explicitly apply `edit ID --parent PARENT`; this preserves their identities
and scheduling metadata. Sequence containers themselves are not task parents.

## Inspect and render

`status ID` and inventory rows expose `parent`, immediate `children` and absolute
`depth` (roots are zero). Context reports include the same fields. The human
status view labels parentage separately from outstanding prerequisites.

`status --tree` displays every live item, including completed and optional work,
in parent-before-child order. `status ID --tree` displays just that subtree;
its first row has relative depth zero but retains its actual parent ID. Sibling
and root ordering is stable catalogue order, never priority or execution order.
Tree mode cannot combine with inventory filters, other item views or `--sequence`.

Human trees and the generated organizational hierarchy indent normally through
depth 16. Beyond that, indentation stays at 32 spaces and **every** deeper row
adds `(depth N; parent ID)`. This avoids quadratic indentation expansion when a
long chain regenerates TODO on every mutation. No rows or edges are omitted; the
annotation disambiguates parents and siblings. This is a presentation boundary,
not a depth restriction on the model. Subtree depths are relative to the selected
root; canonical parent IDs remain absolute. JSON retains exact numeric depths
and its original flat shape.

Under `--json`, the `data` object has `view: "tree"`, `root`, `roots`, `total` and
an `items` array. Each row has `task`, `title`, `parent`, immediate `children`,
relative `depth`, `state` and `optional`. The result is a **flat preorder**, not
recursively nested JSON, so deep trees do not exceed the JSON encoder's nesting
limit. Returned records and lists are detached from tracker internals.

The generated queue gains a separately labeled organizational hierarchy only
when explicit parentage exists. Recommendations and sequence lists retain their
existing order. Optional full roadmap projections show a canonical parent link
without changing pending/completed/deferred membership. `check --generated`
verifies these views using the same renderers as publication.

## Removal, restoration and history

A live child must have a live parent. Removing a parent while retaining any of its
live children is therefore refused as an organizational integrity conflict, not
as an unmet dependency. Explicitly reparent or clear those children first, or
name the whole intended subtree in one removal request. Nothing cascades and no
relationship is silently discarded. Completed items still require `--allow-done`.

Removal archives retain exact task metadata, including the historical parent.
Removed rows expose that historical `parent`, with `children: []` and `depth: null`;
they are not live tree members. Restore parents before children when an entire
subtree was removed. Restoration validates the recovered definition against the
current live forest before writing; an unavailable parent or resulting cycle
cannot be reintroduced. Historical archived pointers are not active edges.

## Python API

Use `add_task(..., parent="01.01")`,
`edit_task(..., changes={"parent": "01.01"})`, and
`edit_task(..., changes={"parent": None})`. `Task.parent` is optional;
`Tracker.parents`, `Tracker.children`, and `Tracker.depths` hold the validated
live indexes, separate from `Tracker.edges`. `Tracker.tree(root=None)` returns
the same detached data as the CLI. The parent-index validation is O(V) time and
space because each of V items has at most one parent. Text output uses bounded
indentation and exact annotations for deeper rows;
flat JSON avoids presentation indentation entirely. Batch text construction
copies each untouched source span once after ordering replacements. Parent-only
edits do not rescan completed-work prerequisites, but all loads and proposals
still validate both independent graphs in full; no stale cross-call graph cache
is introduced.

## Regression coverage

`tests/test_hierarchy.py` covers malformed parent types/IDs, legacy compatibility,
self and indirect cycles, a 2,501-item child-first chain and cycle, long dotted IDs,
randomized forests, a deep public CLI workflow, alias and batch edits, previews,
concurrent opposite reparenting, publication recovery, editor conflicts, archive
restoration, parent-aware comparison, shell suggestions and all independent
scheduling boundaries. `tests/hierarchy_scenario.py` is shared by the source CLI
acceptance and the isolated installation test, whose wheel is built from the
actual source distribution. Existing regressions are retained.

## 0.20.1 audit and reproducible performance evidence

`tests/test_parent_audit.py` retains the editor alias-race reproductions and
uses deterministic copied-character/output-size guards instead of flaky timing
thresholds. It also exercises randomized additions/replacements/removals against
an independent cycle model, write-free rejection/preview, no-op retries, detached
ancestor subtrees and mixed parent/dependency edits on completed joint work.
The shared installed CLI scenario replays the parent alias conflict and verifies
that the reviewed draft survives without publishing the unreviewed edge.

Run `python scripts/benchmark_hierarchy.py --output /tmp/parent-benchmark.json`.
Use `--source-root /path/to/another/source` to measure the same script and fixtures
against an earlier release. All mutations occur in disposable temporary projects;
wall times are local observations, while the regression tests enforce structural
work bounds. See `docs/PARENT-AUDIT-0201.md` and `verification/0.20.1/` for the
retained baseline, source qualification, measurements and self-tracking transcript.
