# Release verification — queuetie 0.3.0

## Final result

**159 tests passed; zero failures, errors, or skips.**

Command: `python3 scripts/test.py`. The recorded run completed in
235.981 seconds. This is a verification observation, not a performance target.
See the [full unittest log](../verification/unittest.log),
[machine-readable result](../verification/result.json), and
[release input manifest](../verification/source-inputs.json).

| Test area | Passing cases |
| --- | ---: |
| Canonical command surface, rejection, and API contracts | 18 |
| Inherited workflow/planner/publication regressions | 46 |
| Product initialization, fields, status, configuration, and completion | 43 |
| Full original Plymux data fixtures | 7 |
| Removal, archives, dependencies, concurrency, and recovery | 35 |
| Real Bash/venv bootstrap and invocation | 9 |
| Source archive, wheel, and isolated installed CLI | 1 |
| **Total** | **159** |

The distribution test ran successfully; it was not skipped. Python syntax,
`bash -n queuetie`, maintained documentation file links, and exact byte comparison
of the original Plymux fixtures were also checked successfully.

Environment: Python 3.13.5, Linux x86_64,
git version 2.47.3, and setuptools 82.0.1. macOS was not executed.
The final release ZIP receives a separate fresh-extraction smoke check; its
command log is published alongside the download.

## Running the suite

Run `python3 scripts/test.py` from the source root. Behavioral tests use the
standard library. The optional source-distribution/wheel installation test needs
setuptools, declared in `requirements-dev.txt`; it reports a skip when that
backend is unavailable. Wrapper and installation tests disable package-index access.

The suite retains all 46 inherited workflow regressions in
`tests/test_workflow.py`; the CLI and Python API invocations now use only the
current vocabulary. It tests dependency/gate/joint-unit planning, Git-based
deferrals, completion-message requirements, exact retry recovery, Unicode/CRLF
preservation, and cooperative concurrent writers. No behavior is stubbed out to
remove a spelling.

Command tests assert the exact 13-verb parser, no aliased parsers or long options,
ordinary unknown-input rejection, no project discovery or file access on invalid
verbs, removal of obsolete Python interfaces, and the single select-clear mode.
They also verify that generated task guidance uses only current commands.

Full Plymux-data tests work on temporary copies. The four original data fixtures
retain their exact bytes, including inert historical invocations and notes; those
are source data, not current usage instructions. No Plymux application test is run
or claimed by this project.

Removal tests cover guarded completion-record preservation, direct and gate-group
prerequisites, explicit joint-unit batches, archived identities, byte preservation,
concurrency, and failure injection before/after each publication step. Real Bash
wrapper tests cover offline venv creation/reuse, spaces/symlinks, concurrent
bootstrap, exit/argument forwarding, and import isolation. The distribution test
builds and installs a wheel in an isolated venv, then exercises the installed CLI
without the source PYTHONPATH.

## Verification record

The release result and full run log are supplied in `verification/`. This generated
directory is ignored by Git and excluded from the installed runtime package.

## Limits

Testing here exercises Linux x86-64 with Python 3.13.5; it does
not establish execution on macOS, other Python versions, native Windows, or
arbitrary network filesystems. Python 3.11+ on POSIX is the intended platform
contract. Filesystem locks and per-file replacement are not a multi-file database
transaction; see [architecture and recovery](ARCHITECTURE.md).

Negative tests deliberately assert rejected arguments, failed dependency
installation, and injected I/O failures. These outcomes are tests, not skips.
