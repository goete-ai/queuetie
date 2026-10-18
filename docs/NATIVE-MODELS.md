# Native models: user and executor guide

Queuetie stores a task's exact model request and can interpret it with local
provider code. It does **not** run models or tasks. The five bundled providers
are `codex`, `claude`, `grok`, `kimi` and `deepseek`; none needs a vendor SDK,
client executable, credential or network connection for interpretation. Their
capability tables are dated, packaged observations, not a live supported-model
catalogue. A successful local result is not a service-access promise.

This guide describes the development source, not the unmodified 0.20.1 release.
The package still reports 0.20.1; that number alone cannot identify a reader that
understands native model fields. Do not use an old 0.20.1 reader/writer on these
files. No compatibility mode or reader promise is added.

## Run the maintained examples

Every `bash` block in this guide is one ordered example, exercised by
[documentation tests](../tests/test_model_documentation.py) against a copied
source launcher and an isolated installed CLI built from its sdist. Run in a
**fresh disposable directory**, with `queuetie` on PATH (or a shell function that
calls your absolute source launcher). Set `EXAMPLES` to the absolute path of this
checkout's `docs/examples`, and `PROVIDER_PYTHON` to the interpreter used by that
launcher/installation. These paths may contain spaces or Unicode. The examples
write demonstration tracker files only in that disposable directory.

The tests also execute the linked [provider author workflow](PROVIDER-AUTHORING.md)
and the original newcomer/maintainer scripts. Their evidence is for local
interpretation, not application tests, model inference, or release-gate closure.

## Discover the installation, then interpret a request

```bash
queuetie providers --no-project --no-user-config --no-user-directory --no-entry-points list --json > providers.json
printf ' \t{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}\r\n' > model-spec.txt
queuetie model describe --provider codex --spec-file model-spec.txt --strict --json > codex.json
queuetie model describe --provider claude --spec '{"model":"claude-sonnet-4-6"}' --strict --json > claude.json
queuetie model describe --provider grok --spec '{"model":"grok-4.7","surface":"responses","reasoning_effort":"high"}' --strict --json > grok.json
queuetie model describe --provider kimi --spec '{"model":"kimi-k3","surface":"chat-completions","reasoning_effort":"max"}' --strict --json > kimi.json
queuetie model describe --provider deepseek --spec '{"model":"deepseek-flash","thinking":{"type":"disabled"},"reasoning_effort":"none"}' --strict --json > deepseek.json
queuetie model describe --provider codex --spec 'gpt-5.2-codex' --strict --json > bare.json
queuetie model describe --provider codex --spec '{"model":"gpt-5.2-codex","temperature":0}' --json > invalid-inspection.json
if queuetie model describe --provider codex --spec '{"model":"gpt-5.2-codex","temperature":0}' --strict --json > rejected-stdout.txt 2> rejected.json; then
  echo 'Expected strict rejection' >&2; exit 1
else
  test "$?" -eq 2
fi
```

These names and controls are examples from the **included local contracts**.
They are not recommendations or newly researched service claims. The last two
commands deliberately use a field excluded by the Codex plugin grammar: plain
inspection returns `invalid` as data with exit 0; strict inspection exits 2.
`--strict` requires `valid`, not warning-free, known-to-every-client or live access.

Every provider discovery includes the running package's
`queuetie/provider_plugins/` directory. Source uses
`src/queuetie/provider_plugins/`; an installed wheel uses its own package path.
CWD, `--root`, project/user directories, entry points and disabling optional
sources **cannot replace or suppress that location**. Disabling an individual
bundled candidate leaves it visible. Ordinary help, version, raw tracker reads,
planning and lifecycle operations do not discover providers at all.

`model describe` is standalone by default, even inside a tracker directory.
Supply `--root /absolute/project` deliberately to use that project's provider
configuration and trust scope. `providers` normally discovers a nearby project;
`--no-project` opts out. This distinction matters when reproducing a result.

## Five grammars, not a universal model language

All five accept a bare case-sensitive ASCII model token or a strict JSON object
with required `model`. All reject duplicate decoded keys, unknown fields and
wrong types rather than repairing them. Raw specifications are preserved even
when parsing ignores surrounding JSON whitespace. Model tokens are bounded to
256 ASCII bytes and structured input to 16 open containers; the native request
limit is independently 16,384 decoded UTF-8 bytes.

