# Codex examples and installation qualification (17.03)

This is the execution companion to the frozen [grammar](PROVIDER-CODEX-GRAMMAR.md)
and [bundled implementation](PROVIDER-CODEX.md). It qualifies the actual API-v1
`codex` plugin, version **1.0.0**, in queuetie **0.20.1**, not a synthetic replacement.
17.03 qualified table revision `codex-capabilities-2026-09-26.1`; task 34.01
replaced it with `codex-capabilities-2026-10-17.1`, which separates Codex client
settings such as `ultra` from API `reasoning.effort` lists. The eight documented
examples below have the same outcomes under both revisions. No model service,
account access, installed Codex client or current vendor capability is established
by this offline result. `capability_check.service_verified` stays `false`.

## Documented specifications

The first four rows exactly match the plugin's exported examples. All eight rows
are executable scenario inputs; each is described strictly and non-strictly,
submitted for required authoring, and inspected as a stored request. Rejected
requests are stored only by a separate explicit `skip` command in the disposable
test project. The complete fixture corpus is larger than these examples.

| Name | Exact specification | Default-policy result |
| --- | --- | --- |
| bare | `gpt-5.2-codex` | Valid; no warnings. |
| effort | `{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}` | Valid; no warnings. |
| unverified | `{"model":"gpt-5.2","model_reasoning_summary":"none","model_verbosity":"low"}` | Valid; `codex.unverified_capabilities` warning. |
| unknown | `vendor/future-model:revision-7` | Valid; `codex.unknown_model` warning. |
| invalid-token | `bad!` | Invalid; `codex.model_identifier`. |
| duplicate | `{"model":"gpt-5.2-codex","model":"gpt-5.2"}` | Invalid; `codex.duplicate_option`. |
| unsupported | `{"model":"gpt-5.2-codex","model_reasoning_effort":"none"}` | Invalid; `codex.unsupported_effort`. |
| wrong-type | `{"model":"gpt-5.2-codex","model_verbosity":null}` | Invalid; `codex.option_type`. |

A warning is not a rejection: `--strict` still accepts the unknown and unverified
rows under the default warning policy. It rejects invalid syntax or a failed
resolution. `unknown_model_policy="reject"` changes the unknown row to invalid;
it does not invent capability evidence or convert every uncertainty warning into
a rejection. Spec errors carry a host `invalid_model_spec` diagnostic before the
specific Codex diagnostic. Invalid provider configuration is instead a
`plugin_error` with reason `invalid_provider_config`.

## Standalone description and exact text

For an installed console script:

```sh
queuetie model describe --provider codex --spec 'gpt-5.2-codex' --strict --json
queuetie model describe --provider codex \
  --spec '{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}' --strict --json
queuetie model describe --provider codex --spec 'bad!' --json
# Exit 2: a required resolution rejects the same invalid specification.
queuetie model describe --provider codex --spec 'bad!' --strict --json
```

Non-strict description reports an invalid result as data with exit 0. Strict
failure has error code `model_validation_failed`, exit 2, the complete original
request and resolution in error details, JSON on stderr, and empty stdout.
Success JSON is on stdout with empty stderr. Both use the version-1 envelope,
ASCII-safe reversible escaping and exactly one trailing newline.

Bare input and object input are separate forms. Keep the exact request rather
than rebuilding it from the normalized `requested` object:

```sh
printf ' \r\n{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}\t ' > request.txt
queuetie model describe --provider codex --spec-file request.txt --strict --json
queuetie model describe --provider codex --spec-file - --strict --json < request.txt
```

The recorded scenario compares inline, file and stdin forms byte-for-byte after
UTF-8 decoding, including the leading space, CRLF, tab and final space. It checks
all structured description values, not just the model identifier. Requested
options, omitted options, descriptive defaults, capability uncertainty and raw
text must remain separate. Repetition compares semantic values; process IDs,
invocation IDs, timestamps and other provenance observations are not asserted to
be constant across independent workers.

No `--root` means no project configuration, even when the current directory is
inside a configured project. Standalone description does not discover or create
a tracker. Supply `--root /absolute/project` deliberately to use that project's
configuration and trust. Qualification runs outside the source tree, with paths
containing spaces and Unicode, and both with and without an explicit root.

## Authoring, inspection and configuration

Run these in a disposable tracker, using an existing valid catalogue as needed:

```sh
queuetie --root /absolute/project init
queuetie --root /absolute/project add 01.01 --title 'Implement request' \
  --model-provider codex --model-spec 'gpt-5.2-codex' --model-validation required --json
queuetie --root /absolute/project status 01.01 --json
queuetie --root /absolute/project status 01.01 --resolve-model --json
```

Raw `status` is provider-free; resolution is opt-in. Required invalid authoring
leaves the catalogue, state and journals unchanged. Explicit
`--model-validation skip` can store a host-valid raw string without certifying
it: its authoring result is `unchecked` / `validation_skipped`. A later resolved
inspection can still report invalid syntax. Provider interpretation does not
select, execute or complete tasks.

The only provider-specific configuration setting is:

```toml
schema = 1
[providers.settings.codex]
unknown_model_policy = "reject"
```

