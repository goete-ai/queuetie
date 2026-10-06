# Kimi provider: examples and installation qualification (20.03)

Task **20.03** supplies documented examples and an executable qualification
workflow for the bundled Kimi plugin through source, a fresh wrapper and an
isolated installed wheel. The [grammar and captured review](PROVIDER-KIMI-GRAMMAR.md),
[public plugin](PROVIDER-KIMI.md), independent literal fixtures and closed
description schema define the contract. Capability revision
**`kimi-capabilities-2026-10-05.1`** identifies a dated local review with explicit
uncertainties. The workflow uses that packaged evidence without refreshing a
catalogue, loading vendor software or contacting a model service.

This guide describes maintained checks and how to reproduce their evidence.
Actual execution commands, outcomes and tested source identities belong in the
delivery report. The [G20.1 acceptance crosswalk](PROVIDER-KIMI-ACCEPTANCE.md)
combines the member requirements with the separate supplied-root generated-view
check. The managing daemon owns tracker transitions; other provider sequences
and platform/release gates remain separate.

## Supported syntax

Use a bare model token or a strict JSON object with required `model`. Tokens
match `[A-Za-z0-9][A-Za-z0-9._-]*`, are at most 256 ASCII bytes and retain case.
Only outer ASCII space, tab, CR and LF are ignored when interpreting the string;
the exact original text remains authoritative. Bare JSON scalars such as `123`,
`null` or `true` take the JSON path and reject because they are not objects.
Model-only JSON objects leave every optional field omitted.

| Optional field | Exact grammar | Meaning and restrictions |
| --- | --- | --- |
| `surface` | `chat-completions`, `responses`, `messages`, `code-chat-completions`, `code-messages` | Never inferred; required whenever effort or thinking is supplied. The last two identify the separate Code product. |
| `reasoning_effort` | `low`, `high`, `max` | Local lexical vocabulary; reviewed compatibility depends on the exact model and surface. |
| `thinking.type` | `enabled`, `disabled` | Optional member of a nonempty `thinking` object; generation intent. |
| `thinking.keep` | JSON null or `"all"` | Optional member of that object; prior-turn reasoning retention, distinct from generation and effort. |

The complete raw string is limited to **16,384 UTF-8 bytes**, including padding;
JSON container nesting is limited to **16 levels**. Actual NUL and surrogate
characters reject. Objects are closed, including the nested thinking object.
Malformed JSON, duplicate decoded keys at any depth, nonfinite values, unknown
fields, wrong exact JSON types and known incompatible combinations reject the
whole specification. A supplied `thinking` must contain at least `type` or
`keep`; null, arrays and an empty object are invalid. No field, spelling, default
or symbolic target is inserted, coerced, clamped or dropped.

This is a local model-selector language. API request inputs, sampling and token
budgets, nested wire fields such as `reasoning` or `output_config`, credentials,
endpoints, shell expressions and vendor-client configuration are excluded.
Accepted local intent on a surface with incomplete protocol evidence does not
assert that a vendor API accepts the same JSON shape. The
[normative grammar](PROVIDER-KIMI-GRAMMAR.md) records the exact capability matrix,
error precedence, reviewed source observations and deliberate uncertainties.

## Documented examples

The maintained scenario runs all **35** rows below through strict and non-strict
standalone description, required task authoring, raw inspection and explicitly
resolved inspection in each launch mode. The first seven rows are the plugin's
exact exported examples. Fifteen examples are accepted under default policy;
twenty are rejected. Expected complete descriptions, diagnostic codes and error
kinds come from the independent frozen contract, rather than the runtime parser
being tested.

