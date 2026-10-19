# Native per-task testing guidance — 33.01

Task metadata can express an advisory testing decision. It supplies no test
result, scheduling edge or acceptance exemption. Full task definitions and
explicit acceptance checks still govern completion; conflicting requirements
must remain visible and be resolved before declaring success.

## Contract

Omitting `test_guidance` inherits the consuming runner's defaults, independently
of parents, sequences, groups, milestones and releases. There is no project test
runner, arbitrary command field or workflow engine. Authored objects accept only:

| Key | Values and meaning |
| --- | --- |
| `run_tests` | Exact `"inherit"`, `"required"` or `"not_needed"`: whether relevant existing tests need running. Omission means inherit. |
| `new_tests` | The same selectors, independently describing whether new tests must be added. Omission means inherit. |
| `rationale` | Nonblank Unicode text, at most 4,096 UTF-8 bytes, without NUL/unpaired surrogates. Required whenever either selector is not_needed. |

Unknown keys, invalid types/selectors, blank/oversized rationales and stored null
are refused before publication. Empty objects or explicit inherit still delegate.
No boolean coercion or title/prose classification occurs. This is a whole-field
replacement; omission during edits preserves it, and clear removes it. Unicode
text is preserved; serialization escapes comment delimiters as data.

Running existing tests and adding tests are separate decisions. For example,
require an existing regression run without requiring new tests. Conversely,
`run_tests=not_needed` with `new_tests=required` remains an advisory conflict;
both choices stay visible and cannot authorize bypassing acceptance. Non-test
validation such as links or native integrity remains explicit in the task and
rationale. A rationale is a caller's explanation, not proof that tests passed.

## Author and inspect

These commands assume an initialized target and existing edit IDs. Guidance
supports dotted task IDs and gates through the ordinary task verbs:

```bash
./queuetie --root /absolute/project add 01.01 --title "Review prose" \
  --test-guidance '{"run_tests":"not_needed","new_tests":"not_needed","rationale":"Prose only; validate links and native integrity."}'
./queuetie --root /absolute/project edit G42.1 \
  --test-guidance '{"run_tests":"required","new_tests":"not_needed","rationale":"Existing integration checks cover this gate."}'
./queuetie --root /absolute/project status G42.1 --context --json
./queuetie --root /absolute/project edit 01.01 --clear-test-guidance
```

JSON and clear flags are mutually exclusive and nonrepeatable. Sequence,
milestone and release container edits refuse these task fields. `--also` replaces
the same object on every explicit target with ordinary atomic validation; it
does not propagate to descendants or joint peers. No-ops preserve bytes/mtimes.

Supported Python uses the same field and native rules:

```python
from queuetie.api import Project
project = Project("/absolute/project")
project.command("edit_task", {"ident": "01.01", "changes": {
    "test_guidance": {"run_tests": "required", "new_tests": "inherit"}
}})
snapshot = project.capture()
guidance = snapshot.status("01.01", context=True).data["test_guidance"]
project.command("edit_task", {"ident": "01.01", "changes": {"test_guidance": None}})
```

`add_task(test_guidance=...)` and heterogeneous create/edit proposals accept the
same object; edit/bulk `None` clears it. Authored metadata retains the raw object.
Status, context members, inventory and history expose a detached normalized
`test_guidance`: `source="task"|"inherited"`, both selectors, and `rationale`
(null if absent). Unset means inherit, not no-tests. Human item/context output
displays guidance. This is an additive version-1 API report field; API_VERSION
stays 1, development package stays 0.21.0 pending designated release work.

Normal revisions, locks, metadata validation and publication still apply.
Concurrent changes to explicitly edited guidance invalidate captured/model
authoring input; unrelated model edits preserve fresh guidance. Comparison
reports authored guidance changes. Completed task/scoped-gate edits retain old
cycles and frozen acceptance. Remove/restore, truthful reopening, off-plan
creation/recovery and planning preserve it. Archived history shows captured
guidance. Guidance never turns a failed acceptance check into a pass.

## Representative consumer

The maintained [consumer example](examples/test_guidance.py) prints a recommendation
from a supported captured context. It runs no tests/commands, selects no work and
records no completion:

```bash
PYTHONPATH=src .venv/bin/python -B docs/examples/test_guidance.py /absolute/project 01.01
```

Caller-supplied defaults apply independently to inherit selectors. The example
considers every joint-unit member; one no-tests member cannot exempt an inherited
or required peer. New-tests-required prevents its no-tests branch; contradictory
guidance stays flagged. Results retain full definitions and
`acceptance_review_required=true`. The revision is the captured API revision,
not Git HEAD or a test result. Consumers must review explicit acceptance and
record actual evidence; this example does not parse prose to resolve conflicts.

## Codette handoff

Inspection of the adjacent Codette checkout shows its completed `CODETTE-020`
feature concerns legacy freeform no-test hints. Its current
`src/codette/task_engine.py` `_task_line_text()` reads TODO/DONE through
`parse_tracker_snapshot()`. The `src/codette/tracker.py` TASK_ID_RE matches
letter-prefixed IDs such as CODETTE-020, not queuetie's dotted/gate IDs. Both
`process_task()` and checkpoint phase `PHASE_REQUIRES_TESTS` use that hint path
before choosing `initial` versus `initial_no_tests`.

**Codette's native consumer integration is separately pending in the Codette
project.** Metadata and this repository's prompts do not enable that branch.
The concrete handoff is to extend its existing `src/codette/queuetie.py` status
adapter with native guidance/context, then change both task-engine paths to use
that structured data when queuetie is enabled. Preserve configured defaults for
inherit/missing guidance; expose both axes/rationales and all joint members;
retain acceptance review. Do not infer from TODO/title text or add another prose
parser. Preserve its CODETTE-020 hint path for legacy tracker mode.

Downstream checks must cover dotted/gate IDs, defaults, explicit no-tests versus
no-new-tests-only, joint members/conflicts, checkpoint/resume and both initial
prompt branches with mocked agents. No live model is needed. Native query errors
are failures, not an empty queue or a testing exemption. Local codette.toml
prompts direct the agent to advisory guidance; the example independently verifies
the handoff contract. Codette source/queue remain untouched. Exact read-only
downstream inputs and the pending handoff are recorded in this task's evidence;
no downstream implementation or execution is claimed.

## Verification

`test_test_guidance.py` owns CLI/callable authoring and reads, malformed/Unicode
inputs, clear/no-op/batches, completed/scoped-gate claims, remove/restore, off-plan
interruption/sync/planning, bulk/exact retry, real stale writers, model guards,
comparison and the representative consumer. Existing API, catalogue, inventory,
completion, model, batch, bulk and retained-creation/transfer owners cover affected
shared behavior. Follow the [scope policy](TESTING.md#choose-the-verification-scope):
reuse current passing inputs and run only missing/affected checks. Focused results
establish neither full-suite nor platform or final release acceptance.
