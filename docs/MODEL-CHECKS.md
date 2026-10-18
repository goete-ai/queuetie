# Catalogue model checks

Task **16.04** adds explicit, read-only consumer policies to `check`:

```bash
queuetie check --models --json
queuetie check --strict-models --json
queuetie check --models --model-scope archived --json
queuetie check --strict-models --model-scope all --single-model-units --json
queuetie check --single-model-units --json
queuetie check --generated --strict-evidence --strict-models --json
```

Ordinary `check` remains structural, plugin-free and unchanged in output shape.
It does not interpret model requests, consult user provider configuration, or
reject mixed/conflicting work-unit requests. These optional checks never change
readiness, planning, selection, deferrals, catalogue data or completion evidence.

## Model policy and scope

`--models` checks **every live task**, including completed tasks, gates, optional
excluded work, blocked work, and selected/deferred work. It does not use a forecast,
pagination, a pending-only list or a filter. `--include-optional` does not narrow or
expand check scope: optional definitions always participate.

`--strict-models` implies `--models`; it may be used alone or alongside that flag.
The status policy is:

| Resolution | `--models` | `--strict-models` |
| --- | --- | --- |
| `not_applicable` (no override) | Accepted delegation. | Accepted delegation. |
| `valid` | Accepted. | Accepted, including valid results with warning diagnostics. |
| `invalid` | Failure. | Failure. |
| `plugin_error` | Failure. | Failure. |
| `unvalidated` | Warning. | Failure. |

Missing, disabled and untrusted providers produce `unvalidated` with their existing
specific reasons. There is no automatic trust, fallback choice, installation,
account lookup or remote model execution. Provider ambiguity, configuration,
authorization, artifact, worker and result failures remain typed `plugin_error`
results. The authoring `auto|required|skip` setting does not change an explicit
read-only check's policy.

`--model-scope live|archived|all` selects the request definitions to interpret.
The default is `live`; `archived` selects only removed definitions, and `all`
selects both. The option requires `--models` or `--strict-models`; repeated scope
options and unknown values are usage errors before project capture.

Archived rows use the validated retained definition's exact model pair, not the
current request of another task. Their `complete` field is completion **at
removal**, accompanied by `archive: {removed_at, at_commit, complete}`. Live rows
have current completion and `archive: null`. Archived descriptions are **current
local interpretations**, not proof of the model used for historical work. No
journal, checkbox, removal archive or provider observation is rewritten.

## Independent single-model-unit policy

`--single-model-units` requires every complete **live** work unit to have a
`delegate` or `uniform` aggregate. It rejects `mixed` and `conflict`, comparing
exact stored `(provider, spec)` pairs rather than plugin descriptions. Different
raw specs remain conflicting even when a plugin describes them identically.
All unit members participate, including completed and optional members; the
policy does not synthesize inheritance from parents, groups, sequences or gates.

Used alone, this flag does not import provider services, capture provider user
configuration, open a trust store, discover candidates or run a worker. A uniform
raw request can satisfy unit policy even when its provider is missing or the
request would fail validation: use `--models`/`--strict-models` as well to require
those independent properties.

Unit scope is always **live**, independently of `--model-scope`. For example,
`check --models --model-scope archived --single-model-units` checks archived request
interpretations and current live-unit agreement. Both scopes are explicit in the
report. Removed definitions are not current scheduling units, and independent
removal archives cannot reconstruct a coherent historical unit generation.
Archived members are therefore never merged with one another or with a live unit
that reuses the same name. With no live units, the unit result is an empty set,
not a fabricated delegating historical unit.

## Complete report, ordering and counts

An opt-in check adds `model_check` to the existing structural check result. It has:

```text
result: "ok" or "failed"
scope: {tasks: "live" | "archived" | "all" | null,
        units: "live" | null,
        includes_completed: true, includes_optional: true,
        interpretation: "current_local" | null}
policies: {models: boolean, strict_models: boolean, single_model_units: boolean}
counts: {tasks, live_tasks, archived_tasks, live_completed, archived_completed,
         overrides, distinct_requests, resolutions, diagnostics,
         units, unit_states, errors, warnings}
tasks: [{task, scope, complete, archive, model_override, model_resolution}, ...]
units: [{unit, scope: "live", unit_model: {status, model_override, members}}, ...]
issues: [{code, severity, scope, task, status, reason},
         {code, severity, scope: "live", unit, status}, ...]
```

Task rows retain the exact native request and the same complete resolution shape
as [resolved task inspection](MODEL-RESOLVED-INSPECTION.md): status/reason, local
validation scope, plugin identity, description schema, description, diagnostic
codes/messages/severities/spans and host provenance. No partial task list or
first-error-only report replaces the complete result. A unit-only check has no
task-resolution rows; its full member rows still retain every raw request.

