# Supported Python and bulk workflows — 28.05

For incremental labels, explicit all/any matching and current grouped views,
see the [connected label workflow](LABEL-WORKFLOWS.md) and its maintained public
example. It preserves completed cycles while new milestone acceptance is pending.

The [sequence size workflow](SEQUENCE-SIZE.md#run-a-complete-example) connects
disabled defaults, both bases, warning/enforcement, final-count authoring and
truthful correction through the same supported API and installed CLI.

The maintained [python_bulk.py example](examples/python_bulk.py) uses only
`queuetie.api` to create a disposable backlog, inspect filtered delivery reports,
apply heterogeneous edits, transfer accepted work and explicitly requalify gates.
It is exercised from source and from an offline installed wheel built from the
verified source distribution. The [API guide](PYTHON-API.md), [preview vocabulary
and bounds](BULK-PREVIEWS.md), [publication contract](BULK-PUBLICATION.md) and
[version-1 compatibility contract](PYTHON-API-CONTRACT.md) own the detailed rules.

## Run the example

Python 3.11 or newer is required. From this repository, choose a fresh absolute
path; the example refuses an existing root:

```bash
PYTHONPATH=src python3 -B docs/examples/python_bulk.py /absolute/path/to/new-example
```

With an installed package, copy `docs/examples/python_bulk.py` from the matching
source distribution, change to a directory outside the checkout and run it with
that installation's Python. Do not set PYTHONPATH:

```bash
/absolute/path/to/venv/bin/python -B /path/to/python_bulk.py /absolute/path/to/new-example
```

The script prints JSON only after its assertions and native strict check pass.
Its completion messages are explicit caller claims in the disposable project;
queuetie does not run tests or infer acceptance from those strings. Keep your own
verification evidence before recording completion in a real project.

Use supported imports such as `from queuetie.api import API_VERSION, Project,
ApiError`. A Project needs an absolute `str` or `Path`, canonicalizes the root
and does not initialize it implicitly. Call `project.command("initialize")`
deliberately. Optional-task policy belongs to the Project. Captured snapshots
release their reader lock, retain one generation and return detached data;
refresh explicitly to observe later writes. Avoid importing private Tracker,
state, locks or writer modules in application scripts.

## What the example proves

1. Milestones `red` and `blue` own ordinary tasks; `infra` owns external task
   `09.01`. Only `01.01` has label `visible`. A release report filtered to that
   label and one row still diagnoses `01.02`'s external `09.01` blocker and the
   omitted blue acceptance gate. Filters change presentation, not scope or
   dependencies. A release commitment alone does not add an acceptance edge.
2. One request creates `$parser`, edits different fields on two existing tasks,
   creates a real execution sequence and enlarges red ownership while supplying
   the release's missing typed acceptance prerequisite. Its acknowledgements
   are literal reviewed decisions. The created task requires
   `sequence:base:implementation`; this expands the captured sequence's ordinary
   work rather than inventing a second scheduling graph. A `$parser` string in
   prose remains literal. Existing IDs, aliases, parentage and units persist.
3. Capture, preview and apply use one reviewed revision. Preview reserves no ID;
   apply rechecks under the native lock. A retained exact retry returns the same
   allocation and operation identity. The original snapshot still has the old
   priority; refresh observes the published value.
4. Explicit individual completions record implementation and gate acceptance.
   A generic `edit` cannot change `disposition` or authorize lifecycle decisions.
   A milestone correction without consent previews its exact missing actions
   and cannot publish, even when all implementation tasks are complete.
5. Moving `01.02` to blue supplies its obligation destination, retains its
   `09.01` execution dependency, and explicitly retains red's external obligation
   as `task:09.01:completion`. The public native `move_tasks` dry run agrees on
   the required gate acknowledgements and reopenings. The proposal supplies
   those exact decisions, preserves the completed task and original evidence,
   and reopens the affected gates. Only separate evidenced completion commands
   accept their new scopes. Original acceptance snapshots/messages/cycle IDs
   persist alongside the new cycles.
6. An exact historical retry after later acceptance returns `stale_retry`.
   Matching values do not establish that an old request remains replayable.

The example's fixed consent is appropriate for this known fixture. For other
projects inspect `required_actions`, missing/unexpected actions, obligation
diagnostics and the final diff. Decide explicitly, preview the approved intent
again, and apply its revision. Do not automatically copy arbitrary impact into
consent. Planning changes, selection clearing, hold cancellation and reopening
are explicit native delivery decisions; completion remains a separate command.

## Errors, concurrent writers and recovery

Catch `ApiError` and inspect `code`, `reason`, `publication`, `recovery` and
detached `details`. Error text is not a contract. Preserve the original request,
request key, revision and returned allocation/operation identity for recovery.

| Observation | Caller action |
| --- | --- |
| Invalid field, graph, ownership, obligations or missing/excess consent | Correct the complete proposal and inspect a fresh preview. No partial member edits are published. |
| `stale_revision`, `not-started` | Capture again, review the competing change and preview the intended new generation. Preserve the winner's edit. |
| `request_id_conflict` | Inspect native history; the key already names different intent. Do not replace that intent under the old key. |
| Retained `already_applied=True` | Use the original allocation/operation identity. A settled retry does no provider work or file repair. |
| `recovery_pending`, durable intent or authoritative interrupted change | Preserve inputs. Retry the exact original request with its original revision, or explicitly call `project.command("sync")`. Capture diagnoses pending work without recovering it. |
| Another writer finishes recovery before the retry obtains its lock | The retry rechecks native history under the lock and returns the retained result. If later definitions/claims changed, it returns `stale_retry`. |
| Settled result with `authoritative`, `sync` and stale view paths | Call sync explicitly; the catalogue is authoritative already. |
| `unknown`, `inspect`, or recovery input conflict | Preserve files and inspect native intent and the changed inputs before proceeding. No rollback or new acceptance is implied. |

Atomic replacement remains per file. Managed readers diagnose unfinished intent;
raw filesystem readers can observe intermediate replacements. Exact recovery
retains native intent/child/cycle identities and accepted validation fingerprints,
without rerunning providers or reallocating IDs. Explicit model requests retain
the native validation and host authority rules; ordinary tracking needs no
optional provider or UI dependency. No callback runs under a writer lock.

## Regression ownership and qualification

| Promise | Focused owner |
| --- | --- |
| Supported exports, input bounds, error categories and compatibility | `test_python_api_contract.py`, `test_python_api.py` |
| Detached snapshots, queries, individual commands and native CLI parity | `test_python_api.py`, `test_python_api_workflow.py` |
| Allocation, ordinary authoring and homogeneous batch edits | `test_allocation.py`, `test_authoring.py`, `test_batch_edits.py` |
| Bounded heterogeneous final graph, typed intent and explicit decisions | `test_bulk_preview.py` |
| Single native publication, exact keys, fault boundaries and validation authority | `test_bulk_publication.py` |
| Moves, planning/correction composition and retained formats | `test_sequence_transfer_engine.py`, `test_sequence_transfer_publication.py`, `test_sequence_transfer_composition.py`, `test_sequence_transfer_composition_publication.py`, `test_sequence_transfer_composition_compatibility.py` |
| Ownership/obligations, reports, acceptance, typed references and recovery | `test_milestone_reorganization.py`, `test_milestone_reorganization_publication.py`, `test_delivery_reports.py`, `test_delivery_reports_cli.py`, `test_entity_prerequisites.py`, `test_entity_prerequisites_cli.py`, `test_state_storage.py` |
| This public example, filtered CLI equality, real stale/identical writers and competing recovery | `test_python_bulk_workflow.py` and shared `python_bulk_scenario.py` |
| Same example/races/recovery from a verified sdist-built offline wheel; origins, dependency absence and source preservation | `test_python_bulk_installation.py`; it also repeats the maintained individual API scenario from that wheel |

Reproduce the two new workflow checks separately using the selected interpreter:

```bash
python3 -m pip install -r requirements-dev.txt
python3 -B scripts/test.py --pattern test_python_bulk_workflow.py
python3 -B scripts/test.py --pattern test_python_bulk_installation.py
```

The installation check verifies every curated source input's hash/mode in the
sdist, builds the wheel from its extraction and installs with `--no-index
--no-deps` into a fresh venv. The scenario runs outside source without PYTHONPATH;
all loaded queuetie modules must originate in that venv's site-packages. Metadata
requires no runtime dependencies and the venv contains queuetie plus standard
venv seed packages (pip, and setuptools on Python 3.11).
Positive-control import guards reject optional provider discovery/resolution/
execution and UI imports in both the Python workflow and its native CLI children.
Controlled process barriers exercise actual cooperating writers without relying
on timing sleeps. Fault injection covers authoritative interruption, exact retry,
CLI sync winning the lock and a subsequent competing edit. DONE remains intact.

Task 28.05 qualification runs on macOS arm64 with CPython 3.14.5. Focused native
regressions retain their owners and applicable prior evidence under the
[testing scope policy](TESTING.md#choose-the-verification-scope). Source and
installed workflow passes do not establish a full-suite, Python 3.11 runtime,
other-platform or release-artifact pass. API_VERSION remains 1 and the development
package remains 0.21.0; this task does not publish a release or replace the
historical 0.21.0 release evidence. The [G28.1 review](PYTHON-API-ACCEPTANCE.md)
maps Group 28 evidence; its own native completion retains the acceptance decision.
