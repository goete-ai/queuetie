# Planning authoring and inspection — CLI contract 24.01

**Direct planned/unplanned `add` authoring is implemented by [26.01](UNPLANNED-CAPTURE.md).
[26.02](UNPLANNED-COMMITMENTS.md) implements existing-item planned/unplanned
transitions. Rejected creation and rejected-source/target transitions below remain
sequence-27 public workflow work. Inspection fields, filters and rendering are implemented
by 24.05.** The executable authoring syntax
witnesses live in `tests/fixtures/planning_dispositions/cli.json`; runtime public
workflows belong to sequences 26 and 27. `plan` keeps its advisory meaning.
No compatibility aliases or synthetic completion/defer commands are introduced.

## Authoring vocabulary

Use the one new verb **`disposition`**, not `plan`, for explicit decisions:

```bash
# Implemented unplanned capture (26.01).
queuetie add 01.01 --title "Explore import support" --disposition unplanned
# Sequence-27 examples below are not implemented public commands yet.
queuetie add 01.02 --title "Discarded alternative" --disposition rejected \
  --reason "Does not fit the intended product"
queuetie disposition 01.01 --to rejected --reason "Not pursuing this approach"
queuetie disposition 01.02 --to unplanned --reason "Reconsider during review"
# Implemented 26.02 examples: assume non-rejected live identities and scope exist.
queuetie disposition 01.01 --to planned --group-only --reason "Commit to delivery"
queuetie disposition 01.02 --to planned --in-sequence delivery \
  --before-item G01.1 --reason "Commit to this release" --dry-run
queuetie disposition 01.01 --to unplanned --reason-file decision.txt
# Sequence-27 rejection amendment (not implemented publicly yet).
queuetie disposition 01.02 --to rejected --amend-reason \
  --reason "Updated decision rationale" --request-id review:01.02-v2
```

`add --disposition planned` is equivalent to omitted disposition for ordinary
planned authoring. New disposition flags are task-only; sequence containers cannot
carry them. Direct off-plan creation cannot use `--in-sequence` or create gates.
It respects existing stable-ID allocation, alias/parent/description handling,
no-clobber rules and model-authoring policy for *explicitly* supplied model pairs.
Managing disposition alone never triggers provider interpretation or execution.

The complete contract `disposition ID --to planned|unplanned|rejected` requires a
target value. [Rejection (27.01) and reconsideration (27.02)](REJECTED-AUTHORING.md)
use the same command, so rejected sources may move to `unplanned` or `planned`.
`--also ID ...` names an ordered explicit batch under one target value; resolve
aliases before rejecting duplicates. Every distinct-state change needs a nonblank
`--reason TEXT` or mutually exclusive `--reason-file FILE`; `-` means UTF-8 stdin.
Only one input source is consumed, before the writer lock. No automatic editor,
command substitution, environment expansion or provider default is involved.

For fresh planning, choose exactly one of `--group-only` or
`--in-sequence NAME` with exactly one of `--at-start`, `--at-end`,
`--before-item ID`, `--after-item ID`. Omission on a real off-plan→planned change
fails; a same-state no-op needs no placement. A multi-target insertion preserves
explicit batch order. Referenced positions must be existing, unambiguous and
fresh. Unplanned/rejected destinations forbid delivery placement. Moving existing
planned members rather than changing disposition belongs to sequence 25.

`--amend-reason` requires an unchanged disposition and a current recorded decision;
it does not waive action/graph requirements. `--request-id` follows the
[retry contract](PLANNING-DISPOSITION-STORAGE.md). Existing `--root`, `--json`,
`--include-optional` and `--dry-run` conventions apply. Optional inclusion may
authorize fresh planned delivery under existing policy; withdrawing or rejecting
an optional item needs no authorization to execute it. Old authoring through
`edit --disposition`, `plan ID`, or a `done` reason is not accepted.

The abstract fixture parser captures these tokens without reading a file or
launching a process. It intentionally is not an alternate runtime dispatcher and
does not reimplement unrelated existing `add` flags. Contextual validity still
comes from the complete transition proposal, never just parsing the flags.

## Associated-action flags

Each following repeatable option names one canonical affected ID (aliases resolve
first). The preview exposes exact source bindings and all resulting effects.
There are no blanket `--force`, `--cascade`, `--all-gates` or auto-reopen options.

| Flag | Explicit effect |
| --- | --- |
| `--clear-selection ID` | Clear the affected current selection; never another task's history. |
| `--cancel-deferral ID` | Cancel that target's stored hold, including an expired record. |
| `--detach-from-sequence ID` | Detach this withdrawing member from its captured source sequence. |
| `--acknowledge-gate ID` | Consent to the reported changed effective delivery scope. |
| `--reopen ID` | Reopen exactly the named affected successful claim, preserving its old evidence. |

These names convey consent, not authorization to bypass validation. A target not
requiring that effect is an error. The complete request must also reconcile
incoming planned dependents and whole units. All effects use one proposal and
publication protocol; they are not a script that runs several CLI mutations.
New planned creation without an off-plan transition retains the existing `add`
gate checks; users must reconcile already closed scopes before ordinary add.
The contract oracle's abstract fresh-planned creation witness describes an
explicit new-commitment proposal, not an added obligation to rewrite all legacy
`add` records or allocate planning history for implicit-default authoring.

## Success, errors and streams

