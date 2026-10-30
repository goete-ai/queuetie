# Atomic sequence transfers and associated actions — contract 25.01

**Current feature status:** the full contract is implemented by 25.02–25.05,
qualified end to end by 25.06 and accepted through
[G25.1](SEQUENCE-MOVE-ACCEPTANCE.md). The specification and staged implementation
notes below retain their original ownership; use the
[public move guide](SEQUENCE-MOVE-CLI.md) for current executable commands.

**Status: specification and executable test-only examples.** This document fixes
the transfer contract for existing task identities. It does not add a runtime
transfer engine, persistent receipt schema, Python authoring API or public move
command. Tasks 25.02–25.04 own implementation and composition; 25.05 owns public
CLI/API exposure; 25.06 and G25.1 own qualification and acceptance.

The accepted [planning lifecycle requirements](PLANNING-LIFECYCLE-PLAN.md) remain
the scope. The implemented [planning transition](PLANNING-TRANSITIONS.md),
[storage/recovery](PLANNING-DISPOSITION-STORAGE.md),
[scheduling](PLANNING-SCHEDULING.md) and [inspection](PLANNING-INSPECTIONS.md)
contracts remain in force. Existing `add`, `edit` and `remove --sequence`
authoring continues to have its current meaning. Two separate sequence edits
are not an atomic transfer. The advisory `plan` command is unchanged.

**Implementation update (25.02):** the [internal ordinary membership engine](SEQUENCE-TRANSFER-ENGINE.md)
now implements one-generation publication, bound reviews and durable retries.
The original specification and independent fixtures below remain the complete
future contract; associated actions and public adapters remain later work.

**Implementation update (25.03):** [complete graph analysis](SEQUENCE-TRANSFER-GRAPH.md)
now validates gate, prefix, dependency and selection effects and exact consent
sets. At that increment, publishing associated actions remained 25.04;
`decisions_valid` distinguished consent validation from supported publication.

**Implementation update (25.04):** [composed publication](SEQUENCE-TRANSFER-COMPOSITION.md)
now applies the exact approved planning, gate, selection, hold and reopen actions
under one transfer intent. Complete human/JSON previews include the final corrected
generation without reserving identities. Earlier staged limitations below describe
their original increments; public adapters and final acceptance remain later work.

## One proposal, stable identities

A transfer changes named sequence membership and ordering in one complete
proposed TASKS generation. It can move ordinary tasks between existing sequences,
attach currently unsequenced tasks, detach members, or reorder a batch inside
one sequence. All members are validated before any mutation can publish.

The same identities remain in the catalogue exactly once. A move does not
remove/recreate a task, allocate a new ID, rename an alias, change its numeric
group or organizational parent, edit its title/description/model request, or
rewrite explicit `requires`/`after`. Sequence titles, descriptions, container
identities and unrelated bytes remain intact. Source sequences are retained even
when empty. Moving is neither successful completion nor a planning decision.

The ordinary transfer preserves planning disposition, completion, current holds
and selection whenever they remain valid. A needed correction, withdrawal or
fresh planning decision must be an enumerated, reviewed companion action in the
same proposal. Retained notes, completion cycles, closure evidence, selection
history, hold history and earlier decision reasons are never regenerated or
discarded. Ordinary proposals and inspections perform no provider discovery,
validation or execution, even when tasks contain opaque model requests.

## Concrete request and normalization

The contract request is a JSON-shaped object. The example below moves an ordered
batch from two captured positions into an existing destination. It is a
**specification example**, not a command or a production receipt:

```json
{
  "targets": ["01.02", "02.01"],
  "source": {
    "01.02": {"sequence": "alpha", "position": 1},
    "02.01": {"sequence": "beta", "position": 0}
  },
  "destination": "gamma",
  "position": 0,
  "reason": "Deliver these tasks together",
  "actions": {
    "acknowledge_gates": [],
    "reopen": [],
    "clear_selection": [],
    "cancel_deferrals": []
  },
  "planning": null,
  "expected_revision": null,
  "request_id": "delivery:move-01",
  "include_optional": false
}
```

`targets`, `source`, `destination` and `position` are required. The other fields
have the defaults described below. Unknown fields are errors rather than ignored
extensions. JSON duplicate keys are invalid input before normalization.

