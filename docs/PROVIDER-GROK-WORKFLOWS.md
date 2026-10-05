# Grok provider: examples and installation qualification (19.03)

Task **19.03** supplies executable source, fresh-wrapper and isolated-wheel
qualification for the bundled Grok plugin. The [grammar](PROVIDER-GROK-GRAMMAR.md),
[implementation](PROVIDER-GROK.md), independently authored fixtures and closed
description schema remain the contract. Capability revision
**`grok-capabilities-2026-10-04.1`** is a dated local review, not a live catalogue.
The [G19.1 group acceptance crosswalk](PROVIDER-GROK-ACCEPTANCE.md) reuses these
19.03 workflows alongside the grammar/runtime checks and the separate current-root
`check --generated`. This guide supplies the workflow portion of that evidence;
the managing daemon owns tracker transitions and whole-project status.

## Supported syntax

Use a bare model token or a strict JSON object with required `model`. A token
matches `[A-Za-z0-9][A-Za-z0-9._-]*`, is at most 256 ASCII bytes, and retains
case. Only outer ASCII space, tab, CR and LF are ignored for interpretation;
the exact original string is retained. Bare JSON scalars such as `123`, `null`
or `true` take the JSON path and reject because they are not objects. For
example, `{"model":"123"}` instead requests the unknown model token `123`.

| Optional key | Accepted grammar | Meaning and restrictions |
| --- | --- | --- |
| `surface` | `responses` or `chat-completions` | Never inferred. Required when any other control is supplied. |
| `reasoning_effort` | `none`, `low`, `medium`, `high`, `xhigh` | Grammar vocabulary only; intersected with the exact model's reviewed restrictions. Multi-agent effort has `agent-count` semantics. |
| `max_output_tokens` | JSON integer from 1 through 2147483647 | Requires `responses`; local interchange bound, not a verified service allowance. |
| `max_tokens` | JSON integer from 1 through 2147483647 | Requires `chat-completions`; local interchange bound, not a verified service allowance. |

The entire raw input is limited to 16384 UTF-8 bytes and JSON container nesting
to 16 levels. Only the fields above and `model` are accepted. Malformed JSON,
duplicate decoded keys at any depth, nonfinite values, unlisted keys, wrong
exact types and known unsupported combinations reject the whole request.
Token counts must use integer JSON lexemes: booleans, `1.0`, `1e0` and `"1"`
are not integers for this grammar. Both token spellings together reject.
No field, effort, spelling, alias or default is substituted, clamped or dropped.

`reasoning_effort` is a plugin-owned key. This structured string is not an xAI
HTTP request, SDK invocation or shell command. Nested wire fields such as
`reasoning`, execution inputs such as `messages`, and settings such as
`agent_count`, `temperature`, `api_key` or `base_url` are not accepted.
The [normative grammar](PROVIDER-GROK-GRAMMAR.md) records exact model rows,
ordered errors, source references and deliberately unverified capabilities.

## Documented examples

The maintained scenario runs all **27** rows below through strict and
non-strict standalone description, required task authoring, raw inspection and
explicitly resolved inspection in all three launch modes. The first six inputs
are the plugin's exact exported examples. Expected complete descriptions and
diagnostic codes come from the independent frozen reference, not the runtime
parser being tested.

