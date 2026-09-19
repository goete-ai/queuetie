# Catalogue format and scheduling

## One authoritative item

```markdown
<a id="todo-01-01"></a>

- [ ] **01.01 — A stable task title**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->

  - Implement the requested capability.
  - Add regression tests and record the outcome.
```

The metadata comment precedes the description. IDs retain the supplied tracker's
numbered format: two-digit group, dot-separated numeric task/child components,
and an optional `G` prefix for gates. Examples: `01.01`, `06.100`, `08.31.1`,
`G06.1`. These are stable identities, not priority/order values. Do not recycle
IDs. Canonical anchors use `todo-` plus the lowercase ID with dots changed to
hyphens. Completion changes `[ ]` to `[x]`; completed definitions stay in place.
`[X]` is also read as complete.

This release is a structured task catalogue, **not an arbitrary Markdown checkbox
importer**. Nested acceptance-criteria checkboxes are prose, not independent tasks.
Task-like text inside fenced code blocks is ignored by the parser. Unclosed
fences are errors. Group headings conventionally use `## 01 — Group title` and
gate headings `### G01 — Group checks`. Group headings and unindented HTML anchors
end the preceding task description; ordinary Markdown description headings are
allowed. Use fenced examples for reserved structural syntax.

All four metadata fields are required, with no unknown keys or duplicate JSON
keys. `requires` and `after` are lists of IDs (or gate-group IDs such as `G01`).
`priority` is a nonnegative integer, never a boolean. `unit` is null or a lowercase
kebab-case name. Dependencies are explicit metadata: prose links never create
scheduling edges.

## Prerequisites, ordering, and gates

`requires` denotes prerequisite capabilities; `after` denotes durable scheduling
order. Both must be satisfied to select or complete a task. Unknown references,
self-dependencies, and dependency cycles are rejected.

A gate depends on all implementation items in its group, including added child
IDs. The last gate in catalogue order also depends on all earlier gates in the
same group. A completed gate cannot silently cover a newly added unfinished item;
reopen the affected completed gate deliberately before adding that work.

Tasks with the same non-null `unit` form a joint implementation unit, restricted
to one group. Internal `requires` edges are allowed; internal `after` edges would
contradict joint execution and are rejected. Gates cannot belong to multi-task
joint units. External prerequisites apply to the whole unit, but member
completions may be recorded separately.

## Priorities, selection, and status

The forecast preserves valid active work. Otherwise expired deferrals are
reconsidered first, then lower numeric priorities, then catalogue order. Future
forecast rows may assume earlier forecast items complete; they never assume those
completions produce Git commits. `next` can show a deferred fallback when the
ordinary forecast is exhausted, with a warning rather than a false completion.

`status ID` returns the item's `status`, `complete`, `enabled`, `active`,
`deferred`, `selectable`, `priority`, description, metadata, dependencies,
blockers, joint members, and deferrals. Status labels are `done`, `excluded`,
`blocked`, `active`, `deferred`, and `ready`, in that precedence order. The
separate booleans retain details when more than one condition applies.

`select` records the current task; choosing a different ready task from the
recommendation requires `--reason`. It does not mark any task complete. A
prerequisite-blocked or currently deferred unit cannot be selected. Edits can
change the active item's prerequisites, in which case status exposes the new
blockers; edits do not silently replace the active selection.

## State and optional policy

The legacy schema-2 state remains compatible:

```json
{"schema": 2, "current": null, "deferrals": {}, "selections": []}
```

A selection has `task`, `reason`, and `at_commit`. With no Git HEAD, a new
selection records `at_commit: null` rather than fabricating a commit. Existing
selection hashes and history are retained. Completion state itself comes only
from the TASKS checkboxes, never a second list in JSON.

An optional schema-1 policy file has exactly:

```json
{"schema": 1, "optional_groups": ["13"]}
```

No file means no optional groups; the tool does not infer optionality from prose.
Optional tasks remain visible in TODO's grouped index but are excluded from the
ordinary forecast. `--include-optional` enables explicit selection/completion.
Required tasks may not depend on optional tasks, even under that flag.

## Commit-based deferrals

`defer ID --reason TEXT [--for-commits N]` defaults to five first-parent commits.
It requires a real Git HEAD; `init` never creates a commit to satisfy it. A merge
counts once along the first-parent chain. Completing tasks, changing checkboxes,
rendering, and syncing do not age the timer. Expired records remain available for
review; renewal is explicit and retains earlier reasons/anchors.

If the recorded commit is unavailable or no longer on the captured first-parent
history, the task resurfaces for reconsideration. Its timer does not silently
restart. Ordinary operations work outside Git, in an unborn repository, and in
nested project directories or Git worktrees. Git history is only read, not changed.
