# First-party Codex provider acceptance

G17.1 accepts the **provider-codex** sequence: the reviewed grammar and fixtures
(17.01), production bundled plugin (17.02), and complete source/installed-use
qualification (17.03). It is an acceptance gate, not another implementation or
capability refresh. The live catalogue and completion journal remain authoritative;
[gate evidence](../verification/gate-G17.1/README.md) records commands, outcomes,
source identities, acceptance review and limitations.

## Member acceptance crosswalk

| Member | Accepted behavior and failure paths | Maintained regression owners / evidence |
| --- | --- | --- |
| 17.01 | Unambiguous bare-model and strict-JSON request grammar; exact raw text; bounded UTF-8, Unicode and nesting; duplicate/unknown options and wrong types rejected; requested settings, omissions and descriptive defaults remain distinct. Versioned description schema, exact-identity capability knowledge and explicit unknown-model policy. | `test_codex_grammar_contract`; `tests/fixtures/provider_codex`; [grammar and dated source review](PROVIDER-CODEX-GRAMMAR.md); `verification/task-17.01` |
| 17.02 | Functional unconditional `src/queuetie/provider_plugins/codex.py` export, public API v1 and declared configuration. Parse once; deterministic strict JSON, structured warnings and typed specification/configuration failures. Bundled discovery and real workers consume captured, bounded, revisioned package data. Corrupt/missing/changed data fails closed; cancellation and worker cleanup remain intact. | `test_codex_provider`, `test_codex_provider_integration`; [implementation contract](PROVIDER-CODEX.md); `verification/task-17.02` |
| 17.03 | Documented valid and invalid examples run through standalone describe and task authoring/inspection from source, fresh/reused wrapper and an isolated sdist-built wheel. Exact requests, descriptions, warnings, strict errors, failed-edit preservation, configuration, bundled/external bindings, explicit approval/revocation and package provenance are checked. | `test_codex_cli`; shared `codex_cli_scenario`; installed owner `test_distribution`; [workflow contract](PROVIDER-CODEX-WORKFLOWS.md); `verification/task-17.03` |

The gate maps actual discovered test IDs to these owners and checks their passing
per-case records. It preserves every inherited application test and assertion,
production file, frozen fixture, maintained script and historical evidence file.
No downstream acceptance criterion is borrowed or weakened. Historical focused
records are reused with their original scope and input identities; they are not
relabeled as freshly executed tests or external-source revalidation.

## Current integrated checks

The maintained `scripts/verify_codex_provider.py` repeats one continuous scenario
against three real installations. Each executes 81 public CLI commands, all 238
direct SDK fixtures and the 223 transport-admissible public conformance cases twice
in fresh workers. The 15 direct-only boundary fixtures are explicitly mapped;
they are not silently skipped or claimed to pass through the public transport.

The scenario exercises known and unknown requests, aliases, malformed grammar,
unsupported combinations, wrong configuration types/fields, strict rejection,
raw inline/file/stdin preservation, explicit-root configuration, bundled discovery
from unrelated working directories, and selected external copies. Approval is
fingerprint-pinned; revocation does not silently fall back. Ordinary tracking is
checked to remain provider-free. Full JSON values and declared package data are
compared, not merely top-level success flags or a count of phase names.

Each launch records setup commands, exit codes, stdout/stderr, package and
interpreter origins, wrapper reuse, verified-sdist/wheel identities and worker
receipts. Local synthetic audit controls positively exercise the offline guards.
An isolated standard-library runtime plus local build tooling suffices; no vendor
CLI, SDK, provider credentials, local client settings or live model API is used.
These finite guard tests do not make arbitrary Python plugins an OS sandbox.

The complete application suite is rerun with exhaustive per-case accounting.
The whole-module runner in `verification/task-17.03/run_shards.py` is an optional
execution layout for exactly the same discovered tests; no case or assertion is
excluded. Suite and all-mode runs must bind the same unchanged source manifest.
The gate-only reviewer controls are recorded separately from application tests.

## Review and reproduction

Use an unprivileged POSIX Python, the local build prerequisites in
`requirements-dev.txt`, Git, Bash, private HOME/XDG directories and non-setgid
temporary directories. Evidence destinations must be fresh:

```sh
python3 -B scripts/test.py --json-report /tmp/qt-codex-full-suite.json
python3 -B scripts/verify_codex_provider.py --output /tmp/qt-codex-three-modes
python3 -B verification/gate-G17.1/review_controls.py --output /tmp/qt-g171-controls.json
python3 -B verification/gate-G17.1/review_gate.py --state complete --output /tmp/qt-g171-review.json
./queuetie check --generated --strict-evidence --strict-models --model-scope all --single-model-units
./queuetie status provider-codex --sequence --json
```

The reviewer validates the bundled gate records against current inputs; a source
change requires new qualification, not edited historical evidence. It rejects
missing/duplicate cases and command receipts, failed or partial runs, wrong
origins, altered schemas/data, absent audit controls and unverified distribution
builds. The control suite deliberately mutates detached copies of real passing
records to test rejection without changing those records.

Before completion, native status must show all three implementation members done
and G17.1 ready. A progress note does not complete work. After the evidence review
and generated/evidence checks succeed, preview native `done G17.1` with its
completion-message file, verify that the preview writes nothing, then publish
that same completion. Check generated views and compare tracker state/history to
prove that only this gate was completed and unrelated deferrals are unchanged.

Build the full ZIP with `scripts/build_bundle.py`, check its CRC, content and file
modes, and rerun verification from a fresh extraction. Exact-ZIP execution records
belong beside the immutable ZIP they verify, not inside it. Pre-packaging source
results are not substitutes for an archive run.

## Accepted scope and remaining work

This gate accepts local syntax and bounded offline capability descriptions, **not**
live account access, current service availability, model execution, quality,
pricing, effective client settings or an exhaustive capabilities catalogue.
The existing dated source record and capability revision are preserved without
refresh. Unknown or incompletely reviewed capabilities remain explicitly uncertain.

No new runtime API, model ranking, provider selection policy, automatic approval,
persistent interpretation cache, scheduling behavior or version change is added.
Queuetie remains 0.20.1 and its Codex plugin remains 1.0.0. This development
snapshot is not a requalification of the original 0.20.1 release.

Only the environment actually recorded in the evidence is qualified. Linux
execution is not macOS acceptance, and syntax parsing is not execution on another
Python version. **07.01 and G07.1 remain open**, as do the other provider sequences,
G22.1 and downstream work. Closing G17.1 closes only `provider-codex`.
