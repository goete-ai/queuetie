# Integrated native models and five-provider acceptance (G22.1)

This gate covers the public and packaging contracts of **22.01–22.06**. It joins
native requests to the five bundled providers without replacing their frozen
grammars, resource revisions, SDK contract or independent acceptance evidence.
The [capability-to-task/test crosswalk](MODEL-COVERAGE.md) remains the complete
feature map; this document connects its integration rows to one reproducible,
focused execution. Live task status belongs only to the configured tracker.

## Reproduce the gate

Use Python 3.11 or later on an actual supported POSIX host with Bash, Git,
venv/ensurepip and the local build backend from `requirements-dev.txt` available.
Use a clean virtual environment when the host interpreter installs global
`sitecustomize` or `.pth` overrides. The gate first executes a real child probe:
the temporary first-PYTHONPATH hook must load normally, without replacing or
removing system hooks. A shadowed hook stops the run before the product suites
and reports the observed startup path. The child must also be this interpreter,
compared as a file rather than a path string (`executable_match` is `exact` or
`same_file`): Homebrew's own `sitecustomize` normally rewrites `sys.executable`
to its opt path, so a child whose probe hook shadows it reports the Cellar path
of the same binary (44.13). Install the compatible build backend into
the clean environment using the ordinary local/no-index setup available on the
host; do not alter project pins or weaken the child-receipt assertions.

From the supplied project root, choose a **new directory outside the source**:

```bash
python3 -B scripts/check_model_integration.py --output /tmp/queuetie-G22.1-new
```

Admission compares canonical paths, so an output under the source, a source
descendant or a symlink/temporary-path alias of either (such as macOS `/var` and
`/private/var`) is refused before any snapshot, startup probe, discovery or test
execution. The suite includes this harness's own tests; a nested
`check_model_integration.py` started inside a running G22.1 qualification is
refused rather than starting the same scope again.

The command runs the maintained owners below, deduplicating shared modules. It
also executes the required `queuetie check --generated` against the supplied root
using the same interpreter, not just against a temporary example. It never calls
`sync`, completes a task, edits the source tracker or updates dependency pins.
The source manifest is captured before execution and compared afterwards.

The environment uses an allowlist, private HOME/configuration/state directories,
`PIP_NO_INDEX=1`, and no inherited credentials. Real application-level network,
import and process sentinels, including their positive controls, remain owned by
the offline installation suite. The gate environment alone is not a sandbox.

## Member-to-execution coverage

| Member | Delivered contract and actual execution owners |
| --- | --- |
| `22.01` | [Distribution identities](PROVIDER-DISTRIBUTIONS.md): `test_bundles` and `test_first_party_packaging`. All five modules, markers, declarations and revisioned resources are checked in clean source, source ZIP, sdist, sdist-built wheel, real editable installation, relocated source and fresh/reused wrapper. Complete source/application inventories, modes, wheel RECORD and package-resource reads are compared; extra roots cannot displace mandatory bundled discovery. |
| `22.02` | [Cross-provider semantics](PROVIDER-CROSS-ACCEPTANCE.md): the maintained `check_provider_corpora.MODULES` owners, including all five grammar, implementation and integration suites, both teaching grammars, public conformance, shared acceptance and isolation tests. Literal descriptions, diagnostics, raw input, defaults/omission, alias/unknown policies and invalid combinations remain provider-specific. Updating one provider is tested not to alter another. |
| `22.03` | [Lifecycle and concurrency](FIVE-PROVIDER-LIFECYCLE.md): the real five-provider lifecycle and process-barrier suites plus their runner controls. Focused validation/publication/stale-publication, lifecycle, unit, resolved-inspection, model-check and coherent-snapshot owners retain the lower-level assertions. Hostile substitutions, rejected batches and fresh recovery cannot silently change scheduling or journal evidence. |
| `22.04` | [Offline installation](FIRST-PARTY-OFFLINE.md): the same real packaging matrix runs **once**, together with `test_first_party_offline`. Empty user configuration, unrelated CWD, alternate root, spaces/Unicode paths, absent optional providers, dependency-free application interpreters, no-index local installs, no-import metadata discovery, active network sentinels and inherited tracker smoke scenarios remain required. |
| `22.05` | [Bounded work](MODEL-WORK-BOUNDS.md): model/provider work bounds, worker bounds, invocation, units, inspection/check/presentation, resolver/result/protocol and worker-limit integration owners. Structural and call-count assertions cover large member sets, requested loads only, exact-spec reuse, eviction/output limits, adversarial inputs and real cancellation cleanup. The retained before/after measurements are observations, not elapsed-time acceptance thresholds. |
| `22.06` | [User/executor](NATIVE-MODELS.md), [author](PROVIDER-AUTHORING.md) and [configuration](CONFIG.md) documentation: `test_docs` and `test_model_documentation`. Maintained local links, complete feature/task/test references, exact documented Bash/TOML examples, both teaching providers, five schemas, expected refusals and fail-closed executor consumption execute through source and a real isolated sdist-built installed CLI. |

The executable owner list is in
[`scripts/check_model_integration.py`](../scripts/check_model_integration.py).
[`test_model_integration_gate.py`](../tests/test_model_integration_gate.py) tests
its admission and accounting controls. Those synthetic reporter tests are not
substitutes for the product scenarios above. Earlier independent provider gates
remain prerequisites; this gate neither reruns every unrelated historical audit
nor imports the downstream all-feature distribution/platform release suite.

## Evidence and failure semantics

The output directory contains `source-manifest.json`, `test-inventory.json`,
`startup.stdout`, `startup.stderr`, `tests.json`, `tests.log`, `packaging.json`, `generated.stdout`,
`generated.stderr` and the aggregate `report.json`. The inventory records exact
discovered test IDs before unittest consumes the suites. Per-case outcomes and
per-member ownership remain inspectable; packaging evidence retains child argv,
working directories, statuses, guards, interpreter/package observations and
content identities. Expected CLI refusals inside a scenario are asserted negative
cases, not ignored test failures.

Completion requires every selected case exactly once, zero failures/errors/skips
or expected failures, consistent counts, the real packaging evidence, a successful
generated-view check and unchanged source inputs. A success label, duplicate or
missing result, failed subtest, skipped build or empty owner cannot manufacture
coverage. Existing evidence and source-directory aliases are rejected rather than
overwritten. Exceptions and interruption retain an unsuccessful report; a delivery
report may explain a genuine environment-limited check, but must not relabel that
check or its affected criterion as passed.

Record the command's actual results with the delivered source identity. Do not
copy a successful result from another checkout or confuse a valid coverage map
with executed verification. Source manifests intentionally exclude temporary
caches, Git storage and delivery metadata; they bind the maintained test inputs,
including the protected tracker contents as observed for this run.

## Boundaries

Offline interpretation is not model execution, account access, pricing, live
catalogue verification or service authorization. No provider facts are refreshed
by this gate. Linux execution does not establish macOS or minimum-Python execution;
only the reported host/interpreter was exercised. Independent platform tasks
07.01/G07.1 and the later G23.1 release gate retain their own requirements and
status. This gate does not declare the entire project complete.
