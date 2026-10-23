# Cooperative claims and leases (36.02)

Claims coordinate several agents working on one local backlog. A claim records a
named **claimant**, an indivisible work unit and a UTC lease deadline. Claims are
separate from planning disposition, completion, deferral and retirement. Taking a
claim never plans, selects, completes or holds work, and it produces no DONE entry.
Milestone delivery ownership retains its existing meaning.

Claimant names are **not authenticated**. Any cooperating caller can supply a
claimant token; there is no identity verification or access control. A force flag
records an explicit handoff, not a security privilege. This feature supplies no
remote coordination, task execution, scheduling engine or automatic assignment.

## Take and manage a claim

```sh
./queuetie next --claimant agent.alpha --json
./queuetie claim task-alias --claimant agent.alpha --lease 30m --dry-run
./queuetie claim task-alias --claimant agent.alpha --lease 30m --request-id attempt.1
./queuetie renew task-alias --claimant agent.alpha --lease 15m --request-id renewal.1
./queuetie release task-alias --claimant agent.alpha --request-id release.1
./queuetie takeover task-alias --claimant agent.beta --lease 30m --request-id takeover.1
./queuetie takeover task-alias --claimant agent.beta --force --reason "Explicit reviewed handoff"
```

The default lease is one hour. Durations are positive integers with `s`, `m`, `h`
or `d` suffixes (such as `30s`, `15m`, `1h`, `1d`), at most 30 days per request.
Renewal adds the requested duration to the **existing deadline**, guaranteeing an
extension. Release accepts no duration. Claimant names are 1–128 ASCII characters:
an initial letter/digit, followed by letters, digits, dots, underscores, colons or
hyphens. Reasons use the existing 16,384-byte UTF-8 bound, reject blank/invalid
text and preserve internal Unicode. A forced live takeover requires a nonblank
reason. Names, aliases and numeric/dotted/gate IDs keep their normal validation.

Only live planned, pending, selectable work can be acquired. Optional work still
requires explicit optional inclusion. Gates use the same prerequisite, waiting
and ownership rules as `select`. Prerequisites remain authoritative after
acquisition: a claim never makes blocked or deferred work selectable.

Each joint unit receives one lease covering **all pending members**. Any pending
member addresses that same lease. Completed members are not acquired. Release
the lease before adding/removing members through unit edits. The first member's
completion explicitly ends the whole lease; the remaining pending members can
then be claimed together under a new lease. This preserves the existing
single-task completion/evidence contract.

`claim` refuses any retained lease, including an expired one, with
`conflict` / `claim_conflict`. Use `takeover` to replace it. `renew` and `release`
require the recorded claimant; a mismatch is `claimant_mismatch`. Expired leases
cannot renew (`claim_expired`), but their claimant can explicitly release them.
`takeover` needs no force when expired; replacing a live lease requires both
`--force` and a reason. Missing leases report `claim_missing`. These are ordinary
typed errors before publication, not selection or completion assertions.

## Clock, expiry and inspection

Lease eligibility uses the injectable `clock.now_utc()` boundary, with aware UTC
datetimes and second-resolution recorded timestamps. The snapshot captures its
clock once. A lease is live strictly **before** `expires_at`; it is expired and
reclaimable **at** that instant and afterward. There is no environment-variable
clock override or background expiry worker.

```sh
./queuetie status task-alias
./queuetie status task-alias --history --json
./queuetie plan --ready --json
```

Status, inventories, ready/forecast rows and `next` add an optional `claim` object:
`claim_id`, latest `operation_id`, `unit`, canonical `tasks`, `claimant`,
`acquired_at`, `expires_at`, plus derived `status: active|expired` and `reclaimable`.
The project summary lists retained leases in `claims`. Claim-free items retain
their previous report shape. History adds a separate chronological `claim_history`
with claim, renewal, release, expiry, takeover and native termination events;
each has `completion_evidence: false`. The underlying completion/lifecycle
history remains intact. Every read is provider-free and writes nothing.

