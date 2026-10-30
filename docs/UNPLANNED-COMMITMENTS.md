# Explicit planned/unplanned commitment changes (26.02)

`disposition` changes an existing task's commitment, not its implementation
result. It exposes the shared planning proposal and recoverable writer; there
is no second state machine, direct metadata patch, or synthetic DONE entry.
`plan` remains a read-only forecast. Direct capture belongs to
[26.01](UNPLANNED-CAPTURE.md); [27.01](REJECTED-AUTHORING.md) adds public
rejection, while reconsideration of rejected identities remains 27.02. The package version remains 0.20.1.

## Withdrawal and fresh commitment

For an open group-only task with no affected selection, hold, gate, unit or
incoming commitment:

```sh
queuetie disposition 01.01 --to unplanned --reason "Keep this option in review"
queuetie status --disposition unplanned
queuetie disposition 01.01 --to planned --group-only --reason "Commit to delivery"
```

Withdrawal retains the stable ID, title, description, aliases, labels,
organizational parent, raw requested model pair and all prior notes and evidence.
It removes effective delivery obligations and excludes the item from
recommendation, selection, deferral and completion, including optional/fallback
paths. Review visibility is not a delivery promise.

Fresh planning requires an explicit location: `--group-only`, or
`--in-sequence NAME` with exactly one of `--at-start`, `--at-end`,
`--before-item ID`, `--after-item ID`. The sequence must already exist. An anchor
must be a retained destination member, not a joining target. IDs or exact aliases
resolve again at publication. A batch inserts its newly planned members as one
ordered block using the shared sequence-transfer membership algebra. It never
restores a remembered old position or transfers unchanged planned companions.
Use `move` for an already planned item's membership change. With required
milestone ownership, use [combined milestone reorganization](MILESTONE-REORGANIZATION.md)
with explicit fresh `planning` and `delivery.milestones` together; standalone
promotion cannot temporarily leave the task unowned.

```sh
queuetie disposition 01.01 --also 01.02 01.03 --to planned \
  --in-sequence delivery --before-item G01.1 \
  --reason "Commit this reviewed block" --dry-run
```

`--also` names every intended target, in order, and is repeatable. Duplicate IDs
or aliases resolving to the same identity are errors. Unit members and dependent
commitments are never silently added to the request. Both directions validate
the complete resulting dependency graph, effective group/sequence gate scope,
completed prefixes and joint units. A newly planned item cannot acquire an
unplanned or rejected prerequisite. `--include-optional` explicitly authorizes
fresh optional delivery under the existing policy; withdrawing it needs no
permission to execute it.

## Review and exact consent

A structurally valid preview can report `can_apply: false` and all missing
cleanup actions without changing any file. Supply exactly the named effects:

| Option | Meaning |
| --- | --- |
| `--clear-selection ID` | Clear that affected live selection, preserving selection history. |
| `--cancel-deferral ID` | Cancel that affected stored hold, including an expired record. |
| `--detach-from-sequence ID` | Withdraw that member from its captured sequence. |
| `--acknowledge-gate ID` | Accept the displayed changed effective gate obligation. |
| `--reopen ID` | Reopen that affected completed task/gate claim, preserving its successful cycle and journal. |

Each option accepts explicit IDs and can be repeated. Irrelevant extra actions,
partial units, unaddressed dependent commitments and inconsistent closed scopes
are refused; the options never override graph or evidence validation. There is
no force/cascade/blanket gate flag. Planning does not claim a successful
implementation, even when all gate obligations are withdrawn.

First inspect the request. After adding the required actions, preview that
**complete request again**. Apply the identical operands with the returned
`--expected-revision SHA256` and an optional `--request-id KEY`. A token from an
incomplete-consent preview does not authorize the amended request. Tokens bind
affected definitions, connected graph/scope, placement, policy and relevant
history. The locked proposal is recomputed before publication: unrelated prose
and notes can progress independently, but an affected change produces
`conflict` / `stale_revision` without overwriting it.

The JSON version-1 envelope includes old/new dispositions, placement, required,
missing and extra actions, detailed effects/impact, current selection, revision,
`changed`, `can_apply`, `already_applied`, `recovered`, and an event on real
publication. Previews expose the complete localized catalogue diff and proposed
output changes where applicable, but reserve no event identity. Human output
escapes authored terminal controls, including bidi formatting.

