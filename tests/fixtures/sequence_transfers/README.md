# Sequence-transfer contract witnesses — 25.01

These fixtures and their oracle are **test-only design witnesses**. They specify
future atomic transfers; they do not implement a transfer writer, CLI command,
provider operation, recovery transaction, or successful delivery. The normative
contract is [SEQUENCE-TRANSFERS.md](../../../docs/SEQUENCE-TRANSFERS.md).

`contract.json` freezes request vocabulary, consent ordering, omission/null rules,
and the existing error-code families with stable transfer reasons.
`transfers.json` contains 27 small abstract worlds and 111 independently expected
cases: 37 complete proposals, 8 incomplete consent proposals, and 66 typed
refusals. Each case has a unique ID, coverage tags, an input world reference,
an explicit request, and a literal expected outcome. The fixture authoring used
fixed design values without importing or invoking either the oracle or runtime
to manufacture an expected result. Shared worlds reduce repetition without
turning expected outputs into computed answers.

The input vocabulary reuses 24.01's test-only world: explicit task definitions,
numeric IDs, parents, raw relationships, units, optional policy, sequence lists,
current selection, stored holds, and retained abstract history. The revision
string and receipt ordinal are **symbolic witnesses**, not native hashes, UUIDs,
Git commits, timestamps or fabricated execution evidence. Current completion
flags and earlier successful-cycle text remain independent. Abstract history is
checked for retention; this corpus does not replace schema-8 history validation.

The [helper](../../sequence_transfer_contract.py) reuses only the earlier
test-only graph/world vocabulary. `propose(world, request)` returns one detached
complete proposal, including gate contexts, raw versus effective dependencies,
old/new membership and exact required/missing/unexpected actions. Structural or
graph errors raise a typed refusal. Missing or extra supported consent returns
`can_apply: false`; the proposed value is inspectable and can be abandoned without
changing inputs. `apply_witness` consumes that same proposal once and projects a
detached abstract receipt; it performs no I/O and has no second validation path.
Neither function is a production API.

The [maintained tests](../../test_sequence_transfer_contract.py) discover one
`TransferFixtures.test_<id>` method per frozen case. They assert code and reason,
untouched input world/request, exact consent sets, complete preview effects,
retained task identities/raw metadata/history, unique membership, preserved
containers and retained relative order. Successful completion cannot be created
by a transfer. Additional `TransferContractInvariants` methods exercise keyed
replay versus stale unkeyed source bindings, latest reason amendments, exact
addressed-history binding, independent progress, no-op key reservation,
source/group/parent distinctions and detached values.

Coverage includes cross-sequence move, attach, detach, reorder, explicit aliases,
ordered multi-source batches, positions after extraction, omitted/empty/null
inputs, unknown/empty sequences, changed source bindings/revisions, pending and
closed closing scopes, completed prefixes, retained numeric/final-group gate
obligations, selection, expired holds, requires/after diamonds, optional-policy
edges, partial/full joint units, and explicit planning/rejection companions.
Naming a complete multi-member unit still does not make its members valid
individual sequence steps. Gate tasks cannot be transfer targets. Moving a list
entry never renumbers a task, changes its parent, transfers numeric-group gate
ownership, automatically plans off-plan work, or accepts a delivery.

Run the focused witness suite with:

```sh
python3 -B scripts/test.py --pattern test_sequence_transfer_contract.py
```

Passing these tests qualifies the 25.01 contract only. Tasks 25.02–25.06 must add
production adapters, exact-byte publication and recovery tests, real process
barriers, public CLI/source/wrapper/wheel scenarios and final package evidence.
The existing advisory `plan` command and existing sequence operations retain
their current meanings. No later sequence item or gate is completed by this
corpus.