| Field | Exact meaning |
| --- | --- |
| `targets` | Nonempty ordered array of existing ordinary task IDs or aliases. This order becomes the destination block order. |
| `source` | Map naming exactly those canonical targets. Each value is their captured `{"sequence": NAME, "position": N}` or explicit null for an unsequenced identity. Positions are zero-based in the complete source list before any removal. |
| `destination` | One existing sequence ID, or explicit null to detach. A name is not a title, task alias, new container request or implicit default. |
| `position` | Zero-based block insertion point after all addressed removals, or explicit null when destination is null. There is no implicit append. |
| `reason` | Optional decision text, default null. A supplied value must be text with nonblank trimmed content; internal Unicode, punctuation and line endings survive. NUL and lone surrogates fail. |
| `actions` | Optional map of the four exact action keys above. Omission, null or an empty map requests no effects; omitted known keys normalize to empty ID arrays. |
| `planning` | Optional explicit companion planning request, default null; its shape and allowed target sets are defined below. |
| `expected_revision` | Optional captured affected-input identity, default null. Its opaque production representation belongs to 25.02. A supplied identity must be valid and current; null requests validation against a fresh captured snapshot. |
| `request_id` | Optional project-wide retry key, default null, using `[A-Za-z0-9][A-Za-z0-9._:-]*`. It is not a task ID or timestamp. |
| `include_optional` | Boolean, default false. Optional inclusion cannot itself change disposition or waive dependency rules. |

Every task reference, including source keys, planning targets and action IDs,
resolves through the captured alias table before duplicate and affected-set
checks. Two aliases for one identity are duplicates, not two batch members.
Canonical output uses stable IDs. Retired targets fail; restoration is a separate
operation. Sequences use exact lowercase kebab-case identities and do not inherit
task aliases. A missing named source or destination is `unknown_identity`; a
known source that no longer contains that task at the asserted position is
`stale_source`. Alias rebinding between review and application is stale input.
Targets and planning targets retain explicit request order. Action arrays are
consent sets: after duplicate checks they normalize to lexical canonical-ID
order. Reordering the same consent IDs does not create a different retry request.

Omitted values never mean explicit emptiness. Missing `source` or `destination`
is an error; `source: {}` cannot satisfy a nonempty target list. Missing `position`
is an error even for detachment, where its valid value is null. Empty target
arrays, blank sequence names, fractional/negative positions, and booleans used as
integers fail. A position for null destination or null position for a named
destination fails. `planning: {}` is not equivalent to absent planning. Explicit
empty action arrays request no actions and cannot consent to required effects.

## Deterministic membership algebra

First verify every source assertion against the captured original lists. Then
remove all targeted identities from those lists in memory. Each remaining list
keeps its relative order. For a named destination, let `retained` be its list
after those removals and let `p` be the requested position. Require
`0 <= p <= len(retained)` and construct exactly:

```text
retained[:p] + canonical_targets + retained[p:]
```

Thus `p` is also the first inserted member's position in the final list. All
targets appear once as a contiguous block, in request order. Sources may differ;
the destination may equal one or more sources. There is one destination for this
request, not an arbitrary per-task repartition language. Detachment only removes
the addressed memberships and performs no insertion.

| Captured lists and explicit request | Proposed lists |
| --- | --- |
| `alpha=[01.01,01.02]`, `beta=[02.01]`; target `01.02` from `alpha:1` to `beta:1` | `alpha=[01.01]`, `beta=[02.01,01.02]` |
| `alpha=[]`; unattached `01.01` to `alpha:0` | `alpha=[01.01]` |
| `alpha=[01.01]`; target `01.01` from `alpha:0` to null, position null | `alpha=[]`; task remains live and planned |
| `alpha=[01.01,01.02,01.03]`; targets `[01.03,01.01]` from original positions `[2,0]` to `alpha:0` | `alpha=[01.03,01.01,01.02]` |
| `alpha=[01.01,01.02,01.03]`; target `01.02` from `alpha:1` to `alpha:1` | Identical lists; true no-op if there are no companion changes |

These examples assume no conflicting explicit graph, units, closing gates or
completed claims. Those constraints are validated on the combined result, never
on temporary per-target intermediate lists. An ordinary detach leaves the task
planned and subject to its unchanged numeric-group obligations. Detaching an
already unsequenced ordinary identity with explicit null source/destination is
a no-op unless an explicit companion changes its disposition, subject to the
same gate and whole-unit target validation.

