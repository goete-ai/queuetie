# Planning disposition storage and decision history — contract 24.01

**Native runtime metadata storage (24.02) and shared transition/history publication
(24.03) are implemented.** See [the transition guide](PLANNING-TRANSITIONS.md)
for concrete API and receipt shapes. Schema 8 adds planning decisions and typed
pending intents; earlier schemas remain readable without upgrade or fabricated
decisions. Task 24.04 applies [planned-only scheduling](PLANNING-SCHEDULING.md)
to every supported state schema while preserving legacy captured axes. The
transition API refuses unrecorded off-plan input. Schema-8 trackers enforce
decision/current consistency. Task 24.05 supplies
[comprehensive inspections](PLANNING-INSPECTIONS.md), including captured history;
public planning commands retain their later task ownership. See [FORMAT](FORMAT.md).

## One current authority

The authoritative task metadata gains one optional field:

```markdown
- [ ] **01.01 — Review an idea**

<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null, "disposition": "unplanned"} -->
```

Only the exact lowercase strings `planned`, `unplanned`, `rejected` are valid.
Absence and explicit `planned` are semantically equal. Writers omit the field
for planned tasks and store the other values explicitly. Read-only inspection
never rewrites an explicit default or upgrades a file. Canonical serialization
is a rule for authored edits, not permission to rewrite unrelated spans.
`null`, booleans, numbers, arrays, objects, case variants, whitespace variants,
unknown values and duplicate JSON keys fail. The lookalikes `planning_state` and
`planning_disposition` are reserved-invalid, including alone; they cannot supply
a second authority or silently override `disposition`.

TASKS owns the *current value*. No state-file current-disposition map, auxiliary
review/rejected catalogue, synthetic checkbox or generated view owns it. Event
before/after values are historical assertions checked against that authority,
never a fallback that changes the meaning of malformed or edited TASKS data.
Descriptions, aliases, parents, units, labels and `model_override` stay separate.
Ordinary operations do not load providers merely because those fields exist.

The value participates in semantic comparison, definition/revision identity,
proposals and snapshots. Missing versus explicit planned is not a semantic
change; planned versus unplanned is, even with identical prose and checkbox.
Archival blocks, snapshot carriers and restored definitions retain their captured
value. A historical record without the field means planned *as of that capture*,
not whatever the current live item says. A removed record can be inspected without
acquiring live eligibility. Preserve IDs, raw specification text, source spans,
CRLF, Unicode and file modes using the existing localized editing machinery.

## State schema and evidence authority (24.03)

Reserve state schema **8** for the existing schema-7 fields plus exactly
`planning_events` (ordered array) and `pending_planning` (null or the typed pending
publication receipt). Old schemas remain readable and continue to mean no
recorded planning decisions. Do not upgrade on read, ordinary planned creation,
or a no-op. A new planning event/receipt requires the new schema; preserved notes,
completions, lifecycle and deferral events must not be regenerated.

A production planning event has these conceptual fields. 24.03 owns the concrete
receipt implementation using existing snapshot/lifecycle primitives; the
contract's fixture world is deliberately **not** that state-file serialization.

| Field | Required meaning |
| --- | --- |
| `operation` | `planning`; never `done`. |
| `kind` | `creation`, `transition`, or `reason_amendment`. |
| `operation_id`, `request_id` | Real host operation identity; optional caller retry key. A key is never a task ID or inferred timestamp. |
| `recorded_at`, `head` | Actual UTC recording time and actual Git identity, or null HEAD without Git. Never invent missing provenance. |
| `targets`, `changes` | Ordered canonical target IDs and per-item before/after disposition; before is null only on creation. Distinguish unchanged participants in a mixed batch. |
| `reason` | Normalized decision text; null allowed only for optional creation rationale. Every distinct-state change and every rejection requires nonblank text. |
| `actions` | Exact named selection-clear, hold-cancel, detach, gate-scope and reopen effects, with captured before/after data. |
| `placement` | Explicit new delivery placement, not a recipe to restore it automatically later. |
| `cycle_context` | Actual retained/current completion-cycle identities and affected correction associations, not new successful completion records. |
| `source_context` | Captured input/revision identities sufficient to bind the decision to its validated proposal and support freshness checks. |
| `completion_evidence` | Always false. |

