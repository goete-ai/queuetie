# Correction, restoration, and history

Queuetie has four distinct lifecycle verbs. `done` records completion and checks
an existing definition. `reopen` returns completed work to pending. `remove`
retires a definition without claiming it is done. `restore` returns that same
archived identity to the catalogue. None executes the work or certifies tests.

## Inspect impact and explicitly reopen

```bash
queuetie status 01.01 --impact
queuetie reopen 01.01 --reason "Regression found" --dry-run
# Supply the exact affected IDs reported by the preview, when there are any:
queuetie reopen 01.01 --reason "Regression found" --also 01.02 G01.1
queuetie status 01.01 --history
```

A nonempty `--reason` is required. The root must be a live completed task.
`--also ID ...` explicitly consents to reopening every affected completed claim;
missing, unrelated, duplicate, and root-self decisions are refused. There is no
cascade flag and no silent expansion. `status --impact` is read-only. It reports
one deterministic shortest relationship path per affected item, distinguishing
direct and transitive impact, and separately lists downstream pending items.

Impact traverses the planner's real graph: explicit `requires`, durable `after`,
sequence edges, automatic group implementation gates and final-gate relations.
Completed optional branches are included even when absent from the normal plan.
Joint members inherit each other's external unit prerequisites; their internal
`requires` edges do not force already completed co-members to reopen, because
ordinary `done` permits those members to be completed separately. Paths label the
member supplying an inherited requirement. Prose links never create dependencies.
Pending intermediate nodes can transmit impact, but their checkboxes do not change.

Reopening an optional root requires `--include-optional`. Explicitly naming an
affected optional dependent in `--also` is already a decision to reopen it; it
cannot be hidden to preserve an inconsistent completion claim. No item is selected
automatically, unrelated active selections and all deferrals remain unchanged,
and historical selections remain in order. A stale current selection directly
naming a reopened item is cleared rather than reactivated.

All requested checkbox changes are prepared together, preserving every other
catalogue byte, including CRLF, descriptions and metadata. DONE is not written.
The correction event records the reason, affected IDs, operation identity, UTC
time, captured Git identity (or no Git), and positions in completion history.
The next `done` creates a fresh cycle even with the same message or `--no-message`.

An exact repeated `reopen` is a no-op while its entire recorded target set remains
pending and no target has completed again. A changed rationale/target set, an
unknown/removed item, an ordinary already-pending item, or a retry across a later
completion is an error. A new completion followed by reopening is a new operation,
not a retry, even with the same reason. A manually rechecked box after explicit
reopening does not make older evidence current: normal `check` warns, strict
checking rejects it, and `done` cannot treat the old payload as a new retry.

## Restore the original identity

```bash
queuetie remove 01.04
queuetie restore 01.04 --dry-run
queuetie restore 01.04 --reason "Retired the wrong item"
```

Restore accepts one retired ID and an optional rationale. It recovers the exact
archived anchor, title, description, metadata and historical checkbox state at
the retained retirement marker. It does not create a new task using an old number.
The marker must be unique and unchanged; missing, duplicated or edited markers
and conflicting live definitions are refused, not overwritten or relocated.

Dependencies, gates, unit membership and sequences are validated before any write.
Restore archived prerequisites before their dependants. A previously completed
item cannot be restored as done over an unmet prerequisite; a returned pending
item cannot silently inherit a group gate that passed while it was absent.
Reopen affected gates or finish/restore prerequisites first. Restoration also
refuses newly introduced unmet unit prerequisites on another completed member.
It does not weaken edges or silently reopen other work to make a restoration fit.

Selection and deferral history remains accessible, but obsolete active selections
and deferrals are not revived. Removed sequence membership stays removed; explicitly
use `edit --sequence NAME --items ...` to place the restored task when appropriate.
Optional identities can be restored without opting into planning or selecting them.
Typed references in the restored definition follow containers renamed natively
after the removal, listed under `reference_mapping` (44.15). A reference whose
old name now belongs to another container is refused with `reused_reference`.
See [container renames](CONTAINER-RENAMES.md).
DONE is unchanged, including the restored task's original completion cycles.

A matching retry of the most recent restore is a no-op, including after later
field edits: it never replaces the updated definition with the older archive.
A different rationale or a later lifecycle transition is not that same retry.
Never-removed and unknown IDs fail instead of acting as an alternative `add`.
Repeated remove/restore cycles retain every archived definition in event history.

## Preview and recovery

`--dry-run` validates without writing files, creating locks, or recovering an
interrupted request. A reopen preview with missing decisions succeeds as an
inspection, reports `can_apply: false`, and lists the missing/unexpected decisions.
Invalid IDs, reasons, graphs or restore markers still fail. A successful preview
has no persisted operation ID and is not a reservation: application revalidates.

Reopen and restore share the existing exclusive writer lock and durable per-file
publication primitives. Publication is:

1. State schema 5 or later with a pending correction receipt, before/after identities,
   unchanged-input hashes, configured paths, event metadata and localized edits.
   An intent digest binds all receipt fields, including the rationale.
