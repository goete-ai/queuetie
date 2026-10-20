# Explicit rejection authoring (27.01)

Rejection records a decision **not to implement** a feature. It does not remove
its definition, defer implementation, or assert successful delivery. The public
`disposition` command now exposes the shared rejection transition, and `add`
can create an explicitly rejected feature. Stable IDs, descriptions, labels,
aliases, model requests, organizational parents and prior history are retained.
The existing version-1 JSON envelope is unchanged.

## Typed non-success resolutions (36.01)

Rejection can optionally record a resolution: `wont-fix`, `infeasible`,
`failed-attempt`, `duplicate-of` or `superseded-by`. This is decision data, not
a new task state. Every rejection still needs its own nonblank reason. `done`
continues to mean successful delivery; resolutions never add completion evidence,
DONE entries, gate membership or implementation recommendations.

```sh
queuetie disposition idea --to rejected --reason "The newer design covers this" \
  --resolution superseded-by --resolution-target replacement --dry-run
queuetie disposition idea --to rejected --reason "The newer design covers this" \
  --resolution superseded-by --resolution-target replacement
queuetie add --title "Retain the failed experiment" --disposition rejected \
  --reason "The approach failed its experiment" --resolution failed-attempt \
  --evidence-message "The prototype could not meet the measured requirement"
queuetie status --rejected --resolution failed-attempt
```

`duplicate-of` and `superseded-by` require `--resolution-target ID`, accepting a
live non-gate task or exact alias. Unknown/retired targets and self-links are
refused before publication. The decision stores the canonical ID, preserving
dotted IDs and retaining the link through title and alias edits. Other kinds
cannot have a target. A replacement may itself be rejected or later retired;
status/register JSON adds `resolution_target` with its current state/disposition
and a `warning` in those cases. Human output names that warning. These diagnostics
describe the inspected snapshot, without rewriting the original link or closing
any other item.

For `failed-attempt`, optional `--evidence-note NOTE_ID` (repeatable) cites
existing retained progress-note operation IDs, including notes on related tasks.
`--evidence-message TEXT` records supporting text without creating a note or
completion. Messages use the reason's 16,384-byte UTF-8 bound and trimming rules.
Unknown/duplicate note IDs, blank/invalid messages and evidence on other kinds
are refused. Trying again uses ordinary reconsideration; all earlier evidence
and resolutions stay in history.

Changing a resolution, target or evidence on an already rejected item requires
`--amend-resolution`. Changing its reason at the same time also requires
`--amend-reason`. A resolution amendment appends `kind: "resolution_amendment"`;
it never replaces the earlier decision. Omitting resolution options preserves
the current resolution on repeats and reason amendments. In a mixed transition
batch, already-rejected companions retain their own resolutions and reasons.
An explicit amendment applies to every named participant. Exact repeats write
nothing. Legacy rejections with no resolution remain valid and render unchanged.

```sh
queuetie disposition idea --to rejected --reason "The newer design covers this" \
  --resolution duplicate-of --resolution-target replacement --amend-resolution
```

The existing `--dry-run`, `--request-id`, `--expected-revision`, reconciliation
and recoverable-publication rules apply to typed decisions. Rejected `add` also
accepts a retry key and a review token from its preview. Its token binds the
catalogue generation, configuration, policy and retained state (including
allocation inputs); changed inputs require another preview. An exact keyed retry reuses the originally allocated
ID, even when `add` omitted the ID, and refuses changed inputs or later planning
decisions. A pending keyed creation can recover through that exact `add` request
or `sync`. Unkeyed creation retains its existing `sync` recovery path.

JSON adds `resolution` to an applicable `planning_decision`, rejected-register
`rejection`, and each typed `decision_history` row. The immutable planning event
adds a `resolutions` map keyed by canonical participant ID; the canonical request
adds `resolution` and, for explicit amendments, `amend_resolution: true`.
Resolution objects contain `kind`, `target` for links, and optional `evidence`
(`notes` and/or `message`) for failed attempts. Untyped events/requests keep their
original shape. `status ID --history` retains these objects across reconsideration,
editing, removal and restore. The register's optional `--resolution KIND` composes
with its other filters **before** sorting/paging; `rejected_count` still counts
all live rejections. The filter is invalid outside `status --rejected`.

The Python functions `disposition_tasks` and `operations.add_task` accept
`resolution`, `resolution_target`, `evidence_notes` and `evidence_message`;
`disposition_tasks` also accepts `amend_resolution=True`. `Tracker.rejected` and
`Project.capture().rejected` accept `resolution=KIND`. The supported
`queuetie.api.Project.command` facade forwards the same authoring arguments and
uses its normal captured revision protocol. For example:

```python
from queuetie.api import Project

project = Project(root)
project.command("disposition_tasks", {
    "targets": ["idea"], "disposition": "rejected", "reason": "Use the replacement",
    "resolution": "superseded-by", "resolution_target": "replacement",
})
rows = project.capture().rejected(resolution="superseded-by").data["items"]
```

`test_rejection_resolutions.py` covers all kinds through CLI and supported API,
refusals, evidence, amendments/retries/revisions, legacy records, register paging,
snapshot warnings and creation/transition/amendment recovery boundaries. These
focused checks do not establish full-suite, platform or release acceptance.

The [Group 36 acceptance review](RESOLUTIONS-CLAIMS-ACCEPTANCE.md) records current
typed-resolution and claim integration evidence, legacy compatibility and public
examples. Native gate completion remains separate from that review.

## Reject an existing planned or unplanned feature

For a live task with no affected delivery obligations:

```sh
queuetie disposition idea-alias --to rejected --reason "Not part of this product" --dry-run
queuetie disposition idea-alias --to rejected --reason "Not part of this product"
queuetie status idea-alias --history --json
queuetie status --disposition rejected --state pending --state done
```

A nonblank reason is required on **every** rejection request, including previews
and same-state repeats. Existing planned and unplanned features are supported;
already-rejected features support exact repeats and explicit reason amendments.
Unknown aliases, duplicate resolved identities and gate targets are refused.
There is no implicit rejection on completion, removal, timeout, note or edit.
`plan` remains a read-only forecast; `reject` is not a second command alias.

## Reconcile delivery commitments explicitly

Use `--also ID ...` for an explicitly ordered batch. Every joint-unit member and
retained planned dependant must be addressed; neither is silently added to the
batch. Raw dependency relationships may remain in off-plan records, but cannot
leave an incoming commitment from live planned work. Such a graph conflicts
with withdrawal and reports `unmet_prerequisites` / `incoming_commitment`.

A preview lists the exact required actions. As with ordinary commitment changes:

| Option | Explicit authorization |
| --- | --- |
| `--clear-selection ID` | Clear the affected current selection, retaining selection history. |
| `--cancel-deferral ID` | Cancel the affected stored hold, including an expired record. |
| `--detach-from-sequence ID` | Withdraw that member from its implementation sequence. |
| `--acknowledge-gate ID` | Acknowledge changed effective gate obligations. |
| `--reopen ID` | Reopen the named completed task/gate claim without deleting its successful cycle. |

Supply all required actions and no unrelated extras. Preview the **fully
consented** request again, then apply those same operands with its
`--expected-revision SHA256`. A token from an incomplete proposal does not
approve newly added effects. Optional `--request-id KEY` enables exact retries.
There is no force flag, inferred cascade, destination placement, automatic gate
completion or restoration of old selections/waits.

For example, after a preview shows a completed group-only task and its gate:

```sh
queuetie disposition 01.01 --to rejected --reason "No further implementation" \
  --reopen 01.01 G01.1 --acknowledge-gate G01.1 --dry-run
```

Gate and task success from earlier cycles remains in history and DONE. The new
rejection is a planning decision with `completion_evidence: false`, not a new
successful implementation. Reports separate current commitment from prior
execution evidence. Rejected items have no effective delivery/gate membership,
are not selectable or forecast candidates, and leave live unplanned review.
They remain inspectable in status and history until explicitly retired.

## Direct rejected creation

```sh
queuetie add --title "Retain a declined proposal" --disposition rejected \
  --description "Keep the complete proposal for reference." \
  --aliases declined-proposal --labels architecture \
  --reason "The proposed benefit does not justify its cost"
```

Explicit or automatically allocated task IDs, organizational parents, labels,
aliases, raw model requests and descriptions use the normal validated add path.
A rejected child or same-group feature does not reopen a closed acceptance gate.
Gates and implementation-sequence placement are incompatible with off-plan
creation. Missing/invalid reasons reserve no ID and write no partial task.
Ordinary creation still defaults to planned; unplanned capture remains optional-
reason intake. Explicit model authoring retains `auto|required|skip` validation;
rejection itself never resolves models or executes/discovers providers.

Rejected creation records one native creation event: `before: null`,
`after: "rejected"`, with the accepted reason and complete creation recipe.
Existing unplanned creation receipts remain compatible. The extension reuses
schema-2 creation recipes and the native planning state; it does not add a
parallel history or migrate existing records to invented rejection reasons.

## Reconsider a rejected feature

Reconsideration (27.02) is an explicit `disposition` request from a rejected
source; nothing else changes a rejection. Restore, reopen, notes, edits, `plan`,
`next` and inspection leave it rejected, and reconsideration never grants
provider trust or starts execution.

