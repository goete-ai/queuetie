# Provider authors: from grammar to an independently approved plugin

A provider is a **local validation interpreter**, not a workflow extension or a
model executor. The public [API v1](PROVIDER-API.md) and
[strict result contract](PROVIDER-RESULTS.md) are the supported boundary. Use
[the five bundled grammars](NATIVE-MODELS.md#five-grammars-not-a-universal-model-language)
as production examples, not a universal effort scale or a catalogue to expand
from model-name substrings. Implementation ownership and tests are in
[the coverage crosswalk](MODEL-COVERAGE.md).

## Implement a single operation

Export an already-constructed `plugin` object with `api_version=1`, a native
`provider_id`, independent `plugin_version` and `description_schema` identities,
and `parse_model_spec(raw_spec, *, config)`. A file is discovered by its provider
filename; an installed `queuetie.providers` entry point names the object, such as
`package.module:plugin`. No base class, registration side effect, factory, model
SDK or client executable is required. The parser is synchronous, with no optional
parameters, variadic arguments, generator or coroutine semantics.

Return `ModelSpecResult(description, diagnostics=...)` with a strict JSON object
and valid `Diagnostic` records. Raise `InvalidModelSpecError` for expected grammar
or capability rejection; raise `InvalidProviderConfigError` for bad explicit
configuration. Do not relabel programming/import/timeout failures as bad model
specifications. The host validates returned types, finite numbers, Unicode,
cycles, depth/size and code-point diagnostic spans; frozen SDK containers alone
are not validation. Valid results may have info/warning diagnostics, not errors.

Interpret only the exact raw specification, explicit non-secret settings and
identified packaged data. Do not read credentials/client settings, call a vendor,
refresh a model list, consult clock/randomness, mutate tracker files, or print a
replacement JSON envelope. Canonical spellings are advisory; the stored raw pair
must remain unchanged. Validate configuration before relying on it. Version the
implementation when code/data changes and version the description identity when
its meaning changes; neither is the worker protocol or CLI envelope version.

## Declare and review the code/data boundary

The file example [demo_tokens.py](examples/providers/file/demo_tokens.py) accepts
`model[@low|medium|high]` and an explicit `default_effort` setting. The separately
packaged [demo_json](examples/providers/entry-point/README.md) accepts a JSON
model/profile/options object with typed token/temperature fields. These are
**fictional teaching grammars**, not aliases for the five production providers.
Their defaults are grammar-internal demonstration settings, not task inheritance.

Declare helper/resource paths in `<provider-id>.provider.json`. File declarations
are relative to the captured provider root; entry-point declarations are relative
to the import root and include relevant package initializers. The declaration and
captured bytes contribute to the artifact fingerprint. Missing, changed or unsafe
files require fresh review; an explicit binding only selects, never approves.
See [trust](PROVIDER-TRUST.md#explicit-artifact-declarations) for supported layouts,
limits, no-follow checks and the `declared_files_only` attestation boundary.

The bounded worker separates protocol from incidental stdout/stderr, binds the
loaded identity and request, enforces user ceilings, and cleans up its original
process group. It is fault containment for trusted code, not a security sandbox
or protection from descendants that escape that group. Use least privilege and
never execute a provider with credentials just to test conformance.

## Run the exact teaching workflow

Every `bash` block below is executed in order by the maintained documentation
tests against both a source launcher and an isolated installed CLI. Use a fresh
disposable working directory. `queuetie` must select the intended CLI, `EXAMPLES`
must be the absolute checkout `docs/examples` directory, `PROVIDER_PYTHON` must be
that CLI's interpreter, and `BUILD_PYTHON` must be an interpreter with the local
`requirements-dev.txt` build tools. They can be the same interpreter. No runtime
package downloads are needed; offline building still needs a provisioned backend.

First copy/build the example, then install it **in the CLI's environment**, not
whichever unrelated `pip` is first on PATH. Installation is not approval.

```bash
cp -R "$EXAMPLES/providers/entry-point" example-provider
mkdir example-wheels
wheels="$PWD/example-wheels"
(cd example-provider && "$BUILD_PYTHON" -c 'from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])' "$wheels")
"$PROVIDER_PYTHON" -m pip install --no-index --no-deps "$wheels/queuetie_example_json_provider-1.0.0-py3-none-any.whl"
provider() {
  queuetie providers --no-project --no-user-config --no-user-directory --provider-directory "$EXAMPLES/providers/file" "$@"
}
provider list --json > author-list.json
provider show demo_tokens --review --json > tokens-review.json
provider show demo_json --review --json > json-review.json
```

Inspect both source files, the JSON helper, declarations, manifests, and the
candidate/fingerprint in each review. Metadata-only list imports neither plugin;
`show --review` reads the selected artifact's bytes but does not run or approve it.
**Only after deliberate review**, set `QUEUETIE_APPROVE_REVIEWED_EXAMPLES=1` for
these known teaching artifacts. The next block refuses to proceed without that
explicit consent; do not use it to auto-approve arbitrary discovered code.

```bash
test "${QUEUETIE_APPROVE_REVIEWED_EXAMPLES:-0}" = 1
for pair in 'demo_tokens tokens-review.json' 'demo_json json-review.json'; do
  read -r name review <<< "$pair"
  candidate=$("$PROVIDER_PYTHON" -c 'import json,sys; print(json.load(open(sys.argv[1]))["data"]["artifact"]["identity"]["candidate_id"])' "$review")
  fingerprint=$("$PROVIDER_PYTHON" -c 'import json,sys; print(json.load(open(sys.argv[1]))["data"]["artifact"]["fingerprint"])' "$review")
  provider approve "$name" --candidate "$candidate" --fingerprint "$fingerprint" --json > "$name-approval.json"
  provider check "$name" --json > "$name-interface.json"
done
provider check demo_tokens --suite "$EXAMPLES/providers/file/corpus.json" --repeats 2 --json > tokens-conformance.json
provider check demo_json --suite "$EXAMPLES/providers/entry-point/corpus.json" --repeats 2 --json > json-conformance.json
queuetie model describe --provider demo_tokens --provider-directory "$EXAMPLES/providers/file" --spec 'reasoner@high' --strict --json > tokens-description.json
queuetie model describe --provider demo_json --spec '{"model":"teaching-model","profile":"deep"}' --strict --json > json-description.json
approval=$("$PROVIDER_PYTHON" -c 'import json; print(json.load(open("demo_json-approval.json"))["data"]["result"]["key"])')
queuetie providers --no-project revoke --approval "$approval" --json > revoked.json
if provider check demo_json --json > untrusted-stdout.txt 2> untrusted.json; then
  echo 'Expected revocation to prevent loading' >&2; exit 1
else
  test "$?" -eq 2
fi
```

An interface-only `providers check` loads/imports the approved plugin and checks
its SDK shape, but **does not call its parser**. `--suite` separately validates a
strict data-only positive/negative corpus and compares complete expected outcomes
through fresh workers, 2–5 repeats, without invocation-cache reuse. The bundled
teaching corpora include expected model rejections and configuration errors;
worker failures cannot be declared successful expectations. A passing corpus is
finite evidence, not a proof of purity, determinism or safety.

The public administration CLI returns exit 2 for failed/incomplete conformance,
with `provider_plugin_failed` and a retained report; the separate
`python -m queuetie.provider_conformance` harness uses exit 1 for completed failed
conformance and exit 2 for input/authorization errors. Do not mix their envelopes
or status conventions. [Conformance details](PROVIDER-CONFORMANCE.md) specify the
corpus schema, bounds, fresh repetitions and diagnostics. Revocation prevents
subsequent authorization and fallback; it cannot undo code already executed.

## Diagnose missing or unexpected implementations

Inspect `providers list --json` for the active executable, bundled directory,
entry-point registration, source, disabled candidates and selection reason.
An installed console script and the source wrapper's private virtual environment
can see different distributions. Install into the reported interpreter and
recapture metadata; never import a candidate merely to list it. Missing/corrupt
bundled resources are installation failures, not permission to substitute a
same-named file from CWD. See [installation/discovery](PROVIDER-DISTRIBUTIONS.md).

User/project/explicit external roots are additional to the mandatory bundled root.
Project directories are relative to the captured root; other explicit directories
are absolute. Duplicate registrations require a deliberate candidate binding;
replacing a bundled provider additionally requires independent external approval.
No stale/untrusted/disabled binding falls back. A moved project can change the
project-scoped approval context. Check that review, approval and execution use the
same scope and safe user store before changing policy.

There is no automatic install/update, executable task hook, credentials API, live
service verification, speculative supported-model list or 0.20.1-reader promise.
Publication freshness, bounded invocation reuse and ordinary provider-free task
behavior remain host responsibilities, not plugin extension points.
