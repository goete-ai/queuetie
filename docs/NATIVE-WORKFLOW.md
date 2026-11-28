# Native workflows: strict selection, explicit aliases and roadmap views

These are additive facilities in 0.19.0. Unconfigured projects retain their
existing planner, queue document and authoritative completion journal. Nothing
in queuetie understands Neovim task prefixes or embeds a project's work policy.

## Strict automation selection

```sh
queuetie next --id
queuetie next --json
queuetie status 23.11 --context --json
```

The selector walks declared sequences in catalogue declaration order, each
sequence's explicit member order, then unsequenced tasks in catalogue order.
Moving a sequence block therefore changes `next`, and `compare` reports it as
`sequence_order_changes` (47.01).
It skips completed tasks, unplanned/rejected identities and disabled optional
groups, never a first unfinished planned required task merely because a later
task is easier or higher priority. The final
gate is work in its own right. A joint unit uses all its member constraints.
A required deferred item blocks progression; it does not mean the queue is done.
A still-active different unit must be explicitly reconciled rather than silently
replaced. Expired date/commit waits use the normal captured eligibility rules.

A ready result prints the canonical identity. With no unfinished authorized
planned candidate, it prints `no_task` with exit 0. Retained off-plan identities
produce `selection_status: "no-planned-work"` and separate review/rejected counts
in JSON; they are not successful completion. Prerequisite-blocked, deferred or conflicting active work
exits 2, with no stdout token and useful error details. Automation must check the
exit status before accepting `no_task`. `--include-optional` explicitly widens the
planned scope; it does not plan off-plan work, undefer work or bypass prerequisites. Selection is read-only:
it neither creates the lock file nor completes, selects or undefer tasks.

This is not a global enforcement mode on every explicit lifecycle command.
Prerequisites/gates remain the authority for transitions, and direct `select`
retains its documented override-with-reason behavior. The existing `plan --id`
is advisory and may suggest a planned deferred fallback; do not use it for strict
production burn-down. There is no automatic change to other projects' behavior.
Direct select/defer/done authoring requires planned commitment. See
[planned implementation scope](PLANNING-SCHEDULING.md) for the 24.04 boundary.

## Explicit task aliases

```sh
queuetie add 23.11 --title "Qualify redraw changes" --aliases OTP-23-11
queuetie edit 23.11 --aliases OTP-23-11 OLD-REDRAW
queuetie status OTP-23-11 --context --json
queuetie note OTP-23-11 --message-file progress.md
queuetie done OTP-23-11 --message-file evidence.md
```

An alias is project data in the task metadata comment, not a regular expression
applied to its title or description. Tokens are unique, case-sensitive ASCII
`[A-Za-z0-9][A-Za-z0-9._-]*`; canonical IDs, gate groups such as `G23`, and
`no_task` are reserved. Existing spellings such as `0.0` can be explicit aliases
without changing the canonical `00.00` identity. Add/edit accept `--aliases` as
an ordered replacement list; `edit ID --aliases` clears it. Absence preserves
the previous aliases when editing other fields.

Task inspection, progress notes, completion, selection, waits, edits, removal,
reopening and restoration accept aliases. Parent, requires/after and sequence
item operands resolve to canonical IDs before storage. The new task ID itself
must still be canonical. Sequence names and gate-group references retain their
own native syntax. Results, evidence receipts and journal keys remain canonical.
Two spellings of one task in a batch are a duplicate, not two operations.

Removed identities reserve aliases in their retained definitions; status/history
and restore can still resolve them. An editor captures the addressed identity
and aliases at entry, and refuses a rebound/removed alias rather than publishing
the draft onto another task. Exact completion/note retries through either spelling
retain one record. Interrupted removal/completion/correction recovery reuses the
existing durable receipts. No arbitrary old title becomes an alias automatically.

## Configurable full reading views

Use distinct paths for the authoritative completion journal, native forecast,
and generated full documents. For example, edit `queuetie.toml` deliberately:

```toml
schema = 1

[files]
tasks = "TASKS.md"
todo = ".queuetie/QUEUE.md"
done = "COMPLETIONS.md"
state = "task-state.json"
policy = "task-policy.json"

[views]
pending = "TODO.md"
completed = "DONE.md"
deferred = "DEFERRED.md"
review = "REVIEW.md"
pending_title = "Pending roadmap work"
completed_title = "Completed roadmap work"
deferred_title = "Separately authorized work"
pending_intro_file = "TRACKER-POLICY.md"
preamble = "These are generated reading views; use queuetie to change the tracker."
deferred_intro = "Optional work requires separate authorization."
```

