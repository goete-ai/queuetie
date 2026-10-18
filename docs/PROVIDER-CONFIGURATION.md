# Native provider configuration and captured policy

Task **15.06** implements native provider data in `queuetie.toml`, explicit user
configuration capture, precedence and worker-policy adapters.
[Provider administration](PROVIDER-ADMINISTRATION.md) (15.07) uses these captures;
[explicit model resolution](PROVIDER-RESOLUTION.md) (14.05) is callable separately.
Task 16.01 now applies [authoring validation policies](MODEL-VALIDATION.md) when
add/edit explicitly supply a pair. Other task commands
still accept raw overrides without a plugin. No old-reader compatibility is
provided; the development distribution remains version 0.20.1.

## Native locations and schema

A project uses its existing `queuetie.toml`, with `schema = 1` and an optional
`[providers]` table. Existing file/default/view settings retain their meaning.
Omitting the table means no project overrides. Initializing or editing task data
preserves existing config bytes, comments, line endings and file mode.

Explicit provider operations also read an optional user `queuetie.toml` at
`$XDG_CONFIG_HOME/queuetie/queuetie.toml`, or
`$HOME/.config/queuetie/queuetie.toml` using the existing account-home fallback.
A nonempty invalid relative XDG/HOME value is diagnosed by location capture and
is never resolved against the current directory. The user file uses the same
`schema = 1` and `[providers]` format; project-specific `[files]`, `[defaults]`
and `[views]` are not accepted there. A missing file is a captured empty layer;
a malformed, unreadable or unsafe file is an error, not an empty policy.

User inputs must come from user-controlled locations outside the captured project.
Explicit host integrations can supply an absolute alternative user-config path,
or deliberately omit the user layer. Project TOML cannot choose that path.
Reads reject symlink components, special files and user files with multiple hard
links, wrong ownership, or group/other write permission. User ancestry must be
user/root-owned and not group/other-writable; a root-owned sticky temporary
ancestor is allowed. Safe 0600 and 0644 user files are both supported. Reading
never creates directories, changes permissions, grants trust, or writes config.

