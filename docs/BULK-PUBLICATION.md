# Apply heterogeneous proposals — 28.04

`Project.apply(request, expected_revision=preview.revision)` publishes the
combined catalogue inspected by [Project.preview](BULK-PREVIEWS.md). It returns a
frozen `BulkResult` from [queuetie.api](PYTHON-API.md), using the same native
writer lock, transfer intent, planning/correction children and journal as the
CLI. One invalid member, missing decision or stale review prevents the entire
new publication. Completion remains a separate explicit operation.

From the CLI, `queuetie apply --request-file FILE` runs the same proposal:
`--dry-run` is `Project.preview` and applying is `Project.apply` (48.02). Both
accept, as `expected_revision`, either the preview's proposal revision or a
whole-generation revision (`Snapshot.revision`, `Project.probe()`, `queuetie
revision`). The second binds the inputs only, so a script can apply without a
preview. A concurrent change still makes it stale, and consequences still need
consent in the request's `actions`. See [CLI scripting](CLI-SCRIPTING.md).

`release` operations (48.04) publish in the same generation as the rest of the
request. Their fields are those of `change_release`, including `version` (47.08;
`""` clears it).
- **Retained receipts:** a settled receipt counts them with the other operation
  kinds, and they keep `schema_version` 1.
- **Recovery:** an interrupted request keeps its full text, so only a version
  that knows `release` operations can recover it. Recovery also stages any
  sequence the request adds before its delivery fills it.
