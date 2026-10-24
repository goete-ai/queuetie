# Safe previews

`--dry-run` is available on task `add`, `edit`, `done`, `remove`, `reopen`, and
`restore`, and public `move`, and on sequence `add`, `edit`, and `remove`. Initialization and
advisory selection/waiting are not catalogue previews. Inspection remains under
`status` and recommendations under `plan`; no second family of preview verbs exists.

```bash
queuetie add --title "Proposed work" --dry-run
queuetie edit 01.01 --priority 5 --requires 02.01 --dry-run
queuetie done 01.01 --message "Verified behavior and tests." --dry-run
queuetie edit --sequence delivery --items 01.01 01.02 --dry-run
queuetie reopen 01.01 --reason "Regression found" --dry-run
queuetie restore 01.01 --dry-run
```

Each operation constructs and validates the same proposed generation it would
apply: task and sequence structure, dependencies, gates, optional policy, journal
and lifecycle rules are not approximated in another implementation. The report
explains fields before/after, affected IDs, final output paths and whether their
bytes change, added/removed graph edges, eligibility changes, selection changes,
and a localized catalogue diff. Completion previews show the normalized message
or explicit omission and whether the request is an exact retry or a new event.
The CLI result is wrapped in the [version-1 JSON contract](CLI-CONTRACT.md).

Previews are compact by default (46.01). `reference_changes` lists every typed
reference binding that changes, and `references` expands only the owners that
change or that the operation names (`references_scope: "changed"`). Add
`--detail` to a `--dry-run` (API: `dry_run=True, detail=True`) to expand every
owner's references; that detailed report keeps its earlier shape, without
`references_scope`. The expansion is computed only
when requested, and `--detail` without `--dry-run` is a usage error. Bulk
previews have their own compact form; see [bulk previews](BULK-PREVIEWS.md).

Previewing publishes no project files or receipts, takes no exclusive writer
lock, creates no absent lock inode, reserves no task/cycle/event identities, and
never runs recovery. A missing/corrupt project is not initialized. Existing
inputs and mtimes remain unchanged. Core previews can inspect a read-only project;
ordinary Python/runtime startup and explicitly bootstrapping the source wrapper
are separate environment operations, not part of tracker preview publication.

Inline text, existing files, and `-` stdin are supported. `--editor --dry-run` is
rejected before project access: creating and launching a private draft is not a
side-effect-free preview. Author the text separately and supply it as input.

A proposed automatic ID is labeled `candidate_id`. It is not reserved; another
addition may take it before application. Event timestamps/UUIDs used internally
for validation are not promised or exposed as usable identities. Applying any
operation recaptures current inputs under the writer lock and revalidates them.
A preview is neither an authorization token nor a durable transaction.

Reopening with omitted affected-item decisions retains its useful impact report:
`can_apply: false`, missing/unexpected decisions and `required_also`. No change is
proposed until the exact decisions are provided. Other invalid proposals fail
with the same underlying validation as application. Pending operation receipts
are reported as `recovery_pending`, even for an exact preview of that operation;
only `sync` or an actual matching retry can finish it.

Python `add_task`, `edit_task`, and `done_task` accept `dry_run=True` and return a
staged Tracker carrying `preview`. Removal, sequence and lifecycle functions keep
their `(tracker, report)` return structure with the same explanatory report keys.
Preview snapshots are not persistent state and must not be treated as published
project generations.


Progress notes also accept `--dry-run`. The proposal contains the message and
request key, an append-versus-retry indicator, and only a potential state-file
change. It neither reserves the key/identity nor changes task fields, checkboxes,
scheduling, or completion evidence. See [notes](NOTES.md).


Shared-field `edit ID --also ID ... --dry-run` lists the exact named set and all
resulting field/dependency/eligibility changes. The combined final graph, rather
than a series of partially edited graphs, is the validation target. No inputs,
lock inode or state schema are changed. See [batch editing](BATCHES.md).

## Atomic move reviews (25.05)

`move --dry-run` accepts the same exact inline or complete JSON request as
publication. It shows all membership, gate, planning and companion-action
effects, including exact missing/unexpected consent. Use the returned opaque
`revision` with `--expected-revision` to bind affected inputs on application.
It creates no lock inode, identity, request-key reservation or recovery write.
Moving away and back invalidates affected managed editor drafts even when
visible membership returns; unrelated editor work remains independent.
See [public move inputs and reports](SEQUENCE-MOVE-CLI.md).