```sh
queuetie disposition idea --to unplanned --reason "Worth another look"
queuetie disposition idea --to planned --reason "Commit to it" --in-sequence work --at-end
queuetie status idea --history --json
```

- **To unplanned**: the feature returns to live review (`status --review`) with
  no delivery, gate or selection commitment and is not a forecast candidate.
- **To planned**: a fresh commitment. It requires `--group-only` or
  `--in-sequence NAME` with one explicit position, plus every ordinary
  dependency, joint-unit, gate and selection check and any required explicit
  consents. Earlier sequence positions, selections, holds and completion claims
  are never revived; a completed feature that was rejected with `--reopen`
  returns pending, and its earlier DONE records stay untouched.

Every reconsideration needs a nonblank reason. The earlier rejection event and its
reason remain in the planning history. Reports add a `reconsideration` list that
names, for each target, the prior rejection's operation ID, reason and time.
Exact repeats with the same `--request-id` return the recorded result; reusing a
request ID for a different request, retired targets, duplicate or unknown batch
members and stale `--expected-revision` tokens (changed targets, configuration or
source) are refused before anything is published. A `move` request can also
reconsider a rejected feature through its explicit `planning` companion while
placing it in a sequence.

## Inspect rejected decisions

`status --rejected` is a separate register of live rejected features (27.03),
paged 50 rows at a time. It is not unplanned review, pending implementation or
delivery, and rejected features never resurface in `plan` or `next`.

```sh
queuetie status --rejected
queuetie status --rejected --label architecture --search proposal --limit 20 --offset 20
queuetie status --rejected --id
queuetie status ID --history
```

Each row shows the current rejection reason and decision, how many times the
feature has been rejected, and every earlier retained decision (creation,
rejections, reconsiderations and reason amendments), oldest first. JSON rows add
`rejection` (`reason`, `operation_id`, `recorded_at`, `times_rejected`) and
`decision_history`; the data adds `inventory_scope: "live-rejected"` and
`rejected_count` (all live rejected features before filters). The usual
`--search`, `--label`, `--parent`, `--group`, `--model-provider`, `--has-model`,
`--no-model`, priority, `--sort`, `--limit` and `--offset` filters compose, and
`--id` prints only the displayed IDs (an empty page prints nothing). Human output
escapes control and bidirectional characters; JSON keeps reasons exact.

Archived rejected features are not merged into the register: inspect them with
`status --disposition rejected --state removed`; restoring one returns it to the
register with its history intact. Reading the register writes nothing and loads
no provider.

## Edits, archives, comparisons and recovery

A rejection is a retained planning decision, never completion evidence (27.04).

- **Edits and notes keep it.** Title, description, labels, parent, priority and
  model edits, mixed batch edits and progress notes leave the disposition, the
  decision and its reason exactly as recorded. `edit` cannot change a
  disposition; use `disposition` for that.
- **Removal and restore keep it.** `remove` archives the definition together with
  the rejection current at that moment, so each archive records its own reason
  even after later amendments. `restore` brings the same identity back as
  rejected. It never plans the item or places it under a gate that was closed
  meanwhile, and it keeps file modes and CRLF line endings. The archived ID and
  aliases stay reserved: they cannot be reused by `add` or recommitted until the
  item is restored.
- **Earlier success is kept, not reversed.** Rejecting completed work requires an
  explicit `--reopen`. The original DONE entry, completion cycle and model metadata
  are kept, and the reopen correction is linked to the decision. `done`, `select`
  and `defer` refuse a rejected item, and reopening an earlier cycle cannot
  silently plan it. Reconsider explicitly instead.
- **Comparisons and snapshots.** `compare` reports a disposition change in
  `disposition_changes` with both completion states, separately from
  `definition_changes` (prose) and `state_changes` (completion). A held `Tracker`
  snapshot or archived status keeps the rejection it captured, even after a later
  reconsideration. A complete custom-path clone carries its decisions with it.
  Adopting a catalogue alone keeps the `rejected` field but has no decision
  history: the reason is null, the rejection count is 0, and nothing is invented.
- **Validation and recovery.** `check` refuses a catalogue disposition that
  disagrees with the latest retained decision, a missing or noncontiguous
  history, and archived definitions that differ from their decisions.
  Interrupted remove/restore publication recovers the same rejection through
  `sync` or the exact retry. A decision rewritten while recovery is pending, or a
  concurrent reconsideration, amendment, edit or restore, is refused without
  publishing anything. This uses the existing durability model; there is no
  multi-file transaction.

`tests/test_rejected_lifecycle.py` and `test_rejected_lifecycle_recovery.py`
cover these paths.

## Bounded reasons, files and explicit editors

