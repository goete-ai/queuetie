# CLI scripting at scale (48.01)

This records the interface decisions for Group 48: a CLI entry point for bulk
proposals (48.02), promotion in bulk requests (48.03), admitting work as a
release in one proposal (48.04) and a read loop for repeated reads (48.05).
Each section names the task that builds it. `apply` (48.02), promotion (48.03) and
release declarations (48.04) and the read loop (48.05) are implemented.

## Why

An implementor scripting a large tracker reported that every CLI call reloads,
validates, rewrites and regenerates everything, so adding one paragraph to 210
task descriptions took 210 full cycles. A single `status ID --json` took about
3 s, and nearly every script reads a task before editing it.

[Performance](PERFORMANCE.md) measures the same costs on a 1,435-task Plymux
copy. One edit costs 8.5 CPU s, a bulk preview plus apply 33.2 s, and a
capture 2.1 s, while an unchanged revision probe costs 11–13 ms. The Python API
already applies many changes as one publication
([`Project.preview`/`Project.apply`](BULK-PUBLICATION.md)) and answers many
reads from one capture (`Project.capture()`). The CLI offers neither.

## 1. Batch entry point: a new `apply` verb (48.02)

```bash
queuetie apply --request-file ops.json --dry-run --json      # Project.preview
queuetie apply --request-file ops.json --expected-revision TOKEN --json   # Project.apply
```

`apply` takes the bulk request schema from a file, or from stdin with
`--request-file -`, up to the existing limits of 1 MiB and 1,000 operations.
`--dry-run` previews: it reports `can_apply`, `required_actions`,
`missing_actions`, `unexpected_actions`, the compact catalogue changes and the
proposal `revision`, and `--detail` adds the full catalogue. Without `--dry-run`
it publishes one generation: TASKS.md and task-state.json are written once and
views regenerated once. It uses the existing writer lock, transfer intent,
recovery, exact retry by `request_id` and `--progress` phases. Exit codes are
those of other mutations, and an exact retry reports `already_applied`.

**A new verb rather than an existing one.** No existing verb's meaning covers a
request that creates tasks, edits fields, changes sequences and reorganizes
delivery together:

- `move` transfers existing sequence members;
- `edit` changes named items or one container;
- `prerequisites --request-file` edits only edges.

Overloading any of them would give one verb two request schemas and blur its
contract. The name matches the Python operation it runs, as other verbs do
(`claim` for `claim_task`, `read` for `Snapshot` queries). It is not `batch`
because [explicit sets](BATCHES.md) already use that word for `edit --also`.
The public vocabulary grows from 30 to 31 verbs, still with no aliases.
docs/USAGE.md, docs/CLI-CONTRACT.md and the fixed-vocabulary tests change with
it.

**The revision is required, and a cheap token is enough.** As with
`Project.apply`, applying needs `--expected-revision`. It accepts either:

- the proposal `revision` from `apply --dry-run`, which binds the reviewed
  request and its inputs; or
- the whole-generation token from `queuetie revision`, which binds the inputs
  only, as for [ordinary reviewed mutations](REVIEWED-REVISIONS.md).

With the generation token, a script runs `queuetie revision`, reads what it
needs, builds the request, and applies once. That replaces a preview costing
nearly as much as the apply itself. A change by anyone else after the token
is still refused as `stale_revision`, so a script's description replacements
cannot overwrite a concurrent edit. Consequences still need explicit consent:
gate acknowledgements, reopenings, cleared selections and cancelled deferrals
must be named in the request's `actions`, or apply refuses with
`missing_actions` and publishes nothing. `Project.apply` accepts the same two
token kinds, so the CLI and Python API stay at parity.

An omitted token is not allowed. A bulk request is exactly where a lost update
would hurt most, and a token costs one probe.

**Related correction.** The `disposition --help` epilogue reads as if
`--expected-revision` were required. Both `disposition` and `move` apply
without it, and 48.02 corrects the wording.

## 2. Request schema: stays at `schema_version` 1

New operation kinds (48.04) and the planned companion (48.03) are additive.
Existing requests keep their normalized intent, `request_id` meaning and
digests, so retries and retained receipts are unaffected. The version changes
only if an existing field changes meaning. A queuetie version that predates a
kind refuses a request using it, so mismatches fail closed.

Retained state follows the same rule:

- Settled bulk receipts keep per-kind operation counts, which accept any kind
  name, so they stay readable.
- An interrupted request keeps its full text for recovery. Only a version that
  knows its kinds can recover it.
- A delivery receipt with a planned companion is unreadable by releases before
  0.21.0, as for the existing `move --request-file` route.

The 48.03 and 48.04 changelog entries state this.

## 3. Operation kinds (48.03, 48.04)

Added:

