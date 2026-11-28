# Combined milestone reorganization — 31.06

One native proposal can assign existing work to several milestones, transfer
ownership, associate gates, convert legacy scope and edit gate prerequisites.
The transfer engine validates the complete final graph and publishes one
catalogue generation with explicitly approved planning/lifecycle corrections.
Task identities, block order, titles, descriptions, labels, model requests and
completion evidence remain intact. Milestone titles/contracts can be explicitly
edited; the ordinary task fields are outside this operation.

Use the existing bounded JSON input to `move`. The shared callable is
`queuetie.milestone_reorganization.reorganize_milestones`; both use the same
transfer writer, lock, receipts, retry keys and recovery. Group 28 can consume
this domain operation without another migration planner.

## Review and apply

Suppose milestone `red`, at `G42.1`, owns `01.01` and `01.02`; `blue`, at
`G43.1`, owns `02.01`. A consuming release gate `G44.1` requires `G42.1`.
All are pending, unsequenced, and have no other prerequisites. This request moves
`01.02` to blue and keeps its acceptance in that release:

```json
{
  "targets": [],
  "source": {},
  "destination": null,
  "position": null,
  "reason": "Transfer storage ownership and retain release acceptance.",
  "request_id": "delivery:storage-transfer",
  "delivery": {
    "milestones": {
      "red": {"items": ["01.01"]},
      "blue": {"items": ["01.02", "02.01"]}
    },
    "gates": {"G44.1": {"requires": ["G42.1", "G43.1"]}},
    "obligations": [
      {"gate": "G42.1", "prerequisite": "01.02", "destination": {"milestone": "blue"}}
    ]
  },
  "actions": {
    "acknowledge_gates": ["G42.1", "G43.1", "G44.1"]
  }
}
```

Save the request as `proposal.json`, then inspect the complete preview:

```sh
queuetie move --request-file proposal.json --dry-run --json
queuetie move --request-file proposal.json --expected-revision SHA256 --json
queuetie check --generated --strict-evidence
```

Replace `SHA256` with the preview's `revision`. Missing or excess decisions produce
`can_apply: false`; application refuses without publication. Review the reported
requirements, amend the exact request, and preview again before applying its new
revision. Supplying acknowledgements from a different project generation is not
approval of this proposal. A preview reserves no event identity or retry key.

The preview includes:
- membership and ownership changes, and explicit and effective edges;
- the old and new acceptance closure and explicit prerequisites of every gate
  that changes, or that the proposal or an explicit replacement names;
- the order of every sequence that changes, or whose acceptance a kept
  prerequisite names;
- cancelled holds;
- `unchanged` counts of the gates, sequences and holds left out;
- the active selection, affected completed claims, and exact catalogue changes.

Unchanged entries are implied by the captured generation that the preview's
revision binds. An incomplete obligation decision still exposes the proposed catalogue;
it does not allocate hypothetical native child events.

## Impact summary

Every reorganization preview (a request with `delivery`) also carries a compact
`summary` (41.01), so a large migration can be reviewed at a glance. It restates
the full preview; it adds no validation and changes nothing about what a
preview permits or refuses:

| Field | Content | Agrees with |
| --- | --- | --- |
| `planning_changes` | Each task whose planning disposition changes, such as a promotion to `planned` (01.19) | `planning_changes` |
| `sequence_changes` | Each target whose sequence changes, before and after (`null` when unsequenced) | `memberships` |
| `ownership_changes` | Each task whose milestone ownership changes, before and after | `delivery.ownership` |
| `gate_obligations` | For each gate, prerequisites its acceptance scope gains and loses | `delivery.acceptance_closure` |
| `newly_blocked`, `newly_unblocked` | Pending planned work whose blockers appear or disappear in the proposed generation | Both generations' prerequisites |
| `reopened` | Work the required corrections reopen | `required_actions.reopen` |
| `active_task` | The selected task, whether it stays selected or must be cleared, whether it is blocked before and after, and its new blockers | `current_selection` |
| `forecast` | The next 25 recommended tasks before and after, with entering, leaving and moved tasks | `plan` on the current and proposed generations |
| `can_apply` | Whether the request can be applied as written | `can_apply` |

The "after" forecast comes from the proposed generation; nothing is published.
If a forecast cannot be computed (for example, required ownership is violated by
an invalid proposal), its side is `null` with the reason in `unavailable`.

Print just the summary while reviewing:

```sh
queuetie move --request-file proposal.json --dry-run --summary
```

`--summary` requires `--dry-run`. JSON previews (`--json`) and the Python API
(`reorganize_milestones(..., dry_run=True)` or
`Project.command("move_tasks", dict(request=...), dry_run=True)`) always include
`summary`. Applying with the preview's `revision` is unchanged, and the summary is
never stored in the transfer event or receipt.

The same complete JSON-shaped request works through Python:

```python
from queuetie.milestone_reorganization import reorganize_milestones

tracker, preview = reorganize_milestones(root, request, dry_run=True)
tracker, result = reorganize_milestones(
    root, request, expected_revision=preview["revision"]
)
```

`request_file=` also accepts UTF-8 files or the string `-` for stdin. The existing
move boundary enforces 1 MiB and depth 32, rejects duplicate/unknown fields and
managed output files as inputs, resolves aliases, and reads input before locking.
Inline move flags cannot mix with a request file. No editor, provider or model
execution is involved.

## Exact declarations and obligations

The optional `delivery` object extends the existing transfer request. Ordinary
sequence-only requests keep their existing semantics. A delivery request uses
empty `targets`/`source` and null destination/position to preserve sequence order,
or supplies the normal exact source assertions, targets and destination to
compose an explicit sequence transfer. Whole joint units and closing-gate
constraints still apply.

| Field | Meaning |
| --- | --- |
| `milestones` | Map of milestone ID to changed `items`, `gate`, `title`, or `description`. Omitted fields retain their current values. A new milestone requires `title`, `items`, and an existing `gate`. |
| `gates` | Map of existing gate ID/alias or typed acceptance boundary to complete replacement `requires` and/or `after` lists. [Typed references](ENTITY-PREREQUISITES.md) preserve boundary intent and resolve proposed milestone bindings in the final graph. |
| `convert_gates` | Exact list of legacy gates newly acquiring milestone associations. No implicit conversion. Existing scoped gates must retain one explicit association; simultaneous gate reassignment is allowed. |
| `obligations` | Exact decisions for removed gate obligations, including lost transitive requirements and implementation membership. Each pair of `gate` and `prerequisite` occurs once. |

Multiple membership edits can swap pending owners under required ownership without
passing through an invalid duplicate or unowned state. New scopes can be added in
the same proposal. Members remain unordered; member permutations are no-ops.
Every scope contains complete live joint units, including completed partners.
Existing milestone identities cannot be deleted or silently converted back to
legacy gates by this operation. Ownership policy remains its explicit separate
configuration operation; an already adopted policy is enforced on the final graph.

Each obligation decision has exactly one of these forms:

- `destination: {"milestone": "name"}` names the final owner of an ordinary task
  and its acceptance gate. The old owner need not depend on the new owner, but
  consuming gates must still reach that destination acceptance boundary unless
  their own lost scope is explicitly withdrawn. Merely owning the task does not
  cover a release's acceptance requirement. Retaining a raw task prerequisite
  proves completion but does not replace its owner's acceptance; the same rule
  applies when converting an implicit legacy scope.
- `destination: {"gate": "Gxx.n"}` transfers a removed gate obligation to a
  concrete acceptance boundary that retains its implementation obligations.
  The consuming closure must reach that boundary; the consumer can itself be
  the destination boundary.
- `withdrawal: {"reason": "nonblank rationale", "commitment": false}` explicitly
  withdraws that gate's acceptance obligation. It never changes implementation
  disposition. Planned ordinary work must retain a named milestone owner.
- `withdrawal: {"reason": "nonblank rationale", "commitment": true}` requires
  the task's explicit planning withdrawal in the same proposal. Membership and
  dependent commitments must be reconciled; an edge removal cannot unplan work.

The preview distinguishes missing, unexpected and invalid obligation decisions.
It also shows automatic final-group-gate edges deliberately replaced by explicit
`requires` or `after`. Those authored replacements need no duplicate obligation
decision. Conversion analyzes remaining legacy gates and downstream consumers:
new implicit final-gate edges are visible and require acknowledgement as well.
Unrelated groups and actual sequence ordering retain their meaning.

[31.04 release declarations and coverage](DELIVERY-REPORTS.md) use this same gate
acceptance closure. Reorganization preview includes affected release coverage;
changing a referenced scope also revises the affected release's acceptance context.
Release declarations themselves use explicit add/edit operations.

## Explicit companion actions

`actions` retains the native exact-set contract: `acknowledge_gates`, `reopen`,
`clear_selection`, and `cancel_deferrals`. Acknowledgement approves changed scope;
it does not accept a gate or replace reopening a completed claim. Reopening needs
a nonblank root `reason`, or the planning companion's reason when no root reason
is supplied. Impact follows both old and new graphs through pending intermediates.

A `planning` companion can withdraw explicitly named planned tasks to `unplanned`
or `rejected`, with its own nonblank reason. Native incoming-commitment and whole
unit checks apply. Sequenced withdrawals must name their actual transfer sources
and detach; held withdrawals require exact cancellation consent. Renewed and
expired holds keep their retained history.

