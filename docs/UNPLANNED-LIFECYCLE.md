# Unplanned lifecycle preservation — task 26.04

Unplanned is an explicit planning disposition, not a temporary scheduling state.
Ordinary authoring, execution-history correction, retirement, restoration and
interchange must retain it until an explicit planning decision changes it.
This task extends recovery protection and qualifies those existing lifecycle
paths. It adds no new CLI verb and does not close the separate 26.05 end-to-end
qualification or G26.1 acceptance gate. The package remains 0.20.1.

## Authoring does not commit work

```sh
./queuetie edit idea-alias --description-file revised-scope.md --labels research
./queuetie note idea-alias --message "Observation for review, not completion"
./queuetie status idea-alias --history --json
./queuetie status --review
```

Descriptions, titles, aliases, labels, priorities, parents and raw model requests
are ordinary definition fields. Updating them preserves the native `unplanned`
metadata and existing planning decisions; it creates neither an implicit plan nor
a completion claim. Literal numbered IDs, including leading-zero components,
remain literal identities. Aliases resolve that identity rather than a new copy.
Model replacement/clearing follows the existing authoring validation policy;
unchanged opaque requests and lifecycle reads do not execute providers.

Notes are observations, with their own keyed retry semantics. They do not amend
planning rationale or the successful execution journal. A keyed note retry after
an uncertain state write appends once, and a later `sync` repairs stale derived
views without reverting an accepted description or later unrelated edit.

Editor drafts bind to the target's definition, lifecycle and applicable planning
decision. A remove/restore or planning round trip invalidates a stale draft even
when the final TASKS bytes are identical. An amended rationale also invalidates
it. Independent notes and edits to another task do not unnecessarily stale the
draft. Explicit model-validation work runs outside the writer lock; publication
rechecks the target generation instead of overwriting a concurrent commitment.

## Retirement is not withdrawal; restoration is not planning

```sh
./queuetie remove idea-alias --dry-run
./queuetie remove idea-alias
./queuetie status idea-alias --history
./queuetie restore idea-alias --dry-run
./queuetie restore idea-alias
```

Removal keeps the exact anchored definition in the archive and leaves a stable
retirement marker. It preserves disposition, literal ID, aliases, descriptions,
raw models, notes, planning decisions and successful cycles. The item is no
longer live review, but remains inspectable by its reserved ID or aliases.
Removal does not append a planning transition. It does not silently detach a
planned sequence member or grant permission to delete a parent alone.

Restoration returns the same definition at its unchanged marker, subject to the
existing whole-graph checks. An unplanned item can return under a closed numeric
group gate without becoming a gate obligation or reopening the gate. An actual
later plan still requires fresh placement and any named gate/reopen consent.
Repeated remove/restore cycles retain each archived definition. An exact restore
retry after later field edits never replaces those edits with the old archive.

Source CRLFs and definition bytes survive retirement/restoration. Existing modes
on catalogue, journal and state files remain unchanged. Configured paths,
including paths with spaces and optional review output, have the same guarantees
as default paths. Handwritten journal text and earlier completion cycles are not
rewritten to explain a newer planning decision.

## Dormant execution state and successful history

Imported old state may contain a raw selection or wait for an off-plan identity.
It is dormant: it does not make the task active, ready, selectable or forecasted.
An expired wait may be described as `reconsider now` in raw inspection, but time
passing does not plan the task. Read-only operations leave this historical state
untouched. Removing the item clears only its current selection and archives its
wait; restoring does not revive either. Other tasks' active selections and waits
are preserved. Explicit planning likewise does not resurrect earlier waits or
sequence placement.

`done` refuses unplanned work, including a retry payload matching old success.
An old completed off-plan definition can be explicitly reopened without becoming
planned: that corrects execution state, preserves disposition and retains DONE.
An actual new success requires explicit planning followed by a new completion
cycle. No lifecycle operation fabricates success or rewrites old successful work
into a planning decision.

## Interchange and snapshots

