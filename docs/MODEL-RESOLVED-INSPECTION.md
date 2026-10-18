# Explicit model resolution in task reports

Task **16.02** adds `--resolve-model` to `status`, `plan`, `next`, and `select`.
Without that flag, these commands keep their existing raw, provider-free output.
The flag requests local interpretation by independently authorized provider code;
it is not a model invocation, a live account check, or a scheduling policy.
The provider and specification examples below are illustrative.

## Inspection commands

```bash
queuetie status 01.01 --resolve-model --json
queuetie status 01.01 --context --resolve-model --json
queuetie status --has-model --sort id --limit 10 --resolve-model --json
queuetie status --state removed --resolve-model --json
queuetie status --tree --resolve-model --json
queuetie status --sequence delivery --resolve-model --json
queuetie plan --next 3 --resolve-model --json
queuetie plan --ready --resolve-model --json
queuetie next --resolve-model --json
queuetie select 01.01 --resolve-model --json
```

All existing status task views are supported: normal detail, context, dependency
explanation, history, reopening impact, tree, inventories and sequence members.
The normal validity rules for those views still apply. For example, impact still
requires a completed live task, and inventory filters cannot be combined with an
addressed task ID. Aliases resolve to the same canonical identities as before.

The flag may occur once. It is incompatible with `--id`, including when `--json`
is also present; with `select --clear`; and with the count-only `status` summary
(no task, inventory, tree or sequence view). Unsupported commands reject the flag.
These argument errors exit 2 before a selection write or any provider work.
Static help/completion expose the option without discovery, and completion omits
it in ID-only/clear contexts. Existing ID-only commands remain exactly ID-only.

## Raw and derived data stay separate

The existing JSON success/error envelope remains unchanged. Explicit resolution
adds `model_resolution` beside each displayed task's `model_override`:

```json
{
  "task": "01.01",
  "model_override": {"provider": "example", "spec": "model@high"},
  "model_resolution": {
    "status": "valid",
    "reason": null,
    "validation_scope": "local",
    "plugin": {"provider": "example", "version": "1.0", "api_version": 1},
    "description_schema": "example.model.v1",
    "description": {"model": "model", "effort": "high"},
    "diagnostics": [],
    "provenance": {}
  }
}
```

This is an illustrative result fragment; attempted resolutions return the actual
[host provenance](PROVIDER-RESOLUTION.md), not an empty placeholder. Descriptions,
loaded identity, diagnostics, artifact/configuration/approval fingerprints and
worker observations use the established resolver schema. Incidental plugin stdout
and stderr are not replayed into either CLI stream. No parser-provided JSON object
is recursively treated as more task requests, even if it contains a key named
`model_override`.

The exact captured pair is retained, including significant whitespace, line endings,
BOM and Unicode. Native `metadata` copies remain completely unchanged; they do not
acquire a second resolution field. The original report and tracker snapshot are
not mutated. Repeated occurrences get detached results, not shared mutable objects.
No interpretation, provenance or validation status is written to TASKS, TODO, DONE
or state. Raw request metadata remains the only stored model choice.

Human output appends a labeled interpretation for each displayed request, including
its exact quoted specification, description, schema, plugin identity and diagnostics.
Provider-owned text is reversibly ASCII-escaped. Full provenance is available in
JSON; human output identifies its source without dumping incidental worker output.

## Absence, errors and return codes

An absent task override has `not_applicable` / `no_override`, a null description,
no plugin and null provenance. Reports containing only absent overrides or no
materialized task rows perform no user-provider configuration capture, trust-store
access, candidate discovery, provider imports or worker execution.

When a request exists, the command explicitly attempts resolution regardless of
the **authoring** `auto|required|skip` setting. That setting controls writing pairs,
not how an explicit inspection works. Missing, disabled or untrusted providers
return `unvalidated` with their specific reason. A specification rejection is
`invalid`; configuration/selection/artifact/trust/worker/result failures are
`plugin_error`. Descriptions on unsuccessful outcomes are always null.

These are successful **inspection results**: exit 0 and `ok: true`, even when the
model could not be validated. They do not change readiness or choose an alternate
model. Catalogue-wide required validation and independent strict unit policy use
[explicit `check` flags](MODEL-CHECKS.md), not inspection flags. Without `--resolve-model`, no new resolution
field is emitted: raw output is not a stored claim of validity or invalidity.