The whole TOML file is bounded to **1 MiB before parsing**, its provider layer to
**256 KiB of canonical ASCII JSON**, and each provider's settings object to
**64 KiB**. Layer/settings nesting is at most 16 containers, counting their root
containers. At most 128 provider settings/bindings, 64 directories per layer and
256 disabled candidate IDs per layer are accepted. Effective merged settings must
fit the same settings/layer bounds. The full effective policy and location report
is bounded to 1 MiB; overflow is a structural `effective_configuration_too_large`
error with source `effective`, never a truncated report or a plugin failure.
The parser uses the Python standard-library
[TOML reader](https://docs.python.org/3/library/tomllib.html); native dates/times,
non-finite floats and other non-JSON values are rejected rather than coerced.

## Provider table

```toml
schema = 1

[providers]
authoring_policy = "auto"
disabled_candidates = []

[providers.discovery]
include_user = true
include_entry_points = true
directories = [".queuetie/providers"]

[providers.settings.example]
profile = "local"
max_tokens = 4096
strict_syntax = true

[providers.limits]
timeout_seconds = 2
capture_max_bytes = 32768
```

`example` is a fictional provider. Its options above illustrate opaque data, not
supported fields for Codex or another production provider. This is a **project**
example: user and invocation directories must be absolute. Project directories
may be relative to the captured project root or explicitly absolute. There is
no shell/environment/tilde/glob expansion, recursive scan, parent traversal or
implicit current-directory base. Discovery's existing no-follow/escape rules
still apply when the configured locations are actually scanned.

Allowed top-level fields are exactly `discovery`, `settings`, `bindings`,
`disabled_candidates`, `authoring_policy`, and `limits`. Unknown fields fail.
`discovery` accepts only `directories`, `include_user` and `include_entry_points`.
There is deliberately **no bundled-root switch**: even with both optional source
switches false and no external directories, every discovery includes the running
queuetie installation's provider directory.

`bindings` is a provider-to-candidate-ID table. IDs must be complete observed
`bundled:`, `file:` or `entry_point:` SHA-256 location IDs, not arbitrary paths,
import expressions or regular expressions. For example, after inspecting a real
candidate ID a binding has the shape `example = "file:<64 lowercase hex digits>"`.
The placeholder is not itself a valid ID. Provider identifiers follow the native
lowercase ASCII identifier grammar. Bindings select, not approve. Existing
[registry rules](PROVIDER-REGISTRY.md) still reject stale, untrusted, disabled or
ambiguous choices and require explicit authorization for external replacement.

`disabled_candidates` is a list of those complete candidate IDs. Disabling retains
candidates for inspection, including bundled candidates. It does not erase their
registration or revoke a content approval.

## Precedence and safeguards

For ordinary overlapping values, precedence is **built-in < user < project <
explicit invocation**. The invocation mapping is a callable integration point for
future CLI flags, not a new CLI flag family in this task. It is supplied by the
host, never decoded from a project `invocation` table. Every supplied layer is
structurally validated, even when its value would later be overridden.

| Field | Combination rule |
| --- | --- |
| Authoring policy and optional discovery switches | Highest explicitly supplied value wins; omission differs from false. |
| Provider settings | Merge per provider, then per top-level option. A higher option value replaces that entire value, including nested objects/arrays. |
| Bindings | Highest supplied candidate ID for each provider wins; the selected source is reported. |
| Discovery directories | Accumulate all explicitly configured roots; existing location capture deduplicates while retaining origins. |
| Disabled candidate IDs | Union across all layers. A higher empty list does not re-enable a disabled candidate. |
| User limits | User values replace built-in ceilings, subject to hard worker maxima. |
| Project/invocation limits | Each must fit user ceilings. Invocation values may replace project requests within those ceilings. |

Empty setting objects add no options; empty directory lists add no locations.
There is no null/tombstone deletion operator or merge-by-array-index behavior.
Remove a lower-layer setting/binding/disable in its defining file to remove that
policy. These explicit rules prevent stale nested option fragments and accidental
project re-enabling of user-disabled candidates. Reports include option/binding,
scalar, directory, disabled-candidate and limit origins.

Neither file can contain approval records, trusted directories, a trust-store
path, an `approved` flag, credentials, a network profile, or a model-default
hierarchy. These are separate from non-secret settings and selection. Trust is
obtained only through the explicit [artifact trust service](PROVIDER-TRUST.md),
not through configuration precedence.

### Authoring modes

`authoring_policy` accepts exactly `auto`, `required` or `skip`; the built-in is
`auto`. Task 16.01 enforces it only when a CLI add/edit explicitly supplies a
complete pair, including same-pair resubmission and previews. Explicit skip or a
winning project skip bypasses optional user configuration and provider services.
Clear/unrelated edits and lifecycle operations remain structural and plugin-free.
See [authoring validation](MODEL-VALIDATION.md) for result and failure behavior.

### Limits

Built-ins are five seconds, 16,384 specification UTF-8 bytes, 1 MiB result bytes,
description depth 32, and 65,536 captured bytes per stdout/stderr stream. The user
can replace those defaults within [hard worker limits](PROVIDER-LIMITS.md).
Projects/invocations may only request values at or below those captured ceilings;
a raised request fails explicitly even when a later layer would hide it.

For example, with user timeout 20, project timeout 2 and invocation timeout 4,
the effective timeout is 4. With user timeout 2, project timeout 3 is rejected even
if invocation requests 1. Absent user settings leave the built-in timeout of 5
as the ceiling. No zero or null means unlimited; zero captured-output bytes means
only silence is permitted. Booleans never count as integer limits.

`terminate_grace_seconds` and `reap_timeout_seconds` are **user-only** cleanup
policy. Projects and invocations cannot shorten or replace them. They retain the
existing bounded shutdown behavior independently of the execution budget.

## Explicit non-secret settings

`[providers.settings.<provider>]` contains only explicit TOML values compatible
with strict JSON: scalar strings, booleans, bounded integers, finite floats,
arrays and objects. Dates/times, NUL, invalid Unicode and null are not accepted.
Decoded strings remain exact: no trimming, Unicode normalization, newline
normalization, interpolation, environment lookup or template execution occurs.

The core rejects recognizable credential-bearing keys recursively, including
case/separator/fullwidth variants of API keys, access/auth/bearer tokens,
passwords, client secrets, private keys, credentials, cookies, headers and
environment mappings. Recognizable Bearer/Basic credentials, private-key blocks
and credential-bearing URL userinfo are also prohibited. Errors do not echo
rejected keys or values. Options such as `max_tokens` are not credential fields.

**This is a conservative credential-input guard, not a general secret detector.**
A secret disguised as arbitrary text cannot reliably be identified. Callers must
not place secrets in these files; accepted settings can appear in inspection
reports and are intentionally sent to their plugin. There is no credential
store, network authentication, secret-file dereference or automatic redaction
pipeline here. Only HOME/XDG_CONFIG_HOME guide path capture; other environment
values are not retained or forwarded by this adapter.

Unknown provider option names are not structural errors: only the selected,
explicitly trusted plugin interprets them. Its `InvalidProviderConfigError`
becomes `plugin_error / invalid_provider_config`, retaining the raw task request.
By contrast, malformed native configuration fails before a worker is involved as
`provider_configuration_failed`, with structured `category: provider_configuration`, `source`, and
`reason` details. A semantically invalid setting for an unrelated provider does
not get interpreted while another provider runs.

## Captured interfaces and fingerprints

The native schema and shared strict-JSON/limit primitives live in core modules
`configuration_schema`, `strict_json` and `execution_limits`. Provider-facing
`provider_json` and `provider_limits` retain their public imports as identity-
preserving exports of those implementations. No provider-namespaced module is
needed for an ordinary tracker command.

Ordinary `Config.load(root)` validates only project data and stores a frozen
`ProviderSettings` layer. It does not read the user file, enumerate candidates,
load plugins, inspect trust or start workers. Existing project-snapshot and writer
checks already cover the native configuration bytes.

Explicit provider operations compose those data using:

```python
from pathlib import Path
from queuetie.config import Config
from queuetie.provider_configuration import capture_provider_configuration

captured = capture_provider_configuration(
    project=Config.load(Path("/absolute/project")),
    invocation={"authoring_policy": "required"},
)
settings = captured.for_provider("example")
settings_digest = captured.settings_fingerprint("example")
report = captured.as_dict()
```

`resolve_provider_configuration(...)` accepts already supplied user/project/
invocation layers without reading TOML files. It captures locations but does not
scan provider source. `captured.discover()` explicitly performs metadata discovery;
`captured.registry(discovery, trust_assertions=...)` composes selection inputs with
independently supplied host trust observations. Neither grants authority.

`for_provider()` returns a detached object for one provider only, or `{}` when
none is configured. It never returns another provider's options, global discovery,
bindings, policy, limits, paths, environment or tracker objects. `worker_options()`
returns that `config` plus the resolved `WorkerLimits` record as `user_limits`,
for an already-authorized worker handle. It does not approve or launch the handle.

Three hashes have distinct meanings:

* `settings_fingerprint(provider)` hashes version, provider ID and its exact
  canonical effective settings. Unrelated provider changes do not affect it.
* `fingerprint` hashes the full effective policy, resolved locations and origins.
  It is not an execution/source-code signature.
* `capture_fingerprint` also hashes layer digests and exact file receipts and
  generations, including observed absence. A comment-only edit can change this
  hash without changing effective settings.

`assert_current()` rechecks captured file generations, bytes, permissions and
no-follow paths. Creation of a previously absent file, removal, replacement or an
observable edit produces a typed `conflict / configuration_changed`. Environment
and current-directory changes do not retarget old captures. Reading detects
observable within-read changes and performs another verification after composing
all layers. There is no cross-file transaction or protection from malicious
same-user processes that can mutate files between checks.

A consuming resolver must recheck **before and after** slow provider work, discard
stale output and recapture/revalidate instead of publishing it. For example, with
an independently authorized artifact handle and a task pair:

```python
captured.assert_current()
result = authorized.execute(model_override=pair,
                            **captured.worker_options(pair["provider"]))
captured.assert_current()  # Do not publish result if this conflicts.
```

The [14.05 resolver](PROVIDER-RESOLUTION.md) now performs these checks and
adds interpretation provenance. Automatic task-command wiring and caching remain
with group 16 and 14.06. These snapshots do not replace trust-grant rechecks.

## Verification

`test_provider_configuration.py` covers schema/types, each precedence layer,
secret-input rejection, provider isolation, exact strings, ceilings/cleanup,
source replacement/absence, unsafe file types/permissions, native initialization
and ordinary provider-free commands. `provider_configuration_scenario.py` adds an
eight-case real-file-provider/authorized-worker workflow, semantic config failure,
and post-capture change detection. It is shared by copied-source, fresh/reused
wrapper and the isolated wheel built from a verified source distribution.

```sh
python3 -B scripts/test.py --pattern 'test_provider_configuration*.py'
python3 -B scripts/test.py --pattern 'test_distribution.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

Successful Linux execution does not establish Python 3.11 runtime or macOS
qualification; those existing platform tasks remain open.

## Current operator and example entry points

[CONFIG](CONFIG.md) provides a minimal, executable first-party-only configuration
and explains the separation between tracker defaults, provider settings and user
approval. [Native models](NATIVE-MODELS.md) runs all five grammars, policy failures
and an exact raw lifecycle round trip. [Provider authoring](PROVIDER-AUTHORING.md)
tests file and actual installed entry-point discovery/review/conformance.
These examples preserve the mandatory bundled root with optional sources disabled
and diagnose wrong-interpreter or wrong-project-scope failures without broadening
trust. Their source/installed checks are mapped in [coverage](MODEL-COVERAGE.md).