Retain the version-1 CLI envelope. JSON success is one object on stdout and no
incidental stderr; expected errors are one object on stderr with empty stdout.
Standard terminal-control escaping and one terminating newline still apply.
Pure no-op success has `changed: false`, no new decision event, and no persistent
preview ID. Applied success contains canonical `tasks`, per-task before/after and
actually changed IDs, recorded event identity, explicit actions, current selection
and `completion_evidence: false`. Archived and historical results retain captured
provenance. Requests do not invent HEAD, timestamps or completion assertions.

Dry-run uses the existing preview envelope and `can_apply`; its complete proposed
changes match the actual validated proposal. The fixed machine summary
`tests/fixtures/planning_dispositions/contract.json` and the reason table below
record the chosen vocabulary. Production 24.03 owns serialization using the
existing envelope writers, not a new parallel output format.

| Existing error family | Planning reason/examples | Normal error exit |
| --- | --- | ---: |
| `invalid_arguments` | malformed operands, `duplicate_target`, `reason_required`, `invalid_reason`, irrelevant associated actions | 2 |
| `invalid_data` | `unknown_disposition`, `disposition_type`, duplicate JSON, mixed unit, history mismatch, invalid active off-plan state, activated cycle | 2 |
| `unknown_identity` | missing target, prerequisite, source member, or destination | 2 |
| `unmet_prerequisites` | `incoming_commitment`, prohibited required-to-optional dependency | 2 |
| `conflict` | `gate_target`, `retired_target`, `partial_unit`, missing reconciliation, stale revision/retry, incompatible placement, changed reason without amendment | 2 |
| `recovery_pending` | another unfinished durable operation | 2 |
| `io_error` | expected I/O failure; retain existing conservative publication/recovery details | 2 |
| `interrupted` | actual host interruption, not a planning disposition | 130 |

Reasons are structured under error details, not inferred from English text.
Application failures retain `publication: not-started` where established or the
existing conservative `may-have-started` status otherwise. Quiet closed-pipe exit
behavior remains unchanged. Contract-only reason names do not change today's
runtime errors before their owning implementation lands.

## Inspection fields, filters and truthful empty views

Every task/detail/context/tree/sequence/inventory row exposes `disposition`
separately from lifecycle `state`, `complete`, optional `enabled`, readiness,
selection and deferral. Live off-plan status labels are `unplanned` and `rejected`;
their lifecycle is still pending, not done or removed. `selectable` is false,
effective delivery/gate membership is empty, and their raw identity/organization
and explicit relationship metadata remain inspectable. Historical rows use the
captured value, not a projection of the present. Decision/history views show all
prior reasons, amendments, reconsiderations and cycles with distinct provenance.

Extend `status` with a repeatable `--disposition planned|unplanned|rejected`
filter. `status --disposition unplanned` is the review inventory;
`status --disposition rejected` is the separate decision register. Distinct filter
categories compose with AND; multiple values in one category compose with OR,
consistent with existing inventory semantics. Do not overload lifecycle `--state`.
Apply full counts, filtering, stable sorting and then pagination; return detached
objects. Include removed rows only according to existing inventory selection,
with their historical disposition and no current delivery membership.

The default overview and generated pending view must display live counts for all
three dispositions, and an explicit **Unplanned review** section listing its IDs
and titles until planned or rejected. This section is not an implementation
forecast. For large inventories show a non-silent continuation link/command and
full count. Rejected decisions have their own visible count and discovery command,
not implementation TODO, unplanned review or successful DONE. Do not hide
unplanned records merely because the delivery forecast is empty.

`disposition_counts` count live task identities, including gates, not sequence
containers; their sum equals the live task total. Preserve lifecycle pending/done
counts and add planned-pending, review and rejected counts explicitly. Forecast
pending counts refer to their authorized **planned** scope, not all unchecked
off-plan definitions. No runtime field may suggest that rejection implemented a
feature. Gate scope withdrawal does not automatically close a sequence.

For a tracker with only two live ordinary items, `01.01` unplanned and `01.02`
rejected, the reviewed contracts are:

| View | Exact semantic outcome |
| --- | --- |
| Default status | No planned implementation work; unplanned review 1 (show 01.01), rejected decisions 1 (discoverable register). Not “all work implemented.” |
| Review inventory | Only 01.01, pending/unplanned, no delivery membership or selection. |
| Rejected inventory | Only 01.02, pending/rejected, retained reason and history. |
| `plan` / `plan --ready` | Empty implementation forecast/ready list, separate off-plan counts; no deferred fallback. |
| `next --json` | Successful version-1 envelope with `task: null`, `selection_status: "no-planned-work"`, `review_count: 1`, `rejected_count: 1`. |
| `next --id` | Exactly `no_task\n` on stdout, empty stderr, exit 0. |
| `plan --id` | Exactly `no_task\n` on stdout, empty stderr, exit 0: no *planned* pending candidate. |
| `plan --id --json` | Successful forecast envelope, empty forecast and planned-pending count zero, same truthful off-plan counts. |

`no_task` is a narrow absence-of-implementation-candidate token, **not evidence
that all retained features were delivered**. Update future help accordingly. Never
append review IDs or prose to ID-only stdout. A genuinely blocked/deferred planned
head retains existing strict-next errors; advisory `plan --id` with authorized
planned work but no recommendation retains exit 3. All-planned empty/completed
trackers retain their existing success/status contracts. Optional off-plan items,
extreme priorities, exhausted/expired waits and forecasts of any length must not
create a fallback recommendation. Human/JSON summaries can communicate review
needs without changing machine ID streams.

Task 24.05 implements [actual rendering, pagination and historical field integration](PLANNING-INSPECTIONS.md).
The fixture projection only asserts scope exclusion, counts and the empty-view
wire examples above; it is not a replacement scheduler or proof of installed UI.
