# queuetie 0.21.0 release summary

Version 0.21.0 is the native model-override and provider-plugin feature release.
This page records what was delivered, the exact artifacts that were tested, the
provider and configuration revisions they contain, and what was not verified.
Live task status stays in the tracker ([TASKS.md](../TASKS.md), [DONE.md](../DONE.md));
this page is a release record, not a completion ledger.

## What 0.21.0 adds

- **Native per-task model overrides**: an optional exact provider/specification
  pair on tasks, with authoring, lifecycle, raw inspection and unit delegation
  that never reinterprets stored requests ([NATIVE-MODELS.md](NATIVE-MODELS.md),
  [MODEL-OVERRIDES.md](MODEL-OVERRIDES.md)).
- **A public provider SDK and runtime**: strict results, bounded workers with
  deadlines, output limits, cancellation and process-group cleanup, exact
  request resolution with host provenance, and bounded invocation reuse
  ([PROVIDER-API.md](PROVIDER-API.md)).
- **Provider discovery, trust and configuration**: the installation root, user
  and project provider files, active-interpreter entry points, explicit bindings,
  user-local artifact approval and directory policies, and layered provider
  settings ([PROVIDER-DISCOVERY.md](PROVIDER-DISCOVERY.md),
  [PROVIDER-TRUST.md](PROVIDER-TRUST.md), [CONFIG.md](CONFIG.md)).
- **Model CLI commands**: validation policies, raw and resolved inspection, model
  checks, provider administration and safe publication.
- **Five bundled offline providers**: Codex, Claude, Grok, Kimi and DeepSeek,
  each with its own frozen grammar, closed description schema and dated
  capability knowledge.
- The planning, sequence-move, unplanned/rejected-item and testing work recorded
  in the [changelog](../CHANGELOG.md) since 0.20.1.

## Tested artifacts

Built and verified on 2026-10-18 by task 23.04 on macOS 26.6.2 arm64 with
CPython 3.14.5, as a non-root user (uid 501), under `umask 022`, with Bash
3.2.57 and setuptools 84.0.0 / wheel 0.48.0. The artifacts were built locally
and have not been published.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `queuetie-0.21.0-source.zip` | 67,970,519 | `7b62d5d71f97b75c7df334298bace895306b7771f6d5301322e2451f97abf2c7` |
| `queuetie-0.21.0.tar.gz` | 5,150,241 | `9ce7e909c229a4ff74c424c44a5a8d728b64b2e9792ad0fcda30dc115068a00b` |
| `queuetie-0.21.0-py3-none-any.whl` | 384,581 | `c9571ca73aeea4b495423e56aefd714fe644d263173f0fa047c37fffa41c5dfa` |

- `scripts/build_bundle.py` built the ZIP from 20,034 input files (exit 0).
- `scripts/verify_bundle.py` verified the exact ZIP (exit 0, `status: passed`):
  every file hash and mode, a fresh extraction, the wrapper bootstrap and reuse,
  the self-tracker check, the all-verb walkthrough and the **complete extracted
  suite: 4,341 of 4,341 tests passed** (no failures, errors or skips) in
  6,249 seconds. Source inputs were unchanged during the run.
- The sdist was built from a copy of the sources and the wheel from the
  unpacked sdist. The wheel's 127 application files and 132 RECORD entries match
  the source exactly, and it installs offline into a fresh environment
  reporting `queuetie 0.21.0`.

