# Installation and project files

Use the [project introduction](../README.md) for a short first run and the
[command guide](USAGE.md) for everyday operations. All source-wrapper examples
below run from the queuetie checkout, with `--root` selecting the target project.

## Runtime and installation

The intended runtime contract is **Python 3.11 or later**, Bash, and a local POSIX
filesystem on Linux or macOS; see the [executed-versus-target platform
matrix](PLATFORMS.md) before relying on an unverified row.
There are **no third-party runtime dependencies**; behavior tests use the standard library. Git is optional for
ordinary task operations; commit-based deferrals need an existing Git history.

Unpack the source bundle and invoke the executable `queuetie` Bash wrapper:

```bash
# From the unpacked queuetie source directory:
./queuetie --root /path/to/my-project init
./queuetie --root /path/to/my-project add \
  --title "Ship the first useful feature" \
  --description $'- Implement the behavior.\n- Add focused regression tests.'
./queuetie --root /path/to/my-project status 01.01
./queuetie --root /path/to/my-project edit 01.01 \
  --title "Ship and document the first useful feature" --priority 10
./queuetie --root /path/to/my-project done 01.01 \
  --message "Implemented the feature; the focused regression tests pass."
```

For a multiline description, use a UTF-8 Markdown file and
`--description-file criteria.md`, `--description-file -` for stdin, explicit
`--editor` using VISUAL/EDITOR, or Bash's `$'first line\nsecond line'` syntax.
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
[the format and scheduling rules](FORMAT.md) and
[adopting the supplied Plymux files](EXISTING-PROJECTS.md).

Commit TASKS, DONE, the configuration/policy, and state when you want to share
selection/deferral history. TODO can be committed as a convenient derived snapshot.
Ignore `.task-state.lock`, the wrapper's `.*.queuetie-venv.lock`, virtual environments,
and Python/build caches. Foreign runner checkpoint files are ignored and never
adopted, removed, or modified.

For project defaults and optional generated reading views, see [defaults](DEFAULTS.md)
and [native workflows](NATIVE-WORKFLOW.md). Provider settings and trust are covered
in [configuration](CONFIG.md).