| Carrier | Meaning retained | Meaning not invented |
| --- | --- | --- |
| Catalogue-only adoption with `init` | Exact native disposition, definition, IDs, aliases and raw metadata | Missing planning decisions, note history and completion evidence remain unknown. |
| Complete project clone/adoption | Configured files, state, archives, planning events, notes and exact DONE history | Restoration in the clone does not change the original project. |
| Captured `Tracker` and rendered views | The captured current/historical distinction, decisions, source and journal bytes | Later restoration, planning or rationale edits do not leak into an older snapshot. |
| Read-only `compare` | Definition/disposition differences as separate fields from execution | An incoming catalogue is not an imported decision-history authority. |
| Older supported state/catalogue | A missing disposition remains planned; absent old provenance stays absent | No upgrade, new default metadata or fictional historical decision is written by a read. |

These are the existing adoption/comparison APIs, not a new import service. A full
project must be coherent; contradictory planning records or malformed native
metadata fail rather than being silently normalized. Copy the complete configured
project to retain history, not only TASKS. Captured readers use their captured
files rather than rereading the changing project during history rendering.

## Removal recovery now binds retained provenance

Earlier removal receipts recorded the task IDs and before/after catalogue hashes.
Those hashes protect the archived task blocks, but do not alone bind a validly
rewritten planning rationale, note, selection history or journal. Task 26.04 adds
a schema-2 **removal receipt** (not a new task-state schema) containing:

* the original exact catalogue identities and retiring IDs;
* the configured core path map and hashes of all unchanged configured managed
  inputs, including optional views and missing inputs;
* a digest of the entire accepted post-removal state, excluding the receipt
  itself, and an intent digest over all receipt fields.

Removal still uses the common writer lock and state-first publication. During
`sync` or original-command retry, recovery first reconstructs the accepted
catalogue from the exact archive. It then checks the bound paths, unchanged
managed inputs and retained-state digest before publishing anything. A changed
but structurally valid planning reason, note, history, configuration, policy,
journal or generated input conflicts without overwriting files. Restore the
accepted generation and retry; do not delete a pending receipt to hide the
conflict. Partial or malformed modern receipts are rejected.

A failure before the initial receipt write commits nothing. Either original
before/after catalogue is recoverable once the receipt is durable. Repeated
interruptions retain one accepted operation. After final state has cleared the
receipt, a failed derived-view write is repaired from current accepted state and
does not replay an old operation over newer edits. Readers, previews and unrelated
writes never secretly finish pending work. Restore retains its existing bound
correction recipe and exact generation checks.

Exact legacy three-field receipts remain supported with their original
catalogue-reconstruction and structural guarantees. Missing hashes cannot be
retroactively verified. Digests detect generation changes, not malicious authors
who can replace and recompute all records: they are not signatures. The writer
lock coordinates cooperating local POSIX processes; this is not database-wide
atomicity or a guarantee against arbitrary last-moment external file replacement.

## Reproduce qualification

```sh
python scripts/test.py --pattern 'test_unplanned_lifecycle*.py' \
  --json-report verification/local-lifecycle.json
python scripts/run_qualification.py --output verification/local-complete --workers 2
python scripts/check_planning_foundations.py --suite verification/local-complete
python scripts/check_sequence_moves.py --suite verification/local-complete
```

Use fresh report paths so earlier failures and evidence are retained. Run as an
unprivileged user on the supported POSIX environment, with the development build
dependencies installed. The new tests cover definition edits, repeated
retirement/restoration, closed gates, parents, aliases, legacy records, full and
catalogue-only adoption, historical snapshots, execution-cycle separation,
dormant waits, revision races, all remove/restore publication boundaries,
repeated interruptions, changed recovery inputs and real killed/competing writers.

The connected lifecycle scenario also runs through source, fresh/reused
launchers, and an isolated offline wheel built from a manifest-verified source
distribution. Its selected-installation worker checks provider exclusion with a
positive control and exercises interrupted removal and a refused provenance
rewrite before successful recovery. Existing test modules remain intact. See
`verification/task-26.04/` for the actual environment, complete per-case results,
retained development failures, input identities and native completion evidence.
