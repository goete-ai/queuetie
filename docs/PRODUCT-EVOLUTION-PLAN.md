# Product evolution: milestones, API, labels, sequence policy and releases

## Decision and current status

On 2026-10-17 the owner reviewed seven ideas supplied as
`queuetie-idea-01.txt` through `queuetie-idea-07.txt`. The accepted direction
extends the file-backed tracker through shared application operations, improves
independent grouping, and adds explicit delivery acceptance. Progress
visualizations, the browser portal and the terminal UI remain **unplanned**.

The subsequent delivery-model review refines Group 31 around unordered
milestones, explicitly scoped gates, safe bulk reorganization and release
coverage. Sequences remain ordered. Typed entity references connect tasks and
declared sequence/milestone/release acceptance boundaries through the existing
graph. The [milestone plan](MILESTONES-PLAN.md) records delivery scope and order;
the [31.01 contract](MILESTONE-CONTRACT.md) and
[examples](MILESTONE-EXAMPLES.md) define membership, ownership, compatibility and
acceptance for implementation.

This is a planning record, not an announcement of working commands,
configuration keys or Python interfaces. [TASKS.md](../TASKS.md) owns current
status, [TODO.md](../TODO.md) is generated, and [DONE.md](../DONE.md) retains actual
completion evidence. The [31.02 milestone foundation](MILESTONES.md) now supplies
native membership, scoped gates and basic ownership policy. [31.03 acceptance](MILESTONE-ACCEPTANCE.md)
adds frozen scope/evidence and explicit native corrections.
[31.06 reorganization](MILESTONE-REORGANIZATION.md) composes memberships, gate
obligations and explicit corrections through the transfer writer.
[31.04 delivery reports](DELIVERY-REPORTS.md) add declared release commitments,
coverage diagnostics and shared CLI/callable/generated reading views. The tables below
retain the overall plan rather than claiming later increments are implemented.
[31.07 typed prerequisites](ENTITY-PREREQUISITES.md) now supplies native boundary
resolution, prerequisite-only bulk assignments and frozen reference scope.
The [31.05 workflow guide](MILESTONE-WORKFLOWS.md) covers connected migration,
source/installed qualification, legacy compatibility and the Group 28 boundary.

