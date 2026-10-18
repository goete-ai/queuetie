# Provider author conformance — 14.07

The [cross-provider acceptance corpus](PROVIDER-CROSS-ACCEPTANCE.md) combines
all five first-party suites and both teaching grammars, preserving each
provider's versioned description and offline interpretation boundaries.

This is an explicit author-tool API and module command. It is not an automatic
tracker check. The [public administration family](PROVIDER-ADMINISTRATION.md) now
reuses this engine through explicit `queuetie providers check --suite` calls. It never approves code, installs packages, invokes a model, selects work or
persists an interpretation. The caller supplies an independently approved artifact.

Implementation: [provider_conformance.py](../src/queuetie/provider_conformance.py).
SDK/identity rules: [provider API](PROVIDER-API.md). Execution and independent trust:
[workers](PROVIDER-WORKERS.md), [limits](PROVIDER-LIMITS.md),
[artifact approval](PROVIDER-TRUST.md). Ordinary tracker operations remain
provider-free; a task can still store an override for a missing provider.

## Two runnable examples, not production providers

The standalone [demo_tokens.py](examples/providers/file/demo_tokens.py) exports
an ordinary object and accepts `model` or `model@low`, `model@medium`, `model@high`.
There is no whitespace stripping or Unicode normalization. Explicit non-secret
configuration `default_effort` chooses the omitted effort (default `medium`). An
explicit effort takes precedence. Malformed syntax has a diagnostic spanning the
entire original string in Unicode code points; the `legacy` model demonstrates a
successful warning. Its [14-case corpus](examples/providers/file/corpus.json)
contains exact valid results, invalid strings and invalid configurations.

The separate [installable project](examples/providers/entry-point/README.md)
registers `demo_json = "qt_demo_json:plugin"` in the `queuetie.providers` group.
It accepts a strict JSON object with a required Unicode model name, optional
profile, and typed options. Unlike the token grammar, JSON formatting whitespace
is syntax, not part of the model name. The original raw string is still retained
by queuetie; model names inside JSON remain exact. Its
[19-case corpus](examples/providers/entry-point/corpus.json) exercises nested
options, duplicate names, bool-versus-number distinctions, non-finite numbers,
Unicode, syntax and configuration rejections. The packaged `profiles.py` data is
explicitly declared in `demo_json.provider.json` and included in artifact approval.

Neither example is codex, claude, grok, kimi or deepseek. They do not advertise
live model availability, account access or real provider semantics. The examples
ship in the full ZIP and source distribution, but are **not installed as default
queuetie provider registrations**. The JSON example is a separate optional wheel.

## Build and install deliberately

Run from the queuetie source root with a Python environment containing the build
requirements from `requirements-dev.txt`. In a fully offline environment these
must already be provisioned. Commands below perform no runtime dependency fetch:

```sh
ROOT="$PWD"
mkdir -p "$ROOT/build/example-provider-wheels"
cd "$ROOT/docs/examples/providers/entry-point"
python3 -c 'from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])' \
  "$ROOT/build/example-provider-wheels"
cd "$ROOT"
python3 -m pip install --no-index --no-deps \
  "$ROOT/build/example-provider-wheels/queuetie_example_json_provider-1.0.0-py3-none-any.whl"
```

Install queuetie itself in that environment, or use `PYTHONPATH="$ROOT/src"` when
running from a source checkout. Installed examples are discoverable only in the
interpreter where they were installed. Installation is **not** approval.

## Safe listing and explicit checks

```sh
PYTHONPATH=src python3 -m queuetie.provider_conformance list \
  --directory "$PWD/docs/examples/providers/file"
```

Listing reports the mandatory bundled location, explicit absolute file roots and
installed entry-point metadata. It reads no provider source, imports no provider
modules, starts no worker and reads/writes no trust store. `--no-entry-points`
restricts the external part to explicit file roots. No user/project configuration
is implicitly loaded: this standalone author harness takes its corpus settings
and explicitly specified locations, not an executor's production configuration.

