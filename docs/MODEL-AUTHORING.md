# Authoring native model overrides

**Structural authoring: 13.03; policy integration: 16.01.** Explicit model
pairs now use `auto`, `required`, or `skip` validation. Auto still accepts an
unavailable validator with an explicit warning; skip guarantees structural-only
authoring. See [model validation policies](MODEL-VALIDATION.md). The identifiers
in these examples are fictional. These are development-snapshot capabilities,
not flags supported by the unmodified 0.20.1 release.

## Set, replace or clear the whole request

```bash
./queuetie add --title "Investigate the failure" \
  --model-provider example --model-spec 'reasoner-large;effort=high'
./queuetie edit 01.01 --model-provider another --model-spec 'reasoner-large'
./queuetie edit 01.01 --clear-model
```

Always provide the whole provider/specification pair when setting or replacing.
Neither component is independently editable. Clearing removes `model_override`,
not one member and not a stored null. Repeating an identical pair or clearing an
absent pair is a genuine no-op when no other fields or derived views need changes.
On add, `--clear-model` explicitly requests no override and stores no field.

The raw specification is exact Unicode data, not shell code or a template.
An auto/required authoring attempt can execute its independently trusted validator;
use `--model-validation skip` for structural-only storage. Quote shell arguments normally. For a value that
begins with a dash, use `--model-spec=-literal`. Provider identifiers match
`[a-z][a-z0-9_-]{0,63}`. See the [native format](MODEL-OVERRIDES.md) for the complete
nonblank/scalar/byte contract. There is no parent, sequence, group or unit
inheritance; gates and organizational parent tasks can have their own pair.

## Files and stdin

```bash
./queuetie edit 01.01 --model-provider example --model-spec-file model-spec.txt
printf 'model-name\r\n' | ./queuetie edit 01.01 \
  --model-provider example --model-spec-file -
```

A file/stdin source is captured once, before any writer lock or description
editor, and strictly decoded as UTF-8. The 16,384-byte limit includes all bytes of
the decoded string. Binary capture reads at most 16,385 bytes to detect overflow;
it never drains oversized streams. Partial reads are joined within the bound
before decoding, so a split multibyte character is not a false decoding error.
Newlines (LF/CRLF/lone CR), the final newline, BOM/U+FEFF and whitespace are never
trimmed or normalized. NUL, surrogates, malformed UTF-8 and blank/oversized inputs
fail before publication or ID allocation. stdin remains open for its owner.

Paths are relative to the invocation's working directory, not `--root`. Use
`./-` for a real file named dash. Specification files must be regular and separate
from all managed outputs, including symlink/hardlink aliases; use stdin for pipes.
Only one of `--description-file -` and `--model-spec-file -` may consume stdin.
A specification file and description file may be combined; either one may be
stdin when the other is a real file or inline text. Configuration/path bindings
are checked again before publication, but captured external content is not reread.

## Explicit sets, previews and editors

```bash
./queuetie edit 01.01 --also 01.02 01.03 \
  --model-provider example --model-spec 'shared-request' --dry-run --json
./queuetie edit 01.01 --also 01.02 01.03 --clear-model
./queuetie edit 01.01 --editor --model-provider example --model-spec 'new-request'
```

Explicit aliases work wherever edit targets do. The entire named set and final
catalogue are validated before publication: unknown/removed/duplicate targets or
an invalid final graph do not produce a successful subset. Clear/replacement may
be combined with other editable fields. Descriptions, unrelated metadata, source
spans and file modes are preserved except for the explicitly requested edits.

A preview exposes one `fields.ID.model_override` before/after pair; null means
absence. An unchanged pair has no delta. Previews do not create a missing lock,
reserve candidate IDs, or write definitions, state, journal or generated views.
Applying later always revalidates the current project.

`--editor` continues to edit **only the description**, not raw metadata. Supplied
model flags compose with its result. An editor failure, invalid description or
changed target/configuration rejects publication and retains the draft under the
existing editor contract. A description-only editor leaves the model untouched.
Batch `--also --editor` and `--dry-run --editor` remain unsupported: use shared
inline/file text for batch edits and existing input for previews. Sequence
containers cannot carry model metadata and reject all these flags.

## Results and Python operations

```bash
./queuetie status 01.01 --json
```

The raw pair is returned as `data.model_override`, with null when absent, and in
`data.metadata.model_override` when present. Batch edit results contain independent
per-item reports in `data.items`. Task 13.05 also supplies [raw inspection, filters,
comparisons and generated views](MODEL-INSPECTION.md). Ordinary inspection remains raw. Explicit pair authoring additionally returns
a command-only `model_validation` report with outcomes, descriptions when valid,
and host provenance. Nothing derived is persisted. [The CLI contract](CLI-CONTRACT.md) defines envelopes and error codes.

Python callers may pass `model_override=pair` to `add_task`, or the atomic field
in `edit_task(..., changes={'model_override': pair})`. The edit-only mutation value
`None` clears the field; it is never serialized as null. On add, the default/None
means no override. Input mappings are copied rather than mutated. Independent
`provider`/`model_spec` editable keys are not accepted.

See [tests and evidence](TESTING.md#atomic-model-authoring-qualification-1303)
and the [implementation plan](MODEL-OVERRIDES-PLAN.md) for remaining work.

## Concurrent model edits (13.07)

CLI model edits now capture target/field/reference revisions before reading model
input, and check them against the locked generation. Slow input cannot silently
retarget an alias or overwrite a changed pair. Independent fields remain intact;
description editors retain their stricter existing target revision. The internal
pre-publication seam prepares future worker validation outside locks without
adding a provider policy yet. See [publication and recovery](MODEL-PUBLICATION.md)
for exact scope, candidate behavior, previews and retry limitations.
