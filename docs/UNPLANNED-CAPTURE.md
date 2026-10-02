# Unplanned capture (26.01)

Use `add --disposition unplanned` to retain an idea for review without creating
a delivery commitment. The new identity is unplanned from its first published
definition. It has a normal title, description, aliases, labels, parent, optional
raw model request and subsequent progress notes. Its checkbox remains pending;
its disposition is separate from completion, deferral and retirement.

```sh
queuetie add --title "Explore import alternatives" --disposition unplanned \
  --aliases import-idea --labels research \
  --description "Compare formats before committing to implementation."
queuetie add --parent import-idea --title "Investigate a format" \
  --disposition unplanned --reason "Retain this option for review"
queuetie status --disposition unplanned
queuetie edit import-idea --description-file research.md
queuetie note import-idea --message "Collected examples for review."
```

## Creation and scope

Omitted disposition and explicit `--disposition planned` preserve ordinary
planned creation, including allocation, optional policy and existing gate checks.
They do not upgrade state or create a planning decision. Explicit unplanned
capture supports an ordinary numbered ID, automatic allocation, `--group`,
`--parent`, aliases, raw dependencies and the usual descriptive fields.

A numeric group or organizational parent does not commit the captured work.
Unplanned capture can therefore occur beneath an already completed parent or in
a numeric group whose gate is closed. The gate's effective obligations and
completion history remain unchanged. Capture does not reopen or complete any
task, clear another selection, fabricate success, or create an indefinite hold.

Gate objects remain planned. Sequence containers do not accept disposition or
capture-reason flags. Unplanned capture rejects `--in-sequence`; explicit
implementation-sequence placement requires planned work and its ordinary
validation. A joint-unit name can associate unplanned items, but a unit cannot
mix planning dispositions. An invalid proposal publishes no successful subset
and does not consume an automatically proposed ID.

Unplanned identities never enter `plan`, ready-unit lists, strict `next`, deferred
fallback, or selection/completion, including optional-policy overrides. Review
visibility comes from the existing overview, generated **Unplanned review**
section and `status --disposition unplanned`. With no authorized planned work,
`next --id` and `plan --id` retain their narrow `no_task` result; that token does
not assert that all retained ideas were implemented.

## Reasons, descriptions and input boundaries

An unplanned creation reason is optional. Supply `--reason TEXT` or mutually
exclusive `--reason-file FILE`; the exact string `-` reads stdin. An explicitly
provided blank reason is invalid. Leading and trailing whitespace is trimmed;
internal characters remain unchanged. Reasons belong to the initial planning
decision, while later notes remain separate progress observations.

Default or explicit planned creation rejects capture-reason options. This keeps
the existing planned path unchanged and prevents rationale from being silently
discarded or turned into new planning history. Existing `edit` changes descriptive
fields and preserves the recorded disposition/reason; it does not accept
`--disposition` as a way to change a commitment.

| Input for unplanned capture | Maximum decoded UTF-8 size |
| --- | ---: |
| Description, including inline API text, file, stdin or editor result | 1,048,576 bytes |
| Optional reason, before surrounding-whitespace trimming | 16,384 bytes |
| Explicit model specification | Existing 16,384-byte model-input limit |

Description-file edits to existing unplanned work use the same description
bound, and the final current target is checked again before publication. These
bounds do not rewrite or truncate stored descriptions. Ordinary planned
authoring retains its existing input behavior.

At most one of the description, reason and model specification sources may use
stdin. Contradictory options are refused before input acquisition, editor launch
or provider interpretation. File input is captured before the writer lock and
its configuration/output bindings are revalidated. File sources must be regular
files; nonblocking reads prevent a FIFO replacement from hanging the operation.
An editor result must be a regular non-symlink file. Oversized or invalid editor
results retain the private draft and report its path. No editor launches unless
explicitly requested, and dry-run cannot launch one.

## Raw model requests and provider policy

Disposition-only capture and edits retaining an existing model request do not
load providers. An explicitly supplied provider/specification pair continues to
honor the existing [model authoring validation policy](MODEL-VALIDATION.md),
including project defaults and `auto`, `required`, and `skip`.

```sh
queuetie add --title "Review an execution option" --disposition unplanned \
  --model-provider not-installed --model-spec "Keep this exact request" \
  --model-validation skip
```