| Provider | Explicit optional fields and important distinctions | Normative grammar | Closed description schema |
| --- | --- | --- | --- |
| `codex` | `model_reasoning_effort`, `model_reasoning_summary`, `model_verbosity`; effort is a bounded token followed by exact-model capability checks, not a universal effort enum. Codex client settings such as `ultra` (maximum reasoning with proactive subagent delegation, where the account and model support it) are checked against Codex evidence, not against API `reasoning.effort` lists. `/` and `:` segments are opaque model syntax. | [Codex](PROVIDER-CODEX-GRAMMAR.md) | [`queuetie.codex.model.v1`](../src/queuetie/provider_plugins/codex_data/description-schema.json) |
| `claude` | `effort`, `thinking`; `thinking.type=enabled` requires integer `budget_tokens`, while `adaptive`, `disabled` and `between_tools` forbid that budget. Exact-model restrictions still apply. Aliases and `[1m]` remain literal requests. | [Claude](PROVIDER-CLAUDE-GRAMMAR.md) | [`queuetie.claude.model.v1`](../src/queuetie/provider_plugins/claude_data/description-schema.json) |
| `grok` | `surface`, `reasoning_effort`, `max_output_tokens`, `max_tokens`; controls require an explicit `responses` or `chat-completions` surface. Output-token field names are surface-specific, not synonyms. Multi-agent effort is not a universal reasoning-depth scale. | [Grok](PROVIDER-GROK-GRAMMAR.md) | [`queuetie.grok.model.v1`](../src/queuetie/provider_plugins/grok_data/description-schema.json) |
| `kimi` | `surface`, `reasoning_effort`, `thinking.type`, `thinking.keep`; explicit controls require a surface. Platform and Code surfaces differ. `thinking.keep: null` is an explicit value, not omission. | [Kimi](PROVIDER-KIMI-GRAMMAR.md) | [`queuetie.kimi.model.v1`](../src/queuetie/provider_plugins/kimi_data/description-schema.json) |
| `deepseek` | `thinking.type`, `reasoning_effort`; fixed Chat surface, no `surface` input. Contradictory mode/effort intent rejects even for unknown names. Effort aliases and documented gaps remain explicit uncertainty, never silent canonical replacement. | [DeepSeek](PROVIDER-DEEPSEEK-GRAMMAR.md) | [`queuetie.deepseek.model.v1`](../src/queuetie/provider_plugins/deepseek_data/description-schema.json) |

Each provider's `*_data/sources.json` and `capabilities.json` identify the frozen
review and its uncertainties; the grammar links explain all enums, restrictions,
warning codes and omission rules. Updating those facts is a separate reviewed
code/data change, never a parse-time network refresh. The schema files define
shape; literal contract tests additionally check semantic relationships.

The description's `requested` object contains only explicit decoded controls.
`omitted`, `documented_defaults` and `capability_check` are separate observations,
not effective settings to merge into a request. Kimi and DeepSeek also expose
`omitted_paths`. Host `model_resolution.description_schema` identifies the
provider-owned description; its `schema` field must agree. Do not treat the JSON
Schema `$id` (a `urn:`) as that field's value or as a URL to fetch.

All five accept only the non-secret setting `unknown_model_policy`, `warn` by
default or `reject`. An unknown well-formed identifier under `warn` can be valid
with warnings; `reject` makes unknown identity a model error. Neither setting
means every known option/surface is verified, nor does it resolve symbolic aliases.
Known incompatibilities still fail. See [configuration](CONFIG.md).

## Author exact pairs; choose validation deliberately

```bash
queuetie init
queuetie add 01.01 --title 'Locally interpreted request' --model-provider codex --model-spec-file model-spec.txt --model-validation required --json > authored.json
queuetie status 01.01 --json > raw-task.json
queuetie status 01.01 --resolve-model --json > resolved-task.json
queuetie edit 01.01 --title 'Title changed; model request unchanged'
queuetie add 01.02 --title 'Unavailable validator, explicit warning' --model-provider missing_example --model-spec 'literal request' --model-validation auto --json > auto.json
queuetie add 01.03 --title 'Deliberately unchecked' --model-provider missing_example --model-spec '${HOME}; not a command' --model-validation skip --json > skip.json
if queuetie add 01.04 --title 'Must not be published' --model-provider missing_example --model-spec 'literal request' --model-validation required --json > required-stdout.txt 2> required.json; then
  echo 'Expected required-policy rejection' >&2; exit 1
else
  test "$?" -eq 2
fi
queuetie check --models --json > check-warning.json
if queuetie check --strict-models --json > check-stdout.txt 2> check-failed.json; then
  echo 'Expected strict model check failure' >&2; exit 1
else
  test "$?" -eq 2
fi
queuetie edit 01.02 --clear-model
queuetie edit 01.03 --clear-model
queuetie edit 01.01 --unit joint
queuetie edit 01.02 --unit joint
if queuetie check --single-model-units --json > unit-stdout.txt 2> unit-failed.json; then
  echo 'Expected mixed-unit rejection' >&2; exit 1
else
  test "$?" -eq 2
fi
queuetie edit 01.02 --model-provider codex --model-spec-file model-spec.txt --model-validation required
queuetie check --strict-models --single-model-units --generated --json > check-passed.json
queuetie status 01.03 --resolve-model --json > delegated.json
```

