# Shared planning transitions — task 24.03

The Python API `queuetie.disposition_operations.transition_tasks` changes the
planning disposition of an explicit set of existing tasks. It uses the same pure
proposal for preview, application and recovery. It preserves task IDs, aliases,
prose, model overrides, notes and all prior successful completion evidence.
Managing disposition does not discover, load or execute providers.

## Available API

```python
from queuetie.disposition_operations import DispositionRevision, transition_tasks
from queuetie.tracker import Tracker

# Existing incomplete task, with no gates, sequence, selection or stored wait.
tracker, preview = transition_tasks(
    root, ["01.01"], "unplanned", reason="Review before committing", dry_run=True,
)
assert preview["can_apply"]
tracker, result = transition_tasks(
    root, ["01.01"], "unplanned", reason="Review before committing",
    request_id="review:01.01-v1",
)
assert result["completion_evidence"] is False

# Fresh commitment explicitly chooses current group membership.
tracker, result = transition_tasks(
    root, ["01.01"], "planned", reason="Commit after review",
    placement={"01.01": "group-only"},
)
```

`targets` is an ordered list/tuple of task IDs or aliases. The API canonicalizes
aliases before detecting duplicates. Gate objects and retired identities cannot
be targets. Every distinct-state change requires text with a nonblank trimmed
reason. Internal whitespace, line endings, punctuation and Unicode composition
remain unchanged; NUL and lone surrogates are invalid.

The destination is exactly `planned`, `unplanned` or `rejected`. All six changes
between distinct states are supported. Earlier reasons are retained when a
rejection is reconsidered or an item returns to delivery. Every live member of a
joint unit must participate when any member changes disposition.

## Reconcile the complete proposal

The API accepts `actions`, a mapping whose keys are listed below. Values are exact
ID lists. Missing valid actions produce `can_apply: false` in preview and prevent
application. Irrelevant, duplicate, unknown and incomplete requests cannot publish
a successful subset.

| Action key | Effect |
| --- | --- |
| `clear_selection` | Clear the named withdrawing selection, or another selection invalidated by the explicit reopen. |
| `cancel_deferrals` | Cancel each named current hold, including expired date/commit holds; retain the original record and renewals in history. |
| `detach` | Remove each named withdrawing member from its captured sequence position. |
| `acknowledge_gates` | Acknowledge each changed group/sequence delivery scope; never complete the gate. |
| `reopen` | Clear exactly the affected completed checkboxes through a retained ordinary lifecycle correction event. |

For example, a selected sequence member with a group gate may need:

```python
tracker, preview = transition_tasks(
    root, ["01.01"], "rejected", reason="Outside the accepted product scope",
    dry_run=True,
)
required = preview["required_actions"]  # Review exact targets and captured impact.
tracker, result = transition_tasks(
    root, ["01.01"], "rejected", reason="Outside the accepted product scope",
    actions=required,
)
```

Reviewing `impact`, `changes`, `sequences` and `catalogue_diff` gives the before and
after values. The example uses the inspected required set; callers should retain
an explicit review decision when there are completed claims or affected scope.
A preview writes no lockfile, state, generated view or persistent event identity.
It is not a reservation. Use a revision when applying a reviewed proposal after
other work may have changed:

```python
captured = Tracker(root)
revision = DispositionRevision.capture(
    captured, ["01.01"], "unplanned", reason="Review scope", actions=actions,
)
tracker, result = transition_tasks(
    root, ["01.01"], "unplanned", reason="Review scope", actions=actions,
    expected_revision=revision,
)
```

The revision binds the request, affected definitions, relationships, membership,
selection, holds and completion/decision context. Independent prose edits and
notes outside that affected meaning can proceed. Alias rebinding, changed affected
inputs and changed graph impact require a fresh review.

Incoming planned `requires` and durable `after` dependents must be explicitly
withdrawn in the same batch, or their relationships deliberately edited first.
Withdrawing a prerequisite never satisfies it. Raw outgoing links on off-plan
items remain stored and dormant. Fresh planning validates their reactivation,
including cycles, optional-policy restrictions and completed claims.