Live task rows follow catalogue order. Archived rows follow removal timestamp,
then natural task-ID order for ties, matching inventory ordering. `all` emits live
rows before archived rows. Units follow first live-member catalogue order, and
members follow catalogue order. Issues follow task rows, then unit rows. The order
is stable for the same captured inputs; transient invocation IDs, worker PIDs and
other execution observations are not promised to repeat byte-for-byte.

There is one issue per invalid/plugin-error/unvalidated task outcome, and one per
violating live unit. Codes are `model_invalid`, `model_plugin_error`,
`model_unvalidated`, `single_model_unit_mixed`, and `single_model_unit_conflict`.
Only non-strict `model_unvalidated` issues have `severity: "warning"`; the other
issues are errors. A task and its unit may each contribute an independent issue.

`errors`/`warnings` count these **policy issues**, not individual diagnostics.
`diagnostics` separately counts every retained diagnostic by `info`, `warning`
and `error` severity, including warnings attached to valid results. Diagnostic
messages and spans remain in their original task-resolution rows. Thus valid
requests can have warning diagnostics but no failed or unvalidated policy issues.

`resolutions` has fixed keys `not_applicable`, `valid`, `invalid`, `unvalidated`,
`plugin_error`; their sum equals the number of task rows. `unit_states` has fixed
keys `delegate`, `uniform`, `mixed`, `conflict`; their sum equals unit rows.
`overrides` counts explicit task pairs; `distinct_requests` counts distinct exact
pairs in the selected request scope, **not** worker processes. One bounded
invocation reuses eligible results, with existing cache-hit freshness checks and
bounded eviction. Every task still gets its own detached result and issue.

## Exit status, structural errors and human output

With no policy errors, exit 0 writes the existing version-1 success envelope to
stdout (`data.model_check`); stderr stays empty. Non-strict warnings do not change
that exit status. Model-policy failure exits 2, leaves stdout empty, and writes the
existing error envelope to stderr:

```text
schema_version: 1
command: "check"
ok: false
exit_code: 2
error:
  code: "model_validation_failed"
  message: "Model checks failed; inspect the complete check report."
  details:
    check: <complete structural result, result="failed", including model_check>
```

This retains structural counts, evidence warnings and journal summary on model
failure, as well as every checked task and unit. Consumers must inspect the
appropriate success or error stream; a failed required check is not a successful
inspection envelope. `check_project()` exposes the same complete result through
`TaskError.details["check"]` for Python callers.

Existing structural errors still precede optional resolution: malformed
catalogue/state/journal data, interrupted publication, failed strict evidence and
stale generated views fail before provider execution. They cannot promise a model
report from an invalid snapshot. Interruption exits 130 without a partial success
or write; existing quiet broken-pipe behavior is preserved.

Human output includes scopes, counts, every issue, task request/description/
diagnostic, and each unit's member requests. Dynamic provider text is JSON-escaped
rather than rendered as terminal controls. Full provenance remains available in
JSON. Incidental provider stdout/stderr and unexpected exception text are not
copied to normal command output.

## Snapshot and execution boundaries

The structural tracker is captured and checked before optional interpretation,
and the project writer lock is not held while provider work runs. Results describe
the captured definitions, not a live subscription to concurrent catalogue edits.
The existing inspection boundary turns provider setup and late configuration
failures into per-request typed results, discarding stale descriptions while
retaining actual worker observations. It does not retry or silently recapture.

Queuetie publishes no tracker/configuration/trust/cache changes for these reads.
Its existing advisory lock file may be opened as part of snapshot capture. The
source wrapper retains its pre-existing first-use virtual environment setup;
installed/module invocation does not bootstrap an environment. A user-authorized
local plugin is not an OS security sandbox and can have its own side effects.
Tests use controlled plugins and assert byte/mode/mtime/name preservation across
successful and failed checks.

## Verification

```bash
python3 -B scripts/test.py --pattern 'test_model_checks*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

`tests/test_model_checks.py` covers empty/live/completed/archived scopes, failures
and warnings, exact pairs and diagnostic spans, shared-pair reuse, all aggregates,
strict policies, independent live-unit scope, optional/gate/parent/sequence cases,
no-write and scheduling invariance, static provider-free help/completion, unlocked
capture behavior, worker timeout, setup/late-config failures and interruptions.
`tests/model_checks_scenario.py` is the shared public workflow for copied source,
a real fresh/reused wrapper, and the installed wheel built from the source
distribution. Existing tests and their assertions remain in place.

Qualification evidence is retained under `verification/task-16.04/`. Exact-ZIP
verification is external so its logs do not change the archive they identify.
Unexecuted Python/macOS platform rows and subsequent model-CLI tasks retain their
own acceptance gates; this task does not close them.
