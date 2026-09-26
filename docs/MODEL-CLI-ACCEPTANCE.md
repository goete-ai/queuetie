# Model validation and description CLI acceptance — G16.1

G16.1 accepts the completed **model-cli** sequence, implementation members
**16.01–16.08**. This is a framework acceptance gate, not a new CLI format,
a first-party provider release, or permission to execute a model. The gate adds
no runtime behavior. TASKS, task-state and DONE remain the authoritative record
of completion; the [gate evidence](../verification/gate-G16.1/README.md) records
actual commands, outcomes, input identities and limitations.

## Member acceptance crosswalk

| Member | Accepted contract and failure paths | Maintained regression owners |
| --- | --- | --- |
| 16.01 | Whole-pair authoring with auto/required/skip, project defaults and invocation precedence. Auto rejects invalid/plugin errors, permits explicitly unvalidated unavailable/disabled/untrusted requests, and never chooses an ambiguous or stale binding. Required accepts only valid; skip is structural. Same-pair validation, files/stdin/editor, previews and failed batches preserve publication semantics. Clear and unrelated edits stay provider-free. | `test_model_validation`, `test_model_validation_integration` |
| 16.02 | Opt-in task-context resolution keeps exact raw pair-or-null, typed descriptions, diagnostics and provenance. Units retain every member, filters/paging precede interpretation, failed resolution can be inspection data, and ID-only/raw outputs and scheduling are unchanged. | `test_model_resolved_inspection`, `test_model_resolved_inspection_integration` |
| 16.03 | Standalone `model describe` accepts one inline/file/stdin specification and optional explicit project context. It preserves bounded UTF-8 text, does not discover a tracker from CWD or initialize one, and strict failure retains the complete request and resolution. | `test_model_describe`, `test_model_describe_integration` |
| 16.04 | Explicit live/archived/all checks include completed and optional tasks, retain every issue in stable order, distinguish warnings from strict failures, and report exact-pair single-model-unit conflicts independently of provider execution. Ordinary check remains structural and plugin-free. | `test_model_checks`, `test_model_checks_integration` |
| 16.05 | Provider/presence filters, compact indicators, safely escaped detail/diagnostics, raw-versus-resolved help and metadata-only provider/candidate completion. Real Bash Tab insertion handles spaces, equals and colons without expansion or duplicated prefixes; static help/version/flag completion does not discover or run providers. | `test_model_presentation_completion`, `test_model_presentation_integration`, `test_model_readline_completion` |
| 16.06 | One version-1 JSON envelope: success on stdout, expected failure on stderr with empty stdout, one newline and canonical command identity. Origin-typed errors retain full details; policy failures use `model_validation_failed`/exit 2, host interruption 130, and closed pipes quiet exit 0. Plugin chatter cannot contaminate public streams. | `test_model_cli_contract`, `test_model_cli_contract_integration` |
| 16.07 | Workers execute outside publication locks. Final host-only receipts recheck task/configuration/discovery/candidate/code/dependency/trust inputs. Drift returns an explicit conflict without the proposed publication or an implicit retry; independent edits and existing recovery/durability boundaries remain intact. | `test_model_stale_publication`, `test_model_stale_publication_integration` |
| 16.08 | One continuous real-command scenario repeats the complete lifecycle against copied source, fresh/reused wrapper and an isolated wheel built from a verified sdist, offline and without provider credentials. Guard controls, installation origins and exact input identities reject placeholder or incomplete qualification. | `test_model_cli_workflow`, `test_model_cli_workflow_integration`, `test_model_cli_workflow_runner` |

The gate review enumerates actual test IDs for these owners and matches them to
current full-suite discovery and passing per-case records. It also checks the
inherited installed-wheel owner `test_distribution`, which executes the shared
feature scenarios in addition to the ordinary workflow. No historical count,
configuration matrix, finished phase label or top-level `passed` flag alone is
acceptance evidence. Every inherited runtime/test/fixture/maintained-script file
and prior verification file is compared with the supplied bundle's manifest.

## Current integrated execution

Use the maintained [model CLI verifier](../scripts/verify_model_cli.py) and
[qualification contract](MODEL-CLI-QUALIFICATION.md). Each of source, wrapper and
wheel executes the same eight-phase scenario with **103 CLI commands, 40 named
assertions, six coordinated concurrency checks and six positive host controls**.
It carries one project's requests, trust and history through setting, replacement,
clearing, validation policy, raw/resolved inspection, standalone description,
live/completed/archived/all checks and publication conflicts. Across three modes
that is **309 commands, 120 assertions, 18 barriers and 18 host controls**.

