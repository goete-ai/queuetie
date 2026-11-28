# CLI contract (version 1)

`--json` writes one UTF-8 JSON document, followed by a newline. Successful
command results go to stdout; expected errors go to stderr with empty stdout.
There is no status chatter on JSON stdout. Explicit `--help` and `--version`
are human meta-actions even with `--json`. Wrapper bootstrap and an explicitly
launched editor can write diagnostics to stderr on success; parse JSON stdout
on success, not the entire stderr stream. When JSON stderr is redirected for
machine use, editor output is captured privately until publication succeeds.
Failures retain it at `error.details.editor_output_path`, leaving one error
document on stderr. Interactive editors retain TTY access when stderr is a terminal.
Bootstrap diagnostics precede application startup and are not application errors.
With `--progress`, stderr also carries one JSON progress event per line before
any error document; stdout is unchanged ([progress phases](PROGRESS.md)).

Success has `schema_version: 1`, `command` (canonical verb), `ok: true`,
`exit_code`, and `data`. Error has the same version, command (nullable before a canonical verb has been parsed), `ok: false`, `exit_code`, and `error` with `code`,
`message`, and `details` (an object, possibly empty). Clients should accept new
object keys; never interpret English `message` strings as an error category.
This is the sole JSON format; there is no old-output mode or command-alias dispatcher.

## Captured read reports (01.16)

`read --json --method METHOD [--args JSON_ARRAY] [--options JSON_OBJECT]`
returns one bounded API-v1 report and its captured identity. `args` defaults to
`[]`, `options` to `{}`. The allowlist is:

| Method | Arguments | Options |
| --- | --- | --- |
| `status` | One nonempty task ID | Boolean `context`, `history`, `dependencies` |
| `inventory` | None | Native inventory filters, sort and pagination; explicit integer `limit` from 1 to 1000 required |
| `next_task` | None | Optional native `claimant` string |

Inventory options use API names (`states`, `dispositions`, `parents`, `groups`,
`labels`, `providers` as arrays of strings; `label_mode`, `search`, `sort` as
text; `has_model` as boolean; `min_priority`, `max_priority`, `offset`, `limit`
as integers). Native filter validation still applies. Unknown methods/options,
wrong shapes, duplicate JSON keys, nonfinite numbers and invalid Unicode are
refused. Combined UTF-8 `--args`/`--options` input is at most 16,384 bytes.
Requests execute no providers, mutations or arbitrary methods.

Success `data` is `{snapshot: {version: 1, root, revision, cursor}, report}`.
`report` equals the existing API-v1 query result data. The root is canonical and
absolute. Revision and recovery cursor identify the **same single capture** as
the report; no later probe supplies its identity. A publication after capture
does not relabel that report. Typed query refusals retain native error fields
and add `error.details.snapshot` with the same identity. Failures before capture
(including malformed requests or unreadable state) have no snapshot identity.
For claimant-aware `next_task`, native `all-claimed` data is a successful report
with exit 0, unlike the convenience `next` command's exit 3.

The command is JSON-only and emits a compact envelope. Success is at most 1 MiB,
error output at most 64 KiB. A larger report is refused whole, with exit 2,
code `invalid_arguments`, reason `response_too_large`, limit and captured
identity in error details; no partial rows or truncated Markdown are emitted.
There is no implicit unlimited inventory, batching or cached snapshot handle.

`read --json --stdin` (48.05) answers many requests from one process.
- **Framing:** each input line is one strict JSON object with `method`,
  optional `args` and `options` (as above) and an optional string or integer
  `id`. Each response is one line on stdout in the envelope above, plus the
  echoed `id`, flushed when written. Blank lines are ignored.
- **Capture reuse:** before each request the loop probes the revision. An
  unchanged project is answered from the capture it holds; after a change it
  captures again. Every response's `snapshot` names its own capture, so two
  answers from different generations are distinguishable.
- **Errors:** a malformed line (reason `invalid_request`), an over-long one
  (more than 16,384 bytes, reason `request_too_large`) or a refused request
  produces an error line, also on stdout, and the loop continues. Responses
  keep the 1 MiB and 64 KiB bounds.
- **Exit:** end of input exits 0 and an interrupt exits 130. `--stdin` cannot
  be combined with `--method`, `--args` or `--options`.
- **No writes:** the loop writes no tracker files and holds no lock between
  requests. It is not a service: it serves only its own stdin and exits when
  the caller closes it. See [CLI scripting](CLI-SCRIPTING.md).

`watch` start events advertise `read_reports: {version: 1, methods: [...], stdin: true}`;
`stdin` (48.05) means `read --stdin` is available.
Clients may use only recognized advertised methods. Older servers omit this
key; retain revision-probe validation of their original commands. Independent
read calls are not an atomic transaction: admit a set only when each success
or refusal matches the expected root/revision and cursor, and still reject
superseded watch/session results. Use `revision --since CURSOR` for stream gaps.
Existing `status`, `next`, `revision` and API query formats are unchanged.

```sh
queuetie read --method status --args '["01.01"]' --options '{"context":true}' --json
queuetie read --method inventory --options '{"states":["pending"],"limit":50,"offset":0}' --json
```

## Exit status

| Code | Meaning |
| --- | --- |
| 0 | Command succeeded (including empty inventories, previews and drained plans). |
| 1 | `compare` succeeded and found differences; `ok` is true. |
| 2 | Invalid input, usage, data, workflow conflict, pending recovery, or I/O failure. |
| 3 | `plan --id` has pending work but no recommendation, or claimant-aware `next` skipped every candidate; returned data is valid. |
| 130 | Interrupted; inspect the project before retrying. No rollback is promised. |

A closed downstream output pipe retains exit 0 behavior. A deferred fallback in
`plan --id` is a recommendation for reconsideration, not permission to select it.
Its JSON `fallback` and deferral information remain in the plan. `--ready` is a
prerequisite-ready inventory, not a guarantee of selectability.

## Review baselines (38.03)

