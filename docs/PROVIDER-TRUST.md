# Provider artifact review and user-local trust

Task 15.05 implements callable artifact capture and trust services. They do not
read project provider configuration or add CLI approval commands.
[Native configuration](PROVIDER-CONFIGURATION.md) is implemented in 15.06; CLI
approval commands are implemented by [15.07 administration](PROVIDER-ADMINISTRATION.md). Ordinary tracker commands remain provider-free. Setting a raw
`model_override` still needs no provider implementation or approval.

## Authority is separate from discovery and selection

`provider_artifacts.capture_artifact(candidate, project_root=...)` accepts a
`RegistryCandidate` from metadata discovery. It reads and captures source bytes;
it never imports them. `CapturedArtifact.as_dict()` is a detached review record
with resolved origin, project context, registration metadata, every captured file's
size and SHA-256, and a fingerprint of the complete canonical review identity.
The bytes are immutable and available through `files`/`bytes_for()` for a review UI.
Fingerprints identify content, not authorship, signatures, or safety.

A trusted host constructs `provider_trust.UserTrustStore` from user-local input,
not project TOML. `from_user_environment()` captures an absolute
`$XDG_STATE_HOME/queuetie` or `$HOME/.local/state/queuetie`. Explicit absolute paths
support host integrations and tests. The store must be outside the supplied
project and the reviewed artifact's root/project context. Reads do not create an
absent store. Projects cannot choose, write through symlinks to, or self-authorize
in this store through the API's configuration boundary.

The host composes these operations explicitly:

1. Discover candidates and capture the artifact to present for review.
2. Call `store.approve(capture)` only after explicit user authorization.
3. Supply `store.inspect(capture).registry_assertion()` to the registry, and apply
   its existing binding, disabled-candidate, duplicate and replacement rules.
4. Require the selected candidate to match the reviewed candidate, then obtain
   `store.authorize(capture)` and call its `execute(model_override=..., config=...)`.

A registry assertion is an observation, not durable authority. Selection alone
cannot grant execution. Do not retain a selected low-level worker target as a
substitute for the authorization handle. The low-level worker's `approved=True`
remains a trusted-host assertion for its existing callers; it is not a new
public-user bypass flag. The [14.05 resolver](PROVIDER-RESOLUTION.md) orchestrates these pieces without
granting approvals or reading unapproved lookalike code.

## Explicit artifact declarations

A single file provider automatically captures its main `provider.py`. Local
helpers, data and additional Python dependencies must be named in an adjacent
`provider.provider.json`, for example:

```json
{
  "schema_version": 1,
  "files": ["helper.py", "resources/model-data.json"]
}
```

Paths are relative to the captured provider root, not the current directory.
Declarations are strict JSON: duplicate/unknown fields, duplicate paths, parent
traversal, absolute paths, noncanonical components, backslashes, unsafe Unicode,
bytecode and native-extension paths are rejected. There is no shell expansion,
globbing, recursive inclusion, dependency installation or implicit import of
neighboring source. Source files may contain ordinary syntax/import errors:
review captures bytes; interface validation occurs in the worker.

For a conventional filesystem-installed entry point `package.module:plugin`,
place `<provider-id>.provider.json` beside that module (or package initializer).
Declared paths are relative to its captured **import root**, such as site-packages:

```json
{
  "schema_version": 1,
  "files": ["package/helper.py", "package/resources/model-data.json"]
}
```

Existing parent `__init__.py` files of the entry and declared Python modules are
included automatically because importing those modules executes those parents.
Their absence is also observed and rechecked: adding an initializer changes the
artifact. The declaration's own exact bytes participate in the fingerprint.
Entry-point metadata receipts must still match the discovered registration;
changed metadata requires fresh discovery and review. A registration declaring
`Requires-Dist` requires an explicit declaration, even when its only additional
runtime dependency is queuetie. An empty file list explicitly means no extra
third-party files are included, not that dependencies were silently resolved.

