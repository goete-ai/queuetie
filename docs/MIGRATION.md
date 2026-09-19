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
become `queuetie complete ID --evidence-file PATH` or
`queuetie done ID --message-file PATH`. The executable/module import location
changes; this release does not install a global module called `task_tracker` or
silently replace the parent project's `scripts/tasks.py`.

The source fixtures link to many parent-project documents that were not supplied.
Those links remain untouched; the bundle is not a copy of the whole Plymux project.
Custom path configuration changes new generated links, not historical handwritten
links or prose commands in an adopted catalogue.

The standalone product no longer refuses merely because `.codette_checkpoint.json`
exists. It ignores that foreign file and never adopts its current task, deletes
it, or rewrites it. Keep any external runner integration explicit.