## Reasons, no-ops and retries

A real transition requires a nonblank reason, inline or through mutually
exclusive `--reason-file FILE`; `-` reads stdin. Both are limited to **16,384
UTF-8 bytes** before normalization. Input is captured once before locking;
regular-file, encoding, managed-output alias and configuration bindings are
revalidated. Missing files, special files, unsafe aliases, blank/NUL/invalid text
and oversized input are errors. No editor, provider discovery, model resolution,
command substitution or environment expansion is invoked.

A same-state request with no new reason, or the same normalized current reason,
is a read-only no-op. A different reason requires `--amend-reason` and an existing
recorded decision. Amendments append history, never rewrite earlier decisions.
A no-op does not reserve a retry key. Same-state placement is not a disguised move.

A successful keyed retry is read-only and returns the same operation identity
only while the canonical request and relevant live postconditions still match.
Keys are shared with notes and transfers. Reusing one for different operands,
crossing a later decision or completed/reopened cycle, or changing acknowledged
gate scope conflicts. Mixed batches retain the original joining subset for exact
replay; unrelated already-planned companions are not silently inserted. The
canonical absolute placement is retained in the existing event schema, rather
than storing a second public syntax or restoring an old membership.

Deferral remains a planned-work scheduling hold until explicit withdrawal.
Expiry never changes disposition. Re-entry creates no selection, hold or
completion; old expired or indefinite waits are not resurrected.

## Publication and recovery

The existing planning writer publishes a durable pending intent, one complete
TASKS generation, settled decision/correction state, then derived TODO. DONE is
never a publication target. This is recoverable multi-file publication, not an
assertion of filesystem-wide atomic rollback.

While an intent is pending, readers, previews and unrelated mutations refuse it.
Run the exact original command or `queuetie sync` to finish the accepted intent;
recovery reconstructs and validates the original semantic proposal. Exact
unkeyed pending requests are supported too. Conflicting captured definitions,
configuration, policy, state or journal are preserved and require inspection,
not overwrite. Repeated interruptions retain one decision and correction
identity. Once final state is durable, a keyed retry remains read-only; explicit
`sync` repairs an interrupted final TODO write without repeating the decision.

## Python API and qualification

```python
from queuetie import disposition_tasks

tracker, proposal = disposition_tasks(
    root, ["01.01", "01.02"], "unplanned",
    reason="Review the explicit batch", dry_run=True,
)
# Review proposal['missing_actions']; name only those approved effects.
# Capture the complete request again before applying its revision token.
```

The API accepts the equivalent placement switches, `actions` mapping
(`clear_selection`, `cancel_deferrals`, `detach`, `acknowledge_gates`, `reopen`),
reason input, amendment, request key, revision and optional-policy arguments.
The lower-level `transition_tasks` foundation remains available and preserves
its established request/event/recovery schema and `DispositionRevision` object.
Public planned/unplanned authoring refuses rejected sources; reconsideration is
not inferred from a placement or target value.

`test_unplanned_commitment_cli.py`, `test_unplanned_commitment_inputs.py`,
`test_unplanned_commitment_freshness.py`, `test_unplanned_commitment_recovery.py`
and `test_unplanned_commitment_integration.py` exercise real production paths.
They include both directions, exact consent, units, dependencies, closed gates,
reasons/streams, completions, expiry, mixed batches, static/dynamic completion,
revision and retry conflicts, competing real processes, every publication
boundary and abrupt process termination. One connected public workflow runs
through source, fresh/reused launchers and an isolated wheel built offline from
the sdist. Contract fixtures are not substituted for runtime execution.

Run focused coverage with:

```sh
python3 -B scripts/test.py --pattern 'test_unplanned_commitment*.py'
```

Then run the entire maintained suite. Native completion and actual execution
receipts live under `verification/task-26.02/`. Those historical records qualify
26.02 only. Later review, lifecycle and connected qualification are implemented by
26.03–26.05; [G26.1](UNPLANNED-ACCEPTANCE.md) binds acceptance of the entire sequence.
Rejection is qualified separately by [27.01](REJECTED-AUTHORING.md); public
reconsideration and unexecuted platform gates remain separate.
