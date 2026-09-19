# Adopting the supplied Plymux tracker files

The four supplied data files are retained byte-for-byte under
`tests/fixtures/plymux/`. They are test data, not queuetie's own backlog. No Plymux
application implementation or verification claim is made by this extraction.
All compatibility tests mutate temporary copies only.

In the actual Plymux working directory, with the existing files named `TASKS.md`,
`TODO.md`, `DONE.md`, and `task-state.json`:

```bash
/path/to/queuetie/queuetie --root "$PWD" init --optional-group 13
/path/to/queuetie/queuetie --root "$PWD" status 06.99
/path/to/queuetie/queuetie --root "$PWD" plan
/path/to/queuetie/queuetie --root "$PWD" check --generated
```

Or try a disposable copy of the fixtures first:

```bash
mkdir /tmp/queuetie-plymux-demo
cp /path/to/queuetie/tests/fixtures/plymux/* /tmp/queuetie-plymux-demo/
/path/to/queuetie/queuetie --root /tmp/queuetie-plymux-demo init --optional-group 13
```

Initialization validates the full catalogue and state, retains their exact bytes,
retains the entire handwritten DONE journal, writes the new configuration, and
regenerates TODO with queuetie commands. It preserves the active `06.99` selection
and the historical selections. No source Git history is necessary to inspect
these records, and no fabricated history or commits are added.

The supplied catalogue contains **391 tasks: 174 completed and 217 pending**.
The supplied TODO calls six pending Group 13 tasks optional and reports **211
required pending**. There is no supplied policy file. Queuetie does not infer
policy from those prose labels: without the explicit `--optional-group 13`, all
217 pending tasks participate. With that flag, initialization creates
`task-policy.json` declaring Group 13 optional, reproducing the 211-required /
6-excluded split. Nothing else in the catalogue or journal is altered to reconcile
that distinction.

Old invocations such as `python3 scripts/tasks.py complete ID --evidence-file PATH`
become `queuetie done ID --message-file PATH`. The executable/module import location
changes; this release does not install a global module called `task_tracker` or
silently replace the parent project's `scripts/tasks.py`.

The source fixtures link to many parent-project documents that were not supplied.
Those links remain untouched; the bundle is not a copy of the whole Plymux project.
Custom path configuration changes new generated links, not historical handwritten
links or prose commands in an adopted catalogue.

The standalone product no longer refuses merely because `.codette_checkpoint.json`
exists. It ignores that foreign file and never adopts its current task, deletes
it, or rewrites it. Keep any external runner integration explicit.


## Upgrading from 0.1.0

Version 0.2.0 deliberately removes command aliases and consolidates overlapping
inspection/regeneration operations. Existing automation must update its invocations:

| Retired spelling | Canonical replacement |
| --- | --- |
| `update ID ...`, `mutate ID ...` | `edit ID ...` |
| `complete ID ...` | `done ID ...` |
| `list ...` | `plan ...` (it previously meant a forecast, not a catalogue listing) |
| `next` | `plan --id` |
| `ready` | `plan --ready` |
| `why ID` | `status ID` |
| `show ID` | `status ID --context` |
| `render --next N` | `sync --next N` |
| `clear-current` | `select --clear` |
| `sync` used to create missing state | `init` |

Only `init` initializes missing tracker files. Existing initialized projects need
no mandatory rewrite: ordinary use retains schema-2 state. The first removal
upgrades that state to schema 3, preserving selections and introducing `removed`
and `pending_removal` fields. **Do not use 0.1.0 to mutate a schema-3 project.**
It does not understand retired identities or recovery receipts. Upgrade the
project's scripts/runner along with the CLI; do not downgrade by dropping fields.

The canonical option spellings are now `--message-file`, `--no-message`, and
`--tasks-file` / `--todo-file` / `--done-file` / `--state-file` / `--policy-file`.
Replace `--evidence-file`, `--allow-empty-message`, and the shorter init option
aliases. The conventional short `-m` for `--message` is retained.

`plan --id --json` retains the former one-unit plan shape, and
`status ID --context --json` retains the live-item working-context shape.
`status ID --json` includes the former prerequisite explanation plus richer
status/description fields. Removed-item status has its own historical-record
shape; it does not pretend that the item is still pending or done in TASKS.
`status --json` now includes a separate `removed` count; pending and done counts
include only live catalogue items. Exit codes remain unchanged.

The library's low-level planner helpers and state-mutation operation names are
implementation interfaces, not additional CLI verbs. No compatibility command is
silently dispatched. Historical commands inside the unmodified Plymux fixtures
remain historical text, not an advertisement of current queuetie syntax.