| Example ID | Exact raw specification | Default-policy outcome |
| --- | --- | --- |
| bare | `kimi-k3` | Valid; no warnings; surface and all controls remain omitted. |
| effort | `{"model":"kimi-k3","surface":"chat-completions","reasoning_effort":"max"}` | Valid; no warnings; max remains explicitly requested. |
| keep-null | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":null}}` | Valid; no warnings; keep-null remains supplied and thinking-type remains omitted. |
| full-thinking | `{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled","keep":"all"}}` | Valid; no warnings; both reviewed thinking fields are explicit. |
| partial-thinking | `{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled"}}` | Valid; `kimi.conflicting_documentation`, then `kimi.unverified_capabilities`; keep remains omitted. |
| symbolic | `{"model":"kimi-for-coding","surface":"code-messages","reasoning_effort":"high"}` | Valid; `kimi.symbolic_model`, then `kimi.unverified_capabilities`; selector and effort remain unchanged. |
| unknown | `kimi-future-2099` | Valid; `kimi.unknown_model`; no capabilities are inferred from the name. |
| chat-only | `{"model":"kimi-k3","surface":"chat-completions"}` | Valid; no warnings; effort stays omitted despite the separately documented max default. |
| responses-effort | `{"model":"kimi-k3","surface":"responses","reasoning_effort":"max"}` | Valid; `kimi.unverified_capabilities`; the Chat effort profile is not copied to Responses. |
| messages-thinking | `{"model":"kimi-k3","surface":"messages","thinking":{"type":"disabled"}}` | Valid; `kimi.unverified_capabilities`; local intent does not invent a Messages wire mapping. |
| code-chat | `{"model":"k3","surface":"code-chat-completions","reasoning_effort":"high"}` | Valid; `kimi.symbolic_model`, then `kimi.unverified_capabilities`; Code target and controls remain unresolved. |
| messages-conflict | `{"model":"kimi-k2.6","surface":"messages","reasoning_effort":"high"}` | Valid; `kimi.conflicting_documentation`, then `kimi.unverified_capabilities`; the captured Messages listings disagree. |
| uncertain-combination | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"type":"disabled","keep":"all"}}` | Valid; `kimi.unverified_combination`, then `kimi.unverified_capabilities`; the recommendation is not promoted into a prohibition. |
| keep-only-conflict | `{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"keep":"all"}}` | Valid; `kimi.conflicting_documentation`, then `kimi.unverified_capabilities`; thinking-type remains omitted. |
| unknown-controls | `{"model":"kimi-future-2099","surface":"chat-completions","reasoning_effort":"max","thinking":{"type":"disabled","keep":null}}` | Valid; `kimi.unknown_model`, then `kimi.unverified_capabilities`; every supplied control path is unverified. |
| invalid-token | `bad!` | Invalid; `kimi.model_identifier`. |
| duplicate | `{"model":"kimi-k3","model":"kimi-k2.6"}` | Invalid; `kimi.duplicate_option`. |
| escaped-duplicate | `{"model":"kimi-k3","mo\u0064el":"kimi-k3"}` | Invalid; `kimi.duplicate_option` after decoding the escaped key. |
| nested-duplicate | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":null,"keep":"all"}}` | Invalid; `kimi.duplicate_option`; no nested last-value-wins rule. |
| nested-escaped-duplicate | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"type":"enabled","ty\u0070e":"enabled"}}` | Invalid; `kimi.duplicate_option`, including equal values under decoded aliases. |
| unsupported | `{"model":"kimi-k2.6","surface":"chat-completions","reasoning_effort":"max"}` | Invalid; `kimi.unsupported_effort`; K2.6 Chat does not inherit the K3 effort vocabulary. |
| unsupported-surface | `{"model":"kimi-k2.6","surface":"responses"}` | Invalid; `kimi.unsupported_surface`. |
| unsupported-thinking | `{"model":"kimi-k3","surface":"chat-completions","thinking":{"type":"enabled"}}` | Invalid; `kimi.unsupported_thinking`; a K3 Chat thinking object is not silently removed. |
| unsupported-keep | `{"model":"kimi-k2.7-code","surface":"chat-completions","thinking":{"type":"enabled","keep":null}}` | Invalid; `kimi.unsupported_keep`; null is not changed to all. |
| missing-surface | `{"model":"kimi-k3","reasoning_effort":"high"}` | Invalid; `kimi.surface_required`. |
| wrong-type | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":null}` | Invalid; `kimi.option_type`; thinking must be an object. |
| empty-thinking | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{}}` | Invalid; `kimi.empty_thinking`. |
| wrong-keep | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":"null"}}` | Invalid; `kimi.keep_value`; the string null is not JSON null. |
| boolean-keep | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":false}}` | Invalid; `kimi.option_type`; a boolean is not a keep value. |
| unknown-setting | `{"model":"kimi-k3","temperature":0}` | Invalid; `kimi.unknown_option`. |
| unknown-thinking | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"budget_tokens":1024}}` | Invalid; `kimi.unknown_option`; nested thinking is also closed. |
| nonfinite | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"keep":Infinity}}` | Invalid; `kimi.invalid_json`. |
| trailing-json | `{"model":"kimi-k3"} {}` | Invalid; `kimi.invalid_json`; trailing material is not ignored. |
| effort-alias | `{"model":"kimi-k3","surface":"chat-completions","reasoning_effort":"xhigh"}` | Invalid; `kimi.effort_value`; client effort aliases are not normalized. |
| thinking-type | `{"model":"kimi-k2.6","surface":"chat-completions","thinking":{"type":"auto"}}` | Invalid; `kimi.thinking_value`. |

