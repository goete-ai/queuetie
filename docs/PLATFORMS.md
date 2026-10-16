# Platform verification

The implementation targets CPython 3.11+ on local Linux and macOS POSIX filesystems,
with Bash 3.2+ for the optional source launcher/completion. A target is not an
executed support claim. Native Windows, network-filesystem durability, every
Python minor version, and every macOS architecture/version are not inferred.

## Run one real row

Use a fresh test environment for the interpreter under test. The developer-only
requirements provide setuptools and wheel for actual distribution/installation
checks; there are no runtime package requirements.

```bash
python3.11 -m venv /tmp/queuetie-python311
/tmp/queuetie-python311/bin/python -m pip install -r requirements-dev.txt
/tmp/queuetie-python311/bin/python -B scripts/verify_platform.py \
  --expect-python 3.11 --expect-system Darwin --expect-machine x86_64 \
  --bash /bin/bash --output /tmp/queuetie-macos-intel-row
```

Use the actual OS and architecture, and a **new** output directory for each run.
On Linux the system is `Linux`; Apple Silicon macOS reports `arm64`. The runner
checks the requested identity against the executing Python rather than trusting
a report label. Supplying a nonexistent interpreter to a shell command cannot
produce a report; retain its shell error as a setup failure, not a test result.

The runner does not download interpreters, install packages, enable services,
change task state, or create credentials. Its full-suite subprocess uses a fresh
source copy in a path containing spaces. All `bash` lookups, including child
`#!/usr/bin/env bash` wrappers, use the exact requested Bash through a temporary
PATH entry. `/bin/bash` exercises the system shell rather than accidentally
substituting a newer shell installed elsewhere.

For the enlarged integrated suite, `--workers 2` through `--workers 8` reuses the
maintained `run_qualification.py` fresh per-module recorder. The default remains
one sequential process. Both modes discover the same complete `test*.py` suite;
parallel mode is not a test filter and never resumes or merges old results.
Choose a sufficient `--timeout` hang guard for the complete campaign. The bounded
matrix and workflow are unchanged; configured jobs are still not execution evidence.

## Prerequisites and evidence

Python must supply `venv`, `ensurepip`, and `fcntl`. The complete suite also needs
Git, Bash, setuptools >=68, and an importable wheel (including the backend's
vendored copy when provided by setuptools). Installation of test prerequisites is a
separate setup action; it may need a package index. Wrapper and wheel-install
fixtures disable package-index access, so ordinary runtime use remains offline.
Missing prerequisites are **setup errors**, not platform skips.

`result.json` records actual OS/kernel, architecture, Python and executable,
selected Bash path/version, Git, build dependencies, real/effective user IDs,
start/end, source identity,
subprocess exit, log hash, and source preservation. `inputs.json` records exact
source/test/documentation/configuration bytes and modes. `unittest.json` records
discovered/executed counts and individual failure/error/skip/expected-failure
outcomes. `unittest.log` retains the human-readable execution. Each passing
case must have one unique nonblank test ID; missing, duplicated, malformed or
non-passing case records cannot be hidden behind zero failure counts. The child
suite's exact Python version/executable, OS, machine and platform must match the
preflight identity (`suite_identity_matches`), not merely the requested row label.

In parallel mode, `unittest.log` records module progress, `modules/` retains the
frozen discovery plan plus each module's exact argv/process report, individual
cases and log, and `unittest.json` preserves the complete `modules/report.json`
aggregate. In addition to all ordinary row checks, module receipts must cover
exactly the executed case modules without duplicates, all exit successfully, and
confirm exact case accounting and unchanged source. No partial aggregate or
missing process receipt is a pass. The selected Bash PATH applies in every module. Under the platform runner,
modules inherit its dedicated process group and whole-row timeout, rather than
creating new sessions that would survive row cancellation. The report binds each
module receipt's group to the actual supervisor PID (`supervision_matches`).
Standalone `run_qualification.py` retains independently timed module groups.

A release row passes only after nonempty complete discovery, successful execution,
zero failures, errors, skips, expected failures or unexpected successes, and
unchanged source inputs. A test skip remains a skip even when ordinary unittest
prints `OK`. Timeouts kill the test process group, preserve the partial log, and
leave a failed row; they never establish a pass. The timeout is a hang guard, not
a soak duration. Forced termination of the runner can leave a `running` receipt;
that is incomplete evidence, not a success.

## Bounded matrix

[ci/platforms.json](../ci/platforms.json) selects four representative rows:
Linux x86-64 with Python 3.11 and 3.13, Intel macOS with Python 3.11, and Apple
Silicon macOS with Python 3.13. Each records the exact patch/OS versions actually
provided. This is not every architecture/version cross-product.

The [manual GitHub Actions workflow](../.github/workflows/release-verification.yml)
loads this matrix, prepares test-only build dependencies, invokes the same local
runner, and retains reports on failures. It has read-only repository permissions,
does not publish packages, and does not complete tracker items. No pull-request
or every-commit full matrix is installed. Configuration is not evidence that any
hosted row ran; task [07.01](../TASKS.md#todo-07-01) remains the execution owner.

The workflow uses documented hosted runner labels and official actions:
[runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners),
[checkout](https://github.com/actions/checkout),
[setup-python](https://github.com/actions/setup-python), and
[upload-artifact](https://github.com/actions/upload-artifact).
These external service choices were checked on September 16, 2026; actual job
logs must record the resolved action revisions. The local runner needs none of
these services.

## Historical platform evidence

The 0.16.0 review and test environment is Linux x86-64, Python 3.13.5 and
Bash 5.2.37. No Python 3.11 binary is installed here; the earlier failed download
attempts remain in their original verification records. No macOS or Bash 3.2
runtime was executed for this delivery. Targeted query fixes and a configured CI
matrix cannot establish those platform results.

Task 07.01 and final release gate G07.1 remain open. The new required hardening
gate G08.1 is also an explicit prerequisite of G07.1. Real runtime reports, not
syntax parsing, Linux measurements or configured CI jobs, must close 07.01.

## Model/provider feature qualification (23.03)

The old 0.16.0 observations above remain historical. They cannot qualify the
current model/provider implementation, even on a similarly named host. Use the
same maintained runner against the current source and inspect every case outcome;
the [model platform guide](MODEL-PLATFORM-QUALIFICATION.md) identifies the required
runtime/process, file/trust and real installed-package checks. It also explains
which external rows remain pending and how to collect their actual evidence.
Task 23.03 does not close 07.01/G07.1 or the later exact-artifact/release gates.
