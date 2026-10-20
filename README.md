<p align="center">
  <img src="docs/assets/queuetie.png" alt="queuetie icon" width="128" height="128">
</p>

# queuetie

A local task tracker for people, scripts, and LLM agents. Keep task definitions,
a work queue, and completion history in files you can read, review, and commit.

Queuetie turns a Markdown catalogue into an ordered plan, explains dependencies,
and records what was done and how it was verified. You or an external agent do
the work; queuetie manages its definition, selection, and history.

- **Capture and organize:** automatic stable IDs, Markdown descriptions, labels,
  parent relationships, dependencies, and named ordered sequences.
- **Choose work deliberately:** advisory forecasts, strict next-task selection,
  explicit acceptance gates, and deferrals for work that needs to wait.
- **Keep a useful record:** progress notes, completion messages, explicit
  reopening, retirement/restoration, and recovery of interrupted writes.
- **Coordinate agents:** cooperative [claims and expiring leases](docs/CLAIMS.md)
  record claimants and preserve handoff history on a local backlog.
- **Integrate through the CLI:** structured JSON, file/stdin input, and previews
  for supported changes. Git is optional for ordinary operations.

## Quick start

Requires **Python 3.11+**, Bash for the source launcher, and a local POSIX
filesystem. Linux and macOS are the target platforms; see [recorded platform
coverage](docs/PLATFORMS.md) for the tested environments and outstanding acceptance.
There are no third-party runtime dependencies.

From this source checkout, run the following to try a complete workflow in a
fresh temporary directory:

```bash
project="$(mktemp -d)"
./queuetie --root "$project" init
./queuetie --root "$project" add --title "Try queuetie"
./queuetie --root "$project" plan
./queuetie --root "$project" status 01.01
./queuetie --root "$project" select 01.01
./queuetie --root "$project" done 01.01 \
  --message "Ran the introductory workflow in a disposable tracker."
./queuetie --root "$project" check --generated
```

The launcher creates and reuses a `.venv` beside the source; the shipped runtime
needs no network access to bootstrap. Use `--root /path/to/your-project` for your
own tracker. After package installation, the command is `queuetie` (or
`python -m queuetie`). See [installation and project setup](docs/INSTALLATION.md)
for package installation, interpreter selection, and configurable file paths.

## How the files fit together

| Default file | Role |
| --- | --- |
| `TASKS.md` | Authoritative task definitions, completion checkboxes, and sequence order. |
| `TODO.md` | Generated pending-work forecast; regenerate it with `sync`. |
| `DONE.md` | Completion journal with retained messages and prior evidence. |
| `task-state.json` | Selection, waits, notes, planning decisions, lifecycle history, and recovery receipts. |
| `queuetie.toml` | Project file locations, defaults, and optional settings. |
| `task-policy.json` | Optional policy declaring groups excluded from ordinary delivery. |

Use the CLI for task and lifecycle changes so the catalogue, state, and journal
stay consistent. `done` records completion; `remove` retires an item. `reopen` and
`restore` preserve its identity and history. Generated views are disposable;
retained history is not. The [format](docs/FORMAT.md) and
[command guide](docs/USAGE.md) explain the full contracts.

## For scripts and LLM agents

- Pass `--root PATH` explicitly and use `--json` for structured results. The
  [CLI contract](docs/CLI-CONTRACT.md) defines envelopes, errors, and exit codes.
- Inspect `status ID --context` before working. `next --id` is the strict
  automation selector and stops at a blocked or deferred boundary; `plan` is an
  advisory forecast. See [native automation](docs/NATIVE-WORKFLOW.md).
- Use `--dry-run` where supported to inspect a proposed change. Application
  revalidates current inputs; a preview does not reserve them.
- Supply actual outcomes and verification in `done --message` or
  `--message-file`. Queuetie records that evidence; it does not run tests or
  certify the work. Use `note` for progress that is not completion.
- Use `check --generated` to validate a tracker and its generated views. Use
  `sync` for regeneration and supported interrupted-write recovery; inspect
  conflicts before retrying.

Tasks can also carry an optional exact model request. Bundled **Codex, Claude,
Grok, Kimi, and DeepSeek** providers validate and interpret specifications locally
without credentials or network access. This does not execute a model. Ordinary
raw tracking remains independent of provider execution. Start with the
[native-model guide](docs/NATIVE-MODELS.md) and [provider configuration](docs/CONFIG.md).

## Read next

| Goal | Start here |
| --- | --- |
| Find a guide by topic | [Documentation index](docs/README.md) |
| Learn commands and workflows | [Command guide](docs/USAGE.md), [executable examples](docs/PRODUCT.md#executable-newcomer-workflow) |
| Understand implementation and durability | [Architecture](docs/ARCHITECTURE.md), [file format](docs/FORMAT.md) |
| Connect delivery boundaries | [Typed entity prerequisites](docs/ENTITY-PREREQUISITES.md) |
| Migrate delivery scopes and verify release workflows | [Source and installed milestone workflow](docs/MILESTONE-WORKFLOWS.md) |
| Use Python queries and native operations | [Supported Python API](docs/PYTHON-API.md) |
| Run a complete bulk/delivery script from source or an installed package | [Python workflows](docs/PYTHON-WORKFLOWS.md) |
| Review supported API and bulk acceptance evidence | [Group 28 review](docs/PYTHON-API-ACCEPTANCE.md) |
| Review heterogeneous catalogue changes | [Read-only combined proposals](docs/BULK-PREVIEWS.md) |
| Apply reviewed heterogeneous changes and recover publication | [Bulk publication](docs/BULK-PUBLICATION.md) |
| Review the planned heterogeneous bulk API | [API and proposal contract](docs/PYTHON-API-CONTRACT.md) |
| Develop or verify queuetie | [Contributor workflow](docs/BACKLOG.md), [testing](docs/TESTING.md), [releasing](docs/RELEASING.md) |
| Trace capabilities to tests and evidence | [Product coverage](docs/PRODUCT.md), [model coverage](docs/MODEL-COVERAGE.md), [release matrix](docs/MODEL-RELEASE-MATRIX.md) |
| Read release and implementation history | [Changelog](CHANGELOG.md), [development notes](docs/DEVELOPMENT-NOTES.md) |

The repository tracks its own work in [TASKS.md](TASKS.md), [TODO.md](TODO.md),
and [DONE.md](DONE.md). Runtime code is in [`src/queuetie/`](src/queuetie/),
regressions in [`tests/`](tests/), and developer tooling in [`scripts/`](scripts/).

Version **0.21.0** is the native model/provider feature release, built and
verified as exact artifacts by task 23.04; see the
[release summary](docs/RELEASE-0.21.0.md). Subsequent work retains its own
completion evidence in the live catalogue. The current
[platform record](docs/PLATFORMS.md#current-campaign-evidence-0701) and
[small-product acceptance record](verification/task-G07.1/README.md) distinguish
executed checks from untested combinations; the live catalogue owns gate status. No license
has been selected. See [source provenance](docs/PROVENANCE.md).

The [integrated native-model acceptance guide](docs/MODEL-INTEGRATION-ACCEPTANCE.md)
provides the focused five-provider verification command and its evidence boundaries.
