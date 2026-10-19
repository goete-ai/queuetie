# Optional project sequence size policy

A sequence asserts execution order. Labels classify independent work; milestones
own delivery scope and gates record acceptance. A size threshold does not decide
whether order is appropriate and never splits, reorders or removes dependencies.

## Configuration

Use the project's `queuetie.toml`; there is no user, environment or invocation
override. No threshold is enabled in a new project or an existing configuration
that omits it. This optional table uses configuration schema 1:

```toml
[sequence_size]
max_members = 12
basis = "unfinished"
mode = "warn"
```

| Field | Contract |
| --- | --- |
| `max_members` | Positive integer; booleans, zero, negatives, floats and strings are refused. Omission disables the policy, with no universal maximum. |
| `basis` | Exact `"unfinished"` (default) or `"total"`. Selectors without a threshold remain disabled. |
| `mode` | Exact `"warn"` (default) or explicit `"enforce"`. No inferred enforcement. |

Unknown keys, invalid table types and invalid selectors fail ordinary structural
configuration validation before publication. An omitted threshold has no TOML
null value; remove `max_members` to disable it. Configuration serialization keeps
nondefault selectors even when disabled and preserves unrelated settings.

30.01 delivers configuration, current read diagnostics and the final-count
decision contract. 30.02 applies that decision to native appends, sequence
authoring, atomic moves, explicit planning placement and heterogeneous bulk
proposals. Configured enforcement now refuses authoring growth above the cap.
The runnable workflow below connects those decisions through source and installed
CLI/Python use (30.03). Native task status and completion evidence own the
delivered claims.

The [G30.1 review](SEQUENCE-SIZE-ACCEPTANCE.md) maps the three members to current
evidence and preservation checks; native gate completion remains separate.

## Counts and current diagnostics

Count every ID explicitly listed in the live sequence exactly once, including
gates. `total` includes completed members; `unfinished` includes only unchecked
members. Both counts are reported, plus the selected `count` and `basis`.
Optional/deferred members count too. Excluded recommendations, task labels,
priority and unit/group labels do not change the count. Tasks outside the
sequence, even with matching labels, contribute zero. Archived definitions are
not live sequence members. Existing graph, planning and membership validity rules
still apply; size configuration cannot legalize an invalid sequence.

With a threshold enabled, `status --sequence NAME [--json]` and supported Python
`Project(root).capture().sequence_status(NAME)` add `size_policy` containing:

```json
{"sequence":"steps","max_members":2,"basis":"unfinished","mode":"warn","total":4,"unfinished":3,"count":3,"over_limit":true,"excess":1}
```

All-sequence inspection carries the same per-sequence result, including empty
sequences (zero counts). Human output names the count, basis, maximum, mode and
whether the sequence exceeds it. Disabled policy leaves existing report shapes
unchanged. Captured Python data remains detached and tied to its generation.

`check [--json]` and supported captured `check()` add a `sequence-size` warning for
each oversized sequence in catalogue order, with these same fields and a message.
Both modes keep checks/read inspection available; even `--strict-evidence` does
not turn size warnings into corrupt-history errors. Normal integrity/generated
view checks still apply. Below/equal-threshold and disabled policies add no size
warning. Reads never rewrite a catalogue, migrate evidence or refresh views.

## Final-count admission contract

The internal shared `sequence_size.assess_change(before, after, kind=..., reopened=...)`
evaluator compares validated final snapshots, using the final project's mode,
threshold and basis for both generations. It performs no I/O or publication and
does not replace freshness, ownership, graph, consent or receipt validation.

An enabled assessment reports `policy`, `kind`, ordered `sequences` and
`can_apply`. Each final sequence reports current diagnostics plus `before_count`,
`growth` and `refused`. An absent original sequence counts as zero. A removed
sequence has no final row. A disabled assessment has no rows and permits the
size decision; unrelated validation remains mandatory.

Only `kind="authoring"` with `mode="enforce"`, a final count **above** the cap
and a count **greater than before** is refused. The decision uses complete final
membership, not an intermediate append or per-item publication. Warning mode
permits the same proposal. All violations must be resolved before publication.
Configuration is captured and checked again at the writer lock and publication;
changing a threshold or mode invalidates a held revision under existing rules.