These field meanings are fixed; choosing localized-receipt details does not
license a second current-state authority or fictitious evidence. A production
adapter must expose actual identities, not substitute the fixture's `ordinal`,
`cycle` or `r1` tokens. Event ordering follows durable append order, not timestamp
sorting. Rejection reasons remain after reconsideration, amendments, archives,
restores and further cycles. Current reason is the latest applicable recorded
decision, with provenance; absence on legacy planned records stays unknown.

Parsing a standalone raw task block is not the same as accepting a coherent live
tracker. A raw unplanned/rejected block can be parsed/captured by 24.02, but a
managed live tracker requires the corresponding creation/transition history.
Malformed/missing rejection reasons, noncontiguous chains or disagreement between
the latest recorded after-value and current authoritative metadata are invalid
data. Do not invent events to bless a hand-edited value. Preserve the conflicting
inputs and require deliberate repair/import reconciliation. Historical imports
with unknown provenance must be labeled honestly rather than promoted to newly
executed decisions. A legacy planned record without events remains valid.

## Retry and consistency boundaries

Same-state equality includes current disposition and the relevant latest decision;
it cannot erase an earlier reason. Equivalent normalized reason uses the same
surrounding-whitespace policy as lifecycle reasons. Changed rationale is an
explicit amendment, not a destructive replacement.

For a request carrying `--request-id`, reuse the note key alphabet
`[A-Za-z0-9][A-Za-z0-9._:-]*` and project-wide uniqueness. Bind the key to the exact
canonical target order, target disposition, reason, named actions and placement.
An exact retry returns the original receipt without duplicating the event only
while it is still the latest applicable planning decision and its relevant
postconditions/cycle context remain valid. Later reconsideration, an intervening
completion/reopen cycle, changed addressed selection/hold/membership or changed
request content makes it a conflict; never replay the old action over newer work.
Unrelated notes/prose edits are not authorization to change a decision, nor do they
by themselves require replaying an already applied effect. Keys remain reserved.

Unkeyed all-same-state calls with no new effects are no-ops. An unkeyed request
that still names now-irrelevant cleanup actions fails rather than treating those
actions as a general repair command. Multi-effect interrupted operations use their
pending receipt and exact original invocation, or explicit `sync`; a fresh call
never finishes somebody else's pending operation. Reentry is a new commitment,
not a replay of an older selection or completion receipt.

## Proposal publication, previews and recovery

Capture reason/file/stdin input before the writer lock. Under that lock recapture
and validate the complete affected metadata, sequence, lifecycle, optional policy,
selection, holds and decision history. Revalidate affected identities and graph
freshness immediately before publication. Do not needlessly reject independent
edits that can be recaptured without altering the reviewed affected meaning.
A stale addressed source binding/definition or incomplete action set publishes
nothing. Unknown/retired/duplicate targets and invalid mixed units fail before
any successful subset is exposed.

Reuse the existing durable per-file lifecycle model: first persist a typed pending
planning intent binding before/after inputs and all authorized changes; publish
one complete TASKS generation for metadata, membership and checkbox corrections;
finalize retained decision/correction state; then regenerate derived views.
No per-target loop may publish partial success. Reopen/selection/deferral effects
must be recorded by their shared primitives in that same coordinated proposal,
not by executing independent nested CLI commands.

The receipt must bind paths, localized edits, raw input hashes and the state
semantics needed to reconstruct and revalidate the intended operation. Hash
agreement alone is not permission to perform arbitrary source edits. Existing
pending-operation guards apply to reads, previews and unrelated mutations.
After interruption, only the exact request or `sync` may complete the recorded
before/after generation; conflicts retain evidence for manual repair. Stale
view-only output can be regenerated without replaying authoring over later edits.
DONE is not a publication target for a planning decision or its reopen correction.

A preview is not a reservation and has no persistent event ID/time. Valid but
incomplete reconciliation may use the existing lifecycle-style preview envelope
with `can_apply: false` and exact missing/unexpected sets. Real application fails
with `conflict`/`reconciliation_required`; malformed requests/identities still
fail in preview. The abstract fixture oracle tests acceptance/refusal, not that
CLI preview transport distinction. A valid complete dry-run writes no files,
mtimes, locks, receipt or schema upgrade and runs no providers or workers.

These are cooperating-process local-POSIX guarantees. They do not add database
transactions, rollback of already replaced files, protection against arbitrary
external editors racing the last comparison, network-filesystem guarantees, or
execution of task descriptions. 24.03/24.06 and the later public workflow gates
must supply real fault, stale-source, barrier, recovery and installed-use evidence.
The current contract fixtures cannot substitute for those executions.
