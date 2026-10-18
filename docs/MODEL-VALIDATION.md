# Model authoring validation policies

Task **16.01** connects provider resolution to explicit task `add` and `edit`
requests. Validation is local interpretation by an independently authorized
plugin, not model execution or proof of live service/account access. The provider
and model names in this guide are illustrative.

## Choose a policy

```bash
./queuetie edit 01.01 --model-provider example --model-spec 'model@high'
./queuetie edit 01.01 --model-provider example --model-spec 'model@high' \
  --model-validation required
./queuetie add --title 'Offline request' --model-provider future_provider \
  --model-spec 'an exact specification' --model-validation skip
```

`--model-validation auto|required|skip` may occur once and requires a complete
explicit provider/specification pair. It is not a request to revalidate an existing
item implicitly. Resupply that item's pair to validate it. The flag is rejected
for sequence containers, clearing, or a model-free edit; those operations never
need a provider. The existing flags still enforce atomic pairs and exactly one
specification source. File and stdin capture preserve the original decoded text.

| Policy | Stored only after | Missing, disabled or untrusted provider | Invalid specification or plugin failure |
| --- | --- | --- | --- |
| `auto` | Structural checks and an attempted local resolution | Accepted with an explicit `unvalidated` warning | Rejected before task publication |
| `required` | Structural checks and a `valid` interpretation | Rejected before task publication | Rejected before task publication |
| `skip` | Structural checks only | Not looked up; result is `unchecked` | Not executed; result is `unchecked` |

Ambiguity, a stale/mismatched binding, malformed trust, failed discovery, bad
configuration, timeout, abnormal exit and malformed results are not an absent
validator. They fail rather than falling back to a default or another candidate.
A provider warning on a valid interpretation does not by itself reject the edit.
Skipping cannot bypass malformed metadata, blank specifications, invalid Unicode,
NUL or the 16,384 decoded UTF-8 byte storage limit.

## Defaults and authority

Project configuration can set:

```toml
[providers]
authoring_policy = "required"
```

The optional user provider configuration accepts the same field. Precedence is
**built-in `auto` < user < project < explicit flag**. Discovery directories,
bindings, provider-specific settings and execution ceilings use the existing
[configuration contract](PROVIDER-CONFIGURATION.md). Approval remains independent:
use [provider review and approval](PROVIDER-ADMINISTRATION.md) before expecting an
external provider to execute. Neither a binding nor `required` grants authority.

An explicit `skip`, or a winning project `skip`, performs no user-policy lookup,
trust access, candidate discovery, provider-module imports or worker execution.
Lower-precedence user settings cannot change that choice. This makes explicit
skip usable for offline authoring even when optional user configuration is broken.
Project configuration still undergoes ordinary structural validation. A user-default
skip requires capturing user configuration to learn that policy, but performs no
trust access, candidate discovery or plugin execution afterward.

Only explicit pair submission enters this authoring-policy path. Task 16.02
separately supports [opt-in report resolution](MODEL-RESOLVED-INSPECTION.md);
that explicit read ignores authoring policy and does not change stored pairs. A title or description edit,
`--clear-model`, model-free add, status, planning, synchronization, completion,
reopening, removal, and unchanged restoration do not validate existing overrides
by default. Only supported report commands with `--resolve-model` opt in.
Stored overrides are still allowed without a validator; `auto` reports that
limitation and `skip` deliberately avoids the attempt.

## Results, warnings and failure

Successful authoring and previews add a **command-only** `data.model_validation`:

```json
{
  "policy": "auto",
  "policy_source": "built_in",
  "accepted": true,
  "results": [
    {
      "tasks": ["01.01", "01.02"],
      "model_override": {"provider": "future_provider", "spec": "raw"},
      "model_resolution": {
        "status": "unvalidated",
        "reason": "provider_missing",
        "validation_scope": "local",
        "plugin": null,
        "description_schema": null,
        "description": null,
        "diagnostics": [],
        "provenance": null
      }
    }
  ]
}
```

The example illustrates the shape; actual attempted resolution includes its
warning diagnostics and host provenance. Skipped outcomes have reason
`validation_skipped`, no plugin or description, and null provenance. Valid
outcomes expose the validated JSON description and host-captured provenance.
`policy_source` is `built_in`, `user`, `project`, or `invocation`.

Exactly identical pairs in one proposal share a result and list their canonical
task IDs in input order. No-op submissions still validate: a successful identical
pair does not force file rewrites, and an invalid identical pair is not exempted.
Each new command validates afresh; there is no persistent result cache.

Policy rejection exits **2**, leaves stdout empty in JSON mode, and emits the
existing error envelope on stderr with code `model_validation_failed`. Details
include the entire `model_validation` report and `publication: "not-started"`.
Malformed flags and native inputs retain their existing error categories;
structural provider configuration failures remain typed configuration errors.
Host interruption keeps exit 130 and the existing draft/recovery conventions.

Human output identifies unchecked/unvalidated outcomes and quotes diagnostic
text with reversible ASCII escapes. Plugin stdout/stderr is never replayed into
CLI streams. JSON contains exact decoded strings, not terminal-rendered variants.

No resolution, description, or validation status is persisted in TASKS, state,
TODO or DONE. Existing raw metadata and actual execution evidence remain separate.

## Transactions, previews and editors

The complete target set, IDs, source inputs and proposed graph are checked before
calling providers. One rejected result prevents intentional partial publication
of a batch, including its other edited fields. Workers run outside reader/writer
locks through the existing model-publication hook. Subsequent publication rebuilds
the proposed generation under the existing target, field, lifecycle and project
configuration revision checks, retaining independent edits.

A preview validates its proposed pair but does not reserve an ID or write tracker
files or a missing tracker lock. It is not an authorization for a later command.
Editors continue to edit the description only; model flags compose with the
result. Rejection preserves the editor draft using the existing error contract.
Batch+editor and preview+editor combinations remain unsupported.

The resolver checks configuration, artifacts and authorization around worker
execution. [Final publication checks](MODEL-STALE-PUBLICATION.md) also compare the
captured configuration, discovery bindings, selected artifacts/dependencies and
trust immediately before writing. A changed observation returns `conflict`, exit
2, with `publication=not-started` and the original complete validation report.
No worker reruns under the writer lock. A new explicit attempt is required; this
is neither multi-file rollback nor a sandbox for trusted Python code.

## Python and verification

Low-level `add_task`/`edit_task` remain structural building blocks. Callers wanting
the same policy attach `ModelAuthoringValidation(policy)` through their existing
`_model_validator` hook; read its detached `report` after success. The main CLI
attaches it automatically only when supplying a pair.

`tests/test_model_validation.py` covers every policy/status mapping and real
trusted, unavailable, rejected, ambiguous, broken and timed-out providers; raw
file/stdin data, same-pair no-ops, batches, previews, editors, lifecycle independence,
output isolation, static completion and unlocked/concurrent publication.
`model_validation_scenario.py` is shared by copied source, fresh/reused wrapper,
and the installed wheel built from the source distribution. Earlier structural
qualification fixtures explicitly select skip where they prohibit provider work;
their guards, assertions and positive controls remain active.

```bash
python3 -B scripts/test.py --pattern 'test_model_validation*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```
