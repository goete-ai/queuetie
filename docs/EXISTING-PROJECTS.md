# Adopting the supplied Plymux tracker files

The four supplied data files are retained byte-for-byte under
`tests/fixtures/plymux/`. They are test data, not queuetie's own backlog. No Plymux
application implementation or verification claim is made by this extraction.
All fixture tests modify temporary copies only.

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

The source fixtures link to many parent-project documents that were not supplied.
Those links remain untouched; the bundle is not a copy of the whole Plymux project.
Custom path configuration changes new generated links, not historical handwritten
links or prose commands in an adopted catalogue.

The standalone product no longer refuses merely because `.codette_checkpoint.json`
exists. It ignores that foreign file and never adopts its current task, deletes
it, or rewrites it. Keep any external runner integration explicit.

Historical invocations in these unchanged fixtures are inert source data, not
current usage instructions. Queuetie never rewrites or executes commands embedded
in task definitions or completion notes. Use the command reference in the README.


Normal checks now validate DONE and report imported/manual completed checkboxes
without managed evidence as warnings. Use `check --strict-evidence` only when
managed evidence is required for every current completed item. This option does
not reinterpret handwritten notes as a verified machine record. Existing
pre-cycle records remain readable and unchanged; new completions use explicit
schema-4 cycles. Keep the state ledger together with its journal, and use 0.5.0
or later after recording new cycles. See [JOURNAL.md](JOURNAL.md).
