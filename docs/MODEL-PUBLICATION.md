# Model authoring: concurrency and publication

Implemented by task **13.07** in the 0.20.1 development snapshot. This extends
[native authoring](MODEL-AUTHORING.md), not provider discovery or validation
policy. No provider is loaded by ordinary add/edit, reads or recovery.

## Slow input cannot redirect a model edit

Before a CLI model edit reads a specification file or stdin, queuetie captures a
coherent read-only revision of the addressed task set. The revision binds the
requested tokens to canonical identities, the complete old model pair (or its
absence), any other explicitly edited fields, reference aliases, configuration,
policy and target lifecycle evidence. The shared reader lock is released before
reading input. Captured specification text is consumed once, not reread later.

The publisher reloads under the writer lock and checks the revision. Reassigning
an alias, replacing/clearing a pair, changing another field the same command
explicitly edits, completing/reopening the target, or removing/restoring it
causes a `conflict`. No subset of a multi-item request is intentionally published.
A changed specification-source binding is checked again using the existing
managed-file separation rules.

Independent edits are retained: for example, a title change made while a
model-only command waits for stdin is not discarded or treated as a pair
conflict. The new catalogue is constructed from the latest captured generation,
not from old source spans. Changes to configuration/policy require a new review
instead of guessing whether they matter. Equivalent decoded JSON spellings are
not model changes; whitespace, Unicode and line endings *inside* the specification
remain significant. Observable before/after field snapshots do not promise to
detect an external editor changing and then restoring identical bytes.

Description editors continue to use their existing stricter whole-target
revision. A target-body change during an editor session still conflicts, even
when a model-only update without an editor could safely retain it. The model
capture also protects the interval before the editor is launched. Failed editor
publication retains the draft through the existing CLI error path.

Direct programmatic edits without captured input or a preflight hook remain
serialized whole-pair writes under the lock. They do not acquire an invented
optimistic revision from an earlier caller's inspection. A programmatic caller
that needs optimistic review must use a captured revision/preflight rather than
assuming a previously returned Tracker authorizes a later write.

## Provider-free pre-publication seam

`add_task` and `edit_task` accept the internal `_model_validator` hook for later
provider integration. It is not a new CLI flag, plugin API, execution engine or
public validation status. Its owner is trusted in-process integration code;
provider workers will be managed by the later provider runtime.

For an explicitly supplied non-null pair, the flow is:

1. Capture a coherent tracker and release the reader lock. Build the entire
   proposed catalogue through the same preparation function used by publication;
   validate identities, fields, parentage, sequences, graph and completion claims.
2. Construct a frozen `ModelProposal` containing root, operation, exact config
   and policy bytes, and a tuple of frozen `ProposedModelRequest` values. Each
   value contains canonical task ID, provider and exact specification. No mutable
   Tracker, state object, publisher or task dictionary is passed to the hook.
3. Invoke the hook outside both reader and writer locks. A structural hook returns
   `None`; model policy returns a concrete immutable host publication receipt.
   Either can raise to reject. Other return values and non-callables fail explicitly. Exceptions and cancellation before publication write no tracker
   files and do not reserve an add candidate. The hook itself must not publish.
4. Acquire the writer lock, reload, and compare the operation/targets, reviewed
   fields, lifecycle and reference identities. Rebuild and validate the complete
   proposed generation again, preserving independent changes. Check the exact
   proposed model requests. After rendering outputs, check any host receipt using
   bounded configuration, metadata, artifact and trust comparisons; no provider
   invocation or hook runs under the lock. Then invoke the ordinary publisher.

The hook executes once per attempt, including an explicitly supplied identical
pair; successful identical edits remain byte/mtime no-ops. Clear, unrelated
edits and additions without a pair never invoke it. Previews can use the same
hook but still do not create locks, reserve IDs or publish. Callers applying a
preview must perform a fresh attempt; a preview is not reusable authorization.

Automatic additions with a hook bind the candidate ID they present. If another
writer consumes that candidate, the operation conflicts rather than silently
renumbering a validated request. Ordinary automatic additions without a hook
retain their existing late allocation behavior. Explicit duplicate additions
still fail; retrying an automatic add is a new request, not an idempotency key.

The hook contract is deliberately limited to immutable model inputs. It must not
silently base approval on uncaptured mutable task prose. Task 16.07 supplies the
[provider publication receipt and final freshness checks](MODEL-STALE-PUBLICATION.md)
for real authoring validation, including selected code, declared dependencies,
configuration, trust and candidate binding. Receipts are transient observations,
not persisted success, reusable authorization or recovery records.

## Publication and recovery boundaries

Both prepared and ordinary writes use localized source replacements and the
existing publication protocol. The complete explicit edit set replaces TASKS
once, followed by generated views. Current bytes of every managed input are
checked before each independent replacement; a changed input is an explicit
conflict. Existing modes and catalogue CRLF are retained, and semantic no-ops do
not rewrite differently escaped but equivalent metadata.

There is no multi-file database transaction. If TASKS was replaced before a
failure, the new definition can already be visible; `sync` repairs stale derived
views without changing that request. An exact edit retry can complete the same
requested fields, but is a **new** reviewed invocation, not a stored validation
receipt. Inspect before retrying when another writer may have changed those
fields. If no canonical replacement happened, sync does not invent the rejected
request. Explicit add retries cannot duplicate an existing ID; inspect the
reported candidate and use sync rather than issuing another automatic add.

Completion, reopening, retirement and restoration keep their existing exact
recovery receipts. The raw override remains in definition bytes and catalogue
hashes; no plugin execution or revalidation is needed for recovery. See
[model lifecycle](MODEL-LIFECYCLE.md) and [architecture](ARCHITECTURE.md).
Noncooperating external editors can still race the final compare/replace window;
this is not a sandbox, a universal filesystem transaction or a guarantee for all
network filesystems.

## Verification

`tests/test_model_publication.py` exercises immutable proposals, complete graph
validation before/after preflight, lock-free hooks, independent-field retention,
same-field and alias conflicts, lifecycle round trips, input binding checks,
previews/no-ops, candidate races and publication interruptions. Pipe-barrier
multiprocessing tests require another writer to complete while the hook waits.
The before/after edit matrix covers TASKS, TODO and an opt-in roadmap, with exact
retries and sync; add interruptions cover candidate reporting and duplicate-safe
recovery. Existing lifecycle receipt and editor tests remain in the full suite.

`tests/model_publication_scenario.py` is executed against the source CLI, a fresh
wrapper and a source-distribution-built installed wheel. It announces the actual
stdin read boundary, performs real concurrent edits/alias retargeting, checks
clean JSON conflicts and no partial writes, and retains exact CRLF/modes/no-ops.
Provider import/discovery tripwires remain active. Timeouts are hang guards, not
performance assertions. Recorded environments and actual outcomes belong to
`verification/task-13.07/` and the final exact-archive report, not to an assumed
cross-platform pass.
