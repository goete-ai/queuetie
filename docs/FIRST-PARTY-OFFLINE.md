# Offline first-party installation qualification

Task 22.04 qualifies the installation promise, rather than treating an
in-process provider unit test as installation evidence. The maintained matrix
is `tests/test_first_party_packaging.py`; it extends the
[distribution identity checks](PROVIDER-DISTRIBUTIONS.md) without changing a
provider's grammar, resource revision, dependency declaration or trust policy.

## Run the checks

Use a supported POSIX host with Python 3.11 or later, Bash, Git, venv/ensurepip,
and the locally available build tools in `requirements-dev.txt`. Build hooks
run with that development interpreter. The application runs in newly created
virtual environments without system-site packages. No vendor package or CLI
is installed for these checks.

```bash
python3 -B scripts/test.py --pattern test_first_party_offline.py
QUEUETIE_PACKAGING_EVIDENCE=/tmp/queuetie-offline-new.json \
  python3 -B scripts/test.py --pattern test_first_party_packaging.py
```

The evidence filename must be new and outside the source tree. The JSON is
updated as each child completes, so an unsuccessful run retains preceding
command receipts. Keep the unittest output as well: a completed child command
is not proof that later assertions passed. Build tools can be prepared before
qualification; they are not runtime requirements. `PIP_NO_INDEX=1`,
`PIP_CONFIG_FILE=/dev/null`, disabled pip version checks and explicit
`--no-index --no-deps` installs prevent an index from supplying missing runtime
packages. The matrix builds real PEP 517/660 wheels with local backend hooks;
the editable installation is not a `PYTHONPATH` approximation.

## What each launch mode verifies

The same checks run against clean source, an extracted source ZIP, an extracted
sdist, the wheel built from that sdist, a real editable installation, relocated
source, and the freshly bootstrapped/reused Bash wrapper. Paths include spaces
and Unicode. Application commands run from an unrelated directory; a separate
`--root` project cannot replace the running installation's bundled providers.

Every mode records the actual executable, Python version, prefix, import path,
installed distribution names and versions, vendor-module availability, vendor
executable lookup results and optional provider entry points. The runtime
package set is limited to queuetie and the environment's bootstrap tools
(pip/setuptools, when present). Wheel probes reject source-tree imports.

Default provider discovery is exercised with the conventional user provider
configuration absent, not only with discovery-disable flags. All five bundled
providers remain selected, metadata-only list/show calls do not execute them,
and strict local interpretation of every provider works without user settings,
credentials, vendor SDKs or vendor CLIs. The earlier configured, untrusted
same-name collisions remain covered separately.

The inherited `release_scenario.py` newcomer/maintainer walkthrough runs in
every mode without dropping its assertions. Its optional subprocess adapter
adds audit receipts and an unrelated CWD; ordinary callers retain their original
behavior. The walkthrough checks custom tracker paths, all canonical verbs,
previews, missing optional-provider interpretation, sequencing, planning,
completion/reopening, removal/restoration, handwritten history, generated views,
and expected error exits. All tracker writes are to disposable fixtures, never
to the source project's own task ledger.

## Active offline and no-import checks

Disposable `sitecustomize.py` hooks guard each application process. A genuine
`socket.getaddrinfo` positive control must hit the test sentinel before DNS or
network I/O. All `socket.*` audit events are denied. Metadata/core checks also
reject provider execution and process launch, except the existing read-only Git
HEAD probe. Their positive controls prove those guards are active.

The production worker deliberately starts with `-I -S`, bypassing startup hooks.
For qualification only, the parent appends the same network sentinel and a
process-launch sentinel to the worker command bootstrap before provider import.
The worker's environment remains the production allowlist. Provider code,
captured files, resources, runtime source bytes and results are not replaced.
Each returned worker PID must match its own audit receipt.

Receipts contain unique invocation tokens, actual PIDs, roles, control events
and code origins. Any unexpected attempt fails even when application code
catches the exception. Missing controls, missing receipts, wrong PIDs or tokens,
metadata workers and inactive hooks cannot count as successful verification.
The focused sentinel tests include real denied imports and process launches,
swallowed network errors, corrupt evidence and exclusive startup-hook ownership.
These checks are test instrumentation, **not a security sandbox** for arbitrary
native code. Bootstrap/build isolation uses the local tools and no-index install
policy; the per-process Python sentinels cover application/provider execution,
not a claim that every operating-system network interface was sandboxed.

## Complete content checks and boundaries

The source ZIP and sdist retain the complete maintained source manifest, with
exact bytes and modes. The wheel is built from that verified sdist. Every
application file in the wheel and running package is compared to source; wheel
membership, modes, every RECORD hash/size, and absent `Requires-Dist` runtime
dependencies are checked. Provider module identities, resource-loader reads,
artifact hashes and interpretations retain the earlier distribution comparisons.
Temporary hooks are removed, the wrapper bootstrap stamp is unchanged on reuse,
and every source copy is compared again after qualification.

This is focused installation evidence, not execution of a model or a live
service. The current machine's actual platform and interpreter are the only
platforms exercised by a run. Real macOS/minimum-Python verification, future
performance work and complete release gates retain their separate owners; no
other host is relabeled to stand in for those checks.
