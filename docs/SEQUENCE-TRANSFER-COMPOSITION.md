# Composed sequence transfers — 25.04

**25.05 adapter update:** the [public `move` command and Python API](SEQUENCE-MOVE-CLI.md)
now expose this engine with bounded explicit input, shared reviews, typed reports
and safe completion. The original implementation scope recorded below is retained;
sequence-wide qualification is recorded by 25.06 and
[acceptance by G25.1](SEQUENCE-MOVE-ACCEPTANCE.md). The staged scope descriptions
below retain the responsibilities of each original implementation increment.

Task 25.04 composes the [membership engine](SEQUENCE-TRANSFER-ENGINE.md),
[graph analysis](SEQUENCE-TRANSFER-GRAPH.md), and existing
[planning transition engine](PLANNING-TRANSITIONS.md). One explicit proposal can
change membership, disposition, selection, retained holds and permitted completion
claims together. This is the internal Python workflow, not a new public command.
Public CLI/API adapters remain 25.05; end-to-end qualification and acceptance remain
25.06 and G25.1. Package version remains 0.20.1.

## One captured proposal

`queuetie.sequence_transfer_operations.transfer_tasks(root, request, dry_run=False)`
accepts the [25.01 request contract](SEQUENCE-TRANSFERS.md). The ordered transfer
`targets`, exact `source` assertions, explicit `destination` and post-removal
`position` retain their meanings. An optional `planning` object supplies an
ordered target list, a disposition and, for an actual state change, a nonblank
reason. `actions` contains only these explicitly named sets:

| Action | Meaning |
| --- | --- |
| `acknowledge_gates` | Approve exactly the changed numeric-group or ordered sequence acceptance contexts. Acknowledgement never closes a gate. |
| `reopen` | Reset exactly the affected completed claims, retaining earlier successful evidence and recording a native lifecycle correction. |
| `clear_selection` | Clear the captured selection only when the combined result withdraws, reopens or newly blocks it. Earlier selections stay in history. |
| `cancel_deferrals` | Cancel precisely the retained holds on withdrawn work, including expired and renewed holds. The original records remain in native deferral history. |

The proposal uses the shared planning-definition step before validating the complete
post-transfer graph. It never tries to publish a move and then make a second
planning call. Both preview and application compute the same union of gate,
completion, unit, dependency and selection effects, including paths through pending
intermediates and edges removed by the transfer. Required, missing and unexpected
sets are returned separately. Missing consent, excess consent, partial affected
sets, invalid destinations and incompatible companion choices cannot become a
partial publication. There is no blanket reopen, implicit promotion, relationship
removal, or automatic cleanup.

Each reopening needs a rationale: the root `reason`, or the companion planning
reason when the root reason is absent. A separate root rationale remains separate
from the planning decision's own reason in native history.

## Withdrawal and fresh commitment

All six distinct transitions between `planned`, `unplanned` and `rejected` use the
existing shared definition and decision-history paths. Unplanning or rejection
retains the identity, aliases, title, prose, numeric group, parent, raw `requires`
and `after` links, labels and model override. It does not record implementation
success or remove the task. Model requests remain exact data; no provider is
loaded or queried by this workflow.

Every withdrawing sequenced identity must appear in the transfer targets with its
actual source position, and withdrawal requires `destination=null, position=null`.
The planning target list may additionally name unsequenced dependent commitments.
Incoming planned prerequisites must still be reconciled explicitly; gates are never
withdrawn to evade a raw dependency. Joint units must be named in full and remain
in one planning state.

Every newly planned identity must have an explicit transfer placement: either the
named destination and insertion block, or explicit null placement for group-only
work. A multi-member joint unit can only use group-only placement. Optional fresh
commitment requires explicit inclusion. The old sequence position, selection and
wait are not revived by re-entry. Preserved model overrides and earlier decision
reasons are not replaced.

A same-state companion with no new reason, or with its actual latest reason, is a
no-op participant. An unsolicited reason amendment is a separate planning
operation, not an incidental transfer side effect. A fully unchanged valid request
does not lock for writing, upgrade storage, reserve a key, append an event, or
repair generated views. An unchanged participant in a mixed transition keeps its
earlier applicable reason.

## Complete read-only previews

`transfer_tasks(..., dry_run=True)` returns detached JSON-shaped data. In addition
to memberships, sequence lists and graph witnesses, the report includes
`planning_changes`, `planning_context`, `action_context`, `preserved_definitions`,
`correction_reason`, and the exact required/missing/unexpected actions. It includes
the final catalogue diff, definition and eligibility changes, selection effects
and configured output paths even when explicit consent is incomplete.

`queuetie.sequence_transfer_presentation.human_transfer(report)` renders the same
report. Full values are JSON-escaped, including newlines, terminal controls and
bidirectional text; definitions and model requests are not truncated. It performs
no I/O, provider work, identity reservation or mutation of the supplied report.

The view renderer and native event validators see the complete hypothetical
candidate, including reconciled state and planning reasons. Private deterministic
placeholder identities are used only in memory to validate that candidate. They
are not allocated UUIDs, returned events, reserved keys or promises of a future
publication identity/time. Reports keep `event_identity_reserved=false` and
`revalidate_on_apply=true`. An incomplete report retains `can_apply=false`; showing
its proposed result does not grant consent to apply it.

For example, in a project whose actual captured graph has these precise effects:

```python
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.sequence_transfer_presentation import human_transfer

request = {
    "targets": ["01.01"],
    "source": {"01.01": {"sequence": "alpha", "position": 0}},
    "destination": None,
    "position": None,
    "request_id": "reviewed-withdrawal",
    "reason": "Reopen exactly the affected acceptance claims.",
    "planning": {
        "targets": ["01.01", "03.01"],
        "disposition": "unplanned",
        "reason": "Withdraw unsupported delivery scope.",
    },
}
_, proposal = transfer_tasks(root, request, dry_run=True)
print(human_transfer(proposal))

# These names represent explicit approval after reviewing this project's report,
# not automatic acceptance of every action computed by the engine.
request["actions"] = {
    "acknowledge_gates": ["G01.1"],
    "reopen": ["01.01", "04.01", "G01.1"],
    "clear_selection": ["04.02"],
    "cancel_deferrals": ["03.01"],
}
_, reviewed = transfer_tasks(root, request, dry_run=True)
request["expected_revision"] = reviewed["revision"]
tracker, result = transfer_tasks(root, request)
```

The review is captured again after adding the explicitly approved actions because
the revision binds canonical intent as well as affected data. A different project
may require different actions or reject this membership request outright.

## One durable publication and native history

The existing schema-9 transfer event has an optional, strictly validated
`composition` object with `version=1`. Ordinary earlier events retain their exact
shape. A composed event contains the captured actions and planning changes,
completion-cycle context, postconditions, and copies of any native planning and
lifecycle child events. Child identities are distinct, recorded once, linked to
one transfer owner, and share its actual publication timestamp and Git head (or
null when there is no Git provenance). Only the outer transfer owns the request
key. Its native planning child has `request_id=null`.

The native planning child captures the final combined membership/disposition world,
not an intermediate invalid graph. Native planning scope sets coexist with the
outer transfer's ordered gate contexts, including order-only changes that leave a
member set unchanged. Native lifecycle corrections preserve actual completion
counts. Cancelled holds retain the complete old record and renewals. Selection
history, unrelated holds, previous decisions and the completion journal are never
rewritten or used to imply new successful completion. Historical legacy selections
without a ledger entry are captured honestly rather than manufacturing old history.

Validation checks exact child/parent associations, rationale, placement, actions,
provenance and retained history positions. Captured cycle lists must be actual
prefixes of the retained completion journal, including legacy null cycle IDs.
Missing or modified native children, invented cycles, duplicate identities, orphan
associations and incompatible schema downgrades are rejected.

The writer holds the established exclusive lock and publishes a durable
`pending_transfer` intent, one complete TASKS replacement, settled state, then the
ordinary and configured generated views. With both changing full views, this is
six actual replacements. DONE is not an output of a transfer. These are durable
per-file replacements, not a claim of filesystem-wide multi-file atomicity.
Managed readers use the shared lock and see only the complete result, or refuse
with `recovery_pending` after interruption. Uncoordinated raw file readers are not
covered by that managed-snapshot guarantee.

Only an exact retry or explicit `sync` may recover the recorded intent. Recovery
reconstructs the captured before generation, recomputes graph and companion
semantics, reuses the recorded child identities, and compares the complete rebuilt
event before publishing. Hashes detect changed inputs; a re-signed arbitrary edit
list does not substitute for semantic authorization. Changed catalogue, state,
journal, configuration, policy or generated-view inputs are not overwritten by
recovery. Readers and unrelated mutations do not silently repair pending state.

After a settled state write, an exact retry never repairs a stale generated view or
creates a second event. Use explicit `sync` for remaining derived-view work.

## Freshness and compatibility

New review/retry signatures bind all explicit move, planning and action subjects,
including unsequenced companion prose, metadata and model requests. Dormant raw
relationships and prospective numeric-group obligations are included for re-entry.
Affected execution, decision, selection and deferral history and membership epochs
are also bound. Independent edits can survive review; affected edits before the
writer lock refuse with `stale_revision`, and affected later generations refuse an
old keyed retry. A planning round trip does not revive an earlier receipt.

Genuine 25.02 and 25.03 ordinary tokens, settled receipts and pending generations
remain recognized by their original algorithms. Compatibility is not a bypass for
new companion consent; old-token fallback is restricted to ordinary requests.
The old writers did not support compound events and cannot be used to interpret
new compound receipts. New snapshots with those receipts need this implementation
or a compatible later one.

## Regression ownership

`test_sequence_transfer_composition.py` runs native six-direction transitions and
all frozen 25.01 companion examples, including no-ops, complete dependency
withdrawals, unit/optional rules and explicit fresh placement. It also checks
partial consent, unrelated preservation, model/prose preservation, complete safe
previews, exact retries and planning-only companion freshness.

`test_sequence_transfer_composition_publication.py` injects failures before and
after each of the six real replacements, through exact retry and explicit sync.
It validates child identity reuse, original journal preservation, changed-input
refusal, re-signed extra edits, association tampering and settled-view recovery.
`test_sequence_transfer_composition_barriers.py` uses real writer/reader processes
and locks, including affected and independent writers between capture and lock.

`test_sequence_transfer_composition_compatibility.py` exercises snapshots produced
by executing the immutable 25.03 writer; existing 25.02 fixtures remain unchanged.
`sequence_transfer_composition_scenario.py` runs the composed workflow through
source Python, fresh/reused launchers and a separately installed wheel built from
the source distribution. Its module origins are checked inside that installation.
All preceding transfer and planning regression identities remain in the suite.

Current execution evidence is retained under `verification/task-25.04/`. This task
does not close later public-command, end-to-end or platform/release acceptance gates.
