# Optional project sequence size policy — 30.01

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

**Implementation boundary:** 30.01 delivers configuration, current read
diagnostics and the shared final-count decision contract. Wiring admission and
mutation warnings across append/edit/move/planning/bulk operations belongs to
30.02. Configuring `mode = "enforce"` alone does **not yet block those writes**.
30.03 owns connected source/installed workflow qualification. Native task status
and completion evidence determine delivery, not the presence of this guide.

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

The internal shared `sequence_size.assess_change(before, after, kind=...)`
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
permits the same proposal. All violations must be resolved before publication
when 30.02 integrates the evaluator. A configuration change invalidates a held
preview through the existing native captured-config/revision checks.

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

See [configuration](CONFIG.md), [the product plan](PRODUCT-EVOLUTION-PLAN.md#sequence-size-policy)
and [verification scope](TESTING.md#choose-the-verification-scope). Focused 30.01
checks establish configuration/diagnostics and this decision contract; they do
not establish integrated mutation enforcement, full-suite or release acceptance.