Warnings and strict failure have different meanings. With default
`unknown_model_policy="warn"`, a well-formed unknown name can be locally valid
with warnings, including under `--strict`. The explicit `"reject"` policy
rejects unknown exact names. It still accepts known symbolic selectors and known
model/surface combinations carrying unresolved capability warnings; it does not
resolve targets or require every capability to be verified. Known incompatible
surfaces and controls reject under either policy.

Descriptions retain supplied fields in `requested`, omitted top-level keys in
`omitted`, and missing control paths in `omitted_paths`. For `keep-null`, the
thinking object stays exactly `{"keep":null}`: `omitted` is
`["reasoning_effort"]`, and `omitted_paths` is
`["reasoning_effort","thinking.type"]`. The separate sourced
`documented_defaults` observation does not insert `thinking.type="enabled"`.
Likewise, `effort` and `chat-only` remain distinct requests even though max is the
captured K3 Chat default. Bare/model-only, non-Chat, symbolic and unknown profiles
have no documented defaults in this revision.

`documented_options` and `unverified_options` partition only supplied control
paths, including nested thinking members, in fixed order. No omitted path is
classified as supplied. `service_verified`, `effective_defaults_resolved` and
`alias_resolved` remain literal false in every successful description, including
known models and requests without warnings.

## Standalone description and exact text

For an installed console script:

```sh
queuetie model describe --provider kimi --spec 'kimi-k3' --strict --json
queuetie model describe --provider kimi --spec 'kimi-future-2099' --strict --json
queuetie model describe --provider kimi --spec 'bad!' --json
# Expected exit 2: strict resolution rejects the same invalid specification.
queuetie model describe --provider kimi --spec 'bad!' --strict --json
```

From the source root, replace `queuetie` with
`PYTHONPATH=src python3 -B -m queuetie`. From another directory use an absolute
source path, for example `PYTHONPATH=/absolute/checkout/src python3 -B -m queuetie`.
The executable source wrapper is `/absolute/checkout/queuetie`. It creates its
local environment on first use; later invocations reuse it. The verifier below
prepares each launch mode independently and runs from outside the checkout.

Non-strict description reports invalid syntax as data with exit 0. Strict
failure exits 2 with `model_validation_failed`, the original pair and the full
resolution in error details, JSON on stderr and empty stdout. Successful JSON
envelopes use stdout and empty stderr. Each envelope contains ASCII-safe
reversible escaping and exactly one trailing newline. Captured worker output
cannot corrupt these streams. Invalid specifications carry
`invalid` / `invalid_model_spec`; invalid provider settings carry
`plugin_error` / `invalid_provider_config`. Both have null descriptions.

Inline, file and stdin inputs preserve the exact decoded text. This file uses
escaped keys, an explicit nested null, reversed field order, leading space/CRLF
and trailing tab/space:

```sh
printf ' \r\n%s\t ' '{"thinking":{"ke\u0065p":null},"surface":"chat-completions","mo\u0064el":"kimi-k2.6"}' > request.txt
queuetie model describe --provider kimi --spec-file request.txt --strict --json
queuetie model describe --provider kimi --spec-file - --strict --json < request.txt
```

The scenario compares the original raw string and every returned description
value. It does not reconstruct raw input from decoded `requested` fields.
Independent workers must agree on deterministic descriptions, diagnostics and
selected artifact identity. Worker PIDs, invocation IDs and timing observations
are actual per-execution provenance, and are not required to stay constant.

