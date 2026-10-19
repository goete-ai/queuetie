# Runnable label navigation and completed-work review — 29.03

Labels classify current task definitions independently of milestone ownership,
sequence order and acceptance. The maintained [public Python example](examples/label_workflows.py)
creates disposable work, including completed implementation, an archived record,
an off-plan idea and a release with two milestones. It changes classifications
without changing those delivery or execution relationships.

From this source root, run the complete example on a fresh absolute directory:

```bash
label_demo_parent="$(mktemp -d)"
PYTHONPATH=src .venv/bin/python -B docs/examples/label_workflows.py "$label_demo_parent/project"
./queuetie --root "$label_demo_parent/project" status --labels
./queuetie --root "$label_demo_parent/project" status --milestone review --json
```

For an installed package, use its Python without PYTHONPATH and the example from
the extracted source distribution. The example refuses an existing root. Its
completion messages are caller claims in a demonstration, not tests performed
or certified by queuetie. No real backlog, account or model service is needed.

## The same workflow through CLI and Python

To follow individual CLI steps before the Python bulk/navigation portion,
initialize another fresh example:

```bash
label_cli_parent="$(mktemp -d)"
export LABEL_WORKFLOW_ROOT="$label_cli_parent/project"
PYTHONPATH=src:docs/examples .venv/bin/python -B - <<'PY'
import os
from pathlib import Path
from label_workflows import initialize

initialize(Path(os.environ["LABEL_WORKFLOW_ROOT"]))
PY
./queuetie --root "$LABEL_WORKFLOW_ROOT" edit 01.01 --labels kept obsolete
./queuetie --root "$LABEL_WORKFLOW_ROOT" edit 01.01 --add-labels review --remove-labels obsolete --dry-run --json
./queuetie --root "$LABEL_WORKFLOW_ROOT" edit 01.01 --add-labels review --remove-labels obsolete
```

`--labels` remains complete-set replacement. The first command supplies the
existing set and is an exact no-op; omitting --labels preserves the set, while
passing --labels without values clears it. Incremental intent preserves `kept`.
An existing addition or absent removal is a no-op. Normalized duplicates collapse;
replacement mixed with deltas or overlapping add/remove intent fails as a whole.

The Python portion uses only supported queuetie.api operations and ordinary
configuration authoring. It previews Unicode additions/removals for completed
01.03, applies heterogeneous per-task changes and verifies exact bulk retry:

```bash
PYTHONPATH=src:docs/examples .venv/bin/python -B - <<'PY'
import json
import os
from pathlib import Path
from queuetie.api import Project
from label_workflows import execute

print(json.dumps(execute(Project(Path(os.environ["LABEL_WORKFLOW_ROOT"]))), ensure_ascii=True))
PY
./queuetie --root "$LABEL_WORKFLOW_ROOT" status --label review --label kept --json
./queuetie --root "$LABEL_WORKFLOW_ROOT" status --label review --label kept --label-mode all --json
./queuetie --root "$LABEL_WORKFLOW_ROOT" status --labels --label-scope live --limit 1 --offset 1 --json
./queuetie --root "$LABEL_WORKFLOW_ROOT" status --labels --label-scope archived --limit 1 --offset 1 --json
./queuetie --root "$LABEL_WORKFLOW_ROOT" status --labels --disposition unplanned --json
./queuetie --root "$LABEL_WORKFLOW_ROOT" status --release v1 --label review --label kept --label-mode all --limit 1 --json
./queuetie --root "$LABEL_WORKFLOW_ROOT" check --generated --strict-evidence
```

Default repeated-label matching is OR (`any`); explicit `all` requires both.
Normalized empty lists impose no restriction; unknown labels match no tasks.
Other categories intersect. Pagination describes one captured current inventory,
not a saved cursor. [Label scope/count rules](LABELS.md) distinguish task, gate
and live/archive unit counts and explain why overlapping groups cannot be summed.

Actual example outcomes on source and the installed wheel:

| Observation | Result |
| --- | --- |
| Completed 01.03 current labels | café, kept, review |
| Default/explicit any over review and kept | 4 tasks, including the archived kept classification |
| All over review and kept | 2 tasks: 01.01 and 01.03 |
| Planned live review groups with limit 1 | 5 matching groups, 1 displayed, 3 distinct tasks |
| New review milestone | Implementation finished; gate G43.1 and acceptance pending |
| Original completion evidence | Same cycle, message and captured definition; no new DONE record |

## Reading views and blockers

The example authors this normal input in queuetie.toml; native operations own
all catalogue/state/journal and generated-output writes:

```toml
[views]
labels = "views/Labels.md"
labels_filters = { scope = "all" }
```

views/Labels.md contains navigable groups, distinct totals and the same report as
`status --labels` or `snapshot.label_status(scope="all").data`. The example parses
and compares the actual JSON projection. Archives point to history inspection.
Configured filtered views use the same all/any, lifecycle/disposition and group
pagination rules. Reads change no files and load no optional providers/UI.

The filtered release or delivery milestone shows 01.01 while blocked 01.02 and
external prerequisite 09.01 fall outside the filter. The complete graph still
explains 09.01 with outside_filter/outside_scope flags, even on an empty page.
Filters never change ownership, execution prerequisites, declared scope or gate
acceptance. The retained idea remains unplanned after being labelled.

## Concurrent publication and historical limits

The source/installed scenario pauses a real bulk writer before lock admission,
lets a real CLI writer add an unrelated label, and verifies stale publication
fails before writing. Repreview retains that label. Two cooperating identical
Python requests share one native operation. An interruption after catalogue
replacement leaves native recovery pending; CLI sync repairs it and the label
view, and exact retry returns the original event without another history record.
These checks use explicit process barriers, not timing sleeps.

Completed work can be reclassified without reopening it. A new milestone around
completed 01.03 still needs its own acceptance record: labels and implementation
counts supply no acceptance. Original completion definitions/cycles remain
historical evidence; current labels and generated groups describe today's
classification. They do not reconstruct past membership or support historical
progress charts. Completed optional 90.04 retains its original scope/evidence.
The unplanned visualization, browser and terminal interfaces remain outside scope.

## Verification boundary

`test_label_workflow.py` runs the maintained example and actual source CLI/API
reports, writer races and recovery. `test_label_workflow_installation.py` runs the
identical scenario outside source without PYTHONPATH from an offline wheel built
from its verified sdist, with installed import origins, no optional dependencies
and unchanged source. Install requirements-dev.txt before that build check.
Existing incremental-label, inventory, grouped-view, bulk and lifecycle tests
retain regression ownership; reuse applicable passing results under
[the scope policy](TESTING.md#choose-the-verification-scope).

This focused source/installed qualification is not a full-suite, minimum-Python,
platform/wrapper matrix or release-artifact acceptance. G29.1 retains its native
gate decision and broader acceptance retains its separate evidence obligations.
The [gate review](LABEL-ACCEPTANCE.md) records requirement coverage and input-bound
evidence reuse without rerunning unchanged workflows.