The entire `{provider, spec}` pair is atomic. `--clear-model` removes it; stored
`null` is not allowed, though reports use null for absence. Inline, file and stdin
input retain exact decoded Unicode, CRLF and final newlines. The core does not
trim, expand `${HOME}`, evaluate shell text, normalize Unicode, inherit from a
parent/sequence/group, or replace the request with a plugin's canonical spelling.
Only NUL, surrogates, invalid UTF-8, the frozen blank set and native byte/shape
rules limit opaque storage; a provider can impose a stricter grammar.

| Authoring policy | Acceptance of an explicitly submitted pair |
| --- | --- |
| `auto` | Attempt local interpretation; accept `valid` and warn on `unvalidated`; reject `invalid` or `plugin_error`. |
| `required` | Require `valid`, including for identical-pair resubmission and dry runs. Warnings attached to valid results do not fail it. |
| `skip` | Structural checks only; `unchecked/validation_skipped`. No discovery, trust access or worker. Explicit/project skip also bypasses optional user-provider configuration. |

Precedence is built-in `auto` < user < project < explicit flag. This policy applies
only to explicit pair submission, not clear, unrelated edits or lifecycle
operations. Model-free add, restoration and raw inspection never require a
present-day validator. Explicit read resolution ignores authoring policy.
[Authoring](MODEL-VALIDATION.md) describes batch atomicity, previews and conflicts.

A joint unit's exact raw aggregate is `delegate`, `uniform`, `mixed` or `conflict`.
Completed members participate. Mixed/conflicting units are valid tracker data:
they do not change readiness, priority or scheduling. Only the independent
`--single-model-units` policy rejects them; by itself that check is provider-free.
Provider-normalized equality cannot satisfy raw-pair equality. A missing override
delegates the executor's whole choice; it is not a provider/model default.

## Read statuses and failure streams, not English messages

| Resolution status | Stable reason examples | Interpretation |
| --- | --- | --- |
| `not_applicable` | `no_override` | No request; delegation. |
| `unchecked` | `not_requested`, `validation_skipped` | No interpretation was attempted. Ordinary raw views omit resolution entirely. |
| `valid` | null | Trusted selected code accepted the local specification; warnings can remain. |
| `unvalidated` | `provider_missing`, `provider_disabled`, `provider_untrusted` | No available authorized validator; not a rejected specification. |
| `invalid` | `invalid_model_spec` | A functioning plugin rejected the request. |
| `plugin_error` | `invalid_provider_config`, `provider_ambiguous`, `worker_timeout`, `worker_protocol_error` | Configuration/selection/code/worker/result failure, not a model rejection. |

The complete [reason registry](PROVIDER-RESULTS.md) distinguishes stale bindings,
artifact/trust failures, output limits and other causes. Non-valid results have
null descriptions, not an empty successful object. Every resolution says
`validation_scope: "local"`; that label alone does not mean validation ran.