- **Promotion (48.03):** a `delivery` operation's `planning` companion accepts
  `disposition: planned`, with the [01.19 rules](MILESTONE-REORGANIZATION.md#explicit-companion-actions):
  each newly planned task appears in `targets` with its actual `source`, has
  an owner in `delivery.milestones`, a nonblank reason and exactly the gate
  acknowledgements preview reports. A null `destination` gives group-only
  placement.
- **Declarations (48.04):** a `release` kind with `add` and `edit`, carrying
  `change_release`'s fields: title, description, commitments, gate,
  `convert_gate`, `requires`, `after` and start barriers. It may name tasks
  created earlier in the request as `$ref`.
  - Implementation showed that milestones need no kind of their own: the
    `delivery` operation's `milestones` map already creates and edits them
    under its ownership and obligation review. A second kind would give one
    milestone two writers.
  - Milestone start barriers and the project-wide ownership policy stay with
    `edit --milestone`.
  - A `delivery` may also fill a sequence the same request adds.

- **Renames (47.09):** a `rename` kind, `{"kind": "rename", "renames": [{"kind",
  "from", "to"}, ...]}`, with the pairs and semantics of `queuetie rename`
  ([container renames](CONTAINER-RENAMES.md)). It must be the request's first
  and only rename operation. It is staged before everything else, so later
  operations address the new names, and the whole request still publishes as one
  generation with one `renamed` scope-history event.
  - It cannot share a request with a `delivery` operation, because the transfer
    receipt resolves containers against the published generation.
  - A rename named by `views.roadmap_filters` is refused (`configuration_rewrite`),
    because bulk publication never writes `queuetie.toml`; use `queuetie rename`.

- **Reorders (47.06):** a `reorder` kind with `reorder_containers`' fields
  (`container`, plus `name` with `before`, `after`, `first` or `last`, or a
  complete `order`, and `chain: true` to insert a release into its chain, 47.07).
  - Reorders lead the request, after a rename if any, and each stages against
    the previous result. Later operations see the new order.
  - Retries compare the operation as written.
  - The same limits as for a rename apply: no `delivery` operation in the same
    request.

Already available, so nothing is added:

- **Gates:** `create` accepts an explicit `id` (for example `G15.1`) and
  `in_milestone`.

Not added:

- **Gate restoration.** Restoring a retired identity has its own archive and
  recovery contract and is one `queuetie restore ID` before the request.
- **Plain dispositions.** A `delivery` operation's `planning` companion already
  promotes, withdraws or rejects with placement. `disposition ID --also ...`
  changes a plain set in one publication.
- **`remove`.** `remove ID ...` already retires an explicit set in one
  publication.

Admission (48.04) is therefore one request, plus a `restore` beforehand only
when a gate was retired. The request creates the gates, adds the sequence,
promotes the members into it under a new milestone, sets their parents and
declares the release; see [bulk previews](BULK-PREVIEWS.md#release-declarations-and-admission-4804).

## 4. No begin/commit sessions

A `begin`/`commit` pair would keep a staged generation between processes. That
needs one of two things: a lock held across commands, or reconciliation of the
staged changes against concurrent writers at commit. It also needs a way to
recover or expire abandoned sessions. That is new persistent state of a kind
queuetie's publication protocol (one writer lock per publication, recoverable
intent) does not have. A request file gives the same atomicity: a script
appends operations to a JSON file with any tool, previews it, then applies it.

## 5. Read loop: `read --stdin` (48.05)

```bash
queuetie read --json --stdin <<'EOF'
{"id": 1, "method": "status", "args": ["01.01"], "options": {}}
{"id": 2, "method": "inventory", "args": [], "options": {"limit": 50}}
EOF
```

- **Entry point.** `read --stdin` extends the existing `read` command, with
  the same methods (`status`, `inventory`, `next_task`), argument validation
  and report shapes as `read --method`. No new verb is needed.
- **Framing.** Each request is one UTF-8 JSON object per line: `method`,
  `args`, `options` and an optional `id`, which is a string or integer and is
  echoed back. Each response is one line on stdout in the `read` envelope
  (`schema_version`, `command: "read"`, `ok`, `exit_code`, and either
  `data.snapshot` with `data.report` or `error`), plus `id`. Each line is
  flushed when written.
- **Order.** Requests are answered one at a time, in order.
- **Bounds.** These are `read`'s own: a request line of at most 16,384 bytes,
  and responses of at most 1 MiB (64 KiB for errors). An oversized response
  becomes an error line, as with `read`.
- **Refresh.** Before each request the loop probes the project revision. If it
  is unchanged since the held capture, the loop answers from that capture;
  otherwise it captures again. Every response's `snapshot` (revision and
  cursor) names the capture that produced it. A response never mixes
  generations, and a client can tell when two answers come from different
  generations. Pairing a cursor with `revision --since CURSOR` reports which
  scopes changed.
- **Errors and exit.** A malformed line or refused request produces an error
  line, and the loop continues. End of input exits 0, and an interrupt exits
  130. The loop never writes tracker files and holds no lock between requests:
  each probe or capture takes the shared reader lock briefly.
- **Capability.** The `read` capability adds `stdin: true`. The report version
  stays 1 because report shapes do not change.

**Not a daemon.** [PRODUCT](PRODUCT.md) excludes a notification service or
daemon. The loop opens no socket and does not detach or run in the background.
It writes only replies to requests read from its own stdin, keeps no state
beyond its current capture, and exits when the caller closes stdin. That is
the footing `watch` already has: it reports to the client that asked, for as
long as that client reads.

48.05 measures per-request latency for unchanged reads against a fresh process
on the 1,435-task copy, and records the result in [performance](PERFORMANCE.md).

## 6. Relation to 01.10

The read loop serves repeated, demand-driven reads from one process, over a
pipe or one SSH session, each labelled with its generation. That covers the
scripting report and the TUI's per-interaction reads.

It does not cover the rest of 01.10's remote UI cache proposal:

- a coherent bootstrap that returns several reports from one guaranteed
  capture in one response;
- chunked large reports with completeness tokens;
- a gap-free handoff to `watch` cursors;
- cancellation and backpressure.

01.10 stays unplanned for those. A future bootstrap can reuse the loop's
framing.