Standalone description without `--root` does not find a tracker or load project
configuration from CWD. Explicit `--root /absolute/project` deliberately selects
that project's configuration. The workflow uses an unrelated CWD and a separate
project root containing spaces and Unicode, verifies that discovery still finds
the running package's Kimi provider, and checks that standalone description
leaves both locations and user state unchanged after any wrapper bootstrap.

## Task authoring, inspection and configuration

Use a disposable project for these examples:

```sh
queuetie --root /absolute/project init
queuetie --root /absolute/project add 01.01 --title 'Implement request' \
  --model-provider kimi --model-spec 'kimi-k3' --model-validation required --json
queuetie --root /absolute/project status 01.01 --json
queuetie --root /absolute/project status 01.01 --resolve-model --json
```

Required authoring of every invalid example leaves catalogue, state and journal
bytes unchanged. An explicit `--model-validation skip` can store malformed Kimi
syntax when the host raw pair is structurally valid. It reports
`unchecked` / `validation_skipped`, never validation success. Raw inspection
stays provider-free and preserves the exact pair. Later resolved inspection can
report invalid syntax as data. Derived descriptions are not persisted as a
second authority and do not choose or execute tasks.

The only provider setting, in a disposable project's `queuetie.toml`, is:

```toml
schema = 1
[providers.settings.kimi]
unknown_model_policy = "reject"
```

`"warn"` is the omitted default. The configuration phase checks unknown-name
rejection, known models, symbolic Code selectors and known requests with
unverified controls under `"reject"`. It also checks that a documented
incompatibility rejects under that policy. Wrong policy strings, wrong value
types and unknown provider settings fail before specification parsing; the
scenario exercises description and required edits under each failure and proves
that failed edits do not publish. Malformed TOML is a host `invalid_data` error,
not Kimi syntax failure.

Ordinary raw status and inventory, a title-only edit, completion and
structural/generated checking on the disposable tracker remain provider-free,
even when optional external code and provider settings are broken. These
disposable operations do not alter the delivered project's own tracker.

## Bundled and external selection

`queuetie providers list --provider kimi --json` reports actual candidate IDs.
Every provider discovery includes the running installation's bundled root,
regardless of CWD, project root or optional locations. An external copy of
`kimi.py`, its declaration and the three data files does not inherit bundled
trust or silently displace an eligible bundled candidate.

Selection and code authorization are separate. A project binding has this
shape, using the complete candidate ID copied from the real inventory:

```toml
[providers.bindings]
kimi = "file:<64 lowercase hex digits from the actual candidate ID>"
```

This placeholder describes the field; it is not a usable candidate ID. Binding
an untrusted external copy returns `unvalidated` / `provider_untrusted`, starts
no worker and makes required authoring reject without publication.

Review a deliberately selected external candidate with
`providers show kimi --candidate ID --review --json`, then authorize only its
reviewed artifact with
`providers approve kimi --candidate ID --fingerprint SHA256 --json`.
IDs and fingerprints depend on real paths and bytes. Review source and declared
resources before approval, using the actual identities returned in that scope.
These commands authorize local interpretation code; they do not grant vendor
account access. See [provider administration](PROVIDER-ADMINISTRATION.md) for
complete review, approval and revocation syntax.

Once both candidates are eligible and trusted, selection without a binding is
ambiguous. An explicit external binding resolves from `file` with
`pinned_artifact` authorization. An explicit bundled binding or invocation
`--candidate` resolves from `bundled` with `bundled_installation` authorization.
Disabling a bound candidate, changing an approved artifact or revoking its pin
fails without falling back. Disabled bundled candidates remain visible.

The scenario exercises these transitions through real discovery, metadata-only
inspection, review, approval, binding, disabling, artifact change and revocation.
Provenance connects the selected candidate, all five captured files with exact
sizes/digests, artifact fingerprint, configuration fingerprint, authorization,
runtime API/plugin/schema identity, actual worker PID and cleanup. The shared
[registry](PROVIDER-REGISTRY.md), [configuration](PROVIDER-CONFIGURATION.md) and
[trust](PROVIDER-TRUST.md) rules apply without a Kimi-specific selection branch.

## Reproduce the qualification