- **Admitting a group:** see
  [admitting a group as a release](BULK-PREVIEWS.md#release-declarations-and-admission-4804).

A leading `rename` operation (47.09) renames releases, milestones and sequences
in the same generation, as `queuetie rename` does.
- **Staging:** later operations address the new names. The preview adds
  `renames`, `rewritten_references` and `history_event`.
- **Receipt:** the catalogue edit spans everything the request changed. Recovery
  (including `sync` after an interruption) reproduces it and records the one
  `renamed` event. A renamed sequence's epoch follows the native rule.
- **Refusals:** the same as for native renames, including `completed_claims` with
  `reopen_required`, `recycled_identity` and `duplicate_identity`. A rename after
  another operation, a second rename and a rename beside a `delivery` are
  `unsupported_combination`. A rename that a roadmap filter names is
  `configuration_rewrite`.
- **Retry:** an exact retry by `request_id` is `already_applied`.

Leading `reorder` operations (47.06) follow any rename, and the preview lists
each resolved order under `reorders`. They share the rename's single-span
receipt edit and its `delivery` limit, and add no scope-history event.

## A complete mixed script

This disposable example creates work, edits an existing value, changes execution
order and enlarges milestone ownership together. Its gate acknowledgement is an
explicit decision for this known example; review the actual required actions and
obligation destinations before authorizing a different proposal.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from queuetie.api import Project

with TemporaryDirectory() as folder:
    project = Project(Path(folder).resolve() / "tasks")
    project.command("initialize")
    project.command("add_task", {"ident": "01.01", "title": "Existing"})
    project.command("add_task", {"ident": "G42.1", "title": "Accept parser"})
    project.command("change_milestone", {
        "operation": "add", "ident": "parser", "title": "Parser",
        "items": ["01.01"], "gate": "G42.1", "convert_gate": True
    })
    request = {
        "schema_version": 1, "request_id": "script:parser-v1",
        "operations": [
            {"kind": "create", "ref": "new", "title": "Parse input",
             "requires": ["task:01.01:completion"]},
            {"kind": "edit", "target": "01.01", "changes": {"priority": 7}},
            {"kind": "sequence", "operation": "add", "id": "build",
             "fields": {"title": "Build", "items": ["01.01", "$new", "G42.1"]}},
            {"kind": "delivery", "request": {
                "targets": [], "source": {}, "destination": None, "position": None,
                "reason": "Include the new parser in this delivery.",
                "delivery": {"milestones": {"parser": {"items": ["01.01", "$new"]}}},
                "actions": {"acknowledge_gates": ["G42.1"]}
            }}
        ]
    }
    preview = project.preview(request)
    assert preview.can_apply
    assert preview.required_actions["acknowledge_gates"] == ["G42.1"]
    result = project.apply(request, expected_revision=preview.revision)
    assert result.created_ids == {"new": "01.02"}
    assert result.changed and result.publication == "complete"
    retry = project.apply(request, expected_revision=preview.revision)
    assert retry.already_applied and not retry.changed
    assert retry.data["operation_id"] == result.data["operation_id"]
    assert project.capture().check(generated=True, strict_evidence=True).data["result"] == "ok"
    assert not project.capture().status("G42.1").data["complete"]
```

## Freshness and exact identity

Every fresh apply requires the opaque preview revision, or a whole-generation
revision of the same inputs (48.02). Apply captures and builds
the final proposal, validates explicit model pairs outside locks, then obtains the
native writer lock and rebuilds from current inputs without running providers.
It compares managed bytes/path bindings, configuration, optional policy, Git/day,
allocation, normalized intent and the complete graph/acceptance decisions before
recording intent. A competing CLI or Python edit wins normally; the stale bulk
request returns a conflict and preserves that edit.

The outer request key belongs to the native project namespace shared with notes,
planning and transfers. Different intent under that key is `request_id_conflict`.
JSON object ordering, original aliases versus their captured canonical IDs and
exact consent-set ordering normalize to the same intent. Other ordered lists,
values, reasons and model policy remain significant. Aliases and allocation are
retained from the original generation, including aliases rebound by the proposal.

Settled exact retry is checked before an obsolete review token. It reuses the
original allocation and operation/child identities without provider execution,
field replacement, view repair or another event. Version 1 conservatively binds
the complete catalogue and native claim/eligibility/sequence history, so an edit
outside the addressed items can also cause `stale_retry`. Notes and derived-view
changes can advance independently. Native recorded sequence epochs and operation
history detect recorded round trips; byte-identical edits without retained native
history remain unobservable. Never infer a past apply from matching values.
Preview of a settled exact request returns its retained allocation and a detached
`already_applied=True` acknowledgement with no proposed file changes.
A fresh true no-op reserves no key, creates no writer lock, upgrades no state,
repairs no view and reports `already_applied=False`, `publication="not-started"`.

`BulkResult` adds `request_id` and detached `created_ids` to OperationResult.
Its data includes submitted operations, stable `operation_id` and reviewed
revision, `recovered`, `stale_views`, and the publication/recovery fields. No raw
receipt or live tracker is a supported result. Nested data is copied on access.
An exact retry with stale derived files reports `publication="authoritative"`,
`recovery="sync"` and their paths, while leaving every file untouched.

## Publication and recovery boundaries

An actual bulk change lazily uses schema-9 state, appends one native
`sequence_transfers` event with a version-1 bulk attachment, and uses version 3 of
`pending_transfer`. The attachment retains bounded raw intent, its normalized
digest, allocation, captured alias/root/policy/day/revision bindings and an
optional validation fingerprint. It stores no resolved model descriptions or
provider cache. Delivery composition retains its existing version-2 record and
real native planning/lifecycle child identities. Prior formats keep their readers.

### What a settled bulk proposal retains (43.08)

The pending receipt keeps the full submitted request until recovery settles it.
Once the transfer is settled, its attachment is version 2. It keeps:
- `intent`, the normalized digest that keyed retry compares;
- `request_sha256`, a digest of the exact submitted request;
- `request_id` and `schema_version`;
- a `summary`: operation counts by kind, edited targets as written, sequence
  operations as `[name, operation]`, and delivery operation positions;
- the captured `created_ids`, `aliases`, `root`, `include_optional`, `today`,
  `snapshot_revision` and model-`validation` revision.

The submitted field values (descriptions, titles, labels, prerequisites and other
changes), create definitions, sequence fields and operation order are not
retained. Their effect is in the catalogue, and the submitted text is in its
history.

Retry still behaves exactly as before. An exact retry returns the original
allocation, and the resubmitted request's operations as `operations`. A
different request under the key is `request_id_conflict`. An exact retry that
no longer resolves, for example after an edited task was removed, is
`stale_retry`, recognized by `request_sha256`.

Version-1 attachments written by earlier versions are validated, including
their request, and then kept in version 2 when loaded. Any later write persists
the change.

| Interrupted boundary | Observable result and recovery |
| --- | --- |
| Before durable intent | No authoritative change; `not-started`. Retry against a current preview. |
| Intent durable, catalogue still old | Managed reads and unrelated requests diagnose `recovery_pending`; `intent-recorded`, `sync`. Retry the exact original request and original revision, or explicitly sync. |
| Catalogue replaced, state not settled | All catalogue changes are authoritative together; pending intent still blocks managed reads. Exact retry or sync reconstructs and verifies the original proposal. |
| State settled, TODO/configured views incomplete | `authoritative`, `sync`; settled exact retry acknowledges the retained operation and reports stale paths without repairing them. Use sync. |
| All replacements complete | `complete`, `none`; settled retry is read-only. |
| Inputs cannot be observed reliably after an I/O failure | `unknown`, `inspect`; preserve the files and inspect the native intent before recovery. |

Recovery uses the existing writer protocol. It checks all captured input hashes,
configured paths and base-state digest, reconstructs the original catalogue from
localized spans, reruns the shared final-graph/delivery semantics, and compares
the reproduced edits/event before publishing. Changed files, a mismatched pending
request/revision or re-signed arbitrary edit spans are refused. Recovery reuses
original native identities and accepted validation fingerprints; it executes no
provider. A fresh apply validates explicit pairs anew and checks captured native
configuration/trust/artifact authority immediately before durable intent.

There is no multi-file rollback: atomic replacement is per file, and raw filesystem
readers retain that limit. DONE and prior completion/acceptance evidence are
preserved byte for byte. Acknowledgement never accepts a gate.

`test_bulk_publication.py` owns this source acceptance, including real CLI/Python
writer races, exact retries and all affected replacement boundaries. Affected
native publication/composition/compatibility and preview/API checks retain their
regression ownership. Follow [the testing scope policy](TESTING.md#choose-the-verification-scope).
[28.05's workflows](PYTHON-WORKFLOWS.md) exercise source/installed use and a retry
whose pending intent is finished by a cooperating CLI sync while it waits for
the lock. The retry rechecks retained native history and preserves later edits.
These focused results establish no
full-suite, packaging, supported-platform or release acceptance.
