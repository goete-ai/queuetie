# Public atomic sequence moves (25.05)

`move` is the canonical public command for transferring **existing ordinary task
identities**. It uses the [composed transfer writer](SEQUENCE-TRANSFER-COMPOSITION.md),
not a loop of sequence edits. A validated proposal publishes all membership edits
in one TASKS generation and any explicitly approved planning, selection, hold or
reopen changes under one durable transfer intent. Individual file replacements
remain atomic; this is not filesystem-wide rollback.

`plan` remains an advisory implementation forecast. There are no `transfer`,
`attach`, `detach`, `reorder`, or `plan move` compatibility command aliases.
Existing sequence add/edit/remove and their epoch/series selectors keep their
original meaning; separate edits do not constitute an atomic move.

## Exact inputs and positions

There are exactly two input modes:

```text
queuetie move ID [ID ...] --source ID=NAME:INDEX [--source ...] \
  (--to NAME --position INDEX | --detach) [OPTIONS]
queuetie move --request-file FILE|- [--expected-revision SHA256] [--dry-run] [--json]
```

Put all ordered target operands before options. Each target is an exact live task
ID or an exact alias, resolved to its stable identity. Supply exactly one source
assertion for each target; source keys may independently use IDs or aliases.
`ID=none` explicitly asserts an unsequenced task. Repeated canonical identities,
extra sources, missing sources and stale positions are refused. A gate is not an
ordinary move target. Closed-gate consequences require explicit companion consent.

Both positions are **zero-based**. Sources describe the original generation.
Remove every named target before interpreting the destination insertion index;
then insert the target block in operand order. The index must lie between zero
and the length of that reduced destination, inclusive. An existing empty sequence
accepts index zero. `--detach` has no destination index. No destination is created,
no old placement is restored, and no empty source container is cleaned up.

Inline options are `--reason TEXT`, `--request-id KEY`, `--expected-revision SHA256`,
`--include-optional`, and the explicit companion sets `--acknowledge-gates ID ...`,
`--reopen ID ...`, `--clear-selection ID ...`, `--cancel-deferrals ID ...`.
Each set may be repeated, but duplicate or unexpected canonical members are errors.
Reopening requires a nonblank reason. Including optional work does not waive graph,
joint-unit, completion, disposition, or gate validation. Scalars may appear once;
abbreviated option names are not supported.

## Ordinary command example

This example starts in a new disposable directory. Existing projects can instead
inspect `status --sequence NAME --json` for their actual source positions.

```bash
queuetie init
queuetie add 01.01 --title "First"
queuetie add 01.02 --title "Follow-up" --aliases followup
queuetie add 01.03 --title "Third"
queuetie add 01.04 --title "Initially unsequenced"
queuetie add 02.01 --title "Other work"
queuetie add --sequence alpha --title "Original delivery" --items 01.01 01.02 01.03
queuetie add --sequence beta --title "Other delivery" --items 02.01
queuetie add --sequence empty --title "Retained empty container"
```

Review and apply the same request. The revision is an opaque affected-input token,
not a reservation, permission grant, or receipt identity. Output files belong
outside the configured tracker files.

```bash
queuetie move followup --source 01.02=alpha:1 --to beta --position 0 \
  --request-id delivery-move-1 --dry-run --json > move-preview.json
REV="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["revision"])' < move-preview.json)"
queuetie move followup --source 01.02=alpha:1 --to beta --position 0 \
  --request-id delivery-move-1 --expected-revision "$REV" --json
```

Now `alpha` is `[01.01, 01.03]` and `beta` is `[01.02, 02.01]`. Independent task
fields, numeric groups, parents, aliases, model requests, notes and completion
records have not been recreated or renumbered. Continue with an ordered batch,
a reorder, a detach, and an explicit fresh attachment:

```bash
queuetie move 01.03 01.04 --source 01.03=alpha:1 --source 01.04=none \
  --to empty --position 0 --request-id delivery-batch-1 --json
queuetie move 01.04 --source 01.04=empty:1 --to empty --position 0 --json
queuetie move 01.04 --source 01.04=empty:0 --detach --json
queuetie move 01.04 --source 01.04=none --to empty --position 1 --json
queuetie check --generated --strict-evidence --json
```

