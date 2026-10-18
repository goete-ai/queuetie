# Stale model publication (16.07)

## Contract

A model edit may take time to validate. Successful local interpretation does not
permit publication using inputs that changed while the command was preparing its
write. The model-authoring adapter now returns a frozen, host-only receipt. It
binds the exact immutable proposal, captured user/project configuration, discovery
and trust context, and detached JSON resolution observations to that attempt.
Nothing is added to TASKS, state, TODO, DONE or a persistent interpretation cache.

Workers still run outside reader and writer locks. A receipt is neither plugin
code nor a callback; only its concrete host type is accepted by the internal hook.
Structural hooks may still return None. Clear/unrelated operations do not enter
the provider path. Low-level Python operations without a validator stay structural.

## Publication sequence

1. Capture relevant task/field/reference/lifecycle revisions, complete structural
   preparation, and exact proposed raw provider/specification pairs. The existing
   model hook validates once outside tracker locks. Repeated pairs share the
   bounded invocation and its observation fingerprint.
2. Acquire the writer lock for application, reload the current tracker, compare
   the captured target and source revisions, and rebuild the full proposal while
   preserving independent edits. Automatic additions retain their reviewed ID;
   changed aliases or consumed candidates conflict rather than retargeting.
3. Render all outputs. Immediately before the first ordinary publication call,
   compare the captured configuration generations and discovery path bindings.
   Re-discover metadata and compare the invocation fingerprint, including negative
   selections, relevant registry configuration and the captured trust store state.
   For each distinct successfully resolved provider, assess current artifact/trust
   data, compare exact selection, declared artifact closure and authorization
   generation. Recheck metadata/trust, path bindings and configuration afterward.
4. Publish using the existing writer, per-file input comparisons and durability
   behavior. No interpretation, worker, arbitrary hook, trust approval or automatic
   retry runs in the locked freshness check. A change requires a new command.

Checks visit each distinct valid provider, not every duplicate specification.
They use existing bounded discovery/artifact/configuration readers. An ancestor
alias check compares the original requested path to its captured canonical parent;
it never changes discovery to scan a replacement destination. The final directory
component remains un-followed. Later HOME/XDG changes cannot retarget the captured
configuration or trust context. Changes to the discovery/trust snapshot may
conservatively conflict even when another candidate, rather than the selected
provider, changed; callers must retry explicitly.

## Policies, previews and no-ops

Required/auto validation carries a receipt only after its policy accepts. Valid
providers require unchanged code, declared dependencies and authority. An auto
unvalidated missing/disabled/untrusted result compares the negative observation
without reading unapproved source or running it. A provider that becomes available
or authorized needs a new validation attempt.

Explicit/project skip remains provider-free and carries no provider receipt;
existing task/project revision checks still apply. User-default skip captures
configuration to discover the policy and rechecks only that configuration, without
trust reads, candidate discovery or code execution.

An explicitly supplied identical pair is validated and freshness-checked even
when its task edit is a semantic no-op; unchanged attempts preserve managed file
bytes, modes and mtimes. Previews perform the same final checks but do not create
a missing tracker lock, publish or reserve an ID. A preview is not reusable proof
for a subsequent application.

## Errors, cancellation and recovery

Stale provider inputs fail once with `conflict`, exit 2, and
`details.reason=model_validation_stale`, a fixed `input` category and
`publication=not-started`. The original complete `model_validation` report is
retained; its `accepted=true` refers only to the earlier observation. No fields
from the rejected model operation are written. Concurrent successful edits are
not rolled back. An applying command may create its ordinary coordination lock;
that is not publication of tracker inputs.

Editor rejection retains the draft. Batch preparation/final checks happen before
any intentional partial publication. An automatic add reports the reviewed
candidate without consuming it. Host interruption propagates to exit 130 and
releases normal resources. Approval retains its existing reviewed-artifact
recheck: old reviewed bytes never approve an unseen replacement.

Injected failures before/after canonical and derived writes retain the ordinary
`publication=may-have-started` recovery boundary. Once TASKS was replaced, its new
request may already be visible. Inspect it and use sync to repair derived views;
a new validated edit retry is a fresh attempt, not reuse of a receipt. No universal
rollback, all-files transaction or new recovery authority is introduced.

## Deliberate limits

Artifact identity covers selected code, declared helper/resource files, dependency
metadata and candidate identity under the existing artifact contract. It does not
hash the interpreter/standard library or undeclared ambient dependencies. Restored
byte-identical artifact identity follows that contract rather than imposing an
inode-history audit. Authorization generations still distinguish revocation and
reapproval, including when code bytes are unchanged. Directory approval is not
permission to reuse an interpretation of old bytes.

Trusted Python is not sandboxed. Filesystem freshness comparisons and per-file CAS
cannot make arbitrary noncooperating edits atomic with the subsequent replacement.
A residual final compare/replace interval remains, as in the underlying storage
protocol. The guard rejects observed changes before publication and checks coherent
captured inputs; it does not claim rollback of already published files or eternal
validity of a stored override. No provider API request, credential handling,
scheduling effect, execution enforcement or model ranking is added.

## Verification and reproduction

`test_model_stale_publication.py` covers code, declared helpers/resources,
registration, trust revocation/reapproval, directory grants, user/project config,
negative observations, ancestor/target aliases, batches, previews, no-ops,
independent writers, candidate allocation, cancellation and injected publication
failures. Lock probes and resolver/worker/approval tripwires verify the boundary.

`model_stale_publication_scenario.py` uses real public commands and explicit
barriers after completed local validation, plus a real paused worker. It preserves
concurrent edits, rejects helper replacement/revocation/rebinding/alias changes,
retains an editor draft, interrupts cleanly and demonstrates a writer completing
while the provider worker is still running. Source, fresh/reused wrapper and an
isolated wheel built from the source distribution share the scenario. Its test-only
startup shim exposes the handoff barrier without modifying validation decisions;
it is removed afterward and is not application code.

```bash
python3 -B scripts/test.py --pattern 'test_model_stale_publication*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

See `verification/task-16.07/` and the separate exact-ZIP report for executed
qualification, preserved baseline cases and platform limits. The [16.08 end-to-end qualifier](MODEL-CLI-QUALIFICATION.md) and
unexecuted Python/macOS gates remain separate.