This version captures conventional filesystem wheel/legacy layouts. ZIP/egg,
editable metadata outside the import root, native-extension dependency captures,
and unsupported layouts fail explicitly rather than claiming complete review.
Metadata-only discovery can still list them. Pure-Python dependencies are allowed
only by declaring their concrete files under that root. The complete installed
environment and transitive package/version closure are **not** attested.

Bounds are 128 captured files, 1 MiB per file, 4 MiB total bytes, a 64 KiB
declaration, and an 8 MiB serialized artifact document. Parent initializers count
toward the same bounds. All component/file opens are no-follow and regular-file
checked; special files do not block capture. Bounded reads compare observable
file generations and recheck declared bytes, absences, and the root identity.
No partially captured artifact is returned after a failure.

## Pinned grants, revocation, and directory policy

An approval records the exact resolved candidate, project context, file inventory
and fingerprint, plus an opaque grant-generation token. Re-approving the same
active review is a genuine no-op. Changing source, a helper, data, a declaration,
registration metadata, or project context invalidates the pin. Timestamp-only
changes with identical bytes do not. Copying a project does not transfer approval.

`revoke(capture)` records a tombstone and rotates the grant token; it does not need
to read the source, so missing/changed code can still be revoked. A revoked or
stale pin never falls back to a broader directory policy. Re-approval requires a
new explicit review and produces a new token; older handles remain invalid.
Revoking an already-revoked grant is a no-op.

`trust_directory(absolute_path)` is a distinct, deliberate user policy, reported
as `user_directory` rather than `pinned_artifact`. It applies only to the exact
user-owned directory, not nested discovery roots. It permits subsequently changed
code **after fresh capture**, but does not make an old capture current. The
reviewed source/helpers, their parent directories and the root must remain
user-owned and not group/other-writable. The root's device/inode must match the
policy. Replacing the directory needs renewed authorization. Directory policy
cannot cover the supplied project or its ancestors/descendants. A policy does
not approve an entry point just because its import root shares a path.

`revoke_directory()` revokes that broad grant, not independent content pins.
Per-artifact tombstones take precedence over broad directory grants. There is no
inferred "user directory means trusted" rule.

Bundled trust is `bundled_installation`, anchored to the running queuetie package's
actual mandatory plugin directory. Project lookalikes do not inherit it. Captured
bundled artifacts are still checked for changes. Their trust comes from the
installed application, not a project-owned approval record. Both `approve()` and
`revoke()` reject bundled artifacts without creating state; disable a bundled
candidate through registry policy instead of reporting an ineffective revocation.
This task adds no
first-party placeholder implementations.

## Store integrity and cooperating writers

The user-local state schema is version 1. `provider-trust.json` and its persistent
`.provider-trust.lock` are regular, owner-only, single-link files (0600); the store
is owner-only (0700). Symlinks, unsafe writable ancestors, wrong owners, hard-linked
state/locks, missing locks for existing state, malformed JSON/schema/fingerprints,
and oversized stores fail closed. Existing unsafe permissions are not silently
repaired. Root-owned sticky temporary ancestors are permitted for private test
and host-managed directories. Host-managed ancestor aliases (a root-owned link in
a root-owned, non-writable directory, such as macOS `/var` → `/private/var`) are
replaced by their canonical targets before use. The store directory and
directory policies are recorded canonically, so project containment and policy
matching use the same identity as discovery. All other symlinks still fail.

Cooperating writers take the same `flock`, reload and validate complete state,
never writing without it (lock creation that races another process is retried;
persistent failure is `trust_lock_unavailable`),
then write a private sibling file, fsync, compare prior bytes/directory/lock
identity, atomically replace and fsync the directory. Concurrent approvals do not
overwrite each other. Detected noncooperating edits abort; temporary files are
cleaned on failure. This is single-file publication, not a transactional database
or protection from a malicious same-user process. Records are bounded to 1 MiB
and 1024 approval/directory entries each. No secrets or original source bodies
are stored in approval state.

