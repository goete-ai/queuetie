# Progress notes

`note ID` appends one observation about a **live task**, without replacing its
description, marking it complete, changing its priority, selecting it, clearing a
wait, or regenerating its forecast. `edit` changes the definition; `done` records
completion evidence. These are separate responsibilities, not aliases.

```bash
queuetie note 01.01 --message "Reproduced the empty-input failure; investigating."
printf '%s\n' 'Reviewed the parser boundary; no completion claimed.' |
  queuetie note 01.01 --message-file -
queuetie note 01.01 --message-file investigation.md
queuetie note 01.01 --editor
queuetie status 01.01 --history
```

Exactly one text source is required. There is no `--no-message` for notes. Text
uses the same UTF-8, NUL and reserved-structure validation as completion messages.
Fenced code examples remain inert; nothing in a note is executed. `-` is stdin;
`./-` is a literal filename. Input is acquired before the writer lock. An editor
starts with a blank private draft, runs outside the lock, and uses the ordinary
VISUAL/EDITOR and conflict/draft-retention rules in [capture](CAPTURE.md).
Concurrent notes do not invalidate an open note draft; changes to its addressed
definition, dependencies or lifecycle do. Notes do not certify tests or progress.

Pending, blocked, deferred, active, completed, and excluded optional tasks can
receive notes. Annotation does not enable optional work or waive prerequisites.
Unknown identities fail. Removed identities retain their history but cannot
receive **new** notes until explicitly restored. Sequences are containers and
do not have a separate note history.

## Retry identity

By default **every successful call appends a new note**, even when the text is
identical. Repeating an observation on a later occasion must not be mistaken for
retrying an earlier operation.

For scripts that may need to retry an uncertain outcome, supply a project-wide
request key chosen for that one intended observation:

```bash
queuetie note 01.01 -m "Reproducer isolated." --request-id investigate-01-01-a
# Exact retry: returns the existing note, retaining its original identity/time.
queuetie note 01.01 -m "Reproducer isolated." --request-id investigate-01-01-a
```

The key is a nonempty ASCII token beginning with a letter or digit, followed by
letters, digits, dot, underscore, colon or hyphen. It is not a task identity,
completion-cycle ID, access token, or filename. Keys are scoped to one project,
not one task. Reusing a key with another target or different normalized text is
a conflict. Trailing CR/LF characters normalize to one LF; internal line endings
and leading spaces are preserved. There is no content-only deduplication.

An exact keyed retry also succeeds after the task was completed, reopened,
removed, or restored: it returns the already-recorded observation, not a new
one. The original Git HEAD, timestamp and checkbox snapshot remain unchanged.
`--editor` still requires a live target; retry a removed item using the original
inline/file text. Keys remain reserved with the retained note history. New observations use new
keys (or omit the key). A retry never finishes another pending publication.

## Storage and interruption

Notes are an append-only `notes` array in the configured state file. The first
note upgrades state to **schema 7**, preserving all existing records. Use
queuetie 0.13.0 or newer thereafter. Other operations preserve that schema;
read-only commands do not upgrade it. No additional managed file is introduced.

Appending validates the complete proposed state and existing completion journal,
then publishes **only the state file**, with the existing exclusive writer lock,
input comparisons and durable atomic replacement. TASKS, TODO, DONE, config,
policy, selection, deferrals and prior evidence are not modified. A missing or
corrupt journal is not silently replaced to allow a note.

Interruption before replacement leaves the old state. Interruption after
replacement can leave the note committed even though the caller saw failure.
The error includes the candidate note ID and supplied request key. Retry the
same keyed invocation to converge to exactly one observation. Without a key,
inspect `status ID --history` before deciding whether to append again. `sync`
does not invent, replay or duplicate notes. No separate multi-file recovery
receipt is needed for this one-file operation. Filesystem/locking limits are
the same as the existing [publication protocol](ARCHITECTURE.md).

Removal and restoration retain notes in state. They do not copy them into DONE,
reactivate old waits, or erase them when restoring an archived definition.
There is no note-edit/delete API: add an explicit correction as a new observation.

## History, inspection and previews

History entries have `operation: "note"`, a recorded ID, text and payload hash,
UTC timestamp, optional Git HEAD, request key, and the checkbox value observed
at recording. `completion_evidence: false` makes their role explicit. They never
satisfy `check --strict-evidence`. Missing legacy verification is still missing.

Each note captures its positions among that task's completion and lifecycle
records. History interleaves at those positions rather than sorting timestamps;
equal timestamps, clock rollback, and unknown dates in old evidence do not
reorder observations. Independent deferral history remains its separately
labelled stream. Arbitrary prose edits made outside queuetie are not invented as
historical events.

```bash
queuetie note 01.01 -m "Proposed observation." --dry-run --json
```

The preview reports the text, request key, whether it would append or replay,
and the state-file change. There are no definition, eligibility or dependency
changes. It creates no missing lock, writes no files, reserves no event ID or
request key, and performs no recovery. Actual execution validates again.
`--editor --dry-run` is rejected before project access, as with other previews.

JSON uses the existing version-1 envelope. Success data has `operation`, `task`,
`result`, `already_recorded`, and `note`. A preview follows the common preview
shape and adds its `note` proposal. Human output names the recorded identity and
explicitly states that no completion or scheduling change occurred. Notes appear
in `status ID --history`; ordinary title/description search is deliberately not
changed into a journal query language.

## Scope

This is a small local observation log, not threaded discussion, mentions,
attachments, notifications, hosted comments, activity analytics, time tracking,
or an extensible messaging system. Original handwritten DONE content is still
retained independently.