Expired leases are never silently deleted. Their retained record stays visible
until explicit release, takeover or native termination. If no subsequent writer
has materialized expiry, history derives a stable `expire` event at the exact
deadline, marked `source: lease-clock`. The next relevant mutation retains that
same expiry identity once before the replacement/release/termination. Reading
expiry creates no event or schema write. TODO lists stored deadlines and points
to live status for expiry; it does not become stale solely because a lease expires.

## Selection, next and planning

`select`/`current` retain the project-wide single-agent workflow. Claim commands
neither set nor clear selection; selection does not acquire a claim. Default
`next` retains strict declared ordering, prerequisite, deferral and current guards
and ignores claim ownership when choosing work, while showing a claim if present.
`plan` keeps its advisory ranking and annotates claims; leases never supply graph
edges or hypothetical completion. Projects that never use claims retain identical
default `next` and `plan` results.

`next --claimant NAME` skips units actively claimed by other claimants and reports
each skipped unit in `claim_skips` with reason `claimed-by-other` and the lease.
Human output explains the skip (stderr for ID-only output). It allows this
claimant's own units and expired leases, and ignores the global current selection
so independent claimants can coordinate. It keeps the ordinary first-unclaimed
prerequisite/deferral guard; it is not a new scheduler. A result is a candidate,
not a reservation: the following `claim`/`takeover` is the atomic acquisition.

If every eligible unfinished candidate was skipped, `next --claimant` returns
`selection_status: all-claimed`, explains the leases and exits 3. JSON remains a
successful read envelope on stdout. `--id` emits no task ID or `no_task` in that
case. An actually drained authorized queue retains the normal `no_task` behavior.

## Claim-aware lifecycle actions (45.04)

By default `select`, `defer`, `undefer` and `done` ignore claims, as above:
another claimant's work can be selected, deferred or completed, and completion
ends that lease. A client that should respect claims opts in by naming its
claimant:

```sh
./queuetie select 01.01 --claimant agent.beta --json
./queuetie defer 01.01 --reason "Waiting on review" --claimant agent.beta
./queuetie undefer 01.01 --claimant agent.beta
./queuetie done 01.01 -m "Verified." --claimant agent.beta
```

```python
project.command("done_task", {"ident": "01.01", "message": "Verified.", "claimant": "agent.beta"})
project.command("select", {"ident": "01.01", "reason": "Picked up.", "claimant": "agent.beta"})
```

With `--claimant` (API argument `claimant`):

- **Another claimant's live lease** on any member of the work unit refuses the
  action with `conflict` / `claimed_by_other` before anything is written.
  - **CLI and API:** the error is the same. Its details carry `operation`,
    `task`, `claimant` and the full `claim` (lease identity, `unit`, `tasks`,
    `claimant`, `acquired_at`, `expires_at`, `status: active`).
  - **API only:** the error also has `publication: not-started` and
    `recovery: none`.
- **Admitted:** the caller's own live lease, an expired lease (as for
  `next --claimant`) and unclaimed work.
- **Leases are untouched:** the option never acquires, renews, releases or
  takes over a lease, so claiming and handoff stay explicit with `claim` and
  `takeover`. Completing still ends the unit's lease, as it always has. An
  admitted `select` or `defer` leaves the lease as it was, including an
  expired one.
- **Checked under the writer lock:** the check runs on the generation being
  changed, after the action's own lock is taken. So a lease claimed or renewed
  after an earlier review or preview is seen, and is never overwritten.
  - With `expected_revision`, any such claim change refuses the stale review
    first (`stale_revision`).
  - Without it, the guard itself refuses (`claimed_by_other`).
- **Every other rule still applies:** prerequisites, deferral, disposition,
  optional groups, joint units, gates, scoped acceptance and completion
  evidence. A completed task's exact retry stays idempotent.
- **Narrow scope:** the option guards a named task. `select --clear` and `sync`
  refuse it as `invalid_arguments`.
- **Notes are not guarded:** `note` records an observation, not a lifecycle
  action, so it has no `--claimant`, and anyone may note claimed work.

