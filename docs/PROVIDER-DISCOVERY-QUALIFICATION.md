# Bundled discovery qualification — 15.08

Task **15.08** qualifies the combined discovery, configuration, registry and
recorded-trust boundary through the actual public CLI. It adds reusable developer
tooling and regression tests, not a new runtime discovery rule or a production
provider. The [15.01–15.07 implementation](PROVIDER-ADMINISTRATION.md) supplies the
behavior under test. Gate G15.1 remains a separate acceptance item.

## Reproduce the five-mode workflow

From a checkout or an extracted source distribution, with the local development
build dependencies installed:

```sh
python3 -B scripts/verify_provider_discovery.py --output /tmp/queuetie-discovery-evidence
python3 -B scripts/verify_provider_discovery.py --mode wheel --output /tmp/queuetie-wheel-discovery
python3 -B scripts/test.py --pattern 'test_provider_installation*.py'
python3 -B scripts/test.py
```

Use a new output path for each attempt. Existing evidence is never overwritten.
Output must be outside the source inputs, or under `build/` or `verification/`.
The tool records setup errors and incomplete runs as failures, not skipped passes.
It requires a local setuptools/wheel backend, venv/ensurepip, Git and Bash; all
builds and installations disable package-index access and dependency installation.
It never installs anything into the invoking interpreter. Temporary environments
and source copies are removed after each invocation.

| Mode | Actual installation exercised |
| --- | --- |
| `source` | Copied source loaded by an isolated interpreter, from an unrelated working directory. |
| `relocated` | The same source is physically renamed to a Unicode/space-containing location; the old root no longer exists. |
| `editable` | An actual editable wheel is built and installed offline into a fresh environment; the installed console script runs the scenario. |
| `wheel` | Every maintained source input is verified in an extracted sdist; the application wheel is built from that sdist and installed without source `PYTHONPATH`. |
| `wrapper` | The actual wrapper bootstraps a new environment, runs every scenario CLI command, and reuses the unchanged bootstrap marker. |

All five modes invoke **the same shared fixture**, not similar independent tests.
CWD and the addressed project are outside the application package. An additional
CWD change verifies that discovery remains bound to the running installation and
explicit project, rather than an incidental working directory.

## Fixtures are packaged, not patched into the delivered product

The runner first copies the maintained source inputs and verifies that copy. It
then adds four deliberately unusable `qt1508_*` provider files and a raising
package initializer **only to the disposable copy**. Fixtures include invalid
syntax, a missing optional dependency, an import-time failure, and output. The
injector refuses to overwrite an existing provider or invent a missing bundled
package.

For wheel qualification these exact fixture bytes pass through the source
distribution and application wheel. Their hashes are verified in the sdist,
wheel and installed package. An actual separately built plugin wheel registers a
competing installed provider and declares a deliberately unavailable dependency;
`--no-deps` leaves that dependency absent. The active interpreter checks its
absence without trying to import provider code.

The submitted queuetie source/package contains **none** of these poisoned
fixtures. Its original `provider_plugins/__init__.py` stays unchanged. Codex,
Claude, Grok, Kimi and DeepSeek remain owned by Groups 17–21; this test is not an
implementation or conformance claim for those providers.

## One shared set of boundary checks

The scenario issues 31 actual public CLI commands in 13 ordered phases:

| Phase | Assertions |
| --- | --- |
| Standalone bundled inventory | Disabling optional discovery and using misleading environment variables cannot remove the installation-owned root. |
| Layered origins | User/project lookalikes, duplicate paths and an installed entry point remain visible and external; none silently shadows bundled code. |
| Disabled bundled candidates | Native user disabling survives a higher project layer with an empty list. Candidate identity and origin are retained, including standalone operation. |
| Optional sources and CWD | CLI switches suppress only optional user/entry-point sources; changing CWD preserves the same discovery snapshot data. |
| Forbidden configuration | Project attempts to set `include_bundled` or replace the bundled directory fail rather than taking effect. |
| Untrusted binding | An explicit external binding without independent approval does not select or authorize that provider. |
| Reviewed replacement | Source review and fingerprint-bound approval are explicit. The bound external selection retains its origin and replacement record. Metadata inspection still labels recorded trust as unverified. |
| Ambiguity and replacement | Competing trusted candidates remain ambiguous. Disabling the bundled candidate alone does not authorize external replacement; a binding is still required. |
| Failed bindings | Disabled and stale bindings fail without fallback while bundled rows remain visible. |
| Revocation | Recorded approval revocation makes a binding untrusted; removing that binding permits the original bundled choice. |
| Missing/unsafe optional roots | Missing optional paths differ from incomplete symlink-root observations; neither replaces the bundled root. |
| Missing mandatory root | Temporarily removing the real bundled directory reports it missing and prevents automatic substitution of project lookalikes. The directory is restored even on failure. |
| Ordinary task tracking | Add/status/plan preserve opaque model requests without provider validation. Read-only administration leaves all tracker files unchanged. |