## Complete JSON requests, files and stdin

File mode takes the complete [transfer request](SEQUENCE-TRANSFERS.md), including
compound planning. It cannot be combined with inline targets, sources, destination,
position, reason, request ID, companion actions or `--include-optional`. Put these
fields in the request instead. Common root/output/preview options are still valid.
The review token may be inside the JSON or in `--expected-revision`, **never both**.

After the example above, this JSON withdraws `01.04` from active delivery while
retaining its identity and definition. The empty action sets are appropriate only
because that example has no selected work, holds, dependent completions or gates.
Do not copy them into a different project without reviewing its required actions.

```json
{
  "targets": ["01.04"],
  "source": {"01.04": {"sequence": "empty", "position": 1}},
  "destination": null,
  "position": null,
  "reason": "Keep the idea, withdraw this delivery commitment.",
  "request_id": "delivery-withdraw-1",
  "include_optional": false,
  "actions": {
    "acknowledge_gates": [],
    "reopen": [],
    "clear_selection": [],
    "cancel_deferrals": []
  },
  "planning": {
    "targets": ["01.04"],
    "disposition": "unplanned",
    "reason": "Review separately before a new commitment."
  }
}
```

Save it as `move-request.json` and supply it explicitly:

```bash
queuetie move --request-file move-request.json --dry-run --json
queuetie move --request-file - --dry-run --json < move-request.json
queuetie move --request-file move-request.json --json
```

A re-entry request must explicitly choose `planned`, its planning reason, current
`source: null`, and a fresh destination/index. It never revives old sequence
positions, selections or waits. Unplanned and rejected definitions remain review
or decision records, not implementation-completion evidence. Public standalone
intake/reject/reconsider commands remain later work.

Input is captured exactly once, before taking the writer lock. The reader consumes
short stdin reads through EOF, validates strict UTF-8/JSON, rejects duplicate keys,
nonfinite numbers, malformed objects and unknown fields, and checks both the raw
UTF-8 input and canonical ASCII JSON against **1,048,576 bytes**. Canonical JSON
nesting is limited to **32 levels**. Non-ASCII data can reach the canonical bound
before the raw-byte bound. Files must be regular files; FIFOs and other special
inputs are refused without blocking. Configured tracker outputs, their lock, and
same-file aliases cannot be request input.

The captured project configuration and input/output identity bindings are checked
again under the writer lock, including retry and recovery. External changes to
request contents after capture are not reread; changes in its managed-output
binding or project authority are conflicts. Slow stdin holds no writer lock.
`-` names stdin; use `./-` for a literal dash filename at the CLI. The command never
starts an editor, prompts for missing consent, or executes model provider code.

## Report and output contract

The existing [version-1 envelope](CLI-CONTRACT.md) uses `command: "move"` and
`data.operation: "sequence_transfer"`. Exit zero includes valid incomplete
previews (`can_apply: false`), true no-ops, exact retries, and successful recovery.
It does not imply task completion. Apply with missing decisions fails rather than
publishing an incomplete operation.

Reports retain canonical `request`, ordered `tasks`, `memberships` before/after,
sequence before/after lists, `changed_targets`, `unchanged_targets`, `changed`,
`already_applied`, `recovered`, `dry_run`, `revision`, `operation_id`, and
`completion_evidence: false`. A fresh proposal additionally exposes gate/dependency
and completed-prefix effects, relationship context, preserved definitions/model
requests, planning changes, selection effects, the exact required/missing/unexpected
companion sets, affected files and catalogue diff. `associated_actions` is the
explicit normalized consent set, not a silently expanded cascade.

`effects_basis: "current_proposal"` identifies analysis against the captured live
generation. `"retained_receipt"` identifies an exact retry: its memberships and
explicit actions come from the accepted receipt, not a recomputed historical graph.
Older ordinary receipts may have no gate contexts. Compound retry `gate_effects`
contains only retained acknowledgement contexts; full live proposal graph keys
may be absent. Consumers must not infer uncaptured history from missing keys or
use the current graph as a substitute.

Human output presents all available reviewed effects, including incomplete consent,
using complete JSON-escaped values. Control characters, bidi text and newlines do
not become terminal instructions; no affected commitment is hidden by truncation.
JSON remains one document plus newline on stdout for success, stderr for errors,
with the other stream empty. Explicit help is human output. A source wrapper may
separately bootstrap its environment; bootstrap diagnostics are not command data.

