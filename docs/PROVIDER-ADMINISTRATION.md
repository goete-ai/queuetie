# Provider administration — 15.07

`queuetie providers` is the explicit public entry point for discovery, inspection,
conformance and user-local trust administration. It never invokes a model, installs
or upgrades a package, chooses a task, edits tracker definitions, or automatically
validates an item's model override. Ordinary tracker operations remain provider-free.

The five actions are `list`, `show`, `check`, `approve` and `revoke`. All support
human output and the existing [CLI JSON envelope](CLI-CONTRACT.md). There are no
aliases or implicit install, repair, trust or model-execution operations.

## Discovery and recorded-trust preview

```sh
queuetie providers list --json
queuetie providers list --provider demo_tokens --json
queuetie providers show demo_tokens --json
queuetie providers --no-project --no-user-config --no-user-directory --no-entry-points list --json
```

List and plain show read captured configuration, installation/directory metadata
and existing authorization records. They do not read candidate source, import
provider modules, inspect exported objects, start workers, or create a trust store.
Missing optional directories are visible in discovery diagnostics, not silently
converted into successful scans. Broken, disabled and untrusted candidates remain
visible. The running package's bundled root is always included.

Reports identify the active executable, Python version and environment, all
candidate IDs/origins/locations, bindings, disabled state, recorded trust scope,
configuration generations, and selection or ambiguity/missing diagnostics.
`selected_preview` is **not authorization**: `selection_is_preview: true`,
`trust_verified: false`, and each trust observation's `verification: "not_checked"`
make explicit that source contents and directory ownership have not been rechecked.
An approval record may now be stale. Approval keys are listed even after source
removal. Duplicate registrations are retained; enumeration order never selects one.
Plain `show` of a missing provider returns this useful inspection as successful
data; a subsequent explicit load/check fails.

## Project and user inputs

Provider operations can run without initialized tracker files. `--root DIR` binds
project configuration and project-scoped approvals to that directory. Without
`--root`, the nearest discovered project is used when present; otherwise the
operation is standalone. `--no-project` explicitly chooses standalone scope and
cannot be combined with `--root`. A stored artifact pin has the same project
scope on approval, load and revocation; a copied project does not inherit it.

The normal [layered configuration](PROVIDER-CONFIGURATION.md) applies.
`--provider-directory DIR` adds an absolute discovery location, `--user-config FILE`
selects an explicit absolute user TOML, and `--no-user-config` omits that layer.
`--no-user-directory` and `--no-entry-points` disable their optional discovery
sources, never the bundled root. `--candidate ID` supplies one invocation binding
without granting trust or bypassing disabling or bundled-replacement rules.
Common provider options can precede or follow the action. Directory options
accumulate across that boundary; repeated user-config or trust-store selectors
are rejected rather than silently choosing the last value. They do not come from
project authorization fields: those fields remain invalid.

`--trust-store DIR` is an explicit user-controlled, absolute location outside the
project/provider source. Otherwise the private store is `$XDG_STATE_HOME/queuetie`
or `$HOME/.local/state/queuetie`. Unsafe ownership, permissions, symlinks or malformed
records fail rather than being reset. There are no credentials in this file.
Missing stores remain missing on metadata reads. `approve` and `revoke` alone can
publish authorization changes; they never write TASKS, TODO, DONE or tracker state.

## Review and approve exact files

```sh
queuetie providers show demo_tokens --review --json
# Inspect the returned manifest, source and declared helper/resource scope.
# Copy the actual candidate ID and fingerprint, not the placeholders below.
queuetie providers approve demo_tokens --candidate 'file:<candidate-id>' \
  --fingerprint '<reviewed-sha256>' --json
```

`show --review` captures the one requested candidate's source and explicitly
[declared helper/resource files](PROVIDER-TRUST.md), without importing or approving
it. Ambiguity requires `--candidate`. The report names actual resolved locations,
project/registration identity, file hashes/sizes and combined fingerprint.
`metadata_only` is false because file contents were captured, but `code_executed`
and `approved` are false. Review is not a safety verdict or a complete dependency
analysis; inspect the source before approving it.

