# Changelog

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