Gate objects cannot be transfer targets, including apparent same-position
no-ops. An existing final closing gate must remain the same final member. Inserting
after it is `closing_gate_position`, even when that gate is pending. This narrow
contract does not create, move, replace or retire a closing gate. Existing
intermediate gates remain in their retained order; a sequence without a final
gate does not gain invented closure ownership.

## Gate obligations and explicit scope transfer

Sequence membership and numeric-group ownership remain separate. Every planned
ordinary task still contributes to every gate in its unchanged numeric group.
The final group gate retains its dependencies on earlier group gates. A move
between foreign-group sequences cannot remove those obligations or assign the
task a different group or parent.

For each affected gate the proposal distinguishes:

- Numeric-group implementation members before and after, with stable catalogue
  ordering and the retained earlier-group-gate obligations.
- Named closing-sequence context before and after: sequence identity, retained
  closing-gate identity, and ordered members preceding that gate.
- Effective prerequisite changes, their source kinds, and their completed-claim
  consequences. Explicit raw relationships remain visible and unchanged.

Here **scope transfer** means explicit acknowledgement of the changed
sequence-induced obligations, not a gate-ownership override or a fourth planning
state. `acknowledge_gates` names exactly the gates whose implementation set or
ordered closing context changes. Pure sequence movement normally changes only
source/destination closing context; a companion disposition change can also
change numeric-group implementation scope.

A reorder can change ordered acceptance context even when its member set is
identical. A real change to a completed gate's context requires both its exact
acknowledgement and explicit reopening. Adding a completed task from another
group to a closed sequence also changes what that gate accepted and requires
reopening. Acknowledgement alone does not preserve a now-different successful
closure. No scope change automatically accepts, completes, retires or deletes a
gate. An empty ordinary-only sequence is empty, not delivered.

## Final graph, completed prefixes and exact actions

Rebuild sequence adjacency from every final list and combine it with preserved
explicit `requires`, durable `after`, group gates and joint-unit prerequisites.
Reject cycles, planned prerequisites on off-plan identities and prohibited
required-to-optional edges. Optional inclusion cannot make an otherwise prohibited
graph legal. Outgoing off-plan relationships stay raw and dormant until deliberate
fresh planning reactivates them. Neither rejection nor detachment satisfies a
remaining planned prerequisite.

Every final sequence must retain a completed prefix followed by pending work.
Moving a completed task behind pending work does not check the pending work or
silently clear the moved task's checkbox. Determine the needed completed-claim
corrections before validating the final completed prefix.

The initial correction roots are completed gates with changed implementation or
ordered acceptance context, completed identities whose final prerequisites would
be unfinished, and the completed roots required by an explicit planning change.
Propagate over the union of old and proposed effective dependency graphs,
including paths through pending intermediates. Only completed affected identities
enter `reopen`. Recompute until the correction set and resulting prerequisites
are stable. A changed closing edge cannot hide an old completed downstream claim.

Joint-unit external prerequisites follow the existing effective dependency
semantics. Members may have separately recorded completions; an internal
`requires` edge alone does not force an unaffected completed peer to reopen.
A disposition-changing companion still names the whole live joint unit. A moved
completed ordinary task may keep its completion when every relevant final
prerequisite is complete and it lies outside the required correction set.

| Action | Exact supported effect |
| --- | --- |
| `acknowledge_gates` | Consent to every reported changed gate implementation set or ordered closing context. Never alter gate identity, complete it or waive reopening. |
| `reopen` | Reopen exactly the affected completed claims, preserving their earlier cycle and closure evidence through existing lifecycle correction semantics. |
| `clear_selection` | Clear the current selected identity only when withdrawal, required reopening or a newly unfinished prerequisite makes that selection invalid. Preserve an unrelated or still-valid selection. |
| `cancel_deferrals` | Cancel every stored current hold on a member withdrawing from planned work, including expired date/commit holds. Preserve the historical hold/renewal/cancellation records. |

An ordinary planned transfer carries its valid hold with it. It is not a generic
hold-cancellation or selection-cleanup command. Unknown, duplicate and irrelevant
actions are rejected; there is no wildcard, force or cascade consent. Merely
abandoning an unapplied preview needs no cancellation operation and writes nothing.
That differs from cancellation of a named real hold. Neither creates a task/gate
"cancelled" lifecycle state.

Reopening requires an explicitly supplied nonblank rationale. Use normalized
root `reason` when present, otherwise the explicit companion `planning.reason`.
If both are absent, return `reason_required`; do not synthesize an explanation.
Planning decisions retain their own explicit rationale separately from a pure
transfer's optional reason. No correction or planning record is DONE evidence.