| Change with cap 3 | Size decision in enforcement mode |
| --- | --- |
| New sequence 0 → 3 | Allow: at the cap. |
| New sequence 0 → 4 | Refuse: growth above cap. |
| Existing sequence 3 → 4 | Refuse: growth above cap. |
| Existing oversized sequence 5 → 5, including a member exchange | Allow: no count growth. |
| Existing oversized sequence 5 → 4 or removal | Allow: reduction. |
| Lower cap below an unchanged sequence or change the count basis | Allow inspection/configuration; compare both snapshots on the new basis, not old versus new definitions of count. |

Lowering a threshold never invalidates existing completion evidence or makes an
oversized catalogue unreadable. Completion can reduce unfinished count without
changing total; completed history remains intact. Explicit truthful lifecycle
correction may increase unfinished count and produce a warning, rather than
falsifying history to satisfy the cap. Retained interrupted publication/receipt
recovery remains available. `read`, `completion`, `correction` and `recovery`
assessment kinds do not refuse size growth. They grant no other integrity or
authority exemption and cannot be supplied as arbitrary task workflows.
Stale configuration, forged receipts and conflicting recovery inputs still fail.

Composed native moves/planning/bulk can explicitly reopen existing claims as part
of an authorized correction. For the unfinished basis, their required reopen set
also counts as unfinished in the original sequence's admission baseline. Rows
with this adjustment retain the truthful `before_count`/`growth` and add
`correction_count` and `admission_before_count`. Thus a reorder that reopens an
existing member can proceed; adding unfinished membership beyond that corrected
baseline is still subject to enforcement. Missing/excess correction consent
remains independently refused. Total-member admission needs no such adjustment.

## Mutation reports and recovery

Enabled native CLI/Python mutation reports and previews include `sequence_size`
with the assessment above, plus ordered `sequence-size` entries in `warnings` for
the resulting oversized sequences. Human mutation output prints those warnings.
Raw field edits, batches, completion and truthful reopening remain available and
report current oversize conditions. Disabled policy preserves prior report shapes.

Append/ordinary sequence admission errors and refused applications use native
`conflict`, reason `sequence_size_exceeded`, `publication="not-started"` and
`details.sequence_size`. The message names each refused sequence, final count,
basis, maximum and admission baseline. Move/planning/bulk previews retain their
normal `can_apply=false` review shape with size diagnostics; they reserve no ID,
event or successful subset. Generic edits cannot authorize lifecycle consent.

Fresh successful publication retains the reviewed assessment in its result.
Exact retry and sync report current conditions without reapplying size admission
to a retained event. Interrupted recovery still validates its original config,
files, intent and native children. A changed cap during recovery is a bound-input
conflict: preserve and reconcile those inputs rather than treating the size
exception as permission to rewrite a receipt. Existing per-file atomicity remains.

## Run a complete example

The maintained [public Python example](examples/sequence_size.py) creates a fresh
disposable project. It uses only `queuetie.api` for tracker operations and edits
its own authored configuration. It refuses an existing or relative root. From
this source root:

```bash
size_demo_parent="$(mktemp -d)"
PYTHONPATH=src .venv/bin/python -B docs/examples/sequence_size.py "$size_demo_parent/project"
./queuetie --root "$size_demo_parent/project" status --sequence steps --json
./queuetie --root "$size_demo_parent/project" check --generated --strict-evidence
./queuetie --root "$size_demo_parent/project" status --release v1 --json
```

For an installed package, run the example from the extracted sdist with that
installation's Python, without `PYTHONPATH`; use its `queuetie` command for the
reads. Python 3.11 or newer is required. Completion messages in this demonstration
are the caller's claims, not tests executed or certified by queuetie.

The script prints JSON with six phases and the following observations:

| Observation | Basis / maximum / mode | Total / unfinished / chosen count | Result |
| --- | --- | --- | --- |
| Initial project | Disabled | 3 / 2 / no policy row | Existing report shape; no universal cap. |
| `at-cap` | unfinished / 2 / warn | 3 / 2 / 2 | Completed prefix excluded; the unchecked gate counts. |
| `warn-growth` | unfinished / 2 / warn | 4 / 3 / 3 | Explicit append succeeds with a warning. |
| `lowered-cap` | unfinished / 1 / enforce | 4 / 3 / 3 | Readable; metadata edits and no-growth exchange remain possible. New append refuses before allocating an ID. |
| `reduced-still-oversized` | unfinished / 1 / enforce | 3 / 2 / 2 | Explicit reducing move succeeds with gate acknowledgement, still warns. |
| `total-basis` | total / 1 / enforce | 3 / 2 / 3 | Changing basis does not invent growth or erase the completed prefix. |
| `truthful-reopen` | unfinished / 1 / enforce | 3 / 3 / 3 | Explicit correction succeeds; the original DONE record/cycle remains. |

