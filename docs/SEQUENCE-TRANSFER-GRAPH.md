# Complete sequence-transfer graph analysis — 25.03

**25.05 adapter update:** the [public `move` command and Python API](SEQUENCE-MOVE-CLI.md)
now expose this engine with bounded explicit input, shared reviews, typed reports
and safe completion. The original implementation scope recorded below is retained;
sequence-wide qualification is recorded by 25.06 and
[acceptance by G25.1](SEQUENCE-MOVE-ACCEPTANCE.md). The staged scope descriptions
below retain the responsibilities of each original implementation increment.

Task 25.03 extends the [ordinary atomic transfer engine](SEQUENCE-TRANSFER-ENGINE.md)
with complete post-transfer dependency and delivery-claim analysis. The runtime
entrypoints remain the internal `transfer_tasks` and `propose_transfer` Python
functions. Public adapters are 25.05 work. Package version remains 0.20.1 and
transfer receipts remain schema 9.

This layer validates **which explicit decisions are needed**, without publishing
lifecycle decisions itself. Task 25.04 owns composing gate acknowledgement,
reopening, selection changes and planning transitions into the same recoverable
write. A preview with exact consent may have `decisions_valid=true` while
`can_apply=false`: it is a valid decision set, not permission for the current
membership-only writer to perform unsupported associated actions. No changed
acceptance claim is silently retained, reset or accepted.

## One complete candidate graph

The proposal removes all targets from their validated source positions before
inserting the ordered block at the requested destination position. Analysis then
uses **every resulting sequence**, not two independently valid list edits.
Sequence adjacency is recomputed; explicit `requires` and `after` metadata,
numeric groups, organizational parents, IDs and joint-unit identities are not
rewritten. The existing tracker graph validator contracts joint units and checks
cycles, optional-policy dependencies and gate rules on that complete candidate.

