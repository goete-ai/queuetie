# Ordinary atomic sequence-transfer engine — 25.02

**25.05 adapter update:** the [public `move` command and Python API](SEQUENCE-MOVE-CLI.md)
now expose this engine with bounded explicit input, shared reviews, typed reports
and safe completion. The original implementation scope recorded below is retained;
sequence-wide qualification is recorded by 25.06 and
[acceptance by G25.1](SEQUENCE-MOVE-ACCEPTANCE.md). The staged scope descriptions
below retain the responsibilities of each original implementation increment.

Task 25.02 implements the membership-publication layer of the
[25.01 transfer contract](SEQUENCE-TRANSFERS.md). It is an **internal Python
engine**, not a public move command or a completed sequence-move feature.
The [25.03 graph-analysis layer](SEQUENCE-TRANSFER-GRAPH.md) implements detailed
gate/graph affected-set validation. [Task 25.04](SEQUENCE-TRANSFER-COMPOSITION.md)
now composes associated planning, lifecycle and selection publication. Task 25.05
owns public CLI/API adapters, and 25.06/G25.1 end-to-end
qualification and acceptance. Version remains 0.20.1.

## Request and preview

`queuetie.sequence_transfer_operations.transfer_tasks(root, request,
*, dry_run=False)` returns `(tracker, report)`. Its request is the JSON-shaped
object specified in 25.01, with four required fields: an ordered nonempty
`targets` list, exact `source` positions for those targets, explicit
`destination`, and explicit `position`. Sequence names identify existing
containers; task aliases resolve to stable IDs. For a detach, destination and
position are both null. For an attach, the captured source is null.

For example, on a project where alpha contains `01.01, 01.02, 01.03` and beta
contains `02.01`, an internal caller can review and apply:

```python
from queuetie.sequence_transfer_operations import transfer_tasks

request = {
    'targets': ['01.02'],
    'source': {'01.02': {'sequence': 'alpha', 'position': 1}},
    'destination': 'beta',
    'position': 0,
    'reason': 'Coordinate this delivery without changing task identity.',
    'request_id': 'delivery:move-01.02',
}
_, preview = transfer_tasks(project_root, request, dry_run=True)
if not preview['can_apply']:
    raise ValueError('The membership-only engine cannot apply associated actions.')
request['expected_revision'] = preview['revision']
tracker, result = transfer_tasks(project_root, request)
```

The result is alpha `01.01, 01.03` and beta `01.02, 02.01`. Positions are
zero-based. **Remove all named members first**, then interpret the insertion
position in the remaining destination list and insert the request's ordered
block once. Sources are always checked against the original lists. Reordering
within one sequence, multiple sources, unsequenced members in a batch, and empty
source/destination containers use exactly the same operation.

`capture_revision(tracker, request)` returns the same detached review token.
`queuetie.sequence_transfers.propose_transfer(tracker, request)` returns the
pure localized proposal without an internal Tracker object. An explicitly
supplied token is checked by both preview entrypoints. Reports and normalized
requests are detached from the caller's objects and tracker state. Preview
reserves no operation identity, request ID, persistent state, or writer lock.

Malformed shapes, omitted positions, duplicate canonical IDs (including aliases),
mixed valid/invalid batches, unknown or retired identities, gate targets, partial
joint units, nontext reasons, and unknown fields fail before publication. There
is no per-member partial success. Unknown extension fields are not ignored.

## Membership, identity, and scope

The engine edits only the affected sequences' JSON membership spans in one
TASKS generation. It does not rewrite task bodies, titles, raw requires/after
links, parents, numeric groups, model requests, IDs, aliases, or sequence
headings/descriptions. Unicode, existing line endings, unrelated bytes, and
existing file modes are preserved. Empty containers remain present.

The complete proposed graph is validated, not separate source/destination
states. Invalid adjacency cycles, optional-policy violations and closing-gate
placement are refused. Optional inclusion does not authorize invalid
required-to-optional dependencies. Ordinary transfers preserve valid selections,
holds, planning decisions and completion history; they never write DONE.

The original 25.02 membership-only layer refused associated actions. The current
[25.04 composition layer](SEQUENCE-TRANSFER-COMPOSITION.md) applies exactly the
explicitly approved gate, planning, selection, hold and reopen actions in the same
generation. Missing or excess consent still fails closed; previews show complete
required, missing and unexpected sets. `decisions_valid` and `can_apply` distinguish
an incomplete proposal from one whose exact companion consent can be published.
No implicit promotion, cascading completion reset, dependency dropping or cleanup
is performed. Public adapters remain 25.05, with 25.06/G25.1 qualification separate.

