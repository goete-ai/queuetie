# Milestone contract examples — 31.01

These examples review the [normative contract](MILESTONE-CONTRACT.md), not working
milestone commands or parser fixtures. `A -> B` means **A requires B**. Braces
denote an unordered membership set; square brackets denote actual sequence
order. All IDs below are illustrative existing tasks, not additions to this
repository's backlog. Unless stated otherwise, tasks are planned, pending,
nonoptional, unheld, unsequenced and have no other prerequisites; new gates are
explicitly scoped. Task blocks never move or change identity in these examples.

## Independent work, order and classification

| Definition | Value |
| --- | --- |
| Milestone `interface` | Members `{02.07, 09.03}`, gate `G42.1` |
| Milestone `storage` | Members `{04.08}`, gate `G42.2` |
| Labels | `02.07` and `04.08` both have `backend` |
| External implementation dependency | `09.03 -> 04.08` |
| External acceptance dependency | `G42.1 -> G42.2` |

Derived membership edges are `G42.1 -> 02.07`, `G42.1 -> 09.03` and
`G42.2 -> 04.08`. Initially `02.07` and `04.08` are independently ready;
`09.03` waits for `04.08`. Reversing the `interface` member list changes nothing.
The shared label creates neither scope nor order. The two scoped gates sharing
`42` acquire no final-group relationship. `04.08` has only owner `storage` even
though `interface` depends on it and its gate.

After `04.08` completes, `09.03` can start before `G42.2` is accepted. After
both interface tasks complete, interface implementation is complete but its
gate still waits for storage acceptance. Accepting `G42.2` makes `G42.1` ready,
not accepted. It needs its own evidence and explicit completion.

As a separate variant, put `02.07, 09.03` in sequence `ui-path` in that order.
Now `09.03 -> 02.07` is a real additional predecessor edge. Moving either task
to a different milestone does not remove that edge. Removing the shared label
also leaves every dependency and owner unchanged.

## Whole units and adoption

Unit `codec` contains live tasks `05.01` and `05.02`, with `05.01` already done.
Milestone `codec-delivery` must contain `{05.01, 05.02}`, not just unfinished
`05.02`. It has gate `G43.1`. `05.02 -> 04.08` applies through the existing unit
rules; that dependency does not move `04.08` out of `storage`. Internal
`05.02 -> 05.01` as `requires` is permitted; internal durable `after` is not.
Neither member can be an individual step in a sequence while this is a joint
unit. Transferring only `05.02` to another milestone is refused.

Consider an adoption preview with these additional records:

| Record | Expected ownership result |
| --- | --- |
| Pending `06.01`, in milestone `cleanup` | One owner, valid. An indefinite hold does not change that. |
| Pending `06.02`, in no milestone | Missing owner; adoption cannot publish. |
| Pending `06.03`, in both `cleanup` and `polish` | Duplicate owner; explicitly choose one. |
| Pending optional `90.01`, in no milestone | Missing owner despite default forecast exclusion. |
| Completed historical `00.01`, in no milestone | Exempt while complete; no invented milestone history. |
| Unplanned `06.04` and rejected `06.05` | Review records, not missing delivery owners. Neither can join current membership without fresh planning. |
| Retired `06.06` | No live scope; historical records remain. |

Adoption succeeds only after fixing the missing/duplicate owners and any split
units. No label or numeric group is used to fill the gaps. Adding a new planned
task afterward needs an owner in the same authoring proposal; capturing an
unplanned idea still needs none. Outside project adoption, unrelated unowned
legacy work remains allowed. Creating a milestone alone does not adopt the policy.

To withdraw `06.01`, explicitly unplan or reject it with rationale, reconcile
dependent commitments, remove it from `cleanup`, and acknowledge/reopen affected
gates as required. Merely deleting its membership would leave an invalid unowned
commitment. Withdrawal does not complete the cleanup gate.

## Historical work and reopening

Historical `00.01` is complete with a legacy record lacking a cycle identity.
Adding label `foundation` changes classification only. Including it in new
milestone `foundation-review` with gate `G44.1` makes implementation complete and,
with no other requirements, the gate ready. It does not accept that gate or
rewrite the original record. A new explicit acceptance freezes `{00.01}` and
its known legacy evidence with unknown cycle provenance honestly marked.

