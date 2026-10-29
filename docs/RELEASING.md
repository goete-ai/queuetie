# Source releases and verification

The maintained release tools are under `scripts/`. They read the project version
from pyproject.toml, require agreement with the runtime version, and do not contain
per-release task counts or hard-coded next IDs. Historical `verification/0.x/`
scripts are retained evidence, not the current release interface.

This is the release workflow. For ordinary implementation turns, use the
[testing scope policy](TESTING.md#choose-the-verification-scope) and focused checks.
Qualification uses stable inputs; editing a qualified source snapshot requires
new evidence for the affected scope. Reuse an existing qualifying report only
when it covers the required inputs and environment. A platform row already runs
the full suite, so a separate identical source run is not an extra prerequisite.
The exact delivered archive still requires its own verification.

## Prepare and test

Use a clean Python 3.11+ environment with the test-only requirements installed.
Build and verify under the conventional `umask 022`, with working-tree file
modes matching Git (0644, or 0755 for executables). A restrictive umask such as
077 makes setuptools write owner-only wheel members, and files rewritten under it
become owner-only in the ZIP and sdist; the exact-mode checks then fail by design.
Runtime requirements remain empty. Installing the build backend is distinct from
testing the offline wrapper/installed package; those tests disable package indexes.
Prepare private mode-0700 HOME/XDG/TMP directories and an allowlisted environment
using the recipe in [platform verification](PLATFORMS.md) before invoking the
qualification commands below. An unsafe inherited state directory is a setup
failure; do not change the user's existing state permissions to make a row pass.

```bash
python3 -m venv /tmp/queuetie-release-env
/tmp/queuetie-release-env/bin/python -m pip install -r requirements-dev.txt
/tmp/queuetie-release-env/bin/python -B scripts/verify_platform.py \
  --workers 4 --timeout 10800 \
  --expect-system Linux --bash /bin/bash --output /tmp/queuetie-linux-check
```

Use the appropriate interpreter, OS and architecture for each declared row; see
[platform verification](PLATFORMS.md). The row runs the complete suite from a fresh
source copy, including actual venv bootstrap, isolated wheel installation,
concurrent writers/readers, recovery and the installed public-command scenarios.
A green Linux row is not macOS or minimum-Python evidence. Every requested output
directory must be new, so previous reports cannot accidentally be overwritten.

For focused development, choose the relevant pattern:

```bash
python3 scripts/test.py --pattern test_bundles.py
```

For a designated full-regression checkpoint without a complete platform row:

```bash
python3 scripts/test.py --json-report /tmp/queuetie-tests.json
```

Focused output records its pattern and is not accepted as a complete platform row.
Empty discovery fails. Ordinary unittest skips/expected failures are recorded;
release verification treats them as incomplete, never silently as a full pass.

### Refresh the model release matrix (23.04)

The retained [release matrix](MODEL-RELEASE-MATRIX.md) pins source, helpers,
fixtures and requirements; it normally goes stale between releases. Ordinary
development does not refresh it. After the final release inputs have settled
(version, changelog, manifests and code), 23.04 runs the explicit audit, then
writes and reviews a fresh candidate:

```bash
python3 -B scripts/check_model_release_matrix.py            # names every stale section/file
python3 -B scripts/check_model_release_matrix.py --refresh-candidate /tmp/qt-matrix-candidate.json
diff docs/model-release-matrix.json /tmp/qt-matrix-candidate.json
```

Review that every difference is an intended release input, replace
`docs/model-release-matrix.json` with the candidate in an ordinary reviewed
change, and rerun the audit until it is valid. The candidate contains only planned
checks with empty `execution_evidence`; refreshing it never records execution,
never edits existing reports and does not replace genuine run evidence. If inputs
change afterwards, the audit fails again and the refresh is repeated.

## Build the complete source ZIP

```bash
python3 scripts/build_bundle.py --output /tmp/queuetie-source.zip
mkdir /tmp/queuetie-baselines
git archive 671ed5676b042d7ceb29a615f7020a0093fc624f src \
  > /tmp/queuetie-baselines/671ed5676b042d7ceb29a615f7020a0093fc624f-src.tar
QT_BASELINE_ARCHIVES=/tmp/queuetie-baselines python3 scripts/verify_bundle.py /tmp/queuetie-source.zip \
  --bash /bin/bash --workers 4 --output /tmp/queuetie-source-check
```

The extracted ZIP has no Git history. The start-barrier differential (37.01)
therefore needs its pre-barrier baseline supplied as a `git archive`, whose
contents it verifies against a pinned digest. Without that archive, the test
skips and the verification fails. Use temporary directories with no queuetie
catalogue (`TASKS.md`) in any ancestor: provider trust correctly refuses a trust
store inside another project ([platforms](PLATFORMS.md#run-one-real-row)).

The first command creates the ZIP and its `.zip.sha256` sidecar. It refuses an
existing destination/sidecar, output inside the source tree, source/version
inconsistency, a nonexecutable wrapper, missing required inputs, symlinks and
source changes observed during publication. It uses a fixed ZIP timestamp, stable
member order and exact file permissions. Identical inputs on the same compressor
produce identical bytes; the ZIP timestamp is not a claim about commit time.

Source ownership is explicit: the root package/requirements/README/tracker files,
source modules, all tests and original fixtures, maintained scripts, documentation,
CI configuration and optional shell asset. The complete ZIP also retains historical
verification evidence for DONE links. It does not collect unrelated sibling
projects, virtual environments, caches, local locks, distribution binaries or
build directories. An environment with a custom directory name is identified by
its `pyvenv.cfg`, not merely a `.venv` spelling. No license is invented or assigned.

`BUNDLE-MANIFEST.json` covers every other member's SHA-256, byte count and mode.
The manifest itself is covered by the external ZIP checksum, not a circular
self-hash. These are integrity checks, not signatures or authentication of an
untrusted author. Use the executing verifier only on trusted source bundles.

The second command verifies the exact archive before executing it. It rejects
unsafe/duplicate/case-colliding paths, special files and symlinks, missing/unlisted
members, altered payloads, invalid/duplicate manifest fields and permission drift.
The complete extracted suite runs sequentially by default and takes hours; `--timeout`
(default six hours) bounds a hung run, and a timeout is reported as `timeout`, never
as a pass. It extracts into a private temporary directory, preserves executable permissions,
bootstraps/reuses the real wrapper, checks the supplied self-tracker, executes the
all-verb walkthrough, and runs the **complete extracted test suite**, including
source-distribution/wheel installation. Original source inputs must remain intact.
For bounded concurrency, `--workers 2` through `--workers 8` use the same fresh
per-module recorder as platform rows. This still discovers every test and
retains all case/process/log receipts under `modules/`; no scope filter, resume
or result merging is introduced. The outer verifier owns the whole-suite process
group and hang guard. Complete case accounting, unchanged inputs and matching
runtime/supervisor identities are required in either mode.

Its external report binds the exact ZIP hash; keeping it outside the ZIP avoids
a circular report/archive identity.

## Source distribution and wheel

The distribution test builds an sdist, extracts it, checks complete source/test/
configuration members, and builds the installed wheel from that extracted sdist.
It verifies package discovery from a fresh venv outside the original checkout.
The wheel contains the reusable runtime and optional shell asset, not Plymux
fixtures, queuetie's own backlog, developer scripts or release logs.

To build these artifacts manually with the already prepared build environment:

```bash
mkdir /tmp/queuetie-package-artifacts
python3 -c 'from setuptools.build_meta import build_sdist, build_wheel; import sys; build_sdist(sys.argv[1]); build_wheel(sys.argv[1])' /tmp/queuetie-package-artifacts
```

Build commands may create ignored `build/` and `*.egg-info` in the checkout. The
bundle builder excludes them. No registry publication, version bump, Git commit,
automatic updater, or automatic completion recording is performed.

## Recording actual progress

After a passing run, use normal queuetie commands to record real evidence. Updating
its own TASKS/DONE/TODO/state changes the final bundle identity without changing
the tested runtime. Preserve both the test-time manifest and final bundle manifest;
record the intentional tracker-only difference. Code/test/documentation changes
need applicable new evidence instead of borrowing a result from a different source.
Final `verify_bundle.py` executes the tests again from the actual delivered ZIP.

Task 07.02 owns the distribution path and 07.03 the [product crosswalk](PRODUCT.md).
Task 07.01 owns actual minimum-Python/macOS execution and records unexecuted rows
as explicit limitations; G07.1 cannot close until every required Group 07 item is
complete. Optional Group 90 does not block core delivery or become implemented
merely by being listed.
