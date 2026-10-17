# Product evolution: API, labels, sequence policy and releases

## Decision and current status

On 2026-10-17 the owner reviewed seven ideas supplied as
`queuetie-idea-01.txt` through `queuetie-idea-07.txt`. The accepted direction
extends the file-backed tracker through shared application operations, improves
independent grouping, and adds explicit release scope. Progress visualizations,
the browser portal and the terminal UI are retained as **unplanned** ideas.

This is a planning record, not an announcement of new working commands,
configuration keys or Python interfaces. [TASKS.md](../TASKS.md) owns current
status, [TODO.md](../TODO.md) is generated, and [DONE.md](../DONE.md) retains actual
completion evidence. All new implementation and gate items start pending.

| Idea | Decision | Tracker ownership |
| --- | --- | --- |
| 01: independent tags/grouping | Reuse labels; plan incremental edits and grouped inspection. | [Group 29](../TASKS.md#todo-29-01) |
| 02: local maximum sequence length | Plan optional project guidance and explicit admission enforcement. | [Group 30](../TASKS.md#todo-30-01) |
| 03: Python bindings for bulk updates | Extend callable operations into a supported API and heterogeneous bulk proposals. | [Group 28](../TASKS.md#todo-28-01) |
| 04: progress visualizations | Unplanned; retain scope-change and historical-data requirements for review. | [32.01](../TASKS.md#todo-32-01), alias `progress-visualizations` |
| 05: releases | Plan independent delivery scopes and explicit acceptance. | [Group 31](../TASKS.md#todo-31-01) |
| 06: browser portal | Unplanned; a future optional client of the shared API. | [32.02](../TASKS.md#todo-32-02), alias `web-portal` |
| 07: terminal UI | Unplanned; a future optional client of the shared API. | [32.03](../TASKS.md#todo-32-03), alias `terminal-ui` |

There are 16 implementation items and four acceptance gates in four new
sequences. The three review ideas have no sequence or gate. They are neither
indefinitely deferred planned tasks nor rejected/completed work. This planning
update changes no existing completion claim or gate requirement.

## Shared product model

| Concept | Responsibility |
| --- | --- |
| Task | Stable definition, planning disposition and retained lifecycle/evidence. |
| Parent/group | Organization and existing numeric-group gate scope. |
| Label | Independent classification; membership never creates execution order. |
| Sequence | Explicit execution order among member tasks. |
| Release (planned) | Named delivery scope and acceptance across independent sequences/tasks. |
| Python API (planned extension) | Supported queries/mutations over the same rules and files as the CLI. |
| Human interfaces/charts (unplanned) | Optional consumers of shared operations and captured observations. |

There remains one authoritative tracker. Scripts and future interfaces share
validation, conflict handling, publication and recovery. Ordinary tracking stays
independent of provider execution and optional UI dependencies. None of this
work executes task descriptions, Python from project files, tests or models.

## Python API and bulk updates

[Python entrypoints](ARCHITECTURE.md#canonical-implementation-entrypoints) already
support queries and individual operations. [Batch editing](BATCHES.md) applies
the same fields to explicit task sets; [moves](SEQUENCE-MOVE-CLI.md) and
[planning transitions](PLANNING-TRANSITIONS.md) have their own composed proposals.

The extension provides explicit-root snapshots, detached results, supported
operation types, structured errors and a compatibility policy. Scripts construct
a data proposal, preview it and apply it against a captured revision. Application
rechecks inputs; previews reserve neither IDs nor a project generation.

The first heterogeneous bulk scope is **planned task creation, different per-item
field edits, and ordinary sequence membership changes**. Resolve aliases and
proposed new-item references explicitly. Validate the final combined graph rather
than publishing intermediate states. Define byte/count limits and avoid loading
and rendering the whole project separately for every item.

Publish one catalogue generation, using native state/receipts where coordination
requires them. Define exact retries and recovery, including authoritative changes
that succeeded while generated views became stale. Preserve the existing
per-file atomicity limits. Caller callbacks do not run under writer locks.
Explicit model validation stays outside those locks, with authority/freshness
rechecked before publication; raw storage must never imply validation occurred.

Completion, reopening, retirement/restoration and disposition changes remain
separate explicit operations in the first bulk API. A bulk request cannot
silently perform these to reconcile a graph. Each completion retains its own
evidence. Undelivered reconsideration remains Group 27 work. Label deltas later
join the shared bulk proposal mechanism.

## Labels and grouping

[Labels](LABELS.md) already provide the requested independent tags. Keep the
existing field, normalization and complete-set replacement. Add insertion/removal
operations that preserve unrelated labels on every explicitly named item.
Conflicting input fails; concurrent unrelated edits survive or cause an explicit
conflict.

Add used-label discovery and grouped **current-state** inventory. Define
live/archive scope, lifecycle/disposition filters, totals and pagination. Each
task counts once within a label; overlapping groups do not sum to distinct
project work. Distinguish implementation and gate counts. These are inspection
improvements, not historical visualization or saved dashboards. No registry,
inheritance, hierarchy, colors, custom fields or scheduling rules are introduced.
The completed optional task 90.04 retains its original scope and evidence.

## Sequence size policy

A sequence asserts order even when short. Labels and releases provide other ways
to group independent work; a size threshold does not decide whether ordering is
appropriate.

The planned project policy is disabled by default, with no universal maximum.
When enabled, choose a threshold and a total-member or unfinished-member basis;
the proposed enabled default is unfinished members. Count all member IDs,
including gates, and always report the basis. Warnings are the default mode;
admission enforcement is explicit opt-in. Exact configuration names belong to
30.01 and are not currently supported settings.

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

A release is planned as **named delivery scope plus an acceptance milestone**.
It explicitly references independent sequences and directly named tasks.
Membership adds no inter-sequence order; normal explicit prerequisites still
apply. Expand scope into distinct task identities. Define shared membership
without duplicating tasks or silently changing their planning disposition.

Separate current scope, optional authorization and readiness from explicit
acceptance. Readiness never publishes success; withdrawing a requirement never
implements it. Reuse dependency/evidence machinery where appropriate without
accidentally inheriting unrelated numeric-group obligations.

Acceptance retains exact expanded membership, sequence scope and supporting
evidence. Later membership changes, removal or reopening require explicit impact
and correction semantics, while every earlier accepted scope remains inspectable.
Acceptance records a caller claim; it does not build or publish an artifact.

The first delivery includes current details, blockers, distinct task/gate totals,
acceptance history and semantic comparison. Historical charts, review baselines
and interfaces remain unplanned. Frozen acceptance scope is necessary for
truthful release history and does not commit the deferred visualization idea.
Nested releases and deadlines are outside scope. The existing sequence named
`release` and the `--epoch`/`--series` selectors retain their meanings.

## Planned task map

| Item | Deliverable |
| --- | --- |
| [28.01](../TASKS.md#todo-28-01) | Define the supported Python API and bulk proposal contract |
| [28.02](../TASKS.md#todo-28-02) | Expose supported query and single-operation Python interfaces |
| [28.03](../TASKS.md#todo-28-03) | Validate heterogeneous bulk catalogue proposals |
| [28.04](../TASKS.md#todo-28-04) | Publish bulk proposals with revision checks retries and recovery |
| [28.05](../TASKS.md#todo-28-05) | Document and qualify supported Python and bulk workflows |
| [G28.1](../TASKS.md#todo-g28-1) | Accept supported Python API and heterogeneous bulk changes |
| [29.01](../TASKS.md#todo-29-01) | Add incremental label changes to CLI and Python authoring |
| [29.02](../TASKS.md#todo-29-02) | Expose label discovery and grouped inventory summaries |
| [29.03](../TASKS.md#todo-29-03) | Document and qualify incremental label review workflows |
| [G29.1](../TASKS.md#todo-g29-1) | Accept incremental labels and cross-cutting inventory views |
| [30.01](../TASKS.md#todo-30-01) | Define and configure optional project sequence size policy |
| [30.02](../TASKS.md#todo-30-02) | Apply sequence size policy through ordinary and bulk operations |
| [30.03](../TASKS.md#todo-30-03) | Document and qualify sequence size guidance and enforcement |
| [G30.1](../TASKS.md#todo-g30-1) | Accept optional project sequence size guidance and enforcement |
| [31.01](../TASKS.md#todo-31-01) | Specify release scopes milestones and retained acceptance |
| [31.02](../TASKS.md#todo-31-02) | Store and author first-class release scopes |
| [31.03](../TASKS.md#todo-31-03) | Integrate release readiness acceptance and explicit correction |
| [31.04](../TASKS.md#todo-31-04) | Expose release inspection comparison and CLI Python workflows |
| [31.05](../TASKS.md#todo-31-05) | Qualify and document independent sequence release workflows |
| [G31.1](../TASKS.md#todo-g31-1) | Accept independent delivery scopes and evidence-backed release acceptance |

## Unplanned human interfaces and visualizations

[32.01](../TASKS.md#todo-32-01) retains progress views showing completed work and
committed scope together, and changes since explicit observations. Distinguish
additions, withdrawals, reopening and repeated completion cycles. Historical
label/release membership needs snapshots or suitable retained events; current
membership does not establish the past. Named/shared baselines versus personal
last-review state remains a later design decision.

[32.02](../TASKS.md#todo-32-02) retains a local browser frontend, potentially
starting with read-only inspection. Later edits would use the shared API,
previews and stale-view conflicts. Keep dependencies optional; hosting, accounts
and synchronization would require separate product decisions.

[32.03](../TASKS.md#todo-32-03) retains terminal capture, filtering, inspection,
selection, notes and reviewed edits using the same API. Preserve ordinary CLI
scripting and optional dependencies. Reconsider priority from actual daily
terminal need, independently of the browser interface.

All three are captured with `add --disposition unplanned`, retained owner
rationale, aliases and labels. They have no delivery sequence, gate, selection
or timed/indefinite hold. Existing commands inspect them:

- `./queuetie status --review`
- `./queuetie status progress-visualizations --history`
- `./queuetie status web-portal --history`
- `./queuetie status terminal-ui --history`

Fresh commitment requires a future deliberate planning transition and explicit
placement. No planned task depends on these unplanned ideas.

## Scheduling and verification

The sequences are `python-api` (28), `label-workflows` (29),
`sequence-size-policy` (30), and `release-scopes` (31). Native sequence edges
supply internal order. Cross-sequence prerequisites name usable API pieces:
label deltas and size enforcement use 28.04; release design uses 28.01, authoring
uses 28.02, publication uses 28.04, and qualification uses G28.1. Size-policy
design can start independently from delivered configuration behavior.

Initial priorities are 110 for the API, 120 for label/policy work and 130 for
release scopes. Existing priorities, memberships and completion states remain
unchanged. Group 32 is an unplanned review group, not an optional implementation
sequence. Group 90 policy is unchanged. New work does not expand earlier release
gates or preselect a new active task.

Implementation qualification should reuse applicable regression ownership and
run maintained examples against source and installed packages. Record actual
results and limitations. The planning update is checked through native
tracker/generated-view validation, review/forecast inspection, documentation
links, and preservation of existing definitions, decisions and DONE bytes.
Those checks do not establish implementation or acceptance of the new features.
