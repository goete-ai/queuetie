# Working on queuetie with queuetie

The source-root [TASKS.md](../TASKS.md) is the authoritative, evolving backlog.
[TODO.md](../TODO.md) is generated. [DONE.md](../DONE.md) preserves messages about
actually verified work. The four Plymux files under tests/fixtures are historical
regression inputs, not this project's task catalogue.

The [2026-10-17 product evolution plan](PRODUCT-EVOLUTION-PLAN.md) records the
accepted API, label, sequence-policy and delivery work in Groups 28–31. The
[milestone refinement](MILESTONES-PLAN.md) gives Group 31 unordered membership,
scoped acceptance gates, safe reorganization, coverage and typed entity
prerequisites over the existing graph. Group 32's progress visualizations,
browser portal and terminal UI were rejected here on 2026-10-20: the interfaces
moved to their own projects, and the core of 32.01 became the planned
`scope-history` sequence (Group 38). Use `status --review` to inspect any
unplanned ideas; their presence does not authorize
delivery or add obligations to existing gates.

## Inspect and continue

Run these commands from the unpacked source root:

```bash
./queuetie status
./queuetie status --sequence
./queuetie status --sequence release
./queuetie plan --next 10
./queuetie status 07.01 --context
# Only after the required real runner is available:
./queuetie undefer 07.01   # Only when status reports an explicit deferral.
./queuetie select 07.01
```

Only select an item when starting it. The delivered catalogue leaves future work
unselected. After implementing an item and running its actual checks:

```bash
./queuetie done 07.01 --message-file /path/to/actual-implementation-notes.md
./queuetie check --generated
```

The notes file must contain real results, not a copy of the task's acceptance
criteria. The command records your claim; it does not run or certify tests.
Inspect the next sequence member only after prerequisites are satisfied. Use
`edit` to refine a definition, explicit `requires` for a capability prerequisite,
and `edit --sequence NAME --items ...` to change sequence order deliberately.
Do not hand-edit TODO or erase completion messages.

## Decide and repair; don't block

A task is blocked only when its next step needs something no agent can provide:
hardware or a platform that isn't available (for example the real macOS and
minimum-Python rows of 07.01), credentials, paid or live services, or explicit
human approval for an outward-facing or irreversible action such as publishing
or pushing. Everything else is work to do:

