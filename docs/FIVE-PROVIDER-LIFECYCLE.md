# Five-provider lifecycle and concurrency qualification

Task 22.03 joins the native model-request lifecycle to the real bundled
`codex`, `claude`, `grok`, `kimi` and `deepseek` providers. The maintained
qualification command runs ordinary tracking, explicit local interpretation,
controlled provider failures and concurrent publication in one captured source
installation. It does not invoke a model or contact a provider service.

The production contracts remain [native model requests](MODEL-OVERRIDES.md),
[authoring validation](MODEL-VALIDATION.md),
[joint work units](MODEL-UNITS.md),
[lifecycle preservation](MODEL-LIFECYCLE.md), and
[stale publication](MODEL-STALE-PUBLICATION.md). This qualification adds executable
integration coverage for those contracts without another authoritative model
field, validation cache, scheduling policy or journal format.

## Reproduce the integrated check

From a source checkout with Python 3.11 or later:

```bash
python3 -B scripts/verify_five_provider_lifecycle.py --output /tmp/qt-five-provider-evidence
```

Choose a new output directory for each attempt. The runner preserves actual
command arguments, exit statuses, diagnostic streams and check evidence in
`lifecycle.json` and `concurrency.json`; `report.json` records the combined
outcome and the captured source manifest identity. A partial run remains failed.
Failed work directories are retained for diagnosis. A successful run removes
its disposable source and tracker fixtures after verifying source preservation.

The runner uses the current Python interpreter and a copied source package. Its
homes and configuration/trust fixtures are private temporary directories. Set
`TMPDIR` to an appropriate private location under safe ancestry if the default
temporary location is unsuitable. Production checks deliberately reject user
configuration beneath a non-sticky directory writable by other users; changing
that policy is not a test-environment workaround.

For development, run the focused scenario tests:

```bash
python3 -B scripts/test.py --pattern 'test_five_provider*.py'
```

The separate regression owners are `test_model_validation.py`,
`test_model_publication.py`, `test_model_stale_publication.py`,
`test_model_lifecycle.py`, `test_model_units.py`,
`test_model_resolved_inspection.py`, `test_model_checks.py`,
`test_snapshots.py` and `test_catalogue_snapshot.py`. Their lower-level fault
matrices complement this shared public-command scenario.

## Coverage and evidence boundaries

| Contract | Integrated evidence |
| --- | --- |
| Authoring policy | Real bundled interpretation of retained provider-specific fixture requests; required and auto validation, explicit skip, invalid requests and batch refusal. |
| Raw and resolved inspection | Exact stored pairs alongside provider-specific descriptions and provenance; derived interpretations do not become task authority. |
| Joint units and selection | Member requests and aggregate states remain visible while ordinary planning and selection follow the existing tracker rules. |
| Generated views and comparison | Model-aware projections and exact differences agree with the canonical request; read-only operations preserve tracker inputs. |
| Completion, reopen, remove and restore | Requests survive lifecycle transitions and archives; existing completion evidence remains literal and retained. |
| Unavailable, disabled, untrusted and broken candidates | Controlled substitutions expose the appropriate local resolution outcomes while ordinary tracking continues. |
| Stale task, configuration, code and trust inputs | Real process barriers allow an independent change after validation; publication rejects the stale attempt and a fresh command can recover. |
| Snapshot coherence and lock ownership | Readers observe a captured generation, and an independent writer can progress while a provider worker is paused. |
| Batch failures and interrupted publication | Rejection before publication preserves all members; interrupted writes use the existing receipt/sync recovery boundary and preserve journal semantics. |

Provider-specific inputs come from the retained conformance fixtures, so the
qualification tests the semantics shipped in the captured source. It does not
turn an unknown model warning into an assertion of service availability or
substitute a universal grammar for the five provider grammars.

The original source package is never used as the mutation target for hostile
tests. Unavailable-candidate tests temporarily remove a provider from a disposable
installation and restore its exact bytes and mode. External code and trust tests
use explicitly selected, reviewed local fixtures. Test-only startup hooks expose
process barriers and observations; they neither approve production code nor
replace validation decisions. These controls are test instrumentation, not a
security sandbox for arbitrary Python.

## What the evidence means

A passing scenario establishes the assertions made by that executed source run.
No task completion message is rewritten to claim model execution. Local
interpretation reports are current derived descriptions, including when the
request belongs to an archived task; they are not historical execution receipts.

This task owns lifecycle and concurrency integration. Installation matrices,
editable and wheel distribution qualification, other operating systems, minimum
Python execution, large-catalogue cost measurements and final release gates have
their own tracker owners. The runner does not report those unexecuted checks as
passing or update the project's task ledger.
