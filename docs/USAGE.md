# Command guide

This is the detailed command reference and workflow guide. Start with the
[README](../README.md) for an introduction or [installation and project files](INSTALLATION.md)
for setup. Examples use the installed `queuetie` command; from a source checkout,
use `./queuetie` instead. Commands operate on the discovered project unless you
supply `--root PATH`.

Unordered delivery uses [milestones](MILESTONES.md):
`add/edit --milestone NAME`, `status --milestone [NAME]`, and task creation with
`--in-milestone NAME`. Milestone membership, explicit gate conversion and
prospective ownership policy use the ordinary graph and publisher; sequences
remain execution order.

[Combined reorganization](MILESTONE-REORGANIZATION.md) uses
`move --request-file proposal.json` with a `delivery` object. One preview/application
can revise several memberships and gate prerequisites, accounting for removed
obligations and composing exact native planning/lifecycle decisions.

[Scoped acceptance](MILESTONE-ACCEPTANCE.md) uses the same gate `done` command:
preview with `--dry-run --json`, then apply with `--expected-acceptance SHA256`
to bind the reviewed scope and prerequisite evidence. `status --milestone` shows
current acceptance and `status GATE --history` retains each frozen claim.

[Delivery reports and releases](DELIVERY-REPORTS.md) use `status --delivery`,
`status --milestone [NAME]` and `status --release [NAME]` with inventory filters
and pagination. `add/edit --release NAME --commitments-file FILE` declares
coverage separately from the gate's explicit prerequisites. Missing coverage
prevents release acceptance; generated `[views] delivery` uses the same report.

[Typed prerequisites](ENTITY-PREREQUISITES.md) use explicit
`kind:identity:boundary` strings in `requires`/`after`. `prerequisites REFERENCE`
inspects exact expansion; adding `--requires`/`--after` edits that dependent
boundary. `--request-file` stages different prerequisite assignments in one
final graph, with `--dry-run` and `--expected-revision` for reviewed application.

## One canonical verb per responsibility

[Testing guidance](TEST-GUIDANCE.md) uses task `add/edit --test-guidance JSON`
and `edit --clear-test-guidance`. Status/context expose inherited or explicit
run/new-test decisions with rationale; guidance never runs tests or replaces
acceptance evidence.

The [runnable label workflow](LABEL-WORKFLOWS.md) combines CLI/Python edits, bulk,
grouped reading views and completed-work classification with actual outcomes.

`status --label a --label b` matches either label by default. Add `--label-mode all`
to require both. `status --labels --label-scope live` discovers used labels and
grouped counts; `--label-scope archived` inspects removed definitions. Label-group
pagination preserves distinct totals. Configured `[views] labels` uses the same
current-state report. See [labels](LABELS.md) for scope and counting rules.

Task label edits support `edit ID --add-labels LABEL ... --remove-labels LABEL ...`,
including explicit `--also` targets and `--dry-run --json` before/after diffs.
`--labels` still replaces the entire set. See [labels](LABELS.md) for
normalization, no-ops, conflicting inputs and Python/bulk equivalents.

