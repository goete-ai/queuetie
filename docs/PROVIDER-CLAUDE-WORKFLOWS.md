# Claude provider: documented workflows and local qualification

Task **18.03** supplies executable source, fresh-wrapper and isolated-wheel
qualification for the real bundled Claude plugin. The [grammar](PROVIDER-CLAUDE-GRAMMAR.md),
[plugin](PROVIDER-CLAUDE.md), independent fixtures, description schema and captured
capability revision are unchanged. The review is frozen local evidence, not a
claim about the latest model catalogue. The [G18.1 acceptance review](PROVIDER-CLAUDE-ACCEPTANCE.md)
uses this focused workflow without importing other provider or platform/release
gates. Neither this guide nor a passing workflow transitions tracker state; the
current-root generated-view check is a separate gate requirement.

## Supported syntax and expected outcomes

Use a bare ASCII model token or a strict JSON object containing `model` and only
optional `effort` and `thinking`. Effort and thinking are independent controls.
Thinking is `adaptive`, `disabled`, `between_tools`, or `enabled` with an integer
`budget_tokens`. Omitted controls, explicit defaults, unresolved symbols, manual
budgets and modes remain distinct. No aliases or execution defaults are resolved.
See the normative grammar for limits, JSON rejection order and exact capability
rows. Full client/API settings, secrets, unknown keys and duplicate keys are not
accepted. No model, effort, mode or budget is substituted or clamped.

All 25 examples below run through strict and non-strict standalone description,
required task authoring, raw inspection and opt-in resolved inspection in every
launch mode. The first six are the plugin's public author examples. Expected
values come from the independent frozen reference, not the production parser.

| Example ID | Exact raw specification | Default-policy outcome |
| --- | --- | --- |
| bare | `claude-opus-4-6` | Valid; no warnings. |
| adaptive | `{"model":"claude-opus-4-6","effort":"high","thinking":{"type":"adaptive"}}` | Valid; no warnings. |
| manual | `{"model":"claude-haiku-4-5-20251001","thinking":{"type":"enabled","budget_tokens":4096}}` | Valid; `claude.unverified_capabilities` (budget is not service-verified). |
| default | `default` | Valid; `claude.symbolic_model`; explicit runtime-default request, not delegation. |
| plan | `opusplan` | Valid; `claude.symbolic_model`; unresolved client-mode request. |
| unknown | `vendor/future-model@revision-7` | Valid; `claude.unknown_model`. |
| effort | `{"model":"claude-opus-4-6","effort":"high"}` | Valid; no warnings; omitted thinking remains omitted. |
| disabled | `{"model":"claude-opus-4-6","thinking":{"type":"disabled"}}` | Valid; no warnings; disabled is explicitly present. |
| between-tools | `{"model":"claude-sonnet-5-5","effort":"high","thinking":{"type":"between_tools"}}` | Valid; no warnings; distinct from adaptive. |
| deprecated | `{"model":"claude-opus-4-6","thinking":{"type":"enabled","budget_tokens":4096}}` | Valid; `claude.unverified_capabilities`, then `claude.deprecated_thinking`. |
| alias-controls | `{"model":"opus[1m]","effort":"xhigh","thinking":{"type":"adaptive"}}` | Valid; `claude.symbolic_model`, then `claude.unverified_capabilities`. |
| budget-maximum | `{"model":"claude-haiku-4-5-20251001","thinking":{"type":"enabled","budget_tokens":9007199254740991}}` | Valid; `claude.unverified_capabilities`; local JSON bound, not a service maximum. |
| unknown-controls | `{"model":"vendor/future-model@revision-7","effort":"max","thinking":{"type":"disabled"}}` | Valid; `claude.unknown_model`, then `claude.unverified_capabilities`. |
| invalid-token | `bad!` | Invalid; `claude.model_identifier`. |
| duplicate | `{"model":"claude-opus-4-6","model":"claude-sonnet-4-6"}` | Invalid; `claude.duplicate_option`. |
| unsupported | `{"model":"claude-opus-4-6","effort":"xhigh"}` | Invalid; `claude.unsupported_effort`. |
| wrong-type | `{"model":"claude-opus-4-6","thinking":null}` | Invalid; `claude.option_type`. |
| missing-budget | `{"model":"claude-opus-4-6","thinking":{"type":"enabled"}}` | Invalid; `claude.missing_budget`. |
| unexpected-budget | `{"model":"claude-opus-4-6","thinking":{"type":"adaptive","budget_tokens":4096}}` | Invalid; `claude.unexpected_budget`. |
| unsupported-combination | `{"model":"claude-opus-5","effort":"max","thinking":{"type":"disabled"}}` | Invalid; `claude.unsupported_combination`. |
| fractional-budget | `{"model":"claude-haiku-4-5-20251001","thinking":{"type":"enabled","budget_tokens":1024.0}}` | Invalid; `claude.option_type` (integer lexeme required). |
| nested-duplicate | `{"model":"claude-opus-4-6","thinking":{"type":"adaptive","type":"disabled"}}` | Invalid; `claude.duplicate_option`. |
| unknown-setting | `{"model":"claude-opus-4-6","max_tokens":4096}` | Invalid; `claude.unknown_option`. |
| nonfinite | `{"model":"claude-opus-4-6","thinking":{"type":"enabled","budget_tokens":Infinity}}` | Invalid; `claude.invalid_json`. |
| trailing-json | `{"model":"claude-opus-4-6"} {}` | Invalid; `claude.invalid_json`. |