Source, configuration, candidate and package preservation checks accompany these
assertions. Deliberate config/approval changes occur only in disposable projects
and user directories. No worker parses or imports a provider during this scenario.
The explicit review/approval commands read source bytes; ordinary metadata-only
list/show operations do not.

## Audit guards and positive controls

A temporary test-only `sitecustomize` hook activates **only for an individually
identified CLI invocation**. Each final CLI process writes a readiness receipt
with its actual PID, nonce, running package and interpreter. A missing receipt,
wrong package, mismatched PID, duplicate nonce, unexpected output stream, or
logged forbidden attempt fails the scenario even if the CLI swallowed an error.
Build and installer processes do not activate this hook. Installed modes add
only a temporary hook directory to `PYTHONPATH` (not application source), avoiding
a distribution-provided `sitecustomize` shadowing the test hook. The runtime
package origin is independently checked in every command receipt.

The hook rejects provider-source reads during metadata inspection, provider
imports, direct compile/exec of candidate code, worker launches, and network
access. Source review/approval permit reads, never execution. Ordinary tracker
commands may invoke their exact existing Git HEAD probe; this exception does not
permit Python workers or arbitrary shell commands.

After the normal commands, six deliberately failing subprocesses prove the
controls detect source reading, bundled package import, installed-provider import,
direct execution, subprocess launch and network resolution. These expected
nonzero exits are positive test controls, not successful provider validation.
The evidence validator requires their specific event, PID and nonce as well as
all phase command counts. The hook is removed in `finally`, including failed runs.

This is test instrumentation of these invocations, not an OS sandbox, a security
proof, or a guarantee about arbitrary Python startup code. Interpreter startup
and the installed application remain trusted test inputs. Runtime approval and
worker isolation retain their [documented boundaries](PROVIDER-TRUST.md).

## Evidence and regression ownership

The runner's `result.json` records selected modes, setup identity, command logs,
exit statuses, artifact hashes, actual interpreter/package locations and input
preservation. Each mode retains `scenario.json`, six control results, per-command
receipts and build/install command transcripts. Interrupted, incomplete, changed
or failed modes never produce an aggregate pass. A one-mode pass is only a
one-mode claim; use the default `all` to qualify every mode.

The [shared fixture](../tests/provider_installation_scenario.py),
[evidence/guard tests](../tests/test_provider_installation_qualification.py),
[five installation tests](../tests/test_provider_installation_integration.py), and
[runner](../scripts/verify_provider_discovery.py) are shipped in source and sdist.
Existing focused regression ownership remains unchanged:

| Boundary | Existing tests |
| --- | --- |
| Installation root and filesystem metadata | `test_provider_discovery.py`, `test_provider_file_locations.py` |
| Active-interpreter entry points | `test_provider_entry_points.py` |
| Bindings, ambiguity and disabled candidates | `test_provider_registry.py` |
| Artifact approval, revocation and user-store safety | `test_provider_trust.py` |
| Configuration precedence and input freshness | `test_provider_configuration.py` |
| Public metadata, review and administration | `test_provider_admin.py` |

Run those focused modules and the complete suite alongside this acceptance
workflow. It does not replace adversarial unit tests, the runtime qualification
owned by 14.08, whole-product qualification in Group 22, or platform release gates.
Linux results do not establish macOS or Python 3.11 runtime compatibility; record
the actual OS/interpreter for every run.
