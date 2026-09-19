# Completed work

<a id="todo-00-01"></a>
## 00.01 — Add explicit named sequences to the existing command vocabulary

### Completion recorded 2026-09-16

Canonical task: [00.01](TASKS.md#todo-00-01). Recorded without Git history.

<!-- task-completion: 00.01 472d8c58d37e28f7f8ea120802f0a98602f12b0e59285c776de2336fe4e18641 -->
Implemented named sequences in src/queuetie/sequences.py and sequence_ops.py, using the existing add/edit/remove/status verbs and writer/publication protocol. Added atomic task append, graph-enforced ordering, membership/completed-prefix validation, guarded removal, read-only sequence status and generated sequence views. No command aliases or new runtime dependencies were introduced.

Verification: the pre-backlog full run passed all 183 tests, including 24 sequence cases, inherited workflow/removal regressions, real Bash/venv bootstrap and isolated sdist/wheel installation. There were no failures, errors or skips. See [the executed suite log](verification/pre-backlog-suite.log) and [the sequence contract](docs/SEQUENCES.md). Runtime: Python 3.13.5 on Linux x86-64; macOS/minimum-Python execution is not claimed.

This completes only the sequence prerequisite. Journal/cycle/recovery, lifecycle and usability recommendations remain pending in their own groups.
<!-- /task-completion: 00.01 472d8c58d37e28f7f8ea120802f0a98602f12b0e59285c776de2336fe4e18641 -->

<a id="todo-00-02"></a>
## 00.02 — Initialize and verify queuetie’s own detailed backlog through its CLI

### Completion recorded 2026-09-16

Canonical task: [00.02](TASKS.md#todo-00-02). Recorded without Git history.

<!-- task-completion: 00.02 05d6bb4e04a2db9cfa6382c4079d8110f6fd94a2a8004c90d972869d09078f10 -->
Initialized this source folder and created nine sequences and all 38 detailed items with 51 public CLI invocations. TASKS, TODO, DONE, configuration, state and optional-group policy were created or modified only by queuetie commands. The frozen seed records full descriptions, actual prerequisites, sequence membership and a feature-coverage map; subsequent edits belong in the live catalogue.

Verification: all three backlog regressions passed, including a fresh subprocess/CLI reconstruction, exact description/dependency/membership checks, default exclusion of four optional Group 90 items, and refusal to overwrite initialized or orphaned data. See [backlog test results](verification/backlog-tests.log), [actual creation commands](verification/backlog-commands.jsonl), and [contributor workflow](docs/BACKLOG.md). The live source catalogue also passed check --generated with no active selection.

No future feature was marked complete. Completion here records only delivered sequence support and self-tracking; required Groups 01-07 and optional Group 90 remain pending. The complete distribution receives a separate full-suite and fresh-extraction verification.
<!-- /task-completion: 00.02 05d6bb4e04a2db9cfa6382c4079d8110f6fd94a2a8004c90d972869d09078f10 -->