| Example ID | Exact raw specification | Default-policy outcome |
| --- | --- | --- |
| bare | `grok-4.7` | Valid; no warnings; every control remains omitted. |
| effort | `{"model":"grok-4.7","surface":"responses","reasoning_effort":"high"}` | Valid; no warnings; explicit documented effort is retained. |
| multi-agent | `{"model":"grok-4.20-multi-agent","surface":"responses","reasoning_effort":"low"}` | Valid; no warnings; effort means agent count. |
| chat | `{"model":"grok-4.7","surface":"chat-completions","max_tokens":512}` | Valid; `grok.unverified_capabilities` for surface and token allowance. |
| redirect | `grok-3` | Valid; `grok.symbolic_model`; no redirect target is chosen. |
| unknown | `{"model":"grok-future-2099","surface":"responses","max_output_tokens":512}` | Valid; `grok.unknown_model`, then `grok.unverified_capabilities`. |
| responses-only | `{"model":"grok-4.7","surface":"responses"}` | Valid; no warnings; effort remains omitted. |
| response-tokens | `{"model":"grok-4.7","surface":"responses","max_output_tokens":512}` | Valid; `grok.unverified_capabilities` for token allowance. |
| chat-effort | `{"model":"grok-4.7","surface":"chat-completions","reasoning_effort":"high"}` | Valid; `grok.unverified_capabilities`; reviewed model effort does not prove this surface. |
| redirect-controls | `{"model":"grok-3","surface":"responses","reasoning_effort":"none"}` | Valid; `grok.symbolic_model`, then `grok.unverified_capabilities`. |
| token-maximum | `{"model":"grok-4.7","surface":"responses","max_output_tokens":2147483647}` | Valid; `grok.unverified_capabilities`; local JSON bound, not a service maximum. |
| effort-xhigh | `{"model":"grok-4.7","surface":"responses","reasoning_effort":"xhigh"}` | Valid; no warnings; exact Grok 4.7 row allows this effort. |
| invalid-token | `bad!` | Invalid; `grok.model_identifier`. |
| duplicate | `{"model":"grok-4.7","model":"grok-4.6"}` | Invalid; `grok.duplicate_option`. |
| escaped-duplicate | `{"model":"grok-4.7","mo\u0064el":"grok-4.7"}` | Invalid; `grok.duplicate_option` after decoding the escaped key. |
| unsupported | `{"model":"grok-4.5","surface":"responses","reasoning_effort":"xhigh"}` | Invalid; `grok.unsupported_effort`; no service coercion is represented as honored. |
| unsupported-surface | `{"model":"grok-4.20-multi-agent","surface":"chat-completions"}` | Invalid; `grok.unsupported_surface`. |
| missing-surface | `{"model":"grok-4.7","reasoning_effort":"high"}` | Invalid; `grok.surface_required`. |
| wrong-surface | `{"model":"grok-4.7","surface":"responses","max_tokens":512}` | Invalid; `grok.wrong_surface_option`. |
| both-token-spellings | `{"model":"grok-4.7","surface":"responses","max_tokens":512,"max_output_tokens":512}` | Invalid; `grok.wrong_surface_option`; no token spelling is dropped. |
| wrong-type | `{"model":"grok-4.7","surface":"responses","reasoning_effort":null}` | Invalid; `grok.option_type`. |
| fractional-tokens | `{"model":"grok-4.7","surface":"responses","max_output_tokens":512.0}` | Invalid; `grok.option_type`; integer lexeme required. |
| boolean-tokens | `{"model":"grok-4.7","surface":"responses","max_output_tokens":true}` | Invalid; `grok.option_type`; a JSON boolean is not an integer. |
| unknown-setting | `{"model":"grok-4.7","temperature":0}` | Invalid; `grok.unknown_option`. |
| nonfinite | `{"model":"grok-4.7","surface":"responses","max_output_tokens":Infinity}` | Invalid; `grok.invalid_json`. |
| trailing-json | `{"model":"grok-4.7"} {}` | Invalid; `grok.invalid_json`. |
| unsupported-chat-effort | `{"model":"grok-4.5","surface":"chat-completions","reasoning_effort":"xhigh"}` | Invalid; `grok.unsupported_effort`; known effort restrictions apply even on an unverified surface. |

Warnings are distinct from strict failure. With the default
`unknown_model_policy="warn"`, a well-formed unknown model can be locally valid
with warnings, including under `--strict`. Setting `unknown_model_policy="reject"`
rejects unknown exact names. It does not reject every unverified capability or
resolve a known redirect; it is a name policy, not fully verified execution.
Known incompatible surfaces and efforts reject under either policy. Grok 4.5
`xhigh` is not silently turned into `high`.

Descriptions retain supplied fields in `requested`, their ordered complement
in `omitted`, and sourced observations in `documented_defaults`. The latter do
not become effective request values. `documented_options` and
`unverified_options` partition only supplied optional fields. The flags
`service_verified`, `effective_defaults_resolved` and `alias_resolved` remain
literal false in every successful result, including known names and explicit
documented controls.

## Standalone description and exact text

For an installed console script:

```sh
queuetie model describe --provider grok --spec 'grok-4.7' --strict --json
queuetie model describe --provider grok --spec 'grok-3' --strict --json
queuetie model describe --provider grok --spec 'bad!' --json
# Expected exit 2: strict resolution rejects the same invalid specification.
queuetie model describe --provider grok --spec 'bad!' --strict --json
```

From the source root, replace `queuetie` with
`PYTHONPATH=src python3 -B -m queuetie`. From another directory use an absolute
source path, for example `PYTHONPATH=/absolute/checkout/src python3 -B -m queuetie`.
The executable fresh wrapper is `/absolute/checkout/queuetie`; it creates and
owns its local environment. The complete verifier below prepares each launch
mode independently and executes outside the checkout.

