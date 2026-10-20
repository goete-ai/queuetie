# Typed entity prerequisites

Task 31.07 adds explicit boundary references to the existing `requires` and
durable `after` lists. There is one scheduler, one gate checkbox and the native
completion journal. No providers, tests or task descriptions are executed.

## Reference grammar

| Spelling | Boundary |
| --- | --- |
| `task:01.01:completion` | One task's completion, with its native work-unit prerequisites. Task aliases are accepted on input and stored as canonical IDs. |
| `sequence:build:implementation` | Exact current ordinary members, including their units and real prerequisites. A closing gate is excluded unless an implementation member actually requires it. |
| `sequence:build:acceptance` | The final declared gate in that sequence. Ungated/empty sequences cannot supply acceptance. |
| `milestone:foundation:acceptance` | That milestone's associated gate and exact scope. |
| `release:v1:acceptance` | That release's associated gate and explicit scope. |

All three components are required; boundaries have no implicit default. Names
are lowercase kebab-case, in separate typed namespaces. Titles are display text.
Legacy task IDs, aliases on authoring input, and `G12` gate-group shorthand keep
their existing meanings. A bare token is never inferred to be a container.
Missing, retired, wrong-kind and malformed targets fail. A typed task reference
cannot use gate-group shorthand. No gate is synthesized.

An empty implementation expansion is reported with `empty: true`, an empty
target list and no acceptance claim. Inspection's `complete` reports completion
of the expanded graph; it is not a substitute for recorded gate acceptance.
Published acceptance inspection additionally reports `acceptance`, distinguishing
pending, unknown historical, current accepted and stale claims. Staged previews
report proposed scope and impact without treating a proposal as recorded evidence.
Earlier gates in an ordered sequence remain actual prerequisites when later
implementation members depend on them.

A dependent container always means **its acceptance gate**. It does not add
prerequisites to all implementation members. An ungated sequence cannot be a
dependent container. To constrain implementation starts, name member tasks.
Copied member prerequisites do not reach members added later. An explicit
`start` boundary, stored once and inherited by every current and future member,
is planned as [37.01](../TASKS.md#todo-37-01). It is not implemented yet.

## CLI and shared callables

Existing `add`/`edit` task, milestone and release prerequisite fields accept
typed targets. The `prerequisites` command addresses all dependent boundary
kinds without looking up their gate IDs:

```bash
./queuetie prerequisites milestone:foundation:acceptance \
  --requires task:09.01:completion --dry-run --json
./queuetie prerequisites sequence:build:acceptance \
  --after milestone:foundation:acceptance --dry-run --json
./queuetie prerequisites task:10.01:completion \
  --requires release:v1:acceptance --dry-run --json
./queuetie prerequisites sequence:build:implementation --json
./queuetie status 10.01 --dependencies --json
```

Supply the preview's `revision` with `--expected-revision` when applying the
same request. Without assignments, the command inspects exact targets, captured
membership/binding, full prerequisite closure and unfinished blockers, including
external blockers. An empty `--requires` or `--after` explicitly clears that list.
Only supplied lists change. Repeated exact assignments are a no-op.

`queuetie.references.inspect(tracker, reference)` returns detached inspection
data. `queuetie.prerequisite_ops.change_prerequisites(root, request, *,
request_file=None, expected_revision=None, dry_run=False)` returns the proposed
or published `Tracker` and detached report. Supply exactly one request object or
separate UTF-8 JSON file; `"-"` means stdin. Files are acquired before locking and
their project/output bindings revalidated under the native writer lock.

## Different assignments in one final graph

`prerequisites --request-file proposal.json --dry-run --json` accepts:

```json
{
  "edits": [
    {"dependent": "milestone:foundation:acceptance", "requires": []},
    {"dependent": "release:v1:acceptance", "requires": ["milestone:foundation:acceptance"]}
  ]
}
```

There must be 1–1000 edits within the 1 MiB JSON input limit. Each names one
dependent and complete replacement `requires` and/or `after` lists. Duplicate
resolved dependents fail, including two spellings of the same gate. All edits
are staged against one source generation and the final graph is validated once;
valid edge reversals do not publish an intermediate cycle. This operation edits
prerequisites only. It does not imply lifecycle consent or general Group 28
heterogeneous authoring.

The [native delivery proposal](MILESTONE-REORGANIZATION.md) also accepts typed
prerequisite lists in `delivery.gates`. Its keys may name an acceptance boundary
instead of a gate ID. A simultaneously proposed milestone gate binding resolves
against the final declaration, and a prerequisite can name a milestone created
in that proposal. Existing exact obligation, acknowledgement, reopening,
selection and withdrawal decisions remain required. The same transfer writer,
receipts and recovery own publication.

## Scope, freshness and evidence

Metadata retains typed intent, not a second editable expansion list. Graph edges
retain the native `requires`/`after` reason plus `typed KIND REFERENCE` provenance.
Multiple references to one endpoint preserve distinct reasons without duplicate
edges. Unit contraction, optional restrictions, off-plan validation and cycle
witnesses use the existing graph.
Typed references on unplanned/rejected ideas remain dormant and do not adopt an
acceptance contract or create delivery obligations.

Previews expose `references` and `reference_changes`: exact membership, resolved
gate, units, transitive prerequisites and blockers. The prerequisite-only review
token binds all managed inputs and the exact request. Transfer/model/editor
capture also binds affected typed scope. Revalidation under the writer lock
refuses changed aliases, membership, gate bindings and other captured inputs.
Removing a referenced container fails until references are explicitly edited;
there is no silent rename or name reuse. Title-only changes are inert for claims.

Changed bindings or prerequisite closures expose completed consumers, including
ordinary tasks and downstream claims through pending nodes. Ordinary authoring
requires explicit reopening first. Delivery/sequence transfers preview and
compose the exact native correction set. Old completion cycles remain retained;
new acceptance never rewrites the old scope or evidence.

Typed acceptance targets require current recorded acceptance, not merely a
historical checkbox. Referenced sequence gates and gates consuming typed scope
use native frozen acceptance, including nonblank evidence, the same completion
receipt and exact retry/recovery. Existing unscoped historical completions are
not retroactively certified: explicitly reopen and accept the reviewed boundary.
A `task:G41.1:completion` reference deliberately requests ordinary completion.

Version-3 acceptance snapshots retain typed intent, exact expansions, provenance,
prerequisite closure and any sequence root boundary alongside the existing unit,
contract and completion-cycle evidence. They are checked against their frozen
graph, not today's names. Schema-1/2 snapshots and state schemas 2–9 remain
readable without rewriting. No new tracker state schema is introduced. Native
cycle identity and retained scope distinguish old and renewed claims; imported
history still has explicitly unknown provenance.

## Publication and verification limits

Prerequisite-only authoring replaces TASKS once and then publishes TODO and
configured reading views through the normal publisher. It never writes DONE or
selection state. If a derived write fails after TASKS succeeds, the authoritative
edit remains; inspect it and run `sync`. An exact assignment retry is a no-op,
not a repair of stale generated views. Native multi-file atomicity limits remain.

Focused tests cover all endpoint pairs in both directions, gated/ungated/empty
sequences, units, aliases, cycles, final-graph bulk edits, stale reviews, completed
claims, scope retargeting, frozen evidence, CLI parity, CRLF/custom paths and
native interruption/recovery. Follow [the verification scope policy](TESTING.md).
Full-suite, installed-package, platform and release qualification remain separate
31.05/G31.1 obligations. No runtime release version is changed by this increment.
