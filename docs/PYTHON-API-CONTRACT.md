# Supported Python API and heterogeneous proposals — 28.01

Implementation update: [28.02's supported facade](PYTHON-API.md) now supplies
explicit-root snapshots, typed results/errors and individual native commands.
[28.03's heterogeneous previews](BULK-PREVIEWS.md) now stage and validate combined
catalogues with native delivery impact and exact consent. [28.04's publisher](BULK-PUBLICATION.md)
now supplies native revision checks, exact keys and recovery.
The design and original task ownership below remain the version-1 contract.

29.01 extends edit changes with optional `add_labels`/`remove_labels` arrays,
using the [shared label semantics](LABELS.md). These are one logical labels
writer, preserve unrelated classifications and cannot overlap or mix with
replacement. They do not apply to creates. The original frozen protocol corpus
retains its original vocabulary; current delta behavior is exercised by
`test_incremental_labels.py` and source/installed parity checks.

This is the version-1 design contract for `queuetie.api`, to be implemented by
28.02–28.04 and qualified by 28.05/G28.1. It is not an announcement that the
facade or heterogeneous writer exists. The [product decision](PRODUCT-EVOLUTION-PLAN.md#python-api-and-bulk-updates),
[milestone contract](MILESTONE-CONTRACT.md) and delivered operations below govern
its behavior. Executable, test-only [protocol cases](../tests/fixtures/python_api/cases.json)
and [vocabulary](../tests/fixtures/python_api/contract.json) make its admission,
consent, error and retry decisions reviewable without adding another planner.

## Delivered entrypoint inventory

These are current implementation entrypoints, not all stable facade exports.
Most mutations return `(Tracker, report)` or a `Tracker` with `.preview`; callers
must not need those return-shape differences or private attributes in the facade.

| Capability | Current owner | Facade boundary |
| --- | --- | --- |
| Item/context/history/dependencies, tree, inventory/review/rejected, ready/next/forecast | `tracker.Tracker` query methods | Detached snapshot queries. No live Task, mutable graph or state objects escape. |
| Sequence, milestone, release and project delivery reports | `Tracker.sequence_status`, `milestone_status`, `release_status`, `delivery_status` | Same counts, filters, scope and external-blocker explanations. |
| Typed prerequisite inspection | `references.inspect` | Exact captured expansion/provenance; completion and acceptance stay distinct. |
| Check and semantic comparison | `validation.check_project`, `comparison.compare_catalogues` | Captured read-only results, including differences and warnings; snapshot comparison must reuse the semantic comparison rules. |
| Init, task creation/field edits/completion, advisory state | `operations.initialize`, `add_task`, `edit_task`, `done_task`, `change_state` | Explicit individual commands with existing native validation. |
| Sequence/milestone/release authoring | `sequence_ops.change_sequence`, `milestone_ops.change_milestone`, `release_ops.change_release` | Explicit individual commands; only the subset below enters heterogeneous proposals. |
| Prerequisite-only assignments | `prerequisite_ops.change_prerequisites` | Existing final-graph operation and resolver reused. |
| Atomic moves/delivery reorganization | `moves.move_tasks`, `milestone_reorganization.reorganize_milestones` | Shared proposal, writer, obligation accounting and native children reused. |
| Planning, retirement, reopen/restore, notes | `commitments.disposition_tasks`, `removal.remove_tasks`, `lifecycle.reopen_task`, `restore_task`, `notes.note_task` | Separate explicit commands. Delivery admits only its existing reconciliation subset. |
| Model authoring policy | `model_validation.ModelAuthoringValidation` | Public policy value replaces callers' use of private validation hooks. |

The package currently exports `Tracker`, `TaskError`, `move_tasks` and
`disposition_tasks`. Existing native APIs and CLI spellings retain their contracts;
the new boundary does not silently change them. Provider SDK/administration and
standalone model description retain their separate documented interfaces. The
facade does not execute task descriptions, tests, models or arbitrary callbacks.

## Explicit roots, snapshots and typed results

The planned public surface is:

```python
from queuetie.api import Project  # planned; supplied by 28.02

project = Project(root, include_optional=False)
snapshot = project.capture()
item = snapshot.status("01.01", context=True)
preview = project.preview(request, snapshot=snapshot)
result = project.apply(request, expected_revision=preview.revision)
```

`root` is required: an absolute `str` or `Path` naming an initialized project.
Normalize its canonical identity using native path admission; never discover from
cwd, change cwd, set environment variables, read stdin, print or call `sys.exit`.
Missing initialization is a typed failure; `project.command("initialize", args)`
is the explicit exception that can create a project. Project construction alone
does not capture data or create a lock. Native custom paths and optional policy
apply to every operation; a snapshot cannot be used with another root or policy.

`capture()` uses the coherent shared-reader snapshot and releases the lock before
returning. `Snapshot` is a read-only handle to that generation, not a promise that
disk is still current. Its methods are `status`, `tree`, `inventory`, `review`,
`rejected`, `label_status`, `ready_units`, `next_task`, `plan`, `sequence_status`, `milestone_status`,
`release_status`, `delivery_status`, `prerequisite`, `check` and `compare`.
Native query options retain their meanings; `compare` takes another Snapshot and
does not mix current files with captured values. Reading never upgrades formats,
finishes recovery or implicitly resolves providers. Explicit model-resolution
reads, when offered, capture their authority separately and do no tracking writes.

29.02 adds `label_mode="any"|"all"` to inventory and delivery filters and the
captured `label_status(scope="all"|"live"|"archived", **filters)` query. Empty
label lists are unrestricted. Group pagination retains distinct pre-page task,
gate and live/archive unit counts; overlapping groups never imply total work.
The CLI and generated views use the [same report](LABELS.md).

Export typed records `QueryResult`, `OperationResult`, `BulkPreview`, `BulkResult`,
`ChangeReport` ([45.01](CHANGE-REPORTS.md)) and `ApiError`, with `API_VERSION = 1`. Each result has `api_version`, `root`,
`revision` and detached JSON-shaped `data`; operation results also have
`operation`, `changed`, `already_applied`, `publication` and `recovery`.
Bulk records add `request_id`, `created_ids` and, for a preview, `can_apply`,
`required_actions`, `missing_actions`, `unexpected_actions` and effects.
Record fields are frozen; nested values and `to_dict()` are deep copies isolated
from the tracker, inputs, other calls and retained receipts. No storage schema,
raw receipt, private revision class, live Tracker or lock handle is a public value.
Unknown Git/time provenance remains null. A returned validation report is local
command evidence, never proof that a model, task or test executed.

`project.command(name, arguments, *, expected_revision=None, dry_run=False)` is
the closed individual-operation adapter. Names in the machine-readable inventory
below map to the native owners; unsupported names/arguments fail before writing.
Arguments are explicit data, with native aliases/whole-unit rules, not raw
private keyword forwarding. Completion still requires its own message choice.
`select` with `clear=True` is native selection clearing; no invented clear verb.
`sync` is explicit recovery. Facade policy for an explicitly submitted model pair
matches the CLI even though low-level native authoring remains structural.

## Heterogeneous request vocabulary

`preview` and `apply` take the same exact JSON-shaped object, detached before any
project work. Version 1 requires `schema_version: 1`, a `request_id`, and ordered
`operations`. Optional `model_validation` is `auto`, `required` or `skip`.
No paths, stdin, editors, callables or runtime objects occur in this bulk format.
Acquire such inputs explicitly before submission; strings are already decoded
UTF-8 data. Unknown fields and duplicate JSON keys are errors, never ignored.

| Operation | Required fields and allowed changes |
| --- | --- |
| `create` | `ref`, `title`; optional `id`, `description`, `priority`, `requires`, `after`, `unit`, `parent`, `labels`, `aliases`, `model_override`, `in_milestone`, and (46.02) `disposition`, `reason`, `resolution`, `resolution_target`, `evidence_notes` and `evidence_message`. Creates planned work unless `disposition` is `unplanned` or `rejected`; see [off-plan creation](BULK-PREVIEWS.md#off-plan-creation-4602). Omitted ID requests normal allocation; explicit IDs remain validated. |
| `edit` | Existing `target`, nonempty `changes` containing any of `title`, `description`, `priority`, `requires`, `after`, `unit`, `parent`, `labels`, `aliases`, `model_override`. Values replace fields; omission keeps them and null clears only nullable native fields. |
| `sequence` | `operation: add|edit|remove`, `id`, `fields`. Add requires title/items; edit supplies nonempty title/description/items replacements; remove requires an empty fields object. This is ordinary ordered-container authoring with all native guards. |
| `delivery` | `request`: one complete [31.06 request](MILESTONE-REORGANIZATION.md), including `delivery`, exact source assertions, obligation decisions and companion actions. Inner `request_id`, `expected_revision` and `include_optional` are omitted; the outer operation supplies their context. At most one delivery operation per bulk proposal. |

Gate scope fields, disposition, checkboxes, selection, holds, archive contents,
ownership-policy configuration and completion messages are not generic edit
fields. Milestone/gate changes occur through delivery; release declarations and
ownership policy remain separate individual operations in version 1. Ordinary
sequence operations cannot erase completed claims, bypass active-work guards or
imply cleanup consent. Adding labels never assigns delivery ownership.

Each create has a unique local `ref` matching `[a-z][a-z0-9-]{0,63}`. `$parser`
names that create in task-valued fields, including a forward reference;
`task:$parser:completion` names its explicit completion boundary. Substitute only
structured task-reference positions, never prose, model specifications or labels.
Unknown local refs fail. The token is not a task alias and is never persisted.
Normal aliases resolve against the captured existing catalogue; aliases declared
by new tasks are usable after publication, not as ambiguous proposal shortcuts.

Explicit and automatic IDs allocate together in create order, excluding every
explicit ID before allocating candidates. A preview returns candidate `created_ids`
but reserves no IDs, request keys, event identity or generation. If allocation
inputs change before apply, refuse the stale proposal instead of silently assigning
different IDs. A replay uses the original captured allocation. New task references
can appear in prerequisites, parents, sequences and delivery membership/gate
positions where the resolved task kind is legal.

No field may have two writers after alias/local-reference resolution. This
includes edit versus delivery gate prerequisites, sequence changes versus delivery
transfers, and create versus another operation on the same identity. Conflicts
are rejected rather than resolved by list order. Disjoint field edits can compose.
Explicit operation order controls allocation/insertion and retry identity, not
intermediate validation. Partial joint units and duplicate current owners fail.

For example, this proposed payload creates a task, edits a different task,
revises a real ordered sequence and explicitly changes a milestone's scope:

```json
{
  "schema_version": 1,
  "request_id": "api:parser-delivery",
  "operations": [
    {"kind": "create", "ref": "parser", "title": "Parse input"},
    {"kind": "edit", "target": "01.01", "changes": {"priority": 7}},
    {"kind": "sequence", "operation": "edit", "id": "build",
     "fields": {"items": ["$parser", "G42.1"]}},
    {"kind": "delivery", "request": {
      "targets": [], "source": {}, "destination": null, "position": null,
      "reason": "Add the reviewed parser scope.",
      "delivery": {"milestones": {"red": {"items": ["01.01", "$parser"]}}},
      "actions": {"acknowledge_gates": ["G42.1"]}
    }}
  ]
}
```

This example assumes red already owns only `01.01` at pending `G42.1`, build
currently contains only that gate, and no additional consumer or selection/hold
decisions are needed. A real preview determines the exact required decisions;
the example's acknowledgement is not permission to ignore different impact.
The frozen mixed case additionally covers forward references between two creates.

## One final graph and explicit consent

Capture one source generation; resolve/allot all identities; stage all declarative
changes in memory; then use the native graph, typed resolver and delivery proposal
to validate the combined generation. Reuse their graph witnesses, completed-claim
impact, coverage, sequence order and unit constraints. Do not call individual
writers in a loop or introduce a second migration planner. Valid edge reversals
and ownership swaps may pass even when either independent edit would fail.

The preview exposes exact targets, allocation, before/after fields, memberships,
edge reasons, typed expansions, affected acceptance, release closure, holds,
selection, proposed files/diff and exact required companion decisions.
Invalid syntax, identities or graphs are typed failures. A valid proposal missing
consent can return `can_apply=False` with missing/unexpected decisions; apply
refuses the entire proposal. A preview cannot synthesize approval or repair files.

Only the delivery operation can compose its existing exact `acknowledge_gates`,
`reopen`, `clear_selection` and `cancel_deferrals` sets, plus its explicit reasoned
planning withdrawal to unplanned/rejected. Required decisions come from the final
proposal and both old/new claim graphs, not from a client-provided asserted impact.
Acknowledgement is not gate acceptance. Fresh planning, reconsideration,
completion, retirement/restoration, notes and unrelated disposition changes stay
separate commands. Generic edits that require correction must be explicitly
reopened first, or included in a delivery proposal whose native impact authorizes
that exact correction. No arbitrary lifecycle command list is admitted.

## Revisions, exact retries and publication

`BulkPreview.revision` is an opaque lowercase 64-character SHA-256 token binding
the canonical root, API/policy context, normalized request, allocation, captured
managed files/path bindings/configuration/policy and affected native evidence,
including typed membership/gate expansions. Git/UTC observations used by the
proposal are captured as well. Version 1 may conservatively invalidate on any
managed input change. Clients must not parse a revision or substitute a Git hash.
Apply requires that preview revision, then recaptures and rebuilds under the
native writer lock. A different root, alias, source binding, allocation, scope,
contract, completion cycle or relevant policy means conflict and no new writes.

`request_id` is 1–128 characters from `[A-Za-z0-9][A-Za-z0-9._:-]*`, unique in
the project's native operation-key namespace. Intent includes every operation,
ordered list, model policy, reason and explicit decision. Normalize task aliases
and exact consent sets; JSON object order is irrelevant. Other list order remains
significant. A changed reason, ordering or value with an existing key is
`request_id_conflict`, not a new request. A new key is fresh intent and still needs
a current preview. Matching current destination values alone do not prove retry.

Check a matching retained native receipt before rejecting an old review token.
Only an exact original request with retained allocation and valid postconditions
can return `already_applied=True` without publication or provider execution. A
later affected generation/cycle/decision invalidates the retry (`stale_retry`).
Missing receipts cannot infer past success from matching data. True no-ops do not
reserve keys, append history, upgrade state or repair views.

Publish one authoritative catalogue generation, using native receipts whenever
identity/retry or state coordination needs them. The 28.04 writer owns the exact
native receipt representation; no client database or parallel acceptance store
is introduced by this contract. Preserve task locations, unrelated bytes, file
modes, native child identities and original journal evidence. Never complete a
task as a side effect of a bulk edit.

`publication` is `not-started`, `intent-recorded`, `authoritative`, `complete` or
`unknown`; `recovery` is `none`, `retry`, `sync` or `inspect`. An error carries the
most conservative known publication state. There is no multi-file rollback.
After authoritative replacement, all catalogue changes exist together even if
views are stale. Interrupted native intent is finished only by exact original
retry or explicit sync; unrelated reads/requests report `recovery_pending`.
Recovery reconstructs and revalidates original semantics, preserving allocation
and event identities, and refuses changed/forged inputs. A settled exact retry is
a read-only acknowledgement; use sync for stale derived views, without reapplying
fields over intervening edits. Raw filesystem readers retain existing limits.

## Model validation, bounds and failures

Use [native authoring policy](MODEL-VALIDATION.md) only for explicitly submitted
nonnull pairs, including identical resubmissions. Model-free edits, clear and
unchanged stored pairs do no provider work. Explicit bulk policy without a pair
is invalid. Policy precedence remains invocation > project > user > built-in;
`skip` does structural validation only, `auto` permits an unavailable validator
with an unvalidated warning, and `required` requires a valid interpretation.
Invalid/broken/ambiguous/untrusted authority outcomes retain native distinctions.
One rejected pair prevents the whole new publication. Equal pairs may share
invocation-local work; there is no persistent validation cache.

First validate structural inputs, allocation and the complete proposed graph;
then call providers outside reader/writer locks. Before writing, recheck native
configuration, trust, artifact and field/scope authority. Changed validation
observations cause conflict; never rerun a worker or callback under a writer lock.
A later apply validates afresh rather than treating preview as authorization.
Store raw pairs only; return detached command reports without persistent resolved
descriptions or claims of model execution. An exact already-published retry does
not newly validate its historical result.

Bound requests to 1,048,576 canonical UTF-8 JSON bytes, depth 32, 1–1000 operations
and 10,000 task-reference occurrences across ordinary fields and nested delivery
data. Nested milestone/gate edits also count toward the 1000 mutation budget;
every create/edit/sequence row counts once. Each explicit model spec retains its
16,384 decoded UTF-8 byte native limit. Reject cyclic Python containers, nonfinite
numbers, lone surrogates, custom objects and booleans used as integers. Strict
in-memory admission cannot invoke user serialization hooks. Existing tighter
domain limits remain in force. Parse/capture/render once per generation, not once
per row; no timing threshold or new maximum project size is imposed.

`ApiError` extends the existing `TaskError` category contract: `.code`, `.reason`,
detached `.details`, `.publication` and `.recovery`. Reuse native codes such as
`invalid_arguments`, `invalid_data`, `unknown_identity`, `unmet_prerequisites`,
`conflict`, `recovery_pending`, `io_error`, `interrupted` and provider/model failure
codes. Stable reasons distinguish unsupported operation/combination, duplicate
field, unresolved local reference, stale revision, missing consent, key conflict
and stale retry. Include operation index/target, dependency witnesses and exact
missing/unexpected decisions when applicable. Human messages and Python traceback
text are not machine contracts. No successful subset is reported after rejection.
Unexpected implementation defects remain errors, not success or empty queues.

Within API version 1, preserve names, required fields, meanings and error reasons.
Add optional result fields or new opt-in commands compatibly; clients tolerate
unknown result fields, while request parsers reject unknown intent. Removing or
reinterpreting accepted input needs a new major API contract with an explicit
migration path. API, package and stored-file versions are separate. Keep legacy
file readers unchanged and do not promise old binaries can read new formats.

One documented exception: 39.01 changed the default content of report
`blockers` (label, milestone, release and delivery reports) from every transitive
pair to a `summary` of the distinct blockers outside the filter or scope, and
made the delivery `members` page default to 50 rows, because the old defaults
grew cubically with sequence length. Each report now names its
`blocker_detail`; `blocker_detail="paths"` restores the previous rows and
`limit=None` the previous unbounded page. See [blocker detail](DELIVERY-REPORTS.md#blocker-detail-and-report-size).

## Executable review and later ownership

Run `python3 -B scripts/test.py --pattern test_python_api_contract.py` for the
28.01 protocol witnesses. The pure test-only oracle classifies request admission,
reference/field conflicts, exact consent, validation and retry decisions against
frozen expected cases. Its domain facts stand for results of the existing graph
and transfer engines; it neither implements those engines nor publishes files.
These tests qualify this design, not a working facade, bulk writer or installation.

28.02 must consume the snapshot/result/error/root cases against the real facade;
28.03 must consume request/reference/consent/final-graph cases with actual domain
validation; 28.04 must exercise native publication, exact keys and every affected
recovery boundary. 28.05 owns maintained source/installed workflows. G28.1 reviews
their actual current evidence. Full-suite, package, platform and release claims
remain separate under the [testing policy](TESTING.md#choose-the-verification-scope).