A later milestone `reuse-review` can include the still-completed `00.01` and
record its own acceptance at `G44.2`. Neither claim says `00.01` was implemented
twice or that either milestone existed when the implementation was completed.

Reopening `00.01` under adopted ownership requires an explicit decision, such
as moving current membership solely to `repair-foundation` with gate `G44.3`.
Remove it from the other current member sets; explicitly add `G44.1 -> G44.3`
and `G44.2 -> G44.3` to retain their repair acceptance obligations. Explicitly
reopen affected completed gates and release consumers through the old/new graph
impact. Their old snapshots continue to
contain `00.01`; they do not count as current duplicate owners. Keep original
completion evidence. Completing the repair records a new task cycle; reacceptance
records new gate cycles. Reopening a previously unowned historical task similarly
needs an owner; it cannot keep the completed-work exemption while pending.

## Gate composition

Milestone `feature` owns `{07.01}` with gate `G45.1`.

| Additional gate requirements | Result |
| --- | --- |
| None | After `07.01` completes, `G45.1` is ready; nonblank gate evidence is still required. |
| Verification task `08.01` | Gate waits for both tasks; verification has its own owner/evidence. |
| Verification tasks `08.01` and `08.02` in sequence `[08.01, 08.02]` | Both are explicit prerequisites; sequence order adds `08.02 -> 08.01`. Neither task completion accepts `G45.1`. |
| Milestone `verification`, members `{08.01, 08.02}`, gate `G46.1` | With `G45.1 -> G46.1`, the independent verification tasks and their own gate must finish before feature acceptance. |

These are alternative configurations, not four simultaneous definitions. Under
adoption the verification tasks each need one owner, even in the sequence case.
They can use a shared milestone; no gate contains another task definition. An
empty milestone's gate similarly remains pending and requires explicit evidence.

## Typed endpoints and captured expansion

Let sequence `build` be `[10.01, 10.02, G47.1]` with a deliberately scoped closing
gate, milestone `ship` have gate `G48.1`, and release `v1-0` have gate `G49.1`.
Each row is an independent proposal; combining rows still requires cycle checks.

| Declared relationship | Expanded requirement and consequence |
| --- | --- |
| `11.01` requires task `10.01` completion | `11.01 -> 10.01`; does not accept `build`. |
| `11.01` requires sequence `build` implementation-complete | `11.01 -> {10.01, 10.02}`; preserve `10.02 -> 10.01`, exclude final `G47.1` as a direct endpoint. |
| `11.01` requires sequence `build` acceptance | `11.01 -> G47.1`; ordinary completions alone are insufficient. |
| Milestone `ship` requires task `11.01` completion | `G48.1 -> 11.01`; ship's independent members can start. |
| Sequence `build` requires milestone `ship` acceptance | `G47.1 -> G48.1`; not an added start barrier on `10.01`. |
| Release `v1-0` requires milestone `ship` acceptance | `G49.1 -> G48.1`; one graph, no release status flag. |
| `11.01` requires release `v1-0` acceptance | `11.01 -> G49.1`; reject if the resulting closure also requires `11.01`. |

Every container-to-container pair resolves its dependent to its gate and its
prerequisite to the declared boundary. An ungated `[10.01, 10.02]` can supply
implementation completion but not acceptance or a dependent container boundary.
For `[10.01, G47.2, 10.02, G47.1]`, implementation expansion still has ordinary
endpoints `{10.01, 10.02}`, but `10.02` genuinely requires intermediate `G47.2`
through the sequence. Excluding gates as direct endpoints never erases real order.

A preview referring to `build` captures the exact list and closing gate. Appending
`10.03` or retargeting an alias before applying it makes the affected revision
stale. A later explicit scope edit shows the expanded-edge delta and corrects
completed consumers before publication. Old accepted evidence keeps the old
list. Deleting/recreating a same-named sequence cannot retarget those claims.

## Legacy gate conversion

Start with legacy group 12: planned members `{12.01, 12.02}`, gates `G12.1` then
`G12.2` in catalogue order, and an external task `13.01 -> G12.2`. Before conversion:

```text
G12.1 -> {12.01, 12.02}              group implementation
G12.2 -> {12.01, 12.02}              group implementation
G12.2 -> G12.1                      final group gate
13.01 -> G12.2                      explicit requires
```

