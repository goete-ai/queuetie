# Live unplanned review — task 26.03

Review is an inventory of retained ideas, not a delivery queue. A live item
remains in review until an explicit planning or rejection decision, or retirement,
changes its current membership. Reading, sorting, filtering, annotating, changing
priority, adding dependency references, or allowing a wait to expire does not
plan it. Numeric groups and organizational parents do not grant gate membership.

## Open a bounded review page

```sh
queuetie status --review
queuetie status --review --limit 25 --offset 25 --json
queuetie status --review --search 'alternative' --label research --parent idea-parent
queuetie status --review --model-provider missing-provider --has-model --sort priority
```

The first page contains at most **50 live unplanned records**, in catalogue order.
Optional-group records are included without granting optional implementation
permission. Removed records are excluded. A legacy captured completed record
whose disposition is unplanned is still reviewable: its old completion state is
shown separately, not represented as a new success or a fresh commitment.
`--state pending` or `--state done` may narrow this scope; `removed` is invalid.
An explicit `--disposition unplanned` is redundant but accepted. Other
`--disposition` values are incompatible with `--review`.

The existing inventory filters compose unchanged: alternatives within a repeated
category use OR and different categories use AND. Search, groups, direct parents,
labels, stored provider names, model presence and priority ranges are supported.
Parent aliases resolve to canonical identities. Provider filters inspect the
stored request, including an unavailable provider, without loading or invoking it.
Search normalization and sort tie-breaking are those of the
[general inventory](DISCOVERY.md). Priority sorting is a reading preference, not
an implementation order. Task operands, tree, sequence and other addressed
inspection modes cannot be combined with this inventory.

The JSON result retains `items`, `total`, `matched`, `displayed`, filters,
`disposition_counts`, `removed_disposition_counts`, matched counts and pagination.
It adds `inventory_scope: "live-unplanned"` and `review_count`, the count of all
live unplanned records before search/filter/page slicing. `total` still counts
all retained records in the underlying inventory, not just review. `matched` is
the filtered review count. Counts are computed before pagination; only displayed
rows receive full detail projection. An empty page beyond the end is distinct
from an inventory with no matches. `next_offset` indicates another
page in the captured result; offsets do not create a saved cursor across later
writes. Take a single `Tracker` snapshot when stable multi-page API inspection
across concurrent updates is required.

The original `status --disposition unplanned` remains available for the complete
disposition inventory, including archived definitions unless a lifecycle filter
excludes them. Its established pagination default and general-inventory human empty wording are
unchanged; the more specific out-of-range page explanation belongs to `--review`.
Rejected records
remain in `status --disposition rejected`, never in live unplanned review.

## Explicit review identities and delivery identities

```sh
queuetie status --review --id --limit 20 --offset 0
queuetie next --id
queuetie plan --id
```

`status --review --id` explicitly requests canonical **review** identities, one
per line, with no headers. A successful empty review page emits zero stdout bytes
and exit status 0; it does not emit the delivery sentinel `no_task`. `--id` is
otherwise invalid for `status`. In JSON mode it retains the complete inventory
object rather than replacing it with a list. `--resolve-model` is an explicit
opt-in for provider resolution under the existing inspection policy, not part of
ordinary review; as with other identity modes it cannot be combined with `--id`.

`next --id` and `plan --id` retain their delivery-only contracts. Neither ever
prints a review ID as an implementation recommendation, including optional and
fallback paths. Their successful `no_task` token is not evidence that all retained
features have been implemented. The normal overview surfaces separate planned,
unplanned and rejected counts, a review entry point and retained identities even
when there is no authorized planned candidate. It distinguishes an empty project,
an archive-only project, completed live planned work, and an empty delivery queue
with review/decision records. Optional planned work also remains distinguishable
from an empty catalogue. Broken downstream pipes retain the normal quiet exit.

## Inspect and annotate without changing commitment

```sh
queuetie status idea-alias --context --json
queuetie status idea-alias --history --json
queuetie note idea-alias --message 'Compare maintenance costs before deciding.'
```

Detail retains the exact description, aliases, labels, organizational parent,
raw model request and other metadata. History retains actual notes and planning
decisions; a note is not completion evidence. Reading does not write tracker or
provider state. A `Tracker` or captured historical project renders its captured
records, not current records substituted from the live filesystem. Ordinary
review works with read-only project files and directories and does not require a
model provider, Git command or network lookup.

An explicit [planned/unplanned transition](UNPLANNED-COMMITMENTS.md) to planned
with fresh placement moves an item from review into delivery. Withdrawal returns
it to review. Rejection instead moves it to the existing rejected-decision
projection without completing it. This task verifies that foundation transition;
the public rejection and reconsideration authoring workflow belongs to sequence
27. Retirement removes a record from live review while preserving its archived
definition; restoration of an unplanned record returns it to review, not delivery.

## Generate a full review document

Configure an additional, optional reading view in `queuetie.toml`:

```toml
[views]
review = "REVIEW.md"
review_title = "Ideas awaiting a deliberate decision"
review_intro = "This document is not a delivery commitment."
```

Use `review_intro_file = "REVIEW-POLICY.md"` instead of `review_intro` to capture
an existing UTF-8 introduction. As with the other views, these two options are
mutually exclusive. `preamble` is shared across configured reading views.

```sh
queuetie sync
queuetie check --generated --strict-evidence
```

The review document contains only live unplanned records. It groups by numeric
organization, independently of sequence order. Each entry includes disposition,
independent completion state, full canonical description, aliases/labels and all
raw metadata, parent links, raw model request, current recorded planning rationale,
and canonical/history inspection links. Control characters in diagnostic text
and metadata are rendered safely. There are no implementation checkboxes, invented
gate obligations, or claims that a reviewed idea has been delivered. Notes remain
available through the history inspection rather than being invented as acceptance
commentary. Empty review has an explicit empty state.

The ordinary generated TODO and pending roadmap retain separate **Unplanned
review** sections and expose the paged review command. Review does not change
pending/completed/deferred membership rules or scheduling. Existing configuration
without a `review` output remains valid and creates no unsolicited new file.

All existing generated-view rules apply: distinct project-contained paths,
symlink/hard-link/ancestor collision protection, generated-file ownership markers,
mode preservation, captured introduction files, strict stale-output checking and
native publication/recovery. A configured filename is not permission to overwrite
an unrelated handwritten document. See [native reading views](NATIVE-WORKFLOW.md).

## Python API and verification

`Tracker.review(...)` accepts the inventory's search, lifecycle, group, parent,
label, provider, model-presence, priority, sort and page options. The default limit
is 50; explicit `limit=None` requests all matching live review rows. All reads use
the same captured catalogue and the existing page-before-detail projection.

Regression ownership is in `test_unplanned_review.py`,
`test_unplanned_review_cli.py`, `test_unplanned_review_views.py` and
`test_unplanned_review_integration.py`. The connected integration scenario runs
from source, fresh/reused launchers and an isolated installed wheel built offline
from the verified source distribution. It checks review entry/exit, mixed states,
read-only files, blocked providers, canonical ID streams, historical evidence and
strict generated views. The task's actual full-suite and archive qualification
records are retained under `verification/task-26.03/`. Platform claims remain
limited to the recorded environment. Those historical records qualify review only;
lifecycle preservation is implemented by [26.04](UNPLANNED-LIFECYCLE.md), and
[G26.1](UNPLANNED-ACCEPTANCE.md) binds the full unplanned acceptance. Rejection and
cross-platform gates remain separate.