## Freshness, no-ops, and retries

Review tokens are opaque, lowercase 64-character SHA-256 strings. They bind
canonical intent and affected meaning: targets and definitions, source and
destination sequence blocks, graph connections, aliases, relevant completed
cycles, selection/hold and planning/lifecycle history, policy and configured
paths. They do not encode absolute project roots or unrelated notes/prose.
The writer captures again under the existing exclusive lock and revalidates the
same proposal before reserving any intent. Independent edits survive; edits to
reviewed bindings fail as stale instead of being overwritten.

A fresh request whose validated current placement is already the requested
placement is a **true no-op**: no state upgrade, receipt, request-ID reservation,
file replacement, timestamp change or generated-view repair. Even its dry-run
file list is empty when an existing generated view is stale.

An exact keyed retry is different. It uses a retained receipt, compares the
normalized intent, and verifies current postconditions. When unchanged, it
returns the same operation identity with `already_applied=true` and performs no
writes. A reused key with a different intent conflicts. Notes and planning
operations cannot reuse transfer keys, or vice versa. Without a retained matching
key, obsolete source assertions fail even when a task happens to occupy the
requested final position; the engine does not infer a historical success.

Schema-9 local sequence/task generation counters invalidate affected managed
away-and-back changes. Legacy sequence edits, appending a newly authored member,
and planning detachment/placement preserve and advance these counters once
present. Unrelated legacy authoring does not upgrade an older project. Reverting
all bytes through an external editor without an observable managed generation
cannot be detected; tokens are optimistic concurrency controls, not signatures
against an adversary with filesystem write access.

## State schema 9 and durable publication

An actual ordinary transfer upgrades state lazily to schema 9, preserving all
older fields and evidence. The new fields are `sequence_transfers` (append-only
administrative receipts), `pending_transfer` (null or one recoverable intent),
and `sequence_epochs` (local positive counters for sequences and task IDs).
Schemas 2–8 remain readable and are not upgraded by a preview or true no-op.
Planning mutations preserve schema 9 rather than downgrading it to schema 8.
Use this implementation or newer after a project receives schema-9 state.
Legacy task append publishes its new TASKS identity before epoch state can name
that identity. An interruption therefore leaves readable authority; the changed
membership already invalidates earlier transfer postconditions. Explicit sync
can repair views, and later managed sequence changes advance local counters.

A finalized receipt records canonical ordered intent, before/after membership
lists and positions, actual operation identity/time/provenance, catalogue
hashes and before/after revision tokens. It explicitly records
`completion_evidence=false`. Its schema validates types, unique identities,
ordered insertion algebra, timestamp, request-ID uniqueness, and preserved
closing gates. Retired task identities can remain in historical receipts.

Publication uses the existing lock, per-file atomic replacement, compare-and-swap,
mode preservation and fsync protocol:

1. Persist the pending intent in state without regenerating views.
2. Replace TASKS once with the complete multi-sequence generation.
3. Persist finalized state with one administrative receipt and no pending intent.
4. Regenerate TODO and all configured derived views.

This is not multi-file rollback. Cooperating readers hold the shared snapshot
lock, so they cannot observe a running writer's intermediate generation. An
interrupted writer can leave a pending intent or finalized authority with stale
derived views. Ordinary readers and previews never recover or repair it.

Explicit `sync` or the exact transfer request can recover a pending transfer.
Recovery binds all captured managed inputs, configured names, original state and
catalogue generations. It reconstructs and validates the original proposal and
receipt, including localized edits; a rehashed arbitrary edit program is not
accepted as authority. Changed inputs are refused without overwriting them.
Recovery publishes at most the remaining authorized generation and preserves
the retained operation ID. After state has already finalized, an exact keyed
retry is a no-op; use explicit `sync` to repair any interrupted derived-view
publication. Before any intent is persisted, `sync` cannot invent the request.

## Verification ownership

The new engine, input, publication, process-barrier and integration modules are
`tests/test_sequence_transfer_{engine,inputs,publication,barriers,integration}.py`.
They retain the independent 25.01 test-only oracle and fixtures unchanged.
Coverage includes ordered batches, no-ops, retries, stale reviews, modes, CRLF,
Unicode, full configured views, concurrent independent/target edits, receipt
corruption, and interruption before/after every real publication boundary.

`tests/sequence_transfer_scenario.py` runs five real transfers under source
Python, fresh/reused launcher interpreters and a wheel built from the source
distribution, installed offline without source PYTHONPATH. It verifies retained
history and uses existing public checks on the resulting schema-9 projects.
Native task progress and actual execution records are retained in
`verification/task-25.02/`. No unexecuted platform acceptance is implied.
