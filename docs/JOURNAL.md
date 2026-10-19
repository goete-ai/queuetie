# Completion evidence, cycle identity, and recovery

## Ownership and truthful validation

TASKS owns current checkboxes and definitions. DONE retains historical messages;
it is not a disposable generated view. Task state retains identified completion
cycles and in-flight publication intent. A pending item can legitimately have
older completion evidence after reopening. Neither the presence of old notes nor
a JSON history entry checks a task automatically.

`check` reads the configured journal and validates structure, exact payload
integrity, managed task references and cycle-ledger consistency. It errors on a
missing journal, invalid UTF-8, duplicate sections/identities, malformed or partial
markers, misplaced records, altered payloads, unknown managed task IDs, missing
tracked records and changed cycle metadata. Removed IDs are valid when retained
in the removal archive. Arbitrary handwritten historical sections need not have
live tasks and are not misclassified as managed claims.

A current completed task with no managed record produces an explicit
`unmanaged-completion` warning. `check --strict-evidence` rejects those cases. It
does not make handwritten notes false, certify their truth, or manufacture a
message. `check --generated` separately verifies the selected-length TODO view.
The `cycles: 0` result field refers to dependency-graph cycles, not journal events;
`journal.managed_records` counts the parsed completion records.

## Exact text and provenance

`journal.parse_journal(text)` returns the unchanged text, task sections and
structured completion records with source offsets. `read_journal(path)` decodes
UTF-8 and reports the byte offset of invalid input. Records expose task ID,
cycle identity when present, digest, exact payload, marker/payload spans,
source line, recorded timestamp, optional Git identity and provenance category.
Missing historical time or Git provenance remains unknown. Older date-only
records retain date precision rather than inventing a time of day.

Fenced Markdown examples are not parsed as real sections or markers. Handwritten
notes, titles, surrounding whitespace and previous record bytes are not rewritten
when a new event is appended. Reserved task sections or managed markers outside
fences are not valid completion-message input.

The payload begins immediately after the opening marker's line ending and ends
immediately before the closing marker. SHA-256 covers those exact UTF-8 bytes.
There is no Unicode, whitespace or newline normalization when validating stored
records. Converting a payload from CRLF to LF is a modification and invalidates
its digest. New message input preserves internal line endings and strips only
terminal CR/LF characters before appending one LF; the stored bytes are hashed.
Hashes detect consistency errors, not malicious edits by someone who can rewrite
both the journal and its state. They are not signatures or proof that tests ran.

## Cycle records and schema 4

Current writers use these marker forms (placeholders below describe fields):

```text
<!-- task-completion: ID cycle=32-lowercase-hex-digits 64-lowercase-hex-digest -->
PAYLOAD
<!-- /task-completion: ID cycle=32-lowercase-hex-digits 64-lowercase-hex-digest -->
```

Each cycle has a random UUID identity independent of its message digest. The
record header gives the recorded UTC timestamp in ISO 8601 seconds and the
captured Git HEAD, or explicitly states that no Git history was available.

The first current-format completion extends task state to schema 4. Its exact
fields are the schema-3 fields (`schema`, `current`, `deferrals`, `selections`,
`removed`, `pending_removal`) plus `completions` and `pending_completion`.
`completions` maps task IDs to nonempty ordered lists of event objects with exactly
`cycle`, `digest`, `recorded_at`, and `head`, plus `acceptance_digest` only for
new scoped acceptance. These correspond one-to-one, in the
same task-relative order, with current-format journal records. Retiring an item
retains its cycle history and never downgrades schema 4.

[Scoped milestone acceptance](MILESTONE-ACCEPTANCE.md) stores its frozen
version-1 scope/evidence snapshot in a `task-acceptance` comment immediately
before the completion payload marker. The ledger's optional digest binds that
snapshot; the payload digest and exact caller message keep their existing rules.
The record exposes `acceptance` and `acceptance_digest`, both absent/null for
older records. New scoped receipts use version 2 and carry the snapshot for
semantic reconstruction through the same evidence-first recovery protocol.
Version-1 receipts remain supported. Historical records are never backfilled.

