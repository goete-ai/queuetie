# Roadmap views acceptance review — G40.1

This review applies the [testing scope policy](TESTING.md#choose-the-verification-scope)
to the `roadmap-views` sequence at `aeb7b1a` (`40.03: completed`).
[TASKS.md](../TASKS.md#todo-g40-1) owns gate completion and [DONE.md](../DONE.md)
owns the native acceptance record. This document records the review after every
required member is complete; native gate completion is a separate step.

## Members and evidence

All three members have one native completion cycle with managed evidence:

| Member and commit | Delivered outcome | Applicable evidence |
| --- | --- | --- |
| 40.01 (`329e131`) | The [roadmap contract](ROADMAP-VIEWS.md): release, milestone, member and gate structure; ordering that implies no dependency; counting, links, filters and bounds; five examples and a review-coverage table. | `test_roadmap_contract` (4 tests) builds examples 1-4 through the API and checks every fact cited from the existing reports. It caught two contract errors before completion: only completed work may overlap, and two legacy gates in one group keep their final-group-gate edge. |
| 40.02 (`8e0bd67`) | `status --roadmap`, `snapshot.roadmap_status()` and the `roadmap` generated view, built from the milestone and release reports' own helpers; bounded member rows and outside blockers. | `test_roadmap` (8 tests) and `test_roadmap_scale` (1 test). A 30-module, 429-test focused regression run over views and config, CLI contract, completion and help, the Python API, delivery, milestones and labels passed. |
| 40.03 (`aeb7b1a`) | The maintained [example project](ROADMAP-VIEWS.md#example-project-and-qualification) and its qualification. | `test_roadmap_workflow` (source) and `test_roadmap_workflow_installation` (fresh and reused launcher, offline wheel from a hash-verified sdist). |

Product code (`src/`) has not changed since 40.02, so 40.02's regression run
still applies to the current tree.

## Gate requirement crosswalk

| G40.1 requirement | Evidence |
| --- | --- |
| Each member meets its acceptance criteria | 40.01: examples cover a multi-milestone release, overlapping and unowned work, a sequence crossing milestones, a changed accepted scope and a large catalogue, with no stored-format change. 40.02: views match the delivery and milestone reports (asserted field by field), display order adds no edges (constraints come only from graph edges, unchanged when member order is reversed) and output stays bounded. 40.03: the connected example and the affected regressions pass in every installation mode. |
| Documentation | [ROADMAP-VIEWS.md](ROADMAP-VIEWS.md) documents usage, configuration, JSON fields, structure, ordering, counting, links, filters, measured bounds, the example and its qualification. [PYTHON-API.md](PYTHON-API.md), [TESTING.md](TESTING.md#roadmap-views-qualification-4003), the docs index and the CHANGELOG link to it. Documentation link tests pass. |
| Bounded output | Member rows and outside blockers are capped per milestone (`member_limit`, default 50), with counts complete. On 1,290 tasks with 40 milestones in 3 releases: report 0.7 s, generated document 265 KB, JSON about 850 bytes per displayed row and under 300 KB at `--member-limit 5`. The scale test caught and fixed a version costing about 8 s per write. |
| Preservation of existing views | The roadmap is a new, opt-in view kind. The existing pending, completed, deferred, review, delivery and labels renderers are unchanged, and their tests (`test_label_reports_cli`, `test_unplanned_review_views`, `test_delivery_reports_cli`, `test_native_workflow` and others) passed in 40.02's regression run. |
| Preservation of history | Roadmap reads write nothing (asserted with file snapshots, and provider guards in `test_roadmap`). No task, state or journal format changed. Changed accepted scope is shown from the retained acceptance snapshots without altering them. |

## Actual results

Run for this review on macOS 26.6.2 (Darwin 25.6.0) arm64 with CPython 3.14.5
(`.venv/bin/python`, which has the setuptools build backend), at `aeb7b1a` with
only the gate's own selection uncommitted:

```sh
PYTHONPATH=src:tests .venv/bin/python -m unittest test_roadmap test_roadmap_contract \
  test_roadmap_scale test_roadmap_workflow test_roadmap_workflow_installation
```

Result: 16 tests passed in 92 seconds, combining every roadmap module on the
integrated tree, including the release-tier launcher and offline-wheel
qualification. Reused without rerunning: 40.02's 30-module, 429-test focused
regression run, on unchanged product code.

## Limits

- **Not run:** the full suite and platform matrices. This is focused gate
  evidence, not full-suite or release acceptance.
- **Platform:** only macOS arm64 with CPython 3.14.5 was exercised.
- **Deferred:** one file per release (`split`) moved to
  [42.01](../TASKS.md#todo-42-01). It needs the generated-view durability model
  extended to content-derived output paths. The bounded single file satisfies
  the 40.01 definition's "one file per release, or pages".
- **Out of scope:** the migration-impact summary
  ([41.01](../TASKS.md#todo-41-01)) and every other gate.
- **Not run on real data:** no roadmap was generated from Plymux's own
  catalogue; the scale results come from synthetic catalogues of comparable size.