After reviewing the example source and any declared helpers, this Python example
makes a deliberate artifact approval and runs the reusable check. Change
`provider`, `corpus_path` and discovery roots together for another plugin:

```python
from pathlib import Path
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import resolve_provider_configuration
from queuetie.provider_conformance import check_provider, read_suite
from queuetie.provider_trust import UserTrustStore

root = Path.cwd().resolve()
configuration = resolve_provider_configuration(invocation={
    "discovery": {"include_user": False, "include_entry_points": True,
                  "directories": [str(root / "docs/examples/providers/file")]}
})
registry = configuration.registry(configuration.discover())
provider = "demo_tokens"
corpus_path = root / "docs/examples/providers/file/corpus.json"
candidates = [candidate for candidate in registry.candidates
              if candidate.provider_id == provider]
assert len(candidates) == 1, "Explicitly choose a candidate when several exist"
artifact = capture_artifact(candidates[0])
store = UserTrustStore.from_user_environment()
# Explicit approval after reviewing this exact artifact and its declared files:
store.approve(artifact)
report = check_provider(store.authorize(artifact), read_suite(corpus_path))
print(report.to_dict())
assert report.passed
print(candidates[0].candidate_id, store.directory)
```

The same check is available separately, reusing that approval:

```sh
PYTHONPATH=src python3 -m queuetie.provider_conformance check \
  --directory "$PWD/docs/examples/providers/file" \
  --candidate CANDIDATE_ID_PRINTED_ABOVE \
  --suite "$PWD/docs/examples/providers/file/corpus.json" \
  --trust-store ABSOLUTE_STORE_DIRECTORY_PRINTED_ABOVE --repeats 2
```

A `--project-root` may explicitly bind project-specific approvals. Its context
must match the approval; it does not cause project TOML to be loaded. A candidate
check tests that candidate in isolation: it does not bind it as a replacement for
another installed or bundled provider, or change executor selection policy.
The command cannot grant/revoke authority. Missing, revoked or changed approvals
fail; there is no fallback. Use `store.revoke(artifact)` to revoke an approval.

Commands emit one ASCII-safe JSON document. A completed report uses exit 0 when
all cases passed, or exit 1 for failed/incomplete conformance. Its `ok: true` means
that a report was produced; inspect `data.passed` and `data.complete`. Input or
authorization errors before a run use exit 2 and one error document on stderr
with empty stdout. Help/usage follow argparse; a host interrupt exits 130 after
worker cleanup. Plugin stdout/stderr are not printed as part of the report.

## Versioned data-only corpus

`ConformanceSuite(data)` or `ConformanceSuite.from_bytes(raw)` validates the entire
corpus before launching any worker. `read_suite(path)` performs a bounded
no-follow, nonblocking regular-file read and rejects observable replacement.
Final-component symlinks, FIFOs and oversized corpora are rejected. Parent paths
are ordinary caller-supplied paths, not a sandbox boundary.

The exact root keys are `schema_version` (integer 1, not bool), `provider`,
`identity` and `cases`. Identity has exactly `api_version`, `provider_id`,
`plugin_version`, `description_schema`, obeying API v1's constraints. Each case
has exactly `id`, `spec`, `config` and `expect`. Case IDs are unique tokens matching
`[a-z][a-z0-9_.-]{0,63}`. A corpus has 2–64 cases, contains at least one successful
interpretation and one invalid-specification case, and fits in 1 MiB of canonical
strict JSON at depth 36. This fits a maximum-depth description plus corpus wrappers.
Raw specifications obey the native storage rules even for negative provider tests.
Testing structurally invalid storage belongs to the tracker tests, not a plugin.

`config` is an explicit strict JSON object, copied independently for every run.
Do not place credentials in fixtures. `expect` has exactly `status`, `reason`,
`description` and `diagnostics`. Permitted pairs are `valid`/null,
`invalid`/`invalid_model_spec`, and `plugin_error`/`invalid_provider_config`.
Timeout, import failure, unsupported API, arbitrary exception, unavailable trust
and invalid output can **never** be declared successful conformance expectations.
The worker must have loaded the expected identity even for config rejections.

