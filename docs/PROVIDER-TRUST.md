# Provider artifacts, user approvals and revocation

**Implemented owner: 15.05.** `provider_artifacts`, `provider_trust` and
`provider_authorization` provide an explicit callable trust layer above the
[registry](PROVIDER-REGISTRY.md) and [worker](PROVIDER-WORKERS.md). These are not
new CLI commands. Native configuration, precedence and provider administration
remain 15.06/15.07; validation provenance and runtime integration remain 14.05
and its successors. No first-party plugin placeholder is introduced.

Ordinary tracker commands do not inspect the trust store or load providers. Raw
model authoring remains available for uninstalled and unvalidated providers.

## Identities and scopes

A discovery candidate identifies a registration/location, not approved code.
`capture_provider_artifact(candidate, declared_files=(...), project_root=...)`
accepts a captured `RegistryCandidate`, including an untrusted candidate before
selection. It reads source and declared local files, but imports nothing.

The immutable `ProviderArtifact` contains exact bytes for review via `files` or
`file_bytes(relative_path)`. `as_dict()` returns detached metadata: a SHA-256
fingerprint and its canonical manifest, never embedded source. The manifest binds
provider/candidate identity, source kind, absolute root and root directory identity,
project context and its directory identity when supplied, exact relative filenames,
file modes, sizes and content hashes, entry target, dependency policy and the
running interpreter's name/version/prefixes. Names and versions of the running
Python installation are observations, not hashes of its complete implementation.

Installed filesystem registrations also bind their declared target, distribution
identity, declared requirements and independently rechecked metadata receipts.
A wheel RECORD or Requires-Dist entry is **not** treated as verified executable
code or a resolved dependency graph. The actual declared source/data bytes receive
separate hashes. Discovery receipts must still match when captured and executed.

Three scopes remain distinct:

* **Pinned artifact:** explicit user approval of one content fingerprint and
  project context. Source, helper, data, metadata, mode or declaration changes
  require renewed review. Identical bytes/modes replaced at the same file path
  remain the same content identity; replacing the root directory does not.
* **User directory:** deliberate authority over updates within one exact,
  user-owned non-group/world-writable root. It is not recursive discovery and
  cannot cover a project root or its providers. A candidate must reside directly
  in that root, and all declared helper parents/files must satisfy the ownership
  and write-permission policy. Entry-point installations do not inherit it.
* **Bundled installation:** authority belongs only to the provider directory of
  the running queuetie installation. A project lookalike, copied name, declaration
  or external binding cannot acquire this scope. Disabling/replacing bundled
  registrations remains a registry/policy operation, not an external pin grant.

Explicitly pinned changes and candidate revocations never fall back to a user
 directory grant. A revoke retains a deny record; only explicit artifact approval
clears it. Revoking a directory policy does not revoke independent pinned approvals.

## Explicit dependency inventory

The initial provider source is captured automatically. Every local helper, data
file, pure-Python dependency and existing parent package `__init__.py` must be
listed explicitly, relative to the captured provider/import root. File providers
can use ordinary absolute imports of declared helpers; their original empty
`__package__` behavior is retained. Entry-point packages can use package-relative
imports when their initializers/dependencies have been declared.

No glob expansion, directory recursion, dependency resolver, source-code import
analysis, .pth processing, installation or network operation occurs. Unrelated
files beside a provider are neither approved nor copied. Expanding the inventory
changes its fingerprint, even when the entry module is unchanged. Files outside
the root cannot be named with absolute paths or `..` traversal.

Capture limits are 256 files, 1 MiB per file and 8 MiB aggregate content. Paths must
be valid Unicode, traversal-free and free of case/Unicode-normalization collisions.
Symlinks at any component, special files, bytecode, native extensions, executable
path hooks and opaque import archives are refused. File reads are bounded and
nonblocking where POSIX supports it; complete recapture and directory checks reject
observable changes. No claim of a globally atomic snapshot of a hostile filesystem
is made. The exact reviewed bytes, not later path contents, are what can execute.

Filesystem wheel/legacy registrations are supported. An editable registration is
usable only when its declared module actually resides in its captured import root;
external .pth/editable hooks are not followed. ZIP/egg archive discovery remains
inspectable, but this trust service refuses execution capture from an archive.
Native or externally located dependencies must not be smuggled into a Python-file
approval. They require a separately designed policy rather than a silent fallback.

## User-local authority, never repository configuration

`user_trust_directory()` captures `$XDG_STATE_HOME/queuetie/provider-trust`, falling
back to `$HOME/.local/state/queuetie/provider-trust`. Invalid relative settings fail;
there is no current-directory fallback. The host can supply an explicit user state
location, but must never derive it from project-controlled TOML or plugin metadata.
Pass the captured project root for project operations; containment checks reject
state within/overlapping the project, including symlink aliases. Artifact roots
cannot contain or overlap their authority store either.

`ProviderTrustStore(directory, project_root=...)` never reads project TOML.
Existing project config or a project-local `trust.json` cannot approve anything.
A missing store is read as empty without creating directories, locks or files.
Explicit mutations create private state when needed: the directory must be owned
by the current effective user with mode 0700, and state/lock files must be ordinary,
single-link, user-owned files with mode 0600. Unsafe permissions are refused, not
silently repaired. Ancestor traversal does not follow symlinks.

The versioned JSON schema contains revision, pin, directory-policy and revocation
records. Unknown/duplicate keys, malformed manifests, unsupported versions,
non-JSON values, invalid encodings and oversized state fail closed. Corruption
never resets or overwrites an existing store. This is one private user-state file,
not part of TASKS/TODO/DONE publication or the project archive.