Failure evidence includes unknown/untrusted/disabled providers; invalid requests;
crashed providers; strict inspection/check/authoring rejection; batch rejection
without intentional partial edits; exact-pair unit conflicts; code/helper,
configuration, trust and same-field changes before publication; and preservation
of independent edits. An actual worker checks the writer lock rather than merely
mocking its absence. Required failures preserve raw requests and diagnostics.
Provider-free paths run beside deliberately broken synthetic code, with active
checks for forbidden imports, discovery, source reads, execution and workers.

The full suite additionally re-executes maintained focused regressions for every
resolution status, limits and malformed input, actual interactive Bash completion,
barrier-based interruption, closed stdout/stderr pipes, alias retargeting,
cancellation, retained editor drafts and injected publication/recovery failures.
Their earlier detailed evidence remains valid for its recorded scope and is
retained rather than rerunning separate broad audits of already accepted groups
13–15. Source hashes and current passing regression owners establish continuity.

Installation receipts must identify the running interpreter and package origin.
Wrapper bootstrap must be fresh and its receipt unchanged on reuse. Wheel
qualification verifies source-distribution inputs and executes the installed
console script without importing the source package. Builds/installations use
local prerequisites, `--no-index --no-deps`, private HOME/XDG directories and
credential-free environments. Positive controls verify host and synthetic-worker
network restrictions; these test hooks are not an operating-system sandbox.

## Reproduce, review and complete

Use an unprivileged POSIX Python with the local prerequisites from
`requirements-dev.txt`, Git and Bash, and private, non-setgid temporary directories.
Use fresh evidence destinations; do not overwrite prior attempts:

```bash
python3 -B scripts/verify_model_cli.py --output /tmp/queuetie-model-cli-gate
python3 -B scripts/test.py --json-report /tmp/queuetie-model-cli-full-suite.json
./queuetie check --generated --strict-evidence
./queuetie status --sequence model-cli --json
```

The gate may execute the complete suite in isolated whole-module shards using
`verification/task-16.08/run_shards.py`; the per-case multiset must equal fresh
discovery exactly once, with no failures, errors, skips, expected failures or
unexpected successes. That execution layout does not remove or change a test.
All-mode and full-suite runs must bind identical, unchanged source manifests.

`verification/gate-G16.1/review_gate.py` checks the recorded suite, current owner
IDs, scenario contents/digests and actual installation outcomes before producing
an acceptance review. Native status must show all eight implementation members
complete and G16.1 pending/selectable. A native progress note is not completion.
Only after this review and generated/evidence checks pass, run native
`done G16.1 --message-file verification/gate-G16.1/COMPLETION.md --dry-run`, verify
that the preview writes nothing, and then execute the same completion without
`--dry-run`. Recheck generated views and compare tracker history/state to prove
that **only G16.1** was completed. No new task or substitute acceptance criterion
is added by this gate.

Build the complete source ZIP, validate its CRC/content/mode manifest, extract it
into a fresh directory and verify the delivered state. The separate exact-ZIP
report records precisely which tests and workflows actually ran; do not label
pre-packaging source evidence as a second archive execution. Keep that report
outside the immutable artifact it verifies.

## Accepted scope and remaining boundaries

Descriptions report locally interpreted requests, not model execution, live
availability, account access, credentials, pricing or model quality. Synthetic
fixtures qualify the framework; first-party codex/claude/grok/kimi/deepseek grammar
and implementation remain in their own sequences. No SDK, service call, automatic
approval, persistent interpretation cache or plugin-driven scheduling is added.

The publication check does not roll back already-published files or introduce an
atomic transaction with arbitrary external filesystem writers. Authorization is
for the documented captured artifact and dependencies, not arbitrary executable
code closure or a sandbox; revocation cannot undo executed code.

Qualification reports the actual local OS/interpreter/Bash. Linux execution is
not macOS acceptance, and Python 3.11 grammar parsing is not execution under that
runtime. **07.01 and G07.1**, downstream provider/integration tasks and planning
lifecycle work remain open. Named CI rows are not inferred to have run. Package
version remains **0.20.1**; the original 0.20.1 release must not be confused with
this development snapshot or represented as supporting these later additions.