Structural failures remain failures, not automatic repair instructions. Unknown
identities, duplicate memberships, partial joint-unit requests, mixed-disposition
units, sequenced multi-member units, off-plan delivery members, optional-policy
violations and closing-gate displacement are refused before publication. Cycle
errors retain `invalid_data` and now carry `details.reason=dependency_cycle`
and an ordered `details.cycle` witness. Each witness entry names its task,
prerequisite and edge kinds; `details.explicit_edges` repeats the entries with
an explicit kind, which the message also names first (47.02, see
[format](FORMAT.md#prerequisites-ordering-and-gates)). Error classification never
guesses from the English message or relabels unrelated invalid-data errors as cycles.

`dependency_changes` reports effective before/after edges plus added/removed
edges, including whether an edge is explicit, adjacency-induced, or a delivery
gate obligation. `target_contexts` reports each moved task's unchanged group,
parent, raw dependency lists, effective edges and numeric-group gate membership.
A task moved to another sequence does not become a member of that sequence's
numeric group or acquire a different organizational parent.

## Gates and completion claims

A gate's acceptance context contains three independent components:

- Planned implementation members of its numeric group.
- Earlier gates in that group when it is the final numeric-group gate.
- The ordered implementation list of each sequence that it closes.

`gates` is the exact set whose acceptance context changes. These gates require
explicit acknowledgement even when they are pending; removing a source
obligation is not invisible just because no completion record exists yet.
`gate_effects` also exposes relevant unchanged numeric-group obligations, changed
effective dependencies, before/after completion, and retained closure records.
Consequently a numeric-group gate may need reopening because a prerequisite
changes without itself requiring an acceptance-context acknowledgement.

The analyzer finds completion claims made invalid by the resulting graph,
including completed members following a pending sequence prefix. It treats
changed gate contexts and invalid completed claims as roots, traverses reverse
edges in the **union of the old and new graphs**, and computes the necessary
completed correction set to a fixed point. This retains obligations carried by
removed adjacency edges. Traversal continues through pending intermediates;
completed downstream claims do not disappear from impact merely because an
intervening task is pending. Joint-unit members inherit external prerequisites,
but internal requires links do not become blanket peer-reopening instructions.

A proposed correction is validated against the complete graph and gate/prefix
rules without changing the captured tracker. `completed_impact` includes each
required reopened identity, root and dependency-path witness, before/after done
state, direct causes when applicable, and original completion records. Path
edges identify whether they existed before, after, or in both graphs.
`downstream_completed`, `impact_roots` and `affected` make the impacted inventory
available without consulting a derived UI string. Historical closure and
completion entries are neither removed nor rewritten.

`completed_prefixes` describes each changed or corrected sequence in its **final
proposed order**. `before` applies the original completion set to that final
order; `after` applies the hypothetical correction set. A violation names both
the completed task and the first pending prerequisite. These are validation
projections, not published completion changes. A nonblank rationale is mandatory
when any completion claim needs reopening; missing rationale raises
`reason_required` with the affected correction information.

## Selection and exact consent

Selection is assessed after hypothetical reopening, not merely against the
original done set. `current_selection` contains the original selection, its
hypothetical result, blockers before and after, newly missing blockers and
`requires_clear`. Clearing is required when the selected task is reopened or
new blockers appear. A pre-existing blocker on an otherwise unchanged retained
selection is not a reason to silently clear it during a no-op. This does not
allow a new selection to bypass prerequisites.

The normalized `required_actions`, `missing_actions` and `unexpected_actions`
compare exact canonical identity sets for `acknowledge_gates`, `reopen`,
`clear_selection` and `cancel_deferrals`. Aliases resolve before comparison;
duplicate aliases/IDs, omissions and excess actions are not accepted. Ordinary
membership transfers preserve deferrals and require no cancellation action.
`correction_reason` carries the required rationale, and
`graph_validation.hypothetical_corrections` distinguishes a valid corrected
candidate from an unchanged lifecycle. `completion_evidence` is always false:
administrative analysis is not proof of delivered work.

The original 25.03 membership-only writer refused companion publication even
with exact consent. The current [25.04 composition layer](SEQUENCE-TRANSFER-COMPOSITION.md)
uses this graph analysis to publish exactly the approved planning, gate, selection,
hold and reopen effects together. Missing or excess actions still return
`reconciliation_required` without publishing an intent. No implicit dependency
removal, destination choice, planning promotion or completion cascade is performed.

## Freshness and durable compatibility

Preview and the locked writer run the same proposal/validation path. Successful
ordinary application exposes the same graph and gate diagnostics as its preview.
Previews are detached, provider-free and read-only: they reserve no UUID,
request key, lock or state generation.

New review tokens bind affected gate definitions, affected completed task bodies,
relevant graph connections and retained history in addition to the 25.02
membership inputs. Changed gate text, changed scope, newly connected downstream
work or a changed affected completion claim invalidates the review. Edits to a
genuinely independent gate or task remain acceptable. The writer checks again
under its existing exclusive lock before publication; the existing optimistic
revision and durable recovery guarantees still apply.

The token hash has a domain-separated graph-contract field. The exact older
25.02 hash algorithm is retained for recognizing existing review tokens,
receipts and pending intents. A newly issued token cannot fall back to the old
algorithm and accidentally omit the added bindings. A not-yet-applied older
token is still subject to the **current** validation rules.

An already durable 25.02 intent is different: recovery verifies its recorded
original revision, reproduces the previously authorized membership-only proposal
and preserves its original event and signature. That narrowly verified recovery
path retains 25.02's treatment of pre-existing ordinary completed claims and
selection blockers; it does not authorize a new request to omit a required
25.03 correction. Exact settled retries preserve the retained receipt and check
its current postconditions without inventing a historical graph-impact record.
A settled retry remains byte- and timestamp-preserving. A recovery may serialize
JSON object keys in a different order while preserving every state value, epoch,
receipt and completion record; key order is not journal history.

## Executable qualification

`test_sequence_transfer_graph.py` runs independently expected 25.01 cases against
real parsed projects and adds diamonds, contracted-unit/opposing cycles,
optional policy, native completed gates, old/new graph paths, pending
intermediates, current selection, completed prefixes, metadata preservation,
exact decisions and no-change cases. Inherited specification fixtures and tests
are not rewritten to match the implementation.

`test_sequence_transfer_graph_freshness.py` checks gate-body and graph revisions,
independent edits, intervening lock acquisition, exact retries and genuine
25.02 fixtures produced by executing the immutable prior source. Their provenance
is in `tests/fixtures/sequence_transfer_graph/README.md`; legacy imported done
claims are not presented as managed completion evidence.

`test_sequence_transfer_graph_integration.py` runs the same six-case scenario
against source Python, fresh/reused launchers in paths containing spaces, and a
wheel built offline from an extracted source distribution and installed without
source imports. Existing transfer input, publication, corruption and real
reader/writer tests retain ownership of durable writer guarantees. Complete
execution results and native task tracking are under
`verification/task-25.03/`. This qualification does not close later compound
publication, public API, platform or sequence acceptance tasks.