Deliberately split into `parser` with `{12.01}`/`G12.1` and `adapter` with
`{12.02}`/`G12.2`. A reviewed preservation choice produces:

```text
G12.1 -> 12.01                      milestone parser
G12.2 -> 12.02                      milestone adapter
G12.2 -> G12.1                      explicit acceptance prerequisite
13.01 -> G12.2                      unchanged explicit requires
```

The preview lists the lost direct implementation edges, each destination owner,
and the implicit final edge replaced by an explicit edge. `12.02` is now accepted
by adapter instead of parser; that change needs explicit scope acknowledgement.
`13.01` still waits for both milestones transitively. Omitting `G12.2 -> G12.1`
without a deliberate replacement/withdrawal decision is refused. If the caller
intends independence instead, the removed acceptance obligation and its consumers
must be explicitly reconciled, including release coverage; independence is never
inferred from different milestone names.

In a partial conversion of only `G12.1`, remaining legacy `G12.2` still has group
implementation scope. It needs an explicit `G12.2 -> G12.1` replacement because
scoped `G12.1` no longer participates in automatic legacy ordering. If only the
final gate of a three-gate group is converted, show any new earlier-gate edges
on the remaining final legacy gate as well. Review them or convert affected gates
together; a local edit may not hide the group-wide effect.

If either converted gate was complete, reopen it and affected completed consumers
explicitly, preserving all old evidence, then record new scoped acceptance.
Matching checkboxes alone cannot manufacture a conversion-time historical claim.
Other legacy groups and their implicit edges stay unchanged. Later adding
`12.03` affects a remaining legacy group gate but neither scoped membership set;
legacy closed-gate guards still apply. Changing an actual sequence still requires
its own deliberate edit.

## Release coverage and earlier acceptance

Release `v1-0` declares commitments `{parser, adapter}` and has gate `G50.1`.
With the preceding converted graph, requiring adapter acceptance at `G12.2`
also reaches parser acceptance at `G12.1`. Both commitments are covered; each
implementation identity is counted once. If the milestones are instead independent,
`G50.1` must require both acceptance gates to cover both commitments. Requiring
only implementation task `12.01` does not cover parser acceptance.

A task-based release commitment to historical `00.01` must name which acceptance
it claims if both foundation-review and reuse-review currently include it.
Ambiguity is an error, not permission to pick either completed gate.

Release `v1-1` declares new milestone `search` with gate `G51.1` and has gate
`G50.2`. Explicit prerequisites are `G50.2 -> G51.1` and `G50.2 -> G50.1`.
Search work can start independently. Even after search acceptance, v1-1 waits
for v1-0 acceptance. Once both prerequisites are accepted, `G50.2` still needs
its own evidence and completion. Shared prefix `50` and version-like names
create no edge; without the explicit earlier-release prerequisite there is no
version ordering.

A future milestone `analytics` creates no obligation for either release. Adding
search to v1-0's declared commitments without adding a reachable search gate is
a coverage error, even if its current gate prerequisites are done. Editing parser
after v1-0 acceptance must expose affected v1-0/v1-1 claims for explicit correction;
their old snapshots retain the old members, cycles and evidence. A view filtered
to search still explains any wait on outside-filter `G50.1`.

## Legacy-format compatibility

This inventory defines preservation obligations, not a claim that a new reader
has been implemented or qualified. Existing accepted variants compose; invalid
or unsupported formats are not newly admitted. New metadata is absent in every
legacy example, so there is no ownership adoption or scoped acceptance.

