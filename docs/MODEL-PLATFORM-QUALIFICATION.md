# Actual model/provider platform qualification (23.03)

This task qualifies **available real environments**, not a configured CI matrix
or inherited 0.16.0 results. The [platform runner](../scripts/verify_platform.py)
is shared with [07.01](../TASKS.md#todo-07-01). Its support targets and installation
prerequisites remain in [PLATFORMS.md](PLATFORMS.md); no task state is changed by
running it. The final platform gate [G07.1](../TASKS.md#todo-g07-1) is independent.

## Run the actual available row

Prepare a dedicated Python environment using `requirements-dev.txt`. Run as an
unprivileged user, with private user-owned HOME/XDG/TMPDIR directories (temporary
directories must actually have mode 0700, not inherited shared-directory setgid
bits). Start from an allowlisted environment without credentials, ambient Python
or shell startup overrides. Test-only setuptools/wheel may be provisioned from
compatible local distributions; do not change dependency declarations. All
project checks and wrapper/installed workflows run with package-index access
disabled. A fixture's positive startup-guard controls must still execute.

For the available Linux x86-64 / Python 3.13 row, from the project root:

The recorded build uses umask `0022`; HOME and temporary directories remain
explicitly private (`0700`). Preserve the actual umask with the execution evidence:
a restrictive `0077` changes the current build backend's wheel member permissions
and is correctly rejected by the unchanged source-mode comparison. That failed
build is not a passing row or an environmental skip. No arbitrary-umask support
claim is inferred from qualifying this concrete setup.

```bash
umask 022
python3.13 -B scripts/verify_platform.py --bash /bin/bash --workers 4 --timeout 10800 \
  --expect-python 3.13 --expect-system Linux --expect-machine x86_64 \
  --output /tmp/qt-model-platform-linux-newer
```

Use a new output directory, the actual intended interpreter, and the selected
Bash. Optional bounded parallelism uses the existing fresh per-module recorder;
one worker retains sequential execution. Neither choice reduces discovery. The
runner copies maintained inputs into a path containing spaces, executes
full `test*.py` discovery, records exact source bytes/modes, and rejects source
changes. Do not replace this invocation with a focused test pattern or call a
Linux result macOS evidence. A row covers the reported actual OS/kernel/version;
it does not establish that the matrix's hosted runner image was used.

Inspect `result.json`, `inputs.json`, `unittest.json` and `unittest.log` together.
Check the real/effective user IDs, full Python/executable, OS/machine, Bash and
build versions; process outcome and exit; both source-preservation checks;
`suite_identity_matches` and `supervision_matches`; exact discovered/executed counts; and all individual
case IDs/outcomes. Parallel runs also retain the frozen discovery plan and every
module command/report/log under `modules/`, and require successful process receipts
for exactly the executed modules. Those modules inherit the row supervisor's
process group, so row timeout/interruption terminates the modules and their
non-detached children too; standalone module recording keeps its own timers.
Aggregate success counts alone are insufficient. A passing
row requires every case exactly once and no failures, errors, skips or expected
failures. A skip or setup failure is not a passing release row.

## Required behavior in that execution

The full suite retains the inherited regression owners and the model/provider
checks mapped by the [frozen release plan](MODEL-RELEASE-MATRIX.md). In particular:

| Behavior | Maintained execution owners |
| --- | --- |
| Selected workers, hung/noisy providers, signals, timeout/interruption and supported descendant cleanup | `test_provider_worker`, `test_provider_worker_protocol`, `test_provider_worker_integration`, `test_provider_worker_limits_integration`, `test_provider_limits`, `test_provider_worker_bounds`, `test_provider_runtime_integration`, `test_provider_runtime_qualification` |
| Captured project-relative/XDG/HOME paths, unsafe files/ancestors, artifact approval/revoke and changed code/helpers | `test_provider_file_locations`, `test_provider_file_locations_integration`, `test_provider_trust`, `test_provider_trust_integration`, `test_model_stale_publication_integration` |
| Actual active-interpreter entry points and installation-root provenance | `test_provider_entry_points_integration`, `test_provider_installation_integration`, `test_provider_installation_qualification` |
| Real sdist-built wheels, editable/relocated source, fresh/reused Bash wrapper, all five bundled providers and offline/no-credentials controls | `test_distribution`, `test_first_party_packaging`, `test_first_party_offline`, `test_model_documentation`, the five provider integration/CLI suites |
| Evidence decisions themselves: exact identities, incomplete/duplicated case and module reports, skips, timeouts and source preservation | `test_release_tools` |

The tiny subprocess fixtures in `test_release_tools` test reporting decisions;
they are not product/platform qualification in place of the complete row. Worker
containment is still not a security sandbox, and supported process-group cleanup
does not promise cleanup of arbitrarily detached/re-sessioned descendants. Offline
provider validation is not a live model invocation or account-access claim.

## Preserve unavailable rows and scope

The following observations describe the initial 23.03 campaign. Current actual
executions are recorded in docs/PLATFORMS.md; they do not relabel older evidence.

The initial 23.03 environment provides Linux x86-64, CPython 3.13.5 and system
Bash. No Python 3.11 executable or macOS host is supplied. An ordinary local
Python 3.11 provisioning attempt using the available `uv` installer failed at
DNS resolution of the runtime download host; no interpreter was installed by
that attempt. There are no support bundles in this request supplying another
runtime or OS. The concrete attempt, identities, commands, complete available-row
results and remaining verification gaps belong to the
[task execution record](../verification/task-23.03/README.md), not this test plan.

The minimum-Linux row remains unexecuted until a real Python 3.11 environment
runs the same command with `--expect-python 3.11`. The Intel macOS/Python 3.11 and
Apple Silicon macOS/Python 3.13 rows require actual Darwin hosts with matching
architectures and system `/bin/bash`, not Linux compatibility parsing or a shell
proxy. Run the [manual workflow](../.github/workflows/release-verification.yml)
on legitimately available infrastructure, or the local runner on those hosts,
and retain its complete reports. For that initial campaign, system Bash 3.2
behavior remained unverified without the actual shell. Those missing rows did not
block independently usable 23.03 implementation or satisfy 07.01/G07.1.

No configuration, test filter or task requirement is relaxed to make an
unavailable row pass. The source/fixture checks performed here do not replace
23.04's separately owned immutable-final-artifact verification, 23.05's release
closure, or G23.1. No package version, provider capability data, trust policy or
protected tracker input is changed by this qualification work.