`status/plan/next/select --resolve-model` and non-strict `model describe` return
resolution outcomes as successful inspection data. Selection can already have
changed before interpretation; inspect the returned selection and resolution
separately. `model describe --strict`, rejected authoring, and failed explicit
checks use exit 2 with `model_validation_failed`: JSON stdout is empty and the
complete error report is on stderr. Host interruption is 130. A closed pipe can
produce quiet exit 0 without a complete document; **do not accept exit 0 alone**.
See [the CLI contract](CLI-CONTRACT.md#finalized-model-cli-contract-1606).

`check --models` warns on unvalidated rows but fails invalid/plugin-error rows;
`--strict-models` also fails unvalidated rows. Absent requests remain valid
delegation. `--model-scope live|archived|all` defaults to live; unit checking always
covers complete live units. Structural errors precede model work. Read-only
checks preserve task data and return complete, ordered scope/results, not just
the first error. See [model checks](MODEL-CHECKS.md).

## Lifecycle and executor hand-off

```bash
queuetie add 02.01 --title 'Lifecycle demonstration, not inference' --model-provider codex --model-spec-file model-spec.txt --model-validation required
queuetie done 02.01 --message 'Demonstration lifecycle transition; no model was run.'
queuetie status 02.01 --json > completed.json
queuetie reopen 02.01 --reason 'Continue the demonstration'
queuetie remove 02.01
queuetie check --models --model-scope archived --json > archived.json
queuetie restore 02.01
queuetie status 02.01 --resolve-model --json > restored.json
queuetie status 01.01 --resolve-model --json > resolved-task.json
"$PROVIDER_PYTHON" "$EXAMPLES/model_executor.py" resolved-task.json > executor.json
queuetie check --strict-models --generated
```

Completion, reopening, archival/removal and unchanged restoration preserve the
raw pair without provider execution. Archived resolution means **current** local
interpretation of a past request, not historical validation or evidence of what
ran. Descriptions/statuses/provenance are never persisted as another task-model
authority. DONE records caller-supplied evidence, not inferred execution.

The [executor example](examples/model_executor.py) reads one complete addressed
status envelope. It distinguishes delegation, refusal and an explicit request
eligible for the executor's **next policy review**; it never launches a process
or model. It checks the local status, loaded provider/API/schema identity, raw
request agreement and host provenance; unknown schemas fail closed. It hashes the
observed input document to identify the hand-off, not as a live revision token.

A production executor must bind its decision to its own captured task/definition
revision and recheck freshness before executing. An inspection report is not a
reservation or authorization capability. Evaluate warnings and supported schemas,
map only explicitly requested controls through an allowlisted integration, keep
credentials out of tracker/validator inputs, and record the **actual** provider,
model, settings, intentional substitutions and results separately. Never merge
`documented_defaults`, silently fallback, or concatenate raw/derived text into a
shell command. [The executor contract](MODEL-EXECUTOR-CONTRACT.md) is normative.

Host provenance is separate from provider-owned description data. It identifies
selection/source, candidate/artifact hashes and declared helpers/resources,
loaded versions, non-secret configuration fingerprints, trust observation,
interpreter/install identity and available worker observations. It is not a
signature, complete dependency attestation, safety proof or service receipt.
Invocation-local reuse retains exact requests and rechecks captured configuration,
artifact and authority; no persistent cache or implicit refresh is created.
Authoring checks again at publication without running providers under writer locks.

## Limits and wrong-environment troubleshooting

[Worker budgets](PROVIDER-LIMITS.md) default to 5 seconds per request, 1 MiB per
complete worker reply, 65,536 incidental bytes per stream and description depth
32. User ceilings may be deliberately adjusted within hard maxima; projects can
only tighten them. The combined host resolution/provenance has its own 1 MiB
bound. Failures are typed, not silently truncated valid results. Complete catalogue
reports still cover every selected row; bounded invocation retention is not a
fixed global output cap. See [bounded work](MODEL-WORK-BOUNDS.md).

When discovery differs from expectations, read `providers list --json` in the
**same interpreter and project scope** as the failing command. It reports the
executable, environment, mandatory bundled location, candidates and diagnostics.
A source wrapper's private environment, another shell's installed CLI and an
editable environment are distinct installations. Installing a plugin in one
does not make it visible in the others. An absent/corrupt bundled directory needs
a repaired installation, not a project directory override.

For external plugins, listing/installation/binding is not approval. Review exact
source and declared files, approve that fingerprint in user-controlled storage,
and explicitly bind replacements or duplicates. Stale, disabled, ambiguous or
untrusted bindings never fall back. A changed file, helper, configuration or trust
record requires a new explicit attempt/review, not a wider trust bypass. Check
relative XDG/HOME paths, permissions, captured `--root`, entry-point interpreter
and disabled candidates before diagnosing a missing provider. [Discovery](PROVIDER-DISCOVERY.md),
[configuration](CONFIG.md), [trust](PROVIDER-TRUST.md) and
[authoring](PROVIDER-AUTHORING.md) give the detailed boundaries.

Bundled interpretation and basic installs require no model dependencies or live
services; building/installing offline still requires a local build backend and
local distribution inputs. Optional external providers must obey the same offline
contract, but approved Python has the OS user's privileges: the worker is fault
containment, **not a security sandbox**. No model execution, arbitrary workflow
scripting, credentials, automatic installation/update or current-model promise is
introduced. The [coverage crosswalk](MODEL-COVERAGE.md) identifies regression
owners without declaring G22.1, group 23 or platform gates complete.
