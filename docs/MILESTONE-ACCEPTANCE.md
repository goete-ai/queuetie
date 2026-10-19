# Scoped milestone acceptance and corrections — 31.03

A milestone's completed implementation makes its gate ready only when the gate's
other prerequisites are satisfied. The gate still needs its own explicit `done`
and nonblank evidence. Queuetie records the caller's checks, outcomes, omissions
and limits; it does not execute or certify them. This extends the
[milestone foundation](MILESTONES.md) using the existing
[completion journal](JOURNAL.md) and [lifecycle corrections](LIFECYCLE.md).

## Review and accept

For an existing milestone `feature` associated with `G42.1`:

```sh
queuetie status --milestone feature --json
queuetie done G42.1 --message-file acceptance.md --dry-run --json
queuetie done G42.1 --message-file acceptance.md --expected-acceptance SHA256
queuetie status G42.1 --history --json
queuetie check --generated --strict-evidence
```

Replace `SHA256` with `completion.acceptance.revision` from the preview. A new
preview reserves no cycle and publishes nothing. The token binds the semantic
scope, prerequisite evidence and the gate's prior completion/correction position.
Changing members, contracts, applicable ordering, units, prerequisite cycles or
that position refuses the old request before publication. Titles, labels and a
permutation of unordered members do not change this semantic token. The editor
also binds scoped acceptance and transitive evidence in its captured revision.

The token is optional for an immediate completion: the writer captures and
validates the full claim under its native lock. Use the token to apply a previously
reviewed proposal. A sequence's closing-gate selector uses the identical operation
and restrictions. `--no-message` and the explicit omission placeholder are refused
for scoped acceptance, including through that selector. Zero additional
verification tasks still requires the gate's own evidence; several verification
tasks or other acceptance gates remain separate prerequisites.

The existing shared callable accepts the same operand:

```python
from queuetie.operations import done_task

preview = done_task(root, "G42.1", message="Focused checks passed.", dry_run=True)
revision = preview.preview["completion"]["acceptance"]["revision"]
done_task(root, "G42.1", message="Focused checks passed.", expected_acceptance=revision)
```

## One frozen claim per native cycle

Each new scoped completion adds a `task-acceptance` comment immediately before
its ordinary completion payload marker. It contains a version-1 snapshot and its
SHA-256 digest. The completion ledger adds only `acceptance_digest` to that
event. The snapshot is historical evidence; current membership stays in its one
catalogue definition. There is no acceptance checkbox or status store beside the
gate's existing checkbox, cycle ledger and journal.

The frozen snapshot retains:

- Milestone/gate identities, exact unordered members, whole unit membership,
  relevant sequence order, expanded edges and every edge reason.
- Entity and gate contract text, including prerequisite gate contracts, with a
  canonical semantic scope revision. Display titles and labels are excluded.
- Direct and transitive prerequisite/member evidence: exact native cycle and
  message digest, UTC/Git provenance and prerequisite acceptance digest where
  present. Legacy records use their retained digest with an unknown cycle;
  completed checkboxes without a record explicitly retain unknown evidence.
- Its own native gate cycle, evidence digest, UTC/Git provenance and reviewed
  acceptance revision. The evidence message itself retains its exact payload
  and existing digest rules.

The JSON comment escapes authored comment delimiters. Reads verify its digest,
event binding, prior gate history and referenced evidence. References continue
to resolve through retained task archives and later completion cycles. Removing
a snapshot, changing its event or deleting referenced managed evidence fails
validation. These hashes are consistency checks, not signatures against someone
who can rewrite all project files.

Current state schemas 2–9 remain supported. New events extend the existing cycle
record without upgrading a state on read. Completion receipts use version 2
only for a new scoped snapshot; existing version-1 receipts keep their original
recovery behavior. Old journals, payload digests, compact/expanded state and
unknown historical provenance keep their meaning. No read invents a snapshot
from today's membership or reinterprets an earlier checkbox as new acceptance.

## Current acceptance and retained history

`status --milestone` separates implementation completion, gate prerequisite
readiness, selection eligibility and acceptance. Its `acceptance` object reports
`pending`, `accepted`, `stale` or `unknown`, the current scope revision, an apply
revision, current cycle and applicable frozen snapshot. An accepted gate's apply
revision is the original claim's token, permitting an exact retry. A reopened
gate is pending; earlier snapshots remain in its ordinary `status --history`.

`unknown` identifies a completed scoped gate from an older writer with no frozen
snapshot. `check` exposes `unknown-scoped-acceptance` without manufacturing or
discarding its historical claim. Existing strict evidence requirements still
reject missing managed member evidence. A new acceptance can include historical
implementation while honestly retaining unknown member provenance.

A snapshot whose scope or prerequisite evidence no longer matches is `stale`.
`check` and completion refuse it until explicit correction. An exact `done` retry
with the same text cannot bind that text to changed scope or append another
cycle. Reads and history preserve all earlier evidence.

## Explicit corrections

Inspect `status ID --impact` or `reopen ID --reason TEXT --dry-run --json`, then
name every affected completed consumer with the existing `reopen --also` syntax.
For example, reopen a milestone gate and its completed consumer before revising
the contract:

```sh
queuetie reopen G42.1 --also G43.1 --reason "Review changed acceptance contract"
queuetie edit --milestone feature --description-file revised-contract.md
```

Ordinary member/unit/sequence/dependency edits inspect semantic scope changes and
traverse the old and new graphs before permitting publication. Pending
intermediates cannot hide completed consumers. Native sequence transfers expose
required reopen actions even when changed ordering has only completed
prerequisites, and record those explicit corrections through their existing
receipt. Reacceptance records a new cycle; every previous snapshot and message
remains intact.

Reopening implementation exposes all dependent completed gates. Complete joint
units and prospective ownership rules still apply. Label/title changes and
association of already completed work with a new milestone do not reopen that
implementation, rewrite its original evidence or historically accept a new gate.
New future work is not appended to an earlier milestone implicitly.

Withdrawal and retirement cannot silently remove current members or prerequisites.
First reopen affected claims and explicitly revise current membership and
dependency obligations through the existing native operations. A membership edit
can retain an obligation as an explicit gate prerequisite until the caller's
separate edge correction; native disposition changes retain their rationale and
retirement retains the archive. Frozen snapshots continue to refer to the old
member and its old evidence. Do not bypass whole-unit/ownership checks or treat
an edge removal alone as a planning withdrawal. Atomic multi-milestone placement,
obligation transfer and withdrawal use [31.06's combined proposal](MILESTONE-REORGANIZATION.md).

## Recovery and qualification limits

The native protocol writes durable intent, journal evidence, checkbox, final
state and generated views in that order. The receipt carries the new snapshot
and exact before/after identities. Recovery reconstructs the scoped claim from
that generation and verifies its references before publishing. An exact retry
or `sync` finishes the same cycle; a different message/revision or changed
captured file is refused. Other readers/writers diagnose pending publication.
After final state publication, `sync` can repair stale generated views. Existing
per-file atomicity limits still apply.

Focused source coverage is in `test_milestone_acceptance.py` and
`test_milestone_acceptance_cli.py`, alongside existing milestone, journal,
completion/recovery and lifecycle suites. Follow [the testing scope policy](TESTING.md).
These checks do not establish full-suite, installed-package, platform or release
acceptance. [Release definitions and coverage](DELIVERY-REPORTS.md) extend native
acceptance in 31.04. [Typed references](ENTITY-PREREQUISITES.md) add schema-3
scope bindings and sequence acceptance through the same journal and recovery.
Broader integration retains its subsequent Group 31 task owner.
