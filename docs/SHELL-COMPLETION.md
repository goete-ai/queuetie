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

## Native model commands (16.05)

Provider-valued completion uses metadata-only discovery, never plugin imports,
entry-point loading, provider APIs, trust-store reads/writes or artifact review.
It suggests sorted names (including disabled/untrusted/conflicting registrations)
for model/authoring/filter/provider-administration arguments, and exact candidate
IDs when a provider is specified. Status filters also suggest stored live/archived
provider names and avoid repeats. These are not availability/approval claims.

Native discovery configuration and switches apply; repeated directories before
and after a nested action accumulate. Standalone model describe completion has
no implicit project; only --root supplies one. Unknown/malformed metadata never
becomes shell syntax. Static actions/flags/choices, help and version remain
discovery-free. The Bash asset also completes --spec-file paths, preserving
spaces and equals forms. Set QUEUETIE_COMPLETION_PYTHON to the command's existing
interpreter to inspect the same installed entry points; no environment is built.
See [model presentation](MODEL-PRESENTATION.md) for examples and boundaries.

Interactive Tab completion reconstructs literal arguments from `COMP_LINE` and
its byte cursor, because Readline splits `=` and `:` in `COMP_WORDS`. It handles
quoted roots, escaped filename spaces and candidate IDs without duplicate prefixes
or changing global word breaks. No eval or variable/command/glob expansion is
performed; unsupported shell contexts yield no suggestions. Actual Tab-key tests
use interactive Bash, alongside direct asset tests across installation modes.

## Public moves (25.05)

`move` completes canonical task IDs and exact aliases in ordered operand lists,
existing destination names, and explicit original `ID=sequence:index` / `ID=none`
source assertions. Already named canonical targets/sources are not suggested
again. Named gate/reopen/selection/hold suggestions are advisory, never automatic
consent. Opaque review tokens, indices and rationale text are not invented.
`--request-file` uses literal filename completion, including spaces and the
equals form; its contents are not opened. File and inline modes suppress
incompatible suggestions. Static flags and help remain project/provider-free;
dynamic native-identity lookup is read-only and cannot initialize, recover or
create a missing lock. See [the public command contract](SEQUENCE-MOVE-CLI.md).

## Explicit rejection (27.01)

`add --disposition` and `disposition --to` include `rejected` in parser-declared
choice order. A rejected destination offers live planned/unplanned targets and
rejected targets for exact repeats/amendments, never approval of effects. Public
planned/unplanned destinations still exclude rejected sources. Rejection offers
no placement. `--reason-editor` is offered only as an exclusive rejected-reason
source; sequences, previews, other reason sources and simultaneous description
editors suppress it. These static choices do not load a project or a provider;
dynamic identity suggestions remain read-only, advisory, and never implicit
reconciliation. See [rejection authoring](REJECTED-AUTHORING.md).