Artifact approval requires all of PROVIDER, exact candidate ID and the reviewed
fingerprint. The artifact is recaptured; any mismatch fails before changing trust.
Repeated approval of the same pin is a no-op. Bundled implementations are
installation-owned and cannot be approved or revoked as external artifacts.
Disabled candidates can have a pin recorded, but remain disabled for selection.
A binding alone never authorizes execution, and failed bindings never fall back.

## Explicit loading without a model request

```sh
queuetie providers show demo_tokens --load --json
queuetie providers check demo_tokens --json
```

Both operations freshly capture, independently authorize and load the selected
implementation in the bounded isolated worker. They verify API version, provider
identity and the required SDK interface. **No model-specification is invented or
sent, no provider configuration is passed to the parser, and the parser is not
called.** The separate `inspect_request`/`provider_inspection` protocol includes a
loaded-identity acknowledgement, not the model parser's `parse` acknowledgement.

Successful reports say `check_scope: "interface_only"`, `inspection.status:
"loaded"`, `inspection.scope: "import_and_interface"`, `parser_called: false`,
and `conformance: null`. This does not assert that any specification or provider
configuration is valid, or that conformance examples passed. Importing code is
still arbitrary code execution and requires trust; it is not metadata inspection.
Timeouts, cancellation, abnormal exits, output limits and malformed exchanges are
failures, never successful loads. The worker uses the same user execution ceilings,
TERM/KILL cleanup and captured-artifact checks as model resolution.

Worker stdout/stderr never become CLI output. Reports expose bounded capture
lengths, hashes, truncation/EOF flags and cleanup observations rather than dumping
untrusted chatter. Human output escapes control, bidirectional and non-ASCII
characters reversibly, including file paths and diagnostics.

## Conformance with explicit data-only examples

```sh
queuetie providers check demo_tokens \
  --suite docs/examples/providers/file/corpus.json --repeats 2 --timeout 60 --json
queuetie providers check demo_json \
  --suite docs/examples/providers/entry-point/corpus.json --json
```

The examples are [teaching plugins](PROVIDER-CONFORMANCE.md), not production model
providers. The file plugin must be placed in an explicitly configured directory
and approved; the entry-point example must be installed separately into the
running interpreter and approved. The administration command never installs them.

`--suite` is an explicitly supplied, fully validated JSON corpus. No plugin module
is imported to discover examples; no conventionally named neighbouring file is
silently treated as a corpus. Without this option, `check` tests the interface
only. Corpus provider/identity, exact descriptions, typed outcomes and diagnostics
are checked using the existing conformance engine. Each attempt is a fresh worker;
invocation caching is not used. Corpus cases supply their own non-secret config
values, rather than inheriting an ambient provider setting. Effective user worker
ceilings still apply. Passing finite examples is not proof of determinism or safety.

Repeats are 2–5 (default 2). `--timeout` is a positive finite overall suite budget
up to 300 seconds (default 60), separate from each worker's effective deadline.
Both flags require `--suite`. Malformed or provider-mismatched corpora fail before
any execution. Complete mismatches, interrupted/incomplete checks and worker
failures return exit 2 with the structured report under `error.details.report`.
Authorization, artifact and captured-configuration changes discard stale results.

## Revoke recorded approvals, including missing code

```sh
queuetie providers list --json
queuetie providers revoke --approval '<listed-approval-key>' --json
# Or uniquely address a recorded candidate in the current project scope:
queuetie providers revoke demo_tokens --candidate 'file:<candidate-id>' --json
```

Revocation reads stored records only, not current provider files or project/user
TOML. It works after files disappear or project TOML becomes malformed, provided
the same project directory/scope and safe user store remain available. The receipt
retains the actual archived artifact manifest being revoked. Unknown keys fail
without creating a store; a wrong project scope fails without changing records.
Repeated revocation is a successful no-op. A concurrently replaced artifact pin
causes `approval_changed` rather than revoking a different fingerprint while
reporting the old manifest. Revocation blocks subsequent
independent authorization and prevents fallback to a broader directory grant.
It cannot undo code that already executed.