| Idea | Decision | Tracker ownership |
| --- | --- | --- |
| 01: independent tags/grouping | Reuse labels; add incremental edits, explicit all/any filters, summaries and generated views. | [Group 29](../TASKS.md#todo-29-01) |
| 02: local maximum sequence length | Plan independent optional project guidance and explicit admission enforcement. | [Group 30](../TASKS.md#todo-30-01) |
| 03: Python bindings for bulk updates | Support a public API and heterogeneous proposals over shared domain operations. | [Group 28](../TASKS.md#todo-28-01) |
| 04: progress visualizations | Split on 2026-10-20: core scope history, baselines and reports planned here; charts in the UI projects. 32.01 rejected as superseded. | [Group 38](../TASKS.md#todo-38-01) (`scope-history`); was [32.01](../TASKS.md#todo-32-01) |
| 05: releases, refined by the milestone review | Plan unordered delivery ownership, scoped gates, typed entity prerequisites and releases over the same graph. | [Group 31](../TASKS.md#todo-31-01) |
| 06: browser portal | Moved on 2026-10-20 to a separate client project with its own milestones; 32.02 rejected here. | [queuetie-web](https://gitgud.com/name.natechan/tool/queuetie-web); was [32.02](../TASKS.md#todo-32-02) |
| 07: terminal UI | Moved on 2026-10-20 to a separate client project with its own milestones; 32.03 rejected here. | [queuetie-tui](https://gitgud.com/name.natechan/tool/queuetie-tui); was [32.03](../TASKS.md#todo-32-03) |
| 08: releases (repeat of 05) | Already delivered by Group 31; no new item. | [Group 31](../TASKS.md#todo-31-01) |
| 09: close items without success (won't fix, etc.) | Implemented optional typed resolutions with validated duplicate/superseded links; `done` stays success-only. See the [Group 36 review](RESOLUTIONS-CLAIMS-ACCEPTANCE.md); gate completion is separate. | [36.01](../TASKS.md#todo-36-01), alias `typed-resolutions` |
| 10: claimed/in-progress states for multi-agent work | Implemented a separate claim axis with named claimants, expiring leases, atomic claiming and retained history. See the [Group 36 review](RESOLUTIONS-CLAIMS-ACCEPTANCE.md). | [36.02](../TASKS.md#todo-36-02), alias `task-claims` |
| Follow-up: container start barriers | Planned 2026-10-19: an explicit `start` boundary inherited by every current and future container member. | [37.01](../TASKS.md#todo-37-01), alias `start-barriers` |

There are 18 implementation items and four acceptance gates in four planned
sequences. The three review ideas have no sequence or gate. This refinement adds
31.06 and 31.07 to pending G31.1's requirements while preserving completed claims,
existing task IDs and sequence identities. The separate test-guidance follow-up
33.01 remains pending and outside these four sequences.

## Shared product model

| Concept | Responsibility |
| --- | --- |
| Task | Stable definition, planning disposition and retained lifecycle/evidence. |
| Parent/group | Organization and legacy numeric-group gate scope until deliberate conversion. |
| Label | Independent classification; no ownership, ordering or acceptance effect. |
| Sequence | Explicit execution order among member tasks. |
| Milestone (planned) | Unordered exact membership, primary delivery ownership and an acceptance gate. |
| Release (planned) | Explicit acceptance prerequisites across milestone gates and any named prior releases. |
| Python API (planned extension) | Supported queries/mutations over the same operations and files as the CLI. |
| Human interfaces/charts (unplanned) | Optional consumers of shared operations and captured observations. |

There remains one authoritative tracker. Scripts and future interfaces share
validation, conflict handling, publication and recovery. Ordinary tracking stays
independent of provider execution and optional UI dependencies. None of this
work executes task descriptions, Python from project files, tests or models.

A gate remains one acceptance record with zero to N additional verification-task
prerequisites; sequences or milestones can organize that work. New versions must
continue reading every currently supported legacy catalogue/state format without
rewriting files or changing their meaning on read. Adopting scoped gates is
explicit; support for older binaries reading new formats is outside scope. See
[gate composition and compatibility](MILESTONES-PLAN.md#scoped-gates-and-compatibility).

## Python API and bulk updates

The [28.01 API contract](PYTHON-API-CONTRACT.md) now specifies the facade, bounded
proposal vocabulary, provisional references, explicit consent and retry/recovery
decisions with executable design cases. [28.02's facade](PYTHON-API.md) now
supports captured queries and individual native operations. [28.03's combined
previews](BULK-PREVIEWS.md) validate heterogeneous intent through the native graph
and delivery engines. [28.04's publisher](BULK-PUBLICATION.md) now supplies
revision-checked bulk apply with native exact retry and recovery.
[28.05's workflows](PYTHON-WORKFLOWS.md) qualify the maintained public script,
filtered native report parity and cooperating writers from source and an offline
installed package. The [G28.1 review](PYTHON-API-ACCEPTANCE.md) maps current
evidence to the group contract; its native completion records acceptance.

[Python entrypoints](ARCHITECTURE.md#canonical-implementation-entrypoints) already
support queries and individual operations. [Batch editing](BATCHES.md) applies
the same fields to explicit task sets; [moves](SEQUENCE-MOVE-CLI.md) and
[planning transitions](PLANNING-TRANSITIONS.md) have their own composed proposals.

The extension provides explicit-root snapshots, detached typed results,
structured errors and a compatibility policy. Scripts construct data proposals,
preview them and apply against a captured revision. Application rechecks inputs;
previews reserve neither IDs nor a project generation.

The heterogeneous bulk scope includes **planned task creation, different per-item
field edits, ordinary sequence changes and the typed delivery proposal owned by
31.06**. Reuse 31.07's entity-reference resolution; do not create another milestone
migration planner. Resolve aliases and proposed new-item references explicitly.
Validate the final combined graph rather than publishing intermediate states.
Define byte/count limits and avoid per-item full-project loading/rendering.

Publish one catalogue generation, using native state/receipts where coordination
requires them. Define exact retries and recovery, including authoritative changes
that succeeded while generated views became stale. Preserve existing per-file
atomicity limits. Caller callbacks do not run under writer locks. Explicit model
validation stays outside those locks, with authority/freshness rechecked before
publication; raw storage never implies validation occurred.

Generic field edits imply no lifecycle consent. Delivery reorganization can
compose only explicitly named reconciliation decisions, such as affected
selection clearing, gate acknowledgement, reopening and commitment withdrawal,
through existing lifecycle/planning machinery. Completion and unrelated
retirement/restoration or disposition workflows remain separate operations.
Each completion retains its own evidence. Undelivered reconsideration remains
Group 27 work. Label deltas now use the shared bulk proposal mechanism through
29.01; 29.02 supplies grouped label filtering and reading views.

Group 31 delivers shared domain operations first. Group 28 consumes the usable
contract, acceptance, reorganization, references and reports; the milestone
foundation does not depend on completing the general API facade.

## Labels and grouping

[Labels](LABELS.md) already provide independent tags. Keep the existing field,
normalization and complete-set replacement. Add insertion/removal operations
that preserve unrelated labels on every explicitly named item. Conflicting
input fails; concurrent unrelated edits survive or cause an explicit conflict.

29.01 now supplies shared CLI/Python `add_labels`/`remove_labels` edit intent,
including explicit same-change sets and heterogeneous bulk proposals. Replacement
remains compatible; normalized conflicts fail as a whole. 29.02 now supplies
explicit all/any matching, used-label discovery, distinct overlapping group
counts and generated reading views over the same CLI/Python report. 29.03 supplies
[runnable source/installed workflows](LABEL-WORKFLOWS.md) including concurrent
publication and completed-cycle preservation. The [G29.1 review](LABEL-ACCEPTANCE.md)
maps current member evidence; native gate completion remains the acceptance decision.

Add explicit all-of and any-of matching while preserving repeated `--label` OR
behavior as the default. Add used-label discovery, summaries and generated
**current-state** reading views. Define live/archive scope, disposition/lifecycle
filters, totals and pagination. Count each task once per label and distinguish
implementation, gate and unit counts; overlapping groups do not sum to distinct
project work.

Labels never define delivery ownership or gate scope, promote unplanned work,
or reopen completed implementation. Filtered delivery views still explain
outside-filter blockers. These conveniences follow the delivery foundation.
No registry, inheritance, hierarchy, colors, custom fields, saved dashboard
system or historical charts are introduced. Completed optional task 90.04
retains its original scope and evidence.

## Sequence size policy

A sequence asserts order even when short. Labels classify independent work;
milestones own delivery scope and gates express release acceptance. A size
threshold does not decide whether ordering is appropriate. This is an independent
later convenience, not a prerequisite of milestone delivery.

The [30.01 configuration and diagnostic contract](SEQUENCE-SIZE.md) supplies
project `[sequence_size]` settings: positive `max_members`, `basis` defaulting
to `unfinished` (or `total`) and `mode` defaulting to `warn` (or explicit `enforce`).
Omitting the threshold disables the policy, with no universal maximum. Count all
member IDs including gates and report both counts/the chosen basis. Current read
diagnostics and a shared final-count evaluator are implemented. 30.02 now applies
that evaluator across ordinary and bulk authoring with CLI/Python diagnostics,
configuration freshness and preserved correction/recovery. The
[30.03 runnable workflow](SEQUENCE-SIZE.md#run-a-complete-example) connects
source/installed CLI/Python qualification, independent labels and declared release
scope. Native completion evidence records actual checks and limits; this does
not assert full-suite, platform or release acceptance.
The [G30.1 review](SEQUENCE-SIZE-ACCEPTANCE.md) maps delivered outcomes to current
member evidence and states the independent native gate-completion boundary.

Check final membership for appends, sequence edits, moves, explicit planning
placement and bulk changes. Enforcement refuses growth above the threshold,
while allowing no-growth or reducing edits to an already oversized sequence.
Lowering a cap never makes a catalogue unreadable. Reads, completion, truthful
lifecycle correction and receipt recovery remain available under existing
integrity rules; reopening can increase unfinished count and produce a warning.
The policy does not waive stale-configuration or receipt conflicts.

Use project configuration so humans and agents share admission rules. Do not
automatically split sequences, reorder work or remove dependencies to meet a cap.

## Release scopes

Group 31 starts with **unordered milestone membership and explicitly scoped
acceptance gates together**. Store exact members and their gate association
once; derive gate prerequisites. Preserve task IDs, locations, descriptions,
actual sequence order and historical evidence. Complete joint units fit within
milestones. Within an explicitly adopted project scope, pending commitments have
one primary delivery owner; other milestones can depend on them without copying
ownership. Basic ownership validation ships in the foundation.

Legacy numeric-group gates retain their behavior until deliberate conversion.
A bulk proposal shows membership/edge changes, ordering and active work, release
prerequisites, destinations or explicit withdrawal of removed obligations, and
accepted claims requiring reconciliation. Reuse native preview, freshness,
publication and recovery. See the [migration contract](MILESTONES-PLAN.md#bulk-reorganization-and-migration).

Readiness is separate from explicit acceptance. Retain accepted member identities,
completion cycles, scope and evidence through corrections. Classification of
completed tasks cannot create historical acceptance. New future work must not
silently enlarge earlier release obligations.

A release uses the same gate, dependency and evidence machinery: its gate can
require milestone gates and an explicitly named earlier release. Typed entity
references let callers name those prerequisites directly. Task completion,
sequence implementation completion and gate acceptance remain distinct boundaries;
entity acceptance prerequisites do not implicitly prevent all members from
starting. See [entity prerequisites](MILESTONES-PLAN.md#typed-entity-prerequisites).

Reports distinguish planning disposition, implementation progress/blockers,
acceptance pending/passed and coverage. They explain blockers outside filters.
There is no second scheduler or parallel release completion flag. Historical
charts, review baselines, interfaces and deadlines remain outside this delivery.
The existing sequence named `release` and `--epoch`/`--series` keep their meanings.

## Planned task map

| Item | Deliverable |
| --- | --- |
| [28.01](../TASKS.md#todo-28-01) | Define the supported Python API and bulk proposal contract |
| [28.02](../TASKS.md#todo-28-02) | Expose supported query and single-operation Python interfaces |
| [28.03](../TASKS.md#todo-28-03) | Validate heterogeneous bulk catalogue and delivery proposals |
| [28.04](../TASKS.md#todo-28-04) | Publish bulk proposals with revision checks retries and recovery |
| [28.05](../TASKS.md#todo-28-05) | Document and qualify supported Python and bulk workflows |
| [G28.1](../TASKS.md#todo-g28-1) | Accept supported Python API and heterogeneous bulk changes |
| [29.01](../TASKS.md#todo-29-01) | Add incremental label changes to CLI and Python authoring |
| [29.02](../TASKS.md#todo-29-02) | Expose all-or-any label filters summaries and generated views |
| [29.03](../TASKS.md#todo-29-03) | Document and qualify incremental label and grouped review workflows |
| [G29.1](../TASKS.md#todo-g29-1) | Accept incremental labels and cross-cutting inventory views |
| [30.01](../TASKS.md#todo-30-01) | Define and configure optional project sequence size policy |
| [30.02](../TASKS.md#todo-30-02) | Apply sequence size policy through ordinary and bulk operations |
| [30.03](../TASKS.md#todo-30-03) | Document and qualify sequence size guidance and enforcement |
| [G30.1](../TASKS.md#todo-g30-1) | Accept optional project sequence size guidance and enforcement |
| [31.01](../TASKS.md#todo-31-01) | Define milestone membership scoped gates and release acceptance |
| [31.02](../TASKS.md#todo-31-02) | Author milestones scoped gates and basic ownership validation |
| [31.03](../TASKS.md#todo-31-03) | Retain milestone acceptance scope evidence and explicit corrections |
| [31.06](../TASKS.md#todo-31-06) | Reorganize milestones and gate obligations in one validated proposal |
| [31.04](../TASKS.md#todo-31-04) | Report milestone coverage blockers and release acceptance |
| [31.07](../TASKS.md#todo-31-07) | Support typed task sequence milestone and release prerequisites |
| [31.05](../TASKS.md#todo-31-05) | Qualify and document milestone migration and release workflows |
| [G31.1](../TASKS.md#todo-g31-1) | Accept milestone delivery scoped gates and release acceptance |

<a id="unplanned-human-interfaces-and-visualizations"></a>

## Human interfaces and visualizations

These ideas were retained as unplanned items 32.01-32.03 on 2026-10-17 and
decided on 2026-10-20.

The browser frontend and terminal interface are separate projects, [queuetie-web](https://gitgud.com/name.natechan/tool/queuetie-web) and
[queuetie-tui](https://gitgud.com/name.natechan/tool/queuetie-tui). Each is a client of the supported Python API (version 1) and documented
CLI JSON, with its own dependencies, tests, release cadence and queuetie-tracked
milestones: foundation, read-only browsing, authoring, progress views and a first
release. Keeping them out of this repository preserves queuetie's
dependency-free core and its qualification scope. Capabilities the clients need
from queuetie are tracked here as core items. 32.02 and 32.03 are rejected here
with reasons naming their new projects.

Progress visualization is split. Recording scope history cannot be done later:
label, sequence, milestone and release membership changes are not retained today,
and current membership cannot establish the past. So the core part is planned
here as the `scope-history` sequence: specify history and baselines (38.01,
[contract](SCOPE-HISTORY.md)),
retain membership history (38.02), record review baselines (38.03), report
progress and scope changes (38.04), and qualify (38.05), accepted by G38.1.
Charts are the clients' progress milestones. 32.01 is rejected as superseded by
38.01, keeping its considerations: distinguish additions, withdrawals, reopening
and repeated completion cycles; never invent history before observation; and
decide named versus personal baselines.

Inspect the decisions with `./queuetie status --rejected` and
`./queuetie status progress-visualizations --history`.

## Plymux adoption requests

On 2026-10-20 the Plymux architect named three usability improvements to make
before Plymux cuts over to milestones and releases:

| Request | Decision | Tracker ownership |
| --- | --- | --- |
| Compact, scalable reports | Ordinary queries return counts and bounded pages. Blockers default to a deduplicated `summary` that still shows blockers outside the filter or scope; `frontier` and complete `paths` are opt-in. Label groups and the delivery `members` page default to 50 rows. | [39.01](../TASKS.md#todo-39-01), priority 50 |
| Readable roadmap views by release and milestone | A `roadmap` view kind and bounded JSON: release, milestone, member tasks and gate, with links, filters, separate unowned/unplanned/rejected sections, and implementation separate from acceptance. Display order is presentation only and implies no dependency. | Sequence `roadmap-views`: [40.01](../TASKS.md#todo-40-01)-40.03, G40.1, priority 60; [contract](ROADMAP-VIEWS.md) |
| Migration-impact summary | A compact `summary` section in reorganization previews: ownership, gate obligations, newly blocked/unblocked work, active-task impact, and the before/after next-25 forecast. It summarizes; it adds no validation. | [41.01](../TASKS.md#todo-41-01), priority 70 |

These rank ahead of the `scope-history` sequence (priority 120) because Plymux's
adoption depends on them. The architect explicitly does not need physical
rearrangement of TASKS.md (generated views provide the readable organization and
keep history untouched), automatic classification or scheduling, or joint work
units as sequence steps (milestones already hold whole units, and explicit
prerequisites express ordering).

## Scheduling and verification

The sequence identities remain `python-api` (28), `label-workflows` (29),
`sequence-size-policy` (30), and `release-scopes` (31). Native sequence edges
supply their implementation order. Group 31 is now
`31.01 -> 31.02 -> 31.03 -> 31.06 -> 31.04 -> 31.07 -> 31.05 -> G31.1`.
The two added items precede qualification without renumbering existing tasks.

Group 31 depends only on delivered transfer/planning prerequisites. Group 28
consumes 31.01's contract, 31.03's acceptance operations and 31.07's typed
references, which follow bulk reorganization and reports. Label deltas and size
enforcement use 28.04; label reporting additionally uses 31.04.
No Group 31 task depends on Group 28 or its gate.

Priorities are 110 for milestone delivery, 120 for the API, 130 for labels and
140 for optional sequence-size policy. Other task priorities, completed claims
and sequence identities are preserved. Group 32 remained unplanned (decided later; see above), 33.01 remained
pending, and Group 90 policy is unchanged. This refinement expands only pending
work and does not select a task or migrate an existing gate.

Implementation qualification should reuse applicable regression ownership and
run maintained examples against source and installed packages. Record actual
results and limitations. This planning edit is checked through native
tracker/generated-view validation, review/forecast inspection, documentation
links and preservation of unrelated definitions, decisions and DONE bytes.
Those checks establish no implementation or acceptance of the new features.
