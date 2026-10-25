# Progress phases (46.04)

A long command can report its progress, so a slow command can be told apart
from a stalled one. Progress is opt-in. Without it, nothing is measured and the
output is unchanged; with it, results, files and errors are still unchanged.

## Asking for progress

- **CLI:** `--progress` on any command writes each event as one compact JSON
  object per line on stderr, flushed at once. stdout is byte-identical with and
  without it.
- **Python API:** `Project.command`, `Project.preview` and `Project.apply`
  accept `progress=callable`. The callable receives each event as a dictionary
  of the same shape. A value that is neither callable nor `None` is refused
  with `invalid_arguments`.

## Events

Each top-level phase reports `started` when it begins and one ending status
when it ends. A phase that runs inside another belongs to the outer one, so
events never overlap and arrive in order.

```json
{"elapsed_seconds":0.009,"event":"progress","phase":"validation","sequence":1,"status":"started"}
{"duration_seconds":0.038,"elapsed_seconds":0.047,"event":"progress","phase":"validation","sequence":2,"status":"finished"}
```

| Field | Meaning |
| --- | --- |
| `event` | Always `progress`. |
| `sequence` | 1, 2, 3, … within one command or API call. |
| `phase` | One of the phases below. |
| `status` | `started`, then `finished`, `failed` or `interrupted`. |
| `elapsed_seconds` | Wall time since the command or call began reporting. |
| `duration_seconds` | On ending events only: the phase's wall time. |

The phases follow the publication boundaries profiled in
[Performance](PERFORMANCE.md):

| Phase | Work |
| --- | --- |
| `validation` | Building and validating a tracker generation (the current one, a proposed one or a recovery receipt), its completed-scope checks and the completion journal. |
| `report` | Building a preview (`--dry-run`) or a bulk proposal. |
| `rendering` | Rendering TODO and the configured views. |
| `publication` | Recording scope history, encoding task state, and writing authoritative files: catalogue, task state, journal and configuration, including an evidence-first receipt. |
| `views` | Writing generated views: TODO and the configured views. |

A phase can occur more than once: for example, `done` validates and publishes
its receipt, then validates and publishes the final generation. Short steps
between phases, such as building a receipt, are not reported separately. On a
copy of Plymux's tracker (1,435 tasks), `done` reported 14 phases over 33 s,
and no gap between them exceeded 2.1 s. Clients should accept new fields and
new phase names.

## Errors and interruption

A failure inside a phase ends it with `failed`. An interruption ends it with
`interrupted`. With `--json`, the usual failure envelope follows the progress
lines on stderr, with the usual exit status (2, or 130 when interrupted). A
failure outside any phase has no ending event of its own. To separate the two on
stderr, read lines that start with `{"` as progress events until the first line
that does not; the pretty-printed envelope starts there.

## Receivers observe only

A receiver may run while the writer lock is held. It must return promptly and
must not call queuetie. An exception it raises is ignored, so a broken receiver,
or a closed stderr, cannot interrupt or change a publication.
