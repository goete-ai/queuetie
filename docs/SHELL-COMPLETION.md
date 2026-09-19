# Optional Bash completion

The first supported completion asset is **Bash**, keeping this feature small.
Zsh and Fish assets are not shipped. Bash 3.2-compatible syntax is used; this
release executes the asset with Bash 5.2 on Linux. macOS/Bash 3.2 execution is
still part of the outstanding supported-platform verification.

From a source distribution, source the asset **in place**:

```bash
source /absolute/path/to/queuetie/src/queuetie/shell/queuetie.bash
```

For an installed Python package, use that installation's Python:

```bash
source "$(python3 -c 'from importlib.resources import files; print(files("queuetie").joinpath("shell/queuetie.bash"))')"
```

Add the same line to your Bash startup file for persistence. The asset locates
its adjacent packaged Python helper; do not copy only the Bash file elsewhere.
It registers completion for `queuetie` and `./queuetie`. For another explicit
executable path, register it with `complete -o filenames -F _queuetie_complete
/absolute/path/to/queuetie` (quote a path containing spaces).

The optional `QUEUETIE_COMPLETION_PYTHON` variable selects an **existing Python
executable path**, not a shell command string. It must meet queuetie's Python
3.11+ requirement. The default is `python3`. Completion does not call the Bash
launcher, create a venv, install anything, initialize a project, or repair files.
It runs the helper in isolated, no-bytecode mode; ambient PYTHONPATH and current
project Python files cannot shadow its imports. Missing Python or invalid data
produces no identity suggestions, rather than a visible error or mutation.

The helper derives canonical verbs, flags and fixed choices from the actual
argument parser, then reads a coherent project snapshot only for dynamic
identities. Completion observes `--root` on either side of the verb, task versus
sequence selection and optional-group selection. It offers lifecycle-appropriate
IDs, sequence names, known groups, dependency/gate references and affected
`--also` decisions. It never prints or evaluates task titles/descriptions.
`add` does not suggest existing IDs as new identities. Unknown or corrupt
projects may still complete static verbs/options without reading their files.

File/directory options use Bash filename completion and preserve space-containing
candidates as array elements. Proposed choices are advisory: a later command
still validates actual dependencies, sequence ordering and current state.
Completion is not an authorization or reservation mechanism.

Remove the shell registration without touching any tracker data:

```bash
complete -r queuetie ./queuetie
unset -f _queuetie_complete
unset _queuetie_completion_helper
```

Existing label names from live and archived definitions are suggested for
`add/edit --labels` and `status --label`; completion neither registers new names
nor changes labels. Task-label flags are not offered for sequence containers.