Multi-member joint units cannot be individual sequence steps, even when the
request names the whole unit. A transfer target set must name every live member
of any joint unit it addresses, including a null-to-null placement. A partial-unit
planning change is also refused, and
whole-unit targeting does not legalize sequential placement. An unsequenced
whole unit can participate in explicit group-only planning or withdrawal with
null source/destination, preserving its unit association. Existing gate/unit and
same-group unit restrictions remain unchanged.

## Companion planning without implicit promotion

`planning` is null or exactly:

```json
{
  "targets": ["01.01", "01.02"],
  "disposition": "unplanned",
  "reason": "Withdraw this complete dependent commitment set"
}
```

It is one ordered, explicitly named batch to one of the three native dispositions.
`targets` and `disposition` are required; omitted `reason` means null, which is
valid only when no distinct-state change needs a rationale.
All six distinct-state changes inherit the planning contract's reason, whole-unit,
incoming-dependent, cycle and no-fabricated-history checks. A distinct change
needs nonblank `planning.reason`. Same-state participants do not acquire another
member's rationale. With no state change, no new reason or the same applicable
normalized reason is a no-op; a changed rationale is `incompatible_actions`.
Reason amendment is a separate planning operation, not hidden transfer cleanup.

Every member inserted into a named destination must be planned in the final
proposal. An unplanned or rejected member therefore requires an explicit valid
companion transition to planned. Optional inclusion, a parent's disposition,
priority and a remembered old position cannot authorize this transition. Newly
planned optional work requires explicit optional inclusion under the existing
planning contract. The destination and block positions provide fresh placement;
null destination explicitly chooses group-only placement for newly planned
targets. It never restores a previous sequence, selection or hold.

Planning targets may be a superset of transfer targets to withdraw an explicitly
named dependent commitment set. Every currently sequenced member withdrawing
from planned work must appear in `targets` and `source`; the destination must be
null. Other unsequenced dependent companions may appear only in `planning.targets`.
This does not authorize a hidden detach or an unrelated list edit. Every newly
planned companion must appear in `targets`, so its fresh sequence/group-only
placement is explicit. A single request cannot send withdrawn targets into a
delivery sequence or mix incompatible target dispositions.

The transfer membership request supplies the shared planning engine's exact
detach/fresh-placement effects. There is no second `actions.detach` array that
could disagree with `source` and `destination`. Every engine validates the same
captured request and combined candidate; composition is not a series of nested
CLI calls or independently published planning and membership operations.

## No-ops, exact retries and review freshness

A valid fresh request that reproduces all current memberships and dispositions,
without required companion effects, is a true no-op. It leaves every file byte,
mtime, lockfile presence and current/historical record unchanged. It allocates no
event, timestamp, completion cycle or retry-key reservation. Extra cleanup actions
do not turn unchanged placement into a general repair operation.

An original request's source assertion becomes stale after a real move. Finding
its targets at the desired final positions is not by itself proof that this is
the same operation. **Exact original-request replay uses `request_id`.** A known
key must match the retained canonical request and the addressed postconditions,
including complete source/destination sequence lists, effective gate context,
planning decisions, lifecycle/completion cycles, and selection/hold histories.
Only then may it return the actual existing operation as `already_applied` with
no writes. This is the identity mechanism for 25.02's identical-reapplication
promise; callers requiring that guarantee supply and retain a key.

`expected_revision` is the freshness precondition for an unapplied review, not a
second operation identity. A proven keyed replay validates the retained canonical
intent and current postconditions before the original source/revision would be
treated as stale. It neither executes a new proposal nor treats a coincidentally
matching destination as receipt evidence.

An unkeyed invocation with old source positions fails `stale_source`, even when
the present placement coincidentally looks right. A caller may instead submit a
fresh request describing actual current source membership; if it changes nothing
that is an ordinary no-op. Key reuse with a different canonical request is
`request_id_conflict`. Later membership/order changes, a new commitment, a
completion/reopen cycle, or changed addressed selection/hold history make an old
keyed replay `stale_retry`, including when visible state later returns. Keys stay
reserved across reconsideration and ordinary lifecycle operations and cannot
collide with existing progress-note/planning keys.