Malformed task/project data, invalid view/argument combinations and unavailable
prerequisites retain their existing command errors. Optional user-provider
configuration and authorization-setup failures become typed per-request data,
without echoing rejected configuration contents. Absent requests remain
`not_applicable` even beside those failures. Host interruption retains exit 130.

## Display scope and joint units

Filtering, sorting and pagination happen **before** resolution. An inventory page
resolves only its materialized rows, not hidden matches or ID-only references.
Empty pages do no provider work. Plain inventories do not expand co-members;
addressed status/context and plan/ready/selection reports retain their existing
complete `unit_model.members` lists, including completed members.

The stored-request aggregation is never recalculated from validation outcomes.
A uniform unit gets a resolution for its common pair and individual member
resolutions. Delegate, mixed and conflicting unit aggregates have
`model_resolution: null`: there is no aggregate choice to interpret. Their members
still receive their own `not_applicable`, `valid`, `invalid`, or failure results.
A conflict is not a scheduling blocker and is not resolved by choosing a “smarter”
model. An archived task without a complete historical unit still has
`unit_model: null` rather than an invented aggregate.

A plan resolves requests wherever its existing output materializes them: current
selection, forecast units and ready alternatives. `--next` limits forecast length;
it does not remove the existing ready-alternative section from the JSON report.
Those alternatives are also resolved because they are displayed. This changes no
forecast order, fallback labels, deferral rules, optional-work policy, or pending
member lists. Strict `next` still rejects blocked/deferred first work without
executing a provider or skipping to a later item.

Historical removal rows use their captured archived requests, even after a task
has been restored and edited. Resolving history means interpreting those strings
**now** with currently approved code/configuration. It does not reconstruct an old
validation or infer the model used for a completion. Completion/note text and bare
reference/selection records are not expanded into fabricated model evidence.

## Snapshot, execution and selection boundary

`model_inspection.resolve_model_report(tracker, report)` is the callable adapter.
The tracker produces the requested report from its captured snapshot first. The
adapter returns a detached enriched copy and uses one explicitly scoped, bounded
[provider invocation](PROVIDER-INVOCATIONS.md) for reuse across repeated requests.
Cache hits still recheck relevant input/authorization observations. A fresh CLI
command starts a fresh invocation; there is no global or persistent result cache.

Configuration comes from the captured project configuration plus current explicit
user policy. It is not silently refreshed after a change. A configuration change
before final output invalidates the report's attempted interpretations instead
of returning successful descriptions under stale policy. Each result retains
its resolver observations; the report is not a new transaction over all external
code and task files. Task strings refer to the captured task generation, not
whatever a concurrent editor might write afterward. Standard provider execution
limits and bounded invocation storage apply; paginate large inventories to bound
how much report data is materialized.

`select --resolve-model` **commits the ordinary explicit selection first**, releases
its writer lock, then interprets that selected snapshot. Invalid/unavailable models
do not undo selection. An interrupted inspection likewise does not roll it back;
inspect `status` before retrying a write. An invalid selection fails before any
provider work. All read-only commands remain read-only from queuetie's side.
Trusted Python plugins are still code with side effects: worker isolation is fault
containment, not a security sandbox. See [worker limits](PROVIDER-LIMITS.md).

## Regression ownership

`tests/test_model_resolved_inspection.py` covers all supported task/report paths,
raw/absent results, missing/disabled/untrusted providers, semantic rejection,
configuration and worker failures, pagination, complete joint units, old versus
current requests, detached results, exact strings, safe human output, no persistent
changes, no-override import guards with positive controls, unlocked post-selection
execution, final configuration freshness, unchanged scheduling and ID-only modes.

`model_resolved_inspection_scenario.py` runs the same **22 public commands** against
copied source, a fresh/reused wrapper and an isolated installed wheel built from
the verified source distribution. Existing tests and raw-inspection fixtures are
retained; the new tests do not replace task 13.05's coverage.

```bash
python3 -B scripts/test.py --pattern 'test_model_resolved_inspection*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```
