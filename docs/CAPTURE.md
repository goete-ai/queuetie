# Capture and text authoring

## Stable automatic IDs

`queuetie add --title "Capture a task"` allocates a numbered ID and prints it.
The built-in default group is `01`; priority is `100`. Both are configurable in
[project defaults](DEFAULTS.md). Existing identities never change.
The Python operation returns a Tracker snapshot whose `added_task` attribute is
the actual ID assigned by that call (not a persistent state field).

Allocation and insertion use the same exclusive writer lock. Numbers start at
`01` and increase above the largest reserved number, not the first numeric gap.
Live and archived IDs and unfenced retained canonical anchors all reserve numbers.
A descendant such as `01.25.3` reserves top-level number 25 even if `01.25` is not
itself a task. Leading zero variants count numerically for allocation, while
existing raw ID spellings stay intact. Gate IDs are a separate explicitly assigned
namespace; `G01.99` does not consume ordinary task number 99. No numeric-width or
machine-integer limit is imposed on the increasing component. Groups are exactly
two ASCII digits (`00` through `99`); allocation never rolls into another group.

Explicit IDs remain available with `add 04.20 --title ...`. A new automatic call
is always a new request, not a retry of a previous addition. If publication fails,
the error identifies the candidate ID: inspect that ID and run `sync` to repair
TODO before deciding whether another addition is needed. If TASKS was published,
the identity remains reserved. A process killed before producing an error cannot
report its result; inspect `status --all` before repeating it. A number prepared
but never published is not reserved. Losing both the canonical identities and all
archive/anchor records loses that identity evidence; the allocator cannot infer
missing history.

## Three tasks, no metadata bookkeeping

Run these in a fresh ordinary directory, using an installed `queuetie` or the
absolute path to the extracted Bash wrapper. No Git repository, gates, work units,
sequences, or network access are required.

```bash
queuetie init
queuetie add --title "Write a first draft"      # 01.01
queuetie add --title "Review the examples"      # 01.02
queuetie add --title "Publish the instructions" # 01.03
queuetie status --all
queuetie done 01.01 --message "Draft written and proofread."
queuetie check --generated --strict-evidence
```

`add --group 04 --title ...` allocates in group 04, creating its section if needed.
`add --parent 04.20 --title ...` allocates `04.20.01`, then `04.20.02`, etc., above
all reserved children/descendants of that exact parent spelling. The parent must
be a live non-gate task; a completed parent is permitted. Parent/child numbering is
**organization only**, not a dependency or inherited completion. In 0.20.0 this
also persists explicit parent metadata, rather than only allocating the number. Supply
`--requires` or use a sequence when ordering is intended. Completed group gates
still reject additional unfinished work until explicitly reopened.

An explicit ID can be combined with `--parent` without matching its numeric
prefix. `--group` cannot combine with either an explicit ID or `--parent`.
Use `edit ID --parent PARENT` to move an existing subtree or `--clear-parent`
to make its root independent. See [parentage](HIERARCHY.md). Optional groups may receive new tasks without enabling
them for planning or completion. The allocator never changes the optional policy.

`--in-sequence NAME` appends the actual allocated ID in the same publication as
its definition. It does not infer a group from that sequence: choose `--group` or
`--parent` when the configured default group is unsuitable. A sequence may cross
numeric groups only when its existing dependency and optional-policy rules permit
it. Invalid membership/graph choices publish nothing. Named sequence creation still
requires a name; sequences never receive automatically numbered task IDs.

## Pipe descriptions and messages

The **exact string** `-` means standard input for `--description-file` and
`--message-file`, including sequence descriptions:

```bash
printf '%s\n' 'Acceptance criteria in Markdown.' |
  queuetie add --title "Implement the change" --description-file -
printf '%s\n' 'Implemented and checked the regression.' |
  queuetie done 01.01 --message-file -
```

UTF-8 is decoded strictly regardless of the terminal locale, preserving internal
line endings on acquisition. Usual description normalization and completion
payload framing still apply, identically to a real file. Empty description input
is valid (it clears an existing description); an empty or whitespace-only message
fails. `--no-message` remains the explicit completion-omission choice. NUL and
unfenced reserved structure fail under the same validation as inline/file text.