Old digest-identified records without a cycle field remain recognizable as such,
with no invented identity or silently rewritten journal. They need no cycle-ledger
entry. Deleting an entire old, untracked record cannot be inferred from the
remaining files; keep ordinary backups. Deleting a tracked current-format record
is detected through the ledger. Losing the state ledger does not turn existing
cycle records into handwritten notes: validation reports untracked cycles.

A second `done` invocation on a completed task with the same latest payload is an
idempotent retry. A different message conflicts. An explicitly reopened pending
checkbox starts a new cycle on its next `done`, even with the exact same message
or `--no-message` choice. Public reopening and its affected-gate policy are still
owned by the pending lifecycle sequence; this release does not add a reopen alias
or silently reopen dependent items.

## Durable completion intent

A pending receipt has exactly these fields:

| Field | Meaning |
| --- | --- |
| `schema` | Receipt schema 1. |
| `task`, `event` | One live task and its fixed cycle/digest/time/HEAD. |
| `payload` | The exact new message; not a copy of historical DONE. |
| `before` | SHA-256 identities for TASKS, DONE, TODO, config and policy; absent optional inputs use null. |
| `after` | Intended SHA-256 identities for TASKS and DONE. |
| `state_sha256` | Identity of the prepared schema-4 state with `pending_completion` set to null. |
| `files` | The five configured relative tracker paths. |

The state identity uses UTF-8 JSON with sorted keys, compact separators and
`ensure_ascii=False`; ordinary file identities use exact bytes. This permits
irrelevant state JSON formatting differences, not semantic history/selection
changes. Intent stores only new evidence and identities, not full duplicate
copies of the entire catalogue or journal. Completion and removal receipts cannot
be pending together.

Publication holds the ordinary exclusive writer lock throughout:

1. Publish state containing the validated completion intent, before changing DONE.
2. Append the identified event to DONE.
3. Check the same task in TASKS, changing only its checkbox byte.
4. Publish finalized state with the event in its ledger and no pending receipt.
   Clear the completed active selection, retaining selection history.
5. Regenerate TODO from the resulting snapshot.

Before each replacement the storage layer compares all captured inputs and
validates configured paths. The complete proposed graph, journal and generated
view are validated before publishing the first intent. Per-file writes use a
sibling temporary file, fsync, replacement, and directory fsync.

## Recovery outcomes

Before the first intent replacement, a failed command has committed no completion
request; `sync` does not invent one. Retry `done` to submit it again.

After intent is present, only `sync` or the same `done ID` with an identical
payload may finish it. `sync` does not need the original message file. Normal
readers diagnose pending publication; unrelated edits, additions, removals,
selections and different messages do not finish someone else's request.

Recovery accepts only the receipt's recorded before/after TASKS and DONE
identities, unchanged config/policy/TODO, the same path bindings, and unchanged
pre-operation state semantics. It can reproduce the intended journal from the
stored payload/metadata, and the intended catalogue by checking the named task.
It refuses an after-catalogue with before-evidence, unrecognized editor changes,
tampered receipts or mismatched generations without overwriting those files.
Restore or deliberately reconcile a known generation before retrying.

A second interruption during recovery is handled by the same rules. A failure
after final state replacement but before TODO leaves coherent authoritative data
and a stale derived view, repaired by `sync`; `check --generated` detects it.
Repeating `done` after success likewise repairs the derived view without adding
another cycle. Original event provenance is retained even if Git HEAD moves
before a later retry.

These are local POSIX, cooperating-process guarantees, not universal filesystem
transactions or rollback of arbitrary external edits. Readers share the existing
lock and detect observable races when no lock exists; they never create a lock
or recover pending work merely by inspecting it.


## Explicit correction and retained history

`reopen` records a required rationale and an explicitly approved affected set in
schema-5 lifecycle history, without writing DONE. A new completion gets a new
cycle; old evidence cannot certify a box manually rechecked after explicit reopen.
`restore` preserves original completion cycles when returning an archived identity.
`status ID --history` joins those journal records to removal/correction events
without altering either authority or inventing legacy timestamps. Journal validation
also checks that lifecycle completion positions refer to retained records. See
[LIFECYCLE.md](LIFECYCLE.md) for exact commands and interrupted-correction recovery.
