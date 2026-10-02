# Unplanned intake acceptance (G26.1)

G26.1 accepts the five `unplanned-items` members 26.01–26.05: native capture,
explicit reversible commitment, persistent review, lifecycle preservation, and
connected workflow qualification. The task's native completion record closes
this sequence through Queuetie; a valid map or a static review cannot close it.
The package version remains 0.20.1.

## Accepted member responsibilities

| Member | Accepted responsibility | Contract and actual regression owners |
| --- | --- | --- |
| 26.01 | Direct unplanned creation with stable identity, raw metadata, optional reason and native provenance; planned default, no delivery/gate obligation, bounded input and honest adoption | `UNPLANNED-CAPTURE.md`; capture/API/CLI/editor, creation recovery and installation tests |
| 26.02 | Reversible planned/unplanned actions; named consent, complete graph/unit/closure reconciliation, explicit fresh placement, retries, stale-input refusal and recovery | `UNPLANNED-COMMITMENTS.md`; public command/input/freshness/recovery/installation tests |
| 26.03 | Live review, raw filtering and bounded pagination, truthful overview and ID streams, generated documents, historical projections, explicit exits and no hidden promotion | `UNPLANNED-REVIEW.md`; review/API/CLI/view/installation tests |
| 26.04 | Edits, notes, retirement/restoration, execution cycles, interchange and snapshots retain exact current/historical disposition and provenance | `UNPLANNED-LIFECYCLE.md`; lifecycle/interchange/freshness/recovery/installation tests |
| 26.05 | One connected six-phase intake-to-recommitment workflow with real refusals and killed-writer recovery; differential planned/mixed behavior and provider-denial controls | `UNPLANNED-QUALIFICATION.md`; connected installation and paired differential tests |

`tests/fixtures/unplanned_intake/acceptance-map.json` names exact contract headings,
native fixture/scenario files and every discovered runtime case owned by these
members. Each coverage area has its own real test witnesses; free-form labels,
missing members, a partial convenient subset or an unrelated checker test cannot
replace that ownership. Each member retains source, fresh/reused launcher and
verified-sdist-built offline wheel cases. The map identifies 176 member runtime
cases at this gate; the complete regression also includes earlier functionality
and evidence-recorder/checker tests.

The fixture files are executable native scenarios, not fabricated completion
records. They author disposable trackers through the actual APIs/CLI. Existing
foundation contract oracles remain useful independent specification witnesses,
but are not classified as implemented runtime or executed public commands.

## Acceptance is bound to actual execution

`scripts/check_unplanned_intake.py` resolves the map without running tests or
changing native state. Without `--suite` its result has `map_valid: true` and
`evidence: null`; it makes no passing-execution claim. With `--suite`, it reuses
the maintained independent verifier to require the entire current discovered
inventory, exact per-case outcomes, module process exits and receipts, unchanged
log hashes and the complete frozen source manifest. Missing, failed, skipped,
interrupted, partial, stale or inconsistent evidence is refused.

All three maintained acceptance checkers can bind the same complete run. They
are independent map reviews sharing one strict evidence validator, not three
independent executions of the tests. A small passing checker harness is never
accepted as the product suite. The G26.1 checker itself has positive and negative
regressions for member/area omission, unrelated witnesses, omitted installations,
future-scope claims, malformed references, overwritten reports, incomplete runs,
changed logs/process receipts and stale source inputs.

`--allow-tracker-progress` is only for checking an already tested implementation
after a separately verified native selection, note or completion. It reports
changed tracker inputs explicitly and still refuses changed code, test, fixture,
script or documentation files. It does not validate the meaning of arbitrary
tracker edits. Gate completion and archive verification separately compare the
immutable baseline catalogue, journal and every prior native history record,
allowing only this gate's ordinary selection/notes and one completion cycle.

## Reproduce the acceptance checks

Run as an unprivileged user on a POSIX environment with Python 3.11+ and the
existing development build backend available. Use fresh output paths; no previous
run is resumed, overwritten or combined with a later run.

```sh
python scripts/check_unplanned_intake.py --output verification/local-map.json
python scripts/test.py --pattern 'test_unplanned_acceptance.py' \
  --json-report verification/local-acceptance-tests.json
python scripts/run_qualification.py --output verification/local-complete --workers 2
python scripts/check_planning_foundations.py --suite verification/local-complete
python scripts/check_sequence_moves.py --suite verification/local-complete
python scripts/check_unplanned_intake.py --suite verification/local-complete
./queuetie check --generated --strict-evidence \
  --strict-models --model-scope all --single-model-units
```

The focused checker tests and static map are not the complete suite. The full
run already executes the source/wrapper/wheel workflows, positive provider-denial
controls, hostile dependencies/closed gates, actual concurrent processes, stale
snapshots, and publication interruption owned by 26.01–26.05. Reuse those named
cases instead of inventing a second broad qualification or placeholder results.
The standalone `scripts/verify_unplanned_intake.py` remains available to retain
actual command stdout/stderr, named refusals and disposable tracker snapshots.

`verification/gate-G26.1/` records the immutable baseline/member review, exact
commands and outcomes, environment controls, fresh complete suite, all three
bindings, source preservation, native completion and final summary. The final
archive verifier rechecks every ZIP manifest entry and permission, reruns all new
acceptance tests and the connected installation qualification from extraction,
and exercises the ordinary CLI workflow. Its report is delivered beside the ZIP
to avoid requiring an archive to contain its own checksum.

## Scope and evidence limits

This gate accepts **only** `unplanned-items`. Public rejection with explicit
reasons, the dedicated decision register and rejection/reconsideration authoring
remain sequence 27 and G27.1. Lower-level rejection fixtures exercised for review
exclusion or shared transition composition do not implement those later public
workflows. Pending or rejected example features are not recorded as successful
implementations. No unrelated platform/release gate is closed.

A review action, priority/dependency change, optional override or elapsed wait
cannot plan work. Deferral is still a postponed planned commitment; retirement
is still an independent lifecycle axis. Earlier successful execution cycles are
preserved rather than rewritten as a planning decision. Empty delivery scope is
not a claim that every retained feature was implemented or a gate was completed.

Platform claims are limited to actual reports. The retained gate run uses Linux
x86_64 and CPython 3.13.5 in a clean offline-provisioned virtual environment under
an unprivileged user. No other Python runtime or operating system, live provider
execution or model service is asserted. Provider-denial guards are positive
controls for provider-free task operations, not provider compatibility results.
Digests bind recorded generations, not cryptographic authorship; a party able to
rewrite both source and all evidence is outside this integrity model. Publication
is recoverable multi-file publication, not filesystem-wide atomic rollback.

Later [27.01 rejection authoring](REJECTED-AUTHORING.md) does not broaden this
historical gate: its source changes and qualification have separate ownership.
