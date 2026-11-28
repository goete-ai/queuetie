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

The four scheduling metadata fields are required; `labels`, `aliases`, `parent`,
`model_override` and `disposition` are optional fields. Other unknown keys and
duplicate JSON object keys are rejected.
`aliases` is an ordered list of explicit, unique, case-sensitive alternate task
tokens; absence or an empty list means no aliases. They must match
`[A-Za-z0-9][A-Za-z0-9._-]*`, and cannot be canonical IDs, gate-group IDs, or
`no_task`. Live and archived identities reserve their aliases. Aliases do not
rename canonical IDs or rewrite old journal records. See
[native workflows](NATIVE-WORKFLOW.md).

`labels` is a normalized set of strings; absent or empty means unlabeled. See
[labels](LABELS.md) for token syntax, comparison and archive preservation. `requires` and `after` are lists of IDs (or gate-group IDs such as `G01`).
`priority` is a nonnegative integer, never a boolean. `unit` is null or a lowercase
kebab-case name. Dependencies come from explicit task/sequence metadata and automatic group gates:
prose links never create scheduling edges. The [sequence contract](SEQUENCES.md)
defines named ordered task lists stored in this same catalogue.

## Native model-override storage (13.02)

The optional `model_override` is an object with exactly `provider` and `spec`.
Stored null/partial pairs are invalid; absence delegates to the executor.
The [model-override format](MODEL-OVERRIDES.md) fixes identifier syntax, the
16,384-byte decoded UTF-8 limit, exact multiline/Unicode preservation and safe
single-line ASCII comment serialization. Structural parsing does not discover
providers, require an installed plugin or interpret model syntax.

