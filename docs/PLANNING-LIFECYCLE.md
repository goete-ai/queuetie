# Planned, unplanned and rejected work

Every task has one **disposition**:

- **planned**: committed delivery work. Only planned work joins sequences and
  gates, and only planned work is recommended by `next` and `plan`.
- **unplanned**: kept for review. It has no delivery commitment.
- **rejected**: a retained decision not to implement the work, with its reason.

Changing a disposition is always an explicit command with a reason, never a side
effect of editing, noting, deferring, restoring or reopening. Every change is
appended to the task's planning history, and none of them counts as completion.
This guide walks through the whole lifecycle. The linked pages give every option.

| Want to | Command | Details |
| --- | --- | --- |
| Reorder or move planned work between sequences | `queuetie move` | [Atomic moves](SEQUENCE-MOVE-CLI.md) |
| Capture an idea without committing to it | `queuetie add --disposition unplanned --reason …` | [Unplanned capture](UNPLANNED-CAPTURE.md) |
| Withdraw planned work to review | `queuetie disposition ID --to unplanned` | [Commitment changes](UNPLANNED-COMMITMENTS.md) |
| Decline work and keep the reason | `queuetie disposition ID --to rejected` | [Rejection authoring](REJECTED-AUTHORING.md) |
| Look at a rejected item again | `queuetie disposition ID --to unplanned` | [Reconsider](REJECTED-AUTHORING.md#reconsider-a-rejected-feature) |
| Commit to work (again) | `queuetie disposition ID --to planned` with a placement | [Fresh commitments](UNPLANNED-COMMITMENTS.md) |
| See what is under review or rejected | `queuetie status --review`, `queuetie status --rejected` | [Review](UNPLANNED-REVIEW.md), [rejected register](REJECTED-AUTHORING.md#inspect-rejected-decisions) |
| See why something changed | `queuetie status ID --history` | [Preserved history](UNPLANNED-LIFECYCLE.md) |

## A worked lifecycle

The commands below follow one project from delivery through review, rejection,
reconsideration and completion. Add `--json` to any command for the stable
machine-readable envelope.

### 1. Plan and move delivery work

```sh
queuetie add 02.01 --title "Search"
queuetie add 02.02 --title "Filters"
queuetie add 02.03 --title "Saved searches"
queuetie add 02.04 --title "Search alerts" --requires 02.03
queuetie add --sequence alpha --title "Alpha" --items 02.01 02.02
queuetie add --sequence beta --title "Beta" --items 02.03 02.04
queuetie move 02.02 --source 02.02=alpha:1 --to beta --position 0 \
  --reason "Deliver alongside beta" --dry-run
```

`move` previews the exact change and lists any decisions it needs, such as gate
acknowledgements. Run it again without `--dry-run` to publish. Pass
`--expected-revision` with the preview's revision to refuse the move if anything
relevant changed in the meantime.

### 2. Capture ideas without committing

```sh
queuetie add 05.01 --title "Research idea" --disposition unplanned \
  --reason "Retain an option, not a promise"
queuetie add 05.02 --title "Declined proposal" --disposition rejected \
  --reason "Not part of this product"
```

Neither item joins a sequence or gate, and neither changes what `next` or `plan`
recommend. An all-planned project and the same project with these items give
identical recommendations.

### 3. Withdraw planned work to review

```sh
queuetie disposition 02.03 --also 02.04 --to unplanned \
  --reason "Withdraw the beta prerequisite chain" --dry-run
```

The preview names every consequence that needs your consent: leaving a sequence
(`--detach-from-sequence`), cancelling a hold (`--cancel-deferral`), clearing the
current selection (`--clear-selection`), and acknowledging gates whose scope
shrinks (`--acknowledge-gate`). Supply them explicitly. Queuetie refuses rather
than guessing. A planned dependent such as `02.04` must be withdrawn in the same
batch, all members of a joint unit move together, and committing work to an
already accepted gate needs an explicit `--reopen`.

### 4. Reject explicitly

```sh
queuetie disposition 02.04 --to rejected --reason "Declined after review"
queuetie disposition 02.01 --to rejected --detach-from-sequence 02.01 \
  --acknowledge-gate G02.1 --reason "Planned work withdrawn as not wanted"
```

Planned and unplanned work can both be rejected. Rejected work leaves review and
appears in the rejected register (`status --rejected`) with its current reason
and every earlier decision. It cannot be selected, deferred or completed.
Rejecting already completed work needs an explicit `--reopen`, and the original
completion record is kept.

### 5. Reconsider and commit afresh

```sh
queuetie disposition 02.04 --to unplanned --reason "Worth another look"
queuetie disposition 02.03 --also 02.04 --to planned --in-sequence alpha --at-end \
  --acknowledge-gate G02.1 --reason "Deliberate fresh commitment"
queuetie disposition 02.01 --to planned --in-sequence beta --at-end \
  --acknowledge-gate G02.1 --reason "Reconsidered directly into delivery"
```

Reconsideration is never automatic. A rejected item can return to review or go
directly to planned. Planning always needs an explicit placement
(`--in-sequence` with a position, or `--group-only`). Earlier sequence positions,
selections and holds are not restored. The report's `reconsideration` list names
the rejection being reversed.

### 6. Complete and inspect

```sh
queuetie next --id
queuetie done 02.03 -m "Saved searches shipped"
queuetie status
queuetie status 02.04 --history
queuetie status --rejected
```

When no planned work remains, `next` prints `no_task` and `status` reports
`no-planned-work`, together with the review and rejected counts. Review and
rejected items are never recommended.

## Guarantees

- **Explicit only.** Edits, notes, priority or dependency changes, deferral
  expiry, removal, restoration and reopening never change a disposition.
  `edit` refuses to change one.
- **No off-plan obligations.** Unplanned and rejected work belongs to no sequence
  or gate, is never selected or held, and never appears in recommendations.
- **History is kept.** Each decision records its reason, time and effects, and is
  never rewritten. A different reason for the same state needs `--amend-reason`.
  `remove` archives the current decision with the definition, and `restore`
  brings the same identity back unchanged. Archived identities stay reserved.
- **Completion is separate.** Decisions are never completion evidence, and
  existing DONE entries and completion records are never rewritten.
- **Interrupted writes recover.** If a command is interrupted, run `queuetie sync`
  or retry the same command. Concurrent changes to the same tasks make a stale
  writer refuse without publishing. This is recoverable multi-file publication,
  not a filesystem-wide transaction.

The [lifecycle qualification](PLANNING-LIFECYCLE-QUALIFICATION.md) runs this
whole lifecycle as one connected test and maps each requirement to passing tests.