Warnings do not become rejections merely because `--strict` is used. Under the
default `unknown_model_policy="warn"`, unreviewed identifiers and unverified
capabilities can be locally valid, with warnings. Under `"reject"`, an unknown
identifier is invalid; a reviewed symbol remains known but unresolved. A numeric
budget is always unverified against execution-time constraints, even when the
mode is locally valid. The three proof flags in every successful description
(`service_verified`, `effective_defaults_resolved`, `alias_resolved`) remain false.

## Standalone description and exact text

An installed console script can interpret a request without a tracker:

```sh
queuetie model describe --provider claude --spec 'claude-opus-4-6' --strict --json
queuetie model describe --provider claude --spec 'default' --strict --json
queuetie model describe --provider claude --spec 'bad!' --json
# Expected exit 2; the same invalid request, now requiring successful resolution.
queuetie model describe --provider claude --spec 'bad!' --strict --json
```

From source, replace `queuetie` with `PYTHONPATH=src python3 -B -m queuetie` while
in the checkout, or give an absolute source path in `PYTHONPATH` from elsewhere.
The fresh wrapper is `/absolute/checkout/queuetie`; it owns its local environment.
Neither package discovery nor explicit project-root handling depends on CWD.

Non-strict inspection reports invalid syntax as data with exit 0. A strict
failure returns `model_validation_failed`, exit 2, the original request and full
resolution in error details, JSON on stderr and empty stdout. Successful envelopes
are JSON on stdout with empty stderr. The version-1 envelope uses ASCII-safe,
reversible escaping and exactly one trailing newline. Worker output cannot leak
into these streams. Invalid model specs have reason `invalid_model_spec`; invalid
provider settings instead have `plugin_error` / `invalid_provider_config`.

Exact raw input remains authoritative. For example:

```sh
printf ' \r\n{"model":"claude-opus-4-6","effort":"high"}\t ' > request.txt
queuetie model describe --provider claude --spec-file request.txt --strict --json
queuetie model describe --provider claude --spec-file - --strict --json < request.txt
```

The workflow also tests escaped JSON keys and values, reversed property order,
leading space/CRLF, and a trailing tab/space through inline, file and stdin input.
It compares raw text and every description field, not a reconstructed request.
Repeated workers must agree on descriptions, warnings and identities; worker PIDs,
invocation IDs and timing observations are not required to be constant.

No `--root` means no project configuration for standalone description. It neither
finds nor initializes a tracker. Explicit `--root /absolute/project` deliberately
uses that project's configuration. The scenario runs from an unrelated directory,
against a different root containing spaces and Unicode, and verifies that
standalone description leaves both locations and user state unchanged.

## Authoring, inspection and configuration

In a disposable project:

```sh
queuetie --root /absolute/project init
queuetie --root /absolute/project add 01.01 --title 'Implement request' \
  --model-provider claude --model-spec 'claude-opus-4-6' --model-validation required --json
queuetie --root /absolute/project status 01.01 --json
queuetie --root /absolute/project status 01.01 --resolve-model --json
```

Every documented invalid example must reject required authoring without changing
catalogue, state or journal bytes. Explicit `--model-validation skip` can retain
even malformed Claude syntax when the host-level pair is structurally valid; it
reports `unchecked` / `validation_skipped`, never validation success. Raw status
is provider-free and returns the exact stored pair. Resolved status can report an
invalid request as inspection data. Derived descriptions are not persisted.

The sole provider setting, in `queuetie.toml`, is:

```toml
schema = 1
[providers.settings.claude]
unknown_model_policy = "reject"
```

`"warn"` is the default. The workflow tests rejection policy, wrong policy strings,
wrong value types, unknown provider settings, and required edits under each broken
configuration. Malformed TOML is a host `invalid_data` error rather than a plugin
syntax error. Failed edits remain unpublished. Raw status/inventory, a title edit,
completion and `check --generated --strict-evidence` on the disposable project
remain provider-free even after its external plugin and settings are broken.

