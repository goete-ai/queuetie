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
qt_row_dir="$(mktemp -d)"
mkdir -m 700 "$qt_row_dir/home" "$qt_row_dir/config" "$qt_row_dir/state" \
  "$qt_row_dir/cache" "$qt_row_dir/data" "$qt_row_dir/tmp" "$qt_row_dir/baselines"
git archive 671ed5676b042d7ceb29a615f7020a0093fc624f src \
  > "$qt_row_dir/baselines/671ed5676b042d7ceb29a615f7020a0093fc624f-src.tar"
env -i PATH="$PATH" LANG=en_US.UTF-8 QT_BASELINE_ARCHIVES="$qt_row_dir/baselines" \
  HOME="$qt_row_dir/home" XDG_CONFIG_HOME="$qt_row_dir/config" \
  XDG_STATE_HOME="$qt_row_dir/state" XDG_CACHE_HOME="$qt_row_dir/cache" \
  XDG_DATA_HOME="$qt_row_dir/data" TMPDIR="$qt_row_dir/tmp" \
  /tmp/queuetie-python311/bin/python -B scripts/verify_platform.py \
  --workers 4 --timeout 10800 \
  --expect-python 3.11 --expect-system Darwin --expect-machine x86_64 \
  --bash /bin/bash --output /tmp/queuetie-macos-intel-row
```

Use the actual OS and architecture, and a **new** output directory for each run.
The row tests a source copy without Git history. The start-barrier differential
(37.01) compares against the commit before barriers, so the recipe supplies that
commit's `git archive` as an explicit input. The test verifies the archive's
contents against a pinned digest; without it, the test skips and the row fails.
On Linux the system is `Linux`; Apple Silicon macOS reports `arm64`. The runner
checks the requested identity against the executing Python rather than trusting
a report label. Supplying a nonexistent interpreter to a shell command cannot
produce a report; retain its shell error as a setup failure, not a test result.

Use an installed UTF-8 locale: the macOS example uses `en_US.UTF-8`; the Linux
campaign uses `C.UTF-8`. The recipe creates fresh user-owned mode-0700 HOME,
XDG and temporary directories outside the project for reproducible isolation.
An inherited group-writable state ancestor is a setup error: provider trust correctly rejects it, even when
the final trust store does not exist. So is a private directory below another
queuetie project. A shared `/tmp` containing some other project's `TASKS.md`
makes every trust store under it project-controlled (`project_controlled_trust_store`),
as a 07.01 row found in October 2026. Prefer the per-user `mktemp -d` location
(`$TMPDIR` on macOS) and check that no ancestor holds a catalogue. Prepare private directories rather than
changing permissions on the user's existing home or relaxing trust validation.
The per-command environment above also excludes ambient credentials and startup
overrides. Keep the private directory until its execution evidence is collected.

The runner does not download interpreters, install packages, enable services,
change task state, or create credentials. Its full-suite subprocess uses a fresh
source copy in a path containing spaces. All `bash` lookups, including child
`#!/usr/bin/env bash` wrappers, use the exact requested Bash through a temporary
PATH entry. `/bin/bash` exercises the system shell rather than accidentally
substituting a newer shell installed elsewhere.

Disposable copies preserve source bytes and modes but refresh access/modification
timestamps. Archive dates can be decades old; copying those dates into a managed
temporary folder can let host cleanup remove files during qualification. The
original source timestamps are not rewritten, and the byte/mode manifest still
has to remain unchanged before and after the run.

For the enlarged integrated suite, `--workers 2` through `--workers 8` reuses the
maintained `run_qualification.py` fresh per-module recorder. The default remains
one sequential process. Both modes discover the same complete `test*.py` suite;
parallel mode is not a test filter and never resumes or merges old results.
Choose a sufficient `--timeout` hang guard for the complete campaign. The bounded
matrix and manual trigger are unchanged; configured jobs are still not execution evidence.