- **Failing tests are work, not blockers.** If acceptance needs a passing suite,
  diagnose and repair the failures, including pre-existing ones, as described in
  [handling issues you encounter](#handling-issues-you-encounter). When the
  current task depends on a repair you record as a new item, complete that item
  first. Never weaken assertions or hide failures to get a pass.
- **Tests that need unavailable software may stay unpassing.** When a test
  genuinely requires software, a vendor client or a service that isn't installed
  or reachable, leave it failing or skipped, record the reason with the evidence,
  and don't count it against the task. First confirm the dependency is real: the
  bundled providers interpret specifications offline and need no vendor SDK, so
  their failures are usually ordinary defects to fix.
- **Make reasonable decisions and record them.** Choose release version numbers
  following the existing scheme: a minor bump (`0.20.1` → `0.21.0`) for a feature
  release and a patch bump for fixes only. The same applies to names, defaults and
  other choices with a sensible conventional answer. State each decision and its
  reason in the change and the completion notes so it can be reviewed later.
- **Ask only when the answer changes the work** and no reasonable default exists.
  Otherwise proceed and report what you chose.

When something is genuinely external, report exactly what is missing and what has
already been verified; don't defer, select or close tasks to hide it.

## Handling issues you encounter

Work regularly turns up problems outside the current task: a failing or flaky
test, a defect in a script, stale documentation, a confusing error. Don't ignore
them, and don't let them quietly grow the current change. Choose one of two paths.

### Fix it in place when it's quick

Fix the issue as part of the current work when all of these hold:

- the cause is understood and the fix is small and local (roughly minutes, a few
  lines, or a mechanical repeat of one pattern);
- it can be verified with the smallest relevant check, per
  [TESTING.md](TESTING.md#choose-the-verification-scope);
- it doesn't need a design decision or change a public contract in a way that
  deserves its own review.

Mention the fix in the completion notes and changelog entry, so the current
task's evidence shows what else changed and why. Examples from Group 35: a
fixture comparing a canonical path with a `/var` spelling, or a checker reading a
macOS-injected environment variable as unexpected.

### Otherwise investigate briefly, record it and add an item

When the fix is larger, uncertain, unrelated, or needs a decision:

1. **Investigate briefly while the context is fresh.** Spend a short, bounded
   effort finding the scope and likely cause: reproduce it with the affected test
   or module, check whether it also happens on unchanged HEAD, and note how often
   it happens if it's intermittent. Stop once you can describe it well enough
   for someone else to pick it up; don't turn the investigation into the fix.
2. **Record the evidence** in the new item's description: exact symptoms and
   error text, the failing tests or commands, environment (OS, Python, `TMPDIR`
   and similar), whether HEAD is affected, the suspected cause and what you ruled
   out. Use the usual Outcome / Observed failure / Implementation scope /
   Acceptance / Verification / Boundaries structure, as in Group 35.
3. **Add a planned item** with `./queuetie add`, setting:
   - `--priority` relative to existing work (lower is more urgent; the default
     is 100). Rank it above the current task's successors when it blocks them,
     near related work when it doesn't, and low (for example 150 or more) for
     cosmetic issues;
   - `--requires`/`--after` for real ordering, and `--labels` (such as `bug`,
     `testing` or the area) so the item can be found;
   - `--disposition unplanned` instead when it is an idea or suggestion that
     needs a planning decision rather than a defect to fix.
4. **Connect it to the current task.** If the current task cannot meet its
   acceptance without the repair, complete the new item first and then resume.
   Otherwise finish the current task and name the new item in its completion
   notes. Either way, keep the failure visible in reports; don't skip, weaken or
   delete the affected tests.

Batch closely related issues into one item when they share a cause; split them
when they would be fixed or verified independently.

## Codette

[codette.toml](../codette.toml) configures this checkout's development runner.
Use `--config /path/to/queuetie/codette.toml --work-dir /path/to/queuetie` with
Codette. It defaults to Codex with `gpt-6.1-sol` and `xhigh` reasoning; use
`--backend claude` for Claude's own model default. Native queuetie commands own
selection and completion. Follow the [testing scope policy](TESTING.md#choose-the-verification-scope):
implementation turns run the smallest relevant checks and any explicit task
acceptance, reusing passing results while their relevant inputs remain unchanged.
Changes without executable behavior can use structural checks and a recorded
no-tests rationale. Broad integration, packaging and platform qualification belongs
to justified checkpoints and release tasks. Status and commit hooks reuse those
results. Checkpoints and logs stay local.

Native per-task test guidance, including an explicit no-tests decision, is
pending under [33.01](../TASKS.md#todo-33-01). The current prompts support an agent's
reasoned no-tests decision; they do not implement native machine-readable guidance
or require new tests for every task. [Testing follow-ups](TESTING-PLAN.md) track
the harness failures and separation of routine checks from release qualification.

## Sequence map

| Sequence | Group | Purpose |
| --- | --- | --- |
| bootstrap | 00 | Delivered sequence support and creation of this backlog. |
| integrity | 01 | Journals, validation, completion cycles, recovery, coherent reads, comparison. |
| lifecycle | 02 | Impact analysis, reopen, restore, history. |
| discovery | 03 | Complete inventory, search/filters, reverse dependencies. |
| capture | 04 | Automatic IDs, simple onboarding, stdin, explicit editor. |
| waiting | 05 | Reasoned indefinite waiting without Git. |
| polish | 06 | JSON/error contracts, safe previews, defaults, shell completion. |
| release | 07 | Platform evidence, distributions, documented small-product acceptance. |
| followups | 90 | Optional date waiting, progress notes, explicit batches, demand-led labels. |
| model-overrides | 13 | Native atomic model metadata, lifecycle and scheduling independence. |
| provider-runtime | 14 | Public SDK, strict results, bounded workers, provenance and conformance. |
| provider-discovery | 15 | Unconditional bundled path, external candidates, configuration and trust. |
| model-cli | 16 | Validation policies, raw/resolved inspection, checks and safe publication. |
| provider-codex | 17 | First-party Codex grammar, plugin and verification. |
| provider-claude | 18 | First-party Claude grammar, plugin and verification. |
| provider-grok | 19 | First-party Grok grammar, plugin and verification. |
| provider-kimi | 20 | First-party Kimi grammar, plugin and verification. |
| provider-deepseek | 21 | First-party DeepSeek grammar, plugin and verification. |
| model-integration | 22 | All five providers, packaging, integrated acceptance and documentation. |
| model-release | 23 | Complete tests, actual platform scope, exact artifacts and closure. |
| planning-dispositions | 24 | Planning commitment, decision history and delivery eligibility. |
| sequence-moves | 25 | Atomic membership moves and explicit associated actions. |
| unplanned-items | 26 | Native capture, review and fresh commitments. |
| rejected-items | 27 | Explicit rejection and reversible reconsideration. |
| python-api | 28 | Supported application interfaces and heterogeneous proposals reusing milestone operations. |
| label-workflows | 29 | Incremental labels, all/any filters, summaries and generated current views. |
| sequence-size-policy | 30 | Optional project thresholds, warnings and admission enforcement. |
| release-scopes | 31 | Milestones, scoped gates, bulk reorganization, typed prerequisites and release coverage. |

The `release-scopes` sequence keeps its identity and existing task IDs. New
31.06 adds bulk milestone reorganization and 31.07 adds typed task, sequence,
milestone and release prerequisites before 31.05's integration qualification.
Group 31 has priority 110 and no dependency on Group 28; the general API at 120
consumes usable milestone operations. Label conveniences follow at 130, with
independent sequence-size policy at 140. Explicit prerequisites still govern
readiness, and none of these planning edits records implementation completion.

Acceptance includes reading all currently supported legacy formats without
changing their meaning or writing on read. Legacy gate scope changes only through
explicit adoption. Ordered sequences, unordered milestones and single-record
gates remain distinct; gates can depend on zero to N extra verification tasks.

Group 32's three items (aliases `progress-visualizations`, `web-portal` and
`terminal-ui`) are rejected here with their reasons retained. The browser and
terminal interfaces continue as separate clients of the queuetie API in
[queuetie-web](https://gitgud.com/name.natechan/tool/queuetie-web) and [queuetie-tui](https://gitgud.com/name.natechan/tool/queuetie-tui), each tracking its own milestones. 32.01 is superseded by the
planned `scope-history` sequence (38.01-38.05, G38.1), which records scope
history, review baselines and progress reports for those clients to render.

Sequence membership is executable ordering, not just prose. Cross-sequence
`requires` edges name the smallest usable prerequisite; independent work can
proceed without finishing another entire sequence. Numeric group gates validate
integrated delivery. They reuse valid focused evidence rather than imposing
fixed-duration fuzzing, soaking, exhaustive combinations, or repeated broad audits.

Group 90 is explicitly optional in task-policy.json. Its four delivered items
retain their original scope and evidence; new label improvements belong to Group
29. Required work never depends on optional identities. The new product decision
does not authorize custom fields, arbitrary workflows or the unplanned interfaces.

## Initial creation and provenance

`python3 scripts/seed_backlog.py --root /path/to/a/new/tracker --log /path/to/commands.jsonl`
creates the frozen initial catalogue using **51 actual public CLI invocations**:
init, nine sequence additions, 38 task additions, sync, check and status. Descriptions
are passed as UTF-8 file inputs. The script never writes TASKS/TODO/DONE/state
itself. Creation starts every task pending, including the bootstrap tasks; completion
messages for actual delivered work are recorded separately with `done`.

The bundled command transcript is [verification/backlog-commands.jsonl](../verification/backlog-commands.jsonl).
The frozen [seed input](../scripts/backlog-seed.json) contains the detailed initial
text, dependencies and feature-to-task coverage mapping. It is not a second live
backlog and must not overwrite later task edits. The seeder deliberately refuses
any initialized or partially initialized target, preserving existing files. After
an interrupted seed, inspect partial progress and use normal commands; do not
silently reset state or journal history. To rehearse creation, choose a fresh target.

## Delivered versus planned

Groups 00–06 have delivered the required feature work. Version 0.11.0 supplies
the reusable release runner, complete source-bundle/install checks, and the
[capability-to-command/test crosswalk](PRODUCT.md). The authoritative checkboxes
and [completion evidence](../DONE.md), not this prose, determine what is complete.
The 0.12.0 development transcript is
[verification/0.12.0/workflow.jsonl](../verification/0.12.0/workflow.jsonl).

Task **07.01 remains open** for actual Python 3.11 and macOS execution, and G07.1
cannot close before that evidence exists. The new child 07.01.1 delivers only the
reusable harness; 07.02 consumes that usable infrastructure. The explicit release
sequence is now `07.01.1 → 07.02 → 07.03 → 07.01 → G07.1`, permitting package and
documentation delivery before final platform acceptance without dropping any gate
requirement. These refinements, selections, completions and any reasoned waiting
are made through queuetie's own commands. The original frozen seed remains intact.
The four Group 90 follow-ups remain optional. Date waiting (90.01) is delivered
in 0.12.0 under the explicit scheduling revision below. Progress notes (90.02)
and shared-field batch edits (90.03) are delivered in 0.13.0 and 0.14.0; the
demand-led labels evaluation (90.04) was adopted in 0.15.0.

No hosted accounts, permissions, cloud synchronization, real-time collaboration,
boards/Gantt/calendar/reminders/recurrence, time tracking/estimates, workload or
productivity analytics, automatic task/test execution, AI agents, issue-service
synchronization, general-purpose plugins or arbitrary workflow scripting is planned as core work.
The implemented model-specification providers are the narrow plugin exception;
they do not execute models or tasks. The accepted product extensions in Groups
28–31, the Group 32 decisions and the Group 38 scope history are described in the
[product evolution plan](PRODUCT-EVOLUTION-PLAN.md).
Due dates and general checkbox import remain outside scope pending concrete need.
Readable files and a dependable CLI are the extensibility mechanism.

## Recommendation coverage

This maps the original feature discussion to the canonical implementation owners.
The seed contains the machine-readable form; status comes from TASKS, not this table.

| Recommendation | Task owners |
| --- | --- |
| explicit sequences | [00.01](../TASKS.md#todo-00-01) |
| self tracking | [00.02](../TASKS.md#todo-00-02) |
| roadmap coverage | [00.02](../TASKS.md#todo-00-02) |
| journal parser | [01.01](../TASKS.md#todo-01-01) |
| journal integrity | [01.01](../TASKS.md#todo-01-01) |
| journal aware check | [01.02](../TASKS.md#todo-01-02) |
| manual completion policy | [01.02](../TASKS.md#todo-01-02) |
| completion cycle identity | [01.03](../TASKS.md#todo-01-03) |
| retry idempotence | [01.03](../TASKS.md#todo-01-03) |
| completion recovery | [01.04](../TASKS.md#todo-01-04) |
| publication receipts | [01.04](../TASKS.md#todo-01-04) |
| coherent reads | [01.05](../TASKS.md#todo-01-05) |
| read only contract | [01.05](../TASKS.md#todo-01-05) |
| metadata comparison | [01.06](../TASKS.md#todo-01-06) |
| sequence comparison | [01.06](../TASKS.md#todo-01-06) |
| reopen impact | [02.01](../TASKS.md#todo-02-01) |
| no implicit cascade | [02.01](../TASKS.md#todo-02-01) |
| reopen | [02.02](../TASKS.md#todo-02-02) |
| repeated completion | [02.02](../TASKS.md#todo-02-02) |
| restore | [02.03](../TASKS.md#todo-02-03) |
| identity retention | [02.03](../TASKS.md#todo-02-03) |
| history inspection | [02.04](../TASKS.md#todo-02-04) |
| provenance | [02.04](../TASKS.md#todo-02-04) |
| inventory | [03.01](../TASKS.md#todo-03-01) |
| status plan boundary | [03.01](../TASKS.md#todo-03-01) |
| search | [03.02](../TASKS.md#todo-03-02) |
| filters sort limits | [03.02](../TASKS.md#todo-03-02) |
| reverse dependencies | [03.03](../TASKS.md#todo-03-03) |
| sequence inspection | [03.03](../TASKS.md#todo-03-03) |
| automatic ids | [04.01](../TASKS.md#todo-04-01) |
| concurrent capture | [04.01](../TASKS.md#todo-04-01) |
| simple onboarding | [04.02](../TASKS.md#todo-04-02) |
| group child capture | [04.02](../TASKS.md#todo-04-02) |
| stdin descriptions | [04.03](../TASKS.md#todo-04-03) |
| stdin messages | [04.03](../TASKS.md#todo-04-03) |
| editor workflow | [04.04](../TASKS.md#todo-04-04) |
| non git deferral | [05.01](../TASKS.md#todo-05-01) |
| indefinite waiting | [05.01](../TASKS.md#todo-05-01) |
| machine errors | [06.01](../TASKS.md#todo-06-01) |
| json contracts | [06.01](../TASKS.md#todo-06-01) |
| consistent dry run | [06.02](../TASKS.md#todo-06-02) |
| persistent defaults | [06.03](../TASKS.md#todo-06-03) |
| shell completion | [06.04](../TASKS.md#todo-06-04) |
| reusable release harness | [07.01.1](../TASKS.md#todo-07-01-1) |
| platform matrix | [07.01](../TASKS.md#todo-07-01) |
| minimum python | [07.01](../TASKS.md#todo-07-01) |
| macos verification | [07.01](../TASKS.md#todo-07-01) |
| distribution verification | [07.02](../TASKS.md#todo-07-02) |
| complete bundle | [07.02](../TASKS.md#todo-07-02) |
| scope boundary | [07.03](../TASKS.md#todo-07-03) |
| integrated acceptance | [07.03](../TASKS.md#todo-07-03) |
| documentation | [07.03](../TASKS.md#todo-07-03) |
| date deferral | [90.01](../TASKS.md#todo-90-01) |
| progress notes | [90.02](../TASKS.md#todo-90-02) |
| explicit batches | [90.03](../TASKS.md#todo-90-03) |
| demand led labels | [90.04](../TASKS.md#todo-90-04) |


## Optional date waiting while platform acceptance remains open

The 0.12.0 continuation explicitly moves only [90.01](../TASKS.md#todo-90-01)
from a release-first scheduling dependency to the delivered waiting/packaging
prerequisites (G05.1 and 07.02). Its updated definition and selection reason explain
why independent optional implementation can proceed while real platform runners
are unavailable. Neither [07.01](../TASKS.md#todo-07-01) nor
[G07.1](../TASKS.md#todo-g07-1) is completed or bypassed as a release claim.
Group 90 remains excluded by default; the other optional tasks retain their
existing prerequisites. This revision was applied with `edit` and work selected
with `select --include-optional`, not by hand-editing metadata or state. The
[command transcript](../verification/0.12.0/workflow.jsonl) records the operations.


## Optional batch editing while platform acceptance remains open

The 0.14.0 continuation schedules 90.03 after delivered preview, lifecycle and
packaging foundations (06.02, G02.1 and 07.02). It adopts only shared-field task
edits, reusing existing explicit removal and affected-set reopening. Completion
messages remain single-item and there is no batch language. Neither 07.01 nor
G07.1 was closed or had its required platform evidence removed.

The work was selected, annotated, previewed and completed with queuetie. A real
`edit 90.03 --also 90.04 --priority 220` gives both optional follow-ups the same
priority while retaining their explicit sequence order and distinct dependencies.
The [command transcript](../verification/0.14.0/commands.jsonl) and
[batch contract](BATCHES.md) retain the decision, invocation results and limits.


## Native model/provider planning addition

The [accepted feature plan](MODEL-OVERRIDES-PLAN.md) maps the complete design to
Groups 13–23: **11 sequences, 58 implementation items and 11 gates**. Every new
item is pending and unselected. The five provider sequences are independent of
one another after shared prerequisites. Their first-party modules will live at
`src/queuetie/provider_plugins/{codex,claude,grok,kimi,deepseek}.py`; this package
location must always participate in provider discovery, including installed
wheel and unrelated-project invocations.

Inspect `./queuetie status --sequence model-overrides --json` and
`./queuetie status 13.01 --context --json` to begin. Existing release/platform
requirements, all former definitions and DONE evidence remain intact; the new
work does not depend on closing an unavailable external platform row. Global
strict selection may still encounter that older pending release sequence.

The native format deliberately drops the old-reader compatibility requirement.
This delivery does not implement the feature or bump the runtime version. See
[creation and validation evidence](../verification/model-provider-plan/README.md)
for actual CLI authoring, preserved history and verification. The frozen planning
input is creation provenance, not a seeder to replay over the evolving tracker.
