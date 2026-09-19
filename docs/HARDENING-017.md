# Input integrity and evidence scalability — 0.17.0

## Findings and repairs

The review reproduced a blocking open on a FIFO named `.task-state.lock`, and a
separate blocking open on a FIFO named `queuetie.toml`. Both were killed by a
subprocess guard during reproduction. Locks and configuration now use nonblocking
opens followed by descriptor-based regular-file admission. Lock opens never
follow symlinks; writers reject an inode exchanged while waiting for flock.
Cooperating regular-file locks still block normally until the owner releases them.
This is not a guarantee against arbitrary noncooperating directory replacement.

A configured incoming catalogue previously required loading its entire Tracker,
so unrelated corrupt state or an incompatible incoming optional policy could
prevent comparison. The new catalogue-specific snapshot reads only configuration
and the requested definitions under the shared reader lock. The local policy,
not incoming state or policy, determines semantic validation. A changing binding
or repeatedly edited input fails explicitly; no history is recovered by a read.

JSON decoding is now shared by task metadata, sequence metadata, state and policy.
It rejects non-finite constants/exponent overflow and lone surrogate escapes, and
translates parser integer-conversion and nesting-limit failures to `invalid_data`.
It does not change global interpreter limits or impose numeric limits on string
IDs. Ordinary UTF-8 and valid escaped surrogate pairs retain their meaning.

Journal checks repeatedly scanned all completion records per task, per lifecycle
event and per record. A parsed Journal now holds immutable per-task and per-cycle
indexes referencing the original immutable records. Validation, lifecycle counts,
notes, history and retry lookup reuse them. All reopening evidence cutoffs are
computed in one lifecycle traversal. No persistent cache, invalidation protocol,
file format change or new command is involved.

A real `status --json | head` inspection exposed another failure boundary:
small outputs could remain buffered until interpreter shutdown, producing an
ignored `BrokenPipeError` and exit 120 after the workflow handler had returned.
The canonical CLI entrypoint now flushes output explicitly, including argparse
help/version exits, and redirects only a demonstrably broken descriptor to the
null device before shutdown. It does not install a process-wide signal policy,
close in-process redirected text streams, replay mutations, or change successful
JSON/error shapes. Actual closed-pipe subprocess regressions cover small and
large writes, error output, and completion publication exactly once.

## Measurement

These sequential measurements used the same synthetic fixtures on the same Linux
x86-64 / CPython 3.13.5 host, one warmup and seven measured calls each. All 12
before/after fixture and result SHA-256 identities match. `check_with_parse`
includes parsing the journal and strict evidence validation, but excludes Tracker
construction, filesystem capture and CLI startup. `all_task_counts` uses an
already parsed journal. They are not whole-command latency claims.

| Tasks | Records per task | Operation | 0.16.0 median | 0.17.0 median |
| ---: | ---: | --- | ---: | ---: |
| 250 | 1 | check_with_parse | 10.019 ms | 6.908 ms |
| 250 | 1 | all_task_counts | 1.664 ms | 0.017 ms |
| 1,000 | 1 | check_with_parse | 73.487 ms | 27.342 ms |
| 1,000 | 1 | all_task_counts | 25.008 ms | 0.065 ms |
| 1,000 | 3 | check_with_parse | 881.872 ms | 66.145 ms |
| 1,000 | 3 | all_task_counts | 76.079 ms | 0.075 ms |
| 2,000 | 3 | check_with_parse | 3378.585 ms | 136.154 ms |
| 2,000 | 3 | all_task_counts | 298.957 ms | 0.158 ms |

Raw samples and source identities are retained in
`verification/0.17.0/history-before.json` and `history-after-final.json`.
The initial post-index measurement is also retained as `history-after.json`.
`measure_history.py SOURCE OUTPUT` reproduces the workload with the included
`tests/journal_scale_fixture.py`. The 0.16.0 archive is the comparison baseline,
not another installed dependency. Parsing-only medians remain close: this change
removes repeated validation scans rather than claiming a faster Markdown parser.
Permanent regressions assert visit counts and semantics, not wall-clock limits.

## Verification and scope

The new regression modules cover lock/configuration file types and descriptor
cleanup, coherent incoming comparison, strict JSON boundaries, indexed record
identity/order, history preservation and evidence cutoff behavior. The public
integration scenario runs through the source CLI, actual Bash wrapper and the
wheel built from the extracted source distribution. It combines repeat completion
cycles, notes, strict checking, independent incoming state and rejected inputs.

`verification/0.17.0/run_full_suite.py SOURCE FRESH_OUTPUT --workers 4` uses the
ordinary unittest runner in isolated per-module processes. It checks the union of
actual case outcomes against independent whole-suite discovery, rejects skips or
missing/duplicate cases, retains every module log and checks source preservation.
It changes neither the ordinary serial test entrypoint nor CI acceptance rules.
The full-suite and exact archive reports record executed results; previous reports
are retained as history, not counted as tests of this version.

Queuetie recorded the implementation in sequence `input-integrity`, tasks
09.01–09.06 and G09.1. The original fixture bytes and all prior histories are
preserved. The platform task 07.01 and final acceptance G07.1 remain open; this
Linux run cannot establish Python 3.11, macOS or Bash 3.2 execution.


Descriptor ownership review additionally found that constructing a Python file
wrapper can fail before its context manager begins. Configuration and editor-draft
readers now validate first, keep OS descriptor ownership outside the wrapper, and
close it in `finally`, including directory and injected wrapper-construction
failures. The new regression failed before this repair and passes afterward.
The first candidate suite was deliberately cancelled rather than counted as final
evidence; complete verification was restarted on the repaired candidate.