2. The validated TASKS generation.
3. Final state with the event retained and the pending receipt cleared.
4. Derived TODO, only when its bytes actually change.

Only `sync` or the exact original command finishes a pending correction. Reads,
previews and unrelated writes report the pending operation without repairing it.
Recovery accepts only the recorded before/after catalogue, checks all unchanged
journal/config/policy/TODO inputs and pre-operation state semantics, reconstructs
the original generation, and revalidates the actual correction and edits. It does
not trust a hash alone to authorize arbitrary catalogue changes. A second
interruption follows the same rules. If the initial receipt was never published,
no request was committed; retry the original operation. After final state succeeds,
a failed TODO write is repaired by `sync` or the matching retry.

These are cooperating-process, local-POSIX guarantees, not database-wide atomicity
or protection from an editor racing the last compare/replace. Preserve a trusted
copy before broad curation; conflicting edits are retained for explicit repair.

## Inspect retained history

```bash
queuetie status 01.01 --history
queuetie status 01.01 --history --json
```

History and context/impact modes are mutually exclusive and require a task ID,
not a sequence. Ordinary status remains concise. History is available for live,
completed and removed identities, without upgrading data or changing mtimes.
It returns `history` events for `done`, `reopen`, `remove` and `restore`, with
messages/omission markers, reasons, operation/cycle IDs, timestamps and provenance.
`live` and current `complete` are distinct from `archived_complete` for removed items.

Events follow the journal's recorded completion order, interleaved at the completion
positions captured by correction events; same-second timestamps cannot reorder
operations. Legacy records with missing times, commits or IDs remain unknown.
Existing removal archives without event IDs are labeled `source: archive`, never
assigned invented historical UUIDs. `journal_context` retains the exact surrounding
section text after managed records are excluded, so handwritten notes remain
inspectable. That context can also contain headings and provenance lines; queuetie
does not infer which lines were handwritten or make unrecorded test claims.

Malformed managed history or lifecycle records fail visibly; they are not omitted
from a deceptively successful view. Completion messages are caller-authored evidence,
not an assurance that queuetie ran the named checks.

## Native model requests (13.04)

An unchanged `model_override` belongs to the definition, not to execution evidence.
Completion and reopening preserve it; removal archives the exact task block and
restoration reuses that block without provider approval. Archives without the field
stay absent. Invalid stored metadata still fails structural checks.

Post-removal recovery reconstructs the original catalogue from the archived blocks
and checks the receipt's before hash, rather than trusting only the retirement-marker
catalogue. An altered request conflicts without writes. Journal notes and cycle
identities are retained; no model is claimed to have run because a pair was stored.
See [native model lifecycle and recovery](MODEL-LIFECYCLE.md) for the qualified
snapshot carriers, byte-preservation guarantees and tests.


## Unplanned definitions and sealed removal inputs (26.04)

[Unplanned lifecycle preservation](UNPLANNED-LIFECYCLE.md) qualifies ordinary
editing, notes, execution-history correction, retirement/restoration, snapshots,
clones and adoption without changing disposition or inventing historical facts.
Unplanned restoration under a closed group gate creates no delivery obligation;
explicit planning still requires a fresh destination and any necessary consent.

New removal receipts additionally bind all retained state (including planning
reasons and notes), configured paths and unchanged managed inputs, including
optional views. Recovery first reconstructs the exact archived catalogue, then
checks those bindings before any write. Valid but changed provenance conflicts
instead of being adopted by recovery. An intent digest binds the receipt itself.
Legacy exact three-field removal receipts remain readable with their original
before/after and archive guarantees; missing identities cannot be inferred.
These digests are consistency guards, not authenticity signatures.

## Native model requests are definitions, not execution evidence

Completion/reopening, removal and unchanged restoration retain the exact native
`{provider, spec}` pair, including Unicode, CRLF and trailing whitespace. They do
not validate that pair against a present-day provider. An unavailable, disabled,
untrusted or now-rejecting plugin cannot prevent a structurally valid historical
request from being restored. Malformed native metadata remains an error.

Derived descriptions, status and host provenance are transient. Explicit archive
resolution/checking describes today's local interpretation of the archived raw
request, not the validator or model used for past work. DONE and completion
records cannot be populated with invented execution evidence from a valid result.
The executor owns actual provider/model/settings/results and explicit substitutions.

[Lifecycle qualification](MODEL-LIFECYCLE.md) covers snapshots, previews,
comparisons, coherent publication and recovery; [stale-publication checks](MODEL-STALE-PUBLICATION.md)
bind explicit authoring validation to the accepted generation without workers
under writer locks. [The user example](NATIVE-MODELS.md#lifecycle-and-executor-hand-off)
runs a real lifecycle round trip, and [the crosswalk](MODEL-COVERAGE.md) names the
continued regression owners. This does not add task execution or relax existing
completion, joint-unit or correction requirements.