Use `"warn"` for the default policy. Wrong strings, wrong types and unknown
provider settings are rejected by the plugin. Malformed TOML is rejected by the
host (`invalid_data`, exit 2). The workflow tests both standalone description and
required edits with invalid configuration and proves failed edits do not publish.
An independent title edit, raw inventory, completion and structural checking
remain provider-free even with broken provider code and settings.

## Candidate selection and external copies

Bundled installation authorization is not transferable to an external copy.
The workflow copies the actual Codex module, manifest and three declared data
files into a project plugin directory and tests the following transitions:

1. An unapproved external copy does not displace the eligible bundled candidate.
2. An explicit project binding to the bundled ID resolves from `bundled` with
   `bundled_installation` authorization. Binding to the unapproved external ID
   instead gives `unvalidated` / `provider_untrusted`, with no worker execution.
3. After explicit metadata review and fingerprint-pinned approval, the external
   binding resolves from `file`, with `pinned_artifact` authorization. Without a
   binding, two eligible trusted candidates are ambiguous; no hidden priority
   chooses a winner. An explicit invocation binding can select the bundled ID.
4. Revoking the external approval makes that explicit external binding untrusted
   again. It does not silently fall back to the bundled provider.

Use `providers list --provider codex --json` to obtain exact candidate IDs.
`providers show codex --candidate ID --review --json` is metadata/artifact review,
not execution or automatic approval. Approval takes that exact reviewed
fingerprint with `providers approve codex --candidate ID --fingerprint SHA256`.
Never blindly approve a copied or unrelated external artifact. Candidate IDs and
fingerprints are path/content-dependent, so documentation does not hard-code them.
See [registry selection rules](PROVIDER-REGISTRY.md) and [trust](PROVIDER-TRUST.md).

## Reproduce qualification

From the delivered source checkout, using local development build dependencies:

```sh
python3 -B scripts/verify_codex_provider.py --output /tmp/queuetie-codex-evidence
# An individual mode is available for diagnosis; it is not three-mode acceptance.
python3 -B scripts/verify_codex_provider.py --mode source --output /tmp/queuetie-codex-source
python3 -B scripts/test.py --pattern 'test_codex_cli.py' --json-report /tmp/queuetie-codex-tests.json
python3 -B scripts/test.py --json-report /tmp/queuetie-full-tests.json
```

Evidence destinations must be new. The runner defaults to all three modes:

| Mode | Actual launch and installation boundary |
| --- | --- |
| source | A curated copied source checkout, `python -B -m queuetie`, with an explicit source runtime path. |
| wrapper | The copied executable wrapper with no preexisting `.venv`; it bootstraps offline, runs the scenario, then proves the same environment is reused. |
| wheel | A wheel built from a verified source distribution, installed into a fresh isolated environment with `--no-index --no-deps`, then invoked outside source without source `PYTHONPATH`. |

Each mode performs **81 CLI commands**, one direct corpus probe and a positive
host-network guard control. The probe runs all **250 SDK fixtures**, compares the
five packaged provider/manifest/data files with delivered bytes, and records
package origin and optional-SDK presence. The **235 transport-admissible cases**
run twice through the four public conformance suites: **470 fresh worker
attempts per mode**. (17.03 recorded 238, 223 and 446 for the 2026-09-26 corpus.) Fifteen direct-only boundary guards remain explicitly mapped
in `tests/fixtures/provider_codex/conformance-index.json`; they are tested, not
silently excluded. The same complete scenario is maintained in source and wrapper
regression tests and the inherited installed-distribution acceptance test.

Every expected description is compared with the frozen independent reference,
validated against the closed schema and cross-field rules, and round-tripped as
finite JSON. Conformance digests are compared with the canonical **full expected
JSON values**, not merely checked for equality with another run. Diagnostic
codes, messages, severities, plugin identity, local scope, provenance, cleanup,
exit codes, stream placement and exact raw requests are checked separately.

The runner writes setup logs, commands/arguments/current directories, actual
stdout and stderr, process IDs, guard receipts, assertions, corpus outcomes,
package/build origins and input fingerprints. Its evidence reviewer rejects
missing/duplicated commands or cases, altered JSON, absent audit controls,
incorrect origins and incomplete outcomes. Negative tests mutate an **actually
executed** report; a success label alone cannot qualify a run.

## Offline and platform boundaries

Qualification strips credentials and unrelated environment settings. It uses
Python standard-library audit hooks with positive controls to block host network
attempts and, during actual captured Codex worker import/parse, environment,
network, undeclared file and subprocess access. Control receipts are kept out of
provider stdout/stderr; provider source and captured data are not modified.
Normal commands are separately guarded against importing or executing providers.
Fresh wrapper and wheel environments contain no OpenAI, Anthropic or LiteLLM SDK.

These are finite local execution checks, not an operating-system sandbox or a
proof about arbitrary third-party Python code. The SDK-only probe inspects local
package files intentionally. Build tools and runtime provenance are recorded;
no backend or vendor software is downloaded by the qualification runner.

Task 17.03 evidence records the actual available Linux x86_64 / Python 3.13.5 /
Bash 5.2.37 runtime. Unexecuted Python 3.11 and macOS rows remain open; a local
matching runtime is not execution on a named CI runner. **G17.1 remains a separate
acceptance gate.** No capability-table refresh, runtime behavior, scheduling
semantics, automatic approval, model execution or package-version change is part
of this increment.
