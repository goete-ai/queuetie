# Queuetie: the small-product contract

Queuetie is a local, file-based task tracker for people and scripts. It captures,
organizes, inspects, completes and safely revises work; it does not execute that
work. The core feature sequences are delivered. [07.01](../TASKS.md#todo-07-01)
records actual minimum-Python/macOS and newer-Python/Linux qualification.
The [G07.1 execution record](../verification/task-G07.1/README.md) binds the
release workflow and exact source archive to their results and limitations;
the [native gate](../TASKS.md#todo-g07-1) owns completion.

## Capability crosswalk

The task links are the live owners, not a second status database. Test links name
executable coverage; [DONE.md](../DONE.md) retains the actual recorded evidence.

| Capability | Public interface | Ownership | Focused verification |
| --- | --- | --- | --- |
| Empty-project initialization and configurable paths | `init` | [Bootstrap](../TASKS.md#todo-00-02) | [Product](../tests/test_product.py), [wrapper](../tests/test_wrapper.py) |
| Named ordered sequences | `add/edit/remove/status --sequence` | [00.01](../TASKS.md#todo-00-01) | [Sequences](../tests/test_sequences.py) |
| Journal structure, evidence policy and semantic comparison | `check --strict-evidence`, `compare` | [01.01–01.06](../TASKS.md#todo-01-01) | [Journal](../tests/test_journal.py), [validation](../tests/test_validation.py), [comparison](../tests/test_comparison.py) |
| Coherent reads and interrupted-publication recovery | `status`, `sync` | [01.04–01.05](../TASKS.md#todo-01-04) | [Snapshots](../tests/test_snapshots.py), [completion recovery](../tests/test_completion_recovery.py) |
| Correct completion and recover retired identities | `done`, `reopen`, `remove`, `restore` | [Lifecycle](../TASKS.md#todo-02-01) | [Reopen](../tests/test_reopen.py), [restore](../tests/test_restore.py), [lifecycle recovery](../tests/test_lifecycle_recovery.py) |
| Inspect historical messages, corrections and provenance | `status ID --history` | [02.04](../TASKS.md#todo-02-04) | [History](../tests/test_task_history.py), [cycles](../tests/test_completion_cycles.py) |
| Search every live and archived record | `status --all/--search/--state/--group` | [03.01–03.02](../TASKS.md#todo-03-01) | [Inventory](../tests/test_inventory.py), [discovery](../tests/test_discovery.py) |
| Explain prerequisites and reverse dependencies | `status ID --dependencies/--impact` | [03.03](../TASKS.md#todo-03-03), [02.01](../TASKS.md#todo-02-01) | [Dependencies](../tests/test_dependencies.py), [impact](../tests/test_impact.py) |
| Capture without manual numbering; explicit groups and children | `add [ID] --title`, `--group`, `--parent` | [04.01–04.02](../TASKS.md#todo-04-01) | [Allocation](../tests/test_allocation.py), [capture](../tests/test_capture.py) |
| Standard input and explicit text editor | `--description-file -`, `--message-file -`, `--editor` | [04.03–04.04](../TASKS.md#todo-04-03) | [Text input](../tests/test_text_input.py), [authoring](../tests/test_authoring.py) |
| Waiting without Git; optional commit-based expiry | `defer`, `undefer` | [05.01](../TASKS.md#todo-05-01) | [Deferrals](../tests/test_deferrals.py), [waiting](../tests/test_waiting_integration.py) |
| Optional UTC-date postponement without a scheduler | `defer --until YYYY-MM-DD` | [90.01](../TASKS.md#todo-90-01) | [Date waiting](../tests/test_date_deferrals.py), [public integration](../tests/test_date_waiting_integration.py) |
| Optional append-only progress observations | `note ID`, `status ID --history` | [90.02](../TASKS.md#todo-90-02) | [Notes](../tests/test_notes.py), [public integration](../tests/test_notes_integration.py) |
| Optional shared-field changes on explicit task sets | `edit ID --also ID ...` | [90.03](../TASKS.md#todo-90-03) | [Batch edits](../tests/test_batch_edits.py), [public integration](../tests/test_batch_integration.py) |
| Optional cross-cutting labels without scheduling effects | `add/edit --labels`, `status --label` | [90.04](../TASKS.md#todo-90-04) | [Labels](../tests/test_labels.py), [public integration](../tests/test_labels_integration.py) |
| Atomic existing-task sequence transfers and exact companion consent | `move`, Python `move_tasks` | [25.05](../TASKS.md#todo-25-05) | [Public move guide](SEQUENCE-MOVE-CLI.md), [command integration](../tests/test_sequence_move_integration.py) |
| Machine-readable results and meaningful errors | `--json` | [06.01](../TASKS.md#todo-06-01) | [Contract](../tests/test_contract.py) |
| Safe previews with the same validation as application | `--dry-run` | [06.02](../TASKS.md#todo-06-02) | [Previews](../tests/test_previews.py) |
| Small persistent defaults and optional Bash completion | TOML defaults; packaged shell asset | [06.03–06.04](../TASKS.md#todo-06-03) | [Defaults](../tests/test_defaults.py), [completion](../tests/test_shell_completion.py) |
| Reproducible source bundles and source-free installation | Developer release scripts, ordinary installed `queuetie` | [07.02](../TASKS.md#todo-07-02) | [Bundles](../tests/test_bundles.py), [distribution](../tests/test_distribution.py) |
| Honest platform acceptance | Developer platform runner; manual CI matrix | [07.01.1](../TASKS.md#todo-07-01-1), [07.01](../TASKS.md#todo-07-01) | [Runner](../tests/test_release_tools.py); [actual rows and unexecuted combinations](PLATFORMS.md#current-campaign-evidence-0701) |
| Off-plan capture, review and explicit delivery commitment | `add --disposition unplanned`, `status --review`, `disposition` | [G24.1](../TASKS.md#todo-g24-1), [G26.1](../TASKS.md#todo-g26-1) | [Capture](../tests/test_unplanned_capture.py), [review](../tests/test_unplanned_review.py), [lifecycle](../tests/test_planning_lifecycle_acceptance.py) |
| Rejection decisions and reversible reconsideration | `add --disposition rejected`, `status --rejected`, `disposition` | [G27.1](../TASKS.md#todo-g27-1) | [Rejected authoring](../tests/test_rejected_authoring.py), [lifecycle](../tests/test_rejected_lifecycle.py) |
| Supported Python API and heterogeneous bulk proposals | `queuetie.api.Project` (`capture`, `command`, `preview`, `apply`) | [G28.1](../TASKS.md#todo-g28-1), [46.02](../TASKS.md#todo-46-02) | [API](../tests/test_python_api.py), [bulk workflow](../tests/test_python_bulk_workflow.py), [off-plan bulk](../tests/test_bulk_offplan_creation.py) |
| Milestones, releases and delivery reports | `add/edit/status --milestone/--release`, `status --delivery` | [G31.1](../TASKS.md#todo-g31-1) | [Milestone acceptance](MILESTONE-ACCEPTANCE.md), [release order](../tests/test_release_order.py) |
| Per-task test requirements for automation clients | `add/edit --test-guidance`, `status ID --context` | [33.01](../TASKS.md#todo-33-01) | [Test guidance](../tests/test_test_guidance.py) |
| Container start barriers | `--start-requires`, `--start-after` | [G37.1](../TASKS.md#todo-g37-1) | [Barriers](../tests/test_start_barriers.py), [CLI](../tests/test_start_barriers_cli.py) |
| Scope history and review baselines | `baseline record/show/report` | [G38.1](../TASKS.md#todo-g38-1) | [Scope history](../tests/test_scope_history.py), [baselines](../tests/test_baselines.py), [reports](../tests/test_scope_reports.py) |
| Release and milestone roadmap views | `status --roadmap`; configured `[views]` | [G40.1](../TASKS.md#todo-g40-1), [42.01](../TASKS.md#todo-42-01) | [Roadmap](../tests/test_roadmap.py), [split views](../tests/test_roadmap_split.py) |
| Optional scheduling bands and category balance | project scheduling policy | [44.01–44.02](../TASKS.md#todo-44-01), [44.05–44.06](../TASKS.md#todo-44-05) | [Scheduling policy](../tests/test_scheduling_policy.py) |
| Cheap change detection; watches that stop with their consumer | `revision`, `watch` | [45.01](../TASKS.md#todo-45-01), [01.15](../TASKS.md#todo-01-15), [01.12](../TASKS.md#todo-01-12) | [Change reports](../tests/test_change_reports.py), [watch lifetime](../tests/test_watch_lifetime.py) |
| Bounded reads carrying the identity of their own capture | `read --method status/inventory/next_task --json` | [01.16](../TASKS.md#todo-01-16) | [Captured reads](../tests/test_captured_reads.py) |
| Promotion with its sequence placement and milestone owner in one publication; readable older receipts | `move` with `planning` and `delivery` | [01.19](../TASKS.md#todo-01-19), [01.18](../TASKS.md#todo-01-18) | [Promotion](../tests/test_milestone_promotion.py), [retained receipts](../tests/test_retained_promotion.py) |
| Reviewed revisions, state previews and claim-aware lifecycle admission | `--expected-revision`, `select/defer --dry-run`, `--claimant` | [45.02–45.04](../TASKS.md#todo-45-02) | [Reviewed revisions](../tests/test_cli_reviewed_revisions.py), [state previews](../tests/test_state_previews.py), [claim admission](../tests/test_claim_admission.py) |
| Compact previews and progress phases on request | `--dry-run [--detail]`, `--progress`, API `progress=` | [46.01](../TASKS.md#todo-46-01), [46.04](../TASKS.md#todo-46-04) | [Compact previews](../tests/test_compact_previews.py), [progress](../tests/test_progress.py) |

The syntax slashes in this table separate choices, not combined flag spellings.

Group 36 adds [typed non-success resolutions](REJECTED-AUTHORING.md#typed-non-success-resolutions-3601)
and [cooperative claims/leases](CLAIMS.md). Their CLI/Python, history, atomic
publication and compatibility regression ownership is mapped in the
[acceptance review](RESOLUTIONS-CLAIMS-ACCEPTANCE.md). It reuses actual connected
source/launcher/wheel evidence and preserves the distinction between reviewing
acceptance and recording native gate completion.

`status` describes what exists. `plan` recommends pending work. `edit` changes
fields; it does not complete, remove, restore, or rename identities. Use the canonical verbs, with no command aliases; see the
[command contract](CLI-CONTRACT.md).

## Executable newcomer workflow

The [newcomer example](examples/newcomer.sh) initializes a fresh directory, adds
one automatically numbered task, inspects/edits/selects it, records a caller's
completion message, and validates the generated files. The example's message is
explicitly illustrative; queuetie never certifies an implementation by itself.

```bash
# From the queuetie source directory; use a fresh destination.
export QUEUETIE="$PWD/queuetie"
example="$PWD/docs/examples/newcomer.sh"
mkdir /tmp/queuetie-newcomer-demo
(cd /tmp/queuetie-newcomer-demo && bash "$example")
```

For an installed package, set QUEUETIE to its console script's absolute path.
The same example is tested through the source wrapper and installed wheel.

## Executable maintainer workflow

The [maintainer example](examples/maintainer.sh) creates ordered review work and
an independent item, previews an edit, completes and explicitly reopens an affected
sequence, records a new completion cycle, inspects history, defers/undefers,
removes/restores, and checks the final state. It also retains an excluded optional
item. Run it from a separate fresh directory with the same QUEUETIE setting.

For an actual project, use `plan` and `status ID --context` before selecting work.
Completion messages must describe actual implementation and verification results.
A preview is not a reservation; execution rechecks current inputs. A failed or
unexecuted check is not passing evidence. The [release walkthrough fixture](../tests/release_scenario.py)
additionally exercises every canonical verb (`test_bundles` requires its verbs to
equal the CLI's command list, so a new verb fails until the walkthrough uses it),
including claims, review baselines, `revision`, `read` and `watch`. It also asserts configured
paths, byte-preserving previews, Unicode stdin, same-message completion cycles,
explicit dependency failure, semantic comparison and unchanged handwritten notes
through public commands.

## File authority and correction

TASKS owns stable definitions, completion checkboxes and named sequence order.
TODO is derived and may be regenerated. DONE is retained history, not a disposable
mirror. State owns advisory selection/deferral history, removal archives, recorded
cycle identities, append-only progress notes and recovery receipts. Config/policy are explicit project inputs.

Groups are organization and gate scope. Sequences impose explicit order. Joint
units permit coupled implementation with shared external prerequisites. Numeric
children do not automatically imply dependencies. See [sequences](SEQUENCES.md)
and the [format](FORMAT.md) rather than treating numbering as execution order.

`reopen` returns completion to pending without erasing messages. Name affected
completed claims with `--also`; there is no silent cascade. `remove` retires an
identity without claiming success; `restore` recovers that same identity without
reviving old active selection or waiting. See [lifecycle](LIFECYCLE.md).

For an interrupted managed publication, inspect the error and use `sync` or the
exact documented retry. Conflicting external edits require reconciliation; the
tool will not overwrite them merely to finish recovery. Preserve a normal backup
or version-control commit. Advisory locks and individual atomic replacements are
not universal database transactions. See [architecture](ARCHITECTURE.md).

## Deliberate boundary

The [2026-10-17 product decision](PRODUCT-EVOLUTION-PLAN.md) led to a supported
Python application API and heterogeneous bulk proposals, incremental label
workflows, optional project sequence-size policy, and [milestone delivery](MILESTONES-PLAN.md)
with scoped gates, safe reorganization and release coverage. Typed references
connect tasks and declared sequence/milestone/release acceptance boundaries
through the existing graph. Sequences stay ordered; milestones supply unordered
membership. Gates remain single acceptance records with zero to N additional
verification-task prerequisites. New versions must read all currently supported
legacy formats with their existing meaning; adopting scoped gates is explicit.
Groups 28–31 retain their completed implementation and separate acceptance
records: [Python API](PYTHON-API-ACCEPTANCE.md),
[labels](LABEL-ACCEPTANCE.md),
[sequence size](SEQUENCE-SIZE-ACCEPTANCE.md) and
[milestones](MILESTONE-ACCEPTANCE.md).
Scope history, review baselines and progress reports are delivered by Group 38
([acceptance](SCOPE-HISTORY-ACCEPTANCE.md)), and roadmap views by Group 40
([acceptance](ROADMAP-ACCEPTANCE.md)).
The browser and terminal interfaces are separate client projects, [queuetie-web](https://gitgud.com/name.natechan/tool/queuetie-web) and
[queuetie-tui](https://gitgud.com/name.natechan/tool/queuetie-tui).

Readable files and a dependable CLI are the extension mechanism. Core scope does
not include hosted accounts, authentication/permissions, cloud synchronization,
real-time collaboration, Kanban/Gantt/calendar systems, reminders/recurrence,
estimates, time tracking, workload or productivity analytics, automatic task or
test execution, AI agents, issue-service synchronization, general-purpose
plugins, or arbitrary workflow scripting. The developer test/release scripts test queuetie itself; they
are not task-runner features. Claims and leases coordinate people or agents
that choose work; queuetie runs no agent. Test guidance tells an automation
client what a task requires; queuetie runs no tests. `watch` reports changes
to a client that asked; it is not a notification service or daemon.

The implemented [native-model feature](NATIVE-MODELS.md) is the single narrow
plugin exception: independently authorized code locally validates and interprets
per-task specifications. The bundled set is codex, claude, grok, kimi and deepseek,
always included in discovery inside the running package. Raw tracking remains
provider-free. This does not add model/task execution, credential management,
live service checks, automatic provider installation/update or arbitrary workflow
scripting. The [model coverage crosswalk](MODEL-COVERAGE.md) names implementation
and test owners; it is not a ledger transition or closure of G22.1/group 23.
The current package reports 0.21.0; the unmodified 0.20.1 release is not
a supported reader/writer for native model fields.

Group 90 remains explicitly optional. Date-based deferral is delivered in 0.12.0;
progress notes are delivered in 0.13.0 and explicit shared-field edits in 0.14.0.
The demand-led label evaluation adopts a small independent label set in 0.15.0;
see the concrete working set and limits in [labels](LABELS.md). Notes use delivered history/package foundations without
waiving outstanding platform acceptance; see [notes](NOTES.md).
The date task was explicitly rescheduled onto delivered waiting/packaging
prerequisites while real platform acceptance remains open; its completion does
not waive or satisfy 07.01/G07.1. Deadlines, arbitrary checkbox-list import, custom fields and additional
shell interfaces require a concrete user need. Do not grow the product to close
a list of speculative possibilities.


## Optional explicit-set editing (90.03)

Shared fields across named tasks are delivered by `edit --also`; whole-request
validation and a single atomic catalogue replacement avoid per-item partial
success. Existing explicit batch removal and affected-set reopening retain their
receipt contracts. Completion is still single-item/evidence-specific, and there
is no batch DSL or search-driven mutation. [Contract](BATCHES.md); executable
evidence: `tests/test_batch_edits.py`, `tests/test_batch_integration.py`, and
`tests/batch_scenario.py` reused by the isolated distribution test. This optional
feature does not satisfy the outstanding platform rows or final core gate.

## Native-model capability coverage

[The model crosswalk](MODEL-COVERAGE.md) extends this product table with native
storage, lifecycle, SDK/results, discovery/trust/configuration, authoring policies,
resolved inspection/checks, five grammars/schemas, offline packaging, work bounds
and executor hand-off. The [executable user guide](NATIVE-MODELS.md) and
[author workflow](PROVIDER-AUTHORING.md) run against source and installed CLI.
Coverage links are regression ownership, not a claim that every historical gate
or platform suite was rerun for a documentation change.