Move failures use the established `invalid_arguments`, `invalid_data`,
`unknown_identity`, `unmet_prerequisites`, `conflict`, `io_error`,
`recovery_pending` and `interrupted` families. The first seven exit 2;
interruption exits 130. Details retain structured engine reasons, paths and required
actions. A closed output pipe exits 0 without undoing or repeating accepted work.
No provider-specific error category is introduced or provider operation implied.

## Freshness, retries, no-ops and editors

Application revalidates the same proposal under the writer lock. A supplied review
token rejects changes to affected definitions, order, gate obligations, histories,
configuration and local sequence generations while allowing independent edits.
Without a token, explicit source positions still have to match, and current graph
and action checks still apply; there is no guarantee of an earlier reviewed graph.

A genuine no-op performs no writes, including missing lock creation, stale-view
repair, schema upgrade or request-key reservation. For a changed operation, an
optional request ID is a project-wide exact retry key. Repeating the same accepted
intent under the same key verifies its current postconditions before returning
`already_applied`; reusing it for another intent or across a later affected change
conflicts. Merely observing the old target at its destination is not an exact retry.

Previews never recover a pending intent. After an uncertain publication, inspect
the reported state and either retry the exact accepted request or run explicit
`sync`. Recovery uses the durable intent and original identities; the error does
not promise rollback. Prior successful completion evidence is preserved even when
an explicitly named current completion claim must be reopened.

`move` has no `--editor` option. Existing task-description, completion and sequence
editor drafts bind local membership generations. Moving away and back during an
editor session invalidates the affected draft even when the visible list returns
to its original bytes. The ordinary conflict diagnostics retain the user's draft.
An independent editor remains valid; completed edits to affected fields invalidate
older transfer reviews. This does not detect an external edit that restores
identical bytes without using the managed writer.

## Python API

```python
from queuetie import move_tasks

tracker, preview = move_tasks(project_root, request, dry_run=True)
if preview["can_apply"]:
    tracker, result = move_tasks(
        project_root, request, expected_revision=preview["revision"]
    )
```

Supply exactly one plain request dictionary or `request_file=path`. Only the string
`"-"` reads stdin; `Path("-")` is a literal filename. The same bounds, consent,
provider-free capture and recovery rules apply. JSON data is detached without
executing object conversion hooks; subclasses/cycles/unsupported values fail.
The result is `(Tracker, detached_report)`; `TaskError` retains typed codes/details.
The Python API does not add the CLI envelope around its report.

## Completion and verification ownership

[Optional Bash completion](SHELL-COMPLETION.md) derives flags from the actual parser.
Static options need no project. Dynamic suggestions read only native identities:
ordinary planned targets and exact aliases, original source locators, existing
sequence names, and eligible named action identities. Suggestions are advisory,
never authorization or a substitute for exact action analysis. File mode suppresses
inline request fields and uses literal filename completion without reading the
request, importing providers, or starting the source launcher.

`test_sequence_move_cli`, `test_sequence_move_inputs`, `test_sequence_move_completion`,
`test_sequence_move_editors`, `test_sequence_move_barriers`, and
`test_sequence_move_integration` own this boundary. The shared
`sequence_move_cli_scenario` executes actual source/module, fresh/reused-wrapper and
isolated sdist-built-wheel commands for success and all applicable error families.
It checks real stdin interruption, durable-replacement failure/recovery, a closed
output pipe, explicit compound consent, preserved evidence, static help/completion
and strict generated views. The test-only process fault driver is not a production
command, environment switch, or recovery shortcut.

Run `python3 scripts/test.py --pattern 'test_sequence_move*.py'` for these tests,
and `python3 scripts/test.py` for the complete regression. Task **25.06** supplies
the [connected mixed-state qualification](SEQUENCE-MOVE-QUALIFICATION.md) and
additional real-process recovery cases. **G25.1** records
[sequence-wide acceptance](SEQUENCE-MOVE-ACCEPTANCE.md) against the checked
requirement map and complete passing suite. Unexecuted platform and later
standalone planning/rejection workflow gates remain separate.