This development snapshot accepts safely embedded native pairs and preserves
them through ordinary metadata rewrites. It rejects literal embedded comment
openers/terminators and malformed or orphan task comments rather than treating
truncated JSON as prose. Unicode separators inside JSON strings are data, not
physical Markdown fence lines. Existing catalogues without overrides remain
valid. [Atomic authoring](MODEL-AUTHORING.md), [lifecycle preservation](MODEL-LIFECYCLE.md),
and [raw inspection, filtering and comparisons](MODEL-INSPECTION.md) are implemented
in this development snapshot. [Exact joint-unit aggregation](MODEL-UNITS.md),
[authoring policies](MODEL-VALIDATION.md), [explicit resolution](MODEL-RESOLVED-INSPECTION.md)
and [model checks](MODEL-CHECKS.md) are implemented separately from structural
parsing. All five [provider grammars and schemas](NATIVE-MODELS.md#five-grammars-not-a-universal-model-language)
interpret only the opaque `spec` string. Descriptions, validation statuses and host
provenance are transient reports, never additional authoritative metadata.
The package version remains 0.20.1; unmodified 0.20.1 readers do not support this
field. See the [executor boundary](MODEL-EXECUTOR-CONTRACT.md) and
[coverage map](MODEL-COVERAGE.md); no compatibility writer or model runner is added.

## Native planning-disposition storage (24.02)

`disposition` accepts exactly `planned`, `unplanned` or `rejected`; absence means
planned. Null and all other types/values are invalid. Canonical metadata writers
omit the planned default and retain the other two values. Reads, no-ops,
description-only edits and unrelated metadata spans are not canonicalization
requests. The field is independent of the checkbox, aliases, model request and
prose, and it needs no provider interpretation.

Only captured TASKS metadata owns the current value. Snapshots and exact removal
blocks retain their own values; restore does not project from current live tasks.
Task detail and definition-bearing removal-history JSON expose an effective
`disposition` alongside raw metadata. No value is invented for an event that did
not capture a definition. A missing field in a captured legacy definition means
planned as of that capture.

Distinct values are semantic metadata changes; absent and explicit planned are
equal. Revision guards include the addressed disposition. Existing editor guards
continue to bind raw bytes, so they can reject a spelling-only change even when a
semantic comparison is empty.

Task 24.03 adds [shared transition authoring](PLANNING-TRANSITIONS.md), state
schema 8 and decision consistency. Task 24.04 makes
[scheduling and effective gate scope](PLANNING-SCHEDULING.md) depend on planned
commitment across supported schemas. Legacy captures remain inspectable without
implicit cleanup, schema upgrades or invented decisions. Task 24.05 adds
[disposition inspections and filters](PLANNING-INSPECTIONS.md), with separate
live/archive counts and captured historical provenance. Existing CLI authoring commands do not accept a
disposition-change option; sequences 26/27 own those workflows. See
[native storage](PLANNING-DISPOSITION-NATIVE.md) and the broader
[contract](PLANNING-DISPOSITIONS.md).

## Organizational parentage

Optional `parent` is a canonical live task ID or null; absence also means a root.
It forms an arbitrary-depth, cycle-free forest validated independently of
scheduling. Dotted IDs do not imply parents. Parentage neither adds dependencies
nor propagates completion, priority, optional policy or deferrals. Use
`edit ID --parent PARENT` or `--clear-parent` and inspect with `status --tree`.
See [parentage](HIERARCHY.md) for read, mutation, archive and JSON contracts.

## Prerequisites, ordering, and gates

`requires` denotes prerequisite capabilities; `after` denotes durable scheduling
order. Both must be satisfied to select or complete a task. Unknown references,
self-dependencies, and dependency cycles are rejected.

A cycle error (`invalid_data`, `details.reason` `dependency_cycle`) names the
explicit edges in the loop first: `requires`, `after`, typed references,
milestone gate membership and start barriers. It then prints the full loop
starting at the first of them, condensing each run of implicit edges of the same
kind, for example `01.10 to 01.04 by sequence long order (6 edges)`. Sequence
order and legacy group-gate edges are implicit. A loop made only of explicit
edges prints every edge as before, and a loop with no explicit edge says so.
`details.cycle` keeps every edge in loop order, and `details.explicit_edges` is
its explicit subset (47.02).

A gate depends on all implementation items in its group, including added child
IDs. The last gate in catalogue order also depends on all earlier gates in the
same group. A completed gate cannot silently cover a newly added unfinished item;
reopen the affected completed gate deliberately before adding that work.

Explicit [milestone authoring](MILESTONES.md) can convert a pending gate to
unordered exact membership stored once in a milestone block. Such gates derive
only declared member edges plus explicit/sequence prerequisites. Remaining legacy
gates retain numeric scope and final-gate order among legacy gates; conversion
requires explicit replacement of lost final-gate obligations. Absent milestone
metadata retains all legacy semantics. No new logical state schema is introduced.

[Release declarations](DELIVERY-REPORTS.md) use `## Release NAME — TITLE` followed
by one `<!-- release: {"commitments": [...], "gate": "Gxx.n"} -->` comment.
An optional `"version"` (47.08) declares the release's version: nonblank,
single-line printable text without surrounding whitespace, at most 200
characters, kept exactly as written. It is written only when declared, so other
releases are byte-for-byte unchanged. queuetie versions before 47.08 refuse a
release that declares one, as they refuse unknown release fields.
Commitments name milestones or ordinary tasks (with an optional milestone
acceptance context); they create no edges or duplicate ownership. The associated
gate uses explicit prerequisites and is excluded from implicit numeric scope.
Coverage audits those prerequisites against the declaration before acceptance.
Declaration order is meaningful for sequences (strict `next` walks them as
declared) and for releases (they rank as declared under
[release order](RELEASE-ORDER.md)); `compare` reports a change to either.
Milestone declaration order affects only presentation.

**Reordering (47.06).** `queuetie reorder NAME --sequence|--milestone|--release
--before OTHER|--after OTHER|--first|--last`, or `queuetie reorder --KIND --order
N1,N2,...`, changes declaration order natively.
- **What moves:** the kind's blocks are permuted among the positions that kind
  already occupies. Each block, from its heading to its trailing blank lines,
  keeps its bytes, and each position keeps its own trailing separator.
- **What stays:** blocks of other kinds, group headings and task definitions do
  not move.
- **Preview:** it shows the declaration order before and after. For sequences
  it adds the strict `next` task and the first changed positions of the strict
  order. For releases it adds the forecast ranks, plus the forecast head under
  `order = "release"`. Milestones are marked `presentation_only`.
- **Recording:** nothing else is written; scope history records membership,
  not order.

To move blocks by hand instead, keep a copy of TASKS.md and run `compare` against
it before `sync`, which reports `sequence_order_changes` and
`release_order_changes`. See [container renames](CONTAINER-RENAMES.md).

Tasks with the same non-null `unit` form a joint implementation unit, restricted
to one group. Internal `requires` edges are allowed; internal `after` edges would
contradict joint execution and are rejected. Gates cannot belong to multi-task
joint units. External prerequisites apply to the whole unit, but member
completions may be recorded separately.

## Priorities, selection, and status

The forecast preserves valid active work. Otherwise expired deferrals are
reconsidered first, then lower numeric priorities, then catalogue order. An
optional [release order](RELEASE-ORDER.md) and [scheduling policy](SCHEDULING-POLICY.md)
add band and release before expired deferrals, and category balance before
priority, so an expired deferral then goes first only within its own band and
release. Future
forecast rows may assume earlier forecast items complete; they never assume those
completions produce Git commits. `plan --id` can show a deferred fallback when the
ordinary forecast is exhausted, with a warning rather than a false completion.

`status ID` returns the item's `status`, `complete`, `enabled`, `active`,
`deferred`, `selectable`, `priority`, description, metadata, dependencies,
blockers, joint members, and deferrals. Status labels are `done`, `excluded`,
`blocked`, `active`, `deferred`, and `ready`, in that precedence order. The
separate booleans retain details when more than one condition applies.

A sequence, milestone or release description is inherited context for its
members. `status ID`, `status ID --context` and `read --method status` add
`inherited_context`: one `{kind, name, title, description}` entry per
containing sequence, milestone and release with a nonempty description, in
that kind order and then declaration order. Members are those that inherit
[start barriers](ENTITY-PREREQUISITES.md#container-start-barriers-3701): a
sequence's non-gate items, a milestone's items, and a release's task
commitments plus its committed milestones' items, with joint units taken whole.
The field is absent when no container contributes, and inventory rows omit it.
Likewise `release_versions` (47.08) lists `{release, title, version}` for each
release that declares a version and whose members or gate include the task. It
is absent otherwise.
It is display only and nothing is copied into member tasks (49.01).

`select` records the current task; choosing a different ready task from the
recommendation requires `--reason`. It does not mark any task complete. A
prerequisite-blocked or currently deferred unit cannot be selected. Edits can
change the active item's prerequisites, in which case status exposes the new
blockers; edits do not silently replace the active selection.

## State and optional policy

Projects without new completion cycles or removal archives use schema 2:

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

`defer ID --reason TEXT --for-commits N` explicitly chooses a positive first-parent commit lifetime.
It requires a real Git HEAD; `init` never creates a commit to satisfy it. A merge
counts once along the first-parent chain. Completing tasks, changing checkboxes,
rendering, and syncing do not age the timer. Expired records remain available for
review; renewal is explicit and retains earlier reasons/anchors.

If the recorded commit is unavailable or no longer on the captured first-parent
history, the task resurfaces for reconsideration. Its timer does not silently
restart. Ordinary operations work outside Git, in an unborn repository, and in
nested project directories or Git worktrees. Git history is only read, not changed.


## Removed items and state schema 3

Earlier removal-only projects used this schema-3 shape. Current removal operations
preserve these fields and additionally retain schema-5 lifecycle events:

```json
{
  "schema": 3,
  "current": null,
  "deferrals": {},
  "selections": [],
  "removed": {},
  "pending_removal": null
}
```

`removed` maps each retired ID to an object with exactly `title`, `complete`,
`block`, `at_commit`, `removed_at`, and `deferral`. `block` is the exact original
canonical anchor/header/metadata/description span; `complete` is its historical
checkbox value. `removed_at` is UTC in ISO 8601 seconds; `at_commit` is the captured
Git identity or null. `deferral` contains the previous deferral and renewals or
null. These archives are not active task metadata and never enter the planner.

A non-null `pending_removal` has exactly `tasks`, `before_sha256`, and
`after_sha256`; it represents interrupted publication, not a completed deletion.
`sync` or the same removal command resolves it using the recorded generations.
Normal reads and other mutations reject it. See the architecture recovery section.

Removed definitions are absent from TASKS, but their canonical anchors and short
HTML retirement comments are retained. Empty catalogues containing only group
prose/historical anchors are valid. Explicit dependency metadata must not reference
a removed ID; group membership edges are rebuilt from the remaining live tasks.
`status ID` returns `status: "removed"`, the archived `definition`, historical
`complete`, removal time/commit, previous deferral, and matching selections. Its
shape is deliberately different from a live item's status. State schemas 2 through 10 are validated strictly; unknown fields are not silently ignored.


## Completion cycles and state schema 4

The first current-format completion adds `completions` and `pending_completion`
to the schema-3 fields and sets `schema` to 4. Each task maps to an ordered list
of event identities: `cycle`, `digest`, `recorded_at`, and `head`, with optional
`acceptance_digest` for new scoped milestone claims. The frozen snapshot is a
version-1 `task-acceptance` journal comment bound to that event and its exact
payload; new scoped completion receipts use version 2, while ordinary/legacy
receipts retain version 1. Release-bearing acceptance snapshots use version 2,
retaining release declarations and coverage in the same native journal; coverage
is recomputed from captured contracts/graph on read. Schema-1 milestone snapshots
retain their existing structure and meaning. No state schema is added.
Typed boundary claims use version-3 acceptance snapshots with frozen reference
intent, exact scope/expansion and prerequisite provenance; sequence root contracts
can be captured without converting their existing numeric gate behavior. See
[typed prerequisites](ENTITY-PREREQUISITES.md) for string grammar and validation.
See [scoped acceptance](MILESTONE-ACCEPTANCE.md) and [releases](DELIVERY-REPORTS.md).
This is historical
provenance, not another authority for the current checkbox. Removal retains this
ledger and does not downgrade the schema. Readers never upgrade state as a side
effect. Exact fields and recovery semantics are in [JOURNAL.md](JOURNAL.md).


## Lifecycle events and state schema 5

The first current removal, reopen or restore adds `lifecycle` (an ordered list) and
`pending_lifecycle` (null or a correction receipt) to the schema-4 fields. Later
completion and removal operations retain at least schema 5; read commands never upgrade it.
Each event has exactly `operation_id`, `operation`, `task`, `tasks`, `reason`,
`recorded_at`, `head`, `completion_counts`, `archives`, and `source`. Operations
are `remove`, `reopen`, or `restore`; completion events remain in the existing
completion ledger and journal. The `task` is the requested root; `tasks` includes
explicitly affected IDs. Removal events retain original archive snapshots.

New events have real UUID identities and captured UTC/Git provenance. Imported
archive events have a null operation ID and `source: archive`, using the actual
retained removal timestamp, not a fictitious historical operation. Completion
positions interleave events with journal records without ordering by possibly
identical timestamps. Positions, event uniqueness, identity existence, archive
consistency and removal/restoration order are validated.

A correction receipt has exactly `schema`, `event`, `edits`, `before`,
`after_tasks`, `state_sha256`, `files`, and `intent_sha256`. Schema 1 localized edits contain
`start`, `before`, and `after`; they target checkbox characters or the exact
retirement marker. Input hashes bind TASKS, DONE, TODO, config and policy. The
state hash excludes only the pending correction receipt. `intent_sha256` covers
the complete receipt except its own digest, detecting changed event/rationale fields. Recovery re-derives the
permitted operation from the reconstructed input, not merely the stored edit list.
See [LIFECYCLE.md](LIFECYCLE.md) for complete CLI and recovery semantics.


## Waiting modes and state schema 6

`defer ID --reason TEXT` defaults to indefinite waiting in both Git and ordinary
projects. `--indefinite` is explicit, and cannot be combined with `--for-commits N`.
The first defer/undefer write needing the new representation upgrades state to
schema 6, retaining all schema-5 fields and adding `deferral_events`, an ordered
list of recorded scheduling changes. Later completion/removal/correction operations
preserve the newer schema. Reads never upgrade it.

A current indefinite record has exactly these fields (HEAD may instead be a real
captured Git object ID, recorded as provenance rather than an expiry clock):

```json
{"mode": "indefinite", "reason": "Waiting for review", "at_commit": null, "history": []}
```

A new commit record adds `"mode": "commits"` to the previous commit record's fields
and requires a positive integer `for_commits` and real `at_commit`. Renewal history
contains earlier records without their nested `history` field. Untagged original
commit records and their archives remain valid historical data without rewriting.
An indefinite record containing `for_commits` is invalid, including a null/zero
value. Evaluated JSON views instead consistently expose `for_commits`,
`elapsed_commits`, and `remaining_commits` as null for indefinite waits.

Each `deferral_events` entry contains `task`, `operation` (`defer` or `undefer`),
`recorded_at` (UTC), `head` (actual Git identity or null), and the retained `record`.
Cancellation removes only the current deferral, not these recorded reasons.
The history view exposes these entries as a separate `deferral_history` list and
the live or archived record as `retained_deferral`. This does not claim that a
recorded deferral date is an earlier imported renewal date, nor invent a merged
chronology with imported completion/correction records.

Schema 2–5 untagged commit records retain their original meaning. Tagged records
require schema 6. Releases before 0.9.0 do not understand schema 6; do not use them to
write such a project. Date records additionally require 0.12.0 or newer. See [WAITING.md](WAITING.md) for eligibility and recovery.


### Absolute UTC dates (schema 6, queuetie 0.12.0+)

A date-based deferral uses the existing state/history and archive containers:

```json
{"mode": "date", "reason": "Review starts on this UTC date", "at_commit": null,
 "until": "2028-03-01", "timezone": "UTC", "history": []}
```

The exact fields and strict ASCII Gregorian calendar date are validated in live
records, renewal chains, scheduling events and lifecycle archives. A timezone
other than UTC is rejected. No `for_commits` field is stored. `at_commit` can be a
real Git identity or null; it is provenance, not the date-expiration clock.
Evaluated views provide `remaining_days` and `evaluated_on`; these are derived,
not persisted timer events. `until` is a not-before date, not a deadline.
See [waiting](WAITING.md) for the fixed UTC boundary, mixed clocks and retries.
Older releases reject the new mode; they do not silently convert it to commits.


## Progress notes and state schema 7

The first `note` publication retains all schema-6 fields and adds `notes`, an
append-only array. Each entry has exactly `operation_id` (32 lowercase hex digits),
`task`, `message`, `digest` (SHA-256 of exact normalized UTF-8 message bytes),
`recorded_at` (UTC timestamp), `head` (Git identity or null), `request_id` (token or
null), `completion_count`, `lifecycle_count`, and `complete` (the captured checkbox
boolean, not an assertion of evidence). The two nonnegative counts identify the
recorded timeline position, not an estimate or task-completion counter.

Event identities cannot collide with other notes, completion cycles or recorded
lifecycle IDs. Supplied request keys are unique across the project. State checks
validate payload hashes, text, identities, provenance shapes and lifecycle
positions; journal-aware checks also require referenced completion history. Notes
may reference an archived identity only because they were recorded before its
removal. There is no pending-note receipt: publication changes only state.
Read commands do not upgrade schemas. See [progress notes](NOTES.md) for exact
retry, removal/restoration and history rules. Schema-7 projects require 0.13.0+.


## JSON admission

State, policy and task/sequence metadata share strict JSON decoding. Duplicate
keys, NaN/Infinity, floating-point overflow and lone Unicode surrogate escapes
are invalid data. Valid surrogate pairs decode normally. Numeric-conversion and
parser-depth errors are reported without a traceback or changing process-wide
limits; string task IDs retain their existing unbounded decimal representation.
Source bytes are not normalized or rewritten by inspection.


## Planning decisions and state schema 8

The first real unplanned creation, planning transition or reason amendment upgrades state to schema 8,
retaining all schema-7 fields and adding exactly `planning_events` (an ordered
array) and `pending_planning` (null or a typed intent). Read-only capture, planned
creation and same-state no-ops never upgrade state. TASKS remains the sole current
disposition authority. Schema-8 history must agree with live/archive definitions;
missing reasons, noncontiguous chains, duplicate retry identities and altered
completion-cycle associations fail validation.

Each decision records `operation: "planning"`, `kind`, `operation_id`, optional
`request_id`, actual `recorded_at`/`head`, canonical ordered `targets`, per-target
`changes`, normalized `reason`, captured `actions`, `placement`, `cycle_context`,
`source_context`, and `completion_evidence: false`. Actions contain exact
`requested` ID lists and captured `effects` under `clear_selection`,
`cancel_deferrals`, `detach`, `acknowledge_gates`, and `reopen`.

An existing-item planning intent has exactly `schema: 1`, `event`, `request`, `edits`,
`before`, `after_tasks`, `state_sha256`, `files`, and `intent_sha256`. Recovery
reconstructs the input catalogue and re-runs the original proposal; hashes alone
do not authorize arbitrary edits. Publication writes intent state, one complete
TASKS generation, final decision/correction state, and generated views. DONE is
never written. An exact pending request or `sync` can recover; after final state
is committed, `sync` can repair stale views without replaying a decision.

See [the API and recovery guide](PLANNING-TRANSITIONS.md) for examples and
[decision storage](PLANNING-DISPOSITION-STORAGE.md) for the complete contract.

Native unplanned creation (26.01) uses `pending_planning.schema: 2`, the same
receipt fields plus a strictly validated `creation` recipe. The matching
`source_context.creation` records that recipe on a `kind: "creation"` event with
null prior disposition and no prior execution history. Only the prospective
pending target can be absent from the old catalogue; retained event validation
still requires known identities. Recovery replays canonical add semantics and
compares its exact source generation and native event. See
[unplanned capture](UNPLANNED-CAPTURE.md) for input bounds, previews and adoption.

### State file layout

Since 43.06 the state file is written in a canonical layout that keeps one JSON
document and changes no decoded value:
- mappings are indented by two spaces, as before;
- a list of scalars is written on one line;
- a list of records (mappings or lists), such as every history list, has one
  compact record per line.
An appended record is therefore a one-line change, plus the comma on the record
before it. Readers accept any layout, since parsing ignores it. Every write emits
the canonical layout, and `sync` rewrites a state whose bytes differ from it even
when nothing else changed. Read-only commands never rewrite the file. State
digests are computed over decoded values, so they do not depend on layout.

Measured on a copy of Plymux's state after `sync`: 571,575 lines (18.8 MB) became
8,163 lines (10.5 MB), and selecting a task changed 2 lines.

### Defaults and unchanged entries on disk (storage schema 3)

Since 43.07 the storage table may have `schema: 3`. It keeps everything schema 2
stores and also omits values that defaults or "unchanged" imply. Decoding restores
the identical records, with the same key order, before any validator, recovery
step or report reads them. Retained records themselves are not rewritten.

| Retained field | Stored as | Restored |
| --- | --- | --- |
| Per-task `cycle_context` and `postconditions` of transfer compositions and planning events (pending ones included) | `{"$defaulted": "cycle" or "post", "items": [...]}` | A string item is that task with the default record of a task with no history, in its exact written spelling. A `[task, record]` item is any other record. Order is preserved. |
| Delivery `gate_prerequisites`, `sequence_order` and `holds` | `{"$unchanged": value, "items": [...]}` | A string item is an owner whose before and after are both `value`. `[owner, {"$same": v}]` is another unchanged pair, and `[owner, pair]` a changed one. |
| An unchanged delivery `acceptance_closure` entry | `{"$same": {"members": m, "gates": g}}` | `before` and `after` are `m`, and `gates_before` and `gates_after` are `g`. |
| A milestone declaration equal on both sides | after side `{"$same": "before"}` | A copy of the before-side declaration. |

Only exactly matching spellings are factored, so a reordered record stays as
written. Malformed forms are refused. Readers before 43.07 refuse schema 3 as an
invalid storage table; later readers name any unsupported storage schema.
Measured on Plymux's state: 10.5 MB became 8.9 MB. The rest of the defaults'
share is the task and gate identifiers that the records need.

### Shared planning evidence on disk

The state file may include an optional `planning_evidence` storage section with
`schema: 1`. It stores repeated ordered evidence lists once, with references and
ordered deltas at the supported planning-evidence fields. The section is
self-contained in the same state file; it needs no sidecar, Git history, current
catalogue or earlier state generation to reconstruct the recorded decision.
References must identify valid entries and reconstruct the exact original lists,
including order. Unknown storage versions, invalid references and malformed
deltas are rejected rather than repaired or treated as absent evidence.

The section's `sequences` array contains `{kind, items}` entries or
`{kind, base, prefix, suffix, items}` deltas against an earlier entry of the same
kind (`members` or `edges`). A supported field references an entry with
`{"$planning_sequence": INDEX}`. A delta retains the stated prefix/suffix of its
base and places `items` between them. In stored edge rows only, null `task` or
`member` denotes the containing evidence owner; expansion restores that exact ID.
Short lists can remain inline, and no section is emitted when factoring would
make the complete file larger.

Storage schema 2 also covers the milestone reorganization evidence that
sequence transfers retain (`composition.delivery`, and `request.delivery` for the
obligations), including a pending transfer's receipt:
- acceptance closures, closure gates, ownership, sequence order and milestone
  items are `members` lists;
- obligation decisions are an `obligations` kind. Each item is
  `"GATE PREREQUISITE w|dN"`, for a `withdrawal` or `destination` decision, and
  `N` indexes the table's `values` array. That array holds each distinct
  decision object once.

Only rows whose keys are exactly `gate`, `prerequisite` and one decision, in that
order, with identifiers that contain no whitespace, take this form; any other
row stays ordinary JSON. Schema 2 adds `values` (required) and
`{kind, base, splices}` deltas: each `[start, stop, items]` splice replaces that
range of the base, in ascending, non-overlapping order. Reorganization lists may
also delta against the same gate's, task's, sequence's or milestone's list in
an earlier reorganization.

A writer uses schema 2 only when reorganization evidence is factored, so
planning-only states keep their schema-1 bytes. Schema-1 readers reject schema 2
as an unknown storage version. A schema-1 table never expands reorganization
fields, and a null `sequence_order` side stays null.

Measured on Plymux's state after twelve release reflows, the file shrank from
53 MB (1.84 million lines) to 16.5 MB. The remainder is mostly authored bulk
requests and per-task cycle context. 43.02 restricts that context, and the closure
and order entries, for new reorganizations; records retained earlier keep their
complete form.

This changes storage, not the logical state schemas or public planning-event
format. Native readers expand the section before normal state, history, receipt
and journal validation. Event identities, reasons, captured gate scopes, request
identities, completion evidence and recovery hashes retain their original meaning;
shared representation never authorizes a changed decision. The same rules cover
pending planning intents and planning decisions retained inside compound sequence
transfers. General task descriptions and arbitrary nested user values are not
interpreted as storage references.

Existing expanded JSON remains readable without being rewritten by status,
planning, checking or other read-only operations. Native mutations write compact
storage when useful. `sync` also compacts valid expanded history after resolving
any pending operation through its ordinary recovery contract. Compaction alone
preserves TASKS, DONE, selections and all logical state; it neither appends an event
nor clears a receipt. An invalid/stale receipt still blocks recovery and must not
be legitimized by a storage rewrite. Repeating a settled request remains read-only.


## Sequence transfers and state schema 9

The first recorded sequence transfer retains schema-8 fields and adds
`sequence_transfers`, `pending_transfer` and `sequence_epochs`. Ordinary transfer
events and receipts retain exact source/destination membership and retry context;
composed transfers additionally retain explicitly linked planning and lifecycle
decisions. Epochs distinguish reused sequence names. Reads never upgrade state.
See the [transfer engine](SEQUENCE-TRANSFER-ENGINE.md) and
[composition contract](SEQUENCE-TRANSFER-COMPOSITION.md) for strict event/receipt
validation, freshness and native recovery. Compact planning evidence above is a
storage representation, not another logical state schema.

[Milestone reorganization](MILESTONE-REORGANIZATION.md) extends a transfer request
with `delivery`. Its composition retains reviewed milestone definitions, ownership,
explicit gate prerequisites, obligation decisions, acceptance closures, ordering
and holds alongside the existing native children.
- Version 3 (since 43.02) retains a version-2 delivery record: only changed gates,
  sequences and holds, with `unchanged` counts. Its cycle context and
  postconditions cover only the targets, planning targets and action subjects.
- Version 2 retains a complete version-1 record, with context for every delivery
  subject. Its pending receipts recover as version 2. Its version-2 pending
receipt admits localized definition insertions; recovery reconstructs and validates
the complete request. Ordinary and earlier compound transfers retain version-1
receipts/composition and their original meanings. No separate delivery state store
or new logical state schema is introduced.

[Heterogeneous publication](BULK-PUBLICATION.md) uses version 3 of that same
pending receipt and a `bulk` attachment on its native transfer event. Version 1 keeps
the full submitted request. A settled event keeps version 2 (43.08): digests, key,
summary and captured bindings, but no submitted field values (see
[what a settled bulk proposal retains](BULK-PUBLICATION.md#what-a-settled-bulk-proposal-retains-4308)).
Version-1 attachments of settled events are validated and then kept in version 2
when loaded, and the next write persists them.
It retains bounded original intent, a normalized digest, allocation and captured
alias/root/policy/day/revision bindings, plus an optional model observation
fingerprint. Ordinary bulk changes have an empty native transfer projection;
delivery changes retain their canonical projection and version-2 native children.
Pending created IDs are admitted only for that receipt's prospective event,
never for earlier history. Recovery reproduces the combined semantics and exact
localized spans before publishing; settled retries preserve native identities.

## Cooperative claims and state schema 10

Actual claim authoring upgrades native state with `claims` (retained leases keyed
by work unit), append-only `claim_events` and nullable `pending_claim`. Leases
record claim/latest operation IDs, canonical pending members, claimant and aware
UTC acquisition/expiry timestamps. The four explicit command events retain
canonical request, before/after lease, reason, request key and commit/time.
Administrative `expire` and native `end` events reserve no request key and always
declare `completion_evidence: false`. Endings bind a retained completion cycle,
planning decision or removal operation; restored/reopened tasks retain that
history without reacquiring a lease.

Expiry is derived at `now >= expires_at`, never silently deletes a lease and
never writes during inspection. A stable virtual expiry event is materialized
once by the next relevant mutation. `pending_claim` binds the original event,
request, managed-input hashes and prior-state/intent digests; exact retry or sync
reproduces native semantics before publication. Legacy schemas 2–9 do not upgrade
on read or unrelated authoring. See [claims and leases](CLAIMS.md) for strict
membership, clock, recovery and detached query rules.

## Scope history and state schema 11

The first native write that changes scope membership upgrades state with
`scope_history`: a random `history_id`, an observation `start` and append-only
`events`. The start records the time and commit, the membership of every
`label`, `sequence`, `milestone` and `release` scope and the `project` (live task
identities) before that write, live tasks' completion, gate flags and
dispositions (`tasks`: sorted `done` and `gates` IDs, and `dispositions` for tasks
that are not `planned`), and the length of each ledger (`planning_events`, `lifecycle`,
`sequence_transfers` and completion cycles per task). Records within those
lengths precede the observation; nothing earlier is reconstructed.

Each event has a `position` (1, 2, 3 and so on), `recorded_at`, `head` and a
`cause` `{"operation", "operation_id"}`. Membership events have a `scope`
`{"kind", "name"}` (`name` is null for `project`), `change` `added` or `removed`,
and the `task`, or for a release the `commitment`. `record` events place a ledger
record written after the start: `{"ledger": "completions", "task", "cycle"}`, or
`{"ledger": "lifecycle" | "planning_events" | "sequence_transfers",
"operation_id"}`. Sequence order is not recorded.

Every native publication compares the membership being published with the
history's replayed membership. Differences already present before the write (a
hand edit, or an interrupted earlier publication) are recorded with cause
`unattributed`; the write's own changes name its operation. The catalogue is
published before the state that records it, so an interruption is caught up as
`unattributed` rather than recorded early. Intermediate receipt generations are
not recorded; their final publication or `sync` recovery is. Reading never
upgrades, and writes that change no membership leave legacy states as they are.
A legacy state whose records schemas 6 to 10 would reject (such as off-plan
metadata without a planning decision) also stays legacy. `check` rejects a
history that does not replay (positions, additions of members, removals of
non-members, missing or doubly placed ledger records) and warns
`unrecorded-scope-change` when current membership differs from the history. See
[scope history](SCOPE-HISTORY.md).

## Review baselines and state schema 12

Recording the first review baseline upgrades state to schema 12 with
`baselines`, a list in recording order. Each has `name` (permanent, unique),
`position` (a scope-history position, nondecreasing across the list),
`history_id` (the history it belongs to), `recorded_at`, `head`, `note`,
`operation_id`, `request_id` and `retired`: null, or `{operation_id,
recorded_at, head, reason, request_id}`. Nothing is deleted. Request IDs share
the project-wide namespace with notes, planning decisions, sequence transfers
and claims. See [baseline commands](SCOPE-HISTORY.md#baseline-commands).

## Renamed scope events and state schema 13

The first native rename (`queuetie rename`, 47.04) upgrades state to schema 13.
It has the same fields as schema 12. The only addition is that `scope_history` may
hold `renamed` events, `{position, recorded_at, head, change: "renamed",
renames: [{kind, from, to}, ...], cause}`, applied simultaneously on replay.
Pairs name releases, milestones or sequences (47.05). Validation refuses a
`renamed` event in an older schema, an unsupported kind, a pair renaming a
scope to itself or twice, and a rename onto a scope that still has members.
Release, milestone and sequence names are stable: only the native rename changes
one. It rewrites, in the same publication, live typed references, start
barriers, release commitments naming a renamed milestone and roadmap filters,
and advances a renamed sequence's epoch. See [container renames](CONTAINER-RENAMES.md).

## Scheduling window (44.02)

A project whose `[planning]` table declares categories keeps an optional
top-level `scheduling` field, allowed in state schema 4 and later and absent
otherwise:

```json
"scheduling": {
  "policy": "<sha256 of the normalized [planning] table at the last write>",
  "window": [
    [["02.05"], "feature"],
    [["04.01", "04.02"], "performance"]
  ]
}
```

`window` lists completed units, oldest first and at most 1000. Each entry holds
the unit's member IDs at completion and the category it had then. `done` appends
an entry when a unit's last member completes. A recovered interrupted completion
appends the same entry exactly once, because the configuration is checked
unchanged. `reopen` removes entries containing a reopened task. Writes keep only
the policy's window size.

The field is advisory. Its content is not part of state validation: an invalid
value is reported (`invalid-scheduling-window`), treated as empty, and replaced
by the next completion. Neither case blocks a load or write. See
[scheduling policy](SCHEDULING-POLICY.md#the-completion-window).
