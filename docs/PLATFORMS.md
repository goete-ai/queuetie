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

## Prerequisites and evidence

Python must supply `venv`, `ensurepip`, and `fcntl`. The complete suite also needs
Git, Bash, setuptools >=68, and an importable wheel (including the backend's
vendored copy when provided by setuptools). Installation of test prerequisites is a
separate setup action; it may need a package index. Wrapper and wheel-install
fixtures disable package-index access, so ordinary runtime use remains offline.
Missing prerequisites are **setup errors**, not platform skips.

`result.json` records actual OS/kernel, architecture, Python and executable,
selected Bash path/version, Git, build dependencies, start/end, source identity,
subprocess exit, log hash, and source preservation. `inputs.json` records exact
source/test/documentation/configuration bytes and modes. `unittest.json` records
discovered/executed counts and individual failure/error/skip/expected-failure
outcomes. `unittest.log` retains the human-readable execution.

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

## This delivery's limitations

The 0.15.0 work executes on Linux x86-64, Python 3.13.5 and Bash 5.2.37.
A fresh `uv python install 3.11` attempt failed after retries because download-host
DNS lookup failed; the setup log is retained in `verification/0.15.0/` in the
complete ZIP. This is a setup failure, not a Python 3.11 test result. No macOS
or Bash 3.2 runtime was executed. An offered remote-computer connection has not
established any additional execution evidence.

Task 07.01 and final release gate G07.1 remain open. The locally verified labels
work does not change or waive those platform acceptance requirements. Real
runtime reports, not syntax parsing or configured CI jobs, must close them.
