# Delivery migration and release workflow qualification — 31.05

The connected [scenario](../tests/milestone_workflow_scenario.py) exercises the
milestone, acceptance, reorganization, release and typed-reference operations in
one disposable project. It runs through both source and installed entrypoints.
It never migrates this repository's own completed gates or modifies its tracker.

The [G31.1 acceptance review](DELIVERY-ACCEPTANCE.md) maps the required members
to current evidence and records the integration decision and its limits.

## Adopt ownership and migrate deliberately

Start by inspecting existing task definitions, joint units, actual sequences,
external prerequisites and retained completion history. A legacy gate still
accepts its numeric group; a final group gate also waits for earlier legacy
gates. Merely naming a milestone or release does not convert those relationships.

In the scenario, `12.01` and `12.02` form one joint unit blocked by external
`09.01`; `03.01` already has historical implementation evidence. Legacy gates
`G12.1` and `G12.2` initially cover the group. The real verification sequence
`checks` orders `04.01` before its closing gate `G44.1`.

One `move --request-file` proposal converts both legacy gates and establishes:

| Milestone | Gate | Exact implementation members |
| --- | --- | --- |
| `red` | `G12.1` | `03.01`, `12.01`, `12.02` |
| `blue` | `G12.2` | `04.01`, `12.03` |

The proposal explicitly replaces the old final-group edge with
`milestone:red:acceptance` on blue's gate. Each removed numeric-group obligation
names its destination milestone. Review the native preview's ownership, gate
closures, edge reasons, sequence order and required actions; supply exactly the
decisions you intend, then apply the same request with its captured revision.
An omitted obligation or extra correction is a refusal, not implicit consent.
See [the proposal format](MILESTONE-REORGANIZATION.md).

Membership does not move task blocks or reorder the verification sequence.
Historical `03.01` remains complete with its original cycle and message; its new
milestone still requires separate acceptance. Transfer the whole joint unit,
including completed partners, whenever changing its current owner.

Ownership is prospective and explicit. `edit --milestone red --ownership report`
adopts catalogue-wide diagnostics; it exposes the unowned external prerequisite
and downstream consumer without assigning them automatically. Required ownership
can be adopted only after all pending ordinary commitments have exactly one
complete owner. The [foundation guide](MILESTONES.md#prospective-ownership-policy)
and its regression cases cover enforcement and repair. The connected example
uses report policy deliberately; its warnings disappear once that unowned work
finishes. Existing projects default to ownership `off`.

## Keep implementation and acceptance distinct

Release `v1` declares red and blue as commitments. Its explicit prerequisites
must cover both milestone acceptance gates, along with any required verification
sequence. The scenario first omits blue's gate and checks the missing-gate
diagnostic, then supplies the exact typed acceptance references.

Both reference directions use the native graph:

- `milestone:red:acceptance` depends on `task:09.01:completion`; this constrains
  red's gate. It creates no additional start barrier on every member.
- Ordinary `06.01` depends on `release:v1:acceptance`.
- `12.03` depends on `sequence:checks:implementation`, expanding ordinary `04.01`
  and its real prerequisites. Completing that expansion does not accept `G44.1`.

The native `prerequisites` command and `change_prerequisites` callable produce the
same preview and captured revision. See [typed references](ENTITY-PREREQUISITES.md).
Completing members makes a milestone ready; it does not complete its gate.
Premature release completion and evidence-free scoped acceptance are refused.
Accept the verification gate, both milestone gates, and the release explicitly
with actual evidence. Only then is the downstream consumer ready.

## Withdraw, correct and recover without replacing history

Before initial acceptance, the example withdraws `12.03` through one combined
proposal: remove its membership, name both direct and consuming release
obligations, provide the native unplanned transition and rationale, and explicitly
cancel its retained hold. Removing a dependency alone is not withdrawal. The
task's identity and description remain available in the review inventory.

After accepting the release and completing its consumer, move the entire
completed pair from red to blue. The preview exposes the exact claims requiring
reopening: `G12.1`, `G12.2`, `G43.1` and `06.01`. Implementation and the independent
verification gate remain complete. Earlier messages, cycles and frozen snapshots
remain historical evidence; the changed current scopes are pending.

The scenario interrupts the native callable after authoritative TASKS publication.
Ordinary reads diagnose pending recovery. Native `sync` completes the same
transfer and its explicit correction; retrying the exact keyed request is then
write-free and retains that operation identity. A stale revision cannot publish.
Reaccepting the revised scopes creates new native cycles while retaining every
earlier snapshot. Per-file atomicity and derived-view recovery retain their
[existing limits](MILESTONE-ACCEPTANCE.md#recovery-and-qualification-limits).

## Reproduce source and installed examples

From the repository root, using a supported Python:

```sh
python3 -B scripts/test.py --pattern test_milestone_workflow.py

# Build checks need the declared developer requirements in an isolated venv.
python3 -m venv build/milestone-qualification-env
build/milestone-qualification-env/bin/python -m pip install -r requirements-dev.txt
build/milestone-qualification-env/bin/python -B scripts/test.py \
  --pattern test_milestone_workflow_installation.py
```

The installed check copies stable maintained inputs, builds an sdist, verifies
every delivered input's hash and mode, extracts it, and builds the wheel from
that extraction. Installation uses `--no-index --no-deps` in another fresh venv.
The delivered scenario runs from outside the checkout with no `PYTHONPATH` and
asserts that the callable originates in the installation's `site-packages`.
It also strictly checks the extracted shipped tracker and verifies source
preservation. No credentials, model execution or network service is used by the
workflow; only preparing the build backend may need package access.

Each run prints seven phases and native command exit statuses. Alongside the
workflow it runs 32 retained compatibility cases in the selected interpreter:
state schemas 2–9 and legacy prose headings, compact/expanded planning storage,
legacy journal/provenance formats, genuine prior transfer generations and recovery,
and the unchanged 391-task Plymux catalogue. Reads preserve bytes and mtimes;
absent metadata retains old graph semantics and does not adopt ownership or
invent acceptance. Old binaries reading newly introduced formats are outside
this backward-reading contract.

## Regression ownership and evidence limits

`test_milestone_workflow` owns the connected source example;
`test_milestone_workflow_installation` owns the installed artifact boundary.
Milestone/domain/CLI, acceptance, typed-reference and delivery-report modules own
individual endpoint, ownership, scope and evidence rules. Reorganization and
transfer publication modules own every interruption stage, concurrency, retained
record validation and exact retries. Graph, lifecycle, planning, journal,
state-storage and reading-view modules retain their shared regressions.

The shared callables documented in the feature guides are the current native
operations. Group 28 owns the supported general Python facade and heterogeneous
catalogue API; this workflow neither depends on its gate nor claims that facade
has shipped. It reuses these domain operations instead of adding another planner.

Follow [the verification scope policy](TESTING.md#choose-the-verification-scope)
and reuse unchanged member evidence. This is integration qualification on the
actual executing host/runtime, not a full-suite result, platform matrix, exact
release-bundle audit or acceptance of G31.1. Historical unrelated failures in
[the testing follow-up record](TESTING-PLAN.md) remain separate evidence
obligations wherever a broader acceptance includes them. The runtime release
version is unchanged by this qualification increment.
