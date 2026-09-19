# queuetie

A small, local task tracker built around files you can read, review, and commit.
`TASKS.md` is the authoritative catalogue. `TODO.md` is a generated pending-work
view. `DONE.md` is a completion journal whose existing notes are preserved.

## Quick start

Requires **Python 3.11 or later**, Bash, and a POSIX filesystem (Linux or macOS).
There are **no third-party runtime dependencies**; behavior tests use the standard library. Git is optional for
ordinary task operations; commit-based deferrals need an existing Git history.

Unpack the source bundle and invoke the executable `queuetie` Bash wrapper:

```bash
# From the unpacked queuetie source directory:
./queuetie --root /path/to/my-project init
./queuetie --root /path/to/my-project add 01.01 \
  --title "Ship the first useful feature" \
  --description $'- Implement the behavior.\n- Add focused regression tests.'
./queuetie --root /path/to/my-project status 01.01
./queuetie --root /path/to/my-project edit 01.01 \
  --title "Ship and document the first useful feature" --priority 10
./queuetie --root /path/to/my-project done 01.01 \
  --message "Implemented the feature; the focused regression tests pass."
```

For a multiline description, use a UTF-8 Markdown file and
`--description-file criteria.md`, or Bash's `$'first line\nsecond line'` syntax.
Ordinary double-quoted arguments do not interpret `\n` as a newline.

The wrapper creates `.venv` beside the source, serializes simultaneous bootstrap
attempts, and reuses the environment on subsequent runs. It runs the local
`src/queuetie` package without changing the caller's directory. Bootstrap ignores
ambient Python import paths; the package invocation does not prepend the target
project directory to Python's import path. With the shipped
empty `requirements.txt`, bootstrap requires **no network access**. If runtime
requirements are added later, it installs them only when the bootstrap inputs
change; installation failures stop the command. It never upgrades pip implicitly.

`QUEUETIE_PYTHON=/path/to/python3.13` chooses the bootstrap interpreter.
`QUEUETIE_VENV=/path/to/a/venv` chooses the environment directory. A symlink to the
wrapper is supported, including paths containing spaces. Recreate a venv or choose
a fresh `QUEUETIE_VENV` after moving a checkout/environment or changing interpreters;
Python environments themselves are not promised to be relocatable.

For normal package installation instead of the source wrapper:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install /path/to/queuetie
queuetie --help
# Equivalent once installed:
python -m queuetie --help
```

Package building uses setuptools, declared in `pyproject.toml`; installation may
need to obtain that build dependency. The source wrapper does not need it.
No PyPI publication is implied by this source release.

## Main verbs

| Verb | Meaning |
| --- | --- |
| `init` | Create missing files, or adopt a valid existing catalogue and state without resetting them. Regenerate TODO. |
| `add ID --title TEXT` | Add a new pending task, with optional description and scheduling metadata. |
| `status [ID]` | Show an item's state, priority, dependencies, deferrals, and description; omit ID for a summary. |
| `edit ID ...` | Change selected title, description, priority, prerequisites, ordering, or joint-work-unit fields. |
| `done ID -m TEXT` | Record a completion message, mark the canonical checkbox, and refresh TODO/state. |
| `show ID` | Show the complete definition and working context, including joint-unit members and links. |
| `plan`, `next`, `ready`, `why ID` | Inspect advisory scheduling and explain eligibility. |
| `select ID`, `clear-current` | Record or clear active work without changing completion status. |
| `defer ID --reason TEXT`, `undefer ID` | Maintain explicit, commit-expiring deferrals. |
| `render`, `sync`, `check` | Regenerate TODO, reconcile state after manual changes, or validate inputs. |
| `compare PATH` | Read-only comparison with another canonical catalogue. |

`update` and `mutate` are aliases for `edit`. `complete` is an alias for `done`;
its old `--evidence-file` spelling remains accepted. `list` retains the legacy
meaning of `plan`, not an unfiltered full catalogue dump.

Every verb accepts `--json`, `--root PATH`, and `--include-optional`.
`--root`, `--json`, and `--include-optional` also work before the verb.
Without `--root`, commands discover the closest enclosing `queuetie.toml` or
legacy `TASKS.md`, stopping at a Git boundary. **`init` defaults to the current
directory**, rather than unexpectedly initializing an enclosing project.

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
with new tasks defaulting to 100. Unspecified fields are retained. A task's ID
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
message files are errors. `--no-message` (alias `--allow-empty-message`) records an
explicit **“No completion message supplied”** entry, not invented verification.

DONE is written **before** the canonical checkbox. Repeating the same completion
message is idempotent, including after interrupted publication. A different
message on an already-completed item is rejected; existing handwritten evidence
is never overwritten. Completion requires actual prerequisites even with
`--no-message` or `--include-optional`. Queuetie records what the caller says;
it does **not** run tests or certify the implementation automatically.

`sync` does not invent DONE messages for manually checked items. To record normal
completion use `done`, rather than manually checking a box. There is no dedicated
reopen verb in this first release: a deliberate manual reopen must preserve DONE,
reopen affected completed gates as necessary, and be followed by `sync`. Use a
new message for the new completion; reusing an earlier message is treated as a
retry of that earlier record.

## Files and configuration

`init` creates `queuetie.toml` with configurable root-relative file locations:

```toml
schema = 1