A companion may also explicitly promote unplanned or rejected tasks to `planned`
while the same proposal places them (01.19). This is the atomic route under
required ownership: separate promotion would leave an unowned commitment, and
separate membership would admit an off-plan member. Every newly planned task
must appear in `targets` with its actual `source`. A named `destination` and
`position` place it in that sequence; a null `destination` chooses fresh
group-only placement. Supply its owner in `delivery.milestones`, the exact gate
acknowledgements reported by preview, and a nonblank `planning.reason`. The
final graph still enforces required ownership, whole units, prerequisites,
active selection and affected acceptance; prior decisions and identity remain.

Supported companion transitions are exactly:

| Source | Companion | Meaning |
| --- | --- | --- |
| `planned` | `unplanned` or `rejected` | Withdrawal, as above |
| `unplanned` | `planned` | Promotion with fresh placement |
| `rejected` | `planned` | Reconsideration under the [rejection rules](REJECTED-AUTHORING.md#reconsider-a-rejected-feature): explicit, with a reason, keeping the earlier rejection in history and reviving no old position, selection or hold |

Any other change, such as `unplanned` to `rejected`, is refused with
`incompatible_actions` before publication. Use `disposition` for it.

The preview's `summary` lists `planning_changes` and `sequence_changes` beside
ownership and gate obligations. In `status ID --history`, the promoted task's
planning entry carries a `publication` link naming the transfer and the task's
sequence and milestone changes. An exact retry returns the recorded result;
an interrupted publication recovers through `sync`. Receipts written by the
unreleased b5fce74 build use the same shape and remain valid. For example, with
an existing empty milestone `next` at `G43.1`:

```json
{
  "targets": ["02.01"], "source": {"02.01": null},
  "destination": null, "position": null,
  "request_id": "delivery:plan-idea",
  "planning": {"targets": ["02.01"], "disposition": "planned",
               "reason": "Schedule this useful reviewed subset."},
  "delivery": {"milestones": {"next": {"items": ["02.01"]}}},
  "actions": {"acknowledge_gates": ["G43.1"]}
}
```

Review actual acknowledgements; this example assumes no additional affected
consumer. New milestone creation may be combined with the same explicit
promotion and gate conversion. Off-plan-to-off-plan reconsideration, reason
amendment, completion, retirement and restoration remain separate operations.
A [bulk proposal](BULK-PREVIEWS.md) (`Project.apply`, `queuetie apply`) admits
the same companions in its one `delivery` operation (48.03). One request can
then promote tasks, place and own them, and also edit their parents,
priorities or other fields in `edit` operations.

Association of completed historical implementation never reopens that
implementation or fabricates acceptance. Changing a completed gate's scope or
converting a completed legacy gate requires explicit reopening of that gate and
affected consumers. Prior snapshots, messages and actual completion cycles stay
in the native journal. Old unknown provenance stays unknown. New acceptance is
a later, separate `done` with its own evidence.

## Freshness, publication and recovery

Delivery review conservatively binds the complete current task/edge/milestone
definitions and relevant execution/evidence history. Changes between capture and
the writer lock refuse with `stale_revision`. An immediate request still captures
and revalidates under that lock. Exact keyed retries reuse the retained event;
later delivery generations invalidate older affected retry claims. A valid no-op
does not lock for writing, upgrade state, append history, or repair views.

New delivery events extend native `sequence_transfers` with version-3 composition
evidence, which contains:
- the reviewed declarations and obligations;
- the version-2 delivery record, which keeps only changed closures,
  prerequisites, order and holds (43.02);
- cycle context and postconditions only for the tasks the operation can change:
  its targets, planning targets and action subjects. Obligation endpoints and
  milestone members never change completion or eligibility themselves.

Events written before 43.02 keep version-2 compositions with complete version-1
records, which still validate, inspect and retry. Their pending receipts recover
as version 1, exactly as they were written.
Native planning and lifecycle child events retain their existing identity,
rationale, provenance and association rules. There is no separate migration or
acceptance store. Existing schema-9 state is reused; older schemas are upgraded
only by an actual transfer, never by reading or previewing it.

The version-2 `pending_transfer` receipt permits localized insertion of new
milestone definitions. Publication order remains durable intent, one TASKS
replacement, settled state, and generated views. DONE is preserved. This is the
existing per-file atomicity guarantee. Managed readers see the complete result
or diagnose interrupted publication; raw filesystem readers have no multi-file
atomicity guarantee.

An exact retry or `queuetie sync` reconstructs the captured before catalogue,
recomputes all semantics and reuses recorded native child identities before
finishing. Changed input files, different requests, stale pending review tokens
and forged re-signed edits are refused. After settled state, exact retry does not
repair stale generated views: use `sync`. Old ordinary/compound receipts retain
their original schemas, signatures and recovery behavior.

Focused checks are `test_milestone_reorganization.py` and
`test_milestone_reorganization_publication.py`, plus affected transfer/planning,
milestone and CLI regressions. Follow [the testing scope policy](TESTING.md).
These source checks do not establish installed-package, platform, full-suite or
release acceptance; 31.05/G31.1 retain broader qualification.