Completed impact is computed across both the old and proposed graph. Removing a
sequence edge cannot hide a previously completed gate or successor. The proposal
reopens every explicitly acknowledged affected successful claim together, keeps
its earlier completion cycle and journal text, and records the correction's actual
identity. Withdrawing the last member leaves a pending gate pending.

## Fresh placement and retries

A real off-plan to planned transition requires one placement for every newly
planned member: `"group-only"` or `{"sequence": "delivery", "position": 0}`.
Positions are zero-based positions in the **final combined sequence**. Existing
members retain their relative order; inserted members retain explicit target
order. Group-only uses the task's unchanged numeric group. Fresh optional delivery
requires `include_optional=True`. Re-entry never revives old selection, holds or
sequence positions. Generic moves of already planned members belong to sequence 25.

A same-state request without a new reason is a true no-op. The same normalized
latest reason is also a no-op. Different rationale requires `amend_reason=True`
and an existing decision; it appends a reason amendment without rewriting the
prior event. Legacy planned items have no invented reason to amend.

Optional `request_id` uses the note-key alphabet
`[A-Za-z0-9][A-Za-z0-9._:-]*` and is unique across planning decisions and notes.
An exact retry returns the retained event only while its current decision and
relevant completion, lifecycle, selection, hold and membership postconditions
remain valid. Later reconsideration or completion/reopen cycles cause conflict.
An all-no-op request does not create or reserve a key. Unkeyed retries cannot
repeat cleanup actions that have become irrelevant.

## Storage and recovery

Schema 8 adds exactly `planning_events` and `pending_planning` to the schema-7
fields. TASKS metadata remains the only current-disposition authority. Events
capture historical old/new values, ordered targets, reasons, named effects,
placement, actual Git/UTC provenance, and retained completion-cycle identities.
Unknown Git HEAD or legacy cycle identity is null, never manufactured.

The writer first persists a typed pending intent, publishes one complete TASKS
generation, finalizes decision/correction state, then regenerates views. The
existing per-file compare-and-swap and durable replacement rules apply. This is
not multi-file rollback. DONE is not a publication target for either the decision
or its associated reopen correction.

While a planning intent is pending, unrelated operations, reads and previews
refuse to treat it as an ordinary coherent tracker. Only the exact original
request or `queuetie sync` may finish it. Recovery revalidates receipt structure,
paths and raw generations, reconstructs the source, then reproduces the complete
semantic proposal and event. Recomputed hashes alone cannot authorize other edits.
Changed captured inputs fail conservatively and preserve the receipt for repair.

If final state committed and only generated-view publication was interrupted, an
exact keyed retry remains a read-only acknowledgement of that decision. Run
`queuetie sync` to repair the stale view; it does not repeat planning effects.

## History and boundaries

`status ID --history --json` now includes detached `planning_history` and
`planning_decision` values. Existing completion, lifecycle and progress-note
history retains its established representation. Planning event order is durable
append order; events carry `completion_evidence: false`.

Schemas 2–7 remain readable without automatic upgrade, including the captured
off-plan definitions introduced in 24.02. Task 24.04 excludes those identities
from implementation while preserving their captured axes. The transition API requires
coherent history even before the upgrade, and refuses to fabricate decisions for
manually authored off-plan metadata. Schema-8 live/archive definitions must agree
with their recorded planning chains. Parsing a standalone raw block still does
not assert a planning decision was executed.

This increment exposes the foundation API for existing identities. Task 26.01
now implements [direct unplanned capture](UNPLANNED-CAPTURE.md) through the
common planning state and publication protocol. Public `disposition` CLI
commands for existing planned/unplanned identities are implemented by
[26.02](UNPLANNED-COMMITMENTS.md). Rejected-source reconsideration and direct
rejected creation remain in sequence 27. Task 24.04 implements
[recommendation exclusion and effective gate scope](PLANNING-SCHEDULING.md).
Task 24.05 adds [comprehensive inspections](PLANNING-INSPECTIONS.md): counts,
review/rejection inventories, filters and captured historical state. The existing `plan` command keeps its
advisory meaning.

The maintained full suite includes transition contract adapters, file publication
faults, stale/retry tests and a source/installed-wheel scenario. Actual execution
receipts for this change are retained under `verification/task-24.03/`.