Non-strict description reports invalid syntax as data with exit 0. Strict
failure returns exit 2 with `model_validation_failed`, the original pair and
full resolution in error details, JSON on stderr and empty stdout. Successful
envelopes use JSON on stdout and empty stderr. The version-1 envelope uses
ASCII-safe reversible escaping and exactly one trailing newline. Captured
worker output cannot corrupt these streams. Invalid specifications carry
`invalid` / `invalid_model_spec`; invalid provider settings carry
`plugin_error` / `invalid_provider_config`, both with null descriptions.

Inline, file and stdin inputs preserve the exact decoded text:

```sh
printf ' \r\n%s\t ' '{"reasoning_effort":"hi\u0067h","surface":"responses","mo\u0064el":"grok-4.7"}' > request.txt
queuetie model describe --provider grok --spec-file request.txt --strict --json
queuetie model describe --provider grok --spec-file - --strict --json < request.txt
```

The scenario also checks escaped JSON keys and values, reversed property order,
leading space/CRLF and trailing tab/space. It compares original raw text and
every returned description value rather than reconstructing the input from
`requested`. Independent workers must agree on descriptions, diagnostic values
and selected artifact identity. Worker PIDs, invocation IDs and timing
observations are real per-execution data and are not required to be constant.

Standalone description without `--root` does not load project configuration or
find or initialize a tracker. An explicit `--root /absolute/project` deliberately
uses that project's configuration. The workflow runs from an unrelated CWD
against a different project root containing spaces and Unicode, and checks that
standalone use leaves both locations and user state unchanged.

## Task authoring, inspection and configuration

Use a disposable project for these examples:

```sh
queuetie --root /absolute/project init
queuetie --root /absolute/project add 01.01 --title 'Implement request' \
  --model-provider grok --model-spec 'grok-4.7' --model-validation required --json
queuetie --root /absolute/project status 01.01 --json
queuetie --root /absolute/project status 01.01 --resolve-model --json
```

Required authoring of every documented invalid example must leave catalogue,
state and journal bytes unchanged. An explicit `--model-validation skip` can
store malformed Grok syntax when the host's raw pair is structurally valid;
that reports `unchecked` / `validation_skipped`, never validation success.
Raw inspection stays provider-free and preserves the exact pair. A later
resolved inspection can report invalid syntax as data. Derived descriptions
are not persisted as a second authority and do not select or execute tasks.

The only declared provider setting, in a disposable project's `queuetie.toml`, is:

```toml
schema = 1
[providers.settings.grok]
unknown_model_policy = "reject"
```

`"warn"` is the default. The configuration phase also accepts a known redirect
and a known name with unverified Chat Completions controls under `"reject"`;
neither uncertainty is misreported as an unknown identifier.
Wrong policy strings, wrong value types and unknown
provider settings fail before model parsing. The workflow exercises standalone
description and required edits under those broken settings, and checks that
failed edits do not publish. Malformed TOML is a host `invalid_data` error,
not Grok syntax failure. Ordinary raw status/inventory, a title edit, completion
and structural/generated checking on the disposable project remain provider-free
even with broken external code and provider settings.

## Bundled and external selection

`queuetie providers list --provider grok --json` reports exact candidate IDs.
An external copy of `grok.py`, its declaration and all three data files does
not acquire the installation's bundled trust. Discovery always includes the
running package's bundled root, irrespective of CWD or project root; an
untrusted external copy cannot silently displace its eligible bundled candidate.

Selection and code authorization are separate. A project binding has this shape,
using a complete candidate ID copied from that project's real inventory:

```toml
[providers.bindings]
grok = "file:<64 lowercase hex digits from the actual candidate ID>"
```

The placeholder above is explanatory and is not a valid candidate ID. Binding
an untrusted external copy returns `unvalidated` / `provider_untrusted`, starts
no worker and causes required authoring to reject without publication.

Review a deliberately selected external candidate with
`providers show grok --candidate ID --review --json`, then authorize only the
reviewed artifact with
`providers approve grok --candidate ID --fingerprint SHA256 --json`.
IDs and fingerprints depend on paths and bytes; do not reuse illustrative
identities or blindly approve arbitrary discovered code. These commands concern
local validation code, not a vendor account. See [administration](PROVIDER-ADMINISTRATION.md)
for the complete review, approval and revocation syntax.

After approval, two eligible trusted candidates without a binding remain
ambiguous. An explicit external binding resolves from `file` with
`pinned_artifact` authorization. An explicit bundled binding or invocation
override resolves from `bundled` with `bundled_installation` authorization.
Revocation makes the external binding untrusted again, without fallback.
The scenario verifies this complete transition, including metadata-only listing
and review. Provenance connects the selected candidate, all five captured files,
their sizes/digests, artifact fingerprint, authorization, runtime identity,
real worker PID and cleanup. [Registry](PROVIDER-REGISTRY.md),
[configuration](PROVIDER-CONFIGURATION.md) and [trust](PROVIDER-TRUST.md)
define the shared rules; Grok adds no special selection branch.