`./-` or an absolute path names a literal dash file. The Python API treats a
`Path` object as a filesystem path, and only the string `'-'` as standard input.
Option-like filenames can be written as `./--notes` or an absolute path.

Input is acquired once, before taking a writer lock. A slow pipe does not block
another writer. After EOF, the operation reloads the current project, verifies
unchanged configuration bindings and that a file input is separate from managed
outputs, then validates and publishes normally. Unavailable, closed, invalid or broken input changes no
managed file; input is not executed. An ordinary stdin edit targets the current
version at publication, like inline editing; it is not a reservation. These
commands never prompt and have only one text input, so there are no competing
stdin consumers. EOF alone does not imply successful completion.

## Explicit editor authoring

Use `--editor` instead of inline text or a text file:

```bash
queuetie edit 01.02 --editor             # edit the existing description
queuetie add --title "New task" --editor # start a blank description
queuetie done 01.02 --editor             # start a blank completion message
queuetie edit --sequence delivery --editor
```

Set `VISUAL` or `EDITOR` to a command first. A nonblank `VISUAL` takes precedence;
otherwise a nonblank `EDITOR` is used. The command is parsed as POSIX quoted
arguments and the private draft filename is appended as **one argument**. It is
not evaluated by a shell: variable expansion, pipelines, redirection, command
substitution, and task-supplied commands are not executed. Quote paths containing
spaces. Use your editor's foreground/wait option when needed: queuetie reads the
file only after that process exits. No editor is chosen or launched implicitly.

The draft directory is private (mode 0700), with an initial UTF-8 file of mode
0600. Existing descriptions seed edits; new descriptions and completion messages
start blank. In particular, old completion evidence is never presented as a new
claim. The editor inherits input and diagnostics; its stdout goes to stderr so
`--json` remains parseable. An explicit GUI or noninteractive editor may run
without a terminal. Editors requiring a terminal must be invoked from one; their
nonzero exit is an error, not permission to publish unchanged text.

There is **no project lock held during editing** and no early ID reservation for
new tasks. After successful exit, the ordinary operation takes the writer lock,
reloads the project, verifies the captured target and configuration/policy, then
validates and publishes. An unrelated edit may proceed and is retained. A target
change still visible at publication rejects the stale draft. Recorded completion/
reopening or removal/restoration cycles are detected even after returning to
identical Markdown. Effective dependency or joint-unit changes are
also detected. Newly allocated IDs are chosen from the latest locked snapshot.
Existing dependency and gate checks still apply; `--editor` bypasses none of them.

A successful unchanged description edit is a no-op for the canonical definition;
other explicitly supplied fields may still change, and a stale generated view can
be refreshed. Empty descriptions are valid. Empty completion messages, invalid
UTF-8/NUL, unfenced reserved structure, removed drafts, symlinks, and nonregular
files are rejected. Atomic editor saves to a new regular inode are supported.

After successful publication, the private draft is deleted. A cleanup failure
warns on stderr without falsely reporting that the published update failed.
On editor failure,
cancellation, invalid text, a concurrent-edit conflict, or publication error, its
private directory is retained and the error names the draft path. Review it and
apply it explicitly with `--description-file PATH` or `--message-file PATH`, then
remove the directory when no longer needed. A failed editor process never
triggers core publication. A publication failure can be partial: inspect the
reported task and run `sync` before retrying; completion recovery does not need
the editor to run again. A force-killed process may leave an unreported private
temporary directory. These are ordinary local files, not cloud recovery storage.

Optimistic validation compares observable definition/relationship and recorded
lifecycle state, not a universal edit log. Ordinary field edits that
return all observable fields to identical values without recorded lifecycle events
are not detectable, whether made through the CLI or an external editor.
The selected editor is trusted software, not a sandbox; it can independently edit
files outside its supplied draft. Queuetie never executes task descriptions.


Progress observations use the same authoring boundaries: `note ID --message-file -`
reads UTF-8 stdin before the writer lock; `note ID --editor` starts a blank private
draft with ordinary target-revision validation and recovery paths. A concurrent
note alone does not change the addressed definition or lifecycle. See
[progress notes](NOTES.md).
