# Provider discovery and trust acceptance — G15.1

G15.1 accepts completed implementation members 15.01–15.08. It introduces no
runtime behavior: the gate checks maintained regression ownership, exact source
identities, actual installation receipts and strict generated-view validation.
Live status remains in TASKS and DONE. The separately added
[planning lifecycle backlog](PLANNING-LIFECYCLE-PLAN.md) remains pending.

## Member crosswalk

| Member | Contract | Maintained regression owners |
| --- | --- | --- |
| 15.01 | Mandatory installation-relative bundled discovery, including disabled candidates, independent of CWD and optional settings. | `test_provider_discovery`, `test_provider_discovery_integration` |
| 15.02 | Captured XDG/user/project file locations, safe nonrecursive metadata enumeration, deduplication and explicit incomplete-root diagnostics. | `test_provider_file_locations`, `test_provider_file_locations_integration` |
| 15.03 | Active-interpreter entry-point metadata, declared distribution/dependency identities, duplicates and malformed registrations, without importing plugins. | `test_provider_entry_points`, `test_provider_entry_points_integration` |
| 15.04 | Exact candidate bindings, explicit bundled replacement, untrusted/disabled/stale failures without fallback or implicit authorization. | `test_provider_registry`, `test_provider_registry_integration` |
| 15.05 | User-local pinned artifacts, captured helpers/resources/dependencies, distinct directory policy, concurrent approvals and revocation. | `test_provider_trust`, `test_provider_trust_integration` |
| 15.06 | Native layered configuration, per-provider non-secret settings, input fingerprints and user-owned execution ceilings. | `test_provider_configuration`, `test_provider_configuration_integration` |
| 15.07 | Metadata-only list/show, explicit source review, independently authorized interface loading/conformance and scoped approve/revoke. | `test_provider_admin`, `test_provider_inspection`, `test_provider_admin_integration` |
| 15.08 | One guarded discovery scenario across copied source, relocation, actual editable install, sdist-built wheel and fresh/reused wrapper. | `test_provider_installation_qualification`, `test_provider_installation_integration` |

These owners contain 351 current tests. Their actual passing records must be
matched to current discovery and source hashes, not inferred from this count.
The complete suite and shared installed-distribution test retain all inherited
assertions. Existing runtime tests additionally exercise approved parsing and
fault containment; G14.1 owns that broader accepted runtime scope.

## Concrete integration and failure evidence

Run [the maintained discovery verifier](../scripts/verify_provider_discovery.py).
Its [shared scenario](../tests/provider_installation_scenario.py) executes 31 CLI
commands in 13 phases and six positive audit controls per installation. The five
modes are source, physically relocated source, actual editable installation,
installed wheel built from a verified source distribution, and fresh/reused
wrapper. CWD and project are outside the application installation.

The scenario packages deliberately broken provider fixtures into disposable
copies before building. Their exact bytes are verified through sdist/wheel and
installed origins. A real installed entry-point wheel declares a deliberately
absent dependency; the verifier never fetches it. No poisoned fixture is added
to the delivered runtime package.

Checks cover standalone/layered origins, disabled bundled visibility, optional
sources and CWD changes, forbidden configuration, untrusted bindings, explicitly
reviewed replacements, ambiguity, stale/disabled bindings, revocation, missing
and unsafe roots, missing bundled roots and ordinary tracker independence.
Actual-PID/interpreter/package receipts establish which process ran. Six separate
positive controls prove detection of source reads, bundled/entry-point imports,
direct execution, worker launches and network resolution. A swallowed violation,
wrong receipt, absent command or merely nonzero control exit cannot pass.

The focused suites cover unreadable/symlink/special-file paths; metadata bounds;
wrong interpreters; duplicate registrations; incomplete scans; changed approvals,
helpers, directories and project scopes; copied projects; malformed stores;
concurrent writers; capture/execution races; configuration ceilings and stale
inputs; explicit no-parser inspection; conformance failures and stdout purity.
Their shared scenarios run real source, wrapper and installed commands.

## Reproduce and complete

Use a non-root interpreter with local setuptools/wheel, Git, Bash and ordinary
non-setgid temporary directories. New output paths preserve earlier attempts:

```bash
python3 -B scripts/verify_provider_discovery.py --output /tmp/queuetie-discovery-gate
python3 -B scripts/test.py --json-report /tmp/queuetie-full-suite.json
./queuetie check --generated --strict-evidence
./queuetie status --sequence provider-discovery --json
```

The recorded full run may use isolated groups of whole test modules, but must
reconcile every discovered test ID exactly once with zero failures, errors,
skips, expected failures and unexpected successes. Gate review verifies all
eight members complete, G15.1 pending, actual passing owner records, complete
five-mode scenario results and strict generated-view checks before invoking
queuetie's own `done G15.1 --message-file ...`. Only G15.1 is completed. New
planning tasks, 07.01/G07.1 and downstream provider/policy work remain pending.

## Scope and delivery limits

Discovery and recorded trust previews are not fresh execution authorization.
Bindings do not grant trust. Fingerprints identify reviewed bytes; they are not
signatures, a sandbox or proof of an arbitrary executable dependency closure.
Approval covers the documented captured artifact, while Python, its standard
library and the installed queuetie runtime remain trusted. Revocation cannot
undo code already executed. Project TOML cannot approve its own code.

`show --load` and `check` without a suite check an imported interface without
calling a model parser. Explicit corpus conformance is separate. Neither proves
model availability, credentials, account access or actual model execution.
Ordinary task commands remain provider-free. Automatic model-policy integration
and first-party production plugins are separately tracked.

Qualification records the actual OS/interpreter. Python 3.11 grammar checking
is not execution under Python 3.11, and Linux testing does not establish macOS
support. Runtime code, tests, fixtures, initial seed and maintained scripts are
preserved. Build a complete source ZIP, verify its CRC/content/mode manifest,
extract it afresh and run wrapper, tracker and package-sensitive checks. Report
precisely whether the entire suite or a focused subset was rerun from that ZIP;
never label source-suite evidence as a second complete archive execution.
