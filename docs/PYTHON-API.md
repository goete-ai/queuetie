# Supported Python queries and individual commands — 28.02

`queuetie.api` exposes `API_VERSION = 1`, `Project`, `Snapshot`, `QueryResult`,
`OperationResult`, `BulkPreview`, `BulkResult`, `ChangeReport` and `ApiError`. It uses the same native validators, graph,
writers and evidence as the CLI. No CLI process or human-output parser sits
between a Python caller and the domain operations. Install the ordinary package;
there are no UI or optional runtime dependencies.

The [version-1 contract](PYTHON-API-CONTRACT.md) owns compatibility. This increment
implements its query and individual-operation boundary. [28.03's heterogeneous
previews](BULK-PREVIEWS.md) add `Project.preview` and `BulkPreview`.
[28.04's native publication](BULK-PUBLICATION.md) adds `Project.apply`, `BulkResult`,
exact retries and recovery. A bulk request may start with one `rename` operation
(47.09), which renames containers before its other operations stage, so they
use the new names. [28.05's connected workflows](PYTHON-WORKFLOWS.md)
qualify the maintained example from source and an installed package. The
[G28.1 review](PYTHON-API-ACCEPTANCE.md) maps the group requirements to current
evidence; native gate completion remains the acceptance decision.

[Native testing guidance](TEST-GUIDANCE.md) is an optional `test_guidance` field
for add/edit/bulk and an additive detached status/context/history report. Separate
run_tests/new_tests selectors inherit consumer defaults unless explicitly authored;
guidance neither executes tests nor changes ordinary acceptance or scheduling.

Claims add `claim_task`, `renew_claim`, `release_claim` and `takeover_claim` to
`Project.command`, with the same native lock, request retry and review-token
contract. `Snapshot.next_task(claimant="agent.alpha")` exposes cooperative
selection. Snapshots freeze the UTC lease clock as well as project inputs;
refresh to observe expiry. Claim annotations and separate `claim_history` are
detached additive query data. See [claims and leases](CLAIMS.md) for examples,
validated unauthenticated names, joint units and native function equivalents.

## A complete example

This example uses only supported imports and a disposable project:

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from queuetie.api import Project

with TemporaryDirectory() as folder:
    project = Project(Path(folder).resolve() / "tasks")
    project.command("initialize")
    project.command("add_task", {"ident": "01.01", "title": "Inspect input"})
    captured = project.capture()
    preview = project.command("edit_task", {
        "ident": "01.01", "changes": {"priority": 7}
    }, dry_run=True)
    project.command("edit_task", {
        "ident": "01.01", "changes": {"priority": 7}
    }, expected_revision=preview.revision)
    assert captured.status("01.01").data["priority"] == 100
    assert project.refresh(captured).status("01.01").data["priority"] == 7
```

The root is a required absolute `str` or `Path`. Construction canonicalizes that
identity without initializing a project or creating a lock. `capture()` requires
native initialized files; `command("initialize")` creates them deliberately.
`include_optional=True` is an explicit Project policy, shared by its snapshots
and commands. No cwd discovery, environment mutation, printing, stdin, shell,
editor or arbitrary callback execution occurs through this facade.

## Captured queries and detached results

Capture releases the native shared-reader lock before returning. A Snapshot
keeps that generation's files, policy, UTC day, Git identity and commit-wait
ancestry. Later queries retain the earlier definitions and evidence even when
disk changes. Use `project.refresh(snapshot)` or `project.capture()` to observe
new work; refresh checks the supplied snapshot's root and optional policy, and
returns that snapshot itself while its revision is still current.
`project.probe()` returns the current revision without rebuilding the catalogue,
and `project.changes(snapshot)` reports which items, fields and queries changed
since a snapshot; see [change reports](CHANGE-REPORTS.md).
Unknown historical provenance stays unknown. Capture/queries never upgrade
formats, repair a pending publication or create a missing lock.

| Snapshot method | Native query |
| --- | --- |
| `status(ident, context=False, history=False, dependencies=False)` | Exact item/alias, unit context or retained history/dependencies. |
| `tree(root=None)`, `inventory(**filters)`, `review(**filters)`, `rejected(**filters)` | Organizational and planning inventories with native filters/pagination. |
| `label_status(scope="all", member_limit=50, blocker_detail="summary", **filters)` | Used labels, overlapping current groups (at most `member_limit` members listed each) and distinct task/gate/unit totals before group pagination. |
| `ready_units(exclude_models=())`, `next_task()`, `plan(count=None, exclude_models=())` | The same advisory graph and deferrals used by the CLI. `exclude_models` holds exact `(provider, spec)` pairs, as with `plan --exclude-model`. |
| `sequence_status(ident=None)` | Real execution order and closing gate. |
| `milestone_status(ident=None, **filters)`, `release_status(ident=None, **filters)`, `delivery_status(**filters)` | Ownership, implementation, acceptance, complete coverage and blockers at `blocker_detail` `"summary"` (default), `"frontier"` or `"paths"`; `delivery_status` pages members 50 at a time unless `limit=None`. See [blocker detail](DELIVERY-REPORTS.md#blocker-detail-and-report-size). |
| `baseline_status(name=None, include_retired=False, scope=None)` | Lists review baselines, or compares one with current membership: per-scope counts, or with `scope` (`label:NAME`, `sequence:NAME`, `milestone:NAME`, `release:NAME` or `project`) the identities added and removed. See [baseline commands](SCOPE-HISTORY.md#baseline-commands). |
| `scope_report(since=None, from_position=None, since_time=None, until=None, until_position=None, until_time=None, history_id=None, labels=None, sequences=None, milestones=None, releases=None, project=False, identities=False, member_limit=50, series=False)` | Scope changes and progress between history positions, with tasks and gates separate, combined deduplicated totals and optional daily series. See [report command](SCOPE-HISTORY.md#report-command). |
| `roadmap_status(releases=None, milestones=None, labels=(), label_mode="any", states=(), sort="catalogue", member_limit=50, limit=None, offset=0)` | Release, milestone, member and gate roadmap with bounded member rows; counts and acceptance match the milestone and release reports. See [roadmap views](ROADMAP-VIEWS.md). |
| `prerequisite(reference)` | Native typed completion/acceptance expansion and provenance. |
| `check(**options)` | Native checks against captured journal/generated bytes. Model checks require explicit native options. |
| `compare(other_snapshot)` | Captured definitions compared under the local optional policy, using the same semantic comparison as the CLI; neither snapshot rereads disk. |

Every method returns a frozen QueryResult with `api_version`, canonical `root`,
opaque `revision`, `.data` and `to_dict()`. Nested data is copied afresh on access;
caller mutations cannot change another report, snapshot or tracker. OperationResult
adds `operation`, `changed`, `already_applied`, `publication` and `recovery`.
Its data contains the native command report or proposed diff. Snapshot internals,
Task objects, state schema and lock/revision classes are not supported exports.

Inventory, review/rejected and delivery filters accept `label_mode="any"`
(the compatible default) or `"all"` with normalized `labels`. An empty label
list is unrestricted. `label_status` adds all/live/archived scope and pages
groups; it shares the CLI and configured reading view's report. See
[label counts and scope](LABELS.md#used-labels-and-current-state-groups--2902).

## Individual commands

Call `project.command(name, arguments=None, *, expected_revision=None,
dry_run=False)`. `arguments` is a detached dictionary of ordinary values, with
native parameter names and meanings. Tuples can supply list inputs. Unknown
names/arguments, custom objects, cycles, nonfinite numbers, non-scalar Unicode
and nesting beyond 32 fail as structured argument errors. Context arguments
`root`, `include_optional`, `expected_revision` and `dry_run` belong to the facade;
private keywords and all `*_file`/stream inputs are rejected. Read text explicitly
before calling. The native field limits still apply.

Rejected `add_task` and `disposition_tasks` accept optional `resolution`,
`resolution_target`, `evidence_notes` and `evidence_message` arguments.
`disposition_tasks` adds explicit `amend_resolution`; rejected creation also
accepts `request_id`. `capture().rejected(resolution=KIND)` filters before paging.
The facade retains its normal `expected_revision` protocol. See
[typed resolutions](REJECTED-AUTHORING.md#typed-non-success-resolutions-3601)
for link validation, evidence, legacy compatibility and native recovery semantics.

| Command names | Important native arguments |
| --- | --- |
| `claim_task`, `renew_claim`, `release_claim`, `takeover_claim` | `ident`, `claimant`, optional `lease` except release, reason/retry key; live takeover needs `force=True` and a reason. |
| `record_baseline`, `retire_baseline` | `name`, optional `note` or `reason` and `request_id`; previews with `dry_run=True`. See [baseline commands](SCOPE-HISTORY.md#baseline-commands). |
| `initialize` | `paths`, `optional_groups`; creates only missing native files. |
| `add_task`, `edit_task` | `ident`, creation fields or `changes`; edit accepts `also`. Planned/off-plan capture, aliases, units, parentage and owner placement retain native rules. |
| `change_sequence`, `change_milestone`, `change_release` | `operation`, `ident`, native declarations and optional `start_requires`/`start_after` barrier lists; milestone conversion and ownership adoption remain explicit. `change_release` also takes `version` (47.08): a declared version, or `""` to clear it. |
| `change_prerequisites`, `move_tasks` | Complete `request` object, with native exact sources, obligations and consent. |
| `rename_containers` | `renames`: a list of `{"kind": "release" \| "milestone" \| "sequence", "from": OLD, "to": NEW}` objects, applied simultaneously (47.04, 47.05). Same report and refusals as `queuetie rename`. To combine renames with other changes in one generation, put the same list in a leading bulk `{"kind": "rename", "renames": [...]}` operation for `Project.preview` and `Project.apply` (47.09; see [bulk publication](BULK-PUBLICATION.md)). |
| `reorder_containers` | `container` (`sequence`, `milestone` or `release`) with `name` and one of `before`, `after`, `first` or `last`, or a complete `order` (47.06). `chain=True` with a release `before`/`after` also rewires the release chain (47.07). Same report as `queuetie reorder`. Bulk requests accept the same fields as leading `{"kind": "reorder", ...}` operations. |
| `disposition_tasks` | `targets`, `disposition`, reason, explicit placement/actions and optional retry key; native reconsideration is retained. |
| `done_task` | `ident` and exactly one of `message` or `no_message`; scoped acceptance still needs nonblank evidence. `sequence` and `expected_acceptance` retain native meaning. |
| `reopen_task`, `restore_task`, `remove_tasks` | Native `ident`/`also`/reason, or `identifiers` and explicit `allow_done`. |
| `note_task` | `ident`, `message`, optional `request_id`; a retained keyed note sets uniform `already_applied=True`. |
| `select`, `defer`, `undefer`, `sync` | Native `ident`/reason/lifetime/count as appropriate. Selection clearing is `select` with `clear=True`. Sync finishes native recovery. |

`detail=True` with `dry_run=True` expands unchanged entities in the preview
([compact previews](PREVIEWS.md)); `project.preview(request, detail=True)` does
the same for bulk proposals ([bulk previews](BULK-PREVIEWS.md)).

Use `dry_run=True` only where the native operation supports preview: task,
sequence/delivery/release, prerequisite, planning, note, claim and lifecycle operations,
and `select`, `defer` and `undefer` ([state previews](STATE-PREVIEWS.md)).
Initialization and `sync` have no preview mode. Previews return
the same native diff/required decisions, write nothing and reserve no identity.
Their OperationResult revision names the reviewed source generation. Apply that
revision through `expected_revision`; the `data.revision` of a native report may
be a different, operation-specific token and is not the facade revision.

Without an expected revision, an operation recaptures/revalidates through its
native writer and preserves independent concurrent edits. With one, the facade
checks the full generation at admission and again after obtaining the native
writer lock. A cooperating edit, root/policy/scope/configuration change, relevant
Git/day change or consumed allocation rejects stale review before publication.
No new lock protocol or client callback runs under that lock, except an opt-in
observer: `command`, `preview` and `apply` accept `progress=callable`, which
receives each [progress phase](PROGRESS.md) event and must not call queuetie. Repeated ordinary
assignments report `changed=False` when the native operation preserves bytes.

Individual `edit_task` changes also accept `add_labels` and `remove_labels`.
They compute each explicit target's delta against its current publication
generation. Do not mix them with `labels` replacement or overlap the normalized
sets. Empty lists, existing additions and absent removals are no-ops; previews
show exact changed `labels.before/after` sets. See [labels](LABELS.md) for CLI,
`also`, bulk, normalization and concurrency rules. The original result shape and
separate lifecycle/acceptance decisions are preserved.

## Model policy and recovery

For explicitly submitted nonnull `model_override` on add/edit, optional
`model_validation` selects native `auto|required|skip` policy. Omit it for native
invocation/project/user/default precedence. Identical pair resubmissions still
validate; clear, unrelated edits and ordinary queries do no provider work.
Skip is structural only. Auto can return unvalidated warnings for an unavailable
provider; required rejects it. The detached `data.model_validation` report is
local command evidence, never persisted model execution or permission. Validation
uses the native unlocked hook and final configuration/trust/artifact checks.

Catch `ApiError` (also a TaskError) and inspect `.code`, `.reason`, `.details`,
`.publication` and `.recovery`; messages/tracebacks are not contracts. Details
and `to_dict()` return detached data. Native codes, reasons and dependency/consent
diagnostics are retained. A known stale review has `publication="not-started"`.
An observed interrupted native intent or authoritative catalogue change can
report `intent-recorded` or `authoritative`, recommending `sync`. An uncertain
I/O boundary reports `unknown` and `inspect`. There is no multi-file rollback.

Public capture refuses pending publication. Individual commands still reach the
native exact-retry/sync admission paths, preserving original cycle/event identity.
An exact retained retry without a facade review token uses those native rules;
a supplied facade token remains a strict whole-generation precondition. A
settled retry acknowledges evidence without repairing stale views; use sync.
No command implicitly records successful completion for another operation.

## Verification and compatibility

`test_python_api.py` owns roots, captured/detached results, query parity, no-ops,
stale/concurrent edits, model policy, individual adapters and native recovery.
`test_python_api_workflow.py` runs the paired CLI/API acceptance/correction
scenario from source. `test_python_api_installation.py` verifies an sdist's input
hashes/modes, builds its wheel from extraction, installs offline, and runs that
same scenario outside source without PYTHONPATH, recording installed origins.
Build checks need requirements-dev.txt; follow [the testing policy](TESTING.md).

API version 1 preserves exported names, result meanings and error categories.
Optional result fields can be added; clients tolerate them. Request parsers
reject unknown intent. Native low-level APIs/CLI and legacy file formats retain
their contracts. The package version remains 0.21.0 during these API increments;
this workflow qualification does not publish a release. Focused
results do not establish a full-suite, supported-platform or release-artifact pass.