| Verb | Meaning |
| --- | --- |
| `claim ID --claimant NAME [--lease DURATION]` | Acquire one whole pending work unit under a cooperative UTC lease. |
| `renew ID --claimant NAME [--lease DURATION]` | Extend that claimant's live lease from its existing deadline. |
| `release ID --claimant NAME` | Give up that claimant's retained lease, including an expired one. |
| `takeover ID --claimant NAME` | Replace an expired lease; live takeover requires `--force --reason TEXT`. |
| `baseline record\|list\|show\|retire\|report` | Record a named review baseline at the current scope-history position, list baselines, compare one with current membership, retire it, or report scope changes and progress since a baseline or between positions. See [scope history](SCOPE-HISTORY.md#baseline-commands). |
| `prerequisites REFERENCE` | Inspect a typed boundary; assign its requires/after lists, or compose a prerequisite-only JSON proposal. |
| `init` | Create missing tracker files or adopt a catalogue without resetting it. |
| `add [ID] --title TEXT` | Create a pending item; allocate its stable ID when omitted. |
| `remove ID [ID ...]` | Remove explicitly named definitions, retaining history and retired IDs. |
| `move ID ...` | Atomically transfer explicit ordered items between sequence positions or detach them. |
| `disposition ID --to planned\|unplanned\|rejected` | Make an explicit commitment, withdraw work into review, or reject it with a reason. |
| `edit ID ...` | Change title, description, priority, dependency/unit metadata, or organizational parent. |
| `apply --request-file FILE` | Preview (`--dry-run`) or publish one bulk proposal (creations, edits, sequences, delivery) as a single validated change; see [CLI scripting](CLI-SCRIPTING.md). |
| `rename --release OLD=NEW --milestone OLD=NEW --sequence OLD=NEW ...` | Rename releases, milestones and sequences as one publication. Pairs apply simultaneously and can mix kinds, so names can be swapped. Typed references, start barriers and roadmap filters are rewritten, and scope history stays continuous. Preview with `--dry-run`, then apply with its `generation_revision`. See [container renames](CONTAINER-RENAMES.md). |
| `reorder NAME --sequence\|--milestone\|--release --before OTHER ...` | Also `--after OTHER`, `--first`, `--last`, or `--KIND --order N1,...` for the whole kind. Move declarations within their kind. `--release --chain` with `--before`/`--after` also rewires a release chain ([release chains](ENTITY-PREREQUISITES.md#release-chains-4707)). The preview shows the effect on strict `next` (sequences) or on the forecast (releases; milestones are presentation only). Blocks keep their bytes. See [container renames](CONTAINER-RENAMES.md). |
| `note ID -m TEXT` | Append a progress observation; leave definitions, completion and scheduling unchanged. |
| `done ID -m TEXT` | Record completion and its message, retaining the definition in TASKS. |
| `reopen ID --reason TEXT` | Return a completion to pending; name affected completed claims with `--also`. |
| `restore ID` | Recover the same archived identity without reviving old selections or deferrals. |
| `status [ID]` | Inspect an item or sequence; search/filter the inventory, or inspect dependencies/history. An item also shows the descriptions of its sequence, milestones and releases as [inherited context](MILESTONES.md#obligations-every-member-shares-4901). |
| `next --id` | Strictly identify the first unfinished authorized task, or refuse a blocked/deferred boundary. |
| `plan` | Forecast work; `--id` prints one recommendation and `--ready` lists prerequisite-ready units. |
| `select ID` | Record active work; `select --clear` clears only the active selection. |
| `defer ID --reason TEXT` | Postpone indefinitely, until a UTC date (`--until`), or for N Git commits (`--for-commits`). |
| `undefer ID` | Cancel an existing explicit deferral. |
| `sync` | Reconcile initialized state and regenerate the forecast and configured views; recover interrupted completion, removal, correction, planning, sequence transfer or claims. |
| `check` | Validate tracker files without writing; explicitly opt into model interpretation or single-model-unit policy. |
| `compare PATH` | Compare another catalogue without modifying either file. |
| `revision [--since CURSOR]` | Print the opaque revision and change cursor without rebuilding the catalogue; with `--since`, the scopes changed since that cursor. See [change reports](CHANGE-REPORTS.md). |
| `watch` | Stream a bounded change report for each new revision, as JSON lines with `--json`. See [change reports](CHANGE-REPORTS.md). |
| `read --method METHOD` | Return one bounded API-v1 status, inventory or next-task report with the identity of its single capture (JSON only). `read --stdin` answers one such request per input line from a capture it reuses until the project changes. See [captured read reports](CLI-CONTRACT.md#captured-read-reports-0116). |
| `providers ACTION` | Explicit provider discovery, inspection, checking and user-local approval/revocation. |
| `model describe --provider ID (--spec TEXT \| --spec-file PATH)` | Locally interpret one specification without creating a tracker; `--strict` requires a valid resolution. |

`select`, `defer` and `undefer` accept `--dry-run` to preview selection, deferral
and recommendation changes; see [state previews](STATE-PREVIEWS.md). These and
`add`, `edit`, `remove`, `reopen`, `restore`, `note` and `done` accept
`--expected-revision SHA256`, the `generation_revision` shown by `--dry-run` or
`revision`, to apply only that reviewed generation; see
[reviewed CLI revisions](REVIEWED-REVISIONS.md).

There are **33 public verbs and no command aliases** (31 tracker verbs, the
provider-administration family, and standalone `model` inspection). Claims leave
global selection independent; `next --claimant NAME` explains skips of others'
live leases. `select`, `defer`, `undefer` and `done` accept `--claimant NAME` to
refuse work another claimant holds a live lease on
([claim-aware actions](CLAIMS.md#claim-aware-lifecycle-actions-4504)); without it
they ignore claims as before. Names are unauthenticated. See [claims and leases](CLAIMS.md) for
durations, whole-unit acquisition, administrative history and recovery.
`note` appends an observation
without changing definitions, scheduling, or completion. See [progress notes](NOTES.md). In particular, `done` is not
`remove`: completion keeps the definition and checks its box; removal retires an
item without claiming it was completed. `edit` changes fields but cannot create,
remove, rename, or complete IDs. `select --clear` only clears the current selection;
`undefer` only cancels a deferral. `init` creates/adopts files; `sync` requires an
existing catalogue and state and never fabricates completion messages.

Only the verbs and options documented here and in `--help` are recognized.
Unknown commands and options fail with exit 2 before accessing project files;
there are no deprecated commands, compatibility dispatchers, or migration hints.

Every verb accepts `--json` and `--root PATH`, including before the verb.
`--include-optional` applies to tracker operations; provider administration and
standalone model description reject it. Without `--root`, tracker commands discover
the closest enclosing `queuetie.toml` or unconfigured `TASKS.md`, stopping at a Git
boundary. **`init` defaults to the current directory**, rather than unexpectedly
initializing an enclosing project. **`model describe` never discovers a project**:
only an explicit `--root` enables project provider configuration and scoped trust.
See [standalone description](MODEL-DESCRIBE.md).

### Capture without bookkeeping

```bash
queuetie add --title "Write instructions"          # built-in default group is 01
queuetie add --group 04 --title "A grouped task"   # choose a numeric group
queuetie add --parent 04.01 --title "A child"      # stored parent, no dependency
printf '%s\n' 'Acceptance criteria.' | queuetie add --title "Piped" --description-file -
queuetie edit 04.01 --editor                      # explicitly edit its description
```

IDs are allocated under the insertion lock, above live/archived/retained-anchor
numbers. Explicit IDs may have a parent; `--group` cannot combine with an explicit ID or `--parent`. The
assigned ID and optional sequence membership are returned in human/JSON output.
Children do not inherit completion or dependencies. Read [capture and text
inputs](CAPTURE.md) for concurrent capture, stdin/file equivalence, editor
selection and private-draft recovery. An editor holds no project lock; conflicting
target/lifecycle changes retain the draft instead of silently overwriting work.

### Edit exactly the requested fields

```bash
queuetie edit 01.01 --title "Clarified title" --priority 5
queuetie edit 01.01 --description-file criteria.md
queuetie edit 01.01 --description ""               # Clear the description.
queuetie edit 02.01 --requires 01.01 --after G01.1   # Replace the named edge lists.
queuetie edit 02.01 --requires --after              # Clear both edge lists.
queuetie edit 01.01 --unit shared-service
queuetie edit 01.01 --clear-unit
```

Smaller priority numbers are more urgent; priorities are nonnegative integers,
with new tasks using the project default (built-in: 100). Unspecified fields are retained. A task's ID
and completion checkbox are not ordinary editable fields. Invalid dependencies,
cycles, malformed metadata, and conflicting joint work units fail before
publication. `edit` permits clarification of completed definitions, but does not
rewrite the historical title or notes in DONE or claim new verification.

Descriptions support Markdown headings, lists, links, and fenced examples.
Canonical task anchors/headers, group headings, and task-metadata comments are
reserved structure outside fenced code blocks. Unclosed fences are rejected.
Title/metadata edits leave all unrelated catalogue bytes untouched, including
CRLF line endings. Description replacement changes that task's description region
and its surrounding blank-line separators, not neighboring tasks or group prose.

### Completion messages are required by default

```bash
queuetie done 01.01 --message "Implemented and tested the new behavior."
queuetie done 01.02 --message-file completion.md
queuetie done 01.03 --no-message
```

Message/description input file paths are relative to the caller's working directory.
Links in descriptions are retained literally and should be relative to TASKS;
links in completion messages should be relative to DONE.

Exactly one of these choices is required. Empty/whitespace messages and empty
message files are errors. `--no-message` records an
explicit **“No completion message supplied”** entry, not invented verification.

A durable completion intent is recorded first; DONE is then written **before**
the canonical checkbox. Repeating the same completion
message is idempotent, including after interrupted publication. A different
message on an already-completed item is rejected; existing handwritten evidence
is never overwritten. Completion requires actual prerequisites even with
`--no-message` or `--include-optional`. Queuetie records what the caller says;
it does **not** run tests or certify the implementation automatically.

An interrupted completion can be finished by `queuetie sync` without the original
message file. Inspection and unrelated writes report its pending receipt instead
of silently treating the work as complete. Recovery checks recorded input hashes
and refuses changed catalogues, journals, state, configuration or policy rather
than overwriting them. Once the receipt is finalized, `sync` can repair a stale
TODO. [Journal and recovery contract](JOURNAL.md).

`sync` does not invent DONE messages for manually checked items. Use `done` for
normal completion and `reopen` for explicit corrections. Old evidence does not
certify a manually rechecked box after an explicit reopen. Every later completion
has its own cycle identity; exact retries do not create extra evidence.

### Correct completed or retired work

```bash
queuetie status 01.01 --impact
queuetie reopen 01.01 --reason "Regression found" --dry-run
# When impact reports these completed dependants, explicitly name all of them:
queuetie reopen 01.01 --reason "Regression found" --also 01.02 G01.1
queuetie restore 01.04 --reason "Retired the wrong item"
queuetie status 01.01 --history
```

Reopening requires a reason and the exact affected completed set. Pending work is
not silently reopened; independent selections/deferrals and all previous messages
are preserved. Restoration recovers the exact archived definition and validates
its dependencies, gates and retained marker before writing. It never recycles an
ID, implicitly rebuilds sequence membership or reactivates an old deferral.
Both support `--dry-run` and recoverable intent through `sync`. A missing-decision
preview reports `can_apply: false` without writing; application requires explicit
consent. [Full lifecycle, retry, recovery and history contract](LIFECYCLE.md).

### Remove exactly the requested items

```bash
queuetie add 01.04 --title "Investigate the obsolete approach"
queuetie remove 01.04 --dry-run     # Validate and preview; do not change files.
queuetie remove 01.04               # Retire a pending item.
queuetie remove 01.05 01.06         # Explicit batch; never cascade.
queuetie remove 01.07 --allow-done  # Completed items require explicit permission.
queuetie status 01.04              # Read the archived definition/history.
```

`restore ID` is the inverse for the same retired identity.

`remove` deletes the task definition from the live TASKS catalogue and refreshes
TODO. It retains the canonical anchor and a short HTML comment (not a task), so
old links still resolve. The exact removed block, prior completion flag, removal
time/Git identity, and any deferral history are archived in task state. Existing
selection history stays in order and is never erased. A removed current item is
cleared; another item's selection is untouched. **DONE is never modified by
removal**, even with `--allow-done`. A removed ID is permanently reserved while
its state/archive or retained anchor exists; choose a new ID for new work.

Explicit `requires` and `after` references from retained items block removal,
including references expanded from gate groups such as `G01`. Edit those
references deliberately or explicitly include their owners in the batch. There
is no force/cascade mode that silently drops prerequisites. Automatic gate
membership follows the remaining catalogue; removing a group member intentionally
reduces that gate's scope. Merely sharing a joint unit does not implicitly remove
its other members. Group introductions, unrelated definitions, and other notes
remain unchanged. As with `edit`, removal can curate an excluded optional item
without selecting it as active work.

The complete proposed change is validated before writing. A state-first receipt
makes interrupted removal recoverable by repeating the same `remove` request or
running `sync`. While that receipt is pending, normal readers and unrelated
mutations report the interruption instead of treating a partial publication as a
finished operation. `--dry-run` never performs recovery. Recovery refuses to
overwrite an unexpectedly edited catalogue. Keep a normal backup or Git commit
before broad backlog curation; see [recovery details](ARCHITECTURE.md#removal-recovery).

### Find existing work and explain dependencies

```bash
queuetie status --all                         # Every live and archived identity.
queuetie status --search "focus repaint"       # Literal title/description search.
queuetie status --state pending --group 03 --sort priority
queuetie status --state done --state removed --limit 10 --offset 0 --json
queuetie status --disposition unplanned --state pending --limit 10 --json
queuetie status --disposition rejected --state pending
queuetie status --disposition unplanned --label design --parent 03.01
queuetie status 03.01 --dependencies           # What blocks it, and what it would unblock.
```

Inspection includes optional work without enabling it. Lifecycle state (`pending`,
`done`, `removed`) is separate from eligibility (`ready`, `blocked`, `active`,
`deferred`, `excluded`) and planning disposition (`planned`, `unplanned`,
`rejected`). Off-plan status labels are `unplanned` and `rejected`; they do not
claim completion or removal. Filters combine with AND; repeated values within a
category form unions. `--parent` matches direct organizational children and
accepts canonical IDs or recorded aliases. Search is Unicode-normalized and
case-insensitive, not a regular expression.
JSON reports full totals, matched/displayed counts and `next_offset`. Priority
bounds, four stable sort choices and explicit limit/offset allow small subsets
without a query language or new command verbs.

`--dependencies` explains direct/transitive paths and named sequence position.
It simulates only the addressed completion: a second unfinished prerequisite,
a deferred dependant, an optional exclusion or an unfinished joint partner still
matters. Conditional readiness is not an actual completion or a recommendation.
See [discovery contracts and examples](DISCOVERY.md).

### Inspect without extra synonymous commands

```bash
queuetie status 01.02                 # Status, dependencies, and description.
queuetie status 01.02 --context       # Full joint-unit definitions and links.
queuetie plan --next 20               # Multi-step advisory forecast.
queuetie plan --ready                 # Current prerequisite-ready units.
queuetie plan --id                    # One ID, or no_task when no planned candidate remains.
queuetie select 01.02
queuetie select --clear
queuetie sync --next 20
queuetie check --generated --next 20
queuetie check --strict-evidence      # Require managed evidence for completed items.
queuetie check --models               # All live requests; unvalidated requests warn.
queuetie check --strict-models        # Also reject unvalidated requests.
queuetie check --models --model-scope all  # Include archived definitions explicitly.
queuetie check --single-model-units   # Require delegate/uniform live units; no providers.
```

`plan --ready` includes labeled deferrals; prerequisite-ready does not
necessarily mean selectable now. `plan --id` retains the old one-recommendation
contract: a deferred fallback is explicitly warned about on stderr, and `--json`
returns the complete one-unit forecast including eligibility. `--ready` and `--id`
are mutually exclusive and cannot be combined with `--next`. `status --context`
requires an ID, as do the mutually exclusive `--history` and `--impact` modes. These modes select the scope/output of one verb, not a second
spelling for a command.

The forecast ranks eligible work by priority, then catalogue position. A project
with declared releases can set `[planning] order = "release"` to rank by release
first; see [release order](RELEASE-ORDER.md). A [scheduling policy](SCHEDULING-POLICY.md)
can add priority bands and interleave label-selected categories by weight;
`plan --policy FILE` previews one without changing anything.

When a caller cannot run some model right now, `plan --exclude-model PROVIDER SPEC`
leaves out units with an unfinished member storing that exact request. It works with
`--next`, `--id` and `--ready`, and can be repeated. Queuetie does not judge
availability or interpret the specification, and stores nothing. Excluded units stay
pending and keep their dependants blocked, so they never count as finished: JSON
reports them under `model_exclusions`, and `plan --id` exits 3 when no other work can
be recommended. `next` is unchanged, because it refuses to skip ahead.

### Journal checks and catalogue comparison

Normal `check` validates the configured completion journal, including exact UTF-8
payload digests, managed identities and cycle metadata. Missing or corrupted
managed history is an error. Completed checkboxes without managed records generate
explicit `unmanaged-completion` warnings; `--strict-evidence` makes those unknown
historical claims an error. Handwritten notes are retained, never certified or
converted into invented evidence. `--generated` independently checks TODO.

`check --models` interprets every live task request, including completed/optional
items. `--strict-models` also rejects unvalidated providers. Use `--model-scope
archived|all` for explicit removed-definition scope. `--single-model-units` checks
all complete live units for mixed/conflicting requests, independently of provider
validation. Every model failure retains the complete report and counts under
`error.details.check`; ordinary checks remain provider-free. See [model checks](MODEL-CHECKS.md).

`compare PATH` reports task presence/completion, titles/descriptions, priority,
prerequisite/ordering sets, joint units, task document order, and sequence
membership/order. It also reports every declaration order that selection or
ranking reads: `sequence_order_changes`, because strict `next` walks sequences
in declaration order, and, with releases, `release_order_changes`, because
[release order](RELEASE-ORDER.md) ranks releases as declared. Each lists the
relative `local` and `incoming` order of the names declared on both sides;
added or removed containers appear as definition changes instead. Milestone
declaration order changes neither selection nor ranking and is not reported.
Container [start barriers](ENTITY-PREREQUISITES.md#container-start-barriers-3701)
appear as `start` in sequence, milestone and release definition changes.
Incoming metadata and graphs must be valid. Exit status is
0 for identical catalogues, 1 for differences and 2 for invalid input. JSON key
ordering, dependency-list ordering and CRLF/LF are cosmetic; internal prose
whitespace and filenames are not rewritten. Comparison never merges anything.

Normal inspections capture all project inputs under a shared existing writer
lock. They do not create lock files, run recovery, or reread a changed journal
partway through a result. See [architecture](ARCHITECTURE.md).

## Named ordered sequences

Use `add --sequence NAME --title TEXT` to create an ordered container,
`add [ID] --title TEXT --in-sequence NAME` to append a new task,
`edit --sequence NAME --items ID ...` to set its order, and
`status --sequence [NAME]` to inspect progress. `remove --sequence NAME`
removes only the container, preserving tasks and completion notes.

Sequence edges participate in normal dependency validation, planning, selection
and completion. Read the [sequence contract and examples](SEQUENCES.md)
for order, gates, removal guards, validation and recovery. No top-level verb
or alias was added.

Optional project [sequence size policy](SEQUENCE-SIZE.md) defaults to disabled.
Its runnable source/installed CLI/Python example shows warnings, enforcement,
lowered caps and explicit repair without changing what execution order means.

## Validation and tests

```bash
python3 scripts/test.py                   # Run the bundled suite.
queuetie check                           # Validate canonical files and dependencies.
queuetie check --generated               # Verify the configured TODO forecast (built-in: 10 units).
queuetie sync --next 20
queuetie check --generated --next 20      # Match an explicitly longer forecast.
```

The optional distribution test needs setuptools (declared in `requirements-dev.txt`)
and is explicitly skipped if that build backend is absent. All behavior tests use
the standard library. The tests include real Git history, cooperative concurrent writers, publication
failure injection, CLI workflows, venv bootstrap, and the complete user-supplied
Plymux data fixtures. They do not require or run the Plymux project's application
tests. Test fixtures are copied to temporary directories before mutations.

Exit codes: **0** success; **1** differences from `compare`; **2** invalid arguments,
configuration, data, or I/O/workflow errors; **3** pending work with no next
recommendation; **130** an interrupted CLI operation. An editor process exiting
nonzero is reported as a workflow error, with its exit status and retained draft. A deferred fallback from `plan --id` still exits 0 with a warning on
stderr; callers must inspect its eligibility before selection.

See [architecture and durability](ARCHITECTURE.md) for ownership and recovery
limits, and [test results](TESTING.md) for the release verification record.

## Waiting without Git

```bash
queuetie defer 01.01 --reason "Waiting for external review"
queuetie status 01.01
queuetie status 01.01 --history
queuetie undefer 01.01

# An explicitly finite lifetime in a project with a real Git HEAD:
queuetie defer 01.01 --reason "Revisit after integration" --for-commits 5
```

The default is **indefinite in every project**, not a mode chosen by detecting Git.
`--indefinite` states that intent explicitly. Choose at most one of `--indefinite`,
`--for-commits N`, or `--until YYYY-MM-DD`. Indefinite waits have no remaining-commit count and never expire
because a task finished, a command ran, or Git advanced. They remain visible pending
work; dependent tasks do not become ready through deferred forecast filler.

`status ID --history` retains scheduling changes and cancellations as well as the
existing completion/correction history. Active units cannot be silently deferred.
An explicit completion may record work that actually finished while postponed;
its historical wait remains inspectable. [Waiting rules and examples](WAITING.md)
document mode changes, read-only computation, archives, and failure recovery.
Writing a deferral change uses at least state schema 6; use this release thereafter.


### Wait until a UTC date

```bash
queuetie defer 01.01 --until 2028-03-01 --reason "Review becomes available on this UTC date"
```

This becomes eligible for reconsideration at **00:00 UTC on the given date**,
subject to its actual prerequisites. It is not a deadline, reminder, or background
job. Today/past dates are accepted as explicit immediate reconsideration. Read-only
commands evaluate the captured UTC day without changing history; run `sync` to
refresh a TODO snapshot that spans a date boundary. Mixed date/commit waits are
shown separately, never converted into estimated commits. Use 0.12.0 or newer for
projects containing date records, including historical ones; date waiting needs no schema beyond 6 and preserves newer schemas.


## Progress observations without completion

```bash
queuetie note 01.01 -m "Reproduced the failure; investigation continues."
queuetie note 01.01 --message-file investigation.md --request-id investigation-01
queuetie note 01.01 --editor
queuetie status 01.01 --history
```

Notes require text and append only to the configured state file. They preserve
task definitions, checkboxes, selection, waits and DONE. Identical unkeyed calls
are distinct observations; an exact `--request-id` retry returns the original
note without duplicating it, including after removal/restoration. New notes
require a live identity. `--dry-run`, UTF-8 stdin/file input, ordinary editor
conflict handling, structured results, and Bash completion are supported. The
first note upgrades state to **schema 7**, requiring queuetie 0.13.0+. See the
[notes contract](NOTES.md) for failure recovery and timeline ordering.


## Apply shared changes to explicit items

```bash
queuetie edit 01.01 --also 01.02 01.03 --priority 5 --dry-run
queuetie edit 01.01 --also 01.02 01.03 --priority 5
```

Every named live item receives the same supplied fields. Unknown, removed,
duplicate or invalid targets reject the whole request. The final graph validates
before one atomic catalogue replacement; TODO follows. No state, journal,
completion or waiting history is rewritten. A partial derived-file publication
needs `sync`, not a per-item repair loop. Shared inline/file/stdin descriptions
are supported; batch editor and sequence-container fan-out are not.
[Batch scope, previews, JSON results and recovery](BATCHES.md) describe the
deliberately small interface and existing explicit removal/reopen operations.

## Epoch closure

Named sequences also accept the `--epoch` and `--series` selector spellings.
Descriptions hold shared scope; an explicit final gate holds the acceptance
contract. After its individual members are complete, use
`queuetie done --epoch NAME --message-file evidence.md` to close only that gate
with supporting commentary. `status --epoch NAME` identifies the closure gate;
`status GNN.N --history` reads its retained evidence. See [named sequences](SEQUENCES.md)
for creation, descriptions, dry runs, correction and recovery.
