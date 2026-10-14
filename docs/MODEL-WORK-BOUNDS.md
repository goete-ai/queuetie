# Bounded model lookup, validation and reporting work

Task 22.05 protects the cost of ordinary tracking and makes explicit model-work
budgets measurable. The implementation does not change scheduling, raw requests,
provider selection, authorization, publication freshness, or the complete-report
contract. It adds no persistent cache, implicit refresh or remote model lookup.

## Work and retention contracts

Ordinary task commands remain provider-free. The large-catalogue regression runs
`status --all`, addressed context, `plan`, `next`, ordinary `check --generated`
and unit-only checks against 1,024 tasks with native requests. A fresh per-process
tripwire rejects provider-service imports, candidate reads/scans, entry-point
enumeration, direct code execution and network resolution. It also leaves broken
project, user, bundled and installed-entry-point candidates discoverable. The
tripwire has independent positive-control tests; absence of a log alone is not
the evidence that it was active.

Explicit resolution still discovers metadata and captures only the requested,
enabled candidates. It does not load an unrelated provider to warm a cache.
Tests count actual approved worker executions for one-, two- and five-provider
subsets and check a complete 256-task public model report. Repeated exact
successful requests share one execution while their results are retained; each
emitted row remains detached and carries truthful original-execution provenance.
The same cache contract covers deterministic invalid specifications. Unavailable
or transient failures are not memoized. Eviction, disabled retention and
individually oversized entries may require a later request to execute again.
There is no unbounded promise to remember every distinct request in a catalogue.

The cache now has a digest-to-final-key index. Hits and misses do not scan its
LRU entries, including at the hard maximum of 4,096 entries. The final cache key
still includes the loaded API/plugin/description identity. The index shares the
same lifetime as the entries: eviction, clear, invalidation and close remove the
corresponding references. It does not bypass configuration, artifact or authority
checks. In the stable measured fixture, there are two discovery observations and
one selected artifact capture per explicit request, including hits. This required
freshness work is not represented as zero-cost reuse.

The existing [invocation budgets](PROVIDER-INVOCATIONS.md) remain 128 entries,
8 MiB of retained serialized payload/capture/key bytes, and 128 provider pins by
default. Hard ceilings are 4,096 entries/pins and 64 MiB retained payload bytes.
Index/container references are bounded by entry count; the serialized-byte budget
does not claim to measure Python object overhead, process RSS or plugin heap use.
An individually oversized result is returned intact, not truncated for retention.

The [worker limits](PROVIDER-LIMITS.md) and [result boundary](PROVIDER-RESULTS.md)
remain independent: 16,384 decoded UTF-8 request bytes, a 1 MiB complete worker
reply, 65,536 incidental bytes per stream, and description depth 32 by default.
The complete host resolution, including provenance, also has a 1 MiB ceiling.
User ceilings and stricter project budgets are enforced rather than silently
raised. Existing hostile-worker tests exercise exact/next-byte boundaries,
Unicode escape expansion, noisy import/parse, deep replies, oversized diagnostic
sets, malformed transport, timeouts, cancellation and descendants. A new
invocation-level test cancels a real worker after cache churn and verifies leader
reaping, closed descriptors and disposal of the result index. Trusted Python is
not a memory sandbox; these are data, retention and cleanup bounds, not a worker
RSS limit.

## Linear report construction and safe previews

Unit checking reads every complete member once and builds every emitted unit
once. Tests cover 1,024 and 4,096 tasks split into singleton units, groups of 32,
and one large joint unit, retaining completed members. Existing exact-request
aggregation tests cover delegation, uniformity, mixed requests and conflicts.

The request walker uses an iterator frontier with O(depth) auxiliary state,
instead of retaining every sibling and its path in a wide report. It visits only
native dict/list containers; `metadata`, raw request values and provider-owned
`model_resolution` subtrees are not additional resolution targets. Decoration
never constructs unused display paths. Human traversal preserves the same order
and path spelling and constructs a linked path only when emitting a request row.
Its work is linear in traversed structure plus emitted path characters, rather
than all ancestor-prefix copies. This is a walker guarantee, not a new promise
that arbitrary deeply nested objects can pass every public JSON/report boundary.

Complete catalogue reports still contain all selected task/unit/member rows.
There is intentionally no silent global truncation or fixed total-output cap
independent of catalogue size. Their allocation/output is proportional to the
emitted rows and their bounded raw/resolved values; the retained invocation cache
is a separate budget. The absent-row regression doubles the row count and
asserts the exact corresponding JSON-size increase, not a timing ratio.

Compact previews inspect at most 80 source characters in their first JSON
encoding, then whole escape/scalar tokens up to the same display budget. They no
longer encode a maximum-length specification before clipping it. The provider
identifier and explicit `... (truncated)` suffix are outside that 80-character
preview budget. Seeded differential tests retain the prior exact spelling at
escape boundaries. Full JSON and full human request text remain lossless; shell
syntax, control characters, Unicode direction markers and comment delimiters
remain literal data rather than terminal or shell effects.

