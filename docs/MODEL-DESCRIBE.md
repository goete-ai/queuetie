# Standalone model specification description

Task **16.03** adds a local inspection command that needs no task catalogue:

```bash
queuetie model describe --provider example --spec 'model@high' --json
queuetie model describe --provider example --spec-file specification.txt --strict --json
printf 'model\nwith options\n' | queuetie model describe --provider example --spec-file - --json
queuetie model describe --root /absolute/project --provider example --spec 'model@high' --json
```

`example` and its specification here are illustrative, not a newly bundled
production provider. Provider availability and explicit authorization still apply.
This command interprets local data; it never requests model inference, contacts a
model service, checks an account, selects work, or records task completion.

## Input and project scope

Supply `--provider` and exactly one of `--spec` or `--spec-file`. Repeated pair/source
options are errors, not last-option-wins. The provider must satisfy the native
lowercase identifier contract. The specification is an opaque Unicode string with
the existing **16,384 UTF-8 byte** maximum. Empty/frozen-blank-only strings, NUL,
surrogates and malformed UTF-8 are rejected. Provider-specific grammar errors are
resolution outcomes, not structural input errors.

File and stdin capture preserves BOM, CRLF, multiline text, trailing newlines,
whitespace and escape-like strings exactly. No trimming, expansion, evaluation or
newline normalization occurs. The literal `-` reads stdin; `./-` reads a file with
that name. Files must be regular; named pipes/devices are rejected without blocking.
Input capture reads no more than the maximum plus one byte to detect excess, and
short reads do not imply EOF. File paths are relative to the calling directory,
not the project root. A read-only input file may have a tracker-like filename.

Unlike tracker commands and provider administration, standalone description does
**not** discover a project from the working directory or its parents. Only `--root`
selects native project configuration and project-scoped approvals. An existing bare
directory or a directory with just `queuetie.toml` is sufficient. No catalogue,
state or journal is parsed, initialized, recovered or updated. Explicit malformed
native project configuration remains a configuration/structural error. `--no-project`
is supported as an explicit statement of the default; it conflicts with `--root`.

## Sources, configuration and authorization

The bundled provider directory remains mandatory. Native user sources and installed
entry points are available under their existing discovery and authorization policy.
Use the same invocation options as [provider administration](PROVIDER-ADMINISTRATION.md):
`--provider-directory DIR` (repeatable, absolute), `--user-config FILE`,
`--no-user-config`, `--no-user-directory`, `--no-entry-points`, and `--trust-store DIR`.
These options may appear before or after `describe`; directory options combine,
while repeated user-config/trust-store options fail. `--candidate ID` explicitly
binds a listed candidate for this invocation; it never approves it or falls back.

Without `--root`, project directories/settings/grants are not inferred. User native
configuration and trust locations follow their documented HOME/XDG rules. No SDK
configuration, credentials, model defaults or unrelated environment variables are
inferred. Project-scoped approval is distinct from the corresponding no-project
grant. Merely supplying a directory or candidate does not grant trust. Use the
existing review/approval workflow for code deliberately authorized to run.

The command uses the existing user-bounded worker and result limits. A local,
authorized plugin is not a security sandbox: code that a user trusts can have side
effects. Queuetie itself does not create tracker, trust or persistent interpretation
cache files. Clean regression plugins verify byte/mtime/mode/name-identical input,
project and user trees on successful and failed inspection paths.

The source `./queuetie` wrapper retains its pre-existing first-use virtual
environment setup in the source checkout (or explicit `QUEUETIE_VENV`). That setup
may emit a stderr notice and create installation files; it does not initialize a
tracker or grant trust. Source-module and installed commands do not bootstrap an
environment. The command remains read-only after wrapper setup as well.

## Result and strict behavior

JSON uses the existing version-1 CLI envelope with `command: "model"`. The success
`data` is exactly the pair of fields shared by task inspection:

```json
{
  "model_override": {"provider": "example", "spec": "model@high"},
  "model_resolution": {
    "status": "unvalidated",
    "reason": "provider_missing",
    "validation_scope": "local",
    "plugin": null,
    "description_schema": null,
    "description": null,
    "diagnostics": [],
    "provenance": {}
  }
}
```

This is a shape illustration; actual diagnostics and host provenance describe the
attempt. Raw input is never replaced by a plugin result. Statuses, descriptions,
schemas, diagnostics and provenance follow [task inspection](MODEL-RESOLVED-INSPECTION.md).
Setup and late-generation failures use the same handling as task reports, including
discarding stale descriptions while retaining actual worker observations. Returned
interpretations and invocation-local reuse are transient, not stored authority.

Ordinary inspection exits 0 for `valid`, `invalid`, `unvalidated` or `plugin_error`:
a successful read can describe an unsuccessful resolution. `--strict` accepts only
`valid` (valid results may have warning diagnostics). Every other resolution exits
2 with `model_validation_failed`. The error details retain `model_override`,
`model_resolution`, and `required_status: "valid"`; stdout is empty. There is no
partial success document or fabricated fallback. Usage, input and native project
structural errors fail regardless of strict mode. Interruption exits 130; output
pipes follow the existing quiet broken-pipe policy.

JSON escapes provider-controlled terminal characters; human output uses the same
safe rendering as task reports. Provider incidental stdout/stderr and unexpected
exception messages are not copied into normal CLI output. Help/version and static
command/flag completion never import optional provider services. Provider-name
completion remains separately tracked; [catalogue-wide model checks](MODEL-CHECKS.md)
are available through explicit `check` flags.

## Verification

```bash
python3 -B scripts/test.py --pattern 'test_model_describe*.py'
# Full regression checkpoint only; follow the scope policy in TESTING.md.
python3 -B scripts/test.py
```

The shared public workflow in `tests/model_describe_scenario.py` runs in copied
source, an actual fresh/reused wrapper, and the isolated wheel built from the
source distribution. It checks unknown/untrusted providers, explicit approval
scope, exact text/file/stdin input, strict outcomes and no-write snapshots. Focused
regressions additionally cover ambiguity, explicit candidates, bundled discovery,
worker limits, malformed inputs, static help/completion, interrupted inspection,
late-configuration rejection and shared task-report structure.