The same script previews/refuses explicit planning placement and a create-plus-
sequence bulk proposal, preserves the unplanned idea, and retries a successful
no-growth exchange without duplicating it. It never infers lifecycle consent.
Its reducing move names `G41.1` explicitly after reviewing the required actions.

All five ordinary `01.*` tasks carry label `v1`, but only listed IDs contribute
to sequence size. Independent `01.03` stays outside execution order while its
milestone owns it alongside `01.01` and `01.02`. Release `v1` commits that milestone
and requires its gate; neither labels nor the size policy supplies acceptance.
The release's own `G43.1` remains pending. `01.02` also retains its explicit
`09.01` prerequisite. Sequence order still blocks work even with no threshold.
After reopening the completed prefix, current prospective ownership includes it
again; milestone membership and the original historical claim are unchanged.

## Inspect and repair an existing oversized sequence

1. Edit only `[sequence_size]` in `queuetie.toml`, preserving other project
   configuration. Lowering the threshold changes diagnostics immediately; it
   does not rewrite the catalogue, generated views or completion claims.
2. Inspect `status --sequence NAME --json` and `check --generated --strict-evidence`.
   Compare `total`, `unfinished`, `count`, `basis` and `excess`. A size warning
   alone is compatible with a successful integrity check. Other check errors
   still require repair under their own rules.
3. Retain genuine order. Choose a suitable threshold, warning mode or no threshold
   if the ordering is correct. Use labels for independent classification and
   milestones/releases for delivery membership. Size never authorizes silently
   splitting work or dropping prerequisites.
4. If membership really must change, preview the complete final proposal. For
   example, `edit --sequence NAME --items ID ... --dry-run` replaces the whole
   list; `move --request-file move.json --dry-run`, explicit `disposition` placement
   and supported Python `preview()` retain their normal review/consent rules.
   Supply exactly the reviewed gate/reopen/selection/deferral actions, then apply
   against that revision. A no-growth exchange or reducing edit can succeed above
   the cap; extra growth cannot. Check `can_apply` and the size rows together.
5. Complete only verified work or explicitly reopen a false claim. Completion
   reduces unfinished count, not total. Preserve DONE history rather than editing
   it to satisfy a size limit. If publication was interrupted, use native `sync`
   or exact retry. Changed bound configuration must first be reconciled with the
   retained inputs; do not alter pending state or receipts by hand.

## Qualification ownership and limits

`test_sequence_size.py` owns configuration/counts and lifecycle diagnostics;
`test_sequence_size_admission.py` owns append/sequence/move/planning/bulk decisions,
stale reviews, final membership, correction and recovery. Their current passing
30.02 evidence is reused when relevant production and fixture inputs are unchanged.

`test_sequence_size_workflow.py` executes this example, actual CLI/Python read and
refusal parity, warning publication, a real writer with stale configuration and
interrupted native bulk recovery. It verifies changed recovery configuration is
refused, restoring the original bound inputs permits CLI sync, and exact retry
allocates once. `test_sequence_size_installation.py` repeats the same scenario
from a hash/mode-verified sdist-built wheel in a fresh venv, with installed import
origins, no `PYTHONPATH` or optional runtime dependencies and unchanged source.
Install `requirements-dev.txt` before that designated build check:

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -B scripts/test.py --pattern test_sequence_size_workflow.py
.venv/bin/python -B scripts/test.py --pattern test_sequence_size_installation.py
```

See [configuration](CONFIG.md), [the product plan](PRODUCT-EVOLUTION-PLAN.md#sequence-size-policy),
[verification scope](TESTING.md#choose-the-verification-scope) and the
[30.03 execution record](../verification/task-30.03/README.md) for exact inputs,
commands, results and reused evidence. Source/installed workflow passes establish
this scope on the recorded host, not full-suite, minimum-Python runtime, platform
matrix or final release-artifact acceptance. Original historical evidence remains
unchanged; current grouping/count diagnostics do not retroactively certify it.
