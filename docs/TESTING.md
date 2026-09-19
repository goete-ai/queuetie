# Verification — queuetie 0.4.0

## Run the tests

```bash
python3 scripts/test.py
```

This discovers every bundled unittest against local sources. Behavioral tests use
the standard library. The source-distribution/wheel installation test also needs
setuptools, declared in requirements-dev.txt; it explicitly skips only when that
backend is absent. The release environment supplies it, so distribution coverage
must actually run. Wrapper and installation tests disable package-index access.

The release's actual results, interpreter/platform, test count and exit status
are in [verification/result.json](../verification/result.json), with the
[full log](../verification/unittest.log). The input manifest records tested inputs;
the final [source manifest](../verification/source-inputs.json) records packaged
files. Final fresh-extraction checks have their own command transcript and result
in verification. A passing existing suite is not a claim that future roadmap
features or known audit repairs are implemented.

## Coverage

The inherited 46 workflow regressions remain in tests/test_workflow.py, adapted
to current command/API spelling. Product, command, removal, Plymux fixture,
wrapper and installation tests are all retained. None is replaced by a planning
check or deleted merely to make sequence ordering pass.

Sequence tests exercise create/edit/remove/inspect, no-Git use, ordered completion
and selection, independent branches, external dependencies, automatic gates,
optional-policy conflicts, completed prefixes, active-work guards, repeated edits,
unknown/retired IDs, invalid CLI combinations, CRLF/Unicode, fenced examples,
reserved structure, custom paths, interrupted publication and concurrent appends.
They assert preservation of task definitions, journal bytes and state when editing
or removing only the sequence container.

Backlog tests validate detailed acceptance/test/boundary text, full recommendation
coverage, nine distinct sequences and explicit optional Group 90. A real subprocess
run creates the entire frozen backlog through 51 public CLI invocations in a
fresh temporary target. Assertions compare its definitions, dependencies, actual
membership and generated TODO with the input. Repeated seeding or orphaned input
is refused without resetting or overwriting a user's project.

Distribution checks inspect source members and executable modes, build and install
a wheel in a clean venv, and exercise tasks/sequences from outside the source tree.
Source distributions include the root self-tracking files, seeder and its frozen
input; wheels contain only the reusable runtime package and console entrypoint.

## Scope and limits

Release execution here uses Linux x86-64 and Python 3.13.5. The minimum Python
version and macOS execution remain tracked in 07.01; neither is claimed as having
run in this environment. Native Windows and arbitrary network filesystems are not
supported by the current POSIX-locking implementation. Fault-injection tests show
specific recovery behavior, not universal multi-file atomicity or protection from
all noncooperating editors. See [architecture](ARCHITECTURE.md).

Original Plymux fixtures are unchanged regression inputs. Their historical command
text and implementation evidence do not assert present queuetie capabilities,
and no Plymux application test is run by this project. Negative tests intentionally
exercise invalid arguments, failed dependency installation and injected writes;
those expected outcomes are neither test failures nor skipped tests.
