# Selection and deferral previews (45.02)

`select`, `defer` and `undefer` can be previewed like the other native
mutations. A client reviews the consequences, then applies exactly what it
reviewed, or nothing.

```bash
queuetie select 01.03 --reason "Shorter first" --dry-run --json
queuetie select 01.03 --reason "Shorter first" --expected-revision SHA256 --json
queuetie defer 01.01 --reason "Waiting on review" --until 2026-11-01 --dry-run --json
queuetie undefer 01.01 --dry-run --json
queuetie select --clear --dry-run --json
```

```python
preview = project.command("defer", {"ident": "01.01", "reason": "Waiting", "until": "2026-11-01"}, dry_run=True)
project.command("defer", {"ident": "01.01", "reason": "Waiting", "until": "2026-11-01"},
                expected_revision=preview.revision)
```

## What a preview contains

The preview is the shared native preview report (as for `edit` or `done`
previews):

- `selection` before and after;
- `eligibility_changes` (for example `ready -> active` or `ready -> deferred`),
  `fields` and `files`;
- `revalidate_on_apply: true`.

It adds:

- `deferral`: the unit's deferral before and after: mode, reason, `until` and
  `remaining_days`, or `for_commits` and `remaining_commits`, and the state.
  `null` means none.
- `recommendations`: the forecast before and after, as `queue_status`, the
  `forecast` units and the `next` recommended unit.
- `revision` and `generation_revision` (equal): the reviewed generation. It is
  the same opaque token as `Snapshot.revision` and `queuetie revision`, and the
  API's `OperationResult.revision`. See
  [reviewed CLI revisions](REVIEWED-REVISIONS.md).
- `time`: the UTC date and Git HEAD the preview was evaluated at.

## Guarantees

- **Nothing written:** a preview takes no lock (and creates none), writes
  nothing, and never writes and rolls back. To cancel, simply don't apply.
- **Reviewed apply:** applying with `--expected-revision` (or the API's
  `expected_revision`) rechecks the token under the writer lock. The token binds
  every managed file, the Git HEAD, the UTC date and whether each lease has
  expired. So any of these refuses the stale review with `conflict` /
  `stale_revision` and no writes:
  - a concurrent edit or note;
  - a new commit (commit waits);
  - a new day (date waits);
  - a lease expiring.
- **Same refusals:** previews refuse exactly as applying does. Blocked work
  (`unmet_prerequisites`), deferral of active work, undeferring work that isn't
  deferred, off-plan or optional work, and another claimant's live lease with
  `--claimant` ([claim-aware actions](CLAIMS.md#claim-aware-lifecycle-actions-4504))
  all fail with the same error.
- **Same consequences:** clearing a selection, choosing a non-recommended unit
  (which needs a reason), commit waits (which need Git) and date waits behave as
  they do when applied.
- **Optional:** without `--expected-revision`, select, defer and undefer behave
  as before.
- **`sync` has no preview:** it recovers interrupted publications. Use `check`
  to inspect the project.