Use Python 3.11 or newer, POSIX process support, Git and Bash. The selected
interpreter needs locally available build tools from `requirements-dev.txt`
for wrapper/wheel qualification. Use a credential-free environment and private
HOME/XDG locations. Trust validation rejects unsafe writable ancestors; prepare
safe disposable state without weakening that check.

From the delivered source root, with new output paths:

```sh
python3 -B scripts/verify_kimi_provider.py --output /tmp/qt-kimi-evidence
python3 -B scripts/test.py --pattern 'test_kimi*.py' --json-report /tmp/qt-kimi-tests.json
# These focused interpreter and captured-worker checks use only the standard library.
python3 -B -S scripts/test.py --pattern test_kimi_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_kimi_provider*.py'
```

The verifier refuses to overwrite an existing evidence directory. Its default
`--mode all` runs every launch mode. For diagnosis, `--mode source`,
`--mode wrapper` or `--mode wheel` selects one; a single mode supplies no evidence
for the others. Do not add `-S` to the full `test_kimi*.py` pattern or the
installation verifier, because it hides the local distribution build backend.

| Mode | Real launch and installation boundary |
| --- | --- |
| source | Copied source tree, selected Python with `-B -m queuetie` and an explicit source path. |
| wrapper | Executable copied wrapper with no prior `.venv`, offline bootstrap, complete scenario and verification of environment reuse. |
| wheel | Verified sdist, wheel built from its extraction, fresh venv, `pip install --no-index --no-deps`, and console-script execution outside source without a source `PYTHONPATH`. |

Each mode executes the same **243 CLI commands** across standalone description,
authoring, configuration, bindings, corpus and ordinary-command phases. Its
direct SDK probe independently replays all **378** frozen cases (**115**
accepted, **263** rejected). All **355** transport-eligible cases execute twice
through the six public conformance suites: **710 fresh worker attempts per
mode**. The remaining **23** direct-only cases are explicitly mapped in the
[conformance index](../tests/fixtures/provider_kimi/conformance-index.json).
They contain intentionally invalid raw/configuration values that cannot cross
the host transport. They are exercised directly and are not skipped tests.

Every successful description is compared against complete independent expected
JSON, the closed schema and cross-field presence, capability, default and
provenance invariants. Negative cases retain exact error kinds and ordered
diagnostic codes/messages/severities, with null descriptions. All returned JSON
is checked for exact types, finite numbers, valid Unicode and lossless encoding;
duplicate object members in persisted receipts reject. Conformance digests must
match full expected wire values, rather than merely agreeing with another run.
The direct probe also verifies public examples, provider identity, package origin
and exact bytes/sizes/digests of the module, declaration and three data files.

Evidence records exact setup and CLI argv, CWDs, exits, stdout/stderr, source
fingerprints, package/build origins, process guard receipts and corpus outcomes.
Failure reports preserve partial observations; successful qualification requires
every planned command and case. The reviewer derives required exit statuses from
scenario labels and independent expectations and compares them with recorded
expectations and actual exits. Missing or duplicate receipts, altered full JSON,
wrong artifact identities, absent positive controls and incomplete launch
coverage reject. Maintained tests mutate detached reports from real execution
to exercise those rejection paths. Source inputs and installed package bytes
must remain unchanged during qualification.

## Offline and verification scope

The harness uses an allowlisted environment without provider credentials and
disposable HOME/configuration/state. Positive-controlled test audit hooks deny
host network activity. During actual captured worker import and parsing,
additional controls deny environment reads, network, undeclared file access and
subprocesses. Provider source and package data are not patched to satisfy these
guards. Ordinary commands and metadata-only discovery are separately checked
for absence of provider execution. Wrapper and wheel environments must have no
optional vendor SDK; interpretation needs no Kimi client executable.

These finite checks establish local syntax, captured-capability handling and
packaging behavior in the environment actually exercised. They do not establish
a security sandbox, live account/service access, inference, effective defaults,
symbolic target resolution or unexecuted platform behavior. **G20.1** retains its
own integrated acceptance scope and supplied-root generated-view requirement.
Other provider sequences, **07.01/G07.1** and later integration/release gates
remain separate work. No workflow report changes tracker state or completes
downstream work.
