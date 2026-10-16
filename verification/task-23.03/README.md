# Task 23.03 — recovered execution and report repair

Request `bd72b9aa-dd13-44f2-8ff7-7ea4b5093b22`, immutable attempt
`a755ea4b-7155-43a2-a180-5ae3decae2ab`, baseline
`43a12027478ffd78c3376c141e70728164082c8c` plus the reviewed qualification changes.
The source ledger and its existing 07.01/G07.1 and downstream gates are unchanged.
This is not a whole-project, live-provider, native-macOS or final-release claim.

## Recovered complete row, not a new full-suite execution

The authorized rejected ZIP was inspected as untrusted input. Only six reviewed
baseline changes and its four source/evidence additions were recovered; no Git
history, tracker, dependency or other baseline source was replaced from that ZIP.
The old completion report was not accepted as verification authority.

The raw `evidence-repair/linux313-022/` campaign inside
[platform-repair-evidence.tar.xz](platform-repair-evidence.tar.xz) records the
maintained platform runner executing **4,284 cases in 243 modules**, with zero
failures, errors, skips, expected failures or unexpected successes. It began
`2026-10-15T13:56:35.299751+00:00` and ended
`2026-10-15T14:34:21.872430+00:00`. Actual identity: Debian GNU/Linux 13.3,
Linux x86-64, CPython 3.13.5, `/bin/bash` 5.2.37(1)-release, Git 2.47.3,
UID/EUID 1000, setuptools 78.1.1 and wheel 0.45.1. This is not hosted Ubuntu
or native macOS evidence.

This request rechecked every module log hash and final unittest summary, every
case/module identity and process receipt, complete discovery, the raw archive's
1,071-file byte inventory, and exact equality of all maintained source inputs to
that completed campaign. The source-input manifest SHA-256 is
`8c2f4ecbfcd84d2f822368b8cedd32bc6c61c375d6caa8ac63f74191a7ce88b4`;
the suite-report SHA-256 is
`c65e2fad3dd1074a231d414c1dea60269a32ecdaf3cec20c2c01bf1fb70d818a`.
All 819 baseline leaves and 60 protected leaves remain present; the original 21
release-tool test methods are unchanged, with 12 additional regression tests.

This is recovered same-attempt, agent-reported execution, not independently
attested execution and **not a claim that this repair reran the entire row**.
The instruction to retain finished work and repair its reporting applies: the
maintained inputs still match. No partial campaigns were merged into a pass.
Historical PIDs were not checked against this new process namespace as if PID
reuse could prove old cleanup; new cleanup regressions use actual new processes.

## Fresh execution in this request

The current host again supplies Debian/Linux x86-64, CPython 3.13.5 and system
Bash 5.2.37. A new credential-free, unprivileged test environment was created from
the supplied system Python and local build-tool resources, without dependency
pin changes, network package installation, provider credentials or Git LFS.

**202 focused managed-project cases passed**: 33 release-runner cases, five
recorder regressions, 72 worker cases, 43 file-location cases, 48 trust cases and
the integrated five-provider packaging case. The packaging case executed 477
child commands over real source, source-ZIP, sdist, wheel, editable, relocated and
wrapper modes, verifying 126 application leaves and 26 provider/resource leaves.
Eight additional external report-contract regression tests passed, including
negative controls for both exact rejection defects.

The first fresh packaging run failed: the test-private directories were placed
below non-sticky group-writable `/mnt/data`, correctly rejected by the unmodified
trust-store ancestor checks. That runnable assertion failure remains failed in
the report. Private HOME/XDG/TMP directories were relocated beneath a mode-0700
UID-1000 directory in root-owned sticky `/tmp`, retaining umask 0022. The complete
unchanged packaging case then passed. No permission assertion or trust check was
removed, and this repairable setup issue is not a verification exception.
An external audit initially assumed an optional `interrupted` report field was
always present; its KeyError and corrected successful rerun are also retained.

The earlier umask-0077 wheel-mode assertion, interrupted campaigns, failing
supervision probe and historical audit failures remain in their original logs.
Runnable failures resolve only to strictly later successful checks. The four
historical runtime-acquisition/native-host preflight errors had been mislabeled
`failed`; only those classifications were corrected to `error`, retaining exact
argv, nonzero exits and diagnostics. Raw DNS errors and preflight `setup_error`
reports establish that no product assertions ran in those four checks. No
assertion failure was converted to an environmental skip or to a pass.

## Evidence and remaining verification

[platform-recovery-evidence.tar.xz](platform-recovery-evidence.tar.xz) retains
this request's new raw command receipts, logs, failed and passing packaging
reports, focused outcomes, external audits, protocol-negative controls and tool
limitations. `FILES.json` inventories its data bytes. Subsequent report-only
archive validations are retained in the current metadata notes to avoid changing
this evidence archive recursively.

The two older archives are preserved byte-for-byte as historical raw evidence:
`platform-evidence.tar.xz` SHA-256
`027e5afdfb021b42f49871f96b76a794a6f03a6541e67399464c8e4998456882`, and
`platform-repair-evidence.tar.xz` SHA-256
`86f925c67ef4770ae7e452076f90ed24a88762ccd352cb9ab0cdf7eb93020b6a`.
71 historical top-level raw command receipts were recovered and compared with
exact recorded argv/outcomes. Historical test 74 survives only as a note-level
exit observation; its incomplete old validator is not release evidence. The
new negative controls reproduce and reject its overlooked correlation defect.

Linux/Python 3.11, native Intel Darwin/Python 3.11, and native Apple Silicon
Darwin/Python 3.13 with actual system Bash remain unverified. A fresh ordinary
`uv python install 3.11` failed at DNS lookup. The tool-assisted download route
also could not retrieve the restricted binary URL; no runtime was obtained.
Native-host preflight again reports Linux/x86-64 rather than Darwin/arm64. No
compatible runtime or native host is supplied in either authorized archive.

All historical and current intended missing-row commands remain skips with null
exit status, grouped under the sole requested `task-definition` criterion in one
verification exception. Provision those actual environments and run the
maintained platform runner, checking exact identities and complete outcomes.
Independent **07.01/G07.1** and later **23.04/23.05/G23.1** remain pending.
Current exact commands, failure resolutions, environment limitations and source
inventory are in
`.projector/runs/23.03/a755ea4b-7155-43a2-a180-5ae3decae2ab/notes.md` and
its adjacent `result.json`.