The committed source differs from the tested ZIP only in the tracker files
updated when completion was recorded (`TASKS.md`, `DONE.md`, `TODO.md`,
`task-state.json`), as [RELEASING.md](RELEASING.md#recording-actual-progress)
expects; the tested runtime is unchanged. The ZIP also contains the agent
guidance sections of [BACKLOG.md](BACKLOG.md) as they stood when it was built.

## Provider and configuration revisions

Every bundled provider reports plugin version 1.0.0 and provider API 1.

| Provider | Description schema | Capability revision | Portable artifact SHA-256 | Configuration cases |
| --- | --- | --- | --- | ---: |
| Codex | `queuetie.codex.model.v1` | `codex-capabilities-2026-10-17.1` | `e23a442635f3a4ffe1eefe8fe7069e6caad58139118677b6d5716f6f055bfcf3` | 23 |
| Claude | `queuetie.claude.model.v1` | `claude-capabilities-2026-09-29.1` | `c3fadcd9bc83a56699c05e317286580a7b0e83131392510fdafc0ff20f64e424` | 17 |
| Grok | `queuetie.grok.model.v1` | `grok-capabilities-2026-10-04.1` | `05c9eef26c7d94ee3a67468699467162031dae72333c406c62efda70cc78c0be` | 12 |
| Kimi | `queuetie.kimi.model.v1` | `kimi-capabilities-2026-10-05.1` | `6ef15015885f3d1976e1ae177e0ec5bf80609f1703bc031194348c1f633225ba` | 22 |
| DeepSeek | `queuetie.deepseek.model.v1` | `deepseek-capabilities-2026-10-06.3` | `027fffbaa3c7ab6797a9f2855114e8bbce6c09da2f9827bce645f1435dc90527` | 20 |

The [release acceptance matrix](MODEL-RELEASE-MATRIX.md) pins these identities,
every runtime and test input and all 111 requirement rows. The tested ZIP carries
the matrix with canonical SHA-256
`45ace184f8f38fd1dffbb1786d4d0ba64183341e0b491d664597acd6957d1a67`, runtime
source identity
`ea45c15bf3db0e96734a5ebb4fb73948ac1530b910827d58651e6d548b9f7da4` and
execution-input identity
`2da445123974f47589cb263f482ac680790d5c913bf78a06ef09878f4a0649db`; its
audit is valid with no mapped check claimed as executed by the audit itself.

## Acceptance crosswalk

- The [capability crosswalk](MODEL-COVERAGE.md) maps every capability to its
  task owners, guides and regression owners.
- Feature gates G13.1 to G22.1 are complete, each with its recorded evidence in
  [DONE.md](../DONE.md); their acceptance scopes are described in
  [native metadata](MODEL-ACCEPTANCE.md), [runtime](PROVIDER-RUNTIME-ACCEPTANCE.md),
  [discovery and trust](PROVIDER-DISCOVERY-ACCEPTANCE.md),
  [CLI](MODEL-CLI-ACCEPTANCE.md), the five provider acceptance guides
  ([Codex](PROVIDER-CODEX-ACCEPTANCE.md), [Claude](PROVIDER-CLAUDE-ACCEPTANCE.md),
  [Grok](PROVIDER-GROK-ACCEPTANCE.md), [Kimi](PROVIDER-KIMI-ACCEPTANCE.md),
  [DeepSeek](PROVIDER-DEEPSEEK-ACCEPTANCE.md)) and
  [integration](MODEL-INTEGRATION-ACCEPTANCE.md).
- Release tasks 23.01 (matrix), 23.02 (regressions), 23.03 (available platform
  rows) and 23.04 (exact artifacts) are complete. The final feature gate G23.1
  is decided separately.

## Limitations

- **Offline interpretation only.** Providers validate and describe
  specifications from bundled, dated knowledge. No model is called and no
  account, plan or service availability is verified.
- **Dated knowledge.** Capability revisions describe what the source records
  showed on their review dates, not today's vendor catalogues. Aliases and
  partially documented capabilities stay uncertain and are reported as such.
- **Not a sandbox.** Workers bound time, output and process groups, but they run
  as the same user; hashes and approvals are integrity checks, not signatures.
- **Release builds need `umask 022`.** A restrictive umask produces owner-only
  files and wheel members (see [RELEASING.md](RELEASING.md)).
- **No license** has been selected.

## Checks not performed for this release

- **Platform rows.** The exact-artifact verification ran only on macOS arm64
  with Python 3.14. Minimum Python 3.11, Linux, macOS Intel and the system Bash
  rows of [task 07.01](../TASKS.md#todo-07-01) and its gate G07.1 remain open
  until they run on real hosts ([PLATFORMS.md](PLATFORMS.md)).
- **Live services.** No vendor API, client or account was contacted.
- **Publication.** Nothing was uploaded to a package index or tagged.