Preview is not a reservation. A captured revision binds target aliases and
definitions, exact affected sequence generations, relevant incoming/outgoing
relationships and optional policy, gate acceptance context, current action
inputs, and relevant completion/planning/lifecycle history. Relevant changes
produce `stale_revision`. An absent token does not skip source or graph checks;
it means fresh validation against the current captured generation. Unrelated
notes and unaffected prose edits may be recaptured without losing them or
needlessly rejecting the proposal. Raw compare-and-swap still protects the final
publication from a later detectable external edit.

### Retained promote-and-place receipts (01.18)

A delivery reorganization admits a planning companion only to withdraw planned
work: new requests with a `planned` companion and `delivery` fail with
`incompatible_actions`. An unreleased build (b5fce74, October 28, 2026) did
publish that shape, and Plymux retains two such settled receipts. Retained
validation therefore admits a `planned` companion beside `delivery` in a
settled or pending receipt, provided it still carries its native composition
evidence, normalizes exactly and matches its delivery record. `sync` recovers a
pending receipt of this shape by reproducing the recorded proposal exactly. Its
writer's remaining rule still applies: a companion that moves work between
off-plan dispositions is refused. Authoring, previews and exact retries of the
same request are still refused; 01.19 owns any supported authoring contract.

A retained request that fails normalization raises `invalid_data`. The message
names the event's operation ID and request ID. `details` adds `operation_id`,
`request_id`, `position` (the index in `sequence_transfers`, or `"pending"`),
and the underlying `cause` code and `reason`. Reasons, titles and other record
content are not echoed.

## Detached proposal, results and error reasons

The test-only `propose(world, request)` returns detached data without mutating its
inputs. Malformed data, bad identities, stale bindings or an impossible final
graph raise a typed error. A structurally valid proposal with missing or extra
supported associated actions returns `can_apply: false` and the complete exact
`required_actions`, `missing_actions` and `unexpected_actions`. Applying that same
incomplete proposal fails with `conflict` / `reconciliation_required`; no valid
subset is published. The test-only `apply_witness(world, request)` and future
production application use that proposal, rather than implementing a second set
of acceptance rules. The witness function changes only returned abstract data.

The complete report includes canonical ordered targets, per-task before/after
membership, complete affected sequence lists before/after, actual changed and
unchanged IDs, disposition changes, raw/effective dependency deltas, gate scope
and ordered-context effects, selection/hold effects, completed correction impact,
the exact requested/required action sets, `changed`, `can_apply`, and
`completion_evidence: false`. Before/after values are independent of completion
and implementation eligibility. A partial preview describes proposed corrections,
not actions already taken.

The fresh oracle proposal exposes these concrete fields:

| Fields | Meaning |
| --- | --- |
| `request` | Canonical intent, including normalized action sets; the separate review revision is not an operation identity. |
| `memberships`, `sequences` | Addressed target membership before/after and full changed sequence lists before/after. |
| `changed_targets`, `unchanged_targets`, `affected` | Target-order membership/planning changes and the complete explicitly affected identities; shifted neighbors remain visible in full sequence lists. |
| `planning_changes` | Per-companion before/after disposition and whether it actually changed. |
| `target_contexts`, `dependency_changes` | Unchanged group, parent and raw relationships, before/after effective prerequisites, and added/removed effective graph edges. |
| `gates` | Changed gate contexts, with separate `group_members`, `earlier_gates` and ordered `closing_sequences` before/after. |
| `required_actions`, `missing_actions`, `unexpected_actions` | Exact enumerated decisions; requested actions remain in `request.actions`. |
| `action_context`, `correction_reason` | Before/after action effects and the explicitly supplied reopening rationale, or null when no reopening is needed. |
| `changed`, `can_apply`, `already_applied`, `completion_evidence` | Separate change, admissibility and proven-replay flags; completion evidence is always false. |
| `world`, `event`, `replayed_event` | Test-only detached candidate world and abstract retained/replayed witness. A fresh preview has `event: null`; an exact replay returns its existing witness separately. These are not production storage fields. |

Production previews use the existing preview envelope and reserve no persistent
event identity. Successful publication identifies the actual retained operation;
an exact retry identifies that operation instead of inventing another. Any
recorded time or Git identity is actual host provenance, with null when genuinely
unknown. Concrete retained-receipt fields/schema and shared writer integration
belong to 25.02–25.04, not to this abstract fixture serialization.

Use the existing error families, with stable `details.reason` values rather than
parsing English messages:

| Existing family | Contract reasons |
| --- | --- |
| `invalid_arguments` | `invalid_request`, `duplicate_target`, `invalid_source`, `invalid_destination`, `invalid_position`, `invalid_actions`, `duplicate_action`, `incompatible_actions`, `invalid_reason`, `reason_required`, `invalid_request_id` |
| `unknown_identity` | `unknown_identity`, with `details.kind` identifying task/sequence and `details.value` identifying the missing reference |
| `conflict` | `retired_target`, `gate_target`, `stale_source`, `stale_revision`, `stale_retry`, `request_id_conflict`, `partial_unit`, `joint_unit_sequence`, `planning_required`, `closing_gate_position`, `invalid_placement`, `reconciliation_required` |
| `unmet_prerequisites` | `incoming_commitment`, `optional_dependency` |
| `invalid_data` | `invalid_data`, `duplicate_membership`, `dependency_cycle`, `mixed_unit` |
| `recovery_pending` | `recovery_pending` |

Missing targets, extra request fields and empty targets use `invalid_request`;
missing or invalid source/destination/position shape uses its corresponding
reason. A missing or whitespace-only required rationale uses `reason_required`;
a blank optional reason or otherwise invalid reason text uses `invalid_reason`.
Unknown action
keys or non-array actions use `invalid_actions`; duplicate normalized action IDs
use `duplicate_action`. Missing or unexpected supported effects use
`reconciliation_required` with exact sets. A mixed invalid batch cannot return
success for its valid prefix. Actual expected I/O errors retain `io_error` and
host interruption retains `interrupted`, with existing conservative publication
details. These are future transfer-operation reasons, not retroactive changes to
the established sequence-edit commands.

## Publication, public exposure and executable handoff

After text acquisition and review, the real writer captures and validates under
the existing exclusive project lock. It revalidates the complete proposal before
publication, persists a typed pending intent, publishes one complete TASKS
generation containing all membership and authorized checkbox/disposition edits,
finalizes retained operation/correction/decision state, and regenerates derived
views. This follows the current durable per-file replacement model, not
multi-file rollback. No intermediate detach/add generation is exposed as a
successful transfer. DONE is not a transfer, planning or reopening output.

Readers and unrelated mutations do not finish a pending intent. Only the exact
authorized retry or explicit `sync` may recover it by reproducing the original
semantic proposal from bound inputs. Receipt hashes alone cannot authorize extra
edits. Changed captured inputs fail conservatively without overwriting them.
After final state commits, a stale generated view is repaired by `sync`; a keyed
already-applied acknowledgement does not replay authoring. Abandoning an
unpublished preview does not cancel an already durable pending intent.

Public transfer grammar remains reserved for 25.05. The concrete request above
is the normative input model; it does not imply that a corresponding command or
import currently exists. Future flags/file/stdin adapters must preserve ordered
targets, explicit absence versus null, one position interpretation, exact
associated actions and reviewed source bindings. They must not overload `plan`,
silently resolve ambiguity by detaching first, or introduce compatibility aliases
as accidental grammar. Existing JSON-envelope, error-stream, safe human-text,
closed-pipe and bounded-input conventions remain applicable.

The new [sequence-transfer fixture corpus](../tests/fixtures/sequence_transfers/README.md)
contains independently authored accepted/refused requests and expected effects.
Its oracle reuses the established test-only graph vocabulary where appropriate;
it does not import a runtime transfer engine or replace production graph checks.
Fixture revisions, receipt ordinals and cycle counters are abstract witnesses,
never fabricated host timestamps, Git hashes or successful implementation
receipts. Test cases bind those identities to the rules above.

| Requirement | Executable witnesses and later owner |
| --- | --- |
| Move/reorder/attach/detach, aliases, ordered batches, omitted/empty inputs | Transfer fixture requests; 25.02 production adapters |
| Stale source/revision, proven exact retry, true no-op | Accepted/refused freshness witnesses; 25.02 capture/publication and 25.06 process tests |
| Unchanged groups/parents/raw links; closing gates; completed prefixes; units | Gate/graph witnesses; 25.03 real graph and correction integration |
| Selection, exact hold cancellation, unplanning/rejection and fresh planning | Companion-action witnesses; 25.04 shared planning/lifecycle integration |
| User commands, streams, packaged APIs and recovery at real write boundaries | 25.05–25.06; abstract fixture success does not qualify these surfaces |

The 25.01 checks establish a contract and executable examples only. They neither
close G25.1 nor claim that future transfer/public planning commands, platforms,
provider execution or example features have been implemented.