## Same reviewed bytes at execution

An `AuthorizedArtifact` checks its fingerprint and grant generation before
creating a worker request, immediately before spawn, and again before returning
the result. Plugin parsing happens outside the trust lock so revoke remains
responsive. Revocation or a changed grant during execution discards the result;
it cannot undo code that has already run or promise immediate termination.

The worker receives a private, digest-bound artifact document, not the mutable
original provider path. It verifies the document, materializes captured resources
in its disposable work directory and compiles Python from the **captured bytes**
without using existing `.pyc` files. Relative package imports use captured modules;
`__file__` points into the capture so ordinary relative resource reads see the
reviewed data. A replacement between final host check and worker startup cannot
substitute different source/helpers into that worker.

The ordinary import guard permits declared captured Python modules plus the
running Python standard library and queuetie runtime. Unapproved third-party
imports at import or parse time become `missing_dependency` with diagnostic
`unapproved_dependency`, not automatic dependency expansion. Provider IDs that
are not Python module names (or would shadow a runtime module) get a private
internal main-module name; their provider identifiers remain unchanged.

**This is trusted-code fault containment, not a sandbox.** The Python interpreter,
standard library and queuetie runtime are explicit ambient trust, not captured
third-party dependencies. Malicious Python can use stdlib facilities, explicit
filesystem access or custom loaders; these controls do not secure arbitrary code.
Bindings and fingerprint comparisons do not make code safe. Review and execute
only intentionally trusted code. Full provenance reporting remains 14.06.

## Reproduction and regression ownership

```bash
python scripts/test.py --pattern test_provider_trust.py
python scripts/test.py --pattern test_provider_trust_integration.py
python scripts/test.py --pattern test_distribution.py
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python scripts/test.py
```

The focused suite covers state corruption, permissions, concurrent approvals,
publication races, revocation during a real worker, symlink changes, helper/resource
changes, package initializers, declared imports and exact captured-byte execution.
The shared ten-case `tests/provider_trust_scenario.py` builds and installs a real
provider wheel and runs unchanged under copied source, a fresh/reused wrapper,
and the source-free queuetie wheel built from the source distribution. Existing
ordinary-operation provider-independence and worker-limit regressions remain.

## Public administration and import-only inspection (15.07)

The public adapter requires an explicit artifact fingerprint from `show --review`
before `approve`. `revoke_approval(key, expected_fingerprint=...)` addresses the recorded pin without reading
missing provider code or project TOML; scope mismatches and unknown keys fail
without publication. The optional expected fingerprint prevents a concurrent
replacement from being revoked under an outdated receipt. Both external artifact and directory operations reject
bundled-installation approval/revocation. A disabled candidate remains disabled
after approval. `AuthorizedArtifact.inspect()` stages the same reviewed capture
as execution, but sends a separate no-model request. Authorization is checked
before staging/launch and before returning the result. A parser is never called.
See [provider administration](PROVIDER-ADMINISTRATION.md) for CLI receipts, recorded
trust previews and the distinction between pin and directory authority.

## User-facing review and executor boundary

Use the [executable author workflow](PROVIDER-AUTHORING.md) for separately built
file/entry-point teaching examples and explicit reviewed-fingerprint approval.
[CONFIG](CONFIG.md) distinguishes user authority from project selection/settings;
[native models](NATIVE-MODELS.md) explains same-interpreter/scope diagnosis.
Bundled origin belongs only to the running installation. Optional roots, CWD and
project `--root` cannot replace that origin, and metadata-only listing never
establishes fresh execution authorization. Changing helpers/data/configuration or
revoking a grant invalidates later use rather than triggering fallback. A returned
host provenance object records the observation; it is not an authorization token
or evidence that an executor ran the model.