`baseline record NAME [--note TEXT]` and `baseline retire NAME [--reason TEXT]`
support `--dry-run`, `--request-id` and `--expected-revision`, and share the
native lock, recovery and project-wide request namespace. `baseline list [--all]`
, `baseline show NAME [--scope KIND:NAME]` and `baseline report` (38.04; see
[report command](SCOPE-HISTORY.md#report-command)) are read-only. Their Python
operations are `record_baseline` and `retire_baseline`, with
`Snapshot.baseline_status`. See [scope history](SCOPE-HISTORY.md#baseline-commands).

## Cooperative task claims (36.02)

`claim`, `renew`, `release` and `takeover` require `ID --claimant NAME`.
Acquisition, renewal and takeover accept `--lease DURATION` (default `1h`, positive
integer `s/m/h/d`, maximum `30d` per request). Renewal extends the retained deadline.
Live takeover requires `--force --reason TEXT`; expired takeover needs neither.
Claimants are unauthenticated ASCII tokens. All four commands support `--reason`,
`--dry-run`, `--request-id` and `--expected-revision`, and share the native lock,
recovery and project-wide request namespace. Their canonical Python operations
are `claim_task`, `renew_claim`, `release_claim`, `takeover_claim`.

Only planned pending selectable work can be acquired, including gates under
ordinary selection rules. A joint lease covers every pending unit member.
Claim commands leave global selection, disposition, deferral and DONE unchanged.
Completion, withdrawal/rejection and retirement explicitly terminate affected
leases; reopening/restoration retain history without reviving them.

Status, next and plan add optional `claim` objects with retained identity, members,
claimant and UTC timestamps, plus derived `status` and `reclaimable`. History adds
`claim_history`; summary status adds `claims` after claim use. Legacy claim-free
rows retain their shape. Expiry occurs at the deadline, stays visible and writes
nothing on read. Default `next` keeps existing selection rules. `next --claimant`
ignores global current, skips others' live leases and explains each in
`claim_skips`. When every candidate is skipped, it returns a successful JSON
envelope with `selection_status: all-claimed`, exits 3 and emits no ID in `--id`
mode. An actually drained queue retains normal behavior.

Typed `conflict` reasons include `claim_conflict`, `claim_missing`,
`claimant_mismatch`, `claim_expired`, `stale_revision`, `stale_retry` and
`request_id_conflict`; acquisition eligibility uses `unmet_prerequisites` /
`claim_ineligible`. A concurrent loser publishes nothing. Previews reserve no
identity. Recovery retains the original event; exact keyed retries are read-only
until a later lease decision invalidates them. Claim events always have
`completion_evidence: false`. See [claims and leases](CLAIMS.md) for the schema-10
storage, clock, lifecycle, freshness and administrative-history contract.

## Provider administration

`providers` is one canonical command with five explicit actions: `list`, `show`,
`check`, `approve`, `revoke`. The common JSON envelope uses `command: "providers"`
and `data.operation` names the action. Metadata list/plain show are nonexecuting
previews, not verified authorization. `show --review` reads reviewed artifacts;
`show --load` and `check` without a corpus perform approved import/interface
inspection with no model specification or parser call. `check --suite` runs only
the supplied bounded data corpus. Approval and revocation write user authorization
state, never task state. Help/completion do neither discovery nor imports.

Exit 0 means the explicit operation succeeded. Missing-provider plain show is
successful inspection data; missing-provider load/check is exit 2. A failed or
incomplete conformance report also gives exit 2, under `error.details.report`.
Stable selection/trust reasons are in `error.details.reason`, not inferred from
message text. Host interruption retains exit 130 and broken pipes retain exit 0;
neither implies rollback of an authorization already published. Incidental worker
output is not mixed with either JSON stream. See the complete
[administration contract](PROVIDER-ADMINISTRATION.md) for arguments and scopes.

## Stable error codes

| Code | Meaning |
| --- | --- |
| `invalid_arguments` | Parser usage, mutually incompatible modes, or invalid inspection options. |
| `invalid_data` | Invalid ordinary configuration, file contents, metadata, journal, corpus, or field value. Provider settings have the dedicated code below. |
| `unknown_identity` | A requested or referenced task, sequence or group is absent. |
| `unmet_prerequisites` | The dependency graph prevents the requested transition. |
| `conflict` | Duplicate identity, incompatible lifecycle/selection, or changed publication inputs. |
| `recovery_pending` | A durable unfinished operation must be explicitly recovered. |
| `io_error` | An expected filesystem, input/output, or subprocess-access failure. |
| `interrupted` | The user interrupted an operation. |
| `model_validation_failed` | Model authoring, strict standalone description, or an explicit catalogue/unit check failed its policy; details retain all outcomes. |
| `provider_configuration_failed` | Invalid native provider settings, captured user/invocation configuration, or registry inputs. |
| `provider_selection_failed` | An explicit provider operation could not select its required candidate; retain the typed reason/selection report. |
| `provider_trust_failed` | An authorization store, record or explicit trust operation failed. |
| `provider_artifact_failed` | Capturing or verifying a provider artifact failed. |
| `provider_plugin_failed` | Required provider loading or conformance checking failed; retain the complete report. |

Codes are assigned at the originating validation boundary, never inferred by
matching English text. Optional-group and deferred/active selection guards are
workflow conflicts; invalid stored structures remain data errors.

When publication fails, `details.publication` can be `may-have-started`, with
`files` and recovery guidance. This is deliberately conservative: an I/O error
may occur after replacement or fsync. An automatically allocated addition can
supply `candidate_id`; inspect it before another `add`, which is a new request.
An editor failure can supply `draft_path`; its text remains available for recovery.
These details are diagnostics, not authorization or transactional rollback.

## Success data by command/view

| Command/view | `data` shape |
| --- | --- |
| `providers ACTION` | Operation-specific discovery, recorded trust, review, load/check report, or explicit authorization receipt; no task definition. |
| `model describe` | Exact `model_override` and typed `model_resolution`; no tracker required. `--strict` requires `valid`, otherwise exit 2 with the complete pair/resolution in error details. |
| `init`, bare `status` | Object with task counts, queue state, selection, nullable HEAD, root and file bindings. |
| `add`, `edit` task | Object with actual `task` ID, title, description, priority/metadata, lifecycle/eligibility and operation. |
| `edit ID --also ID ...` | Object with ordered `tasks`, matching status objects in `items`, operation/result, current selection and nullable HEAD. |
| `done` | Object with operation, addressed task, result, current selection and nullable HEAD. |
| `remove` | Object with requested/removed/already-removed IDs, current-selection consequence and retained-history flags. |
| `reopen`, `restore` | Object with addressed/affected IDs, reason, can-apply/already-applied/recovered flags and nullable operation identity. A restore whose typed references follow later container renames adds `reference_mapping` (`{reference, restored}`, 44.15). |
| `move` | Atomic `sequence_transfer` report: canonical request, ordered targets, old/new memberships, gate effects, explicit associated actions, no-op/retry/recovery status and evidence basis. See [public moves](SEQUENCE-MOVE-CLI.md). |
| Sequence operations | Object with sequence identity, title, description, ordered members and progress; removal preserves members. `add`/`edit` with `--sequence`, `--milestone` or `--release` accept `--start-requires`/`--start-after`. |
| `status --sequence` | Object with `sequences` array in catalogue order. |
| Task `status` | Live eligibility/definition object or explicitly archived `status: removed` object. |
| `status --review` | Live unplanned inventory, with `inventory_scope`, full `review_count`, existing filters and a default 50-row page. See [live review](UNPLANNED-REVIEW.md). |
| `status --rejected` | Live rejected register, with `inventory_scope: "live-rejected"`, full `rejected_count`, per-row `rejection` and `decision_history`, existing filters and a default 50-row page. See [rejected decisions](REJECTED-AUTHORING.md#inspect-rejected-decisions). |
| Inventory `status` | Object with `items`, total/matched/displayed counts, filters, sort and pagination. See DISCOVERY.md. |
| `status ID --context` | Object with full joint definitions, group prose, document links, prerequisites, selection and nullable `sequence_context`. |
| `status ID --history` | Object with retained event/message history, provenance and separately ordered deferral history. |
| `status ID --impact` | Object with affected completed claims, explanatory paths and required explicit decisions. |
| `status ID --dependencies` | Object with prerequisite/dependant paths, sequence position and hypothetical completion consequences; inherited container barriers add `start_barriers` rows with `provenance`. |
| `prerequisites REF` | Detached inspection of one boundary. A `KIND:NAME:start` boundary reports `start`, `members`, `barriers` and `blocked_members`. With `--requires`/`--after`, a preview/apply report with `edits`, `revision`, and, when any barrier exists, `start_barriers` and `barrier_changes`. See [start barriers](ENTITY-PREREQUISITES.md#container-start-barriers-3701). |
| `next`, `next --id` | Strict selection with `selection_status`, canonical `task` or null, and explicit optional-policy scope. |
| `plan`, `plan --id` | Object with forecast, deferrals, counts, current work, policy and advisory flags. |
| `plan --ready` | Array of prerequisite-ready units with deferrals. Empty is `[]`. |
| `sync`, `select`, `defer`, `undefer` | Operation/result, HEAD/current; waiting operations also include task and nullable current deferral. |
| `note ID` | Object with operation/result, task, already_recorded and note event; note events explicitly have completion_evidence false. |
| `check` | Counts, journal record count, evidence policy and warnings. |
| `compare` | Named difference arrays/objects; all empty means equal. Without `--json`, the existing diff object is printed directly. |
| `apply --dry-run` / `apply` | The `Project.preview` report (`can_apply`, `required_actions`, `missing_actions`, `unexpected_actions`, compact changes, proposal `revision`) or the `Project.apply` result (`changed`, `already_applied`, `created_ids`, `operation_id`, `publication`, `recovery`). |
| `rename --dry-run` / `rename` | A native preview, or the published result. `--release`, `--milestone` and `--sequence OLD=NEW` are repeatable and may be mixed. The report has: `renames` (`{kind, from, to}`, sorted by kind and name); `rewritten_references` (`{holder, field, before, after}`); `configuration` (roadmap filters before and after, or null); `views` (generated pages `removed` and `added`); `history_event`; proposal `revision`; and, from `--dry-run`, `generation_revision`. Applying requires `--expected-revision`. Refusals: `completed_claims` with `reopen_required`, `recycled_identity`, `duplicate_identity`, `configuration_rewrite` and `stale_revision`. See [container renames](CONTAINER-RENAMES.md). |
| `reorder --dry-run` / `reorder` | A native preview, or the published result, with: `order` (`{kind, before, after}`); for sequences `next` (`{before, after}`) and `strict_order` (`first_changed` and up to 10 IDs each side); for releases `forecast` (`order`, `ranks`, and `head` under release order, else a `note`); for milestones `presentation_only: true`; `changed`, proposal `revision` and, from `--dry-run`, `generation_revision`. With `--chain` (releases, `--before`/`--after`) it adds `chain` (`{release, left, right, previous}`), `edge_changes` (`{dependent, relation, removed, added}`) and `prerequisite_edits` (a request-file body). Branching chains are refused with `ambiguous_chain` and its `links`. Unknown names are `unknown_identity`, and invalid positions or incomplete orders are `invalid_arguments`. |

Lifecycle state is separate from eligibility. Archived completion is historical,
not a live checkbox. Dates, HEAD and event identities remain null when unknown;
no timestamps, validation claims or completion messages are invented.
Stable ordering follows the documented catalogue/sequence/filter contract.
Python operation and Tracker return values are not wrapped in this CLI envelope.

Example: `queuetie status --json | python3 -c 'import json,sys;
print(json.load(sys.stdin)["data"]["pending"])'`.


## Date-wait result fields

`defer --until YYYY-MM-DD` uses the existing command/envelope. Evaluated date
records have `mode: "date"`, `until`, `timezone: "UTC"`, `evaluated_on` and
`remaining_days`; `for_commits`, `elapsed_commits` and `remaining_commits` are
null. `evaluated_on` identifies the snapshot's UTC day, not a persisted timer
firing. Existing modes keep their result fields. A mixed forecast unit's detailed
`deferrals` array remains authoritative: a null aggregate `remaining_commits`
does not necessarily mean an indefinite wait. Inspect the mode of each record.
Invalid date arguments or conflicting lifetime flags return `invalid_arguments`;
a malformed stored date or unsupported stored timezone is `invalid_data`.


## Progress-note results

`note` records an observation, not completion. Its `note` result has operation
`note`, `operation_id`, `message`, `digest`, `request_id` (nullable), `recorded_at`,
`head` (nullable), `provenance`, `source: "task-state"`, `complete_at_recording`,
and `completion_evidence: false`. `already_recorded` is true only when an explicit
request key replays that same target and normalized text. Conflicting reuse is
`conflict`; unknown targets are `unknown_identity`; new notes on retired tasks
are `conflict`. There is no empty-message mode. Preview adds a `note` proposal to
the common preview data. See [notes](NOTES.md) for the complete contract.


## Shared-field edits

`edit --also` validates every explicit target before publishing. Its common preview
shape lists all named tasks, including no-op members; an unknown member reports
`unknown_identity`, a removed member reports `conflict`, and duplicates report
`invalid_arguments`. Errors never return a successful partial `items` array. A
publication error includes `details.tasks` and guidance to inspect the catalogue
and use `sync` for a stale TODO. See [explicit sets](BATCHES.md).

## Optional labels (0.15.0)

Task `add/edit --labels [LABEL ...]` replaces the entire label set, with no values
meaning clear. `status --label LABEL` filters exact normalized membership and
may be repeated for OR. There is no sequence-container label option or new verb.
Status/inventory rows include `labels: []` for unlabeled items; inventory echoes
normalized `filters.labels`. Compare uses `metadata_changes[].fields.labels`
and previews use `fields[ID].labels` before/after arrays. These are additive data
fields under the existing JSON envelope version 1. Empty versus missing metadata
is equivalent; read-only commands do not rewrite spelling. See [labels](LABELS.md).

## Native strict selection and explicit identities (0.19.0)

`next` never substitutes the advisory planner. In declaration/member order,
then unsequenced catalogue order, the first incomplete enabled planned task either has
`selection_status: "ready"` and a canonical `task` ID, or fails with exit 2.
Ready results also contain `title`, lifecycle `status`, `sequence`, `unit`,
`members` and `include_optional`. An empty authorized queue in an all-planned catalogue returns
`selection_status: "complete"`, `status: "complete"`, `task: null` and
`include_optional`. `next --id` prints the ID or `no_task` on success; JSON mode
always retains the envelope and data object.

Task 24.04 excludes unplanned/rejected identities from both strict selection and
advisory forecasts, independently of optional inclusion or wait expiry. When no
authorized planned candidate remains but off-plan identities exist, `next`
returns `selection_status: "no-planned-work"`, `status: "no-planned-work"`,
`task: null`, `review_count` and `rejected_count`. ID-only success still emits
exactly `no_task\n`; this token is not proof that retained features were delivered.
Default status and generated pending views retain separate review/rejection
identities. `plan --ready --json` retains its existing list shape with planned
units only. Task 24.05 adds the [inspection fields and filters](PLANNING-INSPECTIONS.md)
without adding prose or review IDs to implementation ID streams.

Blocked work has error code `unmet_prerequisites`; an active deferral or another
active work unit has `conflict`. `error.details.selection_status` is respectively
`blocked`, `deferred`, or `other-active`, with `task`, `blockers`, `deferrals` and
`current` for inspection. No task token is printed on failure. Do not convert
nonzero exit status into `no_task`. `plan --id` keeps its existing advisory and
deferred-fallback behavior, including exit 3 for a valid plan without a recommendation.

Task operands accept explicitly recorded aliases, but IDs in results, dependency
metadata, sequence members, receipts and journals remain canonical. `--aliases`
on add/edit supplies a replacement ordered list; empty clears it. It is not a
sequence field or a command alias. `status ID --context` adds nullable
`sequence_context`: `sequence`, `title`, `description`, ordered `items`, and
nullable `gate` (`task`, `description`, `closed`). Use the exact returned sequence
name with `status --epoch NAME`, and the gate ID with `status ID --history`.
Numeric epoch shorthand and parsing task titles are not part of this interface.

## Organizational parentage (0.20.0)

Task add/edit/status/inventory rows add `parent`, immediate `children`, and
absolute `depth`. Archived rows retain historical `parent`, empty `children`,
and null `depth`. The existing envelope remains version 1.

`status [ID] --tree` returns `view: "tree"`, optional `root`, `roots`, `total`,
and flat preorder `items`; rows contain `task`, `title`, `parent`, `children`,
relative `depth`, `state`, and `optional`. This is not dependency order or a
recursive JSON structure. Parent-cycle errors retain `invalid_data` with
`details.relationship: "parent"` and a closed `details.cycle` witness. Invalid
parent references supplied for writes report `unknown_identity`; orphaning
removal reports `conflict`, not `unmet_prerequisites`. See [parentage](HIERARCHY.md).

## Planning inspections (24.05)

`status --disposition planned|unplanned|rejected` and `status --parent ID` are
repeatable inventory filters. Values within one category form a union; categories
compose with AND, including lifecycle, labels and stored model providers. Parent
aliases resolve to canonical live/removed identities and match direct captured
parent relationships. Inventory selection still includes removed rows unless a
lifecycle filter excludes them.

Task, context, tree, sequence-member, dependency and reopen-impact inspections
expose disposition independently from completion and eligibility, with compact
actual `planning_decision` evidence and effective `delivery_membership` where
applicable. History preserves full events and captured removal state; unknown
past state is not filled from the current task. Three-value live and removed
disposition count maps remain complete before filtering/page slicing, with
separate matched maps. All additions use the existing version-1 envelope.
See [planning inspections](PLANNING-INSPECTIONS.md) for exact fields, scopes,
comparison semantics and safe reason rendering.

## Live unplanned review (26.03)

`status --review` narrows inventory to live unplanned records, excluding archives;
its default `limit` is 50. The data adds `inventory_scope: "live-unplanned"` and
`review_count` (all live unplanned records before filters or pagination). Existing
`total`, `matched`, `displayed`, count maps, filters, sort and pagination retain
their definitions. Removed-state and other-disposition filters are incompatible;
pending/done states may narrow the page. Explicit model resolution retains its
existing opt-in policy and cannot be combined with `--id`.

Human `status --review --id` emits canonical review IDs only, one per line;
a successful empty page emits zero stdout bytes, not `no_task`. JSON mode retains
the complete inventory. `status --rejected --id` follows the same rules for the
rejected register; `status --id` without `--review` or `--rejected` is invalid. No review IDs
or explanation text are added to `next --id` or `plan --id`; their delivery-only
contracts are unchanged. The ordinary overview distinguishes an empty project,
archive-only records, complete live planned work and an empty delivery queue with
retained review/decision records. See [live review](UNPLANNED-REVIEW.md).

## Atomic model authoring (13.03)

Task `add`/`edit` accept `--model-provider PROVIDER` paired with exactly one of
`--model-spec SPEC` or `--model-spec-file FILE`. `FILE=-` consumes UTF-8 stdin.
`--clear-model` removes the whole override; clearing an absent override is a
no-op. The same option on add explicitly delegates (no stored field). No model
option may be repeated. No provider-only or specification-only replacement is
accepted. Sequence containers reject model options.

The existing `edit --also ID...` applies one shared pair or clear operation to
an explicit alias-aware set. An invalid target/final graph publishes no subset.
`--dry-run` reports one `fields.ID.model_override` before/after object (null means
absence) without reserving an ID or creating a missing lock. Unchanged pairs
produce no field delta. Normal results retain the existing `metadata` shape;
batch `data.items` has the per-item snapshots. Task 13.05 additionally exposes a
detached top-level `model_override` pair or null on individual task reports.

`--editor` still edits only the description; supplied model flags compose with
that edit. It cannot be combined with `--also` or `--dry-run`. A model file/stdin
source is captured and structurally checked before launching the editor, never
resampled after it. At most one of description/specification may consume stdin;
separate real files are allowed. File paths are relative to the invocation's
working directory; use `./-` for a literal dash filename. Specification input
has the [native format](MODEL-OVERRIDES.md) 16,384-byte UTF-8 bound and preserves
all decoded text. Special specification files are rejected; pipe via stdin.

Argument conflicts use `invalid_arguments`; malformed model data uses
`invalid_data`; I/O failures use `io_error`; stale configuration/editor bindings
use `conflict`. These remain exit 2 under this contract. There is no provider
availability requirement or provider validation/result claim in structural
13.03 authoring. See [the authoring guide](MODEL-AUTHORING.md) for examples.

## Raw model-request inspection (13.05)

The [raw inspection guide](MODEL-INSPECTION.md) enumerates definition-bearing
reports and their detached `model_override` pair-or-null field. Null means absent
metadata, not a valid stored null object. This adds data fields, not a new envelope,
exit-status convention, provider lookup or resolution result.

`status --model-provider PROVIDER` filters exact raw identifiers (repeat for OR).
`--has-model` / `--no-model` filter presence/absence and are mutually exclusive.
These imply inventory mode, reject item/sequence/tree view combinations and reject
provider-plus-no-model. Malformed identifiers/combinations use `invalid_arguments`
(exit 2); valid unknown providers produce ordinary empty success. Returned filters
include sorted `providers` and boolean-or-null `has_model`.

Model-only comparisons populate `metadata_changes[].fields.model_override` with
`local` and `incoming` values, never `definition_changes`. Authoring previews use
`fields.ID.model_override.before/after`. Both preserve exact raw values and use
null for absence. Human displays safely quote/escape specifications, label compact
truncation and retain full values in detail and generated reading views. ID-only
output remains unchanged. Actual provider resolution belongs to groups 14–16.

## Native model lifecycle (13.04)

Existing done/reopen/remove/restore commands retain the native request without
provider discovery or execution. No additional model flags are necessary for these
operations. Structural errors remain errors; an absent or now rejecting plugin
cannot veto an unchanged historical definition. Preview and retry semantics remain
those of the existing lifecycle commands.

A changed removal archive after catalogue publication fails recovery with `conflict`
(exit 2), preserving all managed files. The receipt's original catalogue identity
binds the complete archived definition, including the model pair and its original
escaping. See [model lifecycle](MODEL-LIFECYCLE.md). Successful completion does not
add inferred model-execution claims to the journal or completion event.

## Joint-unit model requests (13.06)

[Unit requests](MODEL-UNITS.md) define the additive `unit_model` object with
`status`, aggregate `model_override`, and ordered `members` records containing
`task`, `complete`, and raw `model_override`. Normal addressed status, context,
next, explicit select, forecast/ready rows and non-null plan current results
expose it. It covers every live member, including completed ones; existing
pending `tasks` arrays and scheduling/status fields retain their meaning.

Only uniform has a non-null aggregate pair; mixed/conflict do not imply blocked
work and do not fail ordinary checks or selection. Removed addressed status,
drained next and cleared select have null unit reports rather than invented
empty/historical units. Inventory and nested context definitions remain compact
per-item projections; normal addressed status adds the complete unit report.
No provider work is performed, and persisted selections do not acquire reports.
Existing JSON envelopes, stream rules, exit codes and ID-only output are unchanged.

## Model authoring revisions (13.07)

An add/edit model request still uses the existing flags and JSON envelope. CLI
model edits bind target identities, prior pairs and other explicitly edited
fields before reading the specification. Stale input produces `conflict` with
reference or field details; no automatic retarget or partial explicit-set write
is attempted. Independent field changes are retained. No model-validation status
is implied. Description-editor revision and saved-draft behavior remain in force.
See [publication semantics](MODEL-PUBLICATION.md) for lock-free preflight, previews,
add candidates, and exact retry versus sync recovery limits.


## Native provider configuration boundary (15.06)

Ordinary commands accept and structurally validate `[providers]` in project
`queuetie.toml` without loading providers or reading user provider settings.
Structural violations use `invalid_data` with `error.details.category` equal to
`provider_configuration` and stable `source`/`reason` details. Rejected provider
keys and values are not echoed. Configured `authoring_policy` is captured for the
later model-policy commands, not yet enforced by add/edit. No new provider CLI
flags or administration verbs are added in this task. See the full
[configuration contract](PROVIDER-CONFIGURATION.md) for explicit callable capture,
precedence, snapshots and selected-plugin `invalid_provider_config` failures.

## Explicit model authoring policies (16.01)

Task add/edit accept `--model-validation auto|required|skip` for an explicitly
supplied pair. User/project default policy applies when the flag is absent.
Successful writes, no-ops and previews add `data.model_validation` with `policy`,
`policy_source`, `accepted`, and ordered grouped `results` containing canonical
`tasks`, the exact `model_override` and its `model_resolution`. No report is stored.
Failures exit 2 with `error.code = model_validation_failed`, full grouped results
at `error.details.model_validation`, and `publication = not-started`. Invalid
native configuration/flags retain their existing typed categories. Clear and
unrelated operations have no validation result. See [the policy contract](MODEL-VALIDATION.md).

## Explicit resolved model reports (16.02)

`status`, `plan`, `next` and `select` accept `--resolve-model` once. It requires
an addressed/materialized status view and rejects `--id` (also with `--json`)
and `select --clear` before work. Raw and ID-only modes are unchanged.

The flag adds `model_resolution` beside materialized task `model_override` fields,
after filtering/pagination and normal scheduling/selection. Native `metadata`
copies stay exact. Every complete unit member is retained; only uniform unit
aggregates receive a common interpretation, while other aggregates use null.
Raw pairs never change. Reports include typed descriptions/diagnostics and host
provenance using the resolver schema, never incidental worker output.

An invalid/unavailable/failed model result is still successful inspection data
(exit 0); no fallback, auto-deferral or strict-check policy is implied. Configuration
and authority setup failures for explicit requests are typed data. Ordinary
structural/selection/argument errors retain their existing failure envelopes.
Absent requests are `not_applicable` without optional provider work. Selection
is committed before its optional unlocked inspection; interruption does not undo
that write. No resolution fields are persisted. See the complete
[resolved inspection contract](MODEL-RESOLVED-INSPECTION.md).


## Standalone model description (16.03)

`model describe --provider PROVIDER --spec SPEC` (or `--spec-file FILE`, with `-`
for UTF-8 stdin) uses the same `model_override`/`model_resolution` shape as task
inspection. The canonical envelope command is `model`. Non-strict resolution
failures are successful inspection data (exit 0); `--strict` accepts only `valid`.
A strict failure uses `model_validation_failed`, exit 2, empty stdout, and the
complete raw pair/resolution plus `required_status: "valid"` in error details.
Structural/usage/input errors are errors with or without strict mode. Interruption
uses `interrupted`/130; broken-pipe handling is shared with the existing CLI.

Only explicit `--root` supplies project context; no working-directory project
search occurs. Bare/config-only project directories work without initialized task
files. Sources/config/trust use the existing native provider options, and discovery
cannot remove the bundled root. There is no auto-approval, live request or persistent
interpretation cache. See [standalone semantics and input limits](MODEL-DESCRIBE.md).


## Explicit catalogue model checks (16.04)

`check --models` covers all live tasks, including completed/optional definitions;
`--strict-models` implies it and additionally fails unvalidated requests. Absent
overrides remain accepted delegation. `--model-scope live|archived|all` requires
one of those flags and defaults to live. `--single-model-units` independently
rejects mixed/conflicting exact raw pairs in complete live units; used alone it
performs no provider work. Archive interpretation scope does not manufacture or
merge historical units.

Opt-in success data adds `model_check` with policies, task/unit scopes, fixed
status counts, exact task rows, complete unit members and all issues in stable
order. Model-policy failure uses exit 2 and `model_validation_failed`; stdout is
empty and stderr's `error.details.check` contains the **entire** structural result
and model report. Non-strict unvalidated outcomes are warning data on exit 0;
provider diagnostic warnings on valid outcomes do not fail either model policy.
Structural/evidence/generated-view errors precede provider execution and retain
their existing error contract. Ordinary `check` emits no new field and remains
structural and provider-free. See [full model-check contracts](MODEL-CHECKS.md).

## Safe model presentation and completion (16.05)

The [presentation guide](MODEL-PRESENTATION.md) defines model inventory filters,
raw/resolved status meanings and metadata-only completion. Static help/version/
flags never discover providers. Dynamic provider suggestions do not load plugins
or grant trust. General human/argument diagnostics escape terminal controls and
line-forging characters. All CLI JSON now uses ASCII escapes, preserving exact
decoded strings and the existing envelopes, field names, status/reason codes,
stream placement and exit behavior. This is not a new protocol version or secret
redaction: specifications and plugin diagnostic text must not contain secrets.


## Finalized model CLI contract (16.06)

There is **one** version-1 envelope, shared by task commands, `model describe`,
and all `providers` actions. All three paths use the same JSON writer and error
reporter. Success has `data` and no `error`; failure has `error` and no `data`.
JSON strings use reversible ASCII escaping. Each document has exactly one final
newline; raw specification newlines remain escaped inside its string, not extra
stream records. Incidental worker stdout/stderr, binary output and unexpected
exception messages are captured privately and never replayed into either CLI
stream. Worker counts/limits/cleanup and permitted structured diagnostics remain
in the existing results. These diagnostics and raw specifications are not a
secret-redaction service: never put credentials in them.

### Command identity and field presence

The canonical top-level verb is stable on success and expected failure:
`status`, `check`, `add`, `edit`, `model`, or `providers`, not a new nested-command
spelling. Provider success data identifies its action in `data.operation`.
Standalone description retains exactly the task-compatible `model_override` /
`model_resolution` structure rather than adding an operation wrapper.

Usage errors retain the canonical verb once argparse has selected it, including
unknown trailing options reported by the root parser after a nested action.
Before a verb has been parsed, `command` is null. An option value that happens to
spell `model` or `providers` is not a selected command. Host interruption during
argument validation/lazy dispatch also retains the parsed verb. Help/version
remain the explicit human meta-actions described above.

Field-presence and vocabulary snapshots are in
`tests/fixtures/model-cli-contract-v1.json`; executable assertions are in
`tests/test_model_cli_contract.py`. Clients should still accept additional object
keys. These snapshots do not freeze paths, timestamps, worker PIDs, fingerprints,
or provider-owned description schemas.

### Failure classification and retained results

The outer error code describes the failing command boundary; nested reasons
identify its precise cause. Both are assigned from typed validation boundaries,
exception classes, and machine-readable reason values, never English wording.
Changing diagnostic text must not change `ok`, `exit_code`, or `error.code`.

| Boundary | Outcome | Complete details |
| --- | --- | --- |
| Ordinary raw inspection | Exit 0; requests remain raw; no resolution is requested. | Existing view data; no fabricated interpretation. |
| `status ... --resolve-model`, non-strict `model describe` | Exit 0, even for invalid/unvalidated/plugin-error resolution data. | Exact pair plus status, reason, identity, description schema/description, diagnostics and host provenance. |
| `model describe --strict` without a valid result | Exit 2, `model_validation_failed`. | `error.details.model_override`, `model_resolution`, and `required_status: "valid"`. |
| Rejected `add` / `edit` model policy | Exit 2, `model_validation_failed`. | `error.details.model_validation` contains policy, policy source, acceptance and all grouped task/request results; `publication: "not-started"`. |
| Failed `check --models`, `--strict-models`, or `--single-model-units` | Exit 2, `model_validation_failed`. | `error.details.check` retains the structural report and complete `model_check`: scopes, policies, counts, tasks, units and ordered issues. |
| `providers show` for a missing provider | Exit 0, metadata inspection. | Existing provider selection preview. |
| Required provider load/check cannot select a provider | Exit 2, `provider_selection_failed`. | Typed `reason` and the complete `selection` report where available. Missing, disabled, ambiguous and untrusted selection reasons remain distinct. |
| Required provider interface or conformance result fails | Exit 2, `provider_plugin_failed`. | `reason` and complete `report`, including actual inspection/conformance and worker observations. |

`check --models` permits unvalidated outcomes with warnings; `--strict-models`
makes them errors. Absent overrides are `not_applicable` and do not fail strict
checks. Unit-policy failures are independent of provider interpretation and do
not globally invalidate scheduling. `auto`/`required`/`skip` authoring policies
retain their documented acceptance rules; this finalization does not tighten or
loosen those policies.

Malformed native model input is still `invalid_data`; invalid flag combinations
are `invalid_arguments`. Invalid provider configuration at the structural/capture
boundary is `provider_configuration_failed`, retaining `category`, `reason` and
`source`. A changed captured configuration remains a `conflict`, not an invalid
specification. Native project structural failures happen before model inspection.
User configuration/trust failures captured *as resolution data* retain their
`plugin_error` status/reason; required consumers then fail under
`model_validation_failed` with those complete results. An authoring configuration
failure before a policy/result could be captured is a configuration error, not a
fabricated model-policy report.

For provider administration, malformed/unsafe authorization records and failed
explicit trust operations use `provider_trust_failed`; artifact capture or
verification errors use `provider_artifact_failed`; registry input errors use
`provider_configuration_failed`. Untrusted *selection* remains
`provider_selection_failed` with `provider_untrusted`/`binding_untrusted` reasons.
A malformed conformance corpus or over-limit host report is `invalid_data`, with
a typed reason, not a claim that a plugin rejected a model. Unicode input failures
use `invalid_data`; filesystem/input/output failures use `io_error`. A changed
reviewed fingerprint remains `conflict`. No old-code aliases or alternate output
mode are added for the 0.20.1 development snapshots.

### Interruption and closed pipes

A host `KeyboardInterrupt` or typed `TaskError(code="interrupted")` produces exit
130 and an `interrupted` error document on stderr, including when it arrives
during parser setup or adapter validation. Before parsing establishes a verb the
command is null. Worker cancellation, timeout or termination is instead typed
resolution/inspection data; it is not silently converted into a host SIGINT or
classified from a message containing the word "interrupted".

The worker boundary performs its bounded cleanup before propagating an observed
host interrupt. Completion, selection or authorization already published is not
rolled back; inspect tracker and trust state before retrying. In particular,
`select --resolve-model` can have selected work before an inspection is interrupted.
An interruption during physical stream transmission cannot guarantee a complete
document already partly delivered to the operating system.

A broken stdout **or stderr** pipe uses the existing quiet exit 0 behavior. This
includes success output, required-policy errors, parser errors/help, interruption
reporting and deferred buffered flushes. No replacement error document is emitted
into the remaining stream, and no command is retried or undone. A caller that
closed a pipe cannot infer successful validation or publication from this exit;
it deliberately discarded the result. Non-broken expected failures retain their
normal exit 2/130. The CLI does not change the process-wide SIGPIPE handler or
close caller-owned in-process text streams.

The reusable `tests/model_cli_contract_scenario.py` verifies these boundaries with
local approved synthetic providers, real binary plugin chatter, exact Unicode
requests, multiple failures, file-barrier SIGINT and closed pipes. It runs from
copied source, a fresh/reused wrapper, and an isolated wheel built from the source
distribution. This is focused 16.06 contract qualification, not completion of the
separate stale-publication task 16.07 or end-to-end integration task 16.08.

## Stale model publication (16.07)

An accepted authoring validation is only an observation of captured inputs. Before
publication, a changed configuration, discovery binding, candidate, selected code
or declared dependency, or authorization generation yields `conflict` (exit 2).
JSON uses the existing error envelope on stderr, empty stdout, and canonical
command identity. `details.reason` is `model_validation_stale`, `details.input`
is a fixed category, and `details.publication` is `not-started`. The original
complete report remains in `details.model_validation`; its `accepted=true` means
that the earlier policy check accepted, not that the current generation is valid.
Existing task/reference revision conflicts retain their original details.

`input` categories are `configuration`, `discovery_binding`,
`discovery_or_trust`, `artifact_or_authorization`, `selection`, `artifact` and
`authorization`. Changes encountered during a comparison report the active
category, not incidental exception text. These are diagnostic categories, not
retry instructions or a replacement for the stable top-level `conflict` code.

Editor failures retain `draft_path`. Automatic additions retain `candidate_id`
without reserving or silently reallocating it. Cancellation stays exit 130.
Once ordinary publication starts, existing per-file CAS and recovery rules apply;
there is no all-files rollback or guarantee against a noncooperating external
writer in the remaining final compare/replace window. See
[stale model publication](MODEL-STALE-PUBLICATION.md) for the scope and test map.

## Public sequence move boundary (25.05)

`move` is one canonical verb, not an alias for advisory `plan` or for multiple
sequence edits. Use exact ordered targets plus original source assertions and
explicit placement, or a bounded complete JSON request from a file/stdin.
Previews and application share the composed writer; no provider code or editor
runs. Success, incomplete decision previews, true no-ops and exact retries use
the same envelope. Retried reports distinguish retained receipt contexts from
live graph analysis. See [the full move contract](SEQUENCE-MOVE-CLI.md) for
input bounds, companion consent, revision/editor interactions and recovery.

## Bulk request files (48.02)

`apply --request-file FILE` (or `-` for stdin) runs the Python bulk proposal
on the unchanged request schema, so the CLI and `Project.preview`/`Project.apply`
give the same data for the same request and token. `--dry-run` previews and
writes nothing; `--detail` adds the resulting catalogue. Applying requires
`--expected-revision`: the preview's proposal `revision`, or the whole-generation
token from `queuetie revision`. Any concurrent change makes either token stale
(`conflict`, reason `stale_revision`, `publication: not-started`). Consequences
need consent in the request's `actions`, otherwise apply refuses with
`reconciliation_required` and `missing_actions`. An exact retry under the same
`request_id` reports `already_applied` with exit 0. Errors use the ordinary
error envelope and exit codes. See [CLI scripting](CLI-SCRIPTING.md) and
[bulk publication](BULK-PUBLICATION.md).

## Explicit rejection (27.01)

Task 36.01 adds optional `--resolution` kinds `wont-fix`, `infeasible`,
`failed-attempt`, `duplicate-of` and `superseded-by` to rejected `disposition` and
`add`. Link kinds require `--resolution-target ID` (live non-gate task/alias,
never self); failed attempts accept repeated `--evidence-note NOTE_ID` and/or a
bounded `--evidence-message TEXT`. Changing an existing resolution requires
`--amend-resolution`; a simultaneous reason change also needs `--amend-reason`.
Previews, exact keyed retries, revision checks and native recovery retain these
fields. Rejected creation supports `--request-id` and its preview's
`--expected-revision`; other task creation modes do not accept those operands.

Typed JSON adds an optional `resolution` to decision/register projections and
`resolutions` (canonical ID to resolution) to retained planning events. Rejected
or retired replacements add a current-snapshot `resolution_target.warning`.
`status --rejected --resolution KIND` filters before paging; the filter is invalid
in other views. Legacy decisions have no invented kind and keep their earlier
rendering. No resolution is completion evidence. See
[typed resolutions](REJECTED-AUTHORING.md#typed-non-success-resolutions-3601)
for schemas, evidence bounds and amendment/recovery semantics.

`disposition --to rejected` accepts live planned/unplanned targets and exact
rejection repeats/amendments. Every request requires nonblank bounded rationale.
The common proposal/effect, revision, retry, consent, error and history shapes
remain unchanged. `add --disposition rejected` records native creation with
`before: null`, `after: "rejected"` and `completion_evidence: false`; absent or
invalid reasons create neither a task nor partial evidence.

`--reason-editor` is an explicit alternative to inline/file reasons for these
rejection operations only. It cannot combine with previews or description-editor
input. Failed/cancelled/stale drafts retain `details.draft_path`; concurrent managed
changes report `conflict` with `details.reason: "stale_reason_draft"` and
`publication: "not-started"`. No default editor or provider is executed.

Rejection never completes a task or gate and cannot assign sequence placement.
Explicit reconsideration (27.02) uses `disposition --to unplanned|planned`; `plan` remains a forecast.
See [explicit rejection](REJECTED-AUTHORING.md) for bounds, complete effects,
creation schema compatibility, input/editor freshness and recovery guarantees.

## Native models: command selection and consumer navigation

The [maintained user/executor examples](NATIVE-MODELS.md) exercise actual command
blocks against source and installed CLI, including expected errors on the correct
stream. [Provider authoring](PROVIDER-AUTHORING.md) separately tests review,
approval, interface-only checks, fresh conformance and revocation for file and
installed entry-point examples. [Configuration](CONFIG.md) and
[the capability crosswalk](MODEL-COVERAGE.md) supply the scope and regression map.

`model describe` is standalone by default; use `--root` to capture a project's
provider layer. `providers` may discover a nearby project; `--no-project` opts
out. Neither changes the mandatory running-package bundled root. Ordinary raw
tracker commands stay provider-free. Use the same interpreter, project scope and
user trust/configuration locations when comparing discovery with resolution.

Consumers must preserve the exact `model_override` separately from the typed
`model_resolution`. Accept a complete expected envelope, not exit 0 alone or
English diagnostic text; non-strict inspection reports failures as data and closed
pipes can discard results. The five description schemas are provider-owned, not
an executable command or authenticated vendor request. Unknown schema/status
values must not silently become fallback model choices. The
[executor contract](MODEL-EXECUTOR-CONTRACT.md) separates local validity, unit
policy, revision freshness and actual execution evidence. No 0.20.1-reader
compatibility mode or extra envelope is introduced.
