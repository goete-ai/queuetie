# Joint-unit model requests

**Implemented by task 13.06.** This is exact, provider-independent aggregation of
[raw model requests](MODEL-OVERRIDES.md), not validation, execution or a scheduling
policy. The [executor boundary](MODEL-EXECUTOR-CONTRACT.md) remains authoritative.

## Agreement without choosing for the executor

Every actual task, including a parent task or a gate, can have its own request.
Joint membership does not inherit or fill in a missing request. Parent/group,
sequence, dependency, priority, optional-policy and completion rules are unchanged.
Gates remain singleton work units under the existing graph rules; this feature
does not make a gate eligible to join a multi-task unit.

A unit is summarized from **every captured live member**, in catalogue order,
including members already completed. The comparison key is the exact decoded
`(provider, spec)` pair, never a plugin's JSON description or canonical spelling.
JSON escape spellings that decode identically compare equal; differences in raw
whitespace, Unicode normalization form, line endings or provider identity do not.

| `status` | Rule | Aggregate `model_override` |
| --- | --- | --- |
| `delegate` | No member has an override. | null |
| `uniform` | All members have the same explicit pair. | Detached copy of that pair. |
| `mixed` | One distinct explicit pair, plus at least one absent pair. | null |
| `conflict` | Two or more distinct explicit pairs, with or without absent pairs. | null |

Conflict takes precedence over mixed. A singleton is delegate or uniform; an
empty unit is invalid input, **not** delegate. A null aggregate for mixed/conflict
means there is no agreed request, not permission to silently use a default.
Neither state prevents catalogue validation, readiness, planning, selection,
completion, or reopening. The opt-in `check --single-model-units` policy
from [task 16.04](MODEL-CHECKS.md) rejects these states without changing scheduling.
It uses all complete live units and does not require provider execution.

## JSON report

A `unit_model` object contains exactly the aggregate fields above and `members`:

```json
{
  "status": "mixed",
  "model_override": null,
  "members": [
    {
      "task": "01.01",
      "complete": true,
      "model_override": {"provider": "example", "spec": "reasoner;effort=high"}
    },
    {"task": "01.02", "complete": false, "model_override": null}
  ]
}
```

The illustrative grammar does not require or claim an available provider plugin.
Member IDs are canonical, each live member occurs once, and `complete` describes
the captured definition. All pair dictionaries and lists are detached, including
the aggregate pair versus equal per-member pairs and repeated reports of a unit.
Mutating a response cannot change another response or the captured tracker.

`model_override` on an addressed task remains **that task's** pair or null. It
must not be replaced by the aggregate pair. The unit summary is deliberately
separate so task status (`ready`, `done`, etc.) cannot be confused with request
agreement (`uniform`, `conflict`, etc.).

## Inspection surfaces

```bash
queuetie status 01.01 --json
queuetie status 01.01 --context --json
queuetie plan --json
queuetie plan --ready --json
queuetie next --json
queuetie select 01.01 --json
```

Normal addressed status has `unit_model`; alias lookup happens before aggregation.
Context has one top-level `unit_model`, while its existing `members` retain full
individual definitions without recursively repeating the unit report. Add/edit
results and sequence-member status reports use the same addressed-status shape.
Sequence containers acquire no model settings or sequence-level aggregate.

Every forecast row (including deferred alternatives), every `plan --ready` row,
and every entry in `plan.data.ready` has `unit_model`. Their existing `tasks`
array still lists **only pending members**. The new `unit_model.members` lists
all captured live members, including complete ones. Hypothetical forecast
completions neither remove members nor flip their reported `complete` flags.
A plan's non-null `current` also includes the addressed task's `model_override`
and its unit report, even if optional exclusion keeps it out of the forecast.

Successful `next` includes `unit_model`. A drained `next` returns null for
`task`, `model_override`, and `unit_model`; no empty unit is fabricated.
Successful explicit `select` returns the selected task's `model_override` and
`unit_model` alongside its usual result fields. `select --clear` returns null
for both. These are fresh report fields, **not additions to persisted selections**.
They describe the current request, not what a past selection actually executed.
`next --id` and `plan --id` output remain the exact existing ID/sentinel forms.

Inventory/tree/dependency/history projections remain individual-task views, with
their existing raw request fields. A paginated inventory does not materialize or
duplicate a full unit report for every task. Its common task fields match normal
status; addressed status adds `unit_model`. Filtering a page never filters unit
membership. Ask for addressed status/context to see the complete unit.

An archived item has no captured, complete historical unit to aggregate. Normal
removed-item status (also the fallback for removed context) returns
`unit_model: null`, retaining the archived raw pair. It does not combine the
archive with a present-day unit of the same name. Restoration rejoins the actual
live unit and its next inspection recomputes agreement.

## Human and generated views

Addressed status prints the agreement state and each joint member's full escaped
request, including completed members. Context prints the agreement state and
retains the full individual definitions/requests. Human plan, ready, next, and
TODO forecast rows show compact unit indicators for non-delegating units; mixed
and conflict explicitly state that no aggregate choice was made. All-delegating
compact views remain uncluttered. Use status/context or JSON for full requests.

Specification display reuses the [safe presentation rules](MODEL-INSPECTION.md):
controls, bidirectional marks, Markdown/HTML syntax and significant whitespace
are escaped; compact truncation is labeled. Rendering never normalizes the stored
string. A completed member's disagreement remains visible in a pending unit's
indicator even though that member is absent from the pending `tasks` list.

## Snapshot and implementation boundary

`Tracker.unit_model(key)` accepts the same work-unit key used in reports and in
`tracker.units`. Named units use the existing `unit:NAME` key; singleton keys are
their task IDs. Unknown keys raise `unknown_identity`; an empty member list raises
`invalid_arguments`. The internal `summarize_model_requests` helper consumes an
iterable of already structurally validated pairs once, uses constant auxiliary
space, and returns a detached aggregate. It is not a second metadata validator.

No providers are discovered/imported, no descriptions are normalized, no network
or credentials are used, and no aggregate is stored in TASKS or task state.
Reports recompute against the captured snapshot; new membership edits, completion,
reopening or restoration take effect in a new tracker, not retroactively in an
old one. There is no persistent aggregate cache.

Forecast annotation occurs after scheduling decisions. It visits only emitted
forecast/ready/current units, rather than every hypothetical frontier at every
step. Context expands the aggregate once, not once per nested member. Existing
publication/recovery guarantees and selection/deferral histories are untouched.

## Verification

```bash
python3 scripts/test.py --pattern 'test_model_units*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

Production summaries are compared with the unchanged independent 13.01 contract
reference and the accepted storage corpus. Differential scheduling compares every
original field with the unchanged scan-based planner, projecting out only additive
model-report fields. Seeded graphs cover joint units, partial completion, optional
work, active selections and every wait mode. Other tests cover gates, parentage,
sequences, exact strings, membership edits, read-only snapshots, detached copies,
no-provider tripwires and structural work bounds. The same public-command
workflow runs from source, a fresh wrapper and an installed sdist-built wheel.
