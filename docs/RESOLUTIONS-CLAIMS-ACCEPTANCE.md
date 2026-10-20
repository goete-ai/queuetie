# Typed resolutions and task claims acceptance review — G36.1

This review covers Group 36 at `0b3753367f2d3015827407632ec289a92a469455`
(`36.02: completed`), after both required members have recorded completion.
[TASKS.md](../TASKS.md#todo-g36-1) owns the gate decision and
[DONE.md](../DONE.md) owns its eventual completion evidence. This review leaves
native gate completion to the later hook. The [testing scope policy](TESTING.md#choose-the-verification-scope)
governs evidence reuse; inherited run_tests/new_tests guidance does not waive
explicit acceptance.

## Members and evidence

| Member / completion commit | Delivered contract | Applicable evidence |
| --- | --- | --- |
| [36.01](../TASKS.md#todo-36-01), `8704ef1` | [Optional typed rejection resolutions](REJECTED-AUTHORING.md#typed-non-success-resolutions-3601), canonical replacement links, failed-attempt evidence and explicit amendments. | Its 16 final resolution cases all passed again in 36.02's integrated 368-case run. Original member evidence records 316 distinct focused passes; those older regression results retain their original provenance and are not a new gate-wide suite result. |
| [36.02](../TASKS.md#todo-36-02), `0b37533` | [Cooperative claims and leases](CLAIMS.md), atomic unit acquisition, UTC expiry, claim-aware selection and retained administrative history. | Its current evidence combines 368 focused passes and three connected installation cases: source, fresh/reused launcher and offline sdist-built installed wheel. The resolution cases above are included in these 371 distinct cases, not added again. |

Native history contains exactly one intact completion cycle per member:
`a37caf110bf747bd822bd6b50a70a883` for 36.01 and
`cff9e0dac5ad4a8abd5e0c8a16827385` for 36.02. Both have nonempty recorded messages
and matching native ledger/journal digests. The gate audit binds their current
definitions, messages, cycle IDs, evidence-file hashes and relevant input hashes.

## Requirement crosswalk and regression ownership

| Requirement | Concrete outcome and verification |
| --- | --- |
| Non-success closure stays separate | All five kinds round-trip through rejected creation, transition, CLI, supported Python API, history and register. Existing untyped rejection rendering remains valid. Resolutions never add DONE, delivery/gate membership, success, selection or recommendations. `test_rejection_resolutions.py` owns the typed cases; existing rejected authoring/register/reconsideration/lifecycle owners retain legacy coverage. |
| Validated links and attempt evidence | Duplicate/superseded links resolve live aliases to canonical non-gate IDs; self, unknown, retired and gate targets refuse publication. Links survive title/alias edits; rejected/retired replacements produce snapshot-derived warnings. Notes/messages support failed attempts without counting as completion. Refusal, rename, warning, evidence and archive/restore cases verify these boundaries. |
| Explicit amendments, review and recovery | Changing a kind, target or evidence requires amendment; changing a reason also requires reason amendment. Register kind filtering precedes paging. Exact retries preserve allocation/identity and reject stale review or conflicting keys. Creation, transition and amendment are interrupted before/after every publication boundary, recover once, preserve DONE and refuse rehashed forged semantics. |
| Independent cooperative claims | Validated claimant tokens are explicitly unauthenticated. Claim/renew/release/takeover use native CLI/Python writers; only planned pending selectable work can be acquired, joint units are indivisible, and gates retain selection prerequisites. Claims do not alter planning, completion, deferral or global selection. `test_claims.py` owns these cases and the API/shell owners cover their public adapters. |
| Atomicity, expiry and handoff | Real competing processes pause at lock barriers: exactly one wins and the typed loser publishes zero files. SIGKILL leaves the lease retained; controlled UTC checks establish live before, reclaimable at/after the deadline. Expiry reads write nothing, and subsequent mutation materializes its stable event. Live takeover needs force plus reason. `test_claims_recovery.py` owns races, killed claimants and each command's interrupted publication. |
| Scheduling and history remain truthful | Default next/plan semantics remain unchanged; claimant next explains skipped live leases and ignores global current. Snapshots freeze the clock. Complete/reject/remove explicitly end claims, including combined transfer/bulk rejection; reopen/reconsider/restore retain history without reacquisition. Completion/recovery, transfer/composition, bulk, snapshots and workflow modules passed in the integrated scope. |
| Features absent | The member's ten-row differential against pre-claims `8704ef1` is retained. This gate additionally compares the same complete next/plan results against pre-resolution-and-claim `ce9a0b7`: ten matches across current selection, waiting, joint work, completed prerequisites and optional inclusion. The fixture uses ordinary untyped rejection and unplanned intake. No claim state or typed resolution is authored. |
| Public examples and root preservation | This gate executes the Python example from each guide verbatim and all five CLI commands in the typed-resolution example/amendment blocks in disposable projects. Canonical links, typed register results and claim preview/apply work, and DONE remains unchanged. Root TASKS/DONE match the completed-member commit; only the native gate selection changes current/history state. Group 32 remains unplanned. |

## Connected source, launcher and wheel evidence

The four recorded launch scenarios each retain 40 actual CLI receipts and
supported API calls. Each connects concurrent acquisition and refusal, a selected
task with independent claimants, joint acquisition/renewal, forced handoff,
explicit release, native completion, failed-attempt rejection, reconsideration,
removal/restoration, reopening, SIGKILL/expiry/takeover, frozen snapshots and a
final strict generated/evidence check. Rejection ends a claim while preserving
its failed-attempt resolution and prior successful cycles.

Source and installed-wheel cases passed in 8.022416s and 14.840299s. The initial
installation aggregate remains failed because the launcher test driver lacked
the copied source import path. After that local harness fix, only its affected
case ran: both fresh/reused launcher scenarios passed in 53.068s, retaining
bootstrap marker bytes/mtime and source manifests. The two unchanged passing
cases are reused; the failed aggregate is not relabelled as a passing run.

The wheel was built offline from a verified sdist after requirements-dev.txt
installation. Input hashes/modes and installed site-packages origins were checked;
there was no PYTHONPATH, runtime dependency or dependency download in installation.
Its recorded SHA-256 is
`7ef13fe38082609261722b545af81f32139a8e59b9a310f750e5720080bd6ac9`;
the sdist is
`f3c555922a23e4e5447cc5f0995268b3107d7667aa34a4eee35e49d2e1640552`.
These qualify the recorded behavioral generation, not a new final release artifact.

The gate audit validates original command envelopes, one race winner/zero-write
loser, scenario assertions, final strict-check receipts, artifact hashes and the
successful launcher repair. Current runtime, tests, fixtures, scripts, configuration,
dependency inputs and scenario hashes match 36.02's final manifest. Its
source/wheel results precede only the unexecuted launcher-method repair; that
method has its own later pass. Subsequent member completion, gate selection and
this prose review do not change executable scenario inputs.

Exact prior commands and results remain in the native member messages and
[36.01 evidence](../verification/task-36.01/README.md),
[36.02 evidence](../verification/task-36.02/README.md). The gate's additional audit
and structural commands, full differential outputs, example receipts, input/provenance
bindings and preservation checks are in [gate evidence](../verification/task-G36.1/README.md).
No connected launch-form check is missing, so those valid scenarios need no rerun.

## Decision and limits

Both members satisfy their native criteria with applicable passing checks and no
unacknowledged regression within this scope. The additional feature-absent
differential and public-example checks pass. G36.1's review requirements are met;
native gate completion remains an explicit later action.

This change adds prose and navigation only. No new behavioral test, full suite,
baseline suite, package build, provider/minimum-Python/platform matrix or final
release audit is needed. Structural UTF-8/link/anchor/whitespace checks, evidence
bindings, root preservation and native strict generated/evidence validation cover
the documentary change. The two small additional integration audits address the
specific review questions above without repeating member qualifications.

API version 1 and package 0.21.0 remain unchanged. This review neither plans
32.01–32.03 nor accepts container start barriers, other gates or broader release
scope. Historical failures and release audits in [TESTING-PLAN.md](TESTING-PLAN.md)
remain separate and are not cleared by these focused results. Any broader
acceptance that includes those failures still requires its own repair and current
qualification. No external prerequisite or unresolved acceptance-scoped failure
was identified for G36.1.
