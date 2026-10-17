# Project defaults

Only three settings are supported in the optional `[defaults]` section of
`queuetie.toml`. Unspecified keys retain the built-in values:

```toml
schema = 1

[defaults]
forecast_length = 10
priority = 100
group = "01"
```

`forecast_length` must be a positive integer; `priority` a nonnegative integer;
`group` an ASCII two-digit **string**. Booleans are not integers. Unknown keys or
wrong types fail validation before publication. Existing `[files]` bindings are
independent, as is `task-policy.json` optional-group policy.

Explicit command arguments win, then the project setting, then the built-in
fallback. `plan --next N`, `sync --next N`, and `check --generated --next N`
override forecast length for that invocation only. `plan --id` always requests
one work unit; `plan --ready` is an untruncated prerequisite-ready view, not a
forecast. `add --priority N` and `add --group NN` override capture defaults.
An explicit ID or `--parent ID` supplies the identity location rather than using
the default group. The priority default still applies to those new tasks unless
an explicit priority is given.

All operations that regenerate TODO, including completion/recovery, lifecycle
changes, sequence edits and advisory state changes, use the same configured
forecast length. An explicit one-off `sync --next N` is checked with that same
`--next N`; the next ordinary mutation returns to the configured default.
`status --json` reports effective settings at `data.defaults`.

Changing defaults never renumbers existing work, rewrites priorities, changes
sequence membership or updates historical evidence. Repeated `init` preserves
existing configuration bytes, comments and formatting. Edit TOML directly;
there is no generic configuration-editing verb, environment override hierarchy,
policy expression engine or templating language. A configuration change during
an outstanding publication receipt is a conflict requiring reconciliation,
not permission to recover against different inputs.

## Planned sequence size policy

Group 30 plans a separate optional project policy for sequence-size warnings and
explicit admission enforcement. It is disabled by default and distinguishes total
from unfinished members while preserving inspection and correction of oversized
sequences. This independent later convenience preserves sequence ordering;
[milestones](MILESTONES-PLAN.md) supply unordered delivery membership. See the
[decision and boundaries](PRODUCT-EVOLUTION-PLAN.md#sequence-size-policy).
No additional configuration keys are supported yet; the three defaults above
remain the current contract.
