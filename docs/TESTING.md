# Release verification — queuetie 0.2.0

## Final result

**150 tests passed; zero failures, errors, or skips.**

Command: `python3 scripts/test.py` from the source root. The recorded unittest
duration was 227.954 seconds; this is an observation, not a performance target.
See the [full unittest log](../verification/unittest.log),
[machine-readable result](../verification/result.json), and
[source/test input identities](../verification/source-inputs.json).

| Test area | Passing cases |
| --- | ---: |
| Public command vocabulary, consolidation, and read/write boundaries | 9 |
| Inherited dependency, planner, state, evidence, and concurrency regressions | 46 |
| Init/add/edit/status/completion/path and publication behavior | 43 |
| Full user-supplied Plymux catalogue/journal compatibility | 7 |
| Removal, archived identities, prerequisites, concurrency, and recovery | 35 |
| Actual Bash/venv bootstrap, isolation, and invocation | 9 |
| Source distribution, wheel, and isolated installed CLI | 1 |
| **Total** | **150** |

The original regression scenarios remain represented. Their CLI invocations now
use the canonical commands. Former alias-acceptance expectations have corresponding
explicit retired-command rejection/migration tests. Missing-state initialization
uses `init`; a new regression proves `sync` does not duplicate that responsibility.

Removal tests cover default completed-item refusal, explicit permission without
journal loss, direct and gate-group references, explicit joint-unit batches,
empty catalogues, exact Unicode/CRLF and neighboring-prose preservation, historical
selection/deferral retention, retired-ID reservation, and read-only previews that
do not even create a writer lock. They inject failure before and after each of
four publication steps, exercising both retry and sync recovery. Changed catalogues
or archive bodies are rejected without being overwritten. Actual parallel processes
exercise independent removals and simultaneous additions/removal.

The full Plymux test removes the selected item only in a temporary fixture copy;
all other definitions, the completion journal, and prior selections are preserved.
It does not claim to execute or validate the Plymux application's historical tests.

## Environment and distribution checks

Python 3.13.5; Linux x86-64 (glibc 2.41); Git 2.47.3; Bash 5.2.37;
setuptools 82.0.1. All behavior tests use temporary local files/Git histories.
Wrapper and installation tests disable package-index access.

The distribution test built a source archive and wheel, inspected their members
and launcher mode, installed the wheel into an isolated venv, removed the source
PYTHONPATH, and ran init/add/edit/status/done/remove/sync/check/plan workflows.
It exercised both removal preview and completed-item retirement while preserving
DONE, and confirmed a retired command is rejected by the installed package.
Wrapper coverage includes the same add/remove lifecycle, real venv creation and
reuse, spaces/symlinks, concurrent bootstrap, argument/exit forwarding, and import
isolation. No external service or project application build is needed.

`bash -n queuetie`, Python compilation, maintained documentation file-link checks,
and byte-for-byte comparison of all four supplied Plymux fixtures also passed.

Source/test/runtime-packaging input fingerprint (31 files):

```text
fd2e92bcd107c90c367a0e450db08d84e2dbfdece8fe7f52049eacc548931316
```

The manifest excludes release documentation, generated evidence, and caches.
The ZIP includes the evidence in `verification/`; that generated directory is
ignored by Git and is not part of the installed runtime package.

## Verification limits

This verification ran on Linux x86-64 with Python 3.13.5, not on macOS or other
Python versions. Python 3.11+ on POSIX remains the intended compatibility contract.
Native Windows and arbitrary network-filesystem locking/durability are not claimed.
Cooperative locks and per-file replacement are not an all-files filesystem
transaction; see [architecture and recovery](ARCHITECTURE.md).

An earlier partial diagnostic run reached its execution-tool timeout; it is not
counted as passing evidence. The final full run above completed successfully.
Negative tests deliberately exercise rejected arguments, failed dependency
installation, and injected I/O failures; those are asserted outcomes, not skips.
