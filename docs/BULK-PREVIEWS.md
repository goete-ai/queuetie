# Heterogeneous catalogue previews — 28.03

`Project.preview(request, snapshot=None)` returns a frozen `BulkPreview` from the
[supported Python API](PYTHON-API.md). It prepares one final catalogue from
different task values, planned creations, ordinary sequence changes and the
[native delivery proposal](MILESTONE-REORGANIZATION.md). It captures once, or uses
the supplied Snapshot after checking root and optional policy. It writes nothing,
reserves no candidate IDs or request/event keys, and never completes work.

This increment supplies validation and review. [28.04's publisher](BULK-PUBLICATION.md)
now supplies `Project.apply`, `BulkResult` and native exact retry/recovery. The
[version-1 contract](PYTHON-API-CONTRACT.md) owns the complete request vocabulary
and compatibility promises. Source/installed workflow qualification remains 28.05.

## A complete read-only example

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from queuetie.api import Project

with TemporaryDirectory() as folder:
    project = Project(Path(folder).resolve() / "tasks")
    project.command("initialize")
    project.command("add_task", {"ident": "01.01", "title": "Existing"})
    preview = project.preview({
        "schema_version": 1,
        "request_id": "review:parser",
        "operations": [
            {"kind": "create", "ref": "parser", "title": "Parse input",
             "requires": ["task:$emitter:completion"]},
            {"kind": "create", "ref": "emitter", "title": "Emit output"},
            {"kind": "edit", "target": "01.01", "changes": {"priority": 7}},
            {"kind": "sequence", "operation": "add", "id": "build",
             "fields": {"title": "Build", "items": ["$emitter", "$parser"]}}
        ]
    })
    assert preview.can_apply
    assert preview.created_ids == {"parser": "01.02", "emitter": "01.03"}
    assert project.capture().status("01.01").data["priority"] == 100
```

Use `preview.data["catalogue_diff"]`, `fields`, `dependencies`, `sequences`,
`milestones`, `reference_changes`, `references` and `releases` to inspect the
native before/after projection. `files` names the configured outputs it would
affect. `effects` explains dependency witnesses, selection, retained holds,
completed prefixes, acceptance records and the old/new claim graphs.

**Compact and detailed previews (46.01).** `project.preview(request)` is compact.
It reports every change, decision and required action, and the revision, but
leaves out explanations of what does not change:
- the full resulting catalogue (the `catalogue_diff` remains);
- the references of owners whose bindings don't change;
- the `effects.target_contexts` of tasks whose effective dependencies and gates
  don't change;
- the `effects.gate_effects` of unchanged gates.

`data["detail"]` is `"compact"`, and `data["omitted"]` names those omissions.
`project.preview(request, detail=True)` adds them back (`detail: "full"`):
`catalogue` contains the proposed Markdown, and every reference and context is
explained. Both forms carry the same revision. Neither is built when a reviewed
proposal is applied or recovered: those need only its decisions and revision.

On a copy of Plymux's tracker (1,435 tasks, 105 milestones, 13 releases), a
one-description edit took 47–64 s to preview and produced 38.8 MB before 46.01
(29 MB of reference expansions, 5.3 MB of catalogue, effects twice). The
compact preview took 15–19 s and produced 55 KB; applying it took 61 s rather
than 237 s. Timings were taken under host load. `delivery` includes exact obligation destinations, missing or
invalid withdrawals, ownership, conversion and acceptance-closure review.
Hypothetical correction effects are not durable lifecycle/planning events.

`BulkPreview` has the QueryResult fields plus `request_id`, `created_ids`,
`can_apply`, `required_actions`, `missing_actions`, `unexpected_actions` and
`effects`. All but `effects` also appear at the top level of `to_dict()`; since
46.01, `effects` appears there only within `data`. All nested values are detached on
access. The opaque 64-character revision binds canonical root, API/policy,
captured files/path/configuration/evidence, Git/day, normalized intent, candidate
allocation and final proposal. Explicit model validation additionally binds its
native authority observations, excluding transient invocation IDs and timings.

## Off-plan creation (46.02)

A create row can capture unplanned or rejected work, with the same fields and
rules as native `add --disposition`:

```json
{"kind": "create", "ref": "idea", "title": "Try a faster parser",
 "disposition": "unplanned", "reason": "Worth revisiting after 1.0."}
{"kind": "create", "ref": "dup", "title": "Parse faster", "disposition": "rejected",
 "reason": "Same as the idea above.", "resolution": "duplicate-of", "resolution_target": "$idea"}
```

**Fields and rules:**
- `disposition` is `planned` (the default), `unplanned` or `rejected`.
- `reason` is optional for unplanned work and required for rejected work.
- `resolution` is one of `wont-fix`, `infeasible`, `failed-attempt`,
  `duplicate-of` or `superseded-by`, for rejected work only.
  `resolution_target` (for `duplicate-of` and `superseded-by`) may name an
  existing task or `$ref` another create. `evidence_notes` and
  `evidence_message` are for `failed-attempt`.
- Off-plan work must not be a gate, join a milestone (`in_milestone` or a
  delivery body), join a sequence, or share a joint unit with planned work. Its
  description has the native capture size limit.
- A planned create with a reason or resolution is refused.
- Every violation is refused when the proposal is previewed, before anything
  is written.

**Publication:**
- The preview lists each off-plan create under `creations` (disposition,
  reason and resolution), and the field diff shows its `disposition`.
- One publication creates every item. Off-plan items appear in the catalogue
  only with their disposition and are never published as planned work, even
  after an interruption: recovery or `sync` finishes the whole proposal.
- Each off-plan item gets the same native `creation` planning event as `add`
  would record. Only the publication's identity differs: its operation ID is
  derived from the bulk transfer, and its time and HEAD are the transfer's.
- An exact retry of the request returns the original result without new
  events.
- Per-item retry keys (`request_id` of a keyed rejected `add`) don't apply,
  because the bulk request's own key covers the whole proposal.

## Release declarations and admission (48.04)

A `release` operation declares or edits one release, with the fields of the
native release editor:

```json
{"kind": "release", "operation": "add", "id": "r2",
 "fields": {"title": "Release 2", "description": "Group 05 work.",
            "commitments": [{"milestone": "m2"}], "gate": "$rgate", "convert_gate": true,
            "requires": ["milestone:m2:acceptance"], "start_requires": ["release:r1:acceptance"]}}
```

The fields are `title`, `description`, `commitments`, `gate`, `convert_gate`,
`requires`, `after`, `start_requires` and `start_after`. An `add` needs a title
and an unassociated gate with `convert_gate: true`. An `edit` changes only the
fields it names and cannot reassign the gate. `requires` and `after` replace
the release gate's own prerequisites, which a gate created by the same request
leaves to its release. Fields may name tasks created earlier in the request as
`$ref`, and commitments may name a milestone the request creates. Releases are
staged after milestones and validated with everything else in the final graph.

Milestones need no separate kind. The `delivery` operation's `milestones` map
already creates a milestone (title, items and gate) and edits its fields under
the ownership and obligation review. Milestone start barriers and the
project-wide ownership policy stay with `edit --milestone`.

A `delivery` may insert its targets into a sequence that the same request
`add`s: the `add` declares the initial items (for example only the closing
gate), and the transfer places its targets at `position`. Ordinary `sequence`
operations cannot change a delivery target's membership; the delivery records
where its targets go.

Together these admit an unplanned group as a new release in one request:
- `create` makes the milestone and release gates, with explicit `id`s;
- `edit` sets the members' parents;
- `sequence` adds the release's sequence, holding the milestone gate;
- the `delivery` promotes the members into it in order, owned by a new
  milestone that converts its gate;
- `release` declares the release.

Restoring a retired gate stays a separate `restore` before the request. See
[CLI scripting](CLI-SCRIPTING.md).

## Resolution and final validation

Resolve existing aliases against the captured catalogue, even when another edit
rebinds an alias in the same proposal. Newly declared aliases are usable only
after publication; use unique local `$ref` names for creates. Substitute local
references only in structured task positions, including forward task completion,
parent, sequence and delivery references. Prose, labels and raw model specs remain
literal. Each create owns its task's fields, including defaults. Two operations
cannot write the same resolved field; disjoint edits can compose. Sequence edits
and delivery transfers cannot both replace one container's items.

Exclude every explicit ID before allocating automatic candidates, then allocate
in create order using the native numeric reservation pool, including archived
identities, descendant prefixes and retained anchors. As specified by the frozen
bulk contract examples, automatic creates use the configured default group;
parentage is an independent relationship and does not select child-number
allocation. Use an explicit ID when a specific numeric hierarchy is wanted.
Repeated previews reserve nothing. Another creation changes fresh allocation and
its revision; an earlier Snapshot still produces its own captured proposal.

Task fields use native title/prose/metadata validation. Edit rows also accept
`add_labels`/`remove_labels` arrays, with the [shared label rules](LABELS.md).
Both address the logical labels field for duplicate-writer checks. Delta intent
stays separate from the final normalized before/after sets, and cannot mix with
replacement or overlap after normalization. Creates still use `labels`.
The combined final graph
uses the existing typed resolver and transfer graph/correction engine, including
whole units, unique ownership, scope/gates, sequence prefixes, optional policy,
current selection and retained acceptance. Valid edge reversals, ownership swaps,
unit edits or sequence changes do not need valid intermediate catalogues. A
single invalid row rejects the proposal as a structured ApiError; no successful
subset is reported. Input errors include operation/target or native graph
witnesses where applicable.

Only one `delivery` operation may compose the native exact `acknowledge_gates`,
`reopen`, `clear_selection` and `cancel_deferrals` sets and a reasoned planning
companion. The companion withdraws planned work to unplanned or rejected, or
promotes unplanned or rejected work to planned while placing it (48.03). It
follows the [native companion rules](MILESTONE-REORGANIZATION.md#explicit-companion-actions):
- every newly planned task is a transfer target with its actual `source`;
- a null `destination` gives group-only placement;
- a withdrawal detaches;
- off-plan-to-off-plan changes stay separate.

`edit` operations in the same request apply before the companion, so a
promoted task's parent and priority land in the same publication. Missing, extra or invalid consent yields `can_apply=False`
with exact diagnostics. Consent is never synthesized. Ordinary native edits may
change pending implicit gate scope but cannot authorize a completion correction,
selection clearing or hold cancellation. Without a delivery companion, explicitly
reopen/reconcile such work first. Gate acknowledgement is not acceptance.
Completion and unrelated planning/lifecycle operations remain separate commands.

## Bounds, model policy and verification

Input is an exact built-in JSON-shaped dictionary, detached before project work;
no conversion hooks, paths, callbacks, streams or editors are admitted. The budget
is 1,048,576 canonical UTF-8 JSON bytes, depth 32, 1–1000 operation/mutation rows
(including nested milestone/gate edits and withdrawal targets), and 10,000 task
reference occurrences. Explicit model specs retain their native 16,384 decoded
UTF-8 byte limit. Cycles, custom objects, nonfinite values, lone surrogates,
boolean priorities and unknown intent are refused. When decoding JSON yourself,
use strict duplicate-key rejection; a dictionary cannot retain duplicate keys.

Only explicit nonnull pairs use native `auto|required|skip` authoring validation,
after the complete structural graph has passed, and outside reader/writer locks.
Equal submitted pairs share one invocation's work; identical resubmissions still
validate. Skip and model-free/clear operations remain provider-free. Detached
reports describe validation, not model/task execution or stored approval. Native
configuration/trust/artifact checks run again before returning a validated preview;
changed authority is a `validation_changed` conflict. A later writer must validate
afresh and recheck reviewed inputs, rather than treating this preview as consent.

`test_bulk_preview.py` consumes relevant frozen request/reference cases against
actual native domain validation and covers mixed previews, aliases, final-only
validity, exact reconciliation, retained completion evidence, model policy,
custom paths/CRLF, read-only/no-op/pending behavior, and request bounds. At the
1000-create/10,000-reference boundary it counts one capture, two task parses
(source and final), one reservation scan and one rendering pass. Shared allocation,
batch authoring and transfer/milestone regression modules retain their ownership.
Follow [the testing scope policy](TESTING.md#choose-the-verification-scope).
Focused results establish no full-suite, installed-package, platform or release
acceptance. No new packaging check is required by this validation-only increment.
