# JSON provider teaching example

This installable `demo_json` plugin accepts a strict JSON object, not the token
language of `demo_tokens`. Neither is a production provider or a model runner.

The required `model` is a nonblank Unicode string, preserved exactly. Optional
`profile` is `fast` or `deep`; explicit configuration `default_profile` defaults
to `fast`. The optional `options` object accepts `max_output_tokens` (integer
1–4096, not a boolean) and `temperature` (finite number 0–2, not a boolean).
Unknown/duplicate fields, nonfinite numbers and invalid Unicode are rejected.
Parsing configuration errors is distinct from rejecting a specification.

`profiles.py` is immutable offline interpretation data identified by the declared
artifact inventory. Increment `plugin_version` when code/data changes and change
`description_schema` when the description's meaning changes. This package exports
an object via the `queuetie.providers` entry-point group, not a class/factory.
It requires only the public queuetie SDK and the Python standard library.

`corpus.json` is a data-only conformance suite with exact expected descriptions and
diagnostics. See the parent queuetie guide `docs/PROVIDER-CONFORMANCE.md` for build,
installation, discovery, approval and explicit checks. Installation alone does not
grant trust. The plugin makes no network calls and does not resolve credentials,
expand variables, write task files, choose a model default for a task, or invoke a
model. Its descriptions are not executable requests.

## Executable installation and approval workflow

The [provider-author guide](../../../PROVIDER-AUTHORING.md) builds a copy of this
package offline, installs it into the actual CLI interpreter and exercises the
exact review/approval/interface/conformance/revocation commands alongside the
file-token example. Its tests run through both source and installed queuetie.
See [the SDK](../../../PROVIDER-API.md) and
[the conformance format](../../../PROVIDER-CONFORMANCE.md) before authoring a new
provider. No factory, implicit trust, automatic model invocation or dependency
fetch is part of this example.