Choose exactly one of `--reason TEXT`, `--reason-file FILE` or
`--reason-editor`. File `-` means stdin. Reasons are limited to **16,384 UTF-8
bytes before trimming**. Leading/trailing whitespace is normalized; internal
Unicode and CRLF text remains exact. Blank/whitespace-only, NUL, surrogate or
invalid UTF-8 text is refused. Files are captured once before locking; special
files, unsafe managed-output aliases and changed configuration bindings are
refused without overwriting authoritative inputs. Human output escapes control
characters; JSON retains the actual authored text.

Rejected creation descriptions have a separate **1,048,576-byte UTF-8 limit**,
including file, stdin and description-editor acquisition. A description does not
substitute for a reason. Existing ordinary editing limits are not broadened by
this task.

```sh
queuetie disposition idea-alias --to rejected --reason-file decision.txt
queuetie disposition idea-alias --to rejected --reason-editor
queuetie add --title "Declined idea" --disposition rejected --reason-editor
```

`--reason-editor` must be explicitly selected; absence of a reason never launches
an editor. It requires `VISUAL` or `EDITOR`, parsed into an argv without a shell.
The empty private draft does not recycle prior rejection or completion prose.
Its directory is mode 0700 and draft/diagnostic files are mode 0600. The editor
runs **outside** the tracker writer lock. Unlike immediately captured reason
files, a reason-editor draft binds the **entire managed project generation**,
configuration, policy, Git head and current date. Any intervening tracker change,
even an unrelated note, requires review and retry (`conflict` /
`stale_reason_draft`). The concurrent change is preserved.

`--reason-editor` cannot be combined with `--dry-run`, another reason source,
sequence-container authoring, a non-rejected destination, or the description
`--editor` in the same command. To edit the description, use `--editor` with a
separately supplied rejection reason. A cancelled, failed, unsafe, oversized,
invalid or stale reason draft is retained, with its path in the structured error;
no completion is fabricated. Successful publication removes its draft. Piped
JSON errors remain one envelope; editor diagnostics use a separate retained file.

## Idempotence, amendments and publication

A same-state repeat with the same normalized reason is read-only. A different
reason requires `--amend-reason`; it appends a `reason_amendment` decision rather
than rewriting earlier rationale. A progress note is not an amendment. In a mixed
batch, unchanged already-rejected companions retain their own earlier reasons.

```sh
queuetie disposition declined-proposal --to rejected \
  --amend-reason --reason "A revised explanation of the same decision"
```

Retry keys are shared with other native operations. The exact keyed request
replays one operation identity only while its request and relevant postconditions
still agree; a later amendment or conflicting key cannot reuse older authority.
Expected revisions refuse affected changes while preserving unrelated edits.
Editor drafts apply the deliberately stricter whole-generation rule above.

The shared writer publishes durable intent, one validated catalogue generation,
settled decision/correction state, and derived views. DONE is not a write target.
Interrupted publication is recoverable, not a claim of filesystem-wide atomic
rollback. Existing-item rejection can recover through its exact original
command or `sync`; direct creation recovers through `sync`. Changed recovery
inputs or semantic mismatches between recipe/event/catalogue are refused, even
when an intent hash is recomputed. Repeated recovery and killed writers preserve
the original event and prior completion evidence. Once final state is durable,
`sync` repairs an interrupted view without duplicating a decision.

## Python API, qualification and scope

```python
from queuetie import disposition_tasks
from queuetie.operations import add_task

tracker, proposal = disposition_tasks(
    root, ["idea-alias"], "rejected", reason="Not part of this product", dry_run=True
)
created = add_task(root, title="Declined proposal", disposition="rejected",
                   reason="No implementation commitment")
```

The APIs accept `reason_file` and the same bounds/validation; no editor is invoked
by API calls. `tests/test_rejected_authoring.py`, `test_rejected_inputs.py`,
`test_rejected_recovery.py` and `test_rejected_integration.py` cover refusal and
success paths, real editors/concurrent writers, interruption at publication
boundaries, and source/fresh-reused-launcher/offline-sdist-built-wheel workflows.
The connected workflow keeps real subprocess receipts; run it independently:

```sh
python3 -B scripts/verify_rejected_authoring.py --guarded --output /tmp/qt-rejection
python3 -B scripts/test.py --pattern 'test_rejected*.py'
```

Task 27.01 does **not** close G27.1. Public reconsideration of rejected items is
27.02; dedicated decision-register work and broader lifecycle/combined acceptance
remain later sequence-27 tasks. Lower-level foundation transitions are not
advertised as that public workflow. Platform/release gates and package version
remain unchanged. Exact execution evidence is under `verification/task-27.01/`.