Claimant names remain unauthenticated cooperative tokens: the option prevents
accidental interference between cooperating clients, not access by a caller who
names someone else.

## Atomicity, retries, revisions and recovery

All four commands use the native project writer lock. Two contenders can inspect
the same earlier generation; only one can publish a lease. The loser receives a
typed conflict and writes no managed files. Claims are cooperative local state,
not a filesystem-wide transaction or protection against external file rewriting.

Each command supports `--dry-run`, `--expected-revision SHA256` and optional
`--request-id KEY`. A preview shows the before/after lease and canonical request,
reserves no UUID/key and writes nothing. Acquisition deadlines shown in previews
are estimates from the captured clock and are recomputed under the writer lock.
Renewal deadlines derive from the retained deadline. Tokens bind the whole
catalogue/state/configuration/policy/request generation and relevant lease phase;
expiry crossing the review/lock boundary invalidates the proposal. Unrelated
concurrent managed writes conservatively require a fresh preview.

Keys share the native project namespace with notes, planning and transfers/bulk.
An exact retry returns the original event without writes. Changed operands, a
different operation using the key or a later lease decision refuse reuse. A
read-only retry may inspect the same now-expired lease; it never restarts or
extends its lifetime. New renewals require new keys (or an intentionally unkeyed
new command).

Publication first persists `pending_claim` intent, then settles administrative
state and refreshes derived views. `sync` or the exact original command recovers
an interrupted intent with its original identity, including an unkeyed command
while intent remains pending. Once state is durable, `sync` repairs stale views
without appending another decision. Changed recovery inputs or inconsistent
receipt semantics are refused before writing. Inspections do not recover intents.
An uncertain unkeyed renewal after settled publication is a new renewal; use keys
when retry ambiguity matters.

Schema 10 adds `claims`, `claim_events` and `pending_claim` to native task state.
Legacy schemas 2–9 remain readable, preserve meaning and do not upgrade on read.
Only actual claim authoring adds claim state. Completion, withdrawal/rejection and
removal explicitly end an affected lease inside their existing recovery protocol,
with a deterministic `end` event linked to the native action. Reopening,
reconsideration and restoration retain history and do not revive a lease. No
claim event counts as successful implementation evidence or rewrites DONE.

## Python API and qualification

```python
from queuetie.api import Project

project = Project(root)
candidate = project.capture().next_task(claimant="agent.alpha").data
if candidate["task"]:
    proposal = project.command("claim_task", {
        "ident": candidate["task"], "claimant": "agent.alpha", "lease": "30m",
        "request_id": "attempt.1",
    }, dry_run=True)
    result = project.command("claim_task", {
        "ident": candidate["task"], "claimant": "agent.alpha", "lease": "30m",
        "request_id": "attempt.1",
    }, expected_revision=proposal.revision)
```

The supported facade also exposes `renew_claim`, `release_claim`, `takeover_claim`.
The native functions of those names (and `claim_task`) are exported from
`queuetie` and `queuetie.claim_operations`. The facade uses its normal captured
revision protocol; native functions accept the command preview's revision token.
Snapshots retain their captured clock and claim history until refreshed.

`test_claims.py` owns command/API, refusal, unit, snapshot and lifecycle behavior.
`test_claims_recovery.py` owns real competing processes/lock barriers, a killed
claimant, clock boundaries and each command's publication recovery. Its ten
complete default next/plan comparisons use a frozen baseline generated from
pre-claims commit `8704ef1`, across current, waiting, joint, completed, optional and
off-plan cases. `claims_scenario.py` connects real CLI/API/race/SIGKILL workflows;
`test_claims_installation.py` repeats it through source, fresh/reused launchers
and an offline sdist-built wheel with manifest/origin checks. Install
requirements-dev.txt for that explicitly required build. Focused qualification
does not establish full-suite, platform-matrix or release acceptance.

The [Group 36 acceptance review](RESOLUTIONS-CLAIMS-ACCEPTANCE.md) maps claim and
typed-resolution requirements to current member evidence, public examples and
the additional pre-feature compatibility audit. Native gate completion is explicit.