`skip` stores a structurally valid raw request without provider interpretation.
`auto` can report an unavailable provider as unvalidated and accept capture;
`required` refuses an unavailable/invalid request before publication. Unplanned
capture does not silently weaken an explicitly selected validation policy.

## Python API and previews

```python
from queuetie.operations import add_task, edit_task

proposal = add_task(root, title="Retain an option", disposition="unplanned",
                    reason="Review later", aliases=["option"], dry_run=True)
print(proposal.preview)

created = add_task(root, title="Retain an option", disposition="unplanned",
                   reason_file="decision.md", aliases=["option"])
ident = created.added_task
edit_task(root, ident, changes={"description": "Updated research notes."})
```

For this intake workflow the API accepts `disposition='planned'|'unplanned'`
(and [27.01](REJECTED-AUTHORING.md) adds `'rejected'`), optional `reason` or
`reason_file`, and the existing creation options. The model pair is structurally
checked; interpretation requires the existing explicit validator hook. Results
are normal task snapshots with `added_task`; successful capture exposes its real
creation decision through ordinary task/history inspection.

A dry-run validates the same definition and graph, reports the candidate ID,
changed files, disposition and optional rationale, and sets
`completion_evidence: false`. It allocates no durable identity, event ID, timestamp,
state upgrade, lock or file. Creation provenance fields in the preview are null.
Applying a later request recaptures inputs and validates them again.

## Native event and recovery

TASKS metadata remains the sole current-disposition authority. The common
planning state records one `operation: "planning"`, `kind: "creation"` event with
`before: null`, `after: "unplanned"`, actual host UUID/time/HEAD, optional reason,
empty prior cycle/selection/hold context and `completion_evidence: false`.
An absent Git HEAD remains null. Prior events and DONE bytes are preserved.

The first real capture upgrades an older state to schema 8, or preserves a newer
state schema. A native creation intent is the discriminated
`pending_planning.schema: 2` form of the common planning publication protocol.
It retains the existing receipt fields plus a strictly validated `creation`
recipe, also bound in the event's `source_context.creation`. The original
schema-1 transition intents and older event records remain readable.

Publication persists the pending intent, one complete TASKS generation, final
decision state and derived views. Only the one pending new identity can be absent
from the before-catalogue; that exception does not apply to retained events or
other referenced identities. Recovery reconstructs the captured before-input,
replays canonical localized add semantics and compares the complete generation,
edits and event. Receipt hashes alone cannot authorize arbitrary source changes.

After an interrupted capture, inspect the reported candidate and run `queuetie
sync`. Pending reads and unrelated writes retain the ordinary recovery guard.
Conflicting source, configuration, policy or evidence remains available for
repair. Once the final state is durable, `sync` repairs stale generated views
without adding another creation event. A repeated completed `add` using the same
explicit ID remains a duplicate; another automatic add is a new request.

## Adoption and later workflows

Existing `init` adoption preserves a complete captured catalogue, state and
journal. Read-only `compare` preserves the incoming catalogue's captured
disposition. Legacy missing-field records still mean planned, and old storage
captures retain honestly unknown decision provenance. Schema-8 off-plan metadata
without matching planning history is refused; adoption cannot invent an event
to bless a hand-edited disposition. This task adds no general merge/import verb.

Public planned/unplanned transitions for existing items are implemented by
[26.02](UNPLANNED-COMMITMENTS.md). Live review is implemented by
[26.03](UNPLANNED-REVIEW.md). Lifecycle preservation and integrated qualification
are implemented by [26.04](UNPLANNED-LIFECYCLE.md) and
[26.05](UNPLANNED-QUALIFICATION.md), with [G26.1 acceptance](UNPLANNED-ACCEPTANCE.md).
Direct rejected creation and rejection are supplied by [27.01](REJECTED-AUTHORING.md);
public reconsideration remains 27.02. The existing advisory
`plan` command keeps its forecasting meaning.

The task's complete regression, source/fresh-reused-launcher/offline-wheel
workflow, recovery cases, native completion and preservation records are retained
under `verification/task-26.01/`. The final archive report binds that evidence to
the exact downloadable source/tests ZIP.