## Reproduce the complete qualification

Use Python 3.11 or newer, POSIX process support, Git and Bash. The selected
interpreter needs locally available build tools from `requirements-dev.txt`
for wrapper/wheel qualification. Use a credential-free environment and private
HOME/XDG paths. Trust validation rejects unsafe writable ancestors; provision
safe test state instead of weakening that rule.

From the delivered source root, with new output paths:

```sh
python3 -B scripts/verify_grok_provider.py --output /tmp/queuetie-grok-evidence
python3 -B scripts/test.py --pattern 'test_grok*.py' --json-report /tmp/queuetie-grok-tests.json
# These focused interpreter/worker checks use only the standard library.
python3 -B -S scripts/test.py --pattern test_grok_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_grok_provider*.py'
```

The verifier refuses to overwrite an existing evidence directory. For diagnosis,
`--mode source`, `--mode wrapper` or `--mode wheel` selects one mode. The default
is `all`; one selected mode is not evidence for the other two. Do not use `-S`
for the full `test_grok*.py` pattern or installation verifier because it hides
the local build backend needed by the distribution tests. For **G19.1**, also
run the supplied-root generated-view check in the
[group crosswalk](PROVIDER-GROK-ACCEPTANCE.md); disposable scenario trackers do
not supply that receipt.

| Mode | Real launch and installation boundary |
| --- | --- |
| source | Copied source tree, running the selected Python with `-B -m queuetie` and an explicit source path. |
| wrapper | Executable copied wrapper with no prior `.venv`, offline bootstrap, complete scenario, and verification that the environment is reused. |
| wheel | Verified sdist, wheel built from its extraction, fresh venv, `pip install --no-index --no-deps`, and console-script execution outside source without a source `PYTHONPATH`. |

Each mode runs the complete standalone, authoring, configuration, binding,
corpus and ordinary-command phases. Its direct SDK probe replays all **276**
frozen cases (**70** accepted and **206** rejected). All **253** worker-eligible
cases execute twice through the four public conformance suites: **506** fresh
worker attempts per mode. The **23** direct-only cases are mapped explicitly
in the [conformance index](../tests/fixtures/provider_grok/conformance-index.json).
Their deliberately invalid raw/configuration types cannot cross the host
transport; they are exercised directly and are not skipped tests.

Every successful description is compared to full independent expected JSON,
the closed schema and cross-field invariants. Negative cases retain their exact
error kind, diagnostic codes/messages/severities and null description.
Conformance digests must match complete expected wire values, not simply agree
with another run. The SDK probe verifies provider identity, public examples,
package origin, and exact bytes/sizes/digests of the module, declaration and
all three package-data files.

Evidence records exact setup and CLI argv, CWDs, exits, stdout/stderr, source
fingerprints, package/build origins, per-process guards and all corpus outcomes.
Failure reports retain partial observations; acceptance requires every planned
command and case. The reviewer derives required exit statuses from scenario
labels and independent expectations, then checks both the recorded expectations
and actual exits. Matching forged values cannot replace the strict/non-strict
exit contract. The reviewer also rejects missing or duplicate receipts, altered
full JSON, wrong artifact identities, absent positive controls and incomplete
launch coverage. Tests mutate detached reports from real execution to exercise
those rejection paths. Source inputs and installed package bytes must remain
unchanged during qualification.

## Offline and verification scope

The harness uses an allowlisted environment with no provider credentials and
disposable HOME/configuration/state. Positive-controlled test audit hooks deny
host network activity. During actual captured worker import/parse, controls also
deny environment reads, network, undeclared file access and subprocesses.
The provider module and captured data bytes are not patched to pass these guards.
Ordinary commands and metadata-only discovery are separately checked against
provider execution. Wrapper and wheel environments must contain no optional
vendor SDK, including `xai_sdk`; the provider needs no Grok client executable.

These are finite local syntax, reviewed-capability and packaging checks. They
are not an operating-system sandbox, live account/service verification, model
execution, alias/default resolution or cross-platform certification. Record
only the actually exercised environment. **G19.1** combines these workflow
receipts with the other member checks and the supplied-root generated-view
check; it does not broaden the offline contract. Other platform rows, provider
sequences, **07.01/G07.1** and later integration/release gates retain their own
scope. No workflow report changes tracker state or completes downstream work.