The manual workflow selects four module workers and a three-hour whole-row hang
guard, with a four-hour job limit for setup and evidence upload. This avoids
silently applying the sequential runner's shorter default to the enlarged suite.
These limits bound a stalled run; they are not required execution durations.
It prepares private HOME/XDG/TMP directories and an allowlisted environment before
the row, using the host's UTF-8 locale and umask 022.
For Linux, the allowlist also supplies the selected Python installation's library
directory, as required by [setup-python's loader setup](https://github.com/actions/setup-python/blob/v7/src/find-python.ts).

Match module concurrency to the available CPU and memory. Full provider-corpus
fixtures keep every case and repetition, use the existing 300-second suite
allowance, and give the parent process a longer watchdog via the shared test
helper. This changes no production worker limit. A timeout or worker failure
still fails the check; reducing concurrency is preferable to removing coverage.

## Prerequisites and evidence

Python must supply `venv`, `ensurepip`, and `fcntl`. The complete suite also needs
Git, Bash, setuptools >=68, and an importable wheel (including the backend's
vendored copy when provided by setuptools). Installation of test prerequisites is a
separate setup action; it may need a package index. Wrapper and wheel-install
fixtures disable package-index access, so ordinary runtime use remains offline.
Missing prerequisites are **setup errors**, not platform skips.
The unreaped-worker regression also uses the system `ps` on macOS, where
CPython does not expose `os.waitid`; it observes the real child rather than
skipping cleanup coverage.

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

## Current campaign evidence (07.01)

The October 30, 2026 campaign requalified the code after 01.12 and 01.16–01.19
on the available local ARM hosts. Its
[execution record](../verification/task-07.01-2026-10-30/README.md) keeps the
exact commands, source manifest, per-case and per-module receipts, the audit,
and the failure it found and repaired.

| Actual host | Python | System Bash | Module workers | Complete discovery | Outcome |
| --- | --- | --- | --- | --- | --- |
| macOS 26.6.2, arm64 | CPython 3.11.17 | 3.2.57(1)-release | 3 | 5,023 cases / 327 modules | PASS |
| Ubuntu 24.04.4 LTS / Linux 6.8.0-147-generic, aarch64 VM | CPython 3.12.3 | 5.2.21(1)-release | 3 | 5,023 cases / 327 modules | PASS |

- **Exits:** the macOS row exited successfully in 6,810.1 seconds and the
  Linux row in 4,825.0 seconds.
- **Outcomes:** both recorded zero failures, errors, skips, expected failures
  or unexpected successes.
- **Same inputs:** both qualified the same 1,025 source inputs (manifest
  0c1f06dd2c3b…), and their case-ID sets are identical.
- **Audit:** an independent audit checked every unique case ID and module
  receipt, exact runtime identities, log hashes, supervisor groups, unchanged
  sources and the explicit acceptance cases.
- **Real behaviour:** the sdist-built offline installation, system-Bash
  wrappers in paths containing spaces, writer locks and file replacement all
  executed.
- **One row at a time:** the rows ran sequentially.
- **Repair:** a first macOS row on the unmodified snapshot failed only
  `test_mutation_budgets` (planned add 6.1, budget 6; done 9.6, budget 9).
  01.12 had made a capture about 19% cheaper without changing mutation CPU, so
  the ratios rose. The budgets were recalibrated, still below the cost before
  46.03, and both rows reran on the new snapshot. No product code changed and
  no case was removed.

These local ARM runs do not execute the configured hosted Linux x86-64 or Intel
macOS rows, Apple Silicon macOS with Python 3.13 or newer, or Linux with Python
3.11. Other versions and architectures, native Windows, network-filesystem
durability, live vendor services and the final exact source archive remain
explicit limitations. G07.1 owns final release acceptance.

The October 28, 2026 campaign (the same runtimes, 4,982 cases in 324 modules,
both PASS) qualified the earlier source; its
[record](../verification/task-07.01-2026-10-28/README.md) is retained unchanged.
The October 19, 2026 campaign (CPython 3.11.17 on macOS and 3.13.16 on Linux,
4,710 cases in 288 modules, both PASS) qualified the earlier source; its
[record](../verification/task-07.01/README.md) is retained unchanged.

## Historical platform evidence

The 0.16.0 review used Linux x86-64, Python 3.13.5 and Bash 5.2.37. That
environment had no Python 3.11 binary; its failed download attempts remain in
their original verification records. No macOS or Bash 3.2 runtime was executed
for that delivery. Targeted query fixes and a configured CI
matrix cannot establish those platform results.

Those historical observations cannot qualify current task 07.01 or release gate
G07.1. The hardening gate G08.1 is also an explicit prerequisite of G07.1. Actual
runtime reports are required for execution claims; syntax parsing, measurements
on another host and configured CI jobs cannot substitute for them.

## Model/provider feature qualification (23.03)

The old 0.16.0 observations above remain historical. They cannot qualify the
current model/provider implementation, even on a similarly named host. Use the
same maintained runner against the current source and inspect every case outcome;
the [model platform guide](MODEL-PLATFORM-QUALIFICATION.md) identifies the required
runtime/process, file/trust and real installed-package checks. It also explains
which external rows remain pending and how to collect their actual evidence.
Task 23.03 does not close 07.01/G07.1 or the later exact-artifact/release gates.