Descriptions and complete ordered diagnostics are compared exactly, including
numeric JSON types, message text, severities and code-point spans. Diagnostics
have `code`, `message`, `severity` and optionally both `start` and `end`. Expected
rejections include the standard leading diagnostic synthesized by the worker's
exception conversion, followed by any provider-supplied diagnostics. See the
shipped corpora for ready-to-copy schemas; messages are not treated as error codes.

API version, plugin implementation version, description-schema identity, and
corpus schema version are independent. Deliberately update implementation/version
expectations when the plugin changes; do not weaken expected errors merely to
make the corpus pass. Runtime identity checking happens before parser execution.

## Fresh repetitions, bounds and reports

`check_provider(authorization, suite, repeats=2, user_limits=None,
project_limits=None, timeout_seconds=60.0, cancellation=None)` runs every case in
fresh workers 2–5 times. It never uses invocation-local caching. Per-worker limits
and cleanup use the existing worker service; project limits may only tighten user
ceilings. The overall budget is positive and at most 300 seconds. It is checked
between operations and tightens each worker's remaining execution time. Cleanup
retains its separately bounded budget; filesystem observations are not a hard
real-time or filesystem-stall containment guarantee.

Complete semantic outcomes are compared across repetitions, excluding worker
PIDs and incidental output. Different canonical output is `nondeterministic`.
Expected-value mismatches are `outcome_mismatch`; field names identify which
parts differed. Reports include per-run status/reason, checked identity, result
hash, PID/exit code and captured output lengths, but not arbitrary plugin text or
raw output bytes. Exact expected data stays in the corpus. Suite/artifact hashes
identify the tested data/code; the report is detached and strict-JSON bounded.

Corpus cases continue after semantic failures to collect all outcomes. Cancellation,
changed artifacts/approval or the suite budget stop further execution and produce
`complete: false`; skipped work can never be a passing check. A host interrupt
propagates after cleanup. The check performs no deliberate persistent state changes,
though arbitrary trusted code still has the OS user's privileges.

A finite repeat check is **not proof** of determinism, purity, no filesystem
side effects or no network access. Provider authors must implement local, offline
interpretation depending only on exact raw input, explicit non-secret config and
identified code/data. Fresh workers also do not prove absence of every possible
within-process state dependency. No result grants trust or becomes task execution
evidence. Existing worker containment remains explicitly not a security sandbox.

## Acceptance and reproduction

```sh
python3 -B scripts/test.py --pattern 'test_provider_conformance*.py'
python3 -B scripts/test.py --pattern 'test_distribution.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

The shared eight-case `provider_conformance_scenario.py` builds the JSON example's
source distribution, verifies its source files, builds/installs its wheel offline,
and discovers both shipped grammars. Both complete corpora run through independent
approval, workers, strict JSON and fresh repeats. It also checks version failure,
explicit module invocation, listing after revocation, provider-free tracker commands
and a positive-control import trap. The identical scenario runs with copied source,
a fresh/reused wrapper, and the isolated queuetie wheel built from a verified sdist.
No first-party plugin is substituted by these examples. Evidence belongs in
`verification/task-14.07/`; platform execution qualifications are stated separately.

Python references for authors: the [entry-point specification](https://packaging.python.org/en/latest/specifications/entry-points/)
and [JSON decoder options](https://docs.python.org/3/library/json.html).

## Maintained end-to-end author example

The [provider-author guide](PROVIDER-AUTHORING.md) executes the exact build,
installation, metadata review, explicit approval, interface-only and positive/
negative corpus commands against source and installed CLI. It retains both teaching
grammars as separate examples, never a replacement first-party provider. The
[documentation coverage map](MODEL-COVERAGE.md) also checks SDK/worker/trust and
five-provider schema owners. Public `providers check --suite` uses exit 2 on failed
conformance; the standalone module's exit-1 completed-failure convention above is
unchanged. Neither a passing corpus nor an interface check proves safety, live
service access or execution of a model.
