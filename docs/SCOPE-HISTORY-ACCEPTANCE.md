# Scope history and review baselines acceptance review — G38.1

This review applies the [testing scope policy](TESTING.md#choose-the-verification-scope)
to the scope-history sequence at `1cbd400` (`38.05: completed`).
[TASKS.md](../TASKS.md#todo-g38-1) owns gate completion and [DONE.md](../DONE.md)
owns the native acceptance record. This document records the review after every
required member is complete; native gate completion is a separate step.

## Members and evidence

All five members have one native completion cycle with managed evidence:

| Member and commit | Delivered outcome | Applicable evidence |
| --- | --- | --- |
| 38.01 (`c1f5610`) | The design [contract](SCOPE-HISTORY.md#design-contract-3801): recorded event kinds, observation start, named shared baselines versus personal positions, report semantics, boundaries and four examples. | `test_scope_history_contract` checks the premises against storage (which changes left no record, ordered second-resolution timestamps, free schema keys, earlier completions as facts). |
| 38.02 (`515a0ac`) | Membership history (state schema 11) recorded by one hook in native publication, with ledger `record` events, `unattributed` catch-up of hand edits and interruptions, lazy adoption, strict validation and a `check` warning. | `test_scope_history` (14 tests): every authoring path, interruption at each receipt boundary with sync and retry, legacy adoption, corruption. Routine (2,680) and integration (4,373) scopes passed at the time, after adjusting tests that pinned pre-history schemas. |
| 38.03 (`e9f4906`) | `baseline record\|list\|show\|retire` and the API (schema 12): positions not times, catch-up before pinning, permanent names, retirement that never alters history, native previews, revisions and project-wide request IDs. | `test_baselines` (11 tests). Routine scope: one documentation-count failure fixed and rerun. |
| 38.04 (`355cd5f`) | `baseline report` and `Snapshot.scope_report`: added, removed, withdrawn, recommitted, completed with cycles and reopened per scope; committed and done at both ends; tasks and gates apart; deduplicated combined totals; daily series from the observation day. | `test_scope_reports` (8 tests): report ends equal the independently captured project state at a baseline and now; overlap and reopened work; a fixture adopted mid-history. |
| 38.05 (`1cbd400`) | The user guide with plainly stated limits and client guidance, a maintained example and a connected scenario. | `test_scope_history_workflow` (source) and `test_scope_history_workflow_installation` (fresh and reused launcher, offline wheel from a hash-verified sdist), including legacy adoption and interrupted publication. |

## Gate requirement crosswalk

| G38.1 requirement | Evidence |
| --- | --- |
| Each member meets its acceptance criteria | 38.01: the contract covers every listed decision and its premises are checked. 38.02: replay from the observation start equals current membership after every authoring path, and writes that change no membership leave legacy states unchanged. 38.03: a baseline recorded before scope changes compares correctly afterwards, and retirement leaves history and the comparison unchanged. 38.04: reports equal a replay of recorded events and refuse times before the observation. 38.05: the connected scenario and the affected regressions pass in every installation mode, and the [Limits](SCOPE-HISTORY.md#limits) section states the observation-start limit first and plainly. |
| Documentation | [SCOPE-HISTORY.md](SCOPE-HISTORY.md) (quick start, limits, client guidance, commands, report options, qualification and the design contract), [FORMAT.md](FORMAT.md#scope-history-and-state-schema-11) (schemas 11 and 12), [USAGE.md](USAGE.md), [CLI-CONTRACT.md](CLI-CONTRACT.md), [PYTHON-API.md](PYTHON-API.md), [TESTING.md](TESTING.md#scope-history-qualification-3805), the docs index and the CHANGELOG. Documentation tests pass. |
| Client-facing JSON stability | The CLI's `data` equals the API result (asserted in `test_scope_reports`, `test_baselines` and the connected scenario). `test_scope_history_json` (added by this review) pins the field names of reports, series, baseline lists, comparisons and write results, so a change to them must be deliberate. |
| Preservation of existing history | History and baselines add keys only: `test_scope_history_json` and `test_scope_history_contract` assert that every earlier record is unchanged; legacy adoption keeps all prior records and places them before the observation; nothing earlier is reconstructed. Projects that cannot carry the newer schemas stay as they are. |
| No unacknowledged regression | Full routine and integration scopes on the integrated tree (below). Tests changed by the members are listed in their evidence: they pinned pre-history schemas or byte-identical state, or simulated legacy projects with fresh ones, and now use explicit legacy fixtures or compare without the additive history. |

## Actual results

Run for this review on macOS 26.6.2 (Darwin 25.6.0) arm64 with CPython 3.14.5
(`.venv/bin/python`, which has the setuptools build backend), at `1cbd400` with
only the gate's selection, this review and `test_scope_history_json` uncommitted:

```sh
.venv/bin/python -B scripts/test.py --scope routine --json-report build/g38/routine.json
.venv/bin/python -B scripts/test.py --scope integration --json-report build/g38/integration.json
PYTHONPATH=src:tests .venv/bin/python -B -m unittest test_scope_history_json test_test_scopes
```

- Routine scope: 2,699 tests passed (1,028 seconds).
- Integration scope: 4,396 tests passed (3,535 seconds).
- `test_scope_history_json` with `test_test_scopes`: 24 tests passed.

Reused without rerunning, on unchanged inputs: 38.05's release-tier
qualification (`test_scope_history_workflow_installation`, fresh and reused
launcher and offline wheel) and `test_docs`.

## Limits

- **Observation start:** history begins at a project's first membership change
  or baseline after upgrading; earlier membership is unknown and is never
  reconstructed. Work completed earlier appears only as completed before
  observation.
- **Hand edits:** membership hand edits are recorded late, as `unattributed`;
  checkbox and disposition hand edits are not recorded events.
- **Not run:** the full release scope beyond 38.05's own installation
  qualification, and platform matrices. This is gate evidence, not full-suite or
  release acceptance.
- **Platform:** only macOS arm64 with CPython 3.14.5 was exercised.
- **Not run on real data:** this repository's own tracker has not adopted a
  history (its state is still schema 8), and no report was produced from
  Plymux's live catalogue; adoption was exercised on its recorded fixture.
- **Out of scope:** the client visualizations, which belong to queuetie-tui and
  queuetie-web.
