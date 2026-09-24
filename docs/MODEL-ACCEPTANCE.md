# Native model metadata acceptance — G13.1

G13.1 accepts the native, plugin-independent model request feature delivered by
**13.01–13.08**. It is an acceptance gate, not another provider implementation or
a full-project release. The live completion state and exact completion note are
owned by [TASKS](../TASKS.md#todo-g13-1) and [DONE](../DONE.md); the gate's actual
commands, results and limitations are retained in
[gate evidence](../verification/gate-G13.1/README.md).

The package version remains **0.20.1** for this development snapshot. Original
0.20.1 readers do not support native model metadata; no compatibility shim was
introduced. Provider interpretation, provider discovery/trust, the always-searched
bundled directory and the five first-party plugins remain separate, pending work.
This gate neither invokes a model nor establishes service access.

## Acceptance crosswalk

The maintained [regression ownership map](../tests/fixtures/model_overrides/structural-coverage.json)
identifies the executable tests for every member. The gate checks those owners
against actual passing case records, not merely the existence of test filenames.
The current full suite includes all earlier tests; earlier focused results are
reused only where their original inputs remain unchanged.

| Member | Accepted responsibility | Failure and boundary evidence |
| --- | --- | --- |
| 13.01 | [Native schema](MODEL-OVERRIDES.md) and [executor contract](MODEL-EXECUTOR-CONTRACT.md): optional atomic pair, exact text, delegation, fixed byte/control rules. | Frozen contract fixtures cover absence, malformed pairs, duplicates, null, types, Unicode and the inclusive UTF-8 limit. |
| 13.02 | Strict production parsing and comment-safe serialization with localized edits. | Production parser exercises the contract corpus, comment boundaries, CRLF/modes, repeated cycles and no-publication failures. |
| 13.03 | [Whole-pair authoring](MODEL-AUTHORING.md) for add/edit, aliases, explicit sets, file/stdin, previews, clearing and editor composition. | Missing/conflicting/repeated options, bad sources, bounded input, invalid targets and no-ops; complete proposed sets are checked before writing. |
| 13.04 | [Lifecycle and definition snapshots](MODEL-LIFECYCLE.md), including exact archived requests. | Complete/reopen/remove/restore, legacy absence, custom paths, changed recovery archives and exact-command/sync recovery. Requested settings are not execution evidence. |
| 13.05 | [Detached raw inspection](MODEL-INSPECTION.md), filters, semantic comparisons and full generated views. | Missing pairs return null; exact text differences and equivalent escapes are distinguished, external result mutation is isolated, and terminal-sensitive text is escaped. |
| 13.06 | [Joint-unit agreement](MODEL-UNITS.md) across all live members, including completed members. | Delegate/uniform/mixed/conflict, changed membership and captured snapshots; differential reference-planner checks preserve readiness, deferrals and selection. |
| 13.07 | [Concurrent publication](MODEL-PUBLICATION.md), field/identity checks and an unlocked pre-publication integration hook. | Real slow-input/cooperating-process barriers, alias retargeting, stale revisions, independent edits, file replacement faults and recovered exact retries. No multi-file transaction claim. |
| 13.08 | [Integrated qualification](MODEL-QUALIFICATION.md) using one public workflow in three launch forms. | Broken/missing provider candidates; fresh process-bound guard receipts and positive controls; exact sdist inputs, installed origin, expected error commands and evidence rejection paths. |

The full regression result also covers inherited non-model behavior. This gate
does not replace focused failure-injection or scheduling tests with a happy-path
walkthrough, remove assertions, or manufacture passing platform rows.

## Reproduce the group checks

Use a development interpreter with the local prerequisites in
`requirements-dev.txt`. Run as a non-root user with ordinary non-setgid temporary
directories. Every evidence output must be new; the tools refuse replacement:

```bash
python3 scripts/verify_model_metadata.py --output /tmp/queuetie-native-acceptance
python3 scripts/verify_platform.py --output /tmp/queuetie-native-full-suite
./queuetie check --generated --strict-evidence
./queuetie status --sequence model-overrides --json
```

The first command runs the identical workflow against copied source, a fresh
wrapper and an isolated wheel built from a verified, extracted sdist. It records
all ten phases and every real CLI command, including expected failures. Its
report identifies its reusable owner as 13.08; that does not itself close G13.1.
The second command discovers the complete current suite in a fresh copied tree
and requires unchanged inputs and no failed, skipped or expected-failure cases.
A missing prerequisite is a setup failure, not a passing or skipped row.

For targeted diagnosis, the existing `python3 scripts/test.py --pattern
'test_model*.py'` command is available. It is not a replacement for the recorded
whole-suite result. All earlier focused fixtures and qualification records remain
in the full source ZIP, with their original timestamps and limitations.

Before recording completion, the gate verifies all eight members are complete,
all owned cases passed, every promised installation mode passed, current inputs
match the qualified manifests, and `check --generated --strict-evidence` succeeds.
Only then is `done G13.1 --message-file ...` run through queuetie's own CLI. The
completion note names actual commands, observations, fixtures and limitations.
No other task, gate or sequence is completed as a side effect of this operation.

## Exact delivery and evidence boundaries

Build the delivery with `scripts/build_bundle.py` and validate the resulting ZIP:

```bash
python3 scripts/verify_bundle.py /path/to/queuetie-source.zip \
  --output /tmp/queuetie-native-exact-archive
```

The maintained verifier checks the manifest and executable modes, bootstraps and
reuses a fresh wrapper, validates the self-tracker, exercises the release workflow
and runs the complete suite from the exact extraction. The adjacent delivery
report records the archive hash and these post-packaging results. It is not
inserted back into the already-verified ZIP, which would change that identity.

Source acceptance precedes the completion operation; archive acceptance follows
it. Only tracker-owned files may change between qualified source and completion.
The preservation report checks prior task definitions, completion cycles, journal
prefix, original tests/fixtures, runtime and earlier evidence. Generated TODO is
updated by queuetie, not edited manually.

## Deliberately unqualified work

Linux execution is evidence only for the interpreter/architecture recorded in the
reports. Minimum-supported **Python 3.11** and real **macOS** rows remain pending
under **07.01/G07.1**. No downstream provider, integration or release gate is closed.
The test-only broken candidates and guards are not production plugins or a
security sandbox. Local metadata acceptance does not imply credentials, network
availability, model access, model execution, pricing or live provider validation.

The model-overrides sequence can close through its own final gate while those
independent requirements remain open. Follow the live tracker for subsequent work
rather than treating this document as another task database.