A deliberately broad user-directory policy is separately explicit:

```sh
queuetie providers approve --trust-directory /absolute/user/provider-directory --json
queuetie providers revoke --trust-directory /absolute/user/provider-directory --json
```

This scope is not a content pin and follows the ownership/mode/directory-identity
rules in the trust service. Project-related directories and the bundled directory
cannot be granted this authority. The bundled directory cannot be revoked through
this scope either. Revoking an unknown directory policy is a no-op and does not create a store.
Artifact/candidate/fingerprint/approval options cannot be
combined with `--trust-directory`. Directory operations and all revoke modes reject
provider discovery/user-config switches because they deliberately do not read them.
Disabling a bundled implementation belongs to configuration, not external trust.

## JSON, errors and side effects

JSON uses `command: "providers"` and `data.operation` for the action. One success
document goes to stdout; expected failures use one error document on stderr with
empty stdout. Errors retain the existing category (`invalid_arguments`,
`invalid_data`, `provider_configuration_failed`, `provider_selection_failed`,
`provider_trust_failed`, `provider_artifact_failed`, `provider_plugin_failed`,
`conflict`, `io_error`, or `interrupted`) and stable provider reason
codes in `error.details`. Selection errors include the structured registry result;
failed check/load outcomes include their complete report. Recorded revocation can
lead to a `provider_untrusted` selection error; inspect metadata for the revoked
record rather than interpreting that as missing code.

Report data is bounded strict JSON (1 MiB, nesting depth 36); oversize results fail
rather than truncating a successful interpretation or scope. Schema/envelope and
small fixed receipt fields are added outside these inner checks. Reports are
observations, not authorization capabilities. Detached returned data cannot mutate
captured state. File-operation failure or a broken output pipe after approval does
not imply rollback: inspect the store before retrying. Existing idempotent APIs
make explicit retries safe for unchanged requests.

Help and shell completion are data-only. They do not discover providers, enumerate
approval records, import provider support code, or execute plugins. Completion
suggests static actions/options, not speculative candidate/provider names. The
Bash bridge also completes appropriate input-file/directory options.

## Verification and boundaries

Source: [administration adapter](../src/queuetie/provider_admin.py),
[inspection outcome](../src/queuetie/provider_inspection.py),
[worker protocol](../src/queuetie/provider_worker_protocol.py).
Tests: [public CLI](../tests/test_provider_admin.py),
[inspection/protocol peers](../tests/test_provider_inspection.py),
[source/wrapper installations](../tests/test_provider_admin_integration.py),
[shared real-wheel workflow](../tests/provider_admin_scenario.py), and additive
[installed-distribution acceptance](../tests/test_distribution.py).

```sh
python3 -B scripts/test.py --pattern 'test_provider_admin*.py'
python3 -B scripts/test.py --pattern 'test_provider_inspection.py'
python3 -B scripts/test.py --pattern 'test_distribution.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

Task 15.07 adds the explicit administration family, not automatic task resolution,
authoring-validation enforcement or the five production first-party plugins.
Their existing tasks remain separate. The worker is fault containment for trusted
code, not a security sandbox. Supported-platform claims require actual execution;
Linux evidence does not substitute for macOS or minimum-version qualification.


Task 16.06 finalizes these categories in the one [CLI contract](CLI-CONTRACT.md#finalized-model-cli-contract-1606).
A required failed load/conformance report is `provider_plugin_failed`, while an
unavailable selection is `provider_selection_failed` with its exact reason and
selection report. Trust-store operations and artifact capture have distinct typed
codes; malformed corpus data remains `invalid_data`. Inspection data and model
policy failure documents are not interchangeable. Expected errors use empty
stdout and one JSON document on stderr; host interruption is 130 and closed
stdout/stderr pipes are quiet exit 0, including buffered parser output. No prior
0.20.1-code alias or alternate envelope is retained.