Any subset of `pending`, `completed`, `deferred`, `review` can be configured. Each accepts
`_title` plus either inline `_intro` or `_intro_file`, never both. `preamble`
appears in every configured view. Paths must be distinct ordinary files inside
the project, without symlinks, hard-link aliases, ancestor collisions or `.git`
components. Referenced introduction files must exist and be UTF-8 without NUL. No executable
template, arbitrary hook or project-specific Python code is evaluated.

Membership is deterministic: captured completed tasks appear in the completed
view, with any off-plan disposition labeled independently. Incomplete planned
optional tasks and still-deferred planned required joint units appear in the
deferred view; other incomplete planned required tasks appear in the pending
implementation view even when blocked. The pending document separately retains
**Unplanned review**, rejected decisions and all three live disposition counts.
Raw model requests and organizational links remain inspectable without creating
delivery obligations. See [planning inspections](PLANNING-INSPECTIONS.md).
The optional `review` document contains only live unplanned items, including
independently labeled historical completion states, grouped by numeric organization
rather than sequence. It retains full descriptions and raw metadata plus canonical
history links, without delivery checkboxes or gate claims. Archives and rejected
records are excluded. See [live unplanned review](UNPLANNED-REVIEW.md).
Temporary `--include-optional` cannot relabel a generated file.
Expiry follows the captured date/HEAD just like the native queue, so regenerate
after advancing time/HEAD. Group headings follow sequence declaration order;
task requirements and epoch descriptions are retained. Pending sequences retain
their gate acceptance contract even when that gate lies in another view.

Completed views include managed completion commentary and full-history links.
Notes cannot serve as acceptance. Reopening cutoffs exclude obsolete evidence
from the current completed view without deleting it from the journal. Historical
checked tasks without managed evidence are visibly identified, not given invented
commentary. `check --strict-evidence` retains its independent stricter policy.
Project preambles should distinguish imported history from newly executed tests.

New canonical cross-links are relative and URL-encoded. User-authored description
and introduction links are preserved verbatim, not rewritten; use sibling views
or author appropriate relative links for a nested output location.

## Writes, checking and recovery

```sh
queuetie sync
queuetie check --generated --strict-evidence
```

Native lifecycle mutations and sync render through one native publication path,
not a post-command project wrapper. Configuration, source files, introduction
files and prior outputs participate in snapshot conflict checks. Validation and
unrelated-file guards run before mutation receipts/canonical publication. An
existing view must carry `<!-- Generated by queuetie; do not edit. -->` as its
first line, or be absent. Merely configuring a path never grants permission to
overwrite an unrelated handwritten file. Deliberately migrate/archive old files
before enabling those paths; queuetie needs no historical input directory.

Publication is ordered atomic replacement per file, **not** an atomic multi-file
filesystem transaction. A failed write can leave canonical records committed and
some projections stale. Existing lifecycle receipts protect their own multi-phase
writes; `sync` recovers them and regenerates all views. Retrying an exact accepted
completion does not duplicate its message. `check --generated` detects missing or
stale expected contents without rewriting them. A dry run lists changed views
but does not reserve identity, write a lock, record evidence or publish outputs.
Changed/unrelated outputs or invalid intro data fail closed; preserve and inspect
the external edit rather than deleting it to force a pass.

There is no `.queuetie/views.json` requirement. Keep canonical records/config and
any intentional public views in Git. Ignore the internal forecast and persistent
writer lock when the example layout is used:

```gitignore
/.queuetie/QUEUE.md
/.task-state.lock
```

Never ignore `task-state.json`. Do not unlink the lock while a writer may be using
it. A fresh checkout lacking ignored views needs sync before generated checks.
For CI with committed public views, verify regeneration made no tracked change:

```sh
queuetie sync
queuetie check --generated --strict-evidence
git diff --exit-code -- TODO.md DONE.md DEFERRED.md
```

## Replacing a project adapter

Keep the implementation in a separately maintained queuetie repository and pin
its submodule commit. A project launcher may locate that executable and supply a
root; it should forward all native arguments unchanged and contain no identity,
selection, lifecycle or rendering logic. Use `status ID --context --json` to obtain
`sequence_context.sequence` and `sequence_context.gate.task`, then native
`status --epoch NAME`, `status GNN.1 --history`, and
`done --epoch NAME --message-file acceptance.md`. Existing epoch descriptions and
commentary-backed closure are reused, not reimplemented.

One-time importers and source/audit logs belong to a retained migration kit. They
are not dependencies of native operations or permanent regression tests. Tests
for a project launcher should use small temporary catalogues rather than asserting
that a live evolving project forever has its original migration counts.
