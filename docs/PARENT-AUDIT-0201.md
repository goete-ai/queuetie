# Parent-edge correctness and performance audit — 0.20.1

## Scope and self-hosted tracking

The input is the delivered 0.20.0 source bundle. This audit is tracked by queuetie
itself as **12.02**, with organizational children **12.02.01** (correctness),
**12.02.02** (performance), and **12.02.03** (qualification). Parentage alone
creates no scheduling edge: the qualification and acceptance prerequisites are
separately declared through `requires`. Definitions, progress notes, selections
and completion messages are maintained through the public CLI, with its JSON
transcript retained in `verification/0.20.1/workflow.jsonl`.

This is not a claim that all previously outstanding platform qualification has
finished. Existing tasks **07.01** and **G07.1** retain their acceptance criteria.

## Confirmed correctness repair

An external editor runs outside the writer lock. In 0.20.0, `--parent bucket`
was validated when the editor started but resolved again at publication. Another
writer could reassign `bucket` from parent A to parent B; the operation then
silently attached the edited or new task to B. The actual CLI reproduction is
retained in `verification/0.20.1/pre-fix-audit.log`, along with the other pre-fix
performance/contract expectations.

An editor revision now records the selected parent operand and its canonical
identity. Under the ordinary publication lock, a changed/missing binding produces
a `conflict` with parent-specific details and keeps the draft. No new edge or
edited description is published. An unrelated parent description change does
not invalidate the draft; the full current parent forest is still revalidated,
so concurrent ancestor changes cannot introduce a cycle.

## Existing edge operations explicitly verified

```
queuetie edit CHILD --parent PARENT    # Add or replace one organizational edge.
queuetie edit CHILD --clear-parent    # Remove that edge; keep both items.
queuetie edit CHILD --parent PARENT --dry-run
```

Self-parenting and indirect cycles reject the complete operation without partial
writes. Aliases resolve to canonical live IDs. A rejected replacement preserves
the existing parent. Detaching a node leaves its descendants attached to it and
updates their depths; it does not delete the subtree. Retrying an unchanged
assignment/clear is a byte-and-mtime no-op when derived files are fresh. A first
clear can normalize a stored `"parent": null` by omitting it; neither form creates
an edge.

An independent randomized reference model checks 90 parent mutations, including
rejected cycles and write-free previews, while a separate fixed dependency DAG
remains unchanged. Additional tests retain dependency blockers after clearing
a matching parent edge and reject mixed edits that invalidate completed work.
Inherited cycle, concurrent-writer, batch, archive/restore, editor and publication
recovery tests remain in the complete suite.

## Optimizations and their limits

**Batch catalogue construction.** Apply all replacements to one immutable source
by collecting its untouched spans and joining once. The old implementation copied
the complete catalogue per changed field. The new construction is linear in
source plus output size after sorting K replacements in O(K log K). A deterministic
copied-character test guards this property; CRLF, Unicode, untouched prose and
atomic final-graph validation are preserved.

**Completed-claim checks.** Parent, description, title, label, alias and priority
changes cannot add effective prerequisites. Skip before/after completion-edge
comparison for those edits, especially costly on large completed joint units.
A proposed Tracker still parses and validates the entire catalogue and both
independent graphs. Edits that include `requires`, `after` or `unit` retain the
full completed-claim check, including unnamed completed peers. No graph cache or
cross-call invalidation protocol is introduced.

**Deep-tree output.** Both `status --tree` and the generated hierarchy preserve
normal indentation through depth 16, then cap indentation at 32 spaces and append
an exact `(depth N; parent ID)` annotation on every deeper row. This prevents
quadratic expansion from ancestor spaces on every TODO regeneration. No node is
omitted and no model-depth cap is imposed. Flat JSON is unchanged. For a subtree,
depth is relative to its selected root and the parent ID remains canonical.
Output size still necessarily reflects task title/ID lengths and depth labels;
this is not a claim of constant memory or bounded input size.

## Reproducible measurements and qualification

Run the same script against both checkouts:

```bash
python scripts/benchmark_hierarchy.py --source-root /path/to/queuetie-0.20.0 \
  --sizes 1000 3000 6000 --repeat 3 --output /tmp/parents-before.json
python scripts/benchmark_hierarchy.py --source-root /path/to/queuetie-0.20.1 \
  --sizes 1000 3000 6000 --repeat 3 --output /tmp/parents-after.json
```

The script uses disposable projects, records every timed sample and median,
source/script hashes and output bytes, and distinguishes isolated text/rendering
hotspots from the complete public edit operation. Measurements are local
observations, not portable timing promises or an overall CLI speedup claim.
Regression tests enforce work/output bounds rather than elapsed-time thresholds.

See `verification/0.20.1/QUALIFICATION.md` for actual executed counts, timings,
source identities, package checks and limitations. The exact delivered archive's
verification report is shipped separately to avoid a circular self-checksum.