## Bundled and external candidate selection

Use `providers list --provider claude --json` to inspect exact candidate IDs.
An external copy of the module, declaration and all three data files does not
inherit bundled installation trust. The scenario checks that untrusted copies
cannot silently displace the bundled provider. An explicit binding to an untrusted
copy returns `unvalidated` / `provider_untrusted` without a worker, and required
authoring fails without publication.

Review an intentionally selected candidate with
`providers show claude --candidate ID --review --json`, then approve only the
reviewed fingerprint using
`providers approve claude --candidate ID --fingerprint SHA256 --json`.
These are local code-review/authorization actions, not browser or account login.
Do not blindly approve arbitrary discovered code. Candidate IDs and fingerprints
depend on paths and bytes; there are no reusable hard-coded approval identities.

After approval, two eligible candidates without a binding must remain ambiguous.
An explicit external binding resolves from `file` with `pinned_artifact`
authorization, while an explicit bundled binding or invocation override resolves
from `bundled` with `bundled_installation` authorization. Revocation makes the
external binding untrusted again, without fallback. Provenance must connect the
selected candidate, all five exact captured files, their sizes/digests, the artifact
fingerprint, authorization, runtime identity and real worker cleanup. See
[registry](PROVIDER-REGISTRY.md), [configuration](PROVIDER-CONFIGURATION.md) and
[trust](PROVIDER-TRUST.md) for configuration/approval syntax and safety boundaries.

## Reproduce the complete selected-task qualification

With Python 3.11+ and local build dependencies from `requirements-dev.txt`:

```sh
python3 -B scripts/verify_claude_provider.py --output /tmp/queuetie-claude-evidence
python3 -B scripts/test.py --pattern 'test_claude*.py' --json-report /tmp/queuetie-claude-tests.json
# Pure standard-library interpreter/worker tests, without site packages:
python3 -B -S scripts/test.py --pattern 'test_claude_provider*.py'
python3 -B -S scripts/test.py --pattern test_claude_grammar_contract.py
```

Use a new output path; previous evidence is never overwritten. For diagnosis,
`--mode source`, `--mode wrapper` or `--mode wheel` runs only that selected mode.
A single mode is not evidence for the other two. The complete runner performs:

| Mode | Real execution boundary |
| --- | --- |
| source | Copied source tree; the selected Python runs `-B -m queuetie`. |
| wrapper | Fresh executable wrapper, no prior `.venv`, offline bootstrap, full scenario, verified environment reuse. |
| wheel | Verified sdist, wheel built from that extraction, fresh venv, `pip install --no-index --no-deps`, console script outside source with no source `PYTHONPATH`. |

Each mode runs **176 public CLI commands**, one direct corpus probe and a positive
host-network control. The probe replays all **366** frozen SDK cases (131 accepted,
235 rejected), including direct-only boundary cases, and compares module,
declaration and all three packaged data files to delivered source bytes. The
**348 worker-admissible cases** run twice via the six public conformance suites:
**696 independent worker attempts per mode**. The **18 direct-only cases** are
explicitly mapped in the unchanged conformance index: they are tested directly,
not skipped or sent through a transport that rejects them before plugin entry.

Every successful description is compared to full independent expected JSON and
the closed description schema plus cross-field invariants. Negative results keep
typed error kinds, precise diagnostics and null descriptions. Conformance hashes
must match complete expected wire values, not just match another repetition.
The runner records setup commands, argv, CWD, exits, stdout/stderr, origins,
per-process guard receipts, all corpus outcomes and source fingerprints. Failure
reports preserve partial evidence; complete reports require every planned command
and case. Mutation tests reject missing/duplicated receipts, wrong JSON, altered
thinking semantics, forged artifact evidence and absent positive guard controls.

The focused launcher tests independently cover source, wrapper and wheel. They do
not import the entire release/distribution gate as a new requirement. All source
inputs and installed package bytes must remain unchanged during qualification.

## Offline scope and limitations

All commands receive an allowlisted, credential-free environment and disposable
HOME/configuration/state. Positive-controlled test audit hooks deny host network
activity. During actual captured worker import/parse, additional positive controls
deny environment reads, network, undeclared files and subprocesses. Those hooks
are disposable test instrumentation, not runtime policy; the provider and its
captured bytes are not patched. Wrapper and wheel environments must contain no
OpenAI, Anthropic or LiteLLM SDK. Ordinary and metadata-only commands are separately
guarded against provider execution.

These are finite local syntax/capability/packaging checks, not an operating-system
sandbox, model execution, live API access, quota/availability verification or
cross-platform certification. Other operating systems and CI rows remain outside
18.03's selected-task verification scope; they are not silently marked passed.
