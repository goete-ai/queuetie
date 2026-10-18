# Native model requests across lifecycle and recovery

Task **13.04** qualifies the native `model_override` field throughout task
completion, reopening, retirement, restoration, definition snapshots, editor
revisions and interrupted publication. This is provider-independent storage and
durability support, not model validation or execution. The declared package
version remains 0.20.1 for this development snapshot; the original 0.20.1 release
does not support the field.

See the [format contract](MODEL-OVERRIDES.md), [authoring guide](MODEL-AUTHORING.md),
[executor boundary](MODEL-EXECUTOR-CONTRACT.md), and general
[lifecycle workflow](LIFECYCLE.md). Dedicated raw-output/filtering work remains
13.05 (see [raw inspection](MODEL-INSPECTION.md)); work-unit summaries and subsequent provider-aware publication are separate
items. No provider plugin, description cache or extra execution record is added.

## Definition authority and exact preservation

A request is ordinary native task metadata. Completion and reopening change the
checkbox, not its pair or description. Retirement copies the complete canonical
anchor/definition span to `state.removed[ID].block` and the recorded removal event's
archive. Restoration inserts that exact block at its exact retirement marker; it
does not rebuild metadata from a whitelist or use a later model choice.

This preserves the decoded specification and its original source representation:
Unicode, significant whitespace, escaped controls, Markdown delimiter escaping,
CRLF/LF choices, description prose and comments. Catalogue file modes are retained.
Each removal event keeps its own archived definition even after later restorations,
override edits and removals. Stored absence remains absence, including archives
created before this field existed. Historical archives are not migrated to null.

The existing command forms are sufficient:

```bash
./queuetie done 01.01 --message 'Describe the work and verification actually performed.'
./queuetie reopen 01.01 --reason 'Recheck the implementation.'
./queuetie remove 01.01
./queuetie restore 01.01 --reason 'Restore the archived definition.'
```

Completed retirement still requires `--allow-done`. Aliases resolve to the same
retired identity; neither its ID nor aliases may be reused. Restoration does not
reinstate archived deferrals, overwrite independent selection history or silently
repair dependency/gate conflicts. Existing lifecycle decisions remain necessary.
Custom configured paths receive the same behavior as the default filenames.

## No present-day provider approval is required

These operations perform the normal structural metadata checks, but never discover,
import, validate with, or invoke a provider. A missing, broken, untrusted, or now
rejecting provider does not erase an unchanged historical request or prevent its
restoration. Explicit authoring validation policies are owned by later tasks.

Structural corruption is still an error: a stored null, partial pair, invalid
provider identifier or malformed specification in an archive is not accepted just
because the task is historical. Such failures publish nothing. An old archive with
no override remains valid and delegates as before.

## Snapshots and revision identities

| Carrier | How the request is included |
| --- | --- |
| Live definition and retirement archive | Complete metadata in the original task block. |
| Removal lifecycle event | Detached copy of the complete archived block, not a reference to today's task. |
| Coherent project snapshot | Exact captured TASKS and state bytes; later writes cannot change the captured generation. |
| Editor revision | Full task body and relevant archive/lifecycle state; provider-only, spec-only and clear edits change the identity. |
| Sequence editor revision | A closing gate's complete task signature, including its request. |
| Completion receipt | Exact before/after TASKS SHA-256 values include all metadata, plus the separately recorded evidence payload. |
| Reopen/restore receipt | Exact input/output catalogue hashes and state identity; restore additionally retains the exact insertion block. |
| Removal receipt | Before/after catalogue identities; recovery validates archived blocks against the before identity from either generation. |

The request need not be duplicated as another authoritative field in each receipt.
A hash of the full definition includes it. No task-state schema bump is needed for
this optional metadata field. Selection and completion-event records are not task
definition snapshots and do not acquire fabricated model-execution provenance.

An unrelated task's model edit does not invalidate a single-task editor revision.
A target edit does invalidate it, even when only the specification's whitespace
changes. The existing stale-input checks refuse publication rather than overwrite
another writer's request. Preview snapshots retain metadata but reserve no event.

## Recovery hardening delivered by 13.04

Previously, removal recovery from the post-removal catalogue verified that
catalogue's hash but did not reconstruct the original catalogue from its archives.
The post-removal text contains only retirement markers: its hash cannot establish
which model request was archived. A consistently altered archive and removal-event
copy could therefore be accepted during recovery.

Recovery now locates each exact retirement marker, reinserts the captured archived
blocks in source order, and compares the reconstructed catalogue with the receipt's
pre-removal hash **before any write**. A changed provider, specification, cleared
pair, or even an equivalent but differently escaped source string fails with a
`conflict`. Explicit restoration and recovery use the same marker-resolution helper.
Batch request order does not affect reconstruction; fenced marker examples are not
real insertion locations.

Restore the originally recorded inputs before retrying `sync` or the exact removal
request. The CLI does not silently adopt a changed archive, discard a request or
rewrite the journal to hide a conflict. Interrupted recovery can itself be retried.
These hashes detect inconsistent generations; they are not signatures or protection
against someone intentionally forging all trusted inputs and hashes.

## Requests are not execution evidence

Completing a task with an override does not assert that its requested provider or
model ran. DONE contains the user-supplied completion payload (or the existing
explicit no-message record), not an automatically generated model claim. Reopening,
removal and restoration preserve journal bytes and historical cycle identities.

An archived request describes that archived definition. A future plugin may interpret
it differently, but this feature does not retroactively validate it or amend past
execution evidence. Actual execution and its truthful reporting remain the executor's
responsibility.

## Verification

```bash
python3 scripts/test.py --pattern 'test_model_lifecycle*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 scripts/test.py
```

The focused tests cover exact lifecycle round trips, maximum-size multibyte strings,
old archives, detached snapshots, editor revisions, retired identities, handwritten
history, custom paths, line endings, file modes and structural rejection. The fault
matrix exercises completion's five publication stages and the four stages of each
correction/removal operation, both before and after replacement, with sync and exact
retry recovery. Repeated interruption and changed-input refusal are tested too.

Discovery, import and file-loading tripwires fail if lifecycle code tries provider
work. The shared public-command scenario also runs from the source CLI, a fresh
wrapper and the actual sdist-built installed wheel. It interrupts a real command,
checks rejection of a changed post-removal archive without writes, restores the
recorded input and verifies successful recovery. Test providers are failure traps,
not first-party plugin implementations.

Current-run evidence is in [verification/task-13.04](../verification/task-13.04/README.md).
Full Linux/Python results and any development/environment failures are recorded with
their actual outcomes. Historical verification is not a claim that a later build or
an unavailable platform passed; Python 3.11 and macOS qualification remain separate.