Cooperating processes use a persistent no-follow `flock` lock, with a bounded
five-second acquisition wait. Every mutation reloads and validates current state
under the lock, compares bytes before publication, and writes a private sibling
file followed by file fsync, atomic replacement and directory fsync. Changed locks,
paths and observable external edits are rejected. No-op approvals/revocations do
not rewrite state. A failure after replacement may mean the new policy is already
visible; reread state before retrying rather than assuming rollback. The lock is
not deleted. This does not protect against malicious processes running as the same
user, rollback of user-owned backups, or arbitrary privileged filesystem changes.

## Review, approve, select, execute

These Python calls are for trusted host integrations, not capabilities an
untrusted repository can grant to itself:

```python
from queuetie.provider_artifacts import capture_provider_artifact
from queuetie.provider_trust import ProviderTrustStore, user_trust_directory
from queuetie.provider_registry import build_provider_registry, ProviderBinding
from queuetie.provider_authorization import execute_authorized_provider

# snapshot/candidate are from explicit metadata discovery and registry inspection.
artifact = capture_provider_artifact(
    candidate, declared_files=("helper.py", "model-data.json"),
    project_root=project_root,
)
review = artifact.as_dict()
# Present the manifest AND exact artifact.files/file_bytes contents for user review.
# Proceed only after the user approves this particular fingerprint.
store = ProviderTrustStore(user_trust_directory(), project_root=project_root)
store.approve(artifact, reviewed_fingerprint=review["fingerprint"])

decision = store.authorize(artifact)
registry = build_provider_registry(
    snapshot,
    trust_assertions=[decision.candidate_trust()],
    bindings=[ProviderBinding(candidate.provider_id, candidate.candidate_id)],
)
selection = registry.select(candidate.provider_id)
result = execute_authorized_provider(
    selection, artifact, trust_store=store,
    model_override={"provider": candidate.provider_id, "spec": "exact raw input"},
    config={},
)
```

A review digest must exactly match the captured artifact. Approving refreshes live
inputs but persists only that reviewed fingerprint. A source edit racing with
approval cannot authorize the edited bytes: a later authorization sees a changed
artifact or pin. Structured decision reports identify scope, reason, fingerprint,
context and the observed policy revision. Reports and registry trust assertions
are not substitutes for refreshing authorization at execution time.

`execute_authorized_provider()` checks the selection against the artifact, stages
only immutable captured bytes into a private temporary tree, then refreshes source
and current authority immediately before worker launch. It never falls back to a
new candidate or approves a new dependency. The file entrypoint retains its
basename for `__file__`-relative data access. It is still relocated; plugins must
not rely on reaching unrelated live project files from that path.

Captured-mode workers bootstrap the running queuetie SDK and then remove the
SDK's sibling import path and ambient third-party installation directories. Normal
imports can use captured files, the standard library and the already trusted
queuetie package, not undeclared packages from the original project or environment.
This is a stricter path than the existing low-level `execute_provider(approved=True)`
service: that low-level API deliberately remains usable by independently authorized
hosts and **is not a substitute for this artifact approval service**.

The worker gets strict data, not the trust store, approval file, user-state lock or
tracker objects. Temporary captures are cleaned on success, failure, cancellation
and raised exceptions. Worker time/output/cancellation/cleanup limits continue to
apply as documented in [limits](PROVIDER-LIMITS.md).

Revocation's linearization point is the final authorization snapshot. Revocation
before that snapshot prevents launch even with a previously selected registry;
revocation after it does not retroactively kill an authorized/running worker.
Likewise a live source edit after this snapshot cannot change the bytes staged for
that invocation. The next invocation must recapture and reauthorize.

`store.revoke(artifact)` records a candidate/context denial even if its source has
changed or vanished. For a later invocation with no in-memory artifact, inspect the
store and use `store.revoke_approval(approval_id)`; source access is not required.
Directory policy uses `review_user_directory(...)`, explicit
`approve_directory(review, reviewed_fingerprint=...)`, and `revoke_directory(review)`
or `revoke_directory_approval(policy_id)`. These scopes are visible and separately
revocable; no project or candidate binding implicitly grants them.

## Boundaries and verification

Content fingerprints are identities, **not signatures or a sandbox**. Approved
Python can deliberately modify import machinery, open absolute paths, spawn
processes or contact the network. Offline/no-side-effect behavior remains part of
the plugin contract. The user trusts the running interpreter, standard library,
queuetie SDK and operating system. This task does not attest their full dependency
closure or verify native installed-package transitive dependencies. Default pinned
execution refuses implicit ambient packages instead of claiming to have verified
them. Complete interpretation provenance remains 14.05.

The implementation uses Python's documented [descriptor-relative filesystem
operations](https://docs.python.org/3/library/os.html),
[POSIX flock interface](https://docs.python.org/3/library/fcntl.html), and
[import machinery](https://docs.python.org/3/library/importlib.html). Its narrower
security/atomicity claims above are deliberate; these APIs do not turn arbitrary
Python into untrusted sandboxed code.

Run the focused tests and full regression suite:

```bash
python3 scripts/test.py --pattern 'test_provider_trust*.py'
python3 scripts/test.py
```

`test_provider_trust.py` covers pins/revocation, exact helpers/data, dependency
expansion, copied projects, symlink/ancestor retargets, concurrent user writers,
TOCTOU before approval and after authorization, malformed/private state, write
failure, lock replacement, mutable-directory scope, installed registration/code
changes, unapproved imports, cancellation and captured-file cleanup.
`provider_trust_scenario.py` runs the same twelve-case workflow from copied source,
a fresh/reused wrapper and an installed wheel built from a verified extracted
source distribution. It explicitly builds/installs a disposable real provider
wheel and checks its helper pin. No production command installs that fixture.
Evidence is recorded under `verification/task-15.05/`; platform qualifications not
actually run remain pending.
