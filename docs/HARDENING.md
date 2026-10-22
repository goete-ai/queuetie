# Query architecture and correctness review — 0.16.0

This delivery addresses reproduced issues in the supplied 0.15.0 source rather
than expanding the product vocabulary. Work is recorded under the required
[hardening sequence](../TASKS.md) as 08.01–08.04 and G08.1. The existing platform
execution and final acceptance items remain open; no Linux result substitutes
for those missing runtime rows.

## Reproduced findings

A 1,500-task acyclic chain whose definitions precede their prerequisites raised
`RecursionError`. Validation used recursive depth-first search over work units,
so acceptability depended on document order and Python's stack limit rather than
the actual graph. The fix uses an explicit stack and active-path index, preserving
concrete task IDs and edge kinds in cycle errors. Regression fixtures exercise
2,500 tasks and a deep back-edge without altering the interpreter recursion limit.

A full forecast over 600 independent pending tasks scanned pending work 604 times
and called the blocker builder 182,100 times. It now prepares pending work once
and calls that builder 600 times. A one-result inventory search previously built
600 full detail rows; it now builds just the displayed row. These are deterministic
work-count observations, not inferred elapsed-time speedups.

Full-context status returned membership lists and dependency-kind lists that
aliased Tracker's validated graph. Mutating a returned report could therefore
change later planning or crash it on an invented ID. Shared detail rows now detach
those lists. Group context was also searched in raw Markdown: a fenced fake group
heading could replace the real introduction, and a fenced anchor could truncate
it. Boundary lookup now uses the same offset-preserving fence mask as parsing,
then takes the original source slice, preserving prose, examples and CRLF bytes.

The complete source ZIP includes `verification/0.16.0/baseline-probes.json` and
`candidate-probes-final.json`, with the reusable `audit_probes.py` driver. The
before-regression logs retain the original failures rather than counting them
as passing evidence.

## Ownership and complexity

`Tracker` remains the validated snapshot owner. `planning.py` creates a disposable
frontier for each plan call: original blocker rows, captured deferrals, missing
prerequisite counts, a reverse dependency index and a heap of eligible work units.
Completing one forecast unit releases only its dependent counts. Heap ordering
retains active work, expired waits, numeric priority and original document ties;
opt-in [release order](RELEASE-ORDER.md) adds a release rank, computed once per
forecast, before priority. An opt-in [scheduling policy](SCHEDULING-POLICY.md)
groups eligible units by band and release, and then by category, with one heap
per category; choosing a category compares only the categories eligible in the
best group.
Completed members of a joint unit do not resurrect obsolete blockers; pending
members are still completed as one forecast unit. Returned blockers describe the
actual initial state, not a rewritten hypothetical history.

The frontier's preparation is proportional to pending units and their effective
blocker rows, with heap operations for emitted/unlocked units. Results themselves
can contain substantial explanatory data, which is not silently truncated.
Short forecasts still display separately ordered deferred alternatives when
appropriate; those alternatives never release dependencies. Forecasting does not
advance calendar days or Git commits, enable optional work, or change selection.

Inventory filters and sorts references to the already validated Task records,
computes complete total/matched counts, then hydrates only the final page. Search
still examines candidate descriptions; it is not an index that can become stale.
The parser records a description boundary alongside the existing exact source
spans, so inspection/editing can slice the body instead of reparsing it. The
existing catalogue fence mask is reused while locating per-task metadata.

There is **no persistent cache, database, new invalidation protocol, or new file
format**. Each new snapshot/plan sees the current policy, source and captured
clock. Publication, recovery receipts, locking and journal ownership are
unchanged. State schema is still 7. No command aliases or top-level verbs were
introduced.

## Semantic and regression checks

A frozen, test-only copy of the 0.15.0 scan planner serves as an independent
oracle. Differential cases compare the entire returned object for 45 seeded DAGs,
both optional-policy settings and four forecast lengths, plus gates, named
sequences, partial joint completion, active selections, every deferral mode and
the original 391-task Plymux fixture. The production planner never imports this
reference or falls back to it.

A second test-only oracle preserves the former eager inventory. Tests compare
128 filter/sort/page combinations with live and archived items, Unicode labels
and descriptions, stable ties, optional work and waiting records. Deterministic
call counters assert that unused rows and waits are not hydrated. Malformed
hidden inputs still fail snapshot validation before inspection.

The full-context regressions mutate returned nested data and verify unchanged
subsequent graph/query results; fence cases cover misleading headings, fake
anchors, absent real introductions, UTF-8 and CRLF. A shared public-CLI scenario
imports a 1,300-task chain, checks full and limited views, rejects a deep cycle
without writing, and completes the actual ready task. It runs from local sources,
a fresh Bash wrapper, and an isolated wheel built from the extracted sdist.

## Measurement method and limits

The complete ZIP retains the driver and all raw samples under
`verification/0.16.0/`. Run the same driver in separate processes against each
extracted source tree; it creates only disposable projects:

```bash
python3 verification/0.16.0/benchmark_queries.py \
  --source /path/to/queuetie-0.15.0 \
  --output /tmp/before.json --repeats 7 --skip-cli
python3 verification/0.16.0/benchmark_queries.py \
  --source /path/to/queuetie-0.16.0 \
  --output /tmp/after.json --repeats 7 --skip-cli
```

The sequential comparison uses one warmup and seven timed samples per query,
reporting medians on 12-task, 1,000-independent-task, 1,000-task-chain and original
Plymux workloads. It records exact source/workload hashes and response digests.
Separate exploratory runs also include end-to-end CLI startup, snapshot I/O and
JSON rendering. The archive's measurement report distinguishes those from query
times over an already parsed in-memory snapshot. Do not apply an in-process
forecast ratio to every CLI command: startup, Git/filesystem latency, parsing,
requested output size and shared-host noise can dominate other invocations.

Performance tests assert operation counts and semantic parity, never elapsed-time
thresholds. These bounded results characterize the selected workloads; they are
not a universal throughput guarantee or a claim that further bugs are absent.