| Supported input/example | Required preservation and regression owner |
| --- | --- |
| Canonical Markdown tasks with `[ ]`, `[x]` or `[X]`, dotted children, numeric gate IDs and canonical anchors | Retain checkbox/identity, group scope and file order; dotted IDs do not imply parents. [Catalogue format](FORMAT.md), [workflow tests](../tests/test_workflow.py). |
| Required four-field metadata; optional labels, aliases, parent, model override and disposition | Absent disposition remains planned; absent model request remains absent. Preserve explicit defaults, Unicode, multiline JSON, LF/CRLF, descriptions and fenced inert examples. [Catalogue parser](../src/queuetie/catalogue.py), [disposition storage tests](../tests/test_disposition_storage.py). |
| String `requires`/`after`, including `G12` gate-group shorthand; joint units; optional policy schema 1 | Preserve expansion to the group's gates, durable order, unit inheritance and optional restrictions. No conversion to a milestone or typed reference on read. [Tracker](../src/queuetie/tracker.py), [workflow tests](../tests/test_workflow.py). |
| Sequence blocks with only `items`; empty, ungated and final-gate sequences | Preserve predecessor edges, completed prefixes, closure and `--epoch`/`--series`. [Sequence tests](../tests/test_sequences.py), [sequence guide](SEQUENCES.md). |
| State schema 2: current/deferrals/selections | Preserve real or null Git provenance and old untagged commit waits. No ownership or completion ledger is invented. [State validation](../src/queuetie/tracker.py). |
| Schema 3: removed/pending-removal | Exact archived blocks and retirement identities remain reserved; a pending receipt still requires recovery. [Removal state](../src/queuetie/removal_state.py). |
| Schema 4: completions/pending-completion | Preserve cycle order, digests and evidence-first recovery. [Journal](JOURNAL.md), [completion state](../src/queuetie/completion_state.py). |
| Schema 5: lifecycle/pending-lifecycle | Preserve correction identities, archived snapshots and completion positions; no new acceptance is inferred. [Lifecycle state](../src/queuetie/lifecycle_state.py). |
| Schema 6: deferral events and tagged waits | Preserve indefinite, commit and UTC-date records, renewal histories and archive forms; elapsed waiting creates no commitment or acceptance. [Waiting](WAITING.md). |
| Schema 7: notes | Preserve exact note messages, request keys and lifecycle positions; notes do not become acceptance. [Notes](NOTES.md). |
| Schema 8: planning events/pending-planning, including creation receipt versions | Preserve decisions, reasons, captured legacy definitions, scopes and exact retry/recovery semantics. [Planning storage](PLANNING-DISPOSITION-STORAGE.md), [unplanned creation](UNPLANNED-CAPTURE.md). |
| Schema 9: sequence transfers/pending-transfer/sequence epochs; ordinary and composed events/receipts | Preserve container incarnations, linked planning/correction events, review versions and recovery. [Transfer engine](SEQUENCE-TRANSFER-ENGINE.md), [composition](SEQUENCE-TRANSFER-COMPOSITION.md). |
| Expanded state or optional schema-1 `planning_evidence` compact storage | Reconstruct identical ordered logical evidence, including pending/compound records; never reinterpret marker-like user data. [Storage tests](../tests/test_state_storage.py), [integration tests](../tests/test_state_storage_integration.py). |
| Handwritten journal, old digest-only/date-only records, modern cycle records, explicit omitted-evidence records | Retain exact bytes and known/unknown provenance; strict checks may still reject unmanaged completion. No retrospective scope snapshots. [Journal](JOURNAL.md). |
| Existing Plymux catalogue/state/journal, custom paths and optional generated views | Keep legacy meaning, warnings, policies and history without writing on reads. [Adoption guide](EXISTING-PROJECTS.md), [retained fixtures](../tests/fixtures/plymux/), [configuration](CONFIG.md). |

Later qualification must check old-only and mixed legacy/scoped projects with
byte/mtime preservation, unchanged graph/evidence meaning, read-only refusal of
pending receipts and exact native recovery. Inspect copies of retained fixtures;
never rewrite historical fixtures to make the new model pass.

## Contract review coverage

| Task 31.01 requirement | Review examples |
| --- | --- |
| Stable unordered scope, derived prerequisites and explicit external requirements | Independent work; whole units; unchanged IDs and blocks throughout. |
| One gate with zero to N verification prerequisites | Gate composition, including independently accepted verification. |
| Prospective primary ownership, historical exemptions and reopening | Adoption inventory; historical work; complete-unit moves and withdrawal. |
| Typed completion/acceptance boundaries and one graph | Endpoint table; intermediate gate; stale expansion; cycle refusal. |
| Opt-in legacy migration and explicit final-edge replacement | Two-gate before/after, partial conversion and completed-gate correction. |
| Frozen scope/evidence and releases requiring earlier acceptance | Historical/repeated cycles; v1-0/v1-1 and omitted coverage. |
| Every currently supported legacy format remains readable | Compatibility inventory, schemas 2–9 and both evidence storage forms. |

Review of these examples and structural documentation checks is sufficient for
this design-only task. It is not runtime, full-suite, installed-package or release
acceptance; those remain the later tasks named in the contract.