[files]
tasks = "TASKS.md"
todo = "TODO.md"
done = "DONE.md"
state = "task-state.json"
policy = "task-policy.json"
```

For example:

```bash
queuetie init --tasks-file planning/WORK.md \
  --todo-file planning/TODO.md --done-file history/DONE.md \
  --state-file .queuetie/state.json --policy-file .queuetie/policy.json
```

All generated cross-file links are relative to their containing file; spaces and
other URL characters are encoded. Existing handwritten links are not rewritten.
Paths cannot escape the project, alias each other, overlap as file/directory
names, use `.git`, or traverse symlinks. This deliberately favors safe ordinary
files over flexible symlink layouts. Managed files must not be used as completion
or description input files, including through hard links.

`init` retains existing valid TASKS, state, and DONE bytes; it regenerates TODO.
It refuses to initialize an empty replacement catalogue over an orphan state or
existing TODO. Repeated initialization is byte/mtime idempotent when the derived
view and inputs have not changed. Initialization creates no fake starter task,
no Git repository, and no commit. Change configured filenames deliberately in
`queuetie.toml` and relocate the files together; rerunning `init` with different
paths does not silently relocate or reset an existing project.

Optional-group policy is absent by default (all groups participate). Declare it
explicitly with `init --optional-group 13`, repeating the flag for multiple groups.
This creates a schema-1 policy file only when requested. See
[the format and scheduling rules](docs/FORMAT.md) and
[adopting the supplied Plymux files](docs/MIGRATION.md).

Commit TASKS, DONE, the configuration/policy, and state when you want to share
selection/deferral history. TODO can be committed as a convenient derived snapshot.
Ignore `.task-state.lock`, the wrapper's `.*.queuetie-venv.lock`, virtual environments,
and Python/build caches. Foreign runner checkpoint files are ignored and never
adopted, removed, or modified.

## Validation and tests

```bash
python3 scripts/test.py                   # Run the bundled suite.
queuetie check                           # Validate canonical files and dependencies.
queuetie check --generated               # Also verify the default 10-unit TODO view.
queuetie render --next 20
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
recommendation. A deferred fallback from `next` still exits 0 with a warning on
stderr; callers must inspect its eligibility before selection.

See [architecture and durability](docs/ARCHITECTURE.md) for ownership and recovery
limits, and [test results](docs/TESTING.md) for the release verification record.

## Project status and provenance

This is the first standalone refactoring, version **0.1.0**, derived from the
user-supplied Projector/Plymux tracker. See [provenance](docs/PROVENANCE.md).
No license has been selected or added; the project owner has not supplied one.
The package is not represented as licensed open-source software.
