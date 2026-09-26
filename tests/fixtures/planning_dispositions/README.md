# Planning disposition contract fixtures (24.01)

These are **test-only abstract witnesses**, not a TASKS parser, state-file format,
provider corpus, new public CLI implementation, or successful completion records.
Normative rules: [planning dispositions](../../../docs/PLANNING-DISPOSITIONS.md),
[storage](../../../docs/PLANNING-DISPOSITION-STORAGE.md),
[CLI/reporting](../../../docs/PLANNING-DISPOSITION-CLI.md).

`contract.json` records fixed vocabulary, authority, reason and empty-scope rules.
`storage.json` retains raw JSON, including malformed/duplicate representations.
`transitions.json` gives independently authored input worlds, requests and accepted
or refused results. `reports.json` fixes visibility/eligibility expectations.
`cli.json` fixes new syntax and collisions without executing it. JSON escapes are
intentional; the decoded values preserve Unicode and invalid-input witnesses.

The reference `tests/planning_disposition_contract.py` accepts the small world
format only. IDs, optional groups, units, raw relationships, sequences, current
selection, stored holds, existing success text and abstract decision history are
explicit. `placement` contains either `group-only` or a final sequence list to
witness the effect of a fresh insertion; it is not a user-facing general batch
language. `actions` contains exact reconciliation ID sets. Captured source
bindings are represented by `revision`; real capture/revalidation belongs to
24.03. An `ordinal`/`cycle` is a deterministic witness, never an invented timestamp,
Git hash, UUID or execution claim. Creation of a planned task in this abstract
proposal models explicit commitment; it does not change legacy default `add`.

The oracle checks effective planned dependency graphs and exclusion. It does not
reimplement the advisory scheduler or strict sequence selection. Its field
`implementation_candidates` means only scope candidates, not ready or authorized
execution. Off-plan constraints remain invariant under optional inclusion.
Published expected results never come from invoking the oracle. The retained
`verification/task-24.01/prepare_fixtures.py` authors the transition/storage/report
JSON with explicit expectations; CLI examples are hand-authored. Its deep copies
prevent one edited example from mutating another example's input.

`tests/test_planning_disposition_contract.py` discovers each fixture separately
and adds independent cross-fixture/retry/identity/history invariants. All accepted
cases assert no false success, no lost definition/old history, detached results
and no off-plan gate/recommendation inclusion. All refused cases assert untouched
input world and request. Later owners must exercise these same witnesses through
adapters to the production APIs, with real Markdown/state files and failure
boundaries. Oracle results alone do not close 24.02–24.06 or public workflow gates.
