# Release verification — queuetie 0.1.0

## Final result

**105 tests passed; zero failures, errors, or skips.**

Command: `python3 scripts/test.py` from the source root.
Recorded duration: 155.384 seconds (an observation, not a performance target).
The complete console log is supplied alongside the ZIP as
`queuetie-0.1.0-verification.log`.

| Test area | Passing cases |
| --- | ---: |
| Inherited dependency, planning, state, evidence, and concurrency regressions | 46 |
| New init/status/add/edit/completion/path and publication behavior | 43 |
| Full user-supplied Plymux catalogue/journal compatibility | 6 |
| Actual Bash/venv bootstrap, isolation, retries, and invocation | 9 |
| Source distribution, wheel, and isolated installed CLI | 1 |
| **Total** | **105** |

Negative cases assert expected rejection; deliberately failed dependency installs,
invalid CLI arguments, and injected I/O failures are not untested successes.
The final complete suite passed after correcting the issues found during development.

## Environment

- Python 3.13.5.
- Linux-6.18.44-x86_64-with-glibc2.41.
- git version 2.47.3.
- GNU bash, version 5.2.37(1)-release (x86_64-pc-linux-gnu).
- Build backend available for distribution testing: setuptools 82.0.1.

The distribution case built a source archive and a wheel from a clean source
copy. It inspected archive members and executable mode, installed the wheel into
a separate venv with no package index access, removed the checkout's PYTHONPATH,
and ran init/add/edit/status/done/check and module-version commands there.
The wrapper cases used source, project, symlink, and venv paths containing spaces;
tested simultaneous first bootstraps; proved stable reuse; and rejected failed
setup without dispatching a task mutation. The import-isolation regression
confirmed that project files and an ambient PYTHONPATH cannot shadow the product.

All application tests use local temporary files and local Git histories. The
wrapper and distribution tests explicitly disable package-index access. No network
service, linked account, Plymux build, or Plymux application test is needed.

## Additional checks

`bash -n queuetie` and Python compilation of `src`, `scripts`, and `tests` passed.
Maintained README/documentation file links resolved. All four supplied Plymux
fixtures match the uploaded originals byte for byte. Original identities are in
[PROVENANCE.md](PROVENANCE.md).

Code/test/fixture input fingerprint (SHA-256 over the sorted path/hash mapping):

```text
b3889cf2e377a949fb50bda8cb4f87edbbdcd4c482fe525018731e76b2bb734b
```

The fingerprint covers 29 source, test, fixture, and packaging-input files;
release documentation and transient test logs are excluded.

## Corrections found during development

A distribution-test harness initially reused a positional argument after the
build backend changed `sys.argv`; retaining the destination before the calls
fixed the test, and the isolated build/install case passed afterward. A separate
launcher reproducer demonstrated project/ambient-module shadowing; isolated
bootstrap and safe-path package invocation fixed it. Both are covered by the
final passing suite.

## Verification limits

This run used Linux x86-64 and Python 3.13.5. macOS and other Python versions were
not executed here. Python 3.11+ and POSIX are the intended source compatibility
contract; native Windows and arbitrary network-filesystem locking/durability are
not claimed. Cooperative locking and per-file replacement do not form an
all-files database transaction; see [ARCHITECTURE.md](ARCHITECTURE.md).

The supplied Plymux journal contains historical implementation/test claims.
Queuetie compatibility testing verifies their preservation, not those application
claims. All task completions in tests affect disposable copies only.
