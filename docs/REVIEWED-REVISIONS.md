# Reviewed CLI revisions (45.03)

A CLI-JSON client, including one driving `queuetie` over SSH, can apply an
ordinary mutation only to the exact project generation it reviewed. This is the
contract the Python API offers through `expected_revision`, with the same token
and the same writer-lock check.

```bash
queuetie edit 01.01 --priority 8 --dry-run --json      # data.generation_revision
queuetie edit 01.01 --priority 8 --expected-revision SHA256 --json
queuetie revision --json                               # the current token, no preview needed
```

## Commands and tokens

**Whole-generation tokens.** `--expected-revision` takes a whole-generation
token for:

- `add` and `edit` (tasks and `--sequence` containers);
- `remove`, `reopen` and `restore`;
- `note`;
- `done`;
- `select`, `defer` and `undefer` ([state previews](STATE-PREVIEWS.md)).

Each of these commands' `--dry-run` reports that token as
`data.generation_revision`. The token is the same opaque revision as
`Snapshot.revision`, `Project.probe()`, `queuetie revision` and a Python
preview's `OperationResult.revision`.

**Operation-specific tokens.** Some commands keep their own token, which binds
the reviewed request as well as the inputs. Pass the `revision` from their own
preview:

| Command | Token |
| --- | --- |
| `add`/`edit --milestone` or `--release` | The proposal `revision` from its `--dry-run`. |
| `add --disposition rejected` | The creation review `revision`. |
| `disposition`, `move`, `prerequisites` | Their proposal `revision`. |
| `apply` | Required: the proposal `revision` from `apply --dry-run`, or a whole-generation token, which binds the inputs but not the request (48.02). |
| `claim`, `renew`, `release`, `takeover` | The claim proposal `revision`. |
| `baseline record`/`retire` | The baseline proposal `revision`. |
| `done` on a scoped gate | `--expected-acceptance`, alongside an optional generation token. |

A generic preview never has an operation-specific `revision` in place of
`generation_revision`, and the reverse is also true, so the two kinds cannot be
confused.

## Semantics

- **Valid review:** the token is compared with a fresh capture, and checked
  again under the native writer lock immediately before publication. It covers
  every managed file, the Git HEAD, the UTC date and lease expiry phases.
- **Stale review:** any concurrent writer, commit, new day or lease expiry is
  refused with `conflict`, reason `stale_revision`, `publication: not-started`
  and no file changes. Preview again and decide afresh.
- **Malformed token:** refused as `invalid_arguments`.
- **Preview and cancel:** `--dry-run` writes nothing and creates no lock. To
  cancel, don't apply. The preview's token is checked again after it is
  computed, so a preview that raced a writer fails instead of carrying an
  earlier token.
- **Unchanged content handling:** multiline and Unicode messages and
  descriptions (`--message-file`, `--description-file`, stdin, `--editor`)
  behave as without a token.
- **Exact retries:** a retry with no token stays idempotent, as before.
  Replaying the *same* token after a successful apply is refused as stale, so
  it never applies twice.
- **Uncertain transport outcomes:** if a connection drops and the outcome is
  unknown, check with `queuetie revision`, `status ID --history` or the
  request's `--request-id`. A replay with the old token is refused as stale
  rather than repeated.
- **Without the option:** commands behave as before.
- **Recovery reporting:** publication and recovery reporting are the native
  ones. An interrupted publication still reports `recovery_pending` and is
  finished by `sync` or the exact retry.

Clients need no lock files, private shims or tracker parsing: only the commands
above and their JSON.