## Reproduce the measurements and guards

From a source tree with Python 3.11 or later:

```sh
python3 -B scripts/test.py --pattern 'test_*work_bounds.py'
python3 -B scripts/test.py --pattern 'test_provider_invocation.py'
python3 -B scripts/test.py --pattern 'test_provider_worker_bounds.py'
python3 -B scripts/test.py --pattern 'test_model_units.py'
python3 -B scripts/benchmark_model_work.py --output /tmp/model-work-after.json
```

Use the **same benchmark script** for both versions, changing only the source
root and output path:

```sh
python3 -B scripts/benchmark_model_work.py --source-root /path/to/baseline \
  --sizes 256 2048 8192 --cache-sizes 32 128 1024 4096 \
  --requests 40 160 --repeat 2 --output /tmp/model-work-before.json
python3 -B scripts/benchmark_model_work.py --source-root /path/to/proposed \
  --sizes 256 2048 8192 --cache-sizes 32 128 1024 4096 \
  --requests 40 160 --repeat 2 --output /tmp/model-work-after.json
```

The runner refuses existing evidence paths and bounds fixture sizes/repetitions.
It uses temporary projects and local shipped conformance inputs. It records every
elapsed-time and `tracemalloc` sample, output sizes, exact source-file hashes,
benchmark hash, interpreter/platform, worker/capture/discovery counts and cache
state before/after close. Pure cache probes seed validated synthetic results;
only the separately labeled resolution probes execute providers. Streaming
resolution measurements sum output bytes without retaining a full catalogue;
complete-report allocation is measured separately. Host tracing excludes worker
allocations, prebuilt fixture objects and unrelated process RSS.

There are no wall-clock release thresholds, fixed-duration soaking or exhaustive
model combinations. The retained measurements are observations of one environment,
not portable performance claims. Focused regression owners also include
`test_model_inspection.py`, `test_model_resolved_inspection.py`,
`test_model_checks.py`, `test_model_presentation_completion.py`,
`test_provider_resolution.py`, the worker protocol/result suites, and the source
and wrapper integration scenarios for the affected interfaces.

## Retained observations

The before run uses baseline `21fb4dc2a783ccfdc75f958e0e7b4ea2e73fd958`.
Raw samples and source identities are retained in
[before measurements](measurements/model-work-22.05-before.json) and
[after measurements](measurements/model-work-22.05-after.json).
The companion task notes record actual commands, chronological failures and
successful reruns. The initial new guard run deliberately failed on the baseline;
the same structural assertions pass on the proposed source.

Both runs used the identical benchmark (SHA-256
`2d3a2b1807638a1051b5ff40e979341f814a1d11670c4d63f3863805029d1bc6`),
CPython 3.13.5 on Linux x86_64, with two samples per bounded fixture. The following
are first-sample observations, not release limits:

| Probe | Before | After |
| --- | ---: | ---: |
| 256 lookups, 4,096 retained entries: entries examined | 1,048,576 | 0 |
| Same pure lookup probe: elapsed milliseconds | 560.317 | 115.405 |
| 8,192-row walker: peak traced host bytes | 944,572 | 2,694 |
| 8,192-row complete absent report: output bytes | 2,482,177 | 2,482,177 |
| 8,192 members: raw request property reads | 8,192 | 8,192 |
| 16,384-byte ASCII compact preview: largest encoded input, characters | 16,384 | 80 |
| 16,384-byte escape compact preview: peak traced host bytes | 104,138 | 6,407 |
| 160 requests to two providers: real worker executions | 2 | 2 |
| Same real resolution probe: cache hits / selected artifact captures | 158 / 160 | 158 / 160 |
| Same real resolution probe: elapsed seconds | 7.767 | 8.164 |

The compact ASCII/escape/Unicode output hashes match exactly across both versions.
The 256/2,048/8,192-row walker peaks after the change were 2,632/2,694/2,694 bytes;
the complete reports still allocate and emit all their rows. Cache entry scans
were zero at every measured capacity (32, 128, 1,024 and 4,096). Every unit probe
read each member once, and every real-resolution probe closed with zero entries,
retained payload bytes and provider pins. No unrelated provider worker ran.

End-to-end resolution is **not** claimed to be faster: its two 160-request samples
were 7.767/7.747 seconds before and 8.164/8.292 seconds after. Required freshness
and artifact checks still run, and process/allocator effects dominate these small
worker fixtures. Provenance contains environment-dependent source/temporary
paths, so real-resolution serialized sizes can differ across roots; their raw
request and call-count contracts, not byte-identical provenance, are compared.

This task does not close the five-provider integration gate, the documentation
sequence, any platform requirement or a release gate. No provider service, model
execution, account access or minimum-version/macOS qualification is claimed.
