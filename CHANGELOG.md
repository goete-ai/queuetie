# Changelog

## 0.2.0 — Explicit removal and one verb per responsibility

Kept `add` as the only creation verb and added `remove ID [ID ...]`, with a
non-mutating preview and explicit permission for completed-item removal.
Definitions move to a durable state archive, old link anchors/IDs remain reserved,
DONE stays byte-for-byte unchanged, and selected/deferred/history records are
handled without dangling references. External explicit prerequisites block
removal; batched IDs are never expanded through an implicit cascade.

Reduced the public CLI to 13 canonical commands. Removed `update`, `mutate`,
`complete`, `list`, `next`, `ready`, `why`, `show`, `render`, and `clear-current` as
standalone command names; replacement hints and a migration table are provided.
`status --context`, `plan --id`, `plan --ready`, `select --clear`, and `sync --next`
cover their supported capabilities without parallel synonymous verbs. `init`
alone creates missing state. Simplified old verbose option aliases too.

Added schema-3 removal archives and state-first recovery receipts. Interrupted
removal can roll forward through `sync` or a retry, while a changed catalogue
fails without being overwritten. Ordinary schema-2 use/adoption remains unchanged.
Retained-anchor reuse is blocked and additions reuse an existing empty group
section after removal. Updated existing tests to canonical command spellings;
added removal, vocabulary, failure/recovery, real Plymux, installed-package and
wrapper coverage. No runtime dependencies or license were added.

## 0.1.0 — First standalone queuetie refactoring

Extracted the user-supplied tracker into a standard `src/` Python package with
`pyproject.toml`, a console-script entrypoint, `python -m queuetie`, an explicit
runtime `requirements.txt`, a Bash source wrapper, documentation, and tests.

Added idempotent `init`, task/project `status`, localized `edit` (also `update`
and `mutate`), and `add`. Edits support title, priority, Markdown description,
prerequisites, ordering dependencies, and joint-work-unit membership.

Added `done -m/--message`, `--message-file`, and explicit `--no-message` /
`--allow-empty-message`. Retained `complete --evidence-file` compatibility,
append-only legacy journal integration, and evidence-first retry recovery.

Made all tracker file locations configurable through `queuetie.toml` and init
flags, with nested relative links and path-collision/alias protections. Removed
host-project branding and checkpoint ownership assumptions. Basic workflows no
longer need Git or an initial commit; only commit-based deferral creation does.

Retained dependency/gate/joint-unit planning, first-parent deferral expiry,
selection history, advisory forecasts, and legacy schema-2 state. Added fenced
Markdown handling, exact source spans, explicit UTF-8 publication, preserved file
modes, input-change detection, isolated launcher imports, and tests against the
complete Plymux sample.

The original 46 regression cases remain represented. Four foreign-checkpoint
cases and the checkpoint branch of first-sync testing now assert isolation and
preservation rather than Projector-specific refusal. No license was selected.
