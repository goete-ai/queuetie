# Testing follow-ups

The [testing scope policy](TESTING.md#choose-the-verification-scope) and
[Codette prompts](../codette.toml) now use focused checks for routine work and
explicit integration/release checkpoints for broad qualification. The following
implementation work remains pending in Group 35. It does not reopen completed
gates or replace their historical evidence.

## Findings from the 2026-10-17 Codette run

The Claude turn for 34.01 lasted about 91 minutes before interruption. It launched
a full unchanged-HEAD baseline and a full modified-source run, alongside focused
checks. Neither full run produced its final report. Inspection of the retained
logs and temporary qualification reports established these separate problems:

- **Recursive qualification:** `ModelIntegrationAdmissionTests` patched the source
  root with an unresolved macOS `/var/...` temporary path. The qualification
  runner resolved its output to `/private/var/...` before comparing the two paths.
  The source-containment check failed to reject an output under that source.
  Instead, the negative test entered the real 47-module qualification, including
  itself. Baseline and modified scopes contained 1,043 and 1,050 tests respectively;
  six nested qualification launches remained on disk. See
  [the admission test](../tests/test_model_integration_gate.py) and
  [the runner](../scripts/check_model_integration.py).
- **Temporary-path failures:** provider configuration/trust fixtures rejected
  macOS temporary paths reached through a symlinked ancestor. Focused Codex
  integration improved to 16/17 passing with a canonical `TMPDIR`; the remaining
  assertion was a changed corpus count. The final full run omitted that environment
  workaround and encountered the path failures again. A fixture workaround is
  not evidence that every supported macOS path is correct.
- **Repeated expensive work:** the Codex integration module took 309.587 seconds
  and included 470 fresh worker executions. Broader Codex CLI qualification took
  623.063 seconds, then failed its source-preservation guard because another edit
  happened during the run; rerunning the source qualification class took 226.485
  seconds. Five-provider checks took 463.465 seconds. In contrast, 32 direct
  provider tests took 0.276 seconds, and the final two focused CLI regressions
  took 10.156 seconds. Durations overlap and must not be added as total wall time.
- **Frozen release evidence mixed with ordinary regression:** the release-matrix
  module reported the same six failures and three errors against unchanged HEAD
  and the working tree. Stale `source_identity` checks accounted for several
  outcomes; the sdist test also exposed a resolved/unresolved path assertion.
  Identical failure names alone do not establish that every underlying cause is
  identical. Release freshness and test portability need separate treatment.

These observations are diagnostic evidence from an interrupted run, not a passing
full-suite result or a benchmark of the suite's normal duration. Nothing here
claims that the Codex implementation or the testing fixes are complete.

## Planned work

| Item | Deliverable | Priority |
| --- | --- | --- |
| [35.01](../TASKS.md#todo-35-01) | Correct path admission and prevent negative harness tests from launching recursive qualification. | 70 |
| [35.02](../TASKS.md#todo-35-02) | Make temporary-path fixtures and qualification entrypoints portable on macOS without weakening trust checks. | 75 |
| [35.03](../TASKS.md#todo-35-03) | Separate routine, integration and release scopes; expose useful timings/progress and remove redundant expensive setup. | 80 |
| [35.04](../TASKS.md#todo-35-04) | Test release-matrix logic independently of the current frozen artifact, while retaining strict release freshness checks. | 85 |

These are planned tasks without an ordered sequence. The three repairs are
independent; 35.03 depends on them so its final regression checkpoint can use the
repaired harness and checker. Priorities place this work before release packaging;
existing active work stays selected. There are no new model overrides. Each task
has focused verification, and the testing
work is followed by one bounded, stable full-regression checkpoint before release
acceptance. Reuse that report only for the exact scope and inputs it covers;
exact-archive and supported-platform claims still need their own evidence.

Task 35.01 makes admission compare canonical paths and refuses a nested run of
the same G22.1 scope; its admission tests replace discovery and execution with
sentinels, so a broken check fails promptly instead of recursing. Task 35.02 makes
configuration/trust reads follow only host-managed aliases such as macOS `/var`,
compares fixture and report identities canonically, and records the temporary
root in qualification reports; the canonical-`TMPDIR` workaround is no longer
needed for the affected focused checks. The demo provider fixture also allowed
the macOS-injected `__CF_USER_TEXT_ENCODING` variable, which had caused the
`workflow_demo` `import_failed` failures on every macOS run. Do not delete failing cases, disable
trust boundaries or mark broad acceptance passed based on these workarounds.

Task 35.04 separates the two concerns: release-matrix checker regressions use a
plan freshly derived from the checkout, while the stale/missing-input comparison
with the retained matrix stays an explicit release audit with an isolated
diagnostic and a reviewed 23.04 refresh step.

## Scopes and measurements (35.03)

[`tests/scopes.json`](../tests/scopes.json) classifies all 248 modules: 121 routine,
85 integration and 42 release (see [TESTING.md](TESTING.md#maintained-scopes-timings-and-progress)).
Classification used a per-module survey of unchanged HEAD `dbb4d57` on 2026-10-18
(macOS 26.6.2 arm64, CPython 3.14.5, `scripts/run_qualification.py`, 4 workers):
2,571 seconds wall time, 4,193 of 4,326 discovered cases run, 92 failures and 792
errors across 93 modules, mostly macOS temporary-path identity defects in shared
fixtures. Summed module times were about 630 s routine, 4,900 s integration and
4,200 s release. Durations of modules that failed during class setup are not
representative, so those were classified by scenario nature.

Same-host, sequential before/after for `test_model_release_matrix` (35 cases, all
passing each time): 94.8 s at HEAD; 83.5 s after excluding never-audited
`verification/` evidence from each disposable source copy; 46.9 s after value-only
mutations reuse the class's single derivation of the unchanged checkout. Copied
trees are still derived afresh and every assertion is unchanged.

Task [33.01](../TASKS.md#todo-33-01) separately owns native machine-readable test
guidance. Prompt-level focused/no-tests decisions already work without that
feature. The existing [release matrix task](../TASKS.md#todo-23-04) and
[platform task](../TASKS.md#todo-07-01) still own final artifact and actual platform
evidence; this plan does not silently close either obligation.
