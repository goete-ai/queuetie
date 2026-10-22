# Configuration: tracker data, provider settings and authority

Start with [project files](INSTALLATION.md#files-and-configuration),
[project defaults](DEFAULTS.md), and the [command guide](USAGE.md) for ordinary
tracker setup and use. [Native models](NATIVE-MODELS.md) adds one narrow
optional configuration area: local specification validation. There is no project
default model, inherited task override or workflow-script configuration.

## Optional project sequence size

The project-only `[sequence_size]` table accepts positive `max_members`, exact
`basis = "unfinished"|"total"` (default unfinished) and `mode = "warn"|"enforce"`
(default warn). Omitting the threshold disables it. Count all listed IDs including
gates; existing oversized catalogues remain readable. The [30.01 contract](SEQUENCE-SIZE.md)
defines configuration, read diagnostics, lowered caps and final-count decisions.
30.02 now enforces final-count admission across append/sequence/move/planning/bulk
authoring and reports resulting warnings. Completion, truthful correction and
retained recovery preserve their integrity rules. User provider configuration
cannot override this project policy.
The [runnable workflow and repair steps](SEQUENCE-SIZE.md#run-a-complete-example)
show both bases, lowering a threshold and explicit authoring/correction outcomes.

## Advisory planning order

The optional `[planning]` table sets `order`, with exact values `"priority"`
(default) or `"release"`. Release order ranks eligible work by its earliest
declared release before numeric priority; see [release order](RELEASE-ORDER.md).
The same table can declare a [scheduling policy](SCHEDULING-POLICY.md): priority
`bands`, weighted `categories`, label `rules`, a `fallback` category and a
completion `window`. Eligibility and strict selection are unchanged.

## Prospective milestone ownership

The optional `[delivery]` table has one field, `ownership`, with exact values
`"off"` (default), `"report"` or `"required"`. Its scope is every live planned
pending ordinary task in the configured catalogue, including optional/deferred
commitments. Historical completed work and off-plan proposals remain outside
required ownership. Unknown fields and invalid values are refused.

Use `edit --milestone NAME --ownership report|required|off` to preview/apply policy
with native validation while preserving unrelated configuration. Adoption of
`required` succeeds only with complete ownership; missing owners are inspectable
through `status --milestone`. See [milestones](MILESTONES.md) for placement,
conversion, authoring and publication limits.

## A minimal first-party-only provider layer

This layer adds no external providers and disables optional default user-directory
and entry-point discovery. It does not erase directories, bindings or settings
already supplied by a user layer; inspect the effective configuration as described
below. Add these tables to an existing configuration without replacing its
`[files]`, `[defaults]` or `[views]`.
The documentation tests parse and exercise this exact block from an unrelated CWD
with explicit `--root`; it does not grant trust or remove bundled discovery.

```toml
schema = 1

[providers]
authoring_policy = "required"

[providers.discovery]
include_user = false
include_entry_points = false
directories = []

[providers.settings.codex]
unknown_model_policy = "warn"

[providers.settings.claude]
unknown_model_policy = "warn"

[providers.settings.grok]
unknown_model_policy = "warn"

[providers.settings.kimi]
unknown_model_policy = "warn"

[providers.settings.deepseek]
unknown_model_policy = "warn"

[providers.limits]
timeout_seconds = 5
```

Omitting `[providers]` uses built-in policy plus any explicitly captured user
layer. The first-party set is present either way. `unknown_model_policy` is the
sole setting shared by all five; its alternative `reject` refuses unknown exact
identifiers, not every warning or unresolved surface/alias. Never put credentials,
API endpoints, client profiles or an entire vendor request body into these tables.

## Locations and precedence

The project file is `queuetie.toml` under the captured root. User provider data is
at `$XDG_CONFIG_HOME/queuetie/queuetie.toml`, or
`$HOME/.config/queuetie/queuetie.toml` with the documented account-home fallback.
The user file accepts `schema=1` and `[providers]`, not project tracker paths.
Missing optional files mean an empty layer; malformed/unsafe files are not ignored.
Relative nonempty XDG/HOME locations are errors, never relative to CWD.
Configuration is read through no-follow opens of every path component. The
only ancestor links followed are host-managed aliases: a root-owned symlink in a
root-owned directory that is not group/other writable, such as macOS `/var`,
`/tmp` and `/etc`. Any other ancestor symlink is refused as
`configuration_unreadable_or_unsafe`. Receipts keep the requested spelling, and
the project-supplied-user-file check compares canonical paths.

Scalar authoring policy and discovery switches use built-in < user < project <
explicit invocation precedence. Settings merge per provider and top-level option;
a higher nested value replaces that whole value. Directories accumulate with
canonical deduplication; disabled candidate IDs union, so an empty higher layer
cannot re-enable a disabled candidate. Bindings select one complete observed
candidate ID per provider. User worker limits are ceilings; project/invocation
limits must fit them. See [the full configuration contract](PROVIDER-CONFIGURATION.md)
for limits, origins, safety checks and typed errors.

Project-relative discovery paths are based on the captured project root, not
CWD. User/invocation directories must be absolute. There is no shell, tilde,
environment, wildcard or recursive expansion. Neither source switches nor paths
can change the installation-owned bundled directory.

`providers --no-project` explicitly avoids nearby project discovery;
`model describe` already defaults to standalone and needs `--root` to opt into a
project. Administration also accepts `--no-user-config`, `--user-config FILE`,
`--no-user-directory`, `--no-entry-points`, `--provider-directory DIR` and
`--candidate ID` as documented in [administration](PROVIDER-ADMINISTRATION.md).
These are not general tracker flags or a way to authorize a plugin.

## Keep approval separate

Trust is user-local at `$XDG_STATE_HOME/queuetie` or
`$HOME/.local/state/queuetie`; an explicit administration `--trust-store` must be
an absolute, user-controlled safe location outside the project/provider root.
No TOML approval, trust-store selector, trusted-directory declaration or binding
can grant code authority. Review/approve/revoke use the [trust contract](PROVIDER-TRUST.md).
Installation-owned bundled providers are not external pins; external replacements
require both explicit selection and independent approval.

Explicit/project `skip` bypasses optional user-provider configuration and provider
services, but not ordinary structural validation of the project. Unrelated edits,
raw reads and lifecycle operations do not validate existing pairs. A user-default
skip must first read the user layer to discover it. Explicit resolution/checks are
independent of authoring policy. These distinctions explain why an ordinary task
read may work while an explicit provider operation reports a configuration error.

For wrong-environment failures, inspect the reported interpreter and captured
locations before reinstalling or approving anything. Use the same console script,
root, user configuration and trust scope in review, check and resolution. Never
repair a missing plugin by weakening permissions or adding project self-approval.
